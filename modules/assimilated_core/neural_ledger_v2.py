import os
import json
import time

class AdvancedNeuralLedger:
    def __init__(self, ledger_path="neural_memory.json"):
        self.ledger_path = ledger_path

    def record_event(self, category, content, success=True, weight=1.0):
        ledger = {"entries": []}
        if os.path.exists(self.ledger_path):
            try:
                with open(self.ledger_path, "r") as f:
                    ledger = json.load(f)
            except json.JSONDecodeError:
                pass

        entry = {
            "timestamp": time.time(),
            "category": category,
            "content": content,
            "success": success,
            "weight": weight
        }
        ledger["entries"].append(entry)
        with open(self.ledger_path, "w") as f:
            json.dump(ledger, f, indent=4)
