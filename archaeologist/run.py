"""Point d'entrée du moteur autonome : collecte → analyse → découverte → notation → publication.

Usage : python -m archaeologist.run [--db data/archaeologist.db] [--out site/data] [--force] [--no-collect]
Chaque étape est journalisée (table jobs) ; une erreur sur une source n'arrête pas les autres.
"""

import argparse
import datetime as dt
import json
import os
import uuid

from .analyze import analyze_pending, reanalyze_needs_semantically
from .collect import due, run_source
from .db import Job, connect, now_iso, set_meta, sync_sources
from .discover import discover
from .export import export
from .llm import enrich
from .semantic import embed_pending, load

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RETENTION_DAYS = 180


def retention(conn):
    """Supprime les documents anciens qui ne servent de preuve à aucune opportunité."""
    limit = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=RETENTION_DAYS)).isoformat()
    old = [r[0] for r in conn.execute(
        "SELECT id FROM documents WHERE published_at < ? AND id NOT IN (SELECT document_id FROM evidence)", (limit,))]
    for i in range(0, len(old), 500):
        chunk = old[i:i + 500]
        marks = ",".join("?" * len(chunk))
        conn.execute(f"DELETE FROM signals WHERE document_id IN ({marks})", chunk)
        conn.execute(f"DELETE FROM solutions WHERE document_id IN ({marks})", chunk)
        conn.execute(f"DELETE FROM documents WHERE id IN ({marks})", chunk)
    conn.execute("DELETE FROM jobs WHERE started_at < ?", (limit,))
    conn.commit()
    return len(old)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "archaeologist.db"))
    ap.add_argument("--out", default=os.path.join(ROOT, "site", "data"))
    ap.add_argument("--sources", default=os.path.join(ROOT, "config", "sources.json"))
    ap.add_argument("--force", action="store_true", help="ignorer la fréquence des sources")
    ap.add_argument("--no-collect", action="store_true", help="réanalyser sans rien télécharger")
    ap.add_argument("--no-semantic", action="store_true", help="mode règles seules (sans e5)")
    args = ap.parse_args(argv)

    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    conn = connect(args.db)
    with open(args.sources, encoding="utf-8-sig") as f:
        cfgs = {c["id"]: c for c in json.load(f)}
    sync_sources(conn, cfgs.values())
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M") + "-" + uuid.uuid4().hex[:4]
    print(f"Exécution {run_id}")

    if not args.no_collect:
        for src in conn.execute("SELECT * FROM sources ORDER BY id").fetchall():
            if not due(src, args.force):
                continue
            status, count, error = "ok", 0, None
            with Job(conn, run_id, f"collect:{src['id']}") as job:
                try:
                    count = run_source(conn, src, cfgs[src["id"]])
                    job.items = count
                except Exception as e:  # noqa: BLE001 — journalisé puis relancé pour le job
                    status, error = "error", f"{type(e).__name__}: {e}"[:300]
                    raise
                finally:
                    conn.execute(
                        "UPDATE sources SET last_run=?, last_status=?, last_count=?, last_error=? WHERE id=?",
                        (now_iso(), status, count, error, src["id"]))
                    conn.commit()
            print(f"  collecte {src['id']}: {status} (+{count})")

    sem = None if args.no_semantic else load()
    set_meta(conn, "analysis_mode", {"semantic": sem is not None, "model": sem.name if sem else None})
    if sem is not None:
        with Job(conn, run_id, "embed") as job:
            job.items = embed_pending(conn, sem)
            print(f"  vecteurs e5 : {job.items} nouveaux documents")
        with Job(conn, run_id, "reanalyze") as job:
            job.items = reanalyze_needs_semantically(conn)
            if job.items:
                print(f"  {job.items} besoins analysés par règles seules réévalués avec e5")

    with Job(conn, run_id, "analyze") as job:
        job.items = analyze_pending(conn)
        print(f"  analyse : {job.items} signaux/solutions")
    with Job(conn, run_id, "understand") as job:
        job.items = enrich(conn)
        print(f"  compréhension IA : {job.items} documents")
    with Job(conn, run_id, "discover") as job:
        job.items = discover(conn)
        print(f"  découverte : {job.items} opportunités")
    with Job(conn, run_id, "retention") as job:
        job.items = retention(conn)
    set_meta(conn, "last_run", {"run_id": run_id, "at": now_iso()})
    with Job(conn, run_id, "export") as job:
        job.items = export(conn, args.out)
        print(f"  publication : {job.items} opportunités")
    conn.execute("VACUUM")
    conn.close()


if __name__ == "__main__":
    main()
