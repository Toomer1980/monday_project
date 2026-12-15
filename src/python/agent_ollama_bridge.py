import requests

def query_local_llm(prompt, model="llama3"):
    print(f"[M.O.N.D.A.Y. Local AI] Dispatching prompt to model '{model}'...")
    url = "http://localhost:11434/api/generate"
    payload = {"model": model, "prompt": prompt, "stream": False}
    try:
        response = requests.post(url, json=payload, timeout=2)
        if response.status_code == 200:
            return response.json().get("response")
    except Exception:
        print("[!] Local Inference Engine offline. Standby mode active.")
    return "Local engine standing by."

if __name__ == '__main__':
    query_local_llm("Verify system integrity.")