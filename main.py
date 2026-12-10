import requests


class LocalLLM:

    def __init__(self, model: str):
        self.model = model
        self.url = "http://localhost:11434/api/chat"

    def generate(self, prompt: str, temperature: float | None = None) -> str:

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "think": False
        }

        # "options.temperature" controlla quanto il modello campiona in modo
        # casuale tra le parole plausibili: 0 = quasi deterministico (sempre
        # la scelta più probabile), valori più alti = più variabilità.
        # Se non specificato, usiamo il default di Ollama (~0.8).
        if temperature is not None:
            payload["options"] = {"temperature": temperature}

        response = requests.post(
            self.url,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]


if __name__ == "__main__":

    llm = LocalLLM(model="qwen3.5:4b")

    question = "Explain what Retrieval Augmented Generation is."

    answer = llm.generate(question)

    print("\nAI RESPONSE:")
    print(answer)
