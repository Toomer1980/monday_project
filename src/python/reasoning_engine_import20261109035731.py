import requests, json

def reason(market_data):
    try:
        response = requests.post('http://localhost:11434/api/generate', 
            json={'model': 'llama3', 'prompt': f'Analyze this market data: {market_data}. Suggest strategy.'})
        return response.json()['response']
    except:
        return "Strategy_Baseline"

if __name__ == '__main__':
    print("[!] OLLAMA COGNITION ENGINE: Online.")
    # Link to swarm hub via port 8766
