"""Modules M03 (langue), M04 (signaux de besoin) et M05 (solutions)."""

import math
import re

from langdetect import DetectorFactory, detect_langs
from langdetect.lang_detect_exception import LangDetectException

from .db import now_iso
from .semantic import NEED_ALONE, NEED_KEEP_EXPLICIT, NEED_KEEP_WITH_RULES
from .text import EXCLUDE_RE, HARD_RE, MONEY_RE, keywords, match_signals, sector_of

DetectorFactory.seed = 0  # détection reproductible

SHOW_RE = re.compile(r"^\s*show hn\s*:\s*", re.I)
NAME_SPLIT_RE = re.compile(r"\s+[–—-]\s+|:\s+|\s+\|\s+")


def detect_language(text):
    text = (text or "").strip()
    if len(text) < 25:
        return "und"
    try:
        best = detect_langs(text[:1000])[0]
    except LangDetectException:
        return "und"
    return best.lang if best.prob >= 0.70 else "und"


def analyze_need(conn, doc, source, need_score=None):
    """Règles seules si need_score est None ; sinon règles + score sémantique e5 (voir semantic.py)."""
    text = f"{doc['title']}. {doc['excerpt'] or ''}"
    if EXCLUDE_RE.search(doc["title"] or ""):
        return False
    hits = match_signals(text)
    explicit_source = source["id"] == "se_softwarerecs"  # chaque question y est une demande d'outil
    by_rules = explicit_source or bool(hits["need"] or hits["request"] or hits["frustration"] >= 2)
    if need_score is None:
        accepted, method, strong = by_rules, "rules", False
    else:
        threshold = NEED_KEEP_EXPLICIT if explicit_source else NEED_KEEP_WITH_RULES
        strong = need_score >= NEED_ALONE
        accepted, method = (by_rules and need_score >= threshold) or strong, "semantic"
    if not accepted:
        return False
    if hits["request"]:
        kind = "request"
    elif hits["need"] or explicit_source or strong:
        kind = "need"
    else:
        kind = "frustration"
    popularity = math.log1p(max(0, doc["popularity"] or 0)) / math.log1p(200)
    semantic_boost = 0.0 if need_score is None else 0.2 * max(0.0, min(1.0, need_score / 0.08))
    intensity = min(1.0, 0.2 + 0.2 * hits["frustration"] + 0.25 * hits["request"] + 0.1 * hits["constraint"]
                    + 0.25 * popularity + semantic_boost)
    conn.execute(
        """INSERT OR REPLACE INTO signals(document_id, kind, sector, intensity, money, clarity, hard, keywords,
               created_at, method)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (doc["id"], kind, sector_of(text), round(intensity, 3), 1 if MONEY_RE.search(text) else 0,
         1 if (hits["need"] or explicit_source or strong) else 0, 1 if HARD_RE.search(text) else 0,
         " ".join(keywords(doc["title"], (doc["excerpt"] or "")[:400], n=20, title_weight=3)), now_iso(), method),
    )
    return True


def analyze_solution(conn, doc, source):
    title = doc["title"] or ""
    desc = doc["excerpt"] or ""
    if source["type"] == "hn_algolia":
        title = SHOW_RE.sub("", title)
        parts = NAME_SPLIT_RE.split(title, maxsplit=1)
        name = parts[0].strip()
        desc = (parts[1] if len(parts) > 1 else "") + " " + desc
    elif source["type"] == "github_search":
        name = title.split("/")[-1]
    else:
        name = title
    if not name:
        return False
    text = f"{title}. {desc}"
    conn.execute(
        """INSERT OR REPLACE INTO solutions(document_id, name, description, category, url, license, open_source,
               language, country, keywords, popularity, created_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (doc["id"], name[:120], desc.strip()[:400], sector_of(text), doc["link"] or doc["url"], doc["license"],
         doc["open_source"] or 0, doc["language"], doc["country"], " ".join(keywords(title, desc)),
         doc["popularity"] or 0, now_iso()),
    )
    return True


def reanalyze_needs_semantically(conn):
    """Quand le modèle redevient disponible, les besoins analysés par règles seules sont réévalués."""
    where = """analyzed = 1 AND semantic_done = 0
               AND source_id IN (SELECT id FROM sources WHERE role = 'needs')
               AND id IN (SELECT document_id FROM embeddings)
               AND id NOT IN (SELECT document_id FROM signals WHERE method = 'llm')"""
    conn.execute(f"DELETE FROM signals WHERE document_id IN (SELECT id FROM documents WHERE {where})")
    n = conn.execute(f"UPDATE documents SET analyzed = 0 WHERE {where}").rowcount
    conn.commit()
    return n


def analyze_pending(conn):
    sources = {r["id"]: r for r in conn.execute("SELECT * FROM sources")}
    scores = {r[0]: r[1] for r in conn.execute("SELECT document_id, need_score FROM embeddings")}
    docs = conn.execute("SELECT * FROM documents WHERE analyzed = 0 ORDER BY id").fetchall()
    produced = 0
    for doc in docs:
        src = sources.get(doc["source_id"])
        lang = detect_language(f"{doc['title']}. {doc['excerpt'] or ''}")
        conn.execute("UPDATE documents SET language = ?, country = COALESCE(country, ?) WHERE id = ?",
                     (lang, (src["country"] if src else None), doc["id"]))
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc["id"],)).fetchone()
        if src is not None:
            if src["role"] == "needs":
                score = scores.get(doc["id"])
                ok = analyze_need(conn, doc, src, score)
                if score is not None:
                    conn.execute("UPDATE documents SET semantic_done = 1 WHERE id = ?", (doc["id"],))
            else:
                ok = analyze_solution(conn, doc, src)
            produced += 1 if ok else 0
        conn.execute("UPDATE documents SET analyzed = 1 WHERE id = ?", (doc["id"],))
    conn.commit()
    return produced
