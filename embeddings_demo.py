from sentence_transformers import SentenceTransformer
import numpy as np


# 1. Carichiamo il modello
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)


# 2. Creiamo il nostro piccolo database testuale
documents = [
    "Per ottenere un rimborso devi compilare il modulo di richiesta.",
    "Per modificare la password devi accedere alle impostazioni.",
    "Le spedizioni vengono consegnate entro cinque giorni lavorativi.",
    "Il cliente può richiedere la restituzione dei soldi per un acquisto."
]


# 3. Convertiamo i documenti in embeddings
document_embeddings = model.encode(
    documents,
    normalize_embeddings=True
)


# 4. Definiamo una domanda
query = "Qual è la procedura per ottenere un rimborso?"


# 5. Convertiamo anche la domanda in embedding
query_embedding = model.encode(
    query,
    normalize_embeddings=True
)


# 6. Calcoliamo la similarità coseno
similarities = np.dot(
    document_embeddings,
    query_embedding
)


# 7. Ordiniamo i risultati dal più pertinente
ranked_results = np.argsort(similarities)[::-1]


# 8. Stampiamo i risultati
print("\nQUERY:", query)
print("\nRISULTATI:\n")

for index in ranked_results:

    print(f"Score: {similarities[index]:.4f}")
    print(f"Documento: {documents[index]}")
    print("-" * 60)
