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


def rewrite_query(query: str, history: list[tuple[str, str]]) -> str:
    # Usiamo solo le domande precedenti dell'utente, non le risposte
    # dell'assistente: sono lunghe, piene di dettagli secondari e - non
    # essendo generate a temperature bassa - cambiano leggermente a ogni
    # esecuzione. Il riferimento di un pronome ("lo", "quello") di solito
    # si trova già nella domanda precedente, più corta e stabile.
    previous_questions = [content for role, content in history if role == "utente"]
    history_text = "\n".join(f"utente: {q}" for q in previous_questions)

    prompt = f"""Il tuo compito è SOLO riscrivere l'ultima domanda dell'utente
come una domanda autonoma e completa, comprensibile anche senza leggere la
conversazione. Usa la cronologia solo per capire a cosa si riferiscono
pronomi o riferimenti impliciti (es. "lo", "quello", "quel caso").

NON rispondere alla domanda. Restituisci SOLO la domanda riscritta, senza
spiegazioni, premesse o altro testo.

Se l'ultima domanda è già autonoma e chiara di per sé, restituiscila
invariata.

Cronologia della conversazione:
{history_text}

Ultima domanda: {query}

Domanda riscritta:"""

    return _llm.generate(prompt, temperature=0.1).strip()


def ask(query: str, history: list[tuple[str, str]] | None = None, n_results: int = 3) -> dict:
    if not history:
        search_query = query
    else:
        search_query = rewrite_query(query, history)

    query_embedding = _model.encode(search_query, normalize_embeddings=True)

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

Domanda: {search_query}
"""

    answer = _llm.generate(prompt)

    sources = [
        {"document": doc, "distance": dist}
        for doc, dist in zip(documents, distances)
    ]

    return {"answer": answer, "sources": sources}
