import re

from sentence_transformers import SentenceTransformer
import chromadb


# ============================================================
# PASSO 1 — Leggere il documento
# ============================================================

with open("KNOWLEDGE-BASE-RAG.md", encoding="utf-8") as f:
    text = f.read()


# ============================================================
# PASSO 2 — Chunking
# Il file è scritto apposta per essere spezzato lungo i titoli
# di terzo livello ("### ..."): ogni sezione è un chunk autosufficiente.
# ============================================================

# Togliamo le righe dei titoli di secondo livello ("## 2. Permessi e sicurezza"):
# servono solo a organizzare l'indice del documento, non aggiungono
# conoscenza — e altrimenti finirebbero appese in coda al chunk precedente.
text_without_section_titles = re.sub(r"\n## .+\n", "\n", text)

# re.split con una "lookahead" (?=...): spezza il testo PRIMA di ogni riga
# che inizia con "### ", senza consumare quella riga (resta nel pezzo
# successivo, come inizio del chunk).
raw_chunks = re.split(r"\n(?=### )", text_without_section_titles)

# Il primo pezzo è l'introduzione del file (parla del file stesso, non
# del gestionale): lo scartiamo tenendo solo i pezzi che iniziano
# davvero con un titolo di terzo livello.
chunks = [c.strip() for c in raw_chunks if c.strip().startswith("### ")]

print(f"Trovati {len(chunks)} chunk.")
print("\nPrimo chunk:\n" + "-" * 60)
print(chunks[0])
print("-" * 60)


# ============================================================
# PASSO 3 — Embedding dei chunk
# ============================================================

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# TODO: scrivi tu questa riga, come già fatto in rag_demo.py.
# Trasforma la lista "chunks" in una matrice di embedding con model.encode(...)
# (ricordati normalize_embeddings=True).

chunks_embeddings = model.encode(chunks, normalize_embeddings=True)


# ============================================================
# PASSO 4 — Caricamento su ChromaDB
# Usiamo una collection NUOVA e diversa da "gestionale_faq" (quella
# del vecchio esperimento con le 10 frasi), per non mischiare i dati.
# ============================================================

chroma_client = chromadb.PersistentClient(path="./chroma_db")
collection = chroma_client.get_or_create_collection(name="gestionale_anitia_kb")

# TODO: scrivi tu questa parte, come già fatto in rag_demo.py.
# Inserisci i chunk nella collection con collection.add(...):
#   ids=        un id univoco per chunk, es. [str(i) for i in range(len(chunks))]
#   documents=  la lista "chunks"
#   embeddings= "chunk_embeddings", convertita con .tolist()

collection.add(
      ids=[str(i) for i in range(len(chunks))],
      documents=chunks,
      embeddings=chunks_embeddings.tolist(),
  )

print("\nIngestion completata.")
