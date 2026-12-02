"""Modules M03 (langue), M04 (signaux de besoin) et M05 (solutions)."""

import math
import re

from langdetect import DetectorFactory, detect_langs
from langdetect.lang_detect_exception import LangDetectException

from .db import now_iso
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


def analyze_need(conn, doc, source):
    text = f"{doc['title']}. {doc['excerpt'] or ''}"
    if EXCLUDE_RE.search(doc["title"] or ""):
        return False
    hits = match_signals(text)
    explicit_source = source["id"] == "se_softwarerecs"  # chaque question y est une demande d'outil
    if not explicit_source and not (hits["need"] or hits["request"] or hits["frustration"] >= 2):
        return False
    if hits["request"]:
        kind = "request"
    elif hits["need"] or explicit_source:
        kind = "need"
    else:
        kind = "frustration"
    popularity = math.log1p(max(0, doc["popularity"] or 0)) / math.log1p(200)
    intensity = min(1.0, 0.2 + 0.2 * hits["frustration"] + 0.25 * hits["request"] + 0.1 * hits["constraint"] + 0.25 * popularity)
    conn.execute(
        """INSERT OR REPLACE INTO signals(document_id, kind, sector, intensity, money, clarity, hard, keywords, created_at)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        (doc["id"], kind, sector_of(text), round(intensity, 3), 1 if MONEY_RE.search(text) else 0,
         1 if (hits["need"] or explicit_source) else 0, 1 if HARD_RE.search(text) else 0,
         " ".join(keywords(doc["title"], (doc["excerpt"] or "")[:400], n=20, title_weight=3)), now_iso()),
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


def analyze_pending(conn):
    sources = {r["id"]: r for r in conn.execute("SELECT * FROM sources")}
    docs = conn.execute("SELECT * FROM documents WHERE analyzed = 0 ORDER BY id").fetchall()
    produced = 0
    for doc in docs:
        src = sources.get(doc["source_id"])
        lang = detect_language(f"{doc['title']}. {doc['excerpt'] or ''}")
        conn.execute("UPDATE documents SET language = ?, country = COALESCE(country, ?) WHERE id = ?",
                     (lang, (src["country"] if src else None), doc["id"]))
        doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc["id"],)).fetchone()
        if src is not None:
            fn = analyze_need if src["role"] == "needs" else analyze_solution
            produced += 1 if fn(conn, doc, src) else 0
        conn.execute("UPDATE documents SET analyzed = 1 WHERE id = ?", (doc["id"],))
    conn.commit()
    return produced
