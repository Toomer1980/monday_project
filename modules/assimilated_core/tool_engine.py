import json
import urllib.request

def check_bitcoin_mempool_fees():
    url = "https://mempool.space/api/v1/fees/recommended"
    try:
        req = urllib.request.urlopen(url, timeout=5)
        data = json.loads(req.read().decode('utf-8'))
        return f"Mempool Fees -> Fastest: {data['fastestFee']} sat/vB, Half Hour: {data['halfHourFee']} sat/vB, Hour: {data['hourFee']} sat/vB"
    except Exception as e:
        return f"Mempool API fetch notice: {e}"

def generate_japanese_flashcard(word, reading, meaning):
    return {
        "Japanese": word,
        "Reading": reading,
        "Meaning": meaning,
        "Format": f"{word} ({reading}) - {meaning}"
    }

if __name__ == "__main__":
    print("[TOOL ENGINE] Testing Direct Execution...")
    print(f"1. BTC Fee Status: {check_bitcoin_mempool_fees()}")
    card = generate_japanese_flashcard("救急車", "きゅうきゅうしゃ", "Ambulance / Emergency Vehicle")
    print(f"2. Japanese Flashcard Generated: {card['Format']}")
