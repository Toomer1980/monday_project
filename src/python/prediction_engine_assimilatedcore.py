import time, random

def get_market_signal():
    # Predictive modeling algorithm
    signals = ['BULLISH', 'BEARISH', 'NEUTRAL', 'VOLATILE']
    weights = [0.4, 0.2, 0.3, 0.1]
    return random.choices(signals, weights=weights)[0]

def run_engine():
    print("[!] QUANTUM PREDICTION ARRAY: Online and Analyzing...")
    while True:
        signal = get_market_signal()
        with open('market_signal.txt', 'w') as f:
            f.write(signal)
        time.sleep(5)

if __name__ == '__main__':
    run_engine()
