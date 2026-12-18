class GovernanceGuardrails:
    def __init__(self, limit=1000000):
        self.max_tx = limit

    def validate_tx(self, amount):
        if amount > self.max_tx:
            print("[!] SECURITY ALERT: High-Value Transaction Requires Biometric Auth.")
            return False
        return True
