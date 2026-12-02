"""Analyse sémantique multilingue avec multilingual-e5-small (licence MIT), exécutée sur le runner GitHub.

Gratuit : modèle téléchargé depuis Hugging Face (mis en cache par le workflow), calcul sur CPU, aucune clé ni API.
Optionnel : si la bibliothèque ou le modèle manque, `load()` renvoie None et le moteur reste en mode règles.

Rôles :
1. vecteur de sens (384 dimensions) pour chaque document → regroupement des besoins et rapprochement besoin ↔ solution
   y compris entre langues différentes ;
2. score « besoin » zéro-shot : proximité avec des exemples de demandes moins proximité avec des exemples de discussion.
"""

import os
import time

MODEL_NAME = os.environ.get("SEMANTIC_MODEL", "intfloat/multilingual-e5-small")
BATCH = 64
TEXT_CHARS = 300

# Exemples types (multilingues) servant de repères ; calibrés le 02/12/2026 sur ~1 250 messages réels.
NEED_PROTOTYPES = [
    "Is there a tool or software that can do this for me?",
    "I am looking for an app to manage this task in my small business.",
    "What software do you recommend for invoicing and accounting?",
    "I wish there was a service that solved this problem, I would pay for it.",
    "How do you manage inventory, customers or orders? We still do it by hand in spreadsheets.",
    "Any alternative to this expensive product that does the same job?",
    "Existe-t-il un logiciel pour gérer mes factures et mon stock ?",
    "Busco una herramienta para automatizar esta tarea en mi empresa.",
]
NOT_NEED_PROTOTYPES = [
    "I disagree with your opinion about this article.",
    "This is an interesting story about history and science.",
    "Here is my analysis of the news, the economy and politics.",
    "I built this project over the weekend, feedback welcome.",
    "Funny anecdote about my personal life.",
    "The author makes a good point but the conclusion is wrong.",
    "This company will fail because of its bad management.",
    "Who is hiring? Post your job offers here.",
]

# Seuils (similarité cosinus e5 : valeurs tassées entre ~0,75 et 1).
NEED_KEEP_WITH_RULES = 0.01      # un motif de règle est confirmé si le score besoin dépasse ce seuil
NEED_KEEP_EXPLICIT = 0.0         # sources où chaque message est une demande (Software Recommendations)
NEED_ALONE = 0.035               # e5 seul suffit au-delà (≈ 15 % des messages les plus « demandes »)
CLUSTER_SIM = 0.89               # même besoin
SOLUTION_SIM = 0.85              # solution candidate (avec en plus au moins un terme commun)
SOLUTION_FULL = 0.93             # correspondance considérée comme très forte


class Semantic:
    """Enveloppe autour d'un encodeur ayant la méthode encode(textes, normalize_embeddings=True, batch_size=…)."""

    def __init__(self, encoder, name=MODEL_NAME):
        import numpy as np
        self.np = np
        self.encoder = encoder
        self.name = name
        self.need_protos = self.encode(NEED_PROTOTYPES)
        self.not_protos = self.encode(NOT_NEED_PROTOTYPES)

    def encode(self, texts):
        vecs = self.encoder.encode(["query: " + t for t in texts], normalize_embeddings=True, batch_size=BATCH)
        return self.np.asarray(vecs, dtype=self.np.float32)

    def need_scores(self, vecs):
        return (vecs @ self.need_protos.T).max(axis=1) - (vecs @ self.not_protos.T).max(axis=1)


def load():
    if os.environ.get("SEMANTIC_DISABLED") == "1":
        print("  sémantique désactivée (SEMANTIC_DISABLED=1)")
        return None
    try:
        from sentence_transformers import SentenceTransformer
        t = time.time()
        model = SentenceTransformer(MODEL_NAME, device="cpu")
        sem = Semantic(model)
        print(f"  modèle {MODEL_NAME} chargé en {time.time() - t:.0f} s")
        return sem
    except Exception as e:  # noqa: BLE001 — toute panne = repli sur les règles
        print(f"  sémantique indisponible ({type(e).__name__}: {str(e)[:150]}) : mode règles")
        return None


def doc_text(title, excerpt):
    return f"{title or ''}. {(excerpt or '')[:TEXT_CHARS]}"


def embed_pending(conn, sem):
    """Calcule et stocke le vecteur (float16) et le score besoin des documents qui n'en ont pas encore."""
    np = sem.np
    conn.execute("DELETE FROM embeddings WHERE model != ?", (sem.name,))  # changement de modèle = recalcul
    rows = conn.execute(
        """SELECT d.id, d.title, d.excerpt FROM documents d
           LEFT JOIN embeddings e ON e.document_id = d.id
           WHERE e.document_id IS NULL ORDER BY d.id""").fetchall()
    for i in range(0, len(rows), 512):
        chunk = rows[i:i + 512]
        vecs = sem.encode([doc_text(r["title"], r["excerpt"]) for r in chunk])
        scores = sem.need_scores(vecs)
        conn.executemany(
            "INSERT OR REPLACE INTO embeddings(document_id, model, vec, need_score) VALUES (?,?,?,?)",
            [(r["id"], sem.name, vecs[k].astype(np.float16).tobytes(), round(float(scores[k]), 4))
             for k, r in enumerate(chunk)])
        conn.commit()
    return len(rows)


def load_vectors(conn, doc_ids):
    """{document_id: vecteur float32 normalisé} pour les documents qui ont un vecteur."""
    import numpy as np
    out = {}
    ids = list(doc_ids)
    for i in range(0, len(ids), 900):
        chunk = ids[i:i + 900]
        for r in conn.execute(
                f"SELECT document_id, vec FROM embeddings WHERE document_id IN ({','.join('?' * len(chunk))})", chunk):
            v = np.frombuffer(r["vec"], dtype=np.float16).astype(np.float32)
            n = float(np.linalg.norm(v)) or 1.0
            out[r["document_id"]] = v / n
    return out
