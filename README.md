# ai-chatbot

Due piccoli script Python indipendenti che esplorano due tecniche usate nei chatbot AI:

- **`main.py`** — chiama un modello LLM locale (via [Ollama](https://ollama.com)) e genera una risposta a una domanda.
- **`embeddings_demo.py`** — dimostra la ricerca semantica: trasforma un piccolo set di frasi e una query in embeddings con `sentence-transformers`, poi le ordina per similarità coseno.

## Requisiti

- Python 3.14
- Su Windows: **Microsoft Visual C++ Redistributable 2015-2022 (x64)**, versione recente — necessario perché `torch` richiede `VCRUNTIME140_THREADS.dll`. Se manca, l'import di `torch`/`sentence_transformers` fallisce con `OSError: [WinError 126] ... shm.dll`. Si scarica da `https://aka.ms/vs/17/release/vc_redist.x64.exe`.
- Per `main.py`: [Ollama](https://ollama.com) installato e in esecuzione in locale, con il modello `qwen2.5:3b` già scaricato (`ollama pull qwen2.5:3b`).

## Setup

Il progetto usa un virtualenv in `.venv`. Attivarlo prima di installare o eseguire qualsiasi script:

```powershell
.venv\Scripts\activate
```

Installare le dipendenze:

```powershell
pip install requests sentence-transformers torch numpy
```

## Uso

**Chat con un LLM locale:**

```powershell
python main.py
```

Modifica la domanda o il modello direttamente in `main.py` (variabili `question` e `model`).

**Ricerca semantica (embeddings):**

```powershell
python embeddings_demo.py
```

Modifica l'elenco `documents` e la `query` in `embeddings_demo.py` per provare altri testi.

## Note

- Eseguire sempre gli script con il Python del virtualenv (`.venv\Scripts\python.exe`), non con un Python di sistema: altrimenti i pacchetti installati non vengono trovati.
- Il primo avvio di `embeddings_demo.py` scarica il modello `all-MiniLM-L6-v2` da Hugging Face e lo mette in cache; richiede una connessione internet la prima volta.
