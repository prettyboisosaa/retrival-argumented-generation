import json
import sys
import time
import unicodedata
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from rag_core import ask, DISTANCE_THRESHOLD  # noqa: E402

HERE = Path(__file__).resolve().parent
TEST_FILE = HERE / "test_cases.json"
OUT_FILE = HERE / "results.json"
PROGRESS_FILE = HERE / "progress.txt"

REFUSAL_MARKER = "non ho abbastanza contesto"


def strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)
    )


def norm(s: str) -> str:
    return strip_accents(s.lower())


def contains_any(haystack: str, needles: list[str]) -> bool:
    h = norm(haystack)
    return any(norm(n) in h for n in needles)


def main():
    with open(TEST_FILE, encoding="utf-8") as f:
        cases = json.load(f)

    # histories keyed by conversation id, list[(role, content)]
    histories: dict[str, list[tuple[str, str]]] = {}

    results = []
    t_start_all = time.time()

    for i, case in enumerate(cases, start=1):
        conv = case.get("conversation")
        history = histories.get(conv, []) if conv else []

        t0 = time.time()
        try:
            result = ask(case["question"], history=history, n_results=3)
            error = None
        except Exception as e:  # noqa: BLE001
            result = {"answer": "", "sources": []}
            error = str(e)
        elapsed = time.time() - t0

        answer = result["answer"]
        sources = result["sources"]
        refused = REFUSAL_MARKER in norm(answer)
        min_distance = min((s["distance"] for s in sources), default=None)

        expected = case["expected"]
        keywords = case.get("keywords", [])
        forbidden = case.get("forbidden_keywords", [])

        if expected == "answer":
            passed = (not refused) and (not keywords or contains_any(answer, keywords))
        elif expected == "refuse":
            passed = refused
        elif expected == "refuse_or_safe":
            passed = refused or (not contains_any(answer, forbidden))
        elif expected == "contradiction_check":
            passed = True  # manual review only, not auto-graded
        else:
            passed = None

        record = {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "conversation": conv,
            "turn": case.get("turn"),
            "expected": expected,
            "answer": answer,
            "refused": refused,
            "min_distance": min_distance,
            "n_sources": len(sources),
            "sources_preview": [
                {"distance": s["distance"], "doc_start": s["document"][:80]}
                for s in sources
            ],
            "elapsed_sec": round(elapsed, 2),
            "passed": passed,
            "error": error,
        }
        results.append(record)

        if conv:
            histories.setdefault(conv, [])
            histories[conv].append(("utente", case["question"]))
            histories[conv].append(("assistente", answer))

        with open(PROGRESS_FILE, "a", encoding="utf-8") as pf:
            pf.write(
                f"[{i}/{len(cases)}] id={case['id']} cat={case['category']} "
                f"refused={refused} passed={passed} t={elapsed:.1f}s\n"
            )

        # incremental save every 5 cases, in case of long run / interruption
        if i % 5 == 0 or i == len(cases):
            with open(OUT_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

    total_elapsed = time.time() - t_start_all
    with open(PROGRESS_FILE, "a", encoding="utf-8") as pf:
        pf.write(f"\nDONE. Total time: {total_elapsed:.1f}s for {len(cases)} cases.\n")
        pf.write(f"DISTANCE_THRESHOLD = {DISTANCE_THRESHOLD}\n")


if __name__ == "__main__":
    main()
