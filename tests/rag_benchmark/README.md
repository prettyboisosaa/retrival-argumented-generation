# Benchmark RAG — suite permanente

100 domande (`test_cases.json`) su 9 categorie, usate per valutare
`rag_core.ask()` end-to-end contro Ollama/`qwen3.5:4b` e ChromaDB. Risultati
e analisi completa in `REPORT-TEST-RAG.md` nella root del repo.

- `run_tests.py` — giro 1: esegue tutte le domande, valuta a parole
  chiave/marcatore di rifiuto. Scrive `results.json` e `progress.txt`
  (non versionati, generati a ogni run).
- `gold.py` — ground truth per ciascuna domanda (chunk-id corretto in
  `ingest.py`, e risposta "golden" dove applicabile).
- `benchmark_v2.py` — giro 2: separa retrieval accuracy (solo-semantico vs
  ibrido BM25+RRF), faithfulness e correctness (giudicate da un secondo
  passaggio LLM). Scrive `results_v2.json` e `progress_v2.txt`.

Richiede Ollama in esecuzione in locale con `qwen3.5:4b` scaricato. Da
lanciare dalla root del repo:

```
python tests/rag_benchmark/run_tests.py
python tests/rag_benchmark/benchmark_v2.py
```

Da far girare a ogni modifica rilevante della KB, del prompt o della
pipeline di retrieval.
