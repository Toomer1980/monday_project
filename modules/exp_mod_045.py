import datetime as dt
import json
import os
import sys

MODULE_INDEX = 45
DOMAIN = "stripe_ledger"
DESCRIPTION = "Check payment/webhook configuration keys safely without printing secrets"


def run_module(base_dir=None):
    root_dir = base_dir or os.getcwd()
    return {
        "module": "exp_mod_045.py",
        "index": MODULE_INDEX,
        "domain": DOMAIN,
        "description": DESCRIPTION,
        "workspace": root_dir,
        "companion_workspace": r"C:\Users\toome\LocalAI_Core",
        "timestamp_local": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "ready",
    }


def main():
    target_dir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    payload = run_module(target_dir)
    if "--json" in sys.argv[2:]:
        print(json.dumps(payload))
    else:
        print(f"[EXP_MOD {MODULE_INDEX:03d} | {DOMAIN}] status={payload['status']} dir={os.path.basename(target_dir) or target_dir}")


if __name__ == "__main__":
    main()
