"""Modules M06–M09 : graphe de relations, découverte de motifs, notation (Opportunity Judge) et preuves.

Tout est déterministe : mêmes données + même SCORING_VERSION = même résultat.
"""

import datetime as dt
import hashlib
import json
import math
from collections import Counter, defaultdict

from . import SCORING_VERSION
from .db import now_iso
from .text import SECTOR_WEIGHT

NEED_WINDOW_DAYS = 120
SOLUTION_WINDOW_DAYS = 400
CLUSTER_THRESHOLD = 0.25
SOLUTION_THRESHOLD = 0.18
STRONG_SOLUTION = 0.25
MAX_SOLUTIONS = 5
MAX_EVIDENCE = 8


# ---------------------------------------------------------------- vecteurs TF-IDF

def build_idf(token_lists):
    df = Counter()
    for toks in token_lists:
        df.update(set(toks))
    n = len(token_lists)
    return {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}


def vectorize(tokens, idf):
    """Les mots-clés sont classés par importance (titre d'abord) : les 6 premiers pèsent double."""
    v = {}
    for rank, t in enumerate(tokens):
        if t not in v:
            v[t] = (2.0 if rank < 6 else 1.0) * idf.get(t, 1.0)
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {t: x / norm for t, x in v.items()}


def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def normalized(v):
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {t: x / norm for t, x in v.items()}


def shared_terms(a, b, n=6):
    common = [(a[t] * b[t], t) for t in a if t in b]
    return [t for _, t in sorted(common, key=lambda x: (-x[0], x[1]))[:n]]


# ---------------------------------------------------------------- notation (section 7)

def days_since(iso, now):
    try:
        return (now - dt.datetime.fromisoformat(iso)).days
    except (TypeError, ValueError):
        return 999


def judge(sigs, sols, reliability, now):
    """Score de priorité d'investigation sur 100 — jamais une promesse de rentabilité."""
    freq = len(sigs)
    severity = sum(s["intensity"] for s in sigs) / freq
    clarity = sum(s["clarity"] for s in sigs) / freq
    independent = len({(s["source_id"], (s["author"] or f"doc{s['document_id']}").lower()) for s in sigs})
    distinct_sources = len({s["source_id"] for s in sigs})
    best = max((x["sim"] for x in sols), default=0.0)
    strong = sum(1 for x in sols if x["sim"] >= STRONG_SOLUTION)
    money = sum(s["money"] for s in sigs) / freq
    sector_w = sum(SECTOR_WEIGHT.get(s["sector"], 0.4) for s in sigs) / freq
    hard = any(s["hard"] for s in sigs)
    langs = {s["language"] for s in sigs if s["language"] not in (None, "und")}
    langs |= {x["language"] for x in sols if x["language"] not in (None, "und")}
    rel = sum(reliability.get(s["source_id"], 0.5) for s in sigs) / freq
    newest = min(days_since(s["published_at"], now) for s in sigs)
    fresh = 1.0 if newest <= 30 else 0.7 if newest <= 90 else 0.4

    b = {
        "need_intensity": 20 * (0.4 * min(freq / 5, 1) + 0.35 * severity + 0.25 * clarity),
        "independent_signals": 15 * (0.7 * min((independent - 1) / 3, 1) + 0.3 * min(distinct_sources - 1, 1)),
        # Ne rien trouver dans notre corpus est une preuve faible : plafonné à 60 % du critère.
        "no_satisfying_solution": 9.0 if not sols else 15 * max(0.0, 1 - best / 0.6),
        "economic_potential": 15 * (0.55 * money + 0.45 * sector_w),
        "low_competition": 6.0 if not sols else max(0.0, 10 - 2.5 * strong),
        "feasibility": 5.0 if hard else 9.0 if any(x["open_source"] for x in sols) else 7.0,
        "international": float(min(10, 4 + 3 * (len(langs) - 1))) if langs else 4.0,
        "evidence_reliability": 5 * rel * fresh,
    }
    b = {k: round(v, 1) for k, v in b.items()}
    total = round(sum(b.values()), 1)

    confidence = "high" if independent >= 4 and distinct_sources >= 2 else "medium" if independent >= 2 else "low"
    risks = ["wtp_unverified"]
    if distinct_sources == 1:
        risks.append("single_source")
    if independent < 2:
        risks.append("few_signals")
    if strong >= 2:
        risks.append("competition")
    if langs <= {"en"}:
        risks.append("english_mostly")
    if fresh < 1:
        risks.append("stale")
    if hard:
        risks.append("regulated")
    meta = {"independent": independent, "sources": distinct_sources, "languages": sorted(langs), "best_sim": round(best, 3)}
    return total, b, confidence, risks, meta


def classify(sigs, sols):
    if not sols:
        return "need_without_solution"
    need_langs = Counter(s["language"] for s in sigs if s["language"] not in (None, "und"))
    main_lang = need_langs.most_common(1)[0][0] if need_langs else None
    if main_lang and any(x["language"] not in (None, "und", main_lang) for x in sols):
        return "geographic_gap"
    if len({s["sector"] for s in sigs} - {"autre"}) >= 2:
        return "cross_sector"
    if any(x["open_source"] for x in sols):
        return "solution_to_adapt"
    return "improve_existing"


TEST_BY_KIND = {
    "need_without_solution": "landing_page",
    "solution_to_adapt": "concierge",
    "geographic_gap": "localized_landing",
    "cross_sector": "interviews",
    "improve_existing": "competitor_reviews",
}


# ---------------------------------------------------------------- découverte

def discover(conn, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    need_since = (now - dt.timedelta(days=NEED_WINDOW_DAYS)).isoformat()
    sol_since = (now - dt.timedelta(days=SOLUTION_WINDOW_DAYS)).isoformat()
    sigs = [dict(r) for r in conn.execute(
        """SELECT s.*, d.source_id, d.author, d.language, d.published_at, d.url, d.title, d.excerpt
           FROM signals s JOIN documents d ON d.id = s.document_id
           WHERE d.published_at >= ? ORDER BY d.published_at, d.id""", (need_since,))]
    # Si le modèle de langage a déjà normalisé des besoins, on ne mélange pas avec les règles brutes :
    # les deux vocabulaires ne sont pas comparables.
    if any(s["method"] == "llm" for s in sigs):
        sigs = [s for s in sigs if s["method"] == "llm"]
    sols = [dict(r) for r in conn.execute(
        """SELECT so.*, d.source_id, d.published_at, d.url AS doc_url, d.title, d.excerpt
           FROM solutions so JOIN documents d ON d.id = so.document_id
           WHERE d.published_at >= ? ORDER BY so.id""", (sol_since,))]
    reliability = {r["id"]: r["reliability"] for r in conn.execute("SELECT id, reliability FROM sources")}

    toks_s = [s["keywords"].split() for s in sigs]
    toks_o = [x["keywords"].split() for x in sols]
    idf = build_idf(toks_s + toks_o)
    for s, t in zip(sigs, toks_s):
        s["vec"] = vectorize(t, idf)
    for x, t in zip(sols, toks_o):
        x["vec"] = vectorize(t, idf)

    # 1) regroupement glouton des besoins similaires (motif récurrent)
    clusters = []
    term_clusters = defaultdict(set)  # index inversé : terme -> clusters qui le contiennent
    for s in sigs:
        if not s["vec"]:
            continue
        candidates = set()
        for t in s["vec"]:
            candidates |= term_clusters[t]
        best, best_sim = None, CLUSTER_THRESHOLD
        for ci in sorted(candidates):
            sim = cosine(s["vec"], clusters[ci]["centroid"])
            if sim >= best_sim + 1e-12 or (best is None and sim >= best_sim):
                best, best_sim = ci, sim
        if best is None:
            clusters.append({"members": [s], "sum": dict(s["vec"]), "centroid": dict(s["vec"])})
            best = len(clusters) - 1
        else:
            c = clusters[best]
            c["members"].append(s)
            for t, x in s["vec"].items():
                c["sum"][t] = c["sum"].get(t, 0.0) + x
            c["centroid"] = normalized(c["sum"])
        for t in s["vec"]:
            term_clusters[t].add(best)

    term_solutions = defaultdict(set)
    for i, x in enumerate(sols):
        for t in x["vec"]:
            term_solutions[t].add(i)

    # 2) rapprochement besoin ↔ solution, notation, preuves
    history = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM opportunity_history")}
    conn.execute("DELETE FROM opportunities")
    conn.execute("DELETE FROM relations")
    conn.execute("DELETE FROM evidence")
    stamp = now_iso()
    kept = 0
    for c in clusters:
        members = c["members"]
        centroid = c["centroid"]
        seed = members[0]
        matches = []
        cand = set()
        for t in centroid:
            cand |= term_solutions[t]
        for i in sorted(cand):
            x = sols[i]
            sim = cosine(centroid, x["vec"])
            if sim >= SOLUTION_THRESHOLD:
                terms = shared_terms(centroid, x["vec"])
                if len(terms) >= 2:
                    matches.append(dict(x, sim=round(sim, 3), shared=terms))
        matches.sort(key=lambda m: (-m["sim"], m["id"]))
        matches = matches[:MAX_SOLUTIONS]

        score, breakdown, confidence, risks, meta = judge(members, matches, reliability, now)
        # Règle de publication : un motif demande ≥ 2 signaux ; un signal isolé n'est retenu
        # (comme simple hypothèse) que s'il exprime une demande explicite liée à de l'argent.
        # En mode règles seules, les messages isolés sont trop bruités : jamais publiés.
        if len(members) < 2 and not (seed["method"] == "llm" and seed["kind"] == "request" and seed["money"]
                                     and score >= 40 and seed["sector"] != "autre"):
            continue

        kind = classify(members, matches)
        rep = max(members, key=lambda s: (cosine(s["vec"], centroid), -s["id"]))
        theme = [t for t, _ in sorted(centroid.items(), key=lambda kv: (-kv[1], kv[0]))[:5]]
        oid = hashlib.sha1(f"opp:{seed['document_id']}".encode()).hexdigest()[:12]
        first_seen = history.get(oid, {}).get("first_seen") or stamp
        sectors = sorted({s["sector"] for s in members})
        explanation = {
            "kind": kind, "theme": theme, "signals": len(members),
            "persona": rep["persona"], "method": rep["method"] or "rules",
            "independent": meta["independent"], "sources": meta["sources"],
            "best_solution": matches[0]["name"] if matches else None,
            "best_sim": meta["best_sim"],
            "shared_terms": matches[0]["shared"] if matches else theme[:3],
        }
        conn.execute(
            """INSERT INTO opportunities(id, title, kind, theme, sectors, languages, countries, score, breakdown,
                   confidence, status, explanation, risks, test, signal_count, independent_count, first_seen,
                   verified_at, scoring_version)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (oid, rep["problem"] or rep["title"], kind, json.dumps(theme), json.dumps(sectors), json.dumps(meta["languages"]),
             json.dumps(["global"]), score, json.dumps(breakdown), confidence,
             "corroborated" if meta["independent"] >= 2 else "hypothesis",
             json.dumps(explanation), json.dumps(risks), TEST_BY_KIND[kind], len(members), meta["independent"],
             first_seen, stamp, SCORING_VERSION),
        )
        conn.execute(
            """INSERT INTO opportunity_history(id, first_seen, best_score) VALUES (?,?,?)
               ON CONFLICT(id) DO UPDATE SET best_score = MAX(best_score, excluded.best_score)""",
            (oid, first_seen, score),
        )
        ranked = sorted(members, key=lambda s: (-cosine(s["vec"], centroid), s["id"]))
        for s in ranked[:MAX_EVIDENCE]:
            conn.execute(
                """INSERT INTO evidence(opportunity_id, document_id, role, url, title, excerpt, date, source_id)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (oid, s["document_id"], "need", s["url"], s["title"], (s["excerpt"] or "")[:300], s["published_at"], s["source_id"]),
            )
            if s is not rep:
                conn.execute(
                    """INSERT INTO relations(opportunity_id, from_type, from_id, kind, to_type, to_id, score, shared_terms)
                       VALUES (?,?,?,?,?,?,?,?)""",
                    (oid, "signal", s["id"], "similar_to", "signal", rep["id"], round(cosine(s["vec"], rep["vec"]), 3),
                     json.dumps(shared_terms(s["vec"], rep["vec"]))),
                )
        for m in matches:
            conn.execute(
                """INSERT INTO evidence(opportunity_id, document_id, role, url, title, excerpt, date, source_id)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (oid, m["document_id"], "solution", m["url"], m["name"], (m["description"] or "")[:300], m["published_at"], m["source_id"]),
            )
            conn.execute(
                """INSERT INTO relations(opportunity_id, from_type, from_id, kind, to_type, to_id, score, shared_terms)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (oid, "signal", rep["id"], "addressed_by", "solution", m["id"], m["sim"], json.dumps(m["shared"])),
            )
        kept += 1
    conn.commit()
    return kept
