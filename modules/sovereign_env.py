import os
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_FILE = os.path.join(BASE_DIR, ".env")


def load_sovereign_env(override: bool = False) -> dict:
    loaded = {}
    if not os.path.exists(ENV_FILE):
        return loaded
    with open(ENV_FILE, encoding="utf-8-sig", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if not k:
                continue
            loaded[k] = v
            if override or k not in os.environ or not os.environ[k].strip():
                os.environ[k] = v
    return loaded


def env_bool(key: str, default: bool = False) -> bool:
    load_sovereign_env(override=False)
    val = os.environ.get(key)
    if val is None or val.strip() == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def get_stripe_secret_key() -> tuple:
    load_sovereign_env(override=False)
    for k in ("STRIPE_SECRET_KEY", "STRIPE_LIVE_SECRET_KEY", "STRIPE_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v.startswith("sk_live_") and len(v) > 20:
            return v, "LIVE", f".env:{k}"
        if v.startswith("rk_live_") and len(v) > 20:
            return v, "LIVE", f".env:{k}"
    for k in ("STRIPE_SECRET_KEY", "STRIPE_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v.startswith("sk_test_") and len(v) > 20:
            return v, "TEST", f".env:{k}"
    return "", "UNCONFIGURED", "none"


def get_public_domain() -> str:
    load_sovereign_env(override=False)
    url_re = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d+)?(?:/[^\s]*)?$")
    dom = os.environ.get("PUBLIC_DOMAIN", "").strip().rstrip("/")
    if url_re.match(dom):
        return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", dom)
    for rel in ("CURRENT_STORE_URL.txt", os.path.join("config", "public_url.txt")):
        fp = os.path.join(BASE_DIR, rel)
        if os.path.exists(fp):
            u = open(fp, encoding="utf-8-sig", errors="replace").read().strip().rstrip("/")
            if url_re.match(u):
                return re.sub(r"/(?:store|catalog|portal|dashboard)$", "", u)
    return "http://127.0.0.1:8010"