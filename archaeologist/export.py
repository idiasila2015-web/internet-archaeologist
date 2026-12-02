"""Publication : génère les fichiers JSON lus par le tableau de bord statique (site/data)."""

import json
import os
from collections import Counter

from . import SCORING_VERSION, VERSION
from .db import get_meta, now_iso

MAX_OPPORTUNITIES = 300
MAX_NEEDS = 300
MAX_SOLUTIONS = 300


def _write(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def export(conn, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    q = conn.execute

    opps = []
    for o in q("SELECT * FROM opportunities ORDER BY score DESC, id LIMIT ?", (MAX_OPPORTUNITIES,)):
        ev = [dict(e) for e in q(
            "SELECT role, url, title, excerpt, date, source_id FROM evidence WHERE opportunity_id = ? ORDER BY role, id",
            (o["id"],))]
        sols = [dict(r) for r in q(
            """SELECT so.name, so.url, so.open_source, so.license, so.language, r.score AS sim, r.shared_terms
               FROM relations r JOIN solutions so ON so.id = r.to_id
               WHERE r.opportunity_id = ? AND r.kind = 'addressed_by' ORDER BY r.score DESC""", (o["id"],))]
        for s in sols:
            s["shared_terms"] = json.loads(s["shared_terms"] or "[]")
        if not ev:
            continue  # règle : pas de preuve consultable = pas de publication
        opps.append({
            "id": o["id"], "title": o["title"], "kind": o["kind"], "theme": json.loads(o["theme"]),
            "sectors": json.loads(o["sectors"]), "languages": json.loads(o["languages"]),
            "score": o["score"], "breakdown": json.loads(o["breakdown"]), "confidence": o["confidence"],
            "status": o["status"], "explanation": json.loads(o["explanation"]), "risks": json.loads(o["risks"]),
            "test": o["test"], "signals": o["signal_count"], "independent": o["independent_count"],
            "first_seen": o["first_seen"], "verified_at": o["verified_at"], "evidence": ev, "solutions": sols,
        })
    _write(os.path.join(out_dir, "opportunities.json"), opps)

    needs = [dict(r) for r in q(
        """SELECT s.kind, s.sector, s.intensity, s.money, s.problem, s.persona, s.method,
                  d.title, d.url, d.language, d.published_at, d.source_id
           FROM signals s JOIN documents d ON d.id = s.document_id
           ORDER BY d.published_at DESC, d.id DESC LIMIT ?""", (MAX_NEEDS,))]
    _write(os.path.join(out_dir, "needs.json"), needs)

    matched = {r["to_id"] for r in q("SELECT DISTINCT to_id FROM relations WHERE kind = 'addressed_by'")}
    radar = []
    for r in q(
        """SELECT so.id, so.name, so.description, so.category, so.url, so.license, so.open_source, so.language,
                  so.popularity, d.published_at, d.source_id
           FROM solutions so JOIN documents d ON d.id = so.document_id
           ORDER BY d.published_at DESC, so.id DESC LIMIT ?""", (MAX_SOLUTIONS,)):
        item = dict(r)
        item["matched"] = item.pop("id") in matched
        radar.append(item)
    _write(os.path.join(out_dir, "radar.json"), radar)

    sources = [dict(r) for r in q(
        "SELECT id, name, type, role, url, terms, frequency_hours, reliability, status, last_run, last_status, last_count, last_error FROM sources ORDER BY role, id")]
    for s in sources:
        s["documents"] = q("SELECT COUNT(*) FROM documents WHERE source_id = ?", (s["id"],)).fetchone()[0]
    jobs = [dict(r) for r in q("SELECT run_id, step, status, started_at, finished_at, items, error FROM jobs ORDER BY id DESC LIMIT 80")]
    _write(os.path.join(out_dir, "engine.json"), {"sources": sources, "jobs": jobs})

    count = lambda sql: q(sql).fetchone()[0]
    stats = {
        "version": VERSION, "scoring_version": SCORING_VERSION, "generated_at": now_iso(),
        "last_run": get_meta(conn, "last_run"),
        "analysis_mode": get_meta(conn, "analysis_mode", {"semantic": False, "model": None}),
        "documents": count("SELECT COUNT(*) FROM documents"),
        "signals": count("SELECT COUNT(*) FROM signals"),
        "solutions": count("SELECT COUNT(*) FROM solutions"),
        "opportunities": count("SELECT COUNT(*) FROM opportunities"),
        "corroborated": count("SELECT COUNT(*) FROM opportunities WHERE status = 'corroborated'"),
        "by_kind": dict(Counter(o["kind"] for o in opps)),
        "by_sector": dict(Counter(s for o in opps for s in o["sectors"])),
        "needs_by_sector": {r[0]: r[1] for r in q("SELECT sector, COUNT(*) FROM signals GROUP BY sector")},
        "languages": {r[0]: r[1] for r in q("SELECT language, COUNT(*) FROM documents GROUP BY language ORDER BY 2 DESC")},
    }
    _write(os.path.join(out_dir, "stats.json"), stats)
    return len(opps)
