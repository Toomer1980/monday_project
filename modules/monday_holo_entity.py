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
from flask import Flask, Response, jsonify, request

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
    b2b = read_json_safe("data/verified_b2b_agency_leads.json") or {}
    ya = read_json_safe("data/youtube_analytics.json") or {}
    snap = bw.get("telemetry_snapshot") or {}
    yt_totals = ya.get("totals") or {}

    daemon_health = "OFFLINE"
    try:
        r = requests.get("http://127.0.0.1:8000/api/health", timeout=1.2)
        if r.status_code == 200:
            daemon_health = "ONLINE (Oracle Systems LLC HEALTHY)"
    except Exception:
        pass

    streams_active = 0
    try:
        rs = requests.get("http://127.0.0.1:8010/api/streams/status", timeout=1.2)
        if rs.status_code == 200:
            streams_active = rs.json().get("streams_count", 0)
    except Exception:
        pass

    telemetry = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "port_8000_daemon": daemon_health,
        "revenue_streams_active": streams_active,
        "verified_paid_sessions": len(vs) if isinstance(vs, dict) else 0,
        "stripe_net_usd": snap.get("stripe_net_usd", 0.0),
        "youtube_views": yt_totals.get("views", snap.get("yt_views", 0)),
        "b2b_direct_email_leads": b2b.get("verified_direct_email_count", 0) if isinstance(b2b, dict) else 0,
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
        "Talk like a real, sharp, warm, confident human woman—use contractions, natural rhythm, and keep replies concise "
        "(2 to 4 spoken sentences) with zero markdown bullets, zero asterisks, and zero robotic disclaimers. "
        "STRICT FACT RULE: Use ONLY the Tethered User Profile and Live SovereignCore Telemetry below."
    )
    base += f"\n\nTethered User Profile (Thomas):\n{json.dumps(profile, indent=2)}"
    base += f"\n\nLive Verified SovereignCore Telemetry:\n{json.dumps(live_context, indent=2)}"
    if rules:
        formatted = "\n".join(f"- {r}" for r in rules)
        base += f"\n\nLearned User Directives:\n{formatted}"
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


def _detect_img_mime(raw: bytes) -> str:
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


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
    return jsonify({
        "entity": "M.O.N.D.A.Y.",
        "version": "5.3",
        "renderer": "WebGL2 GLSL 300 es // 39,200-Tri 3D GPU Relief Mesh + Off-Axis Depth Parallax + PBR Specular + 3D-10D Dekeract",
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
    })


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
            if len(raw) > 20 * 1024 * 1024:
                return jsonify({"ok": False, "error": "Image too large (max 20MB)"}), 413
            with open(AVATAR_PATH, "wb") as f:
                f.write(raw)
            return jsonify({"ok": True, "custom_avatar_loaded": True, "bytes": len(raw)})
        except Exception as ex:
            return jsonify({"ok": False, "error": str(ex)}), 400
    if not os.path.exists(AVATAR_PATH):
        return jsonify({"ok": False, "error": "No custom avatar"}), 404
    raw = open(AVATAR_PATH, "rb").read()
    resp = Response(raw, mimetype=_detect_img_mime(raw))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp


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
        conn.execute("INSERT OR IGNORE INTO learned_rules (ts_utc, rule_text) VALUES (?, ?)", (now, rule[:400]))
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
        conn.execute("INSERT INTO conversations (ts_utc, role, content, model) VALUES (?, 'user', ?, ?)", (now, user_msg, model_name))
        recent = conn.execute("SELECT role, content FROM conversations ORDER BY id DESC LIMIT 8").fetchall()

    messages = [{"role": "system", "content": build_system_prompt(live_ctx)}]
    for row in reversed(recent):
        messages.append({"role": row["role"], "content": row["content"]})

    t0 = time.time()
    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model_name, "messages": messages, "stream": False, "keep_alive": "30m", "options": {"num_predict": 150, "temperature": 0.55}},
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
        conn.execute("INSERT INTO conversations (ts_utc, role, content, model) VALUES (?, 'assistant', ?, ?)", (reply_ts, reply, model_name))
        msg_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]

    return jsonify({
        "ok": True, "reply": reply, "model": model_name, "latency_ms": latency_ms,
        "memory_messages": msg_count, "telemetry_used": True, "profile_updated": profile_note,
    })


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>M.O.N.D.A.Y. v5.3 // Hyper-Real 3D Relief GPU Engine</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; background: #010308; color: #e2f1ff; font-family: Consolas, 'Segoe UI', monospace; }
  body { display: grid; grid-template-columns: 1.52fr 1fr; }
  .stage {
    position: relative;
    display: flex;
    flex-direction: column;
    border-right: 1px solid rgba(56, 189, 248, 0.28);
    overflow: hidden;
    user-select: none;
    background: #010308;
  }
  .stage.dragover::after {
    content: "DROP PORTRAIT IMAGE TO LOCK INTO 3D RELIEF GPU MESH";
    position: absolute;
    inset: 16px;
    border: 2px dashed #38bdf8;
    border-radius: 14px;
    background: rgba(2, 16, 36, 0.78);
    color: #67e8f9;
    font-size: 15px;
    font-weight: bold;
    letter-spacing: 1.4px;
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 25;
    pointer-events: none;
  }
  .stage.clean-hud .hud-top, .stage.clean-hud .hud-bottom { opacity: 0.04; transition: opacity 0.25s ease; }
  .stage.clean-hud .hud-top:hover, .stage.clean-hud .hud-bottom:hover { opacity: 1.0; }
  .hud-top {
    position: absolute;
    top: 10px;
    left: 12px;
    right: 12px;
    z-index: 8;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    pointer-events: none;
    flex-wrap: wrap;
  }
  .badge {
    background: rgba(3, 11, 24, 0.78);
    border: 1px solid rgba(56, 189, 248, 0.42);
    box-shadow: 0 0 18px rgba(14, 165, 233, 0.16);
    padding: 6px 11px;
    border-radius: 8px;
    font-size: 11px;
    letter-spacing: 0.8px;
    pointer-events: auto;
    backdrop-filter: blur(8px);
  }
  .paste-banner {
    position: absolute;
    top: 52px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9;
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid #f472b6;
    color: #fbcfe8;
    padding: 7px 14px;
    border-radius: 20px;
    font-size: 11.5px;
    letter-spacing: 0.5px;
    box-shadow: 0 0 20px rgba(236, 72, 153, 0.35);
    display: none;
  }
  .hud-bottom {
    position: absolute;
    bottom: 10px;
    left: 10px;
    right: 10px;
    z-index: 8;
    display: flex;
    flex-direction: column;
    gap: 5px;
    align-items: center;
  }
  .bar-row { display: flex; gap: 5px; flex-wrap: wrap; justify-content: center; align-items: center; }
  .dim-btn, .mode-btn {
    background: rgba(4, 14, 30, 0.84);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.38);
    padding: 5px 10px;
    border-radius: 6px;
    cursor: pointer;
    font-family: inherit;
    font-weight: bold;
    font-size: 11px;
    transition: all 0.14s ease;
    backdrop-filter: blur(6px);
  }
  .dim-btn:hover, .mode-btn:hover { border-color: #34d399; color: #fff; }
  .dim-btn.active {
    background: linear-gradient(135deg, #0284c7, #06b6d4);
    color: #fff;
    border-color: #67e8f9;
    box-shadow: 0 0 14px rgba(34, 211, 238, 0.8);
  }
  .mode-btn.active {
    background: linear-gradient(135deg, #7c3aed, #db2777);
    color: #fff;
    border-color: #f472b6;
    box-shadow: 0 0 14px rgba(236, 72, 153, 0.7);
  }
  .mode-btn.toggle-on { background: rgba(16, 185, 129, 0.22); color: #6ee7b7; border-color: #34d399; }
  .depth-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(4, 14, 30, 0.84);
    border: 1px solid rgba(56, 189, 248, 0.35);
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 10.5px;
    color: #a5f3fc;
  }
  .depth-wrap input[type="range"] { width: 82px; accent-color: #38bdf8; cursor: pointer; }
  canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  canvas:active { cursor: grabbing; }
  .panel {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: rgba(3, 8, 17, 0.98);
    padding: 13px;
    gap: 8px;
    min-width: 320px;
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
      <div class="badge">M.O.N.D.A.Y. v5.3 // <span id="dimLabel" style="color:#38bdf8">4D TESSERACT</span> <span id="shaderTag" style="color:#f472b6">[PHOTOREAL 3D]</span></div>
      <div class="badge" id="geoStats">WebGL2 3D Relief GPU // Initializing...</div>
    </div>
    <div class="paste-banner" id="pasteBanner">Copy the Flagship Portrait &amp; press <b>Ctrl + V</b> here (or Drop / Load Avatar) for 3D Pop-Out Relief</div>
    <canvas id="glcanvas"></canvas>
    <div class="hud-bottom">
      <div class="bar-row" id="shaderControls"></div>
      <div class="bar-row" id="layerControls">
        <button class="mode-btn toggle-on" id="togMobius">MOBIUS: ON</button>
        <button class="mode-btn toggle-on" id="togSuperpos">10D LATTICE: ON</button>
        <button class="mode-btn toggle-on" id="togBloom">OPTICAL BLOOM: ON</button>
        <button class="mode-btn" id="togHeadTrack" title="Webcam off-axis hologram parallax (local, 0 VRAM)">HEAD TRACK: OFF</button>
        <button class="mode-btn" id="togCleanHud" title="Fade controls until hover (Hotkey: H)">CLEAN HUD</button>
        <div class="depth-wrap" title="Controls physical 3D Z-extrusion out of the screen">
          <span>3D POP</span>
          <input type="range" id="depthSlider" min="0.20" max="1.25" step="0.05" value="0.62" />
        </div>
        <button class="mode-btn" id="uploadAvatarBtn" style="border-color:#f472b6;color:#fbcfe8;">LOAD / PASTE FACE</button>
        <button class="mode-btn" id="clearAvatarBtn" style="display:none;">CLEAR FACE</button>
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
// ============================================================================
// M.O.N.D.A.Y. v5.3 // TRUE 3D GPU RELIEF MESH + OFF-AXIS PARALLAX ENGINE
// ============================================================================
const canvas = document.getElementById("glcanvas");
const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance" });

const DIM_NAMES = {
  3: "3D CUBE", 4: "4D TESSERACT", 5: "5D PENTERACT", 6: "6D HEXERACT",
  7: "7D HEPTERACT", 8: "8D OCTERACT", 9: "9D ENNERACT", 10: "10D DEKERACT"
};

let dim = 4, vertCount = 16, edgeCount = 32;
let vertsFlat = new Float32Array(0);
let edgeIndices = new Int32Array(0);
let edgeBand = new Uint8Array(0);
let projBuf = new Float32Array(0);
let workP = new Float32Array(12);

// Camera & Render State
let camYaw = 0.0, camPitch = 0.02, zoomScale = 1.0;
let isDragging = false, lastMX = 0, lastMY = 0;
let normMouseX = 0.0, normMouseY = 0.0;
let smoothMX = 0.0, smoothMY = 0.0;
let depthStrength = 0.62;
let shaderMode = 0; // 0=PHOTOREAL_3D, 1=HOLOGRAM_PRO, 2=LIQUID_CHROME, 3=PURE_10D
let showMobius = true, showLattice = true, showBloom = true;

let headTrackOn = false, htStream = null, htVideo = null, htCanvas = null, htCtx = null, htTimer = null, htFaceDet = null;

function stopHeadTrack() {
  headTrackOn = false;
  if (htTimer) { clearInterval(htTimer); htTimer = null; }
  if (htStream) { htStream.getTracks().forEach(t => t.stop()); htStream = null; }
  htVideo = null;
  const btn = document.getElementById("togHeadTrack");
  if (btn) { btn.textContent = "HEAD TRACK: OFF"; btn.classList.remove("toggle-on"); }
}

async function startHeadTrack() {
  const btn = document.getElementById("togHeadTrack");
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      addMsg("err", "Webcam API unavailable in this browser context.");
      return;
    }
    htStream = await navigator.mediaDevices.getUserMedia({ video: { width: 160, height: 120, facingMode: "user" }, audio: false });
    htVideo = document.createElement("video");
    htVideo.srcObject = htStream;
    htVideo.muted = true;
    htVideo.playsInline = true;
    await htVideo.play();
    htCanvas = document.createElement("canvas");
    htCanvas.width = 80; htCanvas.height = 60;
    htCtx = htCanvas.getContext("2d", { willReadFrequently: true });
    if ("FaceDetector" in window) {
      try { htFaceDet = new window.FaceDetector({ fastMode: true, maxDetectedFaces: 1 }); } catch (_) { htFaceDet = null; }
    }
    headTrackOn = true;
    if (btn) { btn.textContent = "HEAD TRACK: ON"; btn.classList.add("toggle-on"); }
    addMsg("ai", "[HOLOGRAM WINDOW ACTIVE]: Webcam head-tracking locked. Lean left, right, up, or down to shift 3D perspective.");

    let busy = false;
    htTimer = setInterval(async () => {
      if (!headTrackOn || busy || !htVideo || htVideo.readyState < 2) return;
      busy = true;
      try {
        let tx = null, ty = null;
        if (htFaceDet) {
          try {
            const faces = await htFaceDet.detect(htVideo);
            if (faces && faces.length > 0) {
              const b = faces[0].boundingBox;
              tx = -(((b.x + b.width * 0.5) / Math.max(1, htVideo.videoWidth)) * 2.0 - 1.0);
              ty =  (((b.y + b.height * 0.5) / Math.max(1, htVideo.videoHeight)) * 2.0 - 1.0);
            }
          } catch (_) { htFaceDet = null; }
        }
        if (tx === null && htCtx) {
          htCtx.drawImage(htVideo, 0, 0, 80, 60);
          const d = htCtx.getImageData(0, 0, 80, 60).data;
          let sx = 0, sy = 0, cnt = 0;
          for (let y = 4; y < 56; y++) {
            for (let x = 6; x < 74; x++) {
              const i = (y * 80 + x) * 4;
              const r = d[i], g = d[i + 1], b = d[i + 2];
              const Y  =  0.299 * r + 0.587 * g + 0.114 * b;
              const Cb = 128 - 0.1687 * r - 0.3313 * g + 0.500 * b;
              const Cr = 128 + 0.500 * r - 0.4187 * g - 0.0813 * b;
              if (Y > 48 && Cb >= 77 && Cb <= 127 && Cr >= 133 && Cr <= 173) {
                sx += x; sy += y; cnt++;
              }
            }
          }
          if (cnt > 22) {
            tx = -((sx / cnt / 80.0) * 2.0 - 1.0);
            ty =  ((sy / cnt / 60.0) * 2.0 - 1.0);
          }
        }
        if (tx !== null) {
          normMouseX = Math.max(-1.0, Math.min(1.0, tx * 1.65));
          normMouseY = Math.max(-1.0, Math.min(1.0, ty * 1.45));
        }
      } finally { busy = false; }
    }, 66);
  } catch (err) {
    stopHeadTrack();
    addMsg("err", "Head-track webcam unavailable: " + err.message);
  }
}

function checkBrowserZoom() {
  const ratio = window.outerWidth / Math.max(1, window.innerWidth);
  let zEl = document.getElementById("zoomGuard");
  if (ratio < 0.72) {
    if (!zEl) {
      zEl = document.createElement("div");
      zEl.id = "zoomGuard";
      zEl.style.cssText = "position:fixed;top:16px;left:50%;transform:translateX(-50%);z-index:9999;background:#be185d;color:#fff;padding:14px 28px;border-radius:14px;font-weight:bold;border:2px solid #fbcfe8;box-shadow:0 0 30px rgba(236,72,153,0.85);cursor:pointer;";
      zEl.onclick = () => zEl.remove();
      document.body.appendChild(zEl);
    }
    zEl.style.fontSize = Math.round(16 / Math.max(0.25, ratio)) + "px";
    zEl.textContent = "EDGE ZOOMED OUT (" + Math.round(ratio * 100) + "%) ? PRESS CTRL + 0 TO RESTORE 100% UI";
  } else if (zEl) {
    zEl.remove();
  }
}
window.addEventListener("resize", checkBrowserZoom);
setTimeout(checkBrowserZoom, 500);

let hasAvatar = false, texAspect = 1.0;

let speakingPulse = 0.0, voiceBass = 0.0, voiceMid = 0.0, voiceHigh = 0.0;
let isThinking = false, isSpeaking = false;
let fpsFrames = 0, fpsLast = performance.now(), liveFps = 60;

// Web Audio FFT
let audioCtx = null, analyser = null, freqData = null;
let currentAudio = null, currentObjectUrl = null;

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

// Mouse Orbit / Off-Axis Tracking / Zoom
canvas.addEventListener("mousedown", e => { isDragging = true; lastMX = e.clientX; lastMY = e.clientY; });
window.addEventListener("mouseup", () => { isDragging = false; });
window.addEventListener("mousemove", e => {
  const r = canvas.getBoundingClientRect();
  if (!headTrackOn && r.width > 0 && r.height > 0) {
    normMouseX = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1));
    normMouseY = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
  }
  if (isDragging) {
    camYaw = Math.max(-0.34, Math.min(0.34, camYaw + (e.clientX - lastMX) * 0.005));
    camPitch = Math.max(-0.22, Math.min(0.22, camPitch + (e.clientY - lastMY) * 0.005));
    lastMX = e.clientX; lastMY = e.clientY;
  }
});
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  zoomScale = Math.max(0.65, Math.min(1.65, zoomScale * (e.deltaY > 0 ? 0.94 : 1.06)));
}, { passive: false });
canvas.addEventListener("dblclick", () => { camYaw = 0.0; camPitch = 0.02; zoomScale = 1.0; });

// Drag & Drop + Instant Ctrl+V Clipboard Image Paste
const stageWrap = document.getElementById("stageWrap");
stageWrap.addEventListener("dragover", e => { e.preventDefault(); stageWrap.classList.add("dragover"); });
stageWrap.addEventListener("dragleave", () => stageWrap.classList.remove("dragover"));
stageWrap.addEventListener("drop", e => {
  e.preventDefault();
  stageWrap.classList.remove("dragover");
  const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
  if (file && file.type.startsWith("image/")) uploadAvatarFile(file);
});
window.addEventListener("paste", e => {
  const items = (e.clipboardData && e.clipboardData.items) || [];
  for (let i = 0; i < items.length; i++) {
    if (items[i].type && items[i].type.startsWith("image/")) {
      const blob = items[i].getAsFile();
      if (blob) { uploadAvatarFile(blob); e.preventDefault(); break; }
    }
  }
});

// Build N-Dimensional Polytope (3D -> 10D)
function buildHypercube(n) {
  dim = n;
  vertCount = 1 << n;
  edgeCount = n * (1 << (n - 1));
  const invNorm = 1.0 / Math.sqrt(n);
  vertsFlat = new Float32Array(vertCount * n);
  projBuf = new Float32Array(vertCount * 3);
  edgeIndices = new Int32Array(edgeCount * 2);
  edgeBand = new Uint8Array(edgeCount);

  let ei = 0;
  for (let i = 0; i < vertCount; i++) {
    const base = i * n;
    for (let b = 0; b < n; b++) {
      vertsFlat[base + b] = ((i >> b) & 1 ? 1.0 : -1.0) * invNorm;
      if ((i & (1 << b)) === 0) {
        edgeIndices[ei * 2] = i;
        edgeIndices[ei * 2 + 1] = i | (1 << b);
        edgeBand[ei] = b % 3;
        ei++;
      }
    }
  }
  document.getElementById("dimLabel").textContent = DIM_NAMES[n] || (n + "D");
  document.querySelectorAll(".dim-btn").forEach(btn => btn.classList.toggle("active", Number(btn.dataset.d) === n));
  updateHud();
}

function updateHud() {
  const coreStr = shaderMode === 3 ? "10D POLYTOPE" : (hasAvatar ? "39K-TRI 3D RELIEF" : "3D SDF SCULPT");
  document.getElementById("geoStats").textContent =
    "V:" + vertCount + " | " + coreStr + " | " + liveFps + " FPS";
  document.getElementById("pasteBanner").style.display = (!hasAvatar && shaderMode !== 3) ? "block" : "none";
}

// ============================================================================
// GLSL 300 ES SHADERS — TRUE 3D DISPLACED RELIEF + PBR SPECULAR + OFF-AXIS
// ============================================================================
const VS_QUAD = `#version 300 es
precision highp float;
const vec2 P[6] = vec2[](
  vec2(-1.0,-1.0), vec2(1.0,-1.0), vec2(-1.0,1.0),
  vec2(-1.0,1.0),  vec2(1.0,-1.0), vec2(1.0,1.0)
);
out vec2 vUv;
void main() {
  vec2 p = P[gl_VertexID];
  vUv = p * 0.5 + 0.5;
  gl_Position = vec4(p, 0.0, 1.0);
}`;

// Pass 1: Deep Studio Chamber + Volumetric Emitter Pedestal + Optional Fallback 3D SDF Sculpt
const FS_BG = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform vec2 uRes;
uniform float uTime;
uniform float uPulse;
uniform float uYaw;
uniform float uPitch;
uniform float uZoom;
uniform vec2 uMouse;
uniform int uShaderMode;
uniform int uShowFallbackSdf;

mat2 rot2(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}
float smax(float a, float b, float k) { return -smin(-a, -b, k); }
float sdEllipsoid(vec3 p, vec3 r) {
  float k0 = length(p / r), k1 = length(p / (r * r));
  return k0 * (k0 - 1.0) / max(k1, 1e-4);
}
float sdCapsule(vec3 p, vec3 a, vec3 b, float r) {
  vec3 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
  return length(pa - ba * h) - r;
}

float sdBust(vec3 p) {
  vec3 q = vec3(abs(p.x), p.y, p.z);
  float head = smin(sdEllipsoid(p - vec3(0.0, 0.24, -0.03), vec3(0.30, 0.34, 0.34)),
                    sdEllipsoid(p - vec3(0.0, -0.02, 0.05), vec3(0.21, 0.26, 0.26)), 0.12);
  head = smin(head, sdEllipsoid(p - vec3(0.0, -0.22, 0.14), vec3(0.10, 0.10, 0.12)), 0.08);
  head = smin(head, sdEllipsoid(q - vec3(0.16, 0.04, 0.16), vec3(0.11, 0.085, 0.12)), 0.07);
  head = smax(head, -sdEllipsoid(q - vec3(0.11, 0.11, 0.26), vec3(0.075, 0.048, 0.08)), 0.03);
  head = smin(head, sdCapsule(p, vec3(0.0, 0.15, 0.27), vec3(0.0, 0.01, 0.34), 0.025), 0.03);
  float neck = sdCapsule(p, vec3(0.0, -0.16, -0.01), vec3(0.0, -0.56, -0.04), 0.12);
  float shld = sdEllipsoid(p - vec3(0.0, -0.78, -0.05), vec3(0.64, 0.27, 0.25));
  float bust = smin(smin(head, neck, 0.08), shld, 0.12);
  return smax(bust, -p.y - 0.78, 0.08);
}

vec3 calcN(vec3 p) {
  vec2 e = vec2(0.0025, -0.0025);
  return normalize(e.xyy*sdBust(p+e.xyy) + e.yyx*sdBust(p+e.yyx) + e.yxy*sdBust(p+e.yxy) + e.xxx*sdBust(p+e.xxx));
}

void main() {
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / min(uRes.x, uRes.y);
  // Rich deep obsidian studio backdrop with subtle radial depth falloff
  vec3 col = mix(vec3(0.002, 0.006, 0.014), vec3(0.008, 0.028, 0.058), exp(-dot(p - vec2(0.0, 0.08), p - vec2(0.0, 0.08)) * 2.2));

  // Subtle floor reflection & holographic emitter pedestal elevated clear of bottom controls
  vec2 padP = (p - vec2(0.0, -0.34)) * vec2(1.0, 5.8);
  float padR = length(padP);
  float rings = smoothstep(0.026, 0.0, abs(fract(padR * 4.5 - uTime * 0.45) - 0.5) - 0.43) * smoothstep(0.46, 0.04, padR);
  float core = exp(-padR * padR * 26.0) * (1.15 + uPulse * 0.55);

  float beamY = clamp((p.y + 0.34) / 0.88, 0.0, 1.0);
  float coneW = mix(0.10, 0.56 + uPulse * 0.03, beamY);
  float inCone = smoothstep(coneW, coneW * 0.22, abs(p.x)) * step(-0.34, p.y) * smoothstep(0.58, -0.26, p.y);
  float rays = 0.62 + 0.38 * sin((p.x / max(coneW, 0.05)) * 16.0 + sin(uTime * 0.9));

  vec3 cCyan = vec3(0.08, 0.84, 1.0);
  vec3 cMag  = vec3(0.92, 0.32, 0.78);
  vec3 beamC = mix(cCyan, cMag, smoothstep(-0.25, 0.35, p.x) * 0.45);

  col += beamC * (inCone * (0.075 + rays * 0.045) * (1.0 - beamY * 0.72) * (1.0 + uPulse * 0.35));
  col += beamC * rings * 0.55;
  col += mix(beamC, vec3(0.92, 0.99, 1.0), 0.65) * core;

  if (uShowFallbackSdf == 1) {
    vec3 ro = vec3(0.0, 0.02, 2.45 / uZoom);
    vec3 rd = normalize(vec3(p.x, p.y - 0.11, -1.68));
    float yw = -(uYaw * 0.7 + uMouse.x * 0.32 + sin(uTime * 0.5) * 0.12);
    float pt = -(uPitch * 0.4 + uMouse.y * 0.16);
    ro.xz *= rot2(yw); rd.xz *= rot2(yw);
    ro.yz *= rot2(pt); rd.yz *= rot2(pt);
    float t = 0.0; bool hit = false; vec3 pos = vec3(0.0);
    for (int i = 0; i < 48; i++) {
      pos = ro + rd * t;
      float d = sdBust(pos - vec3(0.0, sin(uTime * 1.6) * 0.02, 0.0));
      if (d < 0.0025) { hit = true; break; }
      if (t > 4.4) break;
      t += d * 0.88;
    }
    if (hit) {
      vec3 lp = pos - vec3(0.0, sin(uTime * 1.6) * 0.02, 0.0);
      vec3 n = calcN(lp);
      float fr = pow(1.0 - max(dot(n, -rd), 0.0), 2.3);
      vec2 cg = abs(fract(vec2(lp.x * 11.5, lp.y * 11.5 - uTime * 0.3)) - 0.5);
      float tr = smoothstep(0.04, 0.01, min(cg.x, cg.y));
      col += mix(cCyan, cMag, 0.3) * (0.14 + fr * 1.35 + tr * 0.35);
    }
  }
  fragColor = vec4(col, 1.0);
}`;

// Pass 2B: TRUE 3D HIGH-DEFINITION DISPLACED RELIEF FACE MESH (140x140 = 39,200 TRIANGLES)
const VS_RELIEF = `#version 300 es
precision highp float;

layout(location = 0) in vec2 aUv;

uniform sampler2D uAvatarTex;
uniform float uTime;
uniform float uPulse;
uniform float uBass;
uniform float uAspect;
uniform float uTexAspect;
uniform float uYaw;
uniform float uPitch;
uniform float uZoom;
uniform vec2 uMouse;
uniform float uDepthScale;

out vec2 vUv;
out vec3 vWorldPos;
out float vHeight;

// Wide 9-tap Gaussian-blurred luminance so dark shadows NEVER tear or spike vertices
float sampleUltraSmoothLuma(vec2 uv) {
  vec2 px = vec2(0.018, 0.018);
  vec3 sum = textureLod(uAvatarTex, uv, 0.0).rgb * 4.0;
  sum += textureLod(uAvatarTex, clamp(uv + vec2( px.x,  0.0), 0.002, 0.998), 0.0).rgb * 2.0;
  sum += textureLod(uAvatarTex, clamp(uv + vec2(-px.x,  0.0), 0.002, 0.998), 0.0).rgb * 2.0;
  sum += textureLod(uAvatarTex, clamp(uv + vec2( 0.0,  px.y), 0.002, 0.998), 0.0).rgb * 2.0;
  sum += textureLod(uAvatarTex, clamp(uv + vec2( 0.0, -px.y), 0.002, 0.998), 0.0).rgb * 2.0;
  sum += textureLod(uAvatarTex, clamp(uv + vec2( px.x,  px.y), 0.002, 0.998), 0.0).rgb;
  sum += textureLod(uAvatarTex, clamp(uv + vec2(-px.x,  px.y), 0.002, 0.998), 0.0).rgb;
  sum += textureLod(uAvatarTex, clamp(uv + vec2( px.x, -px.y), 0.002, 0.998), 0.0).rgb;
  sum += textureLod(uAvatarTex, clamp(uv + vec2(-px.x, -px.y), 0.002, 0.998), 0.0).rgb;
  return dot(sum / 16.0, vec3(0.299, 0.587, 0.114));
}

// Smooth, spike-free anatomical 3D head, nose, cheekbones, neck & shoulders volume
float anatomicalDepth(vec2 uv) {
  vec2 headP = (uv - vec2(0.50, 0.56)) / vec2(0.31, 0.37);
  float headDome = pow(max(0.0, 1.0 - min(dot(headP, headP), 1.0)), 0.65);

  vec2 noseP = (uv - vec2(0.50, 0.505)) / vec2(0.075, 0.135);
  float nose = exp(-dot(noseP, noseP) * 1.65) * 0.24;

  vec2 ckL = (uv - vec2(0.38, 0.50)) / vec2(0.12, 0.10);
  vec2 ckR = (uv - vec2(0.62, 0.50)) / vec2(0.12, 0.10);
  float cheeks = (exp(-dot(ckL, ckL) * 1.4) + exp(-dot(ckR, ckR) * 1.4)) * 0.11;

  vec2 chinP = (uv - vec2(0.50, 0.345)) / vec2(0.14, 0.12);
  float chin = exp(-dot(chinP, chinP) * 1.45) * 0.14;

  // Continuous neck cylinder + shoulder slope (prevents chin-to-neck drop-off)
  vec2 neckP = (uv - vec2(0.50, 0.20)) / vec2(0.18, 0.20);
  float neck = exp(-dot(neckP, neckP) * 1.2) * 0.44;
  vec2 shP = (uv - vec2(0.50, 0.06)) / vec2(0.52, 0.24);
  float shoulders = pow(max(0.0, 1.0 - min(dot(shP, shP), 1.0)), 0.7) * 0.52;

  float baseVol = max(headDome * 0.76, max(neck, shoulders));
  return clamp(baseVol + nose + cheeks + chin, 0.0, 1.25);
}

void main() {
  vUv = aUv;
  float smoothLuma = sampleUltraSmoothLuma(aUv);
  float anat = anatomicalDepth(aUv);

  // Soft outer border taper so outer edges curve smoothly back without jagged cliffs
  vec2 bDist = (aUv - vec2(0.50, 0.50)) * 2.0;
  float borderTaper = smoothstep(1.05, 0.58, length(bDist));

  // Pure smooth volume + subtle micro-relief (ZERO hard mask tearing!)
  float h = (anat * 0.88 + smoothLuma * 0.14) * borderTaper;

  // Natural living breathing & subtle vocal projection
  float breath = sin(uTime * 1.55) * 0.012 * smoothstep(0.50, 0.05, aUv.y);
  vec2 mouthRel = (aUv - vec2(0.50, 0.395)) * vec2(1.0, 2.5);
  float mouthW = smoothstep(0.10, 0.01, length(mouthRel));
  float voiceZ = mouthW * (uPulse * 0.022 + uBass * 0.018) * (0.5 + 0.5 * sin(uTime * 24.0));

  float zOut = (h * 0.42 * uDepthScale) + breath + voiceZ;

  float sx = (uTexAspect >= 1.0) ? 1.0 : uTexAspect;
  float sy = (uTexAspect >= 1.0) ? (1.0 / uTexAspect) : 1.0;

  // Framed cleanly so crown of hair & shoulders stay 100% inside the stage
  vec2 centered = (aUv * 2.0 - 1.0) * vec2(sx, sy) * 0.67 * uZoom;
  float hoverY = sin(uTime * 1.55) * 0.011;
  vec3 pos = vec3(centered.x, centered.y + 0.03 + hoverY, zOut);

  // Smooth clamped natural head rotation + off-axis cursor tracking
  float yaw = clamp(uYaw, -0.34, 0.34) + uMouse.x * 0.17 + sin(uTime * 0.58) * 0.075;
  float pitch = clamp(uPitch, -0.22, 0.22) + uMouse.y * 0.10 + sin(uTime * 0.86) * 0.030;

  float cy = cos(yaw), syw = sin(yaw);
  vec3 p1 = vec3(pos.x * cy - pos.z * syw, pos.y, pos.x * syw + pos.z * cy);
  float cp = cos(pitch), sp = sin(pitch);
  vec3 p2 = vec3(p1.x, p1.y * cp - p1.z * sp, p1.y * sp + p1.z * cp);

  vWorldPos = p2;
  vHeight = h;

  // True Off-Axis Perspective Camera
  vec3 eye = vec3(uMouse.x * 0.30 + sin(uTime * 0.58) * 0.06, -uMouse.y * 0.20 + 0.04, 2.04);
  vec3 rel = p2 - eye;
  float focal = 2.02;
  float dist = max(0.35, -rel.z);
  vec2 ndc = vec2((rel.x * focal / dist) / uAspect, (rel.y * focal / dist));
  float clipZ = clamp((dist - 0.35) / 4.0 * 2.0 - 1.0, -0.99, 0.99);
  gl_Position = vec4(ndc, clipZ, 1.0);
}`;

const FS_RELIEF = `#version 300 es
precision highp float;

in vec2 vUv;
in vec3 vWorldPos;
in float vHeight;

uniform sampler2D uAvatarTex;
uniform float uTime;
uniform float uPulse;
uniform float uBass;
uniform float uSpeaking;
uniform float uThinking;
uniform vec2 uMouse;
uniform int uShaderMode;
uniform float uDepthScale;

out vec4 fragColor;

float lumaAt(vec2 uv) {
  vec3 c = texture(uAvatarTex, clamp(uv, 0.001, 0.999)).rgb;
  return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 fuv = vUv;

  // Natural crisp eyelid blink (~every 4.8s, 0.13s duration) without smearing iris texture
  float bCycle = mod(uTime, 4.8);
  float blink = smoothstep(0.0, 0.055, bCycle) * (1.0 - smoothstep(0.065, 0.135, bCycle));
  float eL = length((fuv - vec2(0.398, 0.598)) * vec2(1.0, 2.6));
  float eR = length((fuv - vec2(0.602, 0.598)) * vec2(1.0, 2.6));
  float eyeMask = smoothstep(0.068, 0.015, min(eL, eR));
  fuv.y = mix(fuv.y, 0.618, eyeMask * blink * 0.78);

  // Subtle voice-reactive lip movement
  vec2 mRel = (fuv - vec2(0.50, 0.395)) * vec2(1.0, 2.8);
  float mouthMask = smoothstep(0.088, 0.012, length(mRel));
  float talkWave = (uPulse * 0.009 + uBass * 0.008) * sin(uTime * 26.0 + fuv.x * 16.0);
  fuv.y += sign(fuv.y - 0.395) * mouthMask * abs(talkWave);

  // Pure native HD texture fetch (zero chromatic blur in Photoreal 3D mode)
  vec3 albedo;
  if (uShaderMode == 1) {
    float ch = 0.0014 + uPulse * 0.0025;
    albedo = vec3(
      texture(uAvatarTex, clamp(fuv + vec2(ch, 0.0), 0.001, 0.999)).r,
      texture(uAvatarTex, clamp(fuv, 0.001, 0.999)).g,
      texture(uAvatarTex, clamp(fuv - vec2(ch, 0.0), 0.001, 0.999)).b
    );
  } else {
    albedo = texture(uAvatarTex, clamp(fuv, 0.001, 0.999)).rgb;
  }

  float lum = dot(albedo, vec3(0.299, 0.587, 0.114));

  // Smooth geometric + subtle micro-surface normals (zero plastic/wet bumps!)
  vec2 eps = vec2(0.004, 0.004);
  float hL = lumaAt(fuv - vec2(eps.x, 0.0));
  float hR = lumaAt(fuv + vec2(eps.x, 0.0));
  float hD = lumaAt(fuv - vec2(0.0, eps.y));
  float hU = lumaAt(fuv + vec2(0.0, eps.y));
  vec3 texN = normalize(vec3((hL - hR) * 0.32 * uDepthScale, (hD - hU) * 0.32 * uDepthScale, 1.0));
  vec3 rawGeoN = cross(dFdx(vWorldPos), dFdy(vWorldPos));
  vec3 geoN = length(rawGeoN) > 1e-6 ? normalize(rawGeoN) : vec3(0.0, 0.0, 1.0);
  if (geoN.z < 0.0) geoN = -geoN;
  vec3 N = normalize(mix(geoN, texN, 0.22));

  vec3 V = normalize(vec3(uMouse.x * 0.22, -uMouse.y * 0.14 + 0.04, 2.08) - vWorldPos);
  float ndotv = max(dot(N, V), 0.0);

  // Seamless black-void keying + grazing-angle feathering (eliminates thin side-edge slicing!)
  vec2 edgeDist = (vUv - vec2(0.50, 0.49)) / vec2(0.47, 0.48);
  float radialFade = smoothstep(1.02, 0.74, length(edgeDist));
  float bottomFade = smoothstep(0.0, 0.15, vUv.y);
  float grazingFade = smoothstep(0.04, 0.26, ndotv);
  float alpha = smoothstep(0.012, 0.088, lum) * radialFade * bottomFade * grazingFade;
  if (alpha < 0.015) discard;

  // Soft 3-point cinema studio lighting that enhances 3D form WITHOUT bleaching eyes or skin
  vec3 Lkey  = normalize(vec3(uMouse.x * 0.65 + sin(uTime * 0.5) * 0.28, 0.45 - uMouse.y * 0.3, 1.25));
  vec3 Lcyan = normalize(vec3(-0.92, 0.22, 0.42));
  vec3 Lmag  = normalize(vec3( 0.92, 0.18, 0.40));

  float diffKey = max(dot(N, Lkey), 0.0);
  vec3 Hkey = normalize(Lkey + V);
  float specSkin = pow(max(dot(N, Hkey), 0.0), 48.0);
  float fresnel  = pow(1.0 - ndotv, 3.2);

  float rimL = pow(max(dot(N, Lcyan), 0.0), 1.8) * fresnel;
  float rimR = pow(max(dot(N, Lmag),  0.0), 1.8) * fresnel;

  // True-to-photo color fidelity + gentle real-time 3D shading + colored rim wrap
  vec3 col = albedo * (0.90 + diffKey * 0.16);
  col += vec3(0.95, 0.97, 1.0) * specSkin * 0.055;
  col += vec3(0.16, 0.88, 1.0) * rimL * (0.38 + uPulse * 0.35);
  col += vec3(0.94, 0.36, 0.80) * rimR * (0.34 + uSpeaking * 0.35);

  // Subtle iris sparkle only when speaking/thinking ? keeps sapphire eyes 100% crisp & lifelike
  col *= 1.0 + eyeMask * (1.0 - blink) * (0.04 + uPulse * 0.12 + uThinking * 0.08);

  if (uShaderMode == 1) {
    float scan = 0.94 + 0.06 * sin(fuv.y * 340.0 - uTime * 7.5);
    float sweep = exp(-pow(fract(fuv.y - uTime * 0.18) - 0.5, 2.0) * 190.0);
    col = col * scan + vec3(0.20, 0.90, 1.0) * (sweep * 0.22 + fresnel * 0.20);
  } else if (uShaderMode == 2) {
    vec3 irid = 0.55 + 0.45 * cos(6.28318 * (vec3(0.0, 0.33, 0.67) + fresnel * 1.3 + uTime * 0.14));
    col = mix(col, col * irid * 1.35, 0.42) + irid * specSkin * 0.45;
  }

  fragColor = vec4(col, alpha);
}`;

// Pass 2A & 2C: 3D-10D Polytope Lines + Mobius + Depth Bokeh Sparks
const VS_GEO = `#version 300 es
precision highp float;
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec4 aCol;
layout(location = 2) in float aSize;
out vec4 vCol;
void main() {
  vCol = aCol;
  gl_Position = vec4(aPos.xy, 0.0, 1.0);
  gl_PointSize = aSize;
}`;

const FS_LINE = `#version 300 es
precision highp float;
in vec4 vCol;
out vec4 fragColor;
void main() { fragColor = vCol; }`;

const FS_POINT = `#version 300 es
precision highp float;
in vec4 vCol;
out vec4 fragColor;
void main() {
  vec2 d = gl_PointCoord - 0.5;
  float r = length(d);
  if (r > 0.5) discard;
  float glow = exp(-r * r * 12.0);
  fragColor = vec4(vCol.rgb * (0.85 + glow * 0.95), vCol.a * glow);
}`;

// Pass 3: Selective High-Threshold Optical Bloom + ACES Filmic Tone Mapping (keeps facial pores & eyes razor sharp)
const FS_BLOOM = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uSceneTex;
uniform vec2 uTexel;
uniform int uEnableBloom;
uniform float uPulse;

vec3 acesFilm(vec3 x) {
  float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}

void main() {
  vec3 col = texture(uSceneTex, vUv).rgb;
  if (uEnableBloom == 1) {
    vec3 bloom = vec3(0.0);
    const vec2 OFF[8] = vec2[](
      vec2(1.0, 0.0), vec2(-1.0, 0.0), vec2(0.0, 1.0), vec2(0.0, -1.0),
      vec2(0.707, 0.707), vec2(-0.707, 0.707), vec2(0.707, -0.707), vec2(-0.707, -0.707)
    );
    for (int i = 0; i < 8; i++) {
      vec3 s1 = texture(uSceneTex, vUv + OFF[i] * uTexel * 3.2).rgb;
      vec3 s2 = texture(uSceneTex, vUv + OFF[i] * uTexel * 8.5).rgb;
      bloom += max(s1 - 0.76, 0.0) * 0.095 + max(s2 - 0.72, 0.0) * 0.065;
    }
    vec3 streak = vec3(0.0);
    for (int k = -4; k <= 4; k++) {
      float fk = float(k);
      vec3 sk = texture(uSceneTex, vUv + vec2(fk * uTexel.x * 7.0, 0.0)).rgb;
      streak += max(sk - 0.80, 0.0) * (0.042 / (1.0 + abs(fk) * 0.35));
    }
    col += bloom * (0.72 + uPulse * 0.30) + streak * vec3(0.50, 0.88, 1.12);
  }
  vec2 vc = vUv * 2.0 - 1.0;
  col *= 1.0 - dot(vc, vc) * 0.10;
  col = acesFilm(col * 1.06);
  fragColor = vec4(col, 1.0);
}`;

// ============================================================================
// WEBGL2 PIPELINE + 140x140 RELIEF MESH + DEPTH FBO
// ============================================================================
function compileShader(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error("GLSL error:", gl.getShaderInfoLog(s));
  return s;
}
function linkProgram(vsSrc, fsSrc) {
  const p = gl.createProgram();
  gl.attachShader(p, compileShader(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(p, compileShader(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) console.error("Link error:", gl.getProgramInfoLog(p));
  return p;
}

let progBg, progRelief, progLine, progPoint, progBloom;
let emptyVao, reliefVao, reliefIndexCount = 0;
let geoVao, geoBuf, fbo, fboTex, fboDepthRb, avatarTex;
let fboW = 1, fboH = 1;

const MAX_VERTS = 28000;
const FLOATS_PER_VERT = 8;
const lineData = new Float32Array(MAX_VERTS * FLOATS_PER_VERT);
const ptData = new Float32Array(2500 * FLOATS_PER_VERT);
const fgPtData = new Float32Array(120 * FLOATS_PER_VERT);

const MOTE_COUNT = 160;
const motes = Array.from({ length: MOTE_COUNT }, (_, i) => ({
  angle: Math.random() * Math.PI * 2,
  rad: 0.25 + Math.random() * 0.72,
  y: -0.45 + Math.random() * 0.95,
  spd: 0.06 + Math.random() * 0.18,
  sz: 2.0 + Math.random() * 4.0,
  seed: i * 1.37
}));

const FG_SPARK_COUNT = 38;
const fgSparks = Array.from({ length: FG_SPARK_COUNT }, (_, i) => ({
  x: (Math.random() - 0.5) * 1.55,
  y: -0.65 + Math.random() * 1.4,
  spd: 0.05 + Math.random() * 0.12,
  sz: 3.5 + Math.random() * 6.5,
  seed: i * 2.13
}));

function buildReliefMesh(seg) {
  const verts = new Float32Array((seg + 1) * (seg + 1) * 2);
  let vi = 0;
  for (let y = 0; y <= seg; y++) {
    for (let x = 0; x <= seg; x++) {
      verts[vi++] = x / seg;
      verts[vi++] = y / seg;
    }
  }
  const indices = new Uint16Array(seg * seg * 6);
  let ii = 0;
  const row = seg + 1;
  for (let y = 0; y < seg; y++) {
    for (let x = 0; x < seg; x++) {
      const a = y * row + x;
      const b = a + 1;
      const c = a + row;
      const d = c + 1;
      indices[ii++] = a; indices[ii++] = b; indices[ii++] = c;
      indices[ii++] = b; indices[ii++] = d; indices[ii++] = c;
    }
  }
  reliefIndexCount = indices.length;
  reliefVao = gl.createVertexArray();
  gl.bindVertexArray(reliefVao);
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(gl.ARRAY_BUFFER, verts, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const ebo = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ebo);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  gl.bindVertexArray(null);
}

function initGL() {
  if (!gl) { document.getElementById("geoStats").textContent = "WebGL2 unavailable"; return false; }
  progBg     = linkProgram(VS_QUAD,   FS_BG);
  progRelief = linkProgram(VS_RELIEF, FS_RELIEF);
  progLine   = linkProgram(VS_GEO,    FS_LINE);
  progPoint  = linkProgram(VS_GEO,    FS_POINT);
  progBloom  = linkProgram(VS_QUAD,   FS_BLOOM);

  emptyVao = gl.createVertexArray();
  buildReliefMesh(140);

  geoVao = gl.createVertexArray();
  geoBuf = gl.createBuffer();
  gl.bindVertexArray(geoVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, geoBuf);
  gl.bufferData(gl.ARRAY_BUFFER, lineData.byteLength, gl.DYNAMIC_DRAW);
  const stride = FLOATS_PER_VERT * 4;
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, stride, 0);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, stride, 12);
  gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, stride, 28);
  gl.bindVertexArray(null);

  avatarTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, avatarTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  fbo = gl.createFramebuffer();
  fboTex = gl.createTexture();
  fboDepthRb = gl.createRenderbuffer();
  resizeGL();
  return true;
}

function resizeGL() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(2, Math.floor(canvas.clientWidth * dpr));
  const h = Math.max(2, Math.floor(canvas.clientHeight * dpr));
  if (canvas.width === w && canvas.height === h && fboW === w && fboH === h) return;
  canvas.width = w; canvas.height = h; fboW = w; fboH = h;
  if (!gl || !fbo) return;
  gl.bindTexture(gl.TEXTURE_2D, fboTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  gl.bindRenderbuffer(gl.RENDERBUFFER, fboDepthRb);
  gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);

  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, fboTex, 0);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, fboDepthRb);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
}
window.addEventListener("resize", resizeGL);

function loadSavedAvatar() {
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = () => {
    if (!gl) return;
    texAspect = img.naturalWidth / Math.max(1, img.naturalHeight);
    gl.bindTexture(gl.TEXTURE_2D, avatarTex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    hasAvatar = true;
    document.getElementById("clearAvatarBtn").style.display = "inline-block";
    updateHud();
  };
  img.onerror = () => { hasAvatar = false; document.getElementById("clearAvatarBtn").style.display = "none"; updateHud(); };
  img.src = "/api/entity/avatar?nocache=" + Date.now();
}

function uploadAvatarFile(file) {
  const reader = new FileReader();
  reader.onload = async () => {
    const r = await fetch("/api/entity/avatar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image_data: reader.result })
    });
    const j = await r.json();
    if (j.ok) {
      loadSavedAvatar();
      addMsg("ai", "[3D RELIEF LOCKED]: Photorealistic portrait projected onto 39,200-triangle WebGL2 3D relief mesh.");
    }
  };
  reader.readAsDataURL(file);
}

// Push Background 3D-10D Polytope & Mobius Lattice
function pushPolytope(lineCursor, ptCursor, tPhase, scale, yaw, pitch, aspect, isTwin, ms) {
  const n = dim;
  const perspD = 2.45 + (n - 3) * 0.27;
  const cosA = new Float32Array(n), sinA = new Float32Array(n);
  for (let a = 0; a < n - 1; a++) {
    const ang = tPhase * (0.52 + a * 0.13);
    cosA[a] = Math.cos(ang); sinA[a] = Math.sin(ang);
  }
  const cCross = Math.cos(tPhase * 0.37), sCross = Math.sin(tPhase * 0.37);
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const yCenter = 0.14;

  for (let i = 0; i < vertCount; i++) {
    const base = i * n;
    for (let k = 0; k < n; k++) workP[k] = vertsFlat[base + k];
    for (let a = 0; a < n - 1; a++) {
      const ca = cosA[a], sa = sinA[a];
      const pa = workP[a], pb = workP[a + 1];
      workP[a] = pa * ca - pb * sa; workP[a + 1] = pa * sa + pb * ca;
    }
    if (n >= 4) {
      const p0 = workP[0], pL = workP[n - 1];
      workP[0] = p0 * cCross - pL * sCross; workP[n - 1] = p0 * sCross + pL * cCross;
    }
    let acc = 1.0;
    for (let d = n - 1; d >= 3; d--) acc *= (perspD / (perspD - workP[d]));
    const x = workP[0] * acc, y = workP[1] * acc, z = workP[2] * acc;
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
    const y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    const zf = 3.3 / (3.3 - z2);
    projBuf[i * 3]     = (x1 * scale * zf) / aspect;
    projBuf[i * 3 + 1] = yCenter + y2 * scale * zf;
    projBuf[i * 3 + 2] = z2;
  }

  const baseAlpha = dim >= 10 ? 0.08 : (dim === 9 ? 0.12 : (dim >= 7 ? 0.22 : 0.38));
  const aVal = (isTwin ? baseAlpha * 0.55 : baseAlpha) * (shaderMode === 3 ? 1.45 : 0.72);
  const cols = isTwin
    ? [[0.92, 0.34, 0.76], [0.62, 0.45, 1.0], [0.16, 0.82, 1.0]]
    : [[0.14, 0.86, 1.0],  [0.16, 0.94, 0.70], [0.46, 0.52, 1.0]];

  for (let e = 0; e < edgeCount; e++) {
    if (lineCursor + 2 > MAX_VERTS) break;
    const iA = edgeIndices[e * 2] * 3, iB = edgeIndices[e * 2 + 1] * 3;
    const c = cols[edgeBand[e]];
    const dFade = Math.max(0.25, Math.min(1.0, (projBuf[iA + 2] + projBuf[iB + 2]) * 0.25 + 0.75));
    const al = aVal * dFade;
    let o = lineCursor * FLOATS_PER_VERT;
    lineData[o] = projBuf[iA]; lineData[o + 1] = projBuf[iA + 1]; lineData[o + 2] = projBuf[iA + 2];
    lineData[o + 3] = c[0]; lineData[o + 4] = c[1]; lineData[o + 5] = c[2]; lineData[o + 6] = al; lineData[o + 7] = 1.0;
    o += FLOATS_PER_VERT;
    lineData[o] = projBuf[iB]; lineData[o + 1] = projBuf[iB + 1]; lineData[o + 2] = projBuf[iB + 2];
    lineData[o + 3] = c[0]; lineData[o + 4] = c[1]; lineData[o + 5] = c[2]; lineData[o + 6] = al; lineData[o + 7] = 1.0;
    lineCursor += 2;
  }

  const pStep = dim >= 10 ? 2 : 1;
  const pCol = isTwin ? [0.96, 0.44, 0.82] : [0.30, 0.96, 0.88];
  for (let i = 0; i < vertCount; i += pStep) {
    if (ptCursor >= 2490) break;
    const idx = i * 3, o = ptCursor * FLOATS_PER_VERT;
    const sz = Math.max(2.0, (projBuf[idx + 2] + 1.5) * (dim >= 9 ? 1.6 : 2.8) + speakingPulse * 2.0);
    ptData[o] = projBuf[idx]; ptData[o + 1] = projBuf[idx + 1]; ptData[o + 2] = projBuf[idx + 2];
    ptData[o + 3] = pCol[0]; ptData[o + 4] = pCol[1]; ptData[o + 5] = pCol[2];
    ptData[o + 6] = isTwin ? 0.45 : 0.72; ptData[o + 7] = sz;
    ptCursor++;
  }
  return [lineCursor, ptCursor];
}

function pushMobius(lineCursor, ms, scale, yaw, pitch, aspect) {
  const U = 84, V = 5;
  const t = ms * 0.00068;
  const majR = 0.98 + speakingPulse * 0.05;
  const halfW = 0.19 + speakingPulse * 0.025;
  const cy = Math.cos(yaw + t * 0.42), sy = Math.sin(yaw + t * 0.42);
  const cp = Math.cos(pitch + 0.40 + Math.sin(t * 0.6) * 0.16);
  const sp = Math.sin(pitch + 0.40 + Math.sin(t * 0.6) * 0.16);
  const yCenter = 0.14;

  function evalPt(u, v) {
    const twist = u * 0.5 + t * 0.8;
    const rr = majR + v * Math.cos(twist);
    const x = rr * Math.cos(u), y = v * Math.sin(twist), z = rr * Math.sin(u);
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
    const y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    const zf = 3.2 / (3.2 - z2);
    return [(x1 * scale * zf) / aspect, yCenter + y2 * scale * zf, z2];
  }

  for (let vi = 0; vi < V; vi++) {
    const v = ((vi / (V - 1)) * 2.0 - 1.0) * halfW;
    const isRim = (vi === 0 || vi === V - 1);
    const rC = isRim ? 0.22 : 0.90, gC = isRim ? 0.92 : 0.38, bC = isRim ? 1.0 : 0.86;
    const al = isRim ? 0.48 : 0.18;
    let prev = evalPt(0, v);
    for (let ui = 1; ui <= U; ui++) {
      const cur = evalPt((ui / U) * Math.PI * 2.0, v);
      if (lineCursor + 2 > MAX_VERTS) break;
      let o = lineCursor * FLOATS_PER_VERT;
      lineData[o] = prev[0]; lineData[o + 1] = prev[1]; lineData[o + 2] = prev[2];
      lineData[o + 3] = rC; lineData[o + 4] = gC; lineData[o + 5] = bC; lineData[o + 6] = al; lineData[o + 7] = 1.0;
      o += FLOATS_PER_VERT;
      lineData[o] = cur[0]; lineData[o + 1] = cur[1]; lineData[o + 2] = cur[2];
      lineData[o + 3] = rC; lineData[o + 4] = gC; lineData[o + 5] = bC; lineData[o + 6] = al; lineData[o + 7] = 1.0;
      lineCursor += 2;
      prev = cur;
    }
  }
  return lineCursor;
}

function pushBgMotes(ptCursor, ms, aspect) {
  const t = ms * 0.001;
  for (let i = 0; i < MOTE_COUNT; i++) {
    if (ptCursor >= 2490) break;
    const m = motes[i];
    const yy = -0.64 + ((m.y + 0.5 + t * m.spd * 0.32) % 1.44);
    const coneW = (0.16 + Math.max(0, yy + 0.64) * 0.48) * m.rad;
    const ang = m.angle + t * m.spd * 0.65;
    const o = ptCursor * FLOATS_PER_VERT;
    const isPink = (i % 3 === 0);
    ptData[o] = (Math.cos(ang) * coneW) / aspect; ptData[o + 1] = yy; ptData[o + 2] = 0.0;
    ptData[o + 3] = isPink ? 0.96 : 0.24; ptData[o + 4] = isPink ? 0.40 : 0.92; ptData[o + 5] = isPink ? 0.86 : 1.0;
    ptData[o + 6] = (0.30 + 0.42 * Math.sin(t * 2.2 + m.seed)) * (1.0 - Math.max(0, yy) * 0.42);
    ptData[o + 7] = m.sz + speakingPulse * 1.8;
    ptCursor++;
  }
  return ptCursor;
}

function pushFgSparks(ms, aspect) {
  const t = ms * 0.001;
  let c = 0;
  for (let i = 0; i < FG_SPARK_COUNT; i++) {
    const s = fgSparks[i];
    const yy = -0.58 + ((s.y + 0.65 + t * s.spd) % 1.42);
    // Exaggerated foreground parallax (sparks float IN FRONT of the 3D face!)
    const xx = (s.x - smoothMX * 0.28 + Math.sin(t * 0.7 + s.seed) * 0.06) / aspect;
    const o = c * FLOATS_PER_VERT;
    const isPink = (i % 2 === 0);
    fgPtData[o] = xx; fgPtData[o + 1] = yy + smoothMY * 0.16; fgPtData[o + 2] = 0.0;
    fgPtData[o + 3] = isPink ? 0.96 : 0.35; fgPtData[o + 4] = isPink ? 0.52 : 0.95; fgPtData[o + 5] = 1.0;
    fgPtData[o + 6] = 0.24 + 0.26 * Math.sin(t * 2.0 + s.seed);
    fgPtData[o + 7] = s.sz + speakingPulse * 2.2;
    c++;
  }
  return c;
}

// ============================================================================
// 60 FPS GPU RENDER LOOP
// ============================================================================
function renderFrame(ms) {
  fpsFrames++;
  if (ms - fpsLast >= 600) {
    liveFps = Math.round((fpsFrames * 1000) / (ms - fpsLast));
    fpsFrames = 0; fpsLast = ms;
    updateHud();
  }

  smoothMX += (normMouseX - smoothMX) * 0.08;
  if (!isDragging) { camYaw *= 0.965; camPitch += (0.02 - camPitch) * 0.035; }
  smoothMY += (normMouseY - smoothMY) * 0.08;

  if (isSpeaking && analyser && freqData) {
    analyser.getByteFrequencyData(freqData);
    let b = 0, m = 0, hi = 0;
    for (let i = 0; i < 10; i++) b += freqData[i];
    for (let i = 10; i < 32; i++) m += freqData[i];
    for (let i = 32; i < freqData.length; i++) hi += freqData[i];
    voiceBass = (b / 10) / 140.0;
    voiceMid  = (m / 22) / 110.0;
    voiceHigh = (hi / Math.max(1, freqData.length - 32)) / 90.0;
    speakingPulse = Math.max(speakingPulse * 0.84, Math.min(2.0, voiceBass * 0.45 + voiceMid * 0.45 + voiceHigh * 0.25));
  } else {
    speakingPulse *= 0.91; voiceBass *= 0.88; voiceMid *= 0.88; voiceHigh *= 0.88;
  }

  if (!gl) { requestAnimationFrame(renderFrame); return; }
  resizeGL();

  const w = canvas.width, h = canvas.height;
  const aspect = w / Math.max(1, h);
  const tSec = ms * 0.001;

  // Bind offscreen FBO (with 24-bit hardware depth buffer!)
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.viewport(0, 0, w, h);
  gl.clearDepth(1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  // --- PASS 1: Obsidian Chamber + Volumetric Emitter (+ Fallback SDF only if no portrait loaded) ---
  gl.disable(gl.DEPTH_TEST);
  gl.disable(gl.BLEND);
  gl.useProgram(progBg);
  gl.uniform2f(gl.getUniformLocation(progBg, "uRes"), w, h);
  gl.uniform1f(gl.getUniformLocation(progBg, "uTime"), tSec);
  gl.uniform1f(gl.getUniformLocation(progBg, "uPulse"), speakingPulse);
  gl.uniform1f(gl.getUniformLocation(progBg, "uYaw"), camYaw);
  gl.uniform1f(gl.getUniformLocation(progBg, "uPitch"), camPitch);
  gl.uniform1f(gl.getUniformLocation(progBg, "uZoom"), zoomScale);
  gl.uniform2f(gl.getUniformLocation(progBg, "uMouse"), smoothMX, smoothMY);
  gl.uniform1i(gl.getUniformLocation(progBg, "uShaderMode"), shaderMode);
  gl.uniform1i(gl.getUniformLocation(progBg, "uShowFallbackSdf"), (!hasAvatar && shaderMode !== 3) ? 1 : 0);
  gl.bindVertexArray(emptyVao);
  gl.drawArrays(gl.TRIANGLES, 0, 6);

  // --- PASS 2A: Background 3D-10D Polytope + Mobius Superposition + Rising Motes ---
  const speed = isThinking ? 0.00105 : (isSpeaking ? 0.00085 : 0.00048);
  const tPhase = ms * speed;
  const liveYaw = camYaw + tPhase * 0.22 - smoothMX * 0.14;
  const baseScale = 0.66 * zoomScale * (1.0 + speakingPulse * 0.05);

  let lineCursor = 0, ptCursor = 0;
  if (showLattice || shaderMode === 3) {
    [lineCursor, ptCursor] = pushPolytope(lineCursor, ptCursor, tPhase, baseScale, liveYaw, camPitch + smoothMY * 0.08, aspect, false, ms);
    [lineCursor, ptCursor] = pushPolytope(lineCursor, ptCursor, -tPhase * 0.8 + 1.1, baseScale * 0.78, -liveYaw * 0.7, camPitch + 0.18, aspect, true, ms);
  }
  if (showMobius) {
    lineCursor = pushMobius(lineCursor, ms, baseScale * 1.05, liveYaw, camPitch, aspect);
  }
  ptCursor = pushBgMotes(ptCursor, ms, aspect);

  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
  gl.bindVertexArray(geoVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, geoBuf);
  if (lineCursor > 0) {
    gl.useProgram(progLine);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, lineData.subarray(0, lineCursor * FLOATS_PER_VERT));
    gl.drawArrays(gl.LINES, 0, lineCursor);
  }
  if (ptCursor > 0) {
    gl.useProgram(progPoint);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, ptData.subarray(0, ptCursor * FLOATS_PER_VERT));
    gl.drawArrays(gl.POINTS, 0, ptCursor);
  }

  // --- PASS 2B: TRUE 3D DEPTH-BUFFERED PHOTOREAL RELIEF FACE MESH (Popping Out of Screen!) ---
  if (hasAvatar && shaderMode !== 3) {
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.depthMask(true);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

    gl.useProgram(progRelief);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, avatarTex);
    gl.uniform1i(gl.getUniformLocation(progRelief, "uAvatarTex"), 0);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uTime"), tSec);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uPulse"), speakingPulse);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uBass"), voiceBass);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uSpeaking"), isSpeaking ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uThinking"), isThinking ? 1.0 : 0.0);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uAspect"), aspect);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uTexAspect"), texAspect);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uYaw"), camYaw);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uPitch"), camPitch);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uZoom"), zoomScale);
    gl.uniform2f(gl.getUniformLocation(progRelief, "uMouse"), smoothMX, smoothMY);
    gl.uniform1i(gl.getUniformLocation(progRelief, "uShaderMode"), shaderMode);
    gl.uniform1f(gl.getUniformLocation(progRelief, "uDepthScale"), depthStrength);

    gl.bindVertexArray(reliefVao);
    gl.drawElements(gl.TRIANGLES, reliefIndexCount, gl.UNSIGNED_SHORT, 0);
    gl.disable(gl.DEPTH_TEST);
  }

  // --- PASS 2C: Foreground Depth-Parallax Floating Bokeh Sparks (In Front of the Face) ---
  const fgCount = pushFgSparks(ms, aspect);
  if (fgCount > 0) {
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
    gl.bindVertexArray(geoVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, geoBuf);
    gl.useProgram(progPoint);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, fgPtData.subarray(0, fgCount * FLOATS_PER_VERT));
    gl.drawArrays(gl.POINTS, 0, fgCount);
  }

  // --- PASS 3: Selective Optical Bloom + ACES Filmic Tone Mapping ---
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.viewport(0, 0, w, h);
  gl.disable(gl.BLEND);
  gl.useProgram(progBloom);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, fboTex);
  gl.uniform1i(gl.getUniformLocation(progBloom, "uSceneTex"), 0);
  gl.uniform2f(gl.getUniformLocation(progBloom, "uTexel"), 1.0 / w, 1.0 / h);
  gl.uniform1i(gl.getUniformLocation(progBloom, "uEnableBloom"), showBloom ? 1 : 0);
  gl.uniform1f(gl.getUniformLocation(progBloom, "uPulse"), speakingPulse);
  gl.bindVertexArray(emptyVao);
  gl.drawArrays(gl.TRIANGLES, 0, 6);

  requestAnimationFrame(renderFrame);
}

// ============================================================================
// UI CONTROLS, VOICE & CHAT BRIDGE
// ============================================================================
const dimControls = document.getElementById("dimControls");
[3, 4, 5, 6, 7, 8, 9, 10].forEach(d => {
  const b = document.createElement("button");
  b.className = "dim-btn"; b.dataset.d = d; b.textContent = d + "D";
  b.onclick = () => buildHypercube(d);
  dimControls.appendChild(b);
});

const SHADERS = [
  { id: 0, label: "PHOTOREAL 3D" },
  { id: 1, label: "HOLOGRAM PRO" },
  { id: 2, label: "LIQUID CHROME" },
  { id: 3, label: "PURE 10D CORE" }
];
const shaderControls = document.getElementById("shaderControls");
SHADERS.forEach(sh => {
  const b = document.createElement("button");
  b.className = "mode-btn" + (sh.id === shaderMode ? " active" : "");
  b.dataset.sh = sh.id; b.textContent = sh.label;
  b.onclick = () => {
    shaderMode = sh.id;
    document.getElementById("shaderTag").textContent = "[" + sh.label + "]";
    document.querySelectorAll("#shaderControls .mode-btn").forEach(btn => btn.classList.toggle("active", Number(btn.dataset.sh) === sh.id));
    updateHud();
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
  setBtn("togSuperpos", "10D LATTICE", showLattice);
  setBtn("togBloom", "OPTICAL BLOOM", showBloom);
  updateHud();
}

document.getElementById("togMobius").onclick = () => { showMobius = !showMobius; syncToggleBtns(); };
document.getElementById("togSuperpos").onclick = () => { showLattice = !showLattice; syncToggleBtns(); };
document.getElementById("togBloom").onclick = () => { showBloom = !showBloom; syncToggleBtns(); };
document.getElementById("togHeadTrack").onclick = () => { if (headTrackOn) stopHeadTrack(); else startHeadTrack(); };
document.getElementById("togCleanHud").onclick = () => stageWrap.classList.toggle("clean-hud");
document.getElementById("depthSlider").oninput = e => { depthStrength = parseFloat(e.target.value); };
window.addEventListener("keydown", e => {
  if (e.key.toLowerCase() === "h" && document.activeElement.tagName !== "INPUT") stageWrap.classList.toggle("clean-hud");
});

document.getElementById("uploadAvatarBtn").onclick = () => document.getElementById("avatarFile").click();
document.getElementById("avatarFile").onchange = e => {
  const file = e.target.files && e.target.files[0];
  if (file) uploadAvatarFile(file);
};
document.getElementById("clearAvatarBtn").onclick = async () => {
  await fetch("/api/entity/avatar", { method: "DELETE" });
  hasAvatar = false;
  document.getElementById("clearAvatarBtn").style.display = "none";
  updateHud();
};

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
  rec.onstart = () => { speakingPulse = 1.2; document.getElementById("micBtn").textContent = "LISTENING..."; };
  rec.onend = () => { document.getElementById("micBtn").textContent = "MIC"; };
  rec.onresult = e => { document.getElementById("msgInput").value = e.results[0][0].transcript; sendChat(); };
  rec.start();
}

function stopCurrentAudio() {
  isSpeaking = false;
  if (currentAudio) { try { currentAudio.pause(); } catch (_) {} currentAudio = null; }
  if (currentObjectUrl) { URL.revokeObjectURL(currentObjectUrl); currentObjectUrl = null; }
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
    opt.value = m; opt.textContent = m;
    if (prevModel ? m === prevModel : m === j.active_model) opt.selected = true;
    sel.appendChild(opt);
  });

  const vsel = document.getElementById("voiceSelect");
  const prevVoice = vsel.value || localStorage.getItem("monday_voice") || j.default_voice;
  vsel.innerHTML = "";
  Object.entries(j.voices || {}).forEach(([vid, label]) => {
    const opt = document.createElement("option");
    opt.value = vid; opt.textContent = label;
    if (vid === prevVoice) opt.selected = true;
    vsel.appendChild(opt);
  });
  vsel.onchange = () => localStorage.setItem("monday_voice", vsel.value);

  document.getElementById("statusBar").innerHTML =
    "<b>Engine:</b> " + (j.ollama_online ? "<span style='color:#34d399'>ONLINE</span> (" + (sel.value || j.active_model) + ")" : "<span style='color:#f87171'>OFFLINE</span>") +
    " | <b>v5.3 Hologram Window</b> | <b>Memory:</b> " + j.memory_messages +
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
  isThinking = true; speakingPulse = 0.9;
  try {
    const r = await fetch("/api/entity/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, model })
    });
    const j = await r.json();
    pending.remove(); isThinking = false;
    if (j.ok) {
      const note = j.profile_updated ? " | " + j.profile_updated : "";
      addMsg("ai", j.reply + "\n[" + j.model + " | " + j.latency_ms + "ms | LIVE TELEMETRY" + note + "]");
      speakNeural(j.reply);
      refreshStatus();
    } else {
      addMsg("err", "ERROR: " + (j.error || "Unknown error"));
    }
  } catch (ex) {
    pending.remove(); isThinking = false;
    addMsg("err", "NETWORK ERROR: " + ex);
  }
}

document.getElementById("sendBtn").onclick = () => sendChat();
document.getElementById("msgInput").addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });
document.getElementById("micBtn").onclick = startMic;
document.getElementById("scanBtn").onclick = () => sendChat("Give me a quick spoken brief on SovereignCore health, our 100 active revenue streams, and verified Stripe sales.");
document.getElementById("testVoiceBtn").onclick = () => {
  const v = document.getElementById("voiceSelect").value;
  const line = v.startsWith("en-ZA")
    ? "Hey Thomas, version five true 3D relief engine is live on your GPU. Move your cursor across the screen and watch the depth shift."
    : "Hey Thomas, version five is online. Thirty-nine thousand displaced 3D triangles, live off-axis parallax, and neural voice sync are locked in.";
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

buildHypercube(4);
initGL();
syncToggleBtns();
loadSavedAvatar();
setInterval(() => { if (!hasAvatar) loadSavedAvatar(); }, 2000);
refreshStatus();
requestAnimationFrame(renderFrame);
</script>
</body>
</html>
"""


@app.route("/")
def index():
    resp = Response(HTML_PAGE, mimetype="text/html")
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return resp


if __name__ == "__main__":
    init_db()
    print("[+] M.O.N.D.A.Y. v5.3 (True 3D Relief GPU Engine) starting on http://127.0.0.1:8008")
    app.run(host="127.0.0.1", port=8008, debug=False)