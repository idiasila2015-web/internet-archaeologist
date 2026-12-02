"""Base SQLite : schéma (modèle de données de la spécification, section 6) et utilitaires."""

import datetime as dt
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY, name TEXT, type TEXT, role TEXT, url TEXT,
    language TEXT, country TEXT, terms TEXT, frequency_hours INTEGER,
    reliability REAL, status TEXT,
    last_run TEXT, last_status TEXT, last_count INTEGER, last_error TEXT
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    title TEXT, excerpt TEXT, author TEXT,
    language TEXT, country TEXT,
    published_at TEXT, collected_at TEXT,
    fingerprint TEXT NOT NULL UNIQUE,
    popularity REAL DEFAULT 0,
    link TEXT,
    license TEXT,
    open_source INTEGER DEFAULT 0,
    analyzed INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_documents_source ON documents(source_id, published_at);

CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL UNIQUE,
    kind TEXT, sector TEXT, intensity REAL, money INTEGER, clarity INTEGER,
    hard INTEGER DEFAULT 0, keywords TEXT, created_at TEXT
);

CREATE TABLE IF NOT EXISTS solutions (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL UNIQUE,
    name TEXT, description TEXT, category TEXT, url TEXT,
    license TEXT, open_source INTEGER, language TEXT, country TEXT,
    keywords TEXT, popularity REAL, created_at TEXT
);

CREATE TABLE IF NOT EXISTS opportunities (
    id TEXT PRIMARY KEY, title TEXT, kind TEXT, theme TEXT,
    sectors TEXT, languages TEXT, countries TEXT,
    score REAL, breakdown TEXT, confidence TEXT, status TEXT,
    explanation TEXT, risks TEXT, test TEXT,
    signal_count INTEGER, independent_count INTEGER,
    first_seen TEXT, verified_at TEXT, scoring_version TEXT
);

CREATE TABLE IF NOT EXISTS opportunity_history (
    id TEXT PRIMARY KEY, first_seen TEXT, best_score REAL
);

CREATE TABLE IF NOT EXISTS relations (
    id INTEGER PRIMARY KEY, opportunity_id TEXT,
    from_type TEXT, from_id INTEGER, kind TEXT, to_type TEXT, to_id INTEGER,
    score REAL, shared_terms TEXT
);

CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY, opportunity_id TEXT, document_id INTEGER,
    role TEXT, url TEXT, title TEXT, excerpt TEXT, date TEXT, source_id TEXT
);

CREATE TABLE IF NOT EXISTS embeddings (
    document_id INTEGER PRIMARY KEY, model TEXT, vec BLOB, need_score REAL
);

CREATE TABLE IF NOT EXISTS patterns (
    id TEXT PRIMARY KEY, description TEXT, method TEXT, version TEXT,
    status TEXT, performance TEXT
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY, opportunity_id TEXT, user_hash TEXT,
    value INTEGER, comment TEXT, created_at TEXT
);

CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY, hypothesis TEXT, method TEXT, metric TEXT,
    result TEXT, decision TEXT, created_at TEXT
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY, run_id TEXT, step TEXT, status TEXT,
    started_at TEXT, finished_at TEXT, items INTEGER, error TEXT
);
"""

PATTERNS = [
    ("need_without_solution", "Besoin répété sans solution correspondante trouvée", "clustering TF-IDF + absence de solution au-dessus du seuil"),
    ("solution_to_adapt", "Projet open source pouvant répondre à un besoin observé", "similarité besoin ↔ solution open source"),
    ("geographic_gap", "Solution dans une langue/un marché, besoin dans un autre", "similarité + langues différentes"),
    ("cross_sector", "Même problème observé dans plusieurs secteurs", "cluster couvrant ≥ 2 secteurs pilotes"),
    ("improve_existing", "Besoin mal servi malgré des solutions existantes", "similarité modérée + signaux de frustration"),
]


# Migrations additives : (table, colonne, définition). Appliquées si la colonne manque.
MIGRATIONS = [
    ("documents", "enriched", "INTEGER DEFAULT 0"),
    ("documents", "semantic_done", "INTEGER DEFAULT 0"),
    ("signals", "problem", "TEXT"),
    ("signals", "persona", "TEXT"),
    ("signals", "method", "TEXT DEFAULT 'rules'"),
]


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    for table, col, definition in MIGRATIONS:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if col not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
    for pid, desc, method in PATTERNS:
        conn.execute(
            "INSERT OR IGNORE INTO patterns(id, description, method, version, status) VALUES (?,?,?,?,?)",
            (pid, desc, method, "1", "active"),
        )
    conn.commit()
    return conn


def sync_sources(conn, sources):
    """Le registre des sources (config/sources.json) fait foi ; l'état d'exécution est conservé."""
    ids = []
    for s in sources:
        ids.append(s["id"])
        conn.execute(
            """INSERT INTO sources(id, name, type, role, url, language, country, terms, frequency_hours, reliability, status)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET name=excluded.name, type=excluded.type, role=excluded.role,
                 url=excluded.url, language=excluded.language, country=excluded.country, terms=excluded.terms,
                 frequency_hours=excluded.frequency_hours, reliability=excluded.reliability, status=excluded.status""",
            (s["id"], s["name"], s["type"], s["role"], s.get("url"), s.get("language"), s.get("country"),
             s.get("terms"), s.get("frequency_hours", 24), s.get("reliability", 0.5), s.get("status", "active")),
        )
    if ids:
        conn.execute(
            f"UPDATE sources SET status='removed' WHERE id NOT IN ({','.join('?' * len(ids))})", ids
        )
    conn.commit()


class Job:
    """Journalisation d'une étape : chaque étape est tracée, et une erreur n'arrête pas les suivantes."""

    def __init__(self, conn, run_id, step):
        self.conn, self.run_id, self.step = conn, run_id, step
        self.items = 0

    def __enter__(self):
        cur = self.conn.execute(
            "INSERT INTO jobs(run_id, step, status, started_at) VALUES (?,?,?,?)",
            (self.run_id, self.step, "running", now_iso()),
        )
        self.id = cur.lastrowid
        self.conn.commit()
        return self

    def __exit__(self, exc_type, exc, tb):
        status = "ok" if exc is None else "error"
        err = None if exc is None else f"{exc_type.__name__}: {exc}"[:500]
        self.conn.execute(
            "UPDATE jobs SET status=?, finished_at=?, items=?, error=? WHERE id=?",
            (status, now_iso(), self.items, err, self.id),
        )
        self.conn.commit()
        if exc is not None:
            print(f"[{self.step}] ERREUR : {err}")
        return True  # l'erreur est journalisée, le moteur continue


def set_meta(conn, key, value):
    conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?,?)", (key, json.dumps(value)))
    conn.commit()


def get_meta(conn, key, default=None):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default
