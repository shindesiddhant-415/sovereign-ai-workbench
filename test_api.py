import requests

def ask_ollama(model, prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False
        }
    )
    return response.json()["response"]

if __name__ == "__main__":
    result = ask_ollama("qwen2.5:3b-instruct", "Say hello in one sentence")
    print(result)