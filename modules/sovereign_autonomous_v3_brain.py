import json
import os
import py_compile
import shutil
import sqlite3
import subprocess as _sp
import sys
import time
from datetime import datetime, timezone
import requests

_NOWIN = getattr(_sp, "CREATE_NO_WINDOW", 0)
if _NOWIN and not getattr(_sp, "_sv_v3_nowin", False):
    _orun, _oco = _sp.run, _sp.check_output
    _sp.run = lambda *a, **kw: _orun(*a, **{**kw, "creationflags": kw.get("creationflags", _NOWIN)})
    _sp.check_output = lambda *a, **kw: _oco(*a, **{**kw, "creationflags": kw.get("creationflags", _NOWIN)})
    _sp._sv_v3_nowin = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD_DIR = os.path.join(ROOT, "modules")
CFG_DIR = os.path.join(ROOT, "config")
DATA_DIR = os.path.join(ROOT, "data")
REP_DIR = os.path.join(ROOT, "reports")
BAK_ROOT = r"C:\SovereignCore_Backup"

STATE_JSON = os.path.join(REP_DIR, "autonomous_v3_brain_state.json")
LOG_MD = os.path.join(REP_DIR, "autonomous_v3_brain_log.md")
RENDER_BASE = "https://sovereigncore-gateway.onrender.com"
SHOPIFY_URL = "https://d71auv-1c.myshopify.com"

# Preferred 4GB-VRAM local models ranked newest/strongest first
PREFERRED_MODELS = (
    "qwen3.5:2b-q4_K_M",
    "qwen3.5:2b",
    "qwen2.5-coder:3b",
    "phi4-mini",
    "qwen3:4b",
    "llama3.2:3b",
    "llama3.2:1b",
    "qwen2.5:0.5b",
)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def probe_http(url, timeout=15):
    try:
        r = requests.get(url, timeout=timeout, allow_redirects=True)
        return {"ok": r.status_code == 200, "code": r.status_code, "url": r.url, "text": r.text[:240]}
    except Exception as ex:
        return {"ok": False, "code": 0, "url": url, "text": str(ex)[:160]}


def get_free_ram_mb():
    try:
        out = _sp.check_output(
            ["powershell", "-NoProfile", "-Command", "[math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024,0)"],
            text=True, timeout=8,
        ).strip()
        return int(float(out))
    except Exception:
        return 0


def pick_local_ollama_model():
    try:
        r = requests.get("http://127.0.0.1:11434/api/tags", timeout=3)
        if r.status_code != 200:
            return None, []
        avail = [m.get("name", "") for m in (r.json().get("models") or []) if m.get("name")]
        for pref in PREFERRED_MODELS:
            for a in avail:
                if a == pref or a.startswith(pref + ":"):
                    return a, avail
        return (avail[0] if avail else None), avail
    except Exception:
        return None, []


def unload_ollama_vram():
    try:
        r = requests.get("http://127.0.0.1:11434/api/ps", timeout=2)
        if r.status_code == 200:
            for m in (r.json().get("models") or []):
                nm = m.get("name")
                if nm:
                    requests.post("http://127.0.0.1:11434/api/generate", json={"model": nm, "prompt": "", "keep_alive": 0}, timeout=4)
    except Exception:
        pass


def observe_system():
    obs = {
        "ts_utc": utc_now(),
        "free_ram_mb": get_free_ram_mb(),
        "free_disk_gb": round(shutil.disk_usage("C:\\").free / (1024 ** 3), 2),
        "local_8010": probe_http("http://127.0.0.1:8010/api/streams/status", timeout=4),
        "render_health": probe_http(f"{RENDER_BASE}/api/health", timeout=18),
        "render_catalog": probe_http(f"{RENDER_BASE}/api/apex/catalog", timeout=18),
        "render_preview": probe_http(f"{RENDER_BASE}/previews/CDX-001.jpg", timeout=12),
        "shopify_public": probe_http(SHOPIFY_URL, timeout=14),
        "crm_stages": {},
        "syntax_errors": [],
    }
    obs["shopify_public"]["ok"] = bool(obs["shopify_public"]["ok"] and "/password" not in obs["shopify_public"]["url"].lower())

    crm_db = os.path.join(DATA_DIR, "pronode_crm.db")
    if os.path.exists(crm_db):
        try:
            with sqlite3.connect(crm_db) as con:
                obs["crm_stages"] = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
        except Exception as ex:
            obs["crm_error"] = str(ex)[:120]

    # Quick syntax gate on critical runtime modules
    for rel in ("cloud_gateway.py", "modules/revenue_streams_hub.py", "modules/nanobanana_4d_shader_engine.py",
                "modules/studio_voice_engine.py", "modules/publish_studio_v2_to_youtube.py",
                "modules/sovereign_100pt_autonomous_orchestrator.py"):
        fp = os.path.join(ROOT, rel)
        if os.path.exists(fp):
            try:
                py_compile.compile(fp, doraise=True)
            except Exception as ex:
                obs["syntax_errors"].append(f"{rel}: {str(ex).splitlines()[-1]}")
    return obs


def bounded_self_heal(obs):
    healed = []

    # Heal 1: Restart local Port 8010 gateway if down
    if not obs["local_8010"]["ok"]:
        launcher = os.path.join(MOD_DIR, "run_local_8010.py")
        pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.exists(launcher):
            _sp.Popen([pyw if os.path.exists(pyw) else sys.executable, launcher], cwd=ROOT, creationflags=_NOWIN)
            time.sleep(3)
            chk = probe_http("http://127.0.0.1:8010/api/streams/status", timeout=5)
            if chk["ok"]:
                obs["local_8010"] = chk
                healed.append("Restarted local Port 8010 gateway (HTTP 200 verified).")

    # Heal 2: Mirror static/previews -> modules/static/previews so local & Render stay in parity
    p1 = os.path.join(ROOT, "static", "previews")
    p2 = os.path.join(MOD_DIR, "static", "previews")
    if os.path.isdir(p1):
        os.makedirs(p2, exist_ok=True)
        mir = 0
        for fn in os.listdir(p1):
            if fn.lower().endswith(".jpg"):
                s, d = os.path.join(p1, fn), os.path.join(p2, fn)
                if not os.path.exists(d) or os.path.getsize(d) != os.path.getsize(s):
                    shutil.copy2(s, d)
                    mir += 1
        if mir:
            healed.append(f"Mirrored {mir} preview image(s) into modules/static/previews/.")

    # Heal 3: Prune stale temp artifacts (>24h) to keep disk & OneDrive sync lean
    purged = 0
    cutoff = time.time() - 86400
    for td in (os.path.join(ROOT, "logs", "overlay_tmp"), os.path.join(ROOT, "logs", "ultra_4k60_tmp"), os.path.join(ROOT, "logs", "studio_4k_tmp")):
        if os.path.isdir(td):
            for fn in os.listdir(td):
                fp = os.path.join(td, fn)
                if os.path.isfile(fp) and os.path.getmtime(fp) < cutoff and (".tmp." in fn or fn.endswith((".png", ".dry.mp3", ".bed.wav", ".vox.wav"))):
                    try:
                        os.remove(fp)
                        purged += 1
                    except Exception:
                        pass
    if purged:
        healed.append(f"Pruned {purged} stale temporary render file(s).")

    # Heal 4: Sync critical config/data/reports off-OneDrive to C:\SovereignCore_Backup
    bk_script = os.path.join(MOD_DIR, "backup_off_onedrive.py")
    if os.path.exists(bk_script):
        r = _sp.run([sys.executable, bk_script], cwd=ROOT, capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            healed.append("Verified off-OneDrive backup sync to C:\\SovereignCore_Backup.")

    # Heal 5: Release idle Ollama VRAM if free RAM is tight
    if obs["free_ram_mb"] < 1400:
        unload_ollama_vram()
        healed.append("Released idle Ollama VRAM/RAM under low-memory threshold.")

    return healed


def ai_structured_triage(obs, healed):
    model, avail = pick_local_ollama_model()
    issues = []
    if not obs["render_health"]["ok"]:
        issues.append(f"Render /api/health failed (HTTP {obs['render_health']['code']})")
    if not obs["render_catalog"]["ok"]:
        issues.append(f"Render /api/apex/catalog failed (HTTP {obs['render_catalog']['code']})")
    if not obs["render_preview"]["ok"]:
        issues.append(f"Render preview CDX-001.jpg failed (HTTP {obs['render_preview']['code']})")
    if not obs["shopify_public"]["ok"]:
        issues.append("Shopify storefront not public")
    if int(obs["crm_stages"].get("QUEUED_B2B", 0)) == 0:
        issues.append("QUEUED_B2B pipeline is 0 (needs fresh Apollo studio batch)")
    if obs["syntax_errors"]:
        issues.extend(obs["syntax_errors"])

    if not model:
        return {"model": "none", "available_models": avail, "issues": issues, "plan": ["Start Ollama or pull qwen3.5:2b-q4_K_M"]}

    prompt = (
        "You are an autonomous DevOps & revenue systems triage engine for Oracle Systems LLC "
        "(Windows 10, 7.82GB RAM, 4GB RTX 2050, 2.21Mb/s Frontier DSL, Render + Shopify + Printify + YouTube Irish 4K channel). "
        "Given the live telemetry below, output STRICT JSON with keys: "
        "'health_grade' (A-F), 'top_3_actions' (array of 3 concise, high-ROI concrete engineering/revenue actions), "
        "and 'risk_watch' (1 short sentence). No markdown fences.\n"
        f"TELEMETRY: {json.dumps({'free_ram_mb': obs['free_ram_mb'], 'free_disk_gb': obs['free_disk_gb'], 'issues': issues, 'healed': healed, 'crm': obs['crm_stages']})}"
    )
    triage_out = {"model": model, "available_models": avail, "issues": issues, "ai_response": {}}
    try:
        r = requests.post(
            "http://127.0.0.1:11434/api/generate",
            json={"model": model, "prompt": prompt, "format": "json", "stream": False, "keep_alive": 0},
            timeout=55,
        )
        if r.status_code == 200:
            raw = (r.json().get("response") or "").strip()
            try:
                triage_out["ai_response"] = json.loads(raw)
            except Exception:
                triage_out["ai_response"] = {"raw": raw[:320]}
    except Exception as ex:
        triage_out["ai_response"] = {"error": str(ex)[:140]}
    finally:
        unload_ollama_vram()
    return triage_out


def main():
    obs = observe_system()
    healed = bounded_self_heal(obs)
    triage = ai_structured_triage(obs, healed)

    state = {
        "ts_utc": utc_now(),
        "version": "AutonomousBrainV3",
        "observation": obs,
        "healed_actions": healed,
        "ai_triage": triage,
    }
    os.makedirs(REP_DIR, exist_ok=True)
    with open(STATE_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, indent=2)

    ai_resp = triage.get("ai_response") or {}
    lines = [
        f"# SovereignCore Autonomous Brain V3 ({state['ts_utc']})",
        f"- **Local AI Model Used:** `{triage.get('model')}` (VRAM immediately released via `keep_alive=0`)",
        f"- **Health Grade:** `{ai_resp.get('health_grade', 'N/A')}` | **Free RAM:** `{obs['free_ram_mb']} MB` | **Free Disk:** `{obs['free_disk_gb']} GB`",
        f"- **Live Render:** health=`{obs['render_health']['code']}` | catalog=`{obs['render_catalog']['code']}` | preview=`{obs['render_preview']['code']}`",
        f"- **Shopify Public:** `{obs['shopify_public']['ok']}` | **Local 8010:** `{obs['local_8010']['ok']}`",
        "",
        "## Self-Heal Actions Executed",
    ] + ([f"- {x}" for x in healed] or ["- None required"]) + [
        "",
        "## Open Issues Detected",
    ] + ([f"- {x}" for x in triage.get("issues") or []] or ["- ZERO OPEN SYSTEM ISSUES"]) + [
        "",
        "## AI-Prioritized Top 3 Next Actions",
    ] + ([f"- {x}" for x in (ai_resp.get("top_3_actions") or [])] or [f"- {ai_resp}"])

    with open(LOG_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    print("=" * 78)
    print(f" AUTONOMOUS BRAIN V3 | Model={triage.get('model')} | Grade={ai_resp.get('health_grade', 'N/A')} | OpenIssues={len(triage.get('issues') or [])}")
    print("=" * 78)
    print(f"  [RENDER]  health={obs['render_health']['code']} | catalog={obs['render_catalog']['code']} | preview={obs['render_preview']['code']}")
    print(f"  [LOCAL]   Port8010={obs['local_8010']['ok']} | FreeRAM={obs['free_ram_mb']} MB | Disk={obs['free_disk_gb']} GB")
    print(f"  [HEALED]  {len(healed)} action(s): " + ("; ".join(healed) if healed else "system clean"))
    if triage.get("issues"):
        print("  [ISSUES]  " + " | ".join(triage["issues"]))
    for act in (ai_resp.get("top_3_actions") or [])[:3]:
        print(f"  [AI NEXT] -> {act}")
    print(f"  [SAVED]   {LOG_MD}")
    print("=" * 78)


if __name__ == "__main__":
    main()
