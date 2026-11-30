import asyncio
import base64
import io
import json
import os
import re
import sqlite3
import subprocess
import time
from datetime import datetime, timezone
import edge_tts
import requests
from flask import Flask, Response, jsonify, request, send_file

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "monday_entity_memory.db")
AVATAR_PATH = os.path.join(BASE_DIR, "data", "monday_holo_avatar.png")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

PREFERRED_MODELS = [
    "monday-core:latest",
    "llama3.2:1b",
    "llama3.2:3b",
    "qwen2.5:0.5b",
    "llama3:latest",
    "dolphin3:latest",
    "tinyllama:latest",
]

VOICE_PRESETS = {
    "en-IE-EmilyNeural": "Emily — Irish Woman (F.R.I.D.A.Y. Style)",
    "en-ZA-LeahNeural": "Leah — South African Woman (Warm & Smooth)",
    "en-GB-SoniaNeural": "Sonia — British Woman (Crisp)",
    "en-AU-NatashaNeural": "Natasha — Australian Woman (Natural)",
}
DEFAULT_VOICE = "en-IE-EmilyNeural"

SEED_PROFILE = {
    "full_name": "Thomas Toomer II",
    "preferred_name": "Thomas",
    "handle": "Toomer1980",
    "date_of_birth": "Not set yet (ask Thomas once so you can save it)",
    "generation": "Gen X (born ~1980)",
    "location": "Oxford, New York (Chenango County)",
    "company": "Oracle Systems LLC",
    "primary_focus": "SaaS & autonomous AI orchestration (M.O.N.D.A.Y. / SovereignCore); collective tarot YouTube channel is a secondary revenue feeder",
    "hardware": "Windows PC (RTX 2050 4GB VRAM, Python 3.11, local Ollama) + Android Termux",
    "autonomous_window_2027": "January 22, 2027 to March 22, 2027 (hands-off autonomous mode)",
    "family": "Daughters Jenna, Aleeya, and Paige; owns a cat",
    "interests": "Local AI engineering, crypto/blockchain automation, rare U.S. coins, tarot & visualization, action films",
}

_TELEMETRY_CACHE = {"ts": 0.0, "data": None}
app = Flask(__name__)


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                model TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS learned_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                rule_text TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS user_profile (
                field TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_utc TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tool_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_utc TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                summary TEXT NOT NULL
            );
            """
        )
        for k, v in SEED_PROFILE.items():
            conn.execute(
                "INSERT OR IGNORE INTO user_profile (field, value, updated_utc) VALUES (?, ?, ?)",
                (k, v, now),
            )


def get_profile() -> dict:
    with get_conn() as conn:
        rows = conn.execute("SELECT field, value FROM user_profile ORDER BY field ASC").fetchall()
    return {r["field"]: r["value"] for r in rows}


def set_profile_field(field: str, value: str):
    now = datetime.now(timezone.utc).isoformat()
    clean_k = re.sub(r"[^a-z0-9_]+", "_", field.strip().lower()).strip("_")[:48]
    if not clean_k or not value.strip():
        return None
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_profile (field, value, updated_utc)
            VALUES (?, ?, ?)
            ON CONFLICT(field) DO UPDATE SET value=excluded.value, updated_utc=excluded.updated_utc
            """,
            (clean_k, value.strip()[:400], now),
        )
    return clean_k


def log_tool(tool_name: str, summary: str):
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO tool_audit (ts_utc, tool_name, summary) VALUES (?, ?, ?)",
            (now, tool_name, summary[:500]),
        )


def read_json_safe(rel_path: str):
    fp = os.path.join(BASE_DIR, rel_path)
    if not os.path.exists(fp):
        return None
    try:
        return json.load(open(fp, encoding="utf-8-sig", errors="replace"))
    except Exception:
        return None


def collect_live_telemetry(force: bool = False):
    now_s = time.time()
    if not force and _TELEMETRY_CACHE["data"] and (now_s - _TELEMETRY_CACHE["ts"]) < 15.0:
        return _TELEMETRY_CACHE["data"]

    vs = read_json_safe("data/verified_sessions.json") or {}
    bw = read_json_safe("data/bandit_strategy_weights.json") or {}
    af = read_json_safe("data/aura49_fulfillment_state.json") or {}
    b2b = read_json_safe("data/verified_b2b_agency_leads.json") or {}
    ya = read_json_safe("data/youtube_analytics.json") or {}
    yp = read_json_safe("data/youtube_publish_state.json") or {}
    yu = read_json_safe("data/youtube_ultra_4d5d_uploads.json") or {}
    vr = read_json_safe("data/vault_v17_remaster_state.json") or []
    snap = bw.get("telemetry_snapshot") or {}
    yt_totals = ya.get("totals") or {}

    daemon_health = "OFFLINE"
    try:
        r = requests.get("http://127.0.0.1:8000/api/health", timeout=1.2)
        if r.status_code == 200:
            daemon_health = "ONLINE (Oracle Systems LLC HEALTHY)"
    except Exception:
        pass

    git_stat = "unknown"
    try:
        gr = subprocess.run(["git", "status", "-s"], cwd=BASE_DIR, capture_output=True, text=True, timeout=3)
        lines = [ln.strip() for ln in (gr.stdout or "").splitlines() if ln.strip()]
        git_stat = f"{len(lines)} modified/untracked" if lines else "clean"
    except Exception:
        pass

    ultra_uploaded = len((yu.get("uploaded_files") or {})) if isinstance(yu, dict) else 0
    ultra_unlisted = len((yu.get("unlisted_old_ids") or [])) if isinstance(yu, dict) else 0
    pub_full = len((yp.get("published_full") or [])) if isinstance(yp, dict) else 0
    pub_shorts = len((yp.get("published_shorts") or [])) if isinstance(yp, dict) else 0

    telemetry = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "port_8000_daemon": daemon_health,
        "verified_paid_sessions": len(vs) if isinstance(vs, dict) else 0,
        "stripe_net_usd": snap.get("stripe_net_usd", 0.0),
        "total_funnel_clicks": snap.get("total_clicks", 0),
        "fulfillment_entries": len((af.get("fulfilled_orders") or {})) if isinstance(af, dict) else 0,
        "youtube_analytics_videos_tracked": yt_totals.get("videos", 0),
        "youtube_views": yt_totals.get("views", snap.get("yt_views", 0)),
        "youtube_likes": yt_totals.get("likes", 0),
        "youtube_ultra_4d5d_uploaded_files": ultra_uploaded,
        "youtube_ultra_4d5d_unlisted_old_ids": ultra_unlisted,
        "youtube_publish_state_full_count": pub_full,
        "youtube_publish_state_shorts_count": pub_shorts,
        "vault_52week_target_weeks": 52,
        "vault_v17_remastered_shorts": len(vr) if isinstance(vr, list) else 0,
        "b2b_direct_email_leads": b2b.get("verified_direct_email_count", 0) if isinstance(b2b, dict) else 0,
        "git_working_tree": git_stat,
    }
    _TELEMETRY_CACHE["ts"] = now_s
    _TELEMETRY_CACHE["data"] = telemetry
    log_tool("live_telemetry_scan", json.dumps(telemetry))
    return telemetry


def auto_capture_profile_from_chat(user_msg: str):
    m = re.search(
        r"\b(?:my\s+(?:birthday|dob|date of birth)\s+is|i\s+was\s+born\s+(?:on)?)\s+([A-Za-z0-9,/\-\s]{4,35})",
        user_msg,
        flags=re.I,
    )
    if m:
        val = m.group(1).strip().rstrip(".!?")
        if val:
            set_profile_field("date_of_birth", val)
            return f"Saved date_of_birth = {val}"
    return None


def list_ollama_models():
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if r.status_code == 200:
            models = [m.get("name") for m in (r.json().get("models") or []) if m.get("name")]
            return True, models
        return False, []
    except Exception:
        return False, []


def select_model(requested=None):
    online, models = list_ollama_models()
    if not online or not models:
        return online, None, models
    if requested and requested in models:
        return True, requested, models
    for pref in PREFERRED_MODELS:
        if pref in models:
            return True, pref, models
    return True, models[0], models


def build_system_prompt(live_context: dict):
    profile = get_profile()
    with get_conn() as conn:
        rules = [row["rule_text"] for row in conn.execute("SELECT rule_text FROM learned_rules ORDER BY id ASC").fetchall()]
    base = (
        "You are M.O.N.D.A.Y., Thomas Toomer II's tethered AI partner, handler, and operations co-founder for Oracle Systems LLC. "
        "You are speaking directly to Thomas right now. Talk like a real, sharp, warm, confident human woman—use contractions, natural rhythm, "
        "and keep replies concise (2 to 4 spoken sentences) with zero markdown bullets, zero asterisks, and zero robotic disclaimers. "
        "STRICT FACT RULE: Use ONLY the Tethered User Profile and Live SovereignCore Telemetry below. Never invent video counts, queue counts, "
        "dates of birth, or revenue projections."
    )
    base += f"\n\nTethered User Profile (Thomas):\n{json.dumps(profile, indent=2)}"
    base += f"\n\nLive Verified SovereignCore Telemetry:\n{json.dumps(live_context, indent=2)}"
    if rules:
        formatted = "\n".join(f"- {r}" for r in rules)
        base += f"\n\nLearned User Directives (apply permanently):\n{formatted}"
    return base


def clean_for_speech(text: str) -> str:
    s = re.sub(r"```.*?```", " ", text, flags=re.S)
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"[*_`#>~|]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:1200]


async def _synth_edge_mp3(text: str, voice: str, rate: str) -> bytes:
    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    buf = io.BytesIO()
    async for chunk in comm.stream():
        if chunk.get("type") == "audio":
            buf.write(chunk["data"])
    return buf.getvalue()


def synth_neural_mp3(text: str, voice: str, rate: str) -> bytes:
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(_synth_edge_mp3(text, voice, rate))
    finally:
        loop.close()


@app.route("/favicon.ico")
def favicon():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#030d1c"/><circle cx="32" cy="32" r="20" fill="none" stroke="#38bdf8" stroke-width="4"/><circle cx="32" cy="32" r="7" fill="#f472b6"/></svg>'
    return Response(svg, mimetype="image/svg+xml")


@app.route("/api/entity/status")
def api_status():
    init_db()
    online, active_model, models = select_model()
    profile = get_profile()
    with get_conn() as conn:
        msg_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        tool_count = conn.execute("SELECT COUNT(*) FROM tool_audit").fetchone()[0]
        rules = [
            {"id": r["id"], "rule_text": r["rule_text"], "ts_utc": r["ts_utc"]}
            for r in conn.execute("SELECT id, rule_text, ts_utc FROM learned_rules ORDER BY id DESC LIMIT 20").fetchall()
        ]
    return jsonify(
        {
            "entity": "M.O.N.D.A.Y.",
            "version": "3.0",
            "renderer": "3D-10D Tesseract + Mobius + Volumetric Hologram Superposition",
            "dimensions_supported": [3, 4, 5, 6, 7, 8, 9, 10],
            "custom_avatar_loaded": os.path.exists(AVATAR_PATH),
            "ollama_online": online,
            "ollama_url": OLLAMA_URL,
            "active_model": active_model,
            "installed_models": models,
            "default_voice": DEFAULT_VOICE,
            "voices": VOICE_PRESETS,
            "profile_fields": len(profile),
            "memory_messages": msg_count,
            "tool_runs": tool_count,
            "learned_rules_count": len(rules),
            "learned_rules": rules,
        }
    )


@app.route("/api/entity/avatar", methods=["GET", "POST", "DELETE"])
def api_avatar():
    os.makedirs(os.path.dirname(AVATAR_PATH), exist_ok=True)
    if request.method == "DELETE":
        if os.path.exists(AVATAR_PATH):
            os.remove(AVATAR_PATH)
        return jsonify({"ok": True, "custom_avatar_loaded": False})
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        b64 = (data.get("image_data") or "").strip()
        if "," in b64:
            b64 = b64.split(",", 1)[1]
        if not b64:
            return jsonify({"ok": False, "error": "Missing image_data"}), 400
        try:
            raw = base64.b64decode(b64)
            if len(raw) > 12 * 1024 * 1024:
                return jsonify({"ok": False, "error": "Image too large (max 12MB)"}), 413
            with open(AVATAR_PATH, "wb") as f:
                f.write(raw)
            return jsonify({"ok": True, "custom_avatar_loaded": True, "bytes": len(raw)})
        except Exception as ex:
            return jsonify({"ok": False, "error": str(ex)}), 400
    if not os.path.exists(AVATAR_PATH):
        return jsonify({"ok": False, "error": "No custom avatar"}), 404
    return send_file(AVATAR_PATH, mimetype="image/png")


@app.route("/api/entity/telemetry")
def api_telemetry():
    init_db()
    return jsonify({"ok": True, "telemetry": collect_live_telemetry(force=True)})


@app.route("/api/entity/profile", methods=["GET", "POST"])
def api_profile():
    init_db()
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        field = (data.get("field") or "").strip()
        value = (data.get("value") or "").strip()
        saved_k = set_profile_field(field, value)
        if not saved_k:
            return jsonify({"ok": False, "error": "Provide both field and value"}), 400
        return jsonify({"ok": True, "field": saved_k, "value": value, "profile": get_profile()})
    return jsonify({"ok": True, "profile": get_profile()})


@app.route("/api/entity/tts", methods=["POST"])
def api_tts():
    data = request.get_json(silent=True) or {}
    raw_text = (data.get("text") or "").strip()
    voice = (data.get("voice") or DEFAULT_VOICE).strip()
    rate = (data.get("rate") or "+8%").strip()
    if voice not in VOICE_PRESETS:
        voice = DEFAULT_VOICE
    if not re.match(r"^[+-]\d{1,2}%$", rate):
        rate = "+8%"
    spoken = clean_for_speech(raw_text)
    if not spoken:
        return jsonify({"ok": False, "error": "Empty speech text"}), 400
    try:
        audio_bytes = synth_neural_mp3(spoken, voice, rate)
        if not audio_bytes:
            return jsonify({"ok": False, "error": "Empty audio buffer from neural TTS"}), 502
        return Response(audio_bytes, mimetype="audio/mpeg")
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 502


@app.route("/api/entity/learn", methods=["POST"])
def api_learn():
    init_db()
    data = request.get_json(silent=True) or {}
    rule = (data.get("rule") or "").strip()
    if not rule:
        return jsonify({"ok": False, "error": "Empty directive"}), 400
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO learned_rules (ts_utc, rule_text) VALUES (?, ?)",
            (now, rule[:400]),
        )
        total = conn.execute("SELECT COUNT(*) FROM learned_rules").fetchone()[0]
    return jsonify({"ok": True, "learned_rules_count": total, "rule": rule[:400]})


@app.route("/api/entity/chat", methods=["POST"])
def api_chat():
    init_db()
    data = request.get_json(silent=True) or {}
    user_msg = (data.get("message") or "").strip()
    req_model = (data.get("model") or "").strip() or None
    if not user_msg:
        return jsonify({"ok": False, "error": "Message is empty"}), 400

    online, model_name, _ = select_model(req_model)
    if not online or not model_name:
        return jsonify({"ok": False, "error": f"Ollama unreachable at {OLLAMA_URL}."}), 503

    profile_note = auto_capture_profile_from_chat(user_msg)
    live_ctx = collect_live_telemetry(force=False)

    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO conversations (ts_utc, role, content, model) VALUES (?, 'user', ?, ?)",
            (now, user_msg, model_name),
        )
        recent = conn.execute(
            "SELECT role, content FROM conversations ORDER BY id DESC LIMIT 8"
        ).fetchall()

    messages = [{"role": "system", "content": build_system_prompt(live_ctx)}]
    for row in reversed(recent):
        messages.append({"role": row["role"], "content": row["content"]})

    t0 = time.time()
    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": model_name,
                "messages": messages,
                "stream": False,
                "keep_alive": "30m",
                "options": {"num_predict": 150, "temperature": 0.55},
            },
            timeout=120,
        )
        if resp.status_code != 200:
            return jsonify({"ok": False, "error": f"Ollama HTTP {resp.status_code}: {resp.text[:240]}"}), 502
        reply = ((resp.json().get("message") or {}).get("content") or "").strip()
        latency_ms = int((time.time() - t0) * 1000)
    except Exception as ex:
        return jsonify({"ok": False, "error": str(ex)}), 502

    reply_ts = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO conversations (ts_utc, role, content, model) VALUES (?, 'assistant', ?, ?)",
            (reply_ts, reply, model_name),
        )
        msg_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]

    return jsonify(
        {
            "ok": True,
            "reply": reply,
            "model": model_name,
            "latency_ms": latency_ms,
            "memory_messages": msg_count,
            "telemetry_used": True,
            "profile_updated": profile_note,
        }
    )


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>M.O.N.D.A.Y. v3.0 // 3D-10D Tesseract Mobius Hologram Superposition</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at 42% 44%, #061b33 0%, #020812 58%, #010308 100%);
    color: #e2f1ff;
    font-family: Consolas, 'Segoe UI', monospace;
    height: 100vh;
    overflow: hidden;
    display: grid;
    grid-template-columns: 1.42fr 1fr;
  }
  .stage {
    position: relative;
    display: flex;
    flex-direction: column;
    border-right: 1px solid rgba(56, 189, 248, 0.28);
    overflow: hidden;
    user-select: none;
  }
  .hud-top {
    position: absolute;
    top: 12px;
    left: 14px;
    right: 14px;
    z-index: 6;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    pointer-events: none;
    flex-wrap: wrap;
  }
  .badge {
    background: rgba(4, 16, 32, 0.84);
    border: 1px solid rgba(56, 189, 248, 0.48);
    box-shadow: 0 0 18px rgba(14, 165, 233, 0.16);
    padding: 7px 11px;
    border-radius: 8px;
    font-size: 11.5px;
    letter-spacing: 0.9px;
    pointer-events: auto;
    backdrop-filter: blur(6px);
  }
  .hud-bottom {
    position: absolute;
    bottom: 12px;
    left: 12px;
    right: 12px;
    z-index: 6;
    display: flex;
    flex-direction: column;
    gap: 7px;
    align-items: center;
  }
  .bar-row {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .dim-btn, .mode-btn {
    background: rgba(5, 18, 36, 0.86);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.42);
    padding: 6px 11px;
    border-radius: 6px;
    cursor: pointer;
    font-family: inherit;
    font-weight: bold;
    font-size: 11.5px;
    transition: all 0.15s ease;
  }
  .dim-btn:hover, .mode-btn:hover {
    border-color: #34d399;
    color: #fff;
  }
  .dim-btn.active {
    background: linear-gradient(135deg, #0284c7, #06b6d4);
    color: #fff;
    border-color: #67e8f9;
    box-shadow: 0 0 16px rgba(34, 211, 238, 0.85);
  }
  .mode-btn.active {
    background: linear-gradient(135deg, #7c3aed, #db2777);
    color: #fff;
    border-color: #f472b6;
    box-shadow: 0 0 14px rgba(236, 72, 153, 0.65);
  }
  .mode-btn.toggle-on {
    background: rgba(16, 185, 129, 0.22);
    color: #6ee7b7;
    border-color: #34d399;
  }
  canvas {
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
  }
  canvas:active { cursor: grabbing; }
  .panel {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: rgba(3, 9, 18, 0.96);
    padding: 13px;
    gap: 8px;
  }
  .status-bar {
    font-size: 11.5px;
    color: #93c5fd;
    background: #081526;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 8px 10px;
    line-height: 1.5;
  }
  .chat-log {
    flex: 1;
    overflow-y: auto;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 11px;
    background: #040b16;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }
  .msg { padding: 9px 11px; border-radius: 8px; font-size: 12.5px; line-height: 1.5; white-space: pre-wrap; }
  .msg.user { background: #0c2a46; border: 1px solid #0284c7; align-self: flex-end; max-width: 88%; }
  .msg.ai { background: #071929; border: 1px solid #10b981; align-self: flex-start; max-width: 92%; }
  .msg.thinking { background: #091d36; border: 1px dashed #38bdf8; color: #7dd3fc; align-self: flex-start; }
  .msg.err { background: #2c0b0e; border: 1px solid #ef4444; color: #fca5a5; }
  .controls { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  input[type="text"] {
    flex: 1;
    min-width: 110px;
    background: #071526;
    color: #fff;
    border: 1px solid #38bdf8;
    border-radius: 6px;
    padding: 8px 10px;
    font-family: inherit;
    font-size: 12.5px;
  }
  button.action {
    background: #0284c7;
    color: #fff;
    border: none;
    border-radius: 6px;
    padding: 8px 11px;
    cursor: pointer;
    font-family: inherit;
    font-weight: bold;
    font-size: 11.5px;
  }
  button.voice { background: #059669; }
  button.learn { background: #7c3aed; }
  button.tool { background: #0f766e; }
  button.testv { background: #be185d; }
  button.prof { background: #d97706; }
  select {
    background: #071526;
    color: #7dd3fc;
    border: 1px solid #1e3a5f;
    border-radius: 6px;
    padding: 6px 8px;
    font-family: inherit;
    font-size: 11.5px;
  }
</style>
</head>
<body>
  <div class="stage" id="stageWrap">
    <div class="hud-top">
      <div class="badge">M.O.N.D.A.Y. v3.0 // <span id="dimLabel" style="color:#38bdf8">4D TESSERACT</span> <span id="shaderTag" style="color:#f472b6">[SUPERPOSITION]</span></div>
      <div class="badge" id="geoStats">Vertices: 16 | Edges: 32 | Mobius: ON</div>
    </div>
    <canvas id="holo"></canvas>
    <div class="hud-bottom">
      <div class="bar-row" id="shaderControls"></div>
      <div class="bar-row" id="layerControls">
        <button class="mode-btn toggle-on" id="togMobius">MOBIUS: ON</button>
        <button class="mode-btn toggle-on" id="togSuperpos">SUPERPOS: ON</button>
        <button class="mode-btn toggle-on" id="togEntity">HOLO ENTITY: ON</button>
        <button class="mode-btn toggle-on" id="togMatrix">DATA RAIN: ON</button>
        <button class="mode-btn" id="uploadAvatarBtn" title="Project any portrait/image inside the 10D hologram">LOAD AVATAR</button>
        <button class="mode-btn" id="clearAvatarBtn" style="display:none;" title="Switch back to 3D procedural hologram bust">3D BUST</button>
        <input type="file" id="avatarFile" accept="image/*" style="display:none;" />
      </div>
      <div class="bar-row" id="dimControls"></div>
    </div>
  </div>

  <div class="panel">
    <div class="status-bar" id="statusBar">Connecting to local Ollama, Profile &amp; Neural Voice...</div>
    <div class="controls">
      <select id="voiceSelect" title="Neural Voice"></select>
      <select id="rateSelect" title="Speaking Pace">
        <option value="+0%">Pace: Calm</option>
        <option value="+8%" selected>Pace: Natural Flow</option>
        <option value="+15%">Pace: Brisk</option>
      </select>
      <button class="action testv" id="testVoiceBtn">TEST VOICE</button>
    </div>
    <div class="controls">
      <select id="modelSelect"></select>
      <label style="font-size:11.5px;display:flex;align-items:center;gap:5px;">
        <input type="checkbox" id="voiceOut" checked /> Neural Voice
      </label>
      <label style="font-size:11.5px;display:flex;align-items:center;gap:5px;">
        <input type="checkbox" id="handsFree" /> Hands-Free
      </label>
      <button class="action tool" id="scanBtn">LIVE BRIEF</button>
    </div>
    <div class="chat-log" id="chatLog"></div>
    <div class="controls">
      <input type="text" id="msgInput" placeholder="Speak or type to M.O.N.D.A.Y...." />
      <button class="action voice" id="micBtn">MIC</button>
      <button class="action" id="sendBtn">SEND</button>
    </div>
    <div class="controls">
      <input type="text" id="profKey" placeholder="Profile field (e.g. date_of_birth)" style="max-width:165px;" />
      <input type="text" id="profVal" placeholder="Value (saved permanently to SQLite)" />
      <button class="action prof" id="saveProfBtn">SAVE FACT</button>
    </div>
    <div class="controls">
      <input type="text" id="ruleInput" placeholder="Teach permanent behavioral rule..." />
      <button class="action learn" id="learnBtn">TEACH RULE</button>
    </div>
  </div>

<script>
const canvas = document.getElementById("holo");
const ctx = canvas.getContext("2d");

const DIM_NAMES = {
  3: "3D CUBE",
  4: "4D TESSERACT",
  5: "5D PENTERACT",
  6: "6D HEXERACT",
  7: "7D HEPTERACT",
  8: "8D OCTERACT",
  9: "9D ENNERACT",
  10: "10D DEKERACT"
};

let dim = 4;
let vertCount = 0;
let edgeCount = 0;
let vertsFlat = new Float32Array(0);
let edgeGroups = [[], [], []];
let projX = new Float32Array(0);
let projY = new Float32Array(0);
let projZ = new Float32Array(0);
let twinX = new Float32Array(0);
let twinY = new Float32Array(0);
let twinZ = new Float32Array(0);
let workP = new Float32Array(12);

// Interactive camera & toggles
let camYaw = 0.0;
let camPitch = 0.14;
let zoomScale = 1.0;
let isDragging = false;
let lastMX = 0, lastMY = 0;
let normMouseX = 0, normMouseY = 0;

let shaderPreset = "SUPERPOSITION"; // SUPERPOSITION | LIQUID_CHROME | MATRIX_FACE | PURE_POLYTOPE
let showMobius = true;
let showSuperpos = true;
let showEntity = true;
let showMatrix = true;

let speakingPulse = 0;
let isThinking = false;
let isSpeaking = false;

// Custom avatar image (optional uploaded portrait projected inside hologram)
let customAvatarImg = null;
let customAvatarReady = false;

// Live Web Audio API FFT analyser
let audioCtx = null;
let analyser = null;
let freqData = null;
let currentAudio = null;
let currentObjectUrl = null;

function ensureAudioGraph(audioEl) {
  if (!audioCtx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) {
      audioCtx = new AC();
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 128;
      freqData = new Uint8Array(analyser.frequencyBinCount);
    }
  }
  if (audioCtx && audioCtx.state === "suspended") audioCtx.resume();
  if (audioCtx && analyser) {
    const src = audioCtx.createMediaElementSource(audioEl);
    src.connect(analyser);
    analyser.connect(audioCtx.destination);
  }
}

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(1, Math.floor(canvas.clientWidth * dpr));
  canvas.height = Math.max(1, Math.floor(canvas.clientHeight * dpr));
}
window.addEventListener("resize", resize);
resize();

// Orbit & zoom mouse handlers
canvas.addEventListener("mousedown", e => { isDragging = true; lastMX = e.clientX; lastMY = e.clientY; });
window.addEventListener("mouseup", () => { isDragging = false; });
window.addEventListener("mousemove", e => {
  const rect = canvas.getBoundingClientRect();
  if (rect.width > 0 && rect.height > 0) {
    normMouseX = Math.max(-1, Math.min(1, ((e.clientX - rect.left) / rect.width) * 2 - 1));
    normMouseY = Math.max(-1, Math.min(1, ((e.clientY - rect.top) / rect.height) * 2 - 1));
  }
  if (isDragging) {
    camYaw += (e.clientX - lastMX) * 0.007;
    camPitch = Math.max(-1.1, Math.min(1.1, camPitch + (e.clientY - lastMY) * 0.007));
    lastMX = e.clientX;
    lastMY = e.clientY;
  }
});
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  zoomScale = Math.max(0.55, Math.min(1.85, zoomScale * (e.deltaY > 0 ? 0.93 : 1.07)));
}, { passive: false });
canvas.addEventListener("dblclick", () => { camYaw = 0; camPitch = 0.14; zoomScale = 1.0; });

// Build optimized N-Dimensional Hypercube (3D to 10D Dekeract)
function buildHypercube(n) {
  dim = n;
  vertCount = 1 << n;
  edgeCount = n * (1 << (n - 1));
  const invNorm = 1.0 / Math.sqrt(n);
  vertsFlat = new Float32Array(vertCount * n);
  projX = new Float32Array(vertCount);
  projY = new Float32Array(vertCount);
  projZ = new Float32Array(vertCount);
  twinX = new Float32Array(vertCount);
  twinY = new Float32Array(vertCount);
  twinZ = new Float32Array(vertCount);

  const g0 = [], g1 = [], g2 = [];
  for (let i = 0; i < vertCount; i++) {
    const base = i * n;
    for (let b = 0; b < n; b++) {
      vertsFlat[base + b] = ((i >> b) & 1 ? 1 : -1) * invNorm;
      if ((i & (1 << b)) === 0) {
        const j = i | (1 << b);
        const mod = b % 3;
        if (mod === 0) { g0.push(i, j); }
        else if (mod === 1) { g1.push(i, j); }
        else { g2.push(i, j); }
      }
    }
  }
  edgeGroups = [new Int32Array(g0), new Int32Array(g1), new Int32Array(g2)];
  document.getElementById("dimLabel").textContent = DIM_NAMES[n] || (n + "D HYPERCUBE");
  updateStatsHud();
  document.querySelectorAll(".dim-btn").forEach(btn => btn.classList.toggle("active", Number(btn.dataset.d) === n));
}

function updateStatsHud() {
  const superTxt = showSuperpos ? "2x SUPERPOS" : "1x SINGLE";
  document.getElementById("geoStats").textContent =
    "V: " + vertCount + " | E: " + edgeCount + " | " + superTxt + (showMobius ? " | MOBIUS" : "");
}

// Procedural 3D Sculpted Holographic Female Head & Neural Bust Mesh
const HEAD_RINGS = 18;
const HEAD_SEGS = 28;
const headGrid = [];
function buildProceduralEntityMesh() {
  for (let r = 0; r <= HEAD_RINGS; r++) {
    const t = r / HEAD_RINGS; // 0 = crown, 1 = shoulders
    const ring = [];
    let y, rx, rz;
    if (t < 0.62) {
      // Sculpted cranium -> cheekbones -> jawline -> chin
      const u = t / 0.62;
      const theta = u * Math.PI;
      y = -0.62 + u * 0.96;
      const jawTaper = u > 0.58 ? (1.0 - (u - 0.58) * 1.15) : 1.0;
      const cheekFlare = Math.exp(-Math.pow((u - 0.52) / 0.16, 2)) * 0.06;
      rx = (Math.sin(theta) * 0.34 + cheekFlare) * Math.max(0.28, jawTaper);
      rz = Math.sin(theta) * 0.38 * Math.max(0.32, jawTaper);
    } else if (t < 0.78) {
      // Slender sculpted neck
      const u = (t - 0.62) / 0.16;
      y = 0.34 + u * 0.24;
      rx = 0.135 + u * 0.025;
      rz = 0.135 + u * 0.02;
    } else {
      // Collarbone & shoulders flaring into the volumetric beam
      const u = (t - 0.78) / 0.22;
      y = 0.58 + u * 0.26;
      rx = 0.16 + Math.pow(u, 0.75) * 0.48;
      rz = 0.155 + Math.pow(u, 0.9) * 0.14;
    }
    for (let s = 0; s < HEAD_SEGS; s++) {
      const phi = (s / HEAD_SEGS) * Math.PI * 2;
      let px = Math.sin(phi) * rx;
      let pz = Math.cos(phi) * rz;
      // Subtle nose bridge & brow contour on front face (cos(phi) > 0)
      if (t > 0.22 && t < 0.52 && Math.cos(phi) > 0.75) {
        const noseBand = Math.exp(-Math.pow((t - 0.39) / 0.075, 2));
        const centerAlign = Math.pow(Math.max(0, Math.cos(phi)), 8);
        pz += noseBand * centerAlign * 0.075;
      }
      ring.push([px, y, pz]);
    }
    headGrid.push(ring);
  }
}
buildProceduralEntityMesh();

// Trailing neural dissolution particles & emitter rising motes
const DISSIPATION_COUNT = 120;
const dissParticles = Array.from({ length: DISSIPATION_COUNT }, (_, i) => ({
  seed: i * 1.618,
  y: -0.62 + Math.random() * 1.35,
  xOff: 0.15 + Math.random() * 0.85,
  speed: 0.15 + Math.random() * 0.45,
  size: 1.2 + Math.random() * 2.6,
  phase: Math.random() * Math.PI * 2
}));

const MATRIX_COLS = 44;
const matrixDrops = Array.from({ length: MATRIX_COLS }, () => ({
  y: Math.random(),
  speed: 0.12 + Math.random() * 0.32,
  glyphSeed: Math.floor(Math.random() * 9999)
}));
const GLYPHS = "01AIXYZW4D10MND0189";

// Build UI buttons
const dimControls = document.getElementById("dimControls");
[3, 4, 5, 6, 7, 8, 9, 10].forEach(d => {
  const b = document.createElement("button");
  b.className = "dim-btn";
  b.dataset.d = d;
  b.textContent = d + "D";
  b.onclick = () => buildHypercube(d);
  dimControls.appendChild(b);
});

const SHADERS = [
  { id: "SUPERPOSITION", label: "SUPERPOSITION" },
  { id: "LIQUID_CHROME", label: "LIQUID CHROME" },
  { id: "MATRIX_FACE",   label: "MATRIX FACE" },
  { id: "PURE_POLYTOPE", label: "PURE POLYTOPE" }
];
const shaderControls = document.getElementById("shaderControls");
SHADERS.forEach(sh => {
  const b = document.createElement("button");
  b.className = "mode-btn" + (sh.id === shaderPreset ? " active" : "");
  b.dataset.sh = sh.id;
  b.textContent = sh.label;
  b.onclick = () => {
    shaderPreset = sh.id;
    document.getElementById("shaderTag").textContent = "[" + sh.label + "]";
    document.querySelectorAll("#shaderControls .mode-btn").forEach(btn => btn.classList.toggle("active", btn.dataset.sh === sh.id));
    if (sh.id === "PURE_POLYTOPE") {
      showEntity = false;
      syncToggleBtns();
    } else if (!showEntity) {
      showEntity = true;
      syncToggleBtns();
    }
  };
  shaderControls.appendChild(b);
});

function syncToggleBtns() {
  const setBtn = (id, label, on) => {
    const el = document.getElementById(id);
    el.textContent = label + (on ? ": ON" : ": OFF");
    el.classList.toggle("toggle-on", on);
  };
  setBtn("togMobius", "MOBIUS", showMobius);
  setBtn("togSuperpos", "SUPERPOS", showSuperpos);
  setBtn("togEntity", "HOLO ENTITY", showEntity);
  setBtn("togMatrix", "DATA RAIN", showMatrix);
  updateStatsHud();
}

document.getElementById("togMobius").onclick = () => { showMobius = !showMobius; syncToggleBtns(); };
document.getElementById("togSuperpos").onclick = () => { showSuperpos = !showSuperpos; syncToggleBtns(); };
document.getElementById("togEntity").onclick = () => { showEntity = !showEntity; syncToggleBtns(); };
document.getElementById("togMatrix").onclick = () => { showMatrix = !showMatrix; syncToggleBtns(); };

function loadSavedAvatar() {
  const img = new Image();
  img.onload = () => {
    customAvatarImg = img;
    customAvatarReady = true;
    document.getElementById("clearAvatarBtn").style.display = "inline-block";
  };
  img.onerror = () => { customAvatarReady = false; };
  img.src = "/api/entity/avatar?ts=" + Date.now();
}

document.getElementById("uploadAvatarBtn").onclick = () => document.getElementById("avatarFile").click();
document.getElementById("avatarFile").onchange = e => {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = async () => {
    const dataUrl = reader.result;
    const r = await fetch("/api/entity/avatar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_data: dataUrl })
    });
    const j = await r.json();
    if (j.ok) {
      loadSavedAvatar();
      addMsg("ai", "[HOLOGRAM AVATAR LOCKED]: Custom image loaded into live 3D-10D volumetric projection cone.");
    }
  };
  reader.readAsDataURL(file);
};
document.getElementById("clearAvatarBtn").onclick = async () => {
  await fetch("/api/entity/avatar", { method: "DELETE" });
  customAvatarImg = null;
  customAvatarReady = false;
  document.getElementById("clearAvatarBtn").style.display = "none";
};

buildHypercube(4);
syncToggleBtns();
loadSavedAvatar();

// Rotate a 3D point by camera pitch & yaw
function rot3D(x, y, z, yaw, pitch) {
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const x1 = x * cy - z * sy;
  const z1 = x * sy + z * cy;
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const y2 = y * cp - z1 * sp;
  const z2 = y * sp + z1 * cp;
  return [x1, y2, z2];
}

// Project full N-D polytope into pre-allocated screen buffers
function projectPolytope(outX, outY, outZ, tPhase, cx, cy, scale, yaw, pitch) {
  const n = dim;
  const perspD = 2.45 + (n - 3) * 0.27;
  const cosArr = new Float32Array(n);
  const sinArr = new Float32Array(n);
  for (let a = 0; a < n - 1; a++) {
    const ang = tPhase * (0.58 + a * 0.15);
    cosArr[a] = Math.cos(ang);
    sinArr[a] = Math.sin(ang);
  }
  const cCross = Math.cos(tPhase * 0.41);
  const sCross = Math.sin(tPhase * 0.41);
  const cyaw = Math.cos(yaw), syaw = Math.sin(yaw);
  const cpitch = Math.cos(pitch), spitch = Math.sin(pitch);

  for (let i = 0; i < vertCount; i++) {
    const base = i * n;
    for (let k = 0; k < n; k++) workP[k] = vertsFlat[base + k];

    // N-dimensional cascaded plane rotations
    for (let a = 0; a < n - 1; a++) {
      const b = a + 1;
      const ca = cosArr[a], sa = sinArr[a];
      const pa = workP[a], pb = workP[b];
      workP[a] = pa * ca - pb * sa;
      workP[b] = pa * sa + pb * ca;
    }
    if (n >= 4) {
      const p0 = workP[0], pL = workP[n - 1];
      workP[0] = p0 * cCross - pL * sCross;
      workP[n - 1] = p0 * sCross + pL * cCross;
    }

    // Perspective projection cascade from N-D down to 3D
    let scaleAcc = 1.0;
    for (let d = n - 1; d >= 3; d--) {
      scaleAcc *= (perspD / (perspD - workP[d]));
    }
    let x = workP[0] * scaleAcc;
    let y = workP[1] * scaleAcc;
    let z = workP[2] * scaleAcc;

    // Interactive camera orbit
    const x1 = x * cyaw - z * syaw;
    const z1 = x * syaw + z * cyaw;
    const y2 = y * cpitch - z1 * spitch;
    const z2 = y * spitch + z1 * cpitch;

    const zf = 3.3 / (3.3 - z2);
    outX[i] = cx + x1 * scale * zf;
    outY[i] = cy + y2 * scale * zf;
    outZ[i] = z2;
  }
}

function drawEmitterPadAndBeam(w, h, cx, baseY, coreY, radius, ms, pulse) {
  ctx.save();
  // Volumetric upward holographic cone
  const coneGrad = ctx.createLinearGradient(cx, baseY, cx, coreY - radius * 1.25);
  if (shaderPreset === "LIQUID_CHROME") {
    coneGrad.addColorStop(0, "rgba(236, 72, 153, 0.34)");
    coneGrad.addColorStop(0.45, "rgba(56, 189, 248, 0.16)");
    coneGrad.addColorStop(1, "rgba(167, 139, 250, 0.0)");
  } else if (shaderPreset === "MATRIX_FACE") {
    coneGrad.addColorStop(0, "rgba(245, 158, 11, 0.30)");
    coneGrad.addColorStop(0.45, "rgba(16, 185, 129, 0.14)");
    coneGrad.addColorStop(1, "rgba(56, 189, 248, 0.0)");
  } else {
    coneGrad.addColorStop(0, "rgba(34, 211, 238, 0.36)");
    coneGrad.addColorStop(0.45, "rgba(16, 185, 129, 0.14)");
    coneGrad.addColorStop(1, "rgba(56, 189, 248, 0.0)");
  }

  ctx.globalCompositeOperation = "lighter";
  ctx.fillStyle = coneGrad;
  ctx.beginPath();
  ctx.moveTo(cx - radius * 0.24, baseY);
  ctx.lineTo(cx + radius * 0.24, baseY);
  ctx.lineTo(cx + radius * (1.28 + pulse * 0.08), coreY - radius * 1.15);
  ctx.lineTo(cx - radius * (1.28 + pulse * 0.08), coreY - radius * 1.15);
  ctx.closePath();
  ctx.fill();

  // Sharp projector light shafts
  for (let i = -5; i <= 5; i++) {
    const f = i / 5;
    const sway = Math.sin(ms * 0.0014 + i) * 0.04;
    ctx.strokeStyle = isSpeaking
      ? "rgba(244, 114, 182, 0.12)"
      : "rgba(56, 224, 248, 0.11)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(cx + f * radius * 0.20, baseY);
    ctx.lineTo(cx + (f + sway) * radius * 1.18, coreY - radius * 1.05);
    ctx.stroke();
  }

  // Sleek perspective holographic emitter pad
  const padRx = radius * 0.72;
  const padRy = radius * 0.14;
  ctx.strokeStyle = "rgba(56, 189, 248, 0.55)";
  ctx.lineWidth = 1.8;
  for (let r = 0; r < 3; r++) {
    const k = 1 - r * 0.26 + Math.sin(ms * 0.004 - r) * 0.03 + pulse * 0.04;
    ctx.beginPath();
    ctx.ellipse(cx, baseY, padRx * k, padRy * k, 0, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Hot emitter core flare
  const flare = ctx.createRadialGradient(cx, baseY, 2, cx, baseY, padRx * 0.65);
  flare.addColorStop(0, "rgba(224, 249, 255, 0.92)");
  flare.addColorStop(0.35, shaderPreset === "LIQUID_CHROME" ? "rgba(244, 114, 182, 0.55)" : "rgba(34, 211, 238, 0.55)");
  flare.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = flare;
  ctx.beginPath();
  ctx.ellipse(cx, baseY, padRx * 0.7, padRy * 1.3, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function drawMobiusManifold(cx, cy, radius, ms, pulse, yaw, pitch) {
  const U_STEPS = 72;
  const V_STEPS = 7;
  const t = ms * 0.00085;
  const majorR = 0.88 + pulse * 0.07;
  const halfW = 0.24 + pulse * 0.03;

  ctx.save();
  ctx.globalCompositeOperation = "lighter";

  // Longitudinal glowing spectral ribbons along the twisted Mobius strip
  for (let vi = 0; vi < V_STEPS; vi++) {
    const vNorm = (vi / (V_STEPS - 1)) * 2 - 1;
    const v = vNorm * halfW;
    const hue = shaderPreset === "LIQUID_CHROME"
      ? (ms * 0.08 + vi * 46) % 360
      : (shaderPreset === "MATRIX_FACE" ? 155 + vi * 8 : 185 + vi * 18);
    ctx.strokeStyle = "hsla(" + hue + ", 95%, 66%, " + (vi === 0 || vi === V_STEPS - 1 ? 0.58 : 0.28) + ")";
    ctx.lineWidth = (vi === 0 || vi === V_STEPS - 1) ? 1.8 : 0.9;
    ctx.beginPath();
    for (let ui = 0; ui <= U_STEPS; ui++) {
      const u = (ui / U_STEPS) * Math.PI * 2;
      const twist = u * 0.5 + t * 0.8;
      const wave = Math.sin(u * 4 - ms * 0.005) * pulse * 0.06;
      const rr = majorR + (v + wave) * Math.cos(twist);
      let x = rr * Math.cos(u);
      let y = (v + wave) * Math.sin(twist);
      let z = rr * Math.sin(u);
      // 4D Mobius precession tilt
      const pt = rot3D(x, y, z, yaw + t * 0.55, pitch + 0.42 + Math.sin(t * 0.7) * 0.22);
      const zf = 3.2 / (3.2 - pt[2]);
      const sx = cx + pt[0] * radius * zf;
      const sy = cy + pt[1] * radius * zf;
      if (ui === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    }
    ctx.stroke();
  }

  // Transverse ribs (giving architectural holographic volume)
  ctx.strokeStyle = shaderPreset === "LIQUID_CHROME"
    ? "rgba(244, 114, 182, 0.24)"
    : "rgba(52, 211, 153, 0.22)";
  ctx.lineWidth = 0.8;
  ctx.beginPath();
  for (let ui = 0; ui < U_STEPS; ui += 3) {
    const u = (ui / U_STEPS) * Math.PI * 2;
    const twist = u * 0.5 + t * 0.8;
    const pA = rot3D((majorR - halfW * Math.cos(twist)) * Math.cos(u), -halfW * Math.sin(twist), (majorR - halfW * Math.cos(twist)) * Math.sin(u), yaw + t * 0.55, pitch + 0.42 + Math.sin(t * 0.7) * 0.22);
    const pB = rot3D((majorR + halfW * Math.cos(twist)) * Math.cos(u),  halfW * Math.sin(twist), (majorR + halfW * Math.cos(twist)) * Math.sin(u), yaw + t * 0.55, pitch + 0.42 + Math.sin(t * 0.7) * 0.22);
    const zfA = 3.2 / (3.2 - pA[2]);
    const zfB = 3.2 / (3.2 - pB[2]);
    ctx.moveTo(cx + pA[0] * radius * zfA, cy + pA[1] * radius * zfA);
    ctx.lineTo(cx + pB[0] * radius * zfB, cy + pB[1] * radius * zfB);
  }
  ctx.stroke();
  ctx.restore();
}

function drawCustomAvatarHologram(cx, cy, radius, ms, pulse) {
  ctx.save();
  const hoverY = Math.sin(ms * 0.0022) * radius * 0.035;
  const tiltX = normMouseX * radius * 0.04;
  const tiltY = normMouseY * radius * 0.03;
  const boxH = radius * (1.28 + pulse * 0.06);
  const aspect = customAvatarImg.width / Math.max(1, customAvatarImg.height);
  const boxW = Math.min(radius * 1.4, boxH * aspect);
  const drawX = cx - boxW / 2 + tiltX;
  const drawY = cy - boxH / 2 + hoverY + tiltY;

  // Feathered elliptical hologram clip
  ctx.beginPath();
  ctx.ellipse(cx + tiltX, cy + hoverY + tiltY, boxW * 0.49, boxH * 0.49, 0, 0, Math.PI * 2);
  ctx.clip();

  // Chromatic aberration ghost channels for holographic depth
  const split = 2.5 + pulse * 6.5 + (isThinking ? 2.5 : 0);
  ctx.globalCompositeOperation = "lighter";
  ctx.globalAlpha = 0.26;
  ctx.drawImage(customAvatarImg, drawX - split, drawY, boxW, boxH);
  ctx.drawImage(customAvatarImg, drawX + split, drawY, boxW, boxH);

  // Main luminous translucent portrait
  ctx.globalCompositeOperation = "screen";
  ctx.globalAlpha = 0.78 + pulse * 0.14;
  ctx.drawImage(customAvatarImg, drawX, drawY, boxW, boxH);

  // Spectral Fresnel tint overlay
  const tintGrad = ctx.createRadialGradient(cx + tiltX, cy + hoverY, boxW * 0.12, cx + tiltX, cy + hoverY, boxH * 0.54);
  if (shaderPreset === "LIQUID_CHROME") {
    const h1 = (ms * 0.07) % 360;
    tintGrad.addColorStop(0, "hsla(" + h1 + ", 90%, 70%, 0.14)");
    tintGrad.addColorStop(0.7, "hsla(" + ((h1 + 120) % 360) + ", 95%, 60%, 0.28)");
    tintGrad.addColorStop(1, "rgba(4, 16, 36, 0.85)");
  } else if (shaderPreset === "MATRIX_FACE") {
    tintGrad.addColorStop(0, "rgba(251, 191, 36, 0.12)");
    tintGrad.addColorStop(0.72, "rgba(56, 189, 248, 0.28)");
    tintGrad.addColorStop(1, "rgba(2, 10, 24, 0.88)");
  } else {
    tintGrad.addColorStop(0, "rgba(56, 224, 248, 0.12)");
    tintGrad.addColorStop(0.75, "rgba(16, 185, 129, 0.28)");
    tintGrad.addColorStop(1, "rgba(2, 10, 24, 0.88)");
  }
  ctx.globalCompositeOperation = "source-atop";
  ctx.fillStyle = tintGrad;
  ctx.fillRect(drawX - 10, drawY - 10, boxW + 20, boxH + 20);

  // Animated CRT holographic scanlines + sweeping refresh bar
  ctx.globalCompositeOperation = "source-over";
  ctx.fillStyle = "rgba(2, 12, 26, 0.34)";
  const drift = (ms * 0.04) % 5;
  for (let sy = drawY + drift; sy < drawY + boxH; sy += 5) {
    ctx.fillRect(drawX, sy, boxW, 1.7);
  }
  const sweepY = drawY + ((ms * 0.14) % boxH);
  const sweepGrad = ctx.createLinearGradient(0, sweepY - 18, 0, sweepY + 18);
  sweepGrad.addColorStop(0, "rgba(56, 224, 248, 0)");
  sweepGrad.addColorStop(0.5, "rgba(165, 243, 252, 0.42)");
  sweepGrad.addColorStop(1, "rgba(56, 224, 248, 0)");
  ctx.fillStyle = sweepGrad;
  ctx.fillRect(drawX, sweepY - 18, boxW, 36);
  ctx.restore();

  // Fresnel rim glow ring around avatar
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.strokeStyle = isSpeaking ? "rgba(244, 114, 182, 0.65)" : "rgba(56, 224, 248, 0.55)";
  ctx.lineWidth = 2.0 + pulse * 1.8;
  ctx.beginPath();
  ctx.ellipse(cx + tiltX, cy + hoverY + tiltY, boxW * 0.495, boxH * 0.495, 0, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function drawProceduralEntityBust(cx, cy, radius, ms, pulse, yaw, pitch) {
  const entScale = radius * (0.82 + pulse * 0.04);
  const entYaw = yaw * 0.65 + normMouseX * 0.32 + Math.sin(ms * 0.0007) * 0.14;
  const entPitch = pitch * 0.45 + normMouseY * 0.16;
  const hoverY = Math.sin(ms * 0.002) * radius * 0.025;
  const cyH = cy + hoverY;

  ctx.save();
  ctx.globalCompositeOperation = "lighter";

  // 1. Sculpted neural-circuit wireframe (latitude rings + vertical meridians)
  const projRings = [];
  for (let r = 0; r < headGrid.length; r++) {
    const ring = headGrid[r];
    const pRing = [];
    for (let s = 0; s < ring.length; s++) {
      const v = ring[s];
      const pt = rot3D(v[0], v[1], v[2], entYaw, entPitch);
      const zf = 2.9 / (2.9 - pt[2]);
      pRing.push([cx + pt[0] * entScale * zf, cyH + pt[1] * entScale * zf, pt[2]]);
    }
    projRings.push(pRing);
  }

  const baseHue = shaderPreset === "LIQUID_CHROME"
    ? (ms * 0.08) % 360
    : (shaderPreset === "MATRIX_FACE" ? 42 : (isSpeaking ? 320 : 188));

  // Horizontal holographic contour rings
  for (let r = 0; r < projRings.length; r++) {
    const pRing = projRings[r];
    const hue = shaderPreset === "LIQUID_CHROME" ? (baseHue + r * 14) % 360 : baseHue;
    ctx.strokeStyle = "hsla(" + hue + ", 95%, 65%, 0.36)";
    ctx.lineWidth = (r % 3 === 0) ? 1.4 : 0.75;
    ctx.beginPath();
    for (let s = 0; s <= pRing.length; s++) {
      const pt = pRing[s % pRing.length];
      if (s === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]);
    }
    ctx.stroke();
  }

  // Vertical circuit meridians + glowing nodes
  ctx.strokeStyle = shaderPreset === "MATRIX_FACE" ? "rgba(56, 189, 248, 0.25)" : "rgba(52, 211, 153, 0.24)";
  ctx.lineWidth = 0.75;
  ctx.beginPath();
  for (let s = 0; s < HEAD_SEGS; s += 2) {
    for (let r = 0; r < projRings.length; r++) {
      const pt = projRings[r][s];
      if (r === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]);
    }
  }
  ctx.stroke();

  // Luminous neural circuit vertices on front hemisphere
  ctx.fillStyle = shaderPreset === "LIQUID_CHROME" ? "#f9a8d4" : "#a5f3fc";
  for (let r = 0; r < projRings.length; r += 2) {
    for (let s = 0; s < HEAD_SEGS; s += 2) {
      const pt = projRings[r][s];
      if (pt[2] > -0.05) {
        const sz = 1.6 + (pt[2] + 0.2) * 2.2;
        ctx.fillRect(pt[0] - sz / 2, pt[1] - sz / 2, sz, sz);
      }
    }
  }

  // 2. Glowing Holographic AI Eyes (cyan/violet iris with subtle cursor gaze)
  const gazeX = normMouseX * 0.025;
  const gazeY = normMouseY * 0.015;
  [-0.125, 0.125].forEach(ex => {
    const ep = rot3D(ex + gazeX, -0.22 + gazeY, 0.31, entYaw, entPitch);
    if (ep[2] > 0) {
      const zf = 2.9 / (2.9 - ep[2]);
      const sx = cx + ep[0] * entScale * zf;
      const sy = cyH + ep[1] * entScale * zf;
      const er = entScale * (0.042 + pulse * 0.01);
      const eg = ctx.createRadialGradient(sx, sy, 1, sx, sy, er * 2.2);
      eg.addColorStop(0, "rgba(255, 255, 255, 0.98)");
      eg.addColorStop(0.32, isSpeaking ? "rgba(236, 72, 153, 0.9)" : "rgba(56, 224, 248, 0.95)");
      eg.addColorStop(0.68, "rgba(139, 92, 246, 0.45)");
      eg.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = eg;
      ctx.beginPath();
      ctx.arc(sx, sy, er * 2.2, 0, Math.PI * 2);
      ctx.fill();
    }
  });

  // 3. Voice-Reactive Holographic Lip/Aperture Wave
  const mouthOpen = 0.012 + pulse * 0.065;
  ctx.strokeStyle = isSpeaking ? "rgba(244, 114, 182, 0.92)" : "rgba(52, 211, 153, 0.72)";
  ctx.lineWidth = 2.0;
  ctx.beginPath();
  for (let i = -8; i <= 8; i++) {
    const f = i / 8;
    const mx = f * 0.105;
    const my = 0.08 + Math.cos(f * Math.PI * 0.5) * Math.sin(ms * 0.035 + i) * mouthOpen;
    const mp = rot3D(mx, my, 0.30, entYaw, entPitch);
    const zf = 2.9 / (2.9 - mp[2]);
    const sx = cx + mp[0] * entScale * zf;
    const sy = cyH + mp[1] * entScale * zf;
    if (i === -8) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
  }
  ctx.stroke();

  // 4. Right-Side Neural Particle Dissipation Stream (like neural AI portrait)
  for (let i = 0; i < DISSIPATION_COUNT; i++) {
    const p = dissParticles[i];
    const drift = ((ms * 0.00025 * p.speed + p.phase) % 1.0);
    const x3 = 0.24 + drift * p.xOff * 0.85;
    const y3 = p.y + Math.sin(ms * 0.002 + p.seed) * 0.04;
    const z3 = Math.cos(p.seed + drift * 4) * 0.25;
    const pt = rot3D(x3, y3, z3, entYaw, entPitch);
    const zf = 2.9 / (2.9 - pt[2]);
    const sx = cx + pt[0] * entScale * zf;
    const sy = cyH + pt[1] * entScale * zf;
    const alpha = Math.sin(drift * Math.PI) * (0.65 + pulse * 0.3);
    ctx.fillStyle = (i % 3 === 0)
      ? "rgba(244, 114, 182, " + alpha.toFixed(2) + ")"
      : "rgba(56, 224, 248, " + alpha.toFixed(2) + ")";
    ctx.fillRect(sx, sy, p.size, p.size);
  }
  ctx.restore();
}

function drawMatrixDataCurtain(w, h, cx, cy, radius, ms) {
  ctx.save();
  ctx.font = "bold 11px Consolas, monospace";
  const colW = (radius * 1.9) / MATRIX_COLS;
  const startX = cx - radius * 0.95;
  const topY = cy - radius * 0.95;
  const spanH = radius * 1.9;
  for (let c = 0; c < MATRIX_COLS; c++) {
    const d = matrixDrops[c];
    const yFrac = (d.y + ms * 0.00018 * d.speed) % 1.0;
    const x = startX + c * colW;
    const y = topY + yFrac * spanH;
    const distFromCenter = Math.hypot((x - cx) / radius, (y - cy) / radius);
    if (distFromCenter > 1.05) continue;
    const alpha = (1.05 - distFromCenter) * (shaderPreset === "MATRIX_FACE" ? 0.55 : 0.24);
    ctx.fillStyle = shaderPreset === "MATRIX_FACE"
      ? "rgba(251, 191, 36, " + alpha.toFixed(2) + ")"
      : "rgba(56, 224, 248, " + alpha.toFixed(2) + ")";
    const ch = GLYPHS[(d.glyphSeed + Math.floor(ms * 0.008) + c) % GLYPHS.length];
    ctx.fillText(ch, x, y);
  }
  ctx.restore();
}

function strokePolytopeBatched(px, py, pz, isTwin, ms, pulse) {
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  const densityAlpha = dim >= 10 ? 0.16 : (dim === 9 ? 0.24 : (dim >= 7 ? 0.36 : 0.62));
  const alpha = isTwin ? densityAlpha * 0.52 : densityAlpha;
  ctx.lineWidth = dim >= 9 ? 0.65 : (dim >= 7 ? 0.95 : 1.45);

  const palettes = shaderPreset === "LIQUID_CHROME"
    ? [
        "hsla(" + ((ms * 0.09) % 360) + ", 96%, 66%, " + alpha + ")",
        "hsla(" + ((ms * 0.09 + 115) % 360) + ", 96%, 66%, " + alpha + ")",
        "hsla(" + ((ms * 0.09 + 230) % 360) + ", 96%, 68%, " + alpha + ")"
      ]
    : (isTwin
      ? [
          "rgba(244, 114, 182, " + alpha + ")",
          "rgba(167, 139, 250, " + alpha + ")",
          "rgba(56, 189, 248, " + alpha + ")"
        ]
      : [
          "rgba(56, 224, 248, " + alpha + ")",
          "rgba(52, 211, 153, " + alpha + ")",
          "rgba(129, 140, 248, " + alpha + ")"
        ]);

  for (let g = 0; g < 3; g++) {
    const arr = edgeGroups[g];
    if (!arr.length) continue;
    ctx.strokeStyle = palettes[g];
    ctx.beginPath();
    for (let i = 0; i < arr.length; i += 2) {
      const a = arr[i], b = arr[i + 1];
      ctx.moveTo(px[a], py[a]);
      ctx.lineTo(px[b], py[b]);
    }
    ctx.stroke();
  }

  // Luminous polytope vertices (skip every other vertex at 10D twin to stay ultra-crisp)
  const step = (dim >= 10 && isTwin) ? 2 : 1;
  ctx.fillStyle = isTwin
    ? "rgba(244, 114, 182, 0.72)"
    : (isSpeaking ? "#f472b6" : (isThinking ? "#38bdf8" : "#34d399"));
  for (let i = 0; i < vertCount; i += step) {
    const sz = Math.max(1.2, (pz[i] + 1.4) * (dim >= 9 ? 0.95 : 1.45) + pulse * 0.8);
    ctx.fillRect(px[i] - sz * 0.5, py[i] - sz * 0.5, sz, sz);
  }
  ctx.restore();
}

function render(ms) {
  let voiceEnergy = 0;
  if (isSpeaking && analyser && freqData) {
    analyser.getByteFrequencyData(freqData);
    let sum = 0;
    for (let i = 0; i < freqData.length; i++) sum += freqData[i];
    voiceEnergy = (sum / freqData.length) / 88.0;
    speakingPulse = Math.max(speakingPulse * 0.86, Math.min(2.0, voiceEnergy));
  } else {
    speakingPulse *= 0.92;
  }

  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const cx = w * 0.5;
  const cy = h * 0.45;
  const baseY = h * 0.84;
  const baseRadius = Math.min(w, h) * 0.275 * zoomScale * (1.0 + speakingPulse * 0.08 + (isThinking ? Math.sin(ms * 0.008) * 0.025 : 0));

  // 1. Volumetric Emitter Pad + Light Cone
  drawEmitterPadAndBeam(w, h, cx, baseY, cy, baseRadius, ms, speakingPulse);

  // 2. Orbital Holographic Telemetry Reticle Rings
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  for (let r = 1; r <= 3; r++) {
    ctx.strokeStyle = isSpeaking
      ? "rgba(244, 114, 182, 0.22)"
      : (isThinking ? "rgba(52, 211, 153, 0.24)" : "rgba(56, 189, 248, 0.16)");
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.arc(cx, cy, baseRadius * (0.72 + r * 0.26 + speakingPulse * 0.03), 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();

  // 3. Matrix Data Curtain (background shimmer)
  if (showMatrix) {
    drawMatrixDataCurtain(w, h, cx, cy, baseRadius, ms);
  }

  // 4. N-Dimensional Tesseract / Dekeract Projection (3D-10D) + Quantum Superposition Twin
  const speed = isThinking ? 0.0011 : (isSpeaking ? 0.00095 : 0.00058);
  const t = ms * speed;
  const liveYaw = camYaw + t * 0.25;

  projectPolytope(projX, projY, projZ, t, cx, cy, baseRadius * 0.82, liveYaw, camPitch);
  strokePolytopeBatched(projX, projY, projZ, false, ms, speakingPulse);

  if (showSuperpos) {
    const phaseShift = Math.PI * 0.35 + speakingPulse * 0.38;
    const twinScale = baseRadius * (0.64 + Math.sin(ms * 0.0018) * 0.06 + speakingPulse * 0.07);
    projectPolytope(twinX, twinY, twinZ, -t * 0.85 + phaseShift, cx, cy, twinScale, -liveYaw * 0.7, camPitch + 0.22);
    strokePolytopeBatched(twinX, twinY, twinZ, true, ms, speakingPulse);
  }

  // 5. Twisted N-D Mobius Superposition Ribbon
  if (showMobius) {
    drawMobiusManifold(cx, cy, baseRadius * 0.94, ms, speakingPulse, liveYaw, camPitch);
  }

  // 6. Central Live Holographic Entity (Custom Avatar Image OR Sculpted 3D Neural Bust)
  if (showEntity) {
    if (customAvatarReady && customAvatarImg) {
      drawCustomAvatarHologram(cx, cy, baseRadius, ms, speakingPulse);
    } else {
      drawProceduralEntityBust(cx, cy, baseRadius, ms, speakingPulse, camYaw, camPitch);
    }
  }

  requestAnimationFrame(render);
}
requestAnimationFrame(render);

// === Chat, Voice, Profile & Directives ===
function addMsg(cls, text) {
  const el = document.createElement("div");
  el.className = "msg " + cls;
  el.textContent = text;
  const log = document.getElementById("chatLog");
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
  return el;
}

function startMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { addMsg("err", "SpeechRecognition not supported in this browser (use Edge or Chrome)."); return; }
  const rec = new SR();
  rec.lang = "en-US";
  rec.onstart = () => { speakingPulse = 1.1; document.getElementById("micBtn").textContent = "LISTENING..."; };
  rec.onend = () => { document.getElementById("micBtn").textContent = "MIC"; };
  rec.onresult = e => {
    document.getElementById("msgInput").value = e.results[0][0].transcript;
    sendChat();
  };
  rec.start();
}

function stopCurrentAudio() {
  isSpeaking = false;
  if (currentAudio) {
    try { currentAudio.pause(); } catch (_) {}
    currentAudio = null;
  }
  if (currentObjectUrl) {
    URL.revokeObjectURL(currentObjectUrl);
    currentObjectUrl = null;
  }
}

async function speakNeural(text) {
  if (!document.getElementById("voiceOut").checked) {
    if (document.getElementById("handsFree").checked) setTimeout(startMic, 500);
    return;
  }
  stopCurrentAudio();
  const voice = document.getElementById("voiceSelect").value || "en-IE-EmilyNeural";
  const rate = document.getElementById("rateSelect").value || "+8%";
  try {
    const r = await fetch("/api/entity/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, voice, rate })
    });
    if (!r.ok) throw new Error("Neural TTS HTTP " + r.status);
    const blob = await r.blob();
    currentObjectUrl = URL.createObjectURL(blob);
    const audio = new Audio(currentObjectUrl);
    currentAudio = audio;
    try { ensureAudioGraph(audio); } catch (_) {}
    audio.onplay = () => { isSpeaking = true; };
    audio.onended = () => {
      isSpeaking = false;
      if (document.getElementById("handsFree").checked) setTimeout(startMic, 450);
    };
    audio.onerror = () => { isSpeaking = false; };
    await audio.play();
  } catch (err) {
    addMsg("err", "Neural voice error: " + err.message);
  }
}

async function refreshStatus() {
  const r = await fetch("/api/entity/status");
  const j = await r.json();
  const sel = document.getElementById("modelSelect");
  const prevModel = sel.value;
  sel.innerHTML = "";
  (j.installed_models || []).forEach(m => {
    const opt = document.createElement("option");
    opt.value = m;
    opt.textContent = m;
    if (prevModel ? m === prevModel : m === j.active_model) opt.selected = true;
    sel.appendChild(opt);
  });

  const vsel = document.getElementById("voiceSelect");
  const prevVoice = vsel.value || localStorage.getItem("monday_voice") || j.default_voice;
  vsel.innerHTML = "";
  Object.entries(j.voices || {}).forEach(([vid, label]) => {
    const opt = document.createElement("option");
    opt.value = vid;
    opt.textContent = label;
    if (vid === prevVoice) opt.selected = true;
    vsel.appendChild(opt);
  });
  vsel.onchange = () => localStorage.setItem("monday_voice", vsel.value);

  document.getElementById("statusBar").innerHTML =
    "<b>Engine:</b> " + (j.ollama_online ? "<span style='color:#34d399'>ONLINE</span> (" + (sel.value || j.active_model) + ")" : "<span style='color:#f87171'>OFFLINE</span>") +
    " | <b>v3.0 3D-10D</b> | <b>Profile:</b> " + (j.profile_fields || 0) +
    " | <b>Memory:</b> " + j.memory_messages +
    " | <b>Rules:</b> " + j.learned_rules_count;
}

async function sendChat(overrideText) {
  const inp = document.getElementById("msgInput");
  const text = (overrideText !== undefined ? overrideText : inp.value).trim();
  if (!text) return;
  if (overrideText === undefined) inp.value = "";
  addMsg("user", text);
  const model = document.getElementById("modelSelect").value;
  const pending = addMsg("thinking", "M.O.N.D.A.Y. is thinking (" + model + ")...");
  isThinking = true;
  speakingPulse = 0.85;
  try {
    const r = await fetch("/api/entity/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, model })
    });
    const j = await r.json();
    pending.remove();
    isThinking = false;
    if (j.ok) {
      const note = j.profile_updated ? " | " + j.profile_updated : "";
      addMsg("ai", j.reply + "\n[" + j.model + " | " + j.latency_ms + "ms | LIVE TELEMETRY" + note + "]");
      speakNeural(j.reply);
      refreshStatus();
    } else {
      addMsg("err", "ERROR: " + (j.error || "Unknown error"));
    }
  } catch (ex) {
    pending.remove();
    isThinking = false;
    addMsg("err", "NETWORK ERROR: " + ex);
  }
}

document.getElementById("sendBtn").onclick = () => sendChat();
document.getElementById("msgInput").addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });
document.getElementById("micBtn").onclick = startMic;
document.getElementById("scanBtn").onclick = () => sendChat("Give me a quick spoken brief on SovereignCore health, verified Stripe sales, and YouTube upload counts.");
document.getElementById("testVoiceBtn").onclick = () => {
  const v = document.getElementById("voiceSelect").value;
  const line = v.startsWith("en-ZA")
    ? "Hey Thomas, my three-D through ten-D tesseract Mobius hologram superposition core is online. Everything is locked in."
    : "Hey Thomas, welcome to version three. My ten-dimensional tesseract and Mobius hologram superposition is live and synced to your voice.";
  addMsg("ai", "[VOICE PREVIEW: " + v + "] " + line);
  speakNeural(line);
};

document.getElementById("saveProfBtn").onclick = async () => {
  const k = document.getElementById("profKey").value.trim();
  const v = document.getElementById("profVal").value.trim();
  if (!k || !v) return;
  const r = await fetch("/api/entity/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ field: k, value: v })
  });
  const j = await r.json();
  if (j.ok) {
    document.getElementById("profKey").value = "";
    document.getElementById("profVal").value = "";
    addMsg("ai", "[PROFILE UPDATED]: " + j.field + " = " + j.value);
    refreshStatus();
  }
};

document.getElementById("learnBtn").onclick = async () => {
  const inp = document.getElementById("ruleInput");
  const rule = inp.value.trim();
  if (!rule) return;
  const r = await fetch("/api/entity/learn", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rule })
  });
  const j = await r.json();
  if (j.ok) {
    inp.value = "";
    addMsg("ai", "[DIRECTIVE SAVED]: " + j.rule);
    refreshStatus();
  }
};

refreshStatus();
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")


if __name__ == "__main__":
    init_db()
    print("[+] M.O.N.D.A.Y. v3.0 (3D-10D Tesseract Mobius Hologram Superposition) starting on http://127.0.0.1:8008")
    app.run(host="127.0.0.1", port=8008, debug=False)