import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve_stripe_live_key():
    candidates = ("STRIPE_SECRET_KEY", "STRIPE_LIVE_SECRET_KEY", "STRIPE_API_KEY")
    for k in candidates:
        v = os.environ.get(k, "").strip().strip('"').strip("'")
        if v.startswith(("sk_live_", "rk_live_")):
            return v, f"os.environ:{k}"

    env_files = [
        os.path.join(ROOT, ".env"),
        os.path.join(ROOT, "config", ".env.production"),
        os.path.join(ROOT, "sovereign.env"),
        r"C:\SovereignCore_Backup\.env",
    ]
    for fp in env_files:
        if not os.path.exists(fp):
            continue
        for ln in open(fp, encoding="utf-8-sig", errors="replace"):
            s = ln.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            if s.lower().startswith("export "):
                s = s[7:].strip()
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in candidates and v.startswith(("sk_live_", "rk_live_")):
                return v, f"{os.path.basename(fp)}:{k}"

    json_files = [
        os.path.join(ROOT, ".stripe_env.json"),
        r"C:\SovereignCore_Backup\.stripe_env.json",
    ]
    for fp in json_files:
        if not os.path.exists(fp):
            continue
        try:
            d = json.load(open(fp, encoding="utf-8-sig"))
            for k in ("STRIPE_SECRET_KEY", "stripe_secret_key", "secret_key", "live_secret_key"):
                v = str(d.get(k) or "").strip()
                if v.startswith(("sk_live_", "rk_live_")):
                    return v, f"{os.path.basename(fp)}:{k}"
        except Exception:
            pass

    return "", "NOT_FOUND"
