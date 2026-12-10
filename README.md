# ai-chatbot — Assistente RAG per il Gestionale Anitia

Assistente conversazionale locale basato su **RAG (Retrieval Augmented
Generation)**: risponde a domande sul funzionamento del Gestionale Anitia
attingendo a una knowledge base reale, recuperando i passaggi pertinenti
tramite ricerca semantica e generando la risposta con un LLM locale
(nessun dato esce dalla macchina, nessuna API a pagamento).

Il progetto è nato come percorso di apprendimento sui concetti fondamentali
dell'AI applicata ai chatbot (embeddings, retrieval, database vettoriali,
RAG, query rewriting) ed è cresciuto fino a un prototipo funzionante con
backend web e interfaccia React.

## Indice

- [Architettura](#architettura)
- [Struttura del repository](#struttura-del-repository)
- [Requisiti](#requisiti)
- [Setup](#setup)
- [Preparare la knowledge base (ingestion)](#preparare-la-knowledge-base-ingestion)
- [Uso](#uso)
- [Cosa è stato fatto](#cosa-è-stato-fatto)
- [Limiti noti e cosa migliorare](#limiti-noti-e-cosa-migliorare)

## Architettura

```
KNOWLEDGE-BASE-RAG.md
        │  ingest.py (chunking per sezione + embedding)
        ▼
   chroma_db/  (ChromaDB, persistente su disco)
        │
        │  query (ricerca semantica)
        ▼
   rag_core.py  ──  ask(query, history)
        │                 │
        │                 └── rewrite_query(): riformula domande di
        │                     follow-up ambigue usando la cronologia
        ▼
   LocalLLM (main.py)  ──  Ollama locale (qwen3.5:4b)
        │
        ├── rag_demo.py     → chat da riga di comando, con memoria
        └── app.py (FastAPI) → API HTTP
                 │
                 └── frontend/ (React + Tailwind) → interfaccia browser
```

Tutta l'elaborazione (embedding, retrieval, generazione) gira in locale:
l'unico servizio esterno è Hugging Face, usato solo per scaricare una volta
il modello di embedding in cache.

## Struttura del repository

| Percorso | Ruolo |
|---|---|
| `KNOWLEDGE-BASE-RAG.md` | Knowledge base reale del Gestionale Anitia, scritta a sezioni `###` pensate per essere ciascuna un chunk autosufficiente. |
| `ingest.py` | Script di **ingestion**: spezza il documento in chunk, calcola gli embedding, li carica su ChromaDB. Da rilanciare quando il documento cambia. |
| `rag_core.py` | Logica RAG condivisa: modello di embedding, collection Chroma e LLM caricati una sola volta; espone `ask()` (retrieval + controllo di pertinenza + generazione) e `rewrite_query()` (riscrittura conversazionale). |
| `main.py` | Classe `LocalLLM`: client minimale per l'API di Ollama, riusato da tutto il resto del progetto. |
| `rag_demo.py` | Chat RAG da riga di comando, con memoria della conversazione (loop multi-turno). |
| `app.py` | Backend web (FastAPI): `GET /stats`, `POST /ask`. |
| `frontend/` | Interfaccia utente: React + TypeScript + Tailwind CSS v4, mobile-first, ispirata al riferimento visivo in `design/`. |
| `embeddings_demo.py` | Demo didattica isolata: similarità coseno "a mano" con `numpy`, senza database vettoriale. Punto di partenza concettuale del progetto. |
| `design/` | Riferimento visivo (screenshot) usato per il design del frontend. |
| `static/index.html` | Pagina di test minimale usata prima di costruire il frontend React. **Superata**, mantenuta solo come fallback; candidata alla rimozione (vedi [Limiti noti](#limiti-noti-e-cosa-migliorare)). |
| `chroma_db/` | Database vettoriale generato da Chroma. Non va versionato né modificato a mano: si ricrea con `ingest.py`. |

## Requisiti

- Python 3.14
- Node.js 20+ e npm (per il frontend)
- Su Windows: **Microsoft Visual C++ Redistributable 2015-2022 (x64)**, versione recente — necessario perché `torch` richiede `VCRUNTIME140_THREADS.dll`. Se manca, l'import di `torch`/`sentence_transformers` fallisce con `OSError: [WinError 126] ... shm.dll`. Si scarica da `https://aka.ms/vs/17/release/vc_redist.x64.exe`.
- [Ollama](https://ollama.com) installato e in esecuzione in locale, con il modello `qwen3.5:4b` già scaricato (`ollama pull qwen3.5:4b`).

## Setup

**Backend (Python).** Il progetto usa un virtualenv in `.venv`:

```powershell
.venv\Scripts\activate
pip install requests sentence-transformers torch numpy chromadb fastapi uvicorn
```

Assicurarsi che Ollama sia in esecuzione in background (si avvia da solo
all'installazione su Windows; altrimenti lanciare `ollama serve`).

**Frontend (Node).**

```powershell
cd frontend
npm install
```

## Preparare la knowledge base (ingestion)

Prima di usare `rag_demo.py` o `app.py`, va creato il database vettoriale a
partire da `KNOWLEDGE-BASE-RAG.md`:

```powershell
python ingest.py
```

Da rilanciare ogni volta che si modifica `KNOWLEDGE-BASE-RAG.md`: il
database vettoriale non si aggiorna da solo.

## Uso

**Chat RAG da riga di comando, con memoria:**

```powershell
python rag_demo.py
```

Chiede domande in un loop (scrivi `exit` per uscire); le domande di
follow-up ambigue ("e chi può farlo?") vengono riformulate automaticamente
usando la cronologia della conversazione prima di cercare nella knowledge
base.

**Backend web:**

```powershell
python -m uvicorn app:app --port 8000
```

Aggiungere `--reload` in sviluppo per far ripartire il server a ogni
modifica di un file `.py`.

**Frontend (interfaccia browser), in un secondo terminale:**

```powershell
cd frontend
npm run dev
```

Apre un dev server Vite (tipicamente su `http://localhost:5173`, o la
prima porta libera successiva) che proxya `/ask` e `/stats` verso il
backend sulla 8000 — nessuna configurazione CORS necessaria.

**Fermare un servizio:** `CTRL+C` nel terminale in cui è in esecuzione. Se
il processo resta "orfano" in background su Windows:

```powershell
netstat -ano | findstr :8000
taskkill /PID <pid_trovato> /F
```

**Script didattici isolati**, non necessari al funzionamento del RAG ma
utili per capirne i singoli ingredienti:

```powershell
python main.py              # chiamata diretta a un LLM locale, senza RAG
python embeddings_demo.py   # similarità coseno "a mano", senza database vettoriale
```

## Cosa è stato fatto

Il progetto è stato costruito incrementalmente, un concetto alla volta:

1. **Chiamata a un LLM locale** (`main.py`) — client minimale per l'API di Ollama.
2. **Ricerca semantica di base** (`embeddings_demo.py`) — embeddings con `sentence-transformers` e similarità coseno calcolata a mano con `numpy`, su un piccolo set di frasi.
3. **RAG end-to-end** — unione di retrieval e generazione: la domanda viene trasformata in embedding, confrontata con una knowledge base, e il chunk più pertinente viene passato come contesto all'LLM per generare la risposta.
4. **Guardrail di pertinenza** — soglia sulla distanza semantica: se nessun chunk è abbastanza vicino alla domanda, il sistema risponde esplicitamente "non ho abbastanza contesto" invece di lasciare che l'LLM inventi una risposta plausibile ma falsa.
5. **Database vettoriale persistente** (ChromaDB) — sostituito il confronto "a forza bruta" in memoria con un database su disco, indicizzato, che non va ricalcolato a ogni avvio.
6. **Knowledge base reale e chunking strutturale** — sostituite le frasi giocattolo con `KNOWLEDGE-BASE-RAG.md`, un documento reale del Gestionale Anitia (73 chunk), spezzato lungo le sue sezioni `###` invece che a dimensione fissa, per chunk semanticamente coerenti.
7. **Separazione ingestion/query** — `ingest.py` (si esegue una volta) e `rag_core.py`/`rag_demo.py` (si eseguono a ogni domanda), per non ricalcolare embeddings inutilmente.
8. **Backend web** (FastAPI) — la stessa logica RAG esposta via HTTP (`/ask`, `/stats`), riusabile da qualunque client.
9. **Frontend React + Tailwind** — interfaccia conversazionale mobile-first (drawer su mobile, colonne fisse da tablet/desktop in su), rifinita su riferimento visivo fornito, con card centrata e sfondo ambientato su schermi larghi.
10. **Query rewriting conversazionale** — le domande di follow-up che fanno riferimento a turni precedenti ("chi può modificarlo?") vengono riscritte in domande autonome dall'LLM stesso (a `temperature` bassa, per affidabilità) prima del retrieval, usando solo le domande precedenti dell'utente come contesto.

## Limiti noti e cosa migliorare

Elenco onesto di ciò che non è (ancora) a posto, in ordine indicativo di
priorità:

- **Il query rewriting non è collegato al backend web né al frontend.** Oggi funziona solo in `rag_demo.py` da riga di comando: `POST /ask` non accetta ancora una cronologia, quindi nella chat del browser ogni domanda è trattata in isolamento. È il prossimo passo naturale.
- **Affidabilità del rewriting non garantita al 100%.** Con un modello locale da 3B parametri (`qwen2.5:3b`), la riscrittura di domande ambigue funziona nella maggioranza dei casi ma non sempre, anche a `temperature` bassa — limite della dimensione del modello, non del codice. Un modello più grande (7B+) sarebbe più affidabile.
- **Nessuna persistenza della conversazione** nel frontend: un refresh della pagina cancella la chat. Andrebbe salvata almeno in `localStorage` o in uno storage lato server.
- **Nessun test automatico.** Tutta la verifica finora è stata manuale (script ad hoc, richieste `curl`). Servirebbero almeno test di integrazione su `rag_core.ask()` con una knowledge base di prova.
- **Nessuna autenticazione** sul backend: chiunque in rete locale raggiunga la porta 8000 può interrogarlo. Accettabile per uso locale/di sviluppo, da rivedere prima di qualunque esposizione oltre `localhost`.
- **Soglia di pertinenza (`DISTANCE_THRESHOLD = 0.90` in `rag_core.py`) scelta empiricamente**, su una manciata di domande di prova, non validata su un set più ampio e rappresentativo di domande reali.
- **Chunking per sezione `###` è specifico di questo documento.** Funziona perché `KNOWLEDGE-BASE-RAG.md` è stato scritto apposta con quella struttura; non generalizza automaticamente a documenti meno disciplinati (PDF, Word, pagine web).
- **`static/index.html` è una pagina di test superata** dal frontend React: andrebbe rimossa, o tenuta esplicitamente solo come fallback minimale documentato.
- **Frontend solo in modalità sviluppo.** Non esiste ancora una build di produzione (`npm run build`) servita dal backend: oggi servono due processi separati (`uvicorn` + `vite dev`).
- **Gestione errori di rete minimale** nel frontend: un solo messaggio generico in caso di fallimento della chiamata `/ask`, nessun retry né distinzione tra tipi di errore (backend spento, timeout, errore del modello).
- **Nessuna sincronizzazione automatica** tra `KNOWLEDGE-BASE-RAG.md` e `chroma_db/`: va ricordato di rilanciare `ingest.py` manualmente a ogni modifica del documento.
