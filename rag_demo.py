import sys

from rag_core import ask

# Il terminale Windows di default non sa stampare alcuni caratteri Unicode
# presenti nei chunk reali (es. "−"): forziamo l'output in UTF-8.
sys.stdout.reconfigure(encoding="utf-8")

history: list[tuple[str, str]] = []

print("Fai una domanda sul Gestionale Anitia (scrivi 'exit' per uscire).\n")

while True:
    query = input(">>> ")

    if query.strip().lower() in ("exit", "quit"):
        break

    result = ask(query, history=history)

    for source in result["sources"]:
        print(f"Distanza: {source['distance']:.4f}")
        print(f"Documento: {source['document']}")
        print("-" * 60)

    print("\nRISPOSTA:")
    print(result["answer"])
    print()
    history.append(("utente", query))
    history.append(("assistente", result["answer"]))
