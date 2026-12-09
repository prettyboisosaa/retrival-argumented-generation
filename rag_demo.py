from sentence_transformers import SentenceTransformer
from main import LocalLLM
import chromadb
import numpy as np


# ============================================================
# PASSO 1 — Knowledge base
# Le frasi che il nostro sistema RAG deve conoscere.
# Fonte: Analisi_funzionale_gestionale.pdf
# ============================================================
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

documents = [
    "L'Amministratore crea i progetti e assegna a ciascuno un Project Manager responsabile.",
    "Il Project Manager assegna uno o più dipendenti alle task dei propri progetti.",
    "Il Dipendente può aggiornare lo stato delle proprie task tra Da fare, In corso e Completata.",
    "Il recupero password avviene tramite un link inviato via email, valido per un tempo limitato.",
    "L'account viene bloccato temporaneamente dopo un numero configurabile di tentativi di accesso falliti.",
    "Gli utenti possono accedere anche con JumpCloud tramite protocollo OIDC o SAML 2.0.",
    "Un progetto può avere stato Bozza, Attivo o Chiuso.",
    "L'Amministratore può sostituire il PM di un progetto: il nuovo PM eredita task e assegnazioni.",
    "Utenti, progetti e assegnazioni non vengono mai cancellati fisicamente, ma solo disattivati.",
    "Lo sviluppo del gestionale procede in tre release: login e GUI per ruolo, allocazione progetti, task e allocazione dipendenti.",
]


# ============================================================
# PASSO 2 — Indicizzazione
# Carichiamo il modello di embedding e trasformiamo UNA VOLTA
# tutti i documenti in vettori numerici.
# ==========================================================

# TODO: scrivi tu questa riga.
# Devi trasformare la lista "documents" in embedding, con model.encode(...).
# Suggerimento: guarda come l'hai già fatto in embeddings_demo.py per i documenti
# (non per la query) e ricordati normalize_embeddings=True.


document_embeddings = model.encode(documents, normalize_embeddings=True)


# ============================================================
# PASSO 2b — Database vettoriale
# Al posto di tenere gli embedding in una variabile Python,
# li salviamo in un database persistente su disco (Chroma).
# ============================================================

# Il client gestisce il database: qui dice a Chroma di salvarlo
# nella cartella "chroma_db" dentro questo progetto, invece di
# tenerlo solo in memoria (così sopravvive ai riavvii dello script).
chroma_client = chromadb.PersistentClient(path="./chroma_db")

# La collection è come una "tabella": un contenitore di vettori + testi + id.
# get_or_create_collection: se non esiste la crea, se esiste la riusa.
collection = chroma_client.get_or_create_collection(name="gestionale_faq")

# TODO: scrivi tu questa riga.
# Devi inserire i documenti nella collection con collection.add(...).
# Il metodo si aspetta:
#   ids=        lista di id univoci (stringhe), uno per documento
#               (es. [str(i) for i in range(len(documents))])
#   documents=  la lista "documents"
#   embeddings= i vettori calcolati sopra, ma come lista di liste
#               (document_embeddings.tolist())

collection.add(
      ids=[str(i) for i in range(len(documents))],
      documents=documents,
      embeddings=document_embeddings.tolist(),
  )

query = input(">>>")

query_embedding = model.encode(query, normalize_embeddings=True)

# TODO: scrivi tu questa riga.
# Devi interrogare la collection con collection.query(...).
# Il metodo si aspetta:
#   query_embeddings=  la query, come lista di liste ([query_embedding.tolist()])
#   n_results=         quanti risultati vuoi (es. 3)
# Salva il risultato in una variabile, es. "results".
results = collection.query(query_embeddings=[query_embedding.tolist()],n_results=3)
# Nota: Chroma per default misura la "distanza" (più bassa = più simile),
# non la "similarità" (più alta = più simile) come facevi con np.dot.
for doc, distance in zip(results["documents"][0], results["distances"][0]):
    print(f"Distanza: {distance:.4f}")
    print(f"Documento: {doc}")
    print("-" * 60)


# ============================================================
# PASSO 5 — Prompt aumentato
# Uniamo il contesto recuperato da Chroma alla domanda originale
# in un unico prompt per l'LLM.
# ============================================================

context = "\n".join(results["documents"][0])

# TODO: scrivi tu questa parte.
# Costruisci una stringa "prompt" (es. con una f-string multi-riga,
# tra triple virgolette """ ... """) che contenga:
#   - il contesto recuperato (variabile "context")
#   - la domanda originale dell'utente (variabile "query")
#   - un'istruzione che dica all'LLM di rispondere SOLO usando il
#     contesto, e di dirlo esplicitamente se il contesto non basta
#     a rispondere.

prompt = f"""Rispondi alla domanda usando SOLO le informazioni nel contesto qui sotto.
Se il contesto non contiene la risposta, dillo esplicitamente invece di inventare.

Contesto:
{context}

Domanda: {query}
"""

if(results["distances"][0][0] > 0.8):
    answer= "non ho abbastanza contesto per rispondere a questa domanda"

else:
    llm = LocalLLM(model="qwen2.5:3b")

    answer = llm.generate(prompt)

print("\nRISPOSTA:")
print(answer)