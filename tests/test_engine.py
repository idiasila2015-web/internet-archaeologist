"""Tests hors ligne : extraction, déduplication, découverte, notation reproductible, publication."""

import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from archaeologist import collect, db, discover, export, text  # noqa: E402
from archaeologist.analyze import analyze_pending  # noqa: E402

NOW = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
SOURCES = [
    {"id": "needs_a", "name": "A", "type": "stackexchange", "role": "needs", "reliability": 0.8, "status": "active"},
    {"id": "needs_b", "name": "B", "type": "hn_algolia", "role": "needs", "reliability": 0.6, "status": "active"},
    {"id": "sols", "name": "S", "type": "github_search", "role": "solutions", "reliability": 0.7, "status": "active"},
]


def item(url, title, text_, author, days_ago=3, **kw):
    d = (NOW - dt.timedelta(days=days_ago)).isoformat()
    return dict(url=url, link=url, title=title, text=text_, author=author, published_at=d, **kw)


def fixture_db():
    conn = db.connect(":memory:")
    db.sync_sources(conn, SOURCES)
    collect.store(conn, "needs_a", [
        item("https://ex.org/1", "Is there a tool to sync inventory stock between Shopify stores?",
             "We run three shops and update inventory stock manually in spreadsheets. Too expensive tools. Would pay for this.", "alice"),
        item("https://ex.org/2", "Looking for an app to sync inventory stock across multiple Shopify stores",
             "Our small business wastes hours updating stock levels by hand for each store.", "bob"),
    ])
    collect.store(conn, "needs_b", [
        item("https://ex.org/3", "Ask HN: How do you manage inventory stock sync across several Shopify stores?",
             "Inventory stock never matches between our stores, it is a nightmare.", "carol"),
        item("https://ex.org/4", "Ask HN: Who is hiring? (December)", "Monthly thread", "whoishiring"),
        item("https://ex.org/5", "Ask HN: Favourite sci-fi novel?", "Just curious what you read.", "dave"),
    ])
    collect.store(conn, "sols", [
        item("https://github.com/x/stocksync", "x/stocksync",
             "Open source inventory stock sync for Shopify stores, multi store", "x", open_source=1, license="MIT"),
        item("https://github.com/y/recipes", "y/recipes", "A cooking recipe manager", "y", open_source=1),
        item("https://github.com/z/notes", "z/notes", "Markdown notes with sync and backup", "z", open_source=1),
        item("https://github.com/w/crm", "w/crm", "Simple CRM for freelancers with invoices", "w", open_source=1),
        item("https://github.com/v/blog", "v/blog", "Static blog generator with themes", "v", open_source=1),
    ])
    analyze_pending(conn)
    return conn


class TextTests(unittest.TestCase):
    def test_need_patterns_multilingual(self):
        self.assertGreater(text.match_signals("Existe-t-il un logiciel pour gérer les devis ?")["need"], 0)
        self.assertGreater(text.match_signals("Busco una herramienta para facturas")["need"], 0)
        self.assertGreater(text.match_signals("Gibt es eine Software für Rechnungen?")["need"], 0)
        self.assertGreater(text.match_signals("Is there a tool for invoices?")["need"], 0)
        self.assertEqual(text.match_signals("I love sunny weather")["need"], 0)

    def test_sector(self):
        self.assertEqual(text.sector_of("inventory for my shopify store"), "commerce")
        self.assertEqual(text.sector_of("je cherche un logiciel de facturation et comptabilité"), "b2b")
        self.assertEqual(text.sector_of("nice weather today"), "autre")

    def test_clean_html(self):
        self.assertEqual(text.clean_html("<p>Hello &amp; <b>world</b></p>"), "Hello & world")
        self.assertNotIn("<", text.clean_html("<script>x</script>ok"))


class PipelineTests(unittest.TestCase):
    def test_dedup_by_url_and_fingerprint(self):
        conn = fixture_db()
        n = collect.store(conn, "needs_a", [
            item("https://ex.org/1", "dup", "dup", "z"),  # même URL
            item("https://ex.org/99", "Is there a tool to sync inventory stock between Shopify stores?",
                 "We run three shops and update inventory stock manually in spreadsheets. Too expensive tools. Would pay for this.", "z"),
        ])
        self.assertEqual(n, 0)

    def test_noise_is_not_a_signal(self):
        conn = fixture_db()
        titles = {r[0] for r in conn.execute(
            "SELECT d.title FROM signals s JOIN documents d ON d.id = s.document_id")}
        self.assertFalse(any("hiring" in t_.lower() for t_ in titles))
        self.assertFalse(any("sci-fi" in t_.lower() for t_ in titles))
        self.assertEqual(len(titles), 3)

    def test_discovery_links_need_to_solution(self):
        conn = fixture_db()
        self.assertGreaterEqual(discover.discover(conn, NOW), 1)
        o = conn.execute("SELECT * FROM opportunities ORDER BY score DESC").fetchone()
        self.assertEqual(o["signal_count"], 3)
        self.assertEqual(o["status"], "corroborated")
        self.assertIn("commerce", json.loads(o["sectors"]))
        sols = conn.execute(
            "SELECT so.name FROM relations r JOIN solutions so ON so.id = r.to_id WHERE r.kind='addressed_by'").fetchall()
        self.assertEqual([s[0] for s in sols], ["stocksync"])
        self.assertEqual(o["kind"], "solution_to_adapt")
        breakdown = json.loads(o["breakdown"])
        self.assertEqual(len(breakdown), 8)
        self.assertAlmostEqual(sum(breakdown.values()), o["score"], places=1)
        self.assertLessEqual(o["score"], 100)

    def test_score_is_reproducible(self):
        a, b = fixture_db(), fixture_db()
        discover.discover(a, NOW)
        discover.discover(b, NOW)
        q = "SELECT id, score, breakdown FROM opportunities ORDER BY id"
        self.assertEqual([tuple(r) for r in a.execute(q)], [tuple(r) for r in b.execute(q)])
        discover.discover(a, NOW)  # relancer ne change rien
        self.assertEqual([tuple(r) for r in a.execute(q)], [tuple(r) for r in b.execute(q)])

    def test_export_only_publishes_with_evidence(self):
        conn = fixture_db()
        discover.discover(conn, NOW)
        with tempfile.TemporaryDirectory() as tmp:
            n = export.export(conn, tmp)
            with open(os.path.join(tmp, "opportunities.json"), encoding="utf-8") as f:
                opps = json.load(f)
            self.assertEqual(n, len(opps))
            for o in opps:
                self.assertTrue(o["evidence"])
                self.assertTrue(all(e["url"].startswith("http") for e in o["evidence"]))
            for name in ("stats", "needs", "radar", "engine"):
                self.assertTrue(os.path.exists(os.path.join(tmp, f"{name}.json")))

    def test_migrations_are_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.db")
            db.connect(path).close()
            conn = db.connect(path)
            cols = {r[1] for r in conn.execute("PRAGMA table_info(signals)")}
            self.assertIn("problem", cols)
            conn.close()

    def test_job_errors_are_logged_not_raised(self):
        conn = db.connect(":memory:")
        with db.Job(conn, "r1", "boom"):
            raise RuntimeError("test")
        row = conn.execute("SELECT status, error FROM jobs").fetchone()
        self.assertEqual(row["status"], "error")
        self.assertIn("RuntimeError", row["error"])


try:
    import numpy as np
except ImportError:  # hébergement minimal : seuls les tests du mode règles tournent
    np = None


class FakeEncoder:
    """Encodeur déterministe imitant l'échelle e5 : similarités tassées vers 0,8, plus fortes à thème égal."""
    TOPICS = {"inventory": 3, "stock": 3, "shopify": 3, "recipe": 4, "cooking": 4, "notes": 5, "crm": 6, "blog": 7}
    NEEDY = ("is there", "looking for", "how do you", "recommend", "existe", "busco", "wish", "alternative")

    def encode(self, texts, normalize_embeddings=True, batch_size=64):
        out = []
        for t in texts:
            low = t.lower()
            v = np.zeros(10, dtype=np.float32)
            v[0] = 1.0                                   # composante commune (anisotropie de e5)
            if any(k in low for k in self.NEEDY) or "need" in low or "?" in low:
                v[1] = 0.35                              # « demande »
            else:
                v[2] = 0.35                              # « discussion »
            topics = {i for w, i in self.TOPICS.items() if w in low}
            for i in topics or {8}:
                v[i] = 0.30 / len(topics or {8})
            out.append(v / np.linalg.norm(v))
        return np.array(out)


@unittest.skipIf(np is None, "numpy absent")
class SemanticTests(unittest.TestCase):
    def semantic_db(self):
        from archaeologist.semantic import Semantic, embed_pending
        conn = db.connect(":memory:")
        db.sync_sources(conn, SOURCES)
        conn2 = fixture_db()  # mêmes documents, puis réanalyse sémantique
        for r in conn2.execute("SELECT * FROM documents"):
            conn.execute(
                "INSERT INTO documents(id, source_id, url, link, title, excerpt, author, published_at, collected_at,"
                " fingerprint, popularity, license, open_source) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (r["id"], r["source_id"], r["url"], r["link"], r["title"], r["excerpt"], r["author"], r["published_at"],
                 r["collected_at"], r["fingerprint"], r["popularity"], r["license"], r["open_source"]))
        conn.commit()
        sem = Semantic(FakeEncoder(), name="fake-e5")
        self.assertEqual(embed_pending(conn, sem), conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0])
        self.assertEqual(embed_pending(conn, sem), 0)  # deuxième passage : rien à recalculer
        analyze_pending(conn)
        return conn

    def test_semantic_need_filter_and_method(self):
        conn = self.semantic_db()
        rows = conn.execute("SELECT d.title, s.method FROM signals s JOIN documents d ON d.id = s.document_id").fetchall()
        titles = [r[0].lower() for r in rows]
        self.assertFalse(any("sci-fi" in t_ or "hiring" in t_ for t_ in titles))
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r[1] == "semantic" for r in rows))

    def test_semantic_discovery(self):
        conn = self.semantic_db()
        discover.discover(conn, NOW)
        o = conn.execute("SELECT * FROM opportunities ORDER BY score DESC").fetchone()
        self.assertEqual(o["signal_count"], 3)
        self.assertEqual(json.loads(o["explanation"])["match_mode"], "semantic")
        sols = conn.execute(
            "SELECT so.name FROM relations r JOIN solutions so ON so.id = r.to_id WHERE r.kind='addressed_by'").fetchall()
        self.assertEqual([s[0] for s in sols], ["stocksync"])

    def test_reanalysis_when_model_returns(self):
        from archaeologist.analyze import reanalyze_needs_semantically
        from archaeologist.semantic import Semantic, embed_pending
        conn = fixture_db()  # analysé par règles seules
        self.assertTrue(all(r[0] == "rules" for r in conn.execute("SELECT method FROM signals")))
        embed_pending(conn, Semantic(FakeEncoder(), name="fake-e5"))
        self.assertGreater(reanalyze_needs_semantically(conn), 0)
        analyze_pending(conn)
        self.assertTrue(all(r[0] == "semantic" for r in conn.execute("SELECT method FROM signals")))
        self.assertEqual(reanalyze_needs_semantically(conn), 0)  # pas de boucle

    def test_disabled_model_falls_back(self):
        from archaeologist import semantic
        os.environ["SEMANTIC_DISABLED"] = "1"
        try:
            self.assertIsNone(semantic.load())
        finally:
            del os.environ["SEMANTIC_DISABLED"]


if __name__ == "__main__":
    unittest.main()
