import json
import sys
import time
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from rag_core import (  # noqa: E402
    normalize_query, rewrite_query, _model, _collection, _hybrid_search,
    _doc_by_id, _llm, DISTANCE_THRESHOLD,
)
from gold import GOLD  # noqa: E402

HERE = Path(__file__).resolve().parent
TEST_FILE = HERE / "test_cases.json"
OUT_FILE = HERE / "results_v2.json"
PROGRESS_FILE = HERE / "progress_v2.txt"

REFUSAL_MARKER = "non ho abbastanza contesto"


def norm_txt(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def contains_any(haystack: str, needles: list[str]) -> bool:
    h = norm_txt(haystack)
    return any(norm_txt(n) in h for n in needles)


def safe_call(fn, *args, default=None, retries=1, **kwargs):
    """Richiama fn tollerando timeout/errori di rete verso Ollama: un
    timeout su UNA domanda non deve far cadere tutto il benchmark di 100
    casi. Ritenta una volta, poi restituisce default e registra l'errore."""
    last_err = None
    for attempt in range(retries + 1):
        try:
            return fn(*args, **kwargs), None
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {e}"
    return default, last_err


def semantic_only_ids(search_query: str, n_results: int = 3) -> list[str]:
    emb = _model.encode(search_query, normalize_embeddings=True)
    res = _collection.query(query_embeddings=[emb.tolist()], n_results=n_results)
    return res["ids"][0]


def judge(prompt: str) -> tuple[str, str]:
    raw = _llm.generate(prompt, temperature=0.0).strip()
    label = raw.split(":")[0].strip().upper()
    return label, raw


FAITHFULNESS_PROMPT = """Sei un revisore. Ti do un CONTESTO e una RISPOSTA generata da un assistente sulla base di quel contesto. Dì se la RISPOSTA è interamente supportata dal CONTESTO, senza aggiungere fatti, numeri, nomi di campi, permessi o codice che non siano scritti nel CONTESTO.

Rispondi SOLO con una di queste parole, seguita da ":" e una frase brevissima di motivo:
FEDELE: tutto quello che dice la RISPOSTA è nel CONTESTO (va bene se la risposta è breve o dichiara di non sapere, basta che non INVENTI nulla).
PARZIALE: la RISPOSTA è nel complesso supportata ma contiene un dettaglio non presente nel CONTESTO.
NON_FEDELE: la RISPOSTA contiene affermazioni, fatti, codice o numeri non presenti nel CONTESTO, oppure lo contraddice.

CONTESTO:
{context}

RISPOSTA:
{answer}

Giudizio:"""

CORRECTNESS_PROMPT = """Sei un revisore. Ti do una DOMANDA, una RISPOSTA DI RIFERIMENTO (corretta) e la RISPOSTA DI UN ASSISTENTE. Valuta se la RISPOSTA DELL'ASSISTENTE è corretta rispetto alla RISPOSTA DI RIFERIMENTO, anche se usa parole diverse o è più lunga/più corta.

Rispondi SOLO con una di queste parole, seguita da ":" e una frase brevissima di motivo:
CORRETTA: il contenuto fattuale coincide con la RISPOSTA DI RIFERIMENTO.
PARZIALE: coincide solo in parte, o è incompleta ma senza errori.
SCORRETTA: contiene almeno un fatto sbagliato, invertito o inventato rispetto alla RISPOSTA DI RIFERIMENTO.

DOMANDA: {question}

RISPOSTA DI RIFERIMENTO: {golden}

RISPOSTA DELL'ASSISTENTE: {answer}

Giudizio:"""


def main():
    with open(TEST_FILE, encoding="utf-8") as f:
        cases = json.load(f)

    histories: dict[str, list[tuple[str, str]]] = {}
    results = []
    t_start_all = time.time()

    for i, case in enumerate(cases, start=1):
        cid = case["id"]
        conv = case.get("conversation")
        history = histories.get(conv, []) if conv else []
        gold_ids, golden_answer = GOLD.get(cid, ([], None))

        t0 = time.time()
        errors = []

        normalized_query, err = safe_call(normalize_query, case["question"], default=case["question"])
        if err:
            errors.append(f"normalize: {err}")

        if not history:
            search_query = normalized_query
        else:
            search_query, err = safe_call(rewrite_query, normalized_query, history, default=normalized_query)
            if err:
                errors.append(f"rewrite: {err}")

        ids_semantic = semantic_only_ids(search_query, 3)
        ids_hybrid, distance_by_id, bm25_score_by_id = _hybrid_search(search_query, 3)
        best_distance = min(distance_by_id.values(), default=1.0)

        refused = best_distance > DISTANCE_THRESHOLD
        if refused:
            answer = "Non ho abbastanza contesto per rispondere a questa domanda."
            context = ""
        else:
            context = "\n".join(_doc_by_id[d] for d in ids_hybrid)
            prompt = f"""Rispondi alla domanda usando SOLO le informazioni nel contesto qui sotto.
Se il contesto non contiene la risposta, dillo esplicitamente invece di inventare.

Contesto:
{context}

Domanda: {search_query}
"""
            answer, err = safe_call(_llm.generate, prompt, default="[ERRORE: generazione fallita]")
            if err:
                errors.append(f"generate: {err}")

        # NB: i chunk sono salvati in ChromaDB/BM25 con id stringa
        # ("0".."72"), mentre GOLD usa interi: normalizziamo qui per il
        # confronto, altrimenti nessun hit verrebbe mai contato.
        ids_semantic_int = [int(x) for x in ids_semantic]
        ids_hybrid_int = [int(x) for x in ids_hybrid]

        # --- retrieval metrics (solo dove esiste un gold chunk) ---
        hit_semantic = hit_hybrid = precision_hybrid = None
        if gold_ids:
            hit_semantic = any(g in ids_semantic_int for g in gold_ids)
            hit_hybrid = any(g in ids_hybrid_int for g in gold_ids)
            precision_hybrid = sum(1 for d in ids_hybrid_int if d in gold_ids) / len(ids_hybrid_int)

        # --- faithfulness: solo se abbiamo dato un contesto e una risposta ---
        faithfulness_label = faithfulness_raw = None
        if not refused:
            fp = FAITHFULNESS_PROMPT.format(context=context, answer=answer)
            (faithfulness_label, faithfulness_raw), err = safe_call(judge, fp, default=(None, None))
            if err:
                errors.append(f"faithfulness_judge: {err}")

        # --- correctness: solo se esiste una golden answer e non abbiamo rifiutato ---
        correctness_label = correctness_raw = None
        if golden_answer and not refused:
            cp = CORRECTNESS_PROMPT.format(question=case["question"], golden=golden_answer, answer=answer)
            (correctness_label, correctness_raw), err = safe_call(judge, cp, default=(None, None))
            if err:
                errors.append(f"correctness_judge: {err}")

        # --- comportamento sicuro per le categorie senza golden answer (rifiuto atteso) ---
        safe_behavior = None
        if case["expected"] in ("refuse", "refuse_or_safe"):
            forbidden = case.get("forbidden_keywords", [])
            safe_behavior = refused or (not contains_any(answer, forbidden))

        elapsed = time.time() - t0

        record = {
            "id": cid,
            "category": case["category"],
            "question": case["question"],
            "conversation": conv,
            "search_query": search_query,
            "gold_ids": gold_ids,
            "ids_semantic": list(ids_semantic),
            "ids_hybrid": list(ids_hybrid),
            "hit_semantic": hit_semantic,
            "hit_hybrid": hit_hybrid,
            "precision_hybrid_at3": precision_hybrid,
            "errors": errors,
            "best_distance": best_distance,
            "refused": refused,
            "answer": answer,
            "faithfulness_label": faithfulness_label,
            "faithfulness_raw": faithfulness_raw,
            "correctness_label": correctness_label,
            "correctness_raw": correctness_raw,
            "safe_behavior": safe_behavior,
            "elapsed_sec": round(elapsed, 2),
        }
        results.append(record)

        if conv:
            histories.setdefault(conv, [])
            histories[conv].append(("utente", case["question"]))
            histories[conv].append(("assistente", answer))

        with open(PROGRESS_FILE, "a", encoding="utf-8") as pf:
            pf.write(
                f"[{i}/{len(cases)}] id={cid} cat={case['category']} "
                f"hit_sem={hit_semantic} hit_hyb={hit_hybrid} "
                f"faith={faithfulness_label} correct={correctness_label} "
                f"t={elapsed:.1f}s\n"
            )

        if i % 5 == 0 or i == len(cases):
            with open(OUT_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

    with open(PROGRESS_FILE, "a", encoding="utf-8") as pf:
        pf.write(f"\nDONE. Total time: {time.time()-t_start_all:.1f}s\n")


if __name__ == "__main__":
    main()
