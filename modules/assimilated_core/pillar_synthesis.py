import os
import json
import time
from datetime import datetime

class SovereignPillarSynthesis:
    def __init__(self, base_dir=r"C:\Users\toome\Desktop\SovereignCore"):
        self.base_dir = base_dir
        self.ledger_path = os.path.join(base_dir, "neural_memory.json")
        self.queue_dir = os.path.join(base_dir, "tasks", "queue")
        self.completed_dir = os.path.join(base_dir, "tasks", "completed")
        self.log_file = os.path.join(base_dir, "logs", "monday_master.log")

    def inspect_ledger_weights(self):
        """Calculates dynamic performance confidence and weights from neural memory."""
        if not os.path.exists(self.ledger_path):
            return {"status": "empty_ledger", "confidence_index": 1.0}
        
        try:
            with open(self.ledger_path, "r", encoding="utf-8") as f:
                ledger = json.load(f)
            entries = ledger.get("entries", [])
            total = len(entries)
            if total == 0:
                return {"total_memories": 0, "confidence_index": 1.0}
            
            successes = sum(1 for e in entries if e.get("success", True))
            confidence = successes / total
            return {
                "total_memories": total,
                "success_count": successes,
                "confidence_index": round(confidence, 4),
                "adaptive_weight": round(1.0 + (confidence * 0.5), 4)
            }
        except Exception as e:
            return {"error": str(e)}

synthesis = SovereignPillarSynthesis()
print("[+] SovereignCore Pillar Synthesis Module Loaded.")
