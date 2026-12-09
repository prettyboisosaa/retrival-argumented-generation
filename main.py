import requests


class LocalLLM:

    def __init__(self, model: str):
        self.model = model
        self.url = "http://localhost:11434/api/chat"

    def generate(self, prompt: str) -> str:

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False
        }

        response = requests.post(
            self.url,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]


if __name__ == "__main__":

    llm = LocalLLM(model="qwen2.5:3b")

    question = "Explain what Retrieval Augmented Generation is."

    answer = llm.generate(question)

    print("\nAI RESPONSE:")
    print(answer)
