import time
def check_for_anomalies(metrics):
    if metrics['volatility'] > 0.85:
        print("[!!!] SECURITY ALERT: Anomaly Detected.")
        return True
    return False
def run_monitor():
    while True:
        metrics = {'volatility': 0.1}
        if check_for_anomalies(metrics): break
        time.sleep(1)
if __name__ == '__main__':
    run_monitor()
