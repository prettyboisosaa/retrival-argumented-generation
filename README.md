# ai-chatbot

Progetto di apprendimento sui concetti fondamentali dell'AI applicata ai
chatbot: embeddings, retrieval semantico, database vettoriali e RAG
(Retrieval Augmented Generation), fino a un sistema RAG completo con
backend web.

## Struttura del progetto

- **`main.py`** — chiama un modello LLM locale (via [Ollama](https://ollama.com)) e genera una risposta a una domanda. Contiene la classe `LocalLLM`, riusata dal resto del progetto.
- **`embeddings_demo.py`** — dimostra la ricerca semantica di base: trasforma un piccolo set di frasi e una query in embeddings con `sentence-transformers`, poi le ordina per similarità coseno (senza database vettoriale, solo con `numpy`).
- **`KNOWLEDGE-BASE-RAG.md`** — la knowledge base reale del progetto Gestionale Anitia, scritta a sezioni (`###`) pensate per essere ciascuna un chunk a sé.
- **`ingest.py`** — script di **ingestion**: legge `KNOWLEDGE-BASE-RAG.md`, lo spezza in chunk (uno per sezione `###`), calcola gli embeddings e li carica nel database vettoriale persistente (ChromaDB, cartella `chroma_db/`). Va eseguito una volta, e di nuovo ogni volta che il contenuto di `KNOWLEDGE-BASE-RAG.md` cambia.
- **`rag_core.py`** — la logica RAG condivisa: carica modello di embedding, collection di Chroma e `LocalLLM` una sola volta, ed espone una funzione `ask(query)` che fa retrieval + controllo di pertinenza + generazione.
- **`rag_demo.py`** — versione da riga di comando del RAG: chiede una domanda da tastiera, usa `rag_core.ask()` e stampa risposta e documenti recuperati.
- **`app.py`** — backend web (FastAPI) che espone lo stesso `rag_core.ask()` via HTTP, più la pagina `static/index.html` per interrogarlo dal browser.
- **`static/index.html`** — pagina web minimale di test per interrogare il backend (verrà sostituita con un design definitivo).
- **`chroma_db/`** — cartella generata automaticamente da Chroma per salvare il database vettoriale su disco. Non va scritta a mano né versionata; si ricrea con `ingest.py`.

## Requisiti

- Python 3.14
- Su Windows: **Microsoft Visual C++ Redistributable 2015-2022 (x64)**, versione recente — necessario perché `torch` richiede `VCRUNTIME140_THREADS.dll`. Se manca, l'import di `torch`/`sentence_transformers` fallisce con `OSError: [WinError 126] ... shm.dll`. Si scarica da `https://aka.ms/vs/17/release/vc_redist.x64.exe`.
- [Ollama](https://ollama.com) installato e in esecuzione in locale, con il modello `qwen2.5:3b` già scaricato (`ollama pull qwen2.5:3b`). Serve per `main.py`, `rag_demo.py` e `app.py`.

## Setup

Il progetto usa un virtualenv in `.venv`. Attivarlo prima di installare o eseguire qualsiasi script:

```powershell
.venv\Scripts\activate
```

Installare le dipendenze:

```powershell
pip install requests sentence-transformers torch numpy chromadb fastapi uvicorn
```

Assicurarsi che Ollama sia in esecuzione in background (si avvia da solo all'installazione su Windows; altrimenti lanciare `ollama serve`).

## Preparare la knowledge base (ingestion)

Prima di usare `rag_demo.py` o `app.py`, va creato il database vettoriale a partire da `KNOWLEDGE-BASE-RAG.md`:

```powershell
python ingest.py
```

Da rilanciare ogni volta che si modifica `KNOWLEDGE-BASE-RAG.md`, perché il database vettoriale (`chroma_db/`) non si aggiorna da solo.

## Uso

**Chat con un LLM locale (senza RAG):**

```powershell
python main.py
```

Modifica la domanda o il modello direttamente in `main.py` (variabili `question` e `model`).

**Ricerca semantica di base (embeddings):**

```powershell
python embeddings_demo.py
```

Modifica l'elenco `documents` e la `query` in `embeddings_demo.py` per provare altri testi.

**RAG da riga di comando:**

```powershell
python rag_demo.py
```

Chiede una domanda da tastiera, recupera i chunk più pertinenti da Chroma e genera una risposta con l'LLM.

**Avviare il backend web:**

```powershell
python -m uvicorn app:app --port 8000
```

Poi apri **http://localhost:8000** nel browser: trovi una pagina con un campo di testo per fare domande, che chiama l'endpoint `POST /ask` del backend.

Per sviluppo, si può aggiungere `--reload` al comando per far ripartire automaticamente il server quando si modifica un file `.py`:

```powershell
python -m uvicorn app:app --port 8000 --reload
```

**Fermare il backend:**

Premere `CTRL+C` nel terminale in cui è in esecuzione `uvicorn`. Se il terminale non è raggiungibile (es. processo rimasto in background), trovare e terminare il processo su Windows:

```powershell
netstat -ano | findstr :8000
taskkill /PID <pid_trovato> /F
```

## Note

- Eseguire sempre gli script con il Python del virtualenv (`.venv\Scripts\python.exe`), non con un Python di sistema: altrimenti i pacchetti installati non vengono trovati.
- Il primo avvio che usa `sentence-transformers` scarica il modello `all-MiniLM-L6-v2` da Hugging Face e lo mette in cache; richiede una connessione internet la prima volta.
- `ingest.py` usa `get_or_create_collection`: se lo rilanci più volte senza cancellare `chroma_db/`, i chunk con lo stesso id vengono semplicemente sovrascritti, non duplicati.
- `rag_demo.py` e `app.py` usano invece `get_collection`: se `chroma_db/` non esiste ancora (ingestion non fatta), falliscono con un errore esplicito invece di partire con un database vuoto — è voluto, per non confondere "nessun risultato" con "non ho fatto l'ingestion".
- La soglia di distanza sotto cui il sistema RAG risponde "non ho abbastanza contesto" è in `rag_core.py` (`DISTANCE_THRESHOLD`): più bassa = più severo nel rifiutare domande fuori tema, più alta = più permissivo (ma rischia più allucinazioni).
