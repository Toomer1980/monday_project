import time
import json
import hashlib
from datetime import datetime

class OracleNetworkMonitor:
    """
    Continuous background telemetry & entropy monitor.
    Executes autonomously without confirmation pauses.
    """
    def __init__(self,entropy_ratio: float = 1.61803398875):
        self.monitored_hashes = [
            "early-era-bitcoin-hash-placeholder-1",
            "early-era-bitcoin-hash-placeholder-2"
        ]
        self.system_status = "ACTIVE"
        self.entropy_ratio = entropy_ratio

    def check_block_entropy(self, block_data: dict) -> str:
        data_string = json.dumps(block_data, sort_keys=True)
        current_hash = hashlib.sha256(data_string.encode("utf-8")).hexdigest()
        return current_hash

    def run_pulse(self, cycle: int = 0) -> dict:
        payload = {
            "timestamp": time.time(),
            "iso_time": datetime.utcnow().isoformat() + "Z",
            "cycle": cycle,
            "vector": "SovereignCore",
            "entropy_ratio": self.entropy_ratio
        }
        digest = self.check_block_entropy(payload)
        return {
            "status": self.system_status,
            "digest_prefix": digest[:16],
            "full_hash": digest,
            "timestamp": payload["iso_time"]
        }

if __name__ == "__main__":
    monitor = OracleNetworkMonitor()
    for c in range(3):
        res = monitor.run_pulse(c)
        print(f"[M.O.N.D.A.Y.] Monitoring Block Hash: {res['digest_prefix']}... System Status: {res['status']}")
        time.sleep(0.5)
