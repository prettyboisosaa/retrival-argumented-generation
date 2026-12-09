from sentence_transformers import SentenceTransformer
from main import LocalLLM
import chromadb

# Caricati una sola volta, all'importazione del modulo: sia il server
# web sia lo script da riga di comando li riusano invece di ricaricarli
# ad ogni domanda.
_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
_chroma_client = chromadb.PersistentClient(path="./chroma_db")
_collection = _chroma_client.get_collection(name="gestionale_anitia_kb")
_llm = LocalLLM(model="qwen2.5:3b")

DISTANCE_THRESHOLD = 0.90


def chunk_count() -> int:
    return _collection.count()


def ask(query: str, n_results: int = 3) -> dict:
    query_embedding = _model.encode(query, normalize_embeddings=True)

    results = _collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=n_results,
    )

    documents = results["documents"][0]
    distances = results["distances"][0]

    if distances[0] > DISTANCE_THRESHOLD:
        return {
            "answer": "Non ho abbastanza contesto per rispondere a questa domanda.",
            "sources": [],
        }

    context = "\n".join(documents)

    prompt = f"""Rispondi alla domanda usando SOLO le informazioni nel contesto qui sotto.
Se il contesto non contiene la risposta, dillo esplicitamente invece di inventare.

Contesto:
{context}

Domanda: {query}
"""

    answer = _llm.generate(prompt)

    sources = [
        {"document": doc, "distance": dist}
        for doc, dist in zip(documents, distances)
    ]

    return {"answer": answer, "sources": sources}
