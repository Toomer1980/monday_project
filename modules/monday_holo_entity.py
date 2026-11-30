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
    return jsonify(
        {
            "entity": "M.O.N.D.A.Y.",
            "version": "4.1",
            "renderer": "WebGL2 GLSL 300 es // 3D-10D Dekeract + Mobius + 2.5D Depth-Parallax Face + Optical Bloom",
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
            if len(raw) > 15 * 1024 * 1024:
                return jsonify({"ok": False, "error": "Image too large (max 15MB)"}), 413
            with open(AVATAR_PATH, "wb") as f:
                f.write(raw)
            return jsonify({"ok": True, "custom_avatar_loaded": True, "bytes": len(raw)})
        except Exception as ex:
            return jsonify({"ok": False, "error": str(ex)}), 400
    if not os.path.exists(AVATAR_PATH):
        return jsonify({"ok": False, "error": "No custom avatar"}), 404
    raw = open(AVATAR_PATH, "rb").read()
    return Response(raw, mimetype=_detect_img_mime(raw))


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
<title>M.O.N.D.A.Y. v4.1 // WebGL2 GPU Hologram Superposition</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: #01040a;
    color: #e2f1ff;
    font-family: Consolas, 'Segoe UI', monospace;
    height: 100vh;
    overflow: hidden;
    display: grid;
    grid-template-columns: 1.48fr 1fr;
  }
  .stage {
    position: relative;
    display: flex;
    flex-direction: column;
    border-right: 1px solid rgba(56, 189, 248, 0.30);
    overflow: hidden;
    user-select: none;
    background: #01040a;
  }
  .stage.dragover::after {
    content: "DROP HOLOGRAM FACE IMAGE TO LOCK INTO GPU CORE";
    position: absolute;
    inset: 16px;
    border: 2px dashed #38bdf8;
    border-radius: 14px;
    background: rgba(2, 16, 36, 0.72);
    color: #67e8f9;
    font-size: 16px;
    font-weight: bold;
    letter-spacing: 1.5px;
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 20;
    pointer-events: none;
  }
  .hud-top {
    position: absolute;
    top: 11px;
    left: 13px;
    right: 13px;
    z-index: 6;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    pointer-events: none;
    flex-wrap: wrap;
  }
  .badge {
    background: rgba(3, 13, 28, 0.80);
    border: 1px solid rgba(56, 189, 248, 0.45);
    box-shadow: 0 0 18px rgba(14, 165, 233, 0.18);
    padding: 6px 11px;
    border-radius: 8px;
    font-size: 11px;
    letter-spacing: 0.85px;
    pointer-events: auto;
    backdrop-filter: blur(8px);
  }
  .hud-bottom {
    position: absolute;
    bottom: 11px;
    left: 11px;
    right: 11px;
    z-index: 6;
    display: flex;
    flex-direction: column;
    gap: 6px;
    align-items: center;
  }
  .bar-row {
    display: flex;
    gap: 5px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .dim-btn, .mode-btn {
    background: rgba(4, 16, 34, 0.84);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.40);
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
    box-shadow: 0 0 16px rgba(34, 211, 238, 0.85);
  }
  .mode-btn.active {
    background: linear-gradient(135deg, #7c3aed, #db2777);
    color: #fff;
    border-color: #f472b6;
    box-shadow: 0 0 14px rgba(236, 72, 153, 0.72);
  }
  .mode-btn.toggle-on {
    background: rgba(16, 185, 129, 0.22);
    color: #6ee7b7;
    border-color: #34d399;
  }
  .stage.clean-hud .hud-top, .stage.clean-hud .hud-bottom { opacity: 0.05; transition: opacity 0.25s ease; }
  .stage.clean-hud .hud-top:hover, .stage.clean-hud .hud-bottom:hover { opacity: 1.0; }
  .stage.clean-hud .hud-top, .stage.clean-hud .hud-bottom { opacity: 0.05; transition: opacity 0.25s ease; }
  .stage.clean-hud .hud-top:hover, .stage.clean-hud .hud-bottom:hover { opacity: 1.0; }
  .stage.clean-hud .hud-top, .stage.clean-hud .hud-bottom { opacity: 0.05; transition: opacity 0.25s ease; }
  .stage.clean-hud .hud-top:hover, .stage.clean-hud .hud-bottom:hover { opacity: 1.0; }
  canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  canvas:active { cursor: grabbing; }
  .panel {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: rgba(3, 9, 18, 0.97);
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
      <div class="badge">M.O.N.D.A.Y. v4.1 // <span id="dimLabel" style="color:#38bdf8">4D TESSERACT</span> <span id="shaderTag" style="color:#f472b6">[SUPERPOSITION]</span></div>
      <div class="badge" id="geoStats">WebGL2 GPU // Initializing...</div>
    </div>
    <canvas id="glcanvas"></canvas>
    <div class="hud-bottom">
      <div class="bar-row" id="shaderControls"></div>
      <div class="bar-row" id="layerControls">
        <button class="mode-btn toggle-on" id="togMobius">MOBIUS: ON</button>
        <button class="mode-btn toggle-on" id="togSuperpos">SUPERPOS: ON</button>
        <button class="mode-btn toggle-on" id="togEntity">FACE CORE: ON</button>
        <button class="mode-btn toggle-on" id="togBloom">GPU BLOOM: ON</button>
        <button class="mode-btn" id="togCleanHud" title="Fade controls until hover (Hotkey: H)">CLEAN HUD</button>
        <button class="mode-btn" id="togCleanHud" title="Fade controls until hover (Hotkey: H)">CLEAN HUD</button>
        <button class="mode-btn" id="togCleanHud" title="Fade controls until hover (Hotkey: H)">CLEAN HUD</button>
        <button class="mode-btn" id="uploadAvatarBtn" style="border-color:#f472b6;color:#fbcfe8;">LOAD AVATAR</button>
        <button class="mode-btn" id="clearAvatarBtn" style="display:none;">3D SDF BUST</button>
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
// M.O.N.D.A.Y. v4.1 // HARDWARE WEBGL2 GLSL 300 ES HOLOGRAM ENGINE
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

// Camera & Render States
let camYaw = 0.0, camPitch = 0.08, zoomScale = 1.0;
let isDragging = false, lastMX = 0, lastMY = 0;
let normMouseX = 0.0, normMouseY = 0.0;
let shaderMode = 0; // 0=SUPERPOSITION, 1=LIQUID_CHROME, 2=MATRIX_FACE, 3=PURE_POLYTOPE
let showMobius = true, showSuperpos = true, showEntity = true, showBloom = true;
let hasAvatar = false;

let speakingPulse = 0.0, voiceBass = 0.0, voiceMid = 0.0, voiceHigh = 0.0;
let isThinking = false, isSpeaking = false;
let fpsFrames = 0, fpsLast = performance.now(), liveFps = 60;

// Audio FFT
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

// Mouse Orbit / Zoom / Reset
canvas.addEventListener("mousedown", e => { isDragging = true; lastMX = e.clientX; lastMY = e.clientY; });
window.addEventListener("mouseup", () => { isDragging = false; });
window.addEventListener("mousemove", e => {
  const r = canvas.getBoundingClientRect();
  if (r.width > 0 && r.height > 0) {
    normMouseX = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1));
    normMouseY = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
  }
  if (isDragging) {
    camYaw += (e.clientX - lastMX) * 0.0065;
    camPitch = Math.max(-0.95, Math.min(0.95, camPitch + (e.clientY - lastMY) * 0.0065));
    lastMX = e.clientX;
    lastMY = e.clientY;
  }
});
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  zoomScale = Math.max(0.55, Math.min(1.85, zoomScale * (e.deltaY > 0 ? 0.93 : 1.07)));
}, { passive: false });
canvas.addEventListener("dblclick", () => { camYaw = 0.0; camPitch = 0.08; zoomScale = 1.0; });

// Drag-and-drop avatar image directly onto the stage
const stageWrap = document.getElementById("stageWrap");
stageWrap.addEventListener("dragover", e => { e.preventDefault(); stageWrap.classList.add("dragover"); });
stageWrap.addEventListener("dragleave", () => stageWrap.classList.remove("dragover"));
stageWrap.addEventListener("drop", e => {
  e.preventDefault();
  stageWrap.classList.remove("dragover");
  const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
  if (file && file.type.startsWith("image/")) uploadAvatarFile(file);
});

// Build N-D Hypercube (3D -> 10D Dekeract)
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
  const faceStr = !showEntity ? "POLYTOPE ONLY" : (hasAvatar ? "HD FACE SHADER" : "3D SDF SCULPT");
  document.getElementById("geoStats").textContent =
    "V:" + vertCount + " | E:" + (showSuperpos ? edgeCount * 2 : edgeCount) + " | " + faceStr + " | " + liveFps + " FPS";
}

// ============================================================================
// GLSL 300 ES SHADERS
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

// Pass 1: Volumetric Emitter + Raymarched 3D SDF Sculpted AI Bust OR 2.5D Depth-Parallax HD Avatar Face
const FS_HOLO = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform vec2 uRes;
uniform float uTime;
uniform float uPulse;
uniform float uBass;
uniform float uHigh;
uniform float uThinking;
uniform float uSpeaking;
uniform float uYaw;
uniform float uPitch;
uniform float uZoom;
uniform vec2 uMouse;
uniform int uShaderMode;
uniform int uShowEntity;
uniform int uHasAvatar;
uniform sampler2D uAvatarTex;

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

mat2 rot2(float a) {
  float c = cos(a), s = sin(a);
  return mat2(c, -s, s, c);
}

float smin(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}

float smax(float a, float b, float k) {
  return -smin(-a, -b, k);
}

float sdEllipsoid(vec3 p, vec3 r) {
  float k0 = length(p / r);
  float k1 = length(p / (r * r));
  return k0 * (k0 - 1.0) / max(k1, 1e-4);
}

float sdCapsule(vec3 p, vec3 a, vec3 b, float r) {
  vec3 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
  return length(pa - ba * h) - r;
}

// Sculpted 3D Female AI Head, Neck & Collarbones SDF
float sdFemaleBust(vec3 p) {
  vec3 q = p;
  q.x = abs(q.x);

  // Cranium & sculpted oval face
  float cranium = sdEllipsoid(p - vec3(0.0, 0.24, -0.04), vec3(0.31, 0.34, 0.35));
  float jaw = sdEllipsoid(p - vec3(0.0, -0.02, 0.05), vec3(0.22, 0.27, 0.27));
  float chin = sdEllipsoid(p - vec3(0.0, -0.22, 0.14), vec3(0.11, 0.11, 0.13));
  float head = smin(cranium, jaw, 0.12);
  head = smin(head, chin, 0.08);

  // Sculpted cheekbones
  float cheek = sdEllipsoid(q - vec3(0.17, 0.04, 0.16), vec3(0.12, 0.09, 0.13));
  head = smin(head, cheek, 0.07);

  // Brow ridge & eye sockets
  float brow = sdCapsule(q, vec3(0.03, 0.19, 0.27), vec3(0.18, 0.17, 0.22), 0.038);
  head = smin(head, brow, 0.045);
  float eyeSocket = sdEllipsoid(q - vec3(0.115, 0.11, 0.27), vec3(0.078, 0.052, 0.085));
  head = smax(head, -eyeSocket, 0.03);

  // Sculpted nose bridge & tip
  float noseBridge = sdCapsule(p, vec3(0.0, 0.15, 0.28), vec3(0.0, 0.01, 0.345), 0.026);
  float noseTip = length(p - vec3(0.0, 0.00, 0.345)) - 0.032;
  head = smin(head, smin(noseBridge, noseTip, 0.02), 0.03);

  // Lips (subtle voice-reactive aperture)
  float mouthGap = 0.008 + uPulse * 0.022;
  float upperLip = sdCapsule(q, vec3(0.0, -0.095 + mouthGap * 0.5, 0.29), vec3(0.068, -0.105, 0.255), 0.022);
  float lowerLip = sdCapsule(q, vec3(0.0, -0.128 - mouthGap * 0.7, 0.285), vec3(0.062, -0.118, 0.255), 0.024);
  head = smin(head, upperLip, 0.018);
  head = smin(head, lowerLip, 0.018);
  float mouthCavity = sdEllipsoid(p - vec3(0.0, -0.112, 0.285), vec3(0.068, mouthGap + 0.006, 0.04));
  head = smax(head, -mouthCavity, 0.012);

  // Slender neck & sculpted shoulders/collarbone
  float neck = sdCapsule(p, vec3(0.0, -0.16, -0.01), vec3(0.0, -0.56, -0.04), 0.125);
  float shoulders = sdEllipsoid(p - vec3(0.0, -0.78, -0.05), vec3(0.66, 0.28, 0.26));
  float clavicle = sdCapsule(q, vec3(0.05, -0.56, 0.12), vec3(0.42, -0.58, 0.02), 0.042);
  float bust = smin(head, neck, 0.08);
  bust = smin(bust, shoulders, 0.12);
  bust = smin(bust, clavicle, 0.06);

  // Dissolve smoothly at lower chest
  float cutBottom = -p.y - 0.80;
  return smax(bust, cutBottom, 0.08);
}

vec3 calcNormal(vec3 p) {
  vec2 e = vec2(0.0025, -0.0025);
  return normalize(
    e.xyy * sdFemaleBust(p + e.xyy) +
    e.yyx * sdFemaleBust(p + e.yyx) +
    e.yxy * sdFemaleBust(p + e.yxy) +
    e.xxx * sdFemaleBust(p + e.xxx)
  );
}

vec3 paletteColor(float t, int mode) {
  if (mode == 1) {
    // Iridescent Liquid Chrome
    return 0.55 + 0.45 * cos(6.28318 * (vec3(0.0, 0.33, 0.67) + t + uTime * 0.12));
  }
  if (mode == 2) {
    // Matrix Gold + Cyan
    return mix(vec3(0.10, 0.85, 0.98), vec3(1.0, 0.74, 0.22), 0.5 + 0.5 * sin(t * 6.0));
  }
  // Superposition Bioluminescent Sapphire / Emerald / Magenta
  vec3 c1 = vec3(0.08, 0.88, 1.0);
  vec3 c2 = vec3(0.18, 0.98, 0.74);
  vec3 c3 = vec3(0.95, 0.38, 0.78);
  return mix(mix(c1, c2, 0.5 + 0.5 * sin(t * 4.0)), c3, clamp(uPulse * 0.65 + uSpeaking * 0.25, 0.0, 0.85));
}

// Live 2.5D Depth-Displaced Holographic Portrait Shader (for uploaded flagship face)
vec3 renderAvatarHologram(vec2 p) {
  float hover = sin(uTime * 1.9) * 0.018;
  vec2 center = vec2(0.0, 0.135 + hover);
  float scale = 0.62 * uZoom * (1.0 + sin(uTime * 1.55) * 0.008 + uPulse * 0.026);
  vec2 lp = (p - center) / scale;
  float r2 = dot(lp, lp);
  if (r2 > 1.15) return vec3(0.0);

  // 3D hemispherical dome depth + camera orbit parallax
  float domeZ = sqrt(max(0.0, 1.0 - min(r2, 1.0)));
  vec2 viewShift = vec2(sin(uYaw) * 0.28 + uMouse.x * 0.10, -sin(uPitch) * 0.24 - uMouse.y * 0.08);
  vec2 fuv = lp * 0.5 + 0.5;

  // First pass luminance height estimate for true 3D relief parallax
  vec3 baseSample = texture(uAvatarTex, clamp(fuv, 0.002, 0.998)).rgb;
  float baseLum = dot(baseSample, vec3(0.299, 0.587, 0.114));
  float depth = domeZ * 0.65 + baseLum * 0.35;
  fuv -= viewShift * (depth * 0.16);

  // Subtle holographic horizontal micro-glitch on voice spikes
  float glitchBand = step(0.985, hash21(vec2(floor(fuv.y * 42.0), floor(uTime * 14.0))));
  fuv.x += (glitchBand * (hash21(vec2(uTime, fuv.y)) - 0.5)) * (0.018 + uPulse * 0.035);

  // Periodic natural eye blink (~every 4.4s, 0.15s close)
  float blinkCycle = mod(uTime, 4.4);
  float blink = smoothstep(0.0, 0.07, blinkCycle) * (1.0 - smoothstep(0.08, 0.16, blinkCycle));
  // Eye regions (symmetrical front portrait)
  float leftEyeDist  = length((fuv - vec2(0.405, 0.545)) * vec2(1.0, 2.2));
  float rightEyeDist = length((fuv - vec2(0.595, 0.545)) * vec2(1.0, 2.2));
  float eyeMask = smoothstep(0.085, 0.015, min(leftEyeDist, rightEyeDist));
  fuv.y = mix(fuv.y, 0.545, eyeMask * blink * 0.85);

  // Voice-reactive lip / jaw aperture wave
  vec2 mouthRel = (fuv - vec2(0.50, 0.365)) * vec2(1.0, 2.6);
  float mouthMask = smoothstep(0.11, 0.01, length(mouthRel));
  float talkWave = (uPulse * 0.016 + uBass * 0.014) * sin(uTime * 28.0 + fuv.x * 20.0);
  fuv.y += sign(fuv.y - 0.365) * mouthMask * abs(talkWave);

  if (fuv.x < 0.0 || fuv.x > 1.0 || fuv.y < 0.0 || fuv.y > 1.0) return vec3(0.0);

  // Chromatic RGB holographic dispersion
  float chroma = (0.0022 + uPulse * 0.0055 + (1.0 - domeZ) * 0.0045);
  float colR = texture(uAvatarTex, clamp(fuv + vec2(chroma, 0.0), 0.001, 0.999)).r;
  float colG = texture(uAvatarTex, clamp(fuv, 0.001, 0.999)).g;
  float colB = texture(uAvatarTex, clamp(fuv - vec2(chroma, 0.0), 0.001, 0.999)).b;
  vec3 img = vec3(colR, colG, colB);

  // Seamless black-void keying + feathered halo
  float lum = dot(img, vec3(0.299, 0.587, 0.114));
  float radialFade = smoothstep(1.04, 0.42, length(lp * vec2(1.02, 0.95)));
  float keyAlpha = smoothstep(0.025, 0.18, lum) * radialFade;

  // Holographic optical scanlines & sweeping refresh beam
  float scan = 0.86 + 0.14 * sin(fuv.y * 280.0 - uTime * 9.0);
  float sweep = exp(-pow(fract(fuv.y - uTime * 0.22) - 0.5, 2.0) * 160.0);
  float fresnel = pow(1.0 - domeZ, 2.2) * radialFade;

  vec3 col = img * scan * 1.18;
  // Shader preset grading
  if (uShaderMode == 1) {
    vec3 irid = paletteColor(lum * 1.6 + fresnel, 1);
    col = mix(col, col * irid * 1.55, 0.55);
  } else if (uShaderMode == 2) {
    float cell = step(0.45, fract(fuv.x * 52.0)) * step(0.35, fract(fuv.y * 52.0 + uTime * 0.6));
    col = mix(col, vec3(1.0, 0.72, 0.22) * lum * 1.65, 0.42) + vec3(0.12, 0.88, 1.0) * cell * lum * 0.28;
  }

  // Luminous iris energy flare + vocal lip resonance glow + rim glow
  vec3 irisTint = mix(vec3(0.25, 0.92, 1.0), vec3(0.95, 0.35, 0.85), uSpeaking * 0.6 + uThinking * 0.4);
  col += irisTint * eyeMask * (1.0 - blink) * (0.28 + uPulse * 0.45 + uThinking * 0.25);
  col += vec3(0.20, 0.98, 0.82) * mouthMask * uPulse * 0.55;
  col += paletteColor(fuv.y, uShaderMode) * (sweep * 0.38 + fresnel * (0.35 + uPulse * 0.35));

  return col * keyAlpha;
}

// Fallback Real-Time Raymarched 3D Sculpted Holographic Entity
vec3 renderSdfBust(vec2 p) {
  vec3 ro = vec3(0.0, 0.02, 2.45 / uZoom);
  vec3 rd = normalize(vec3(p.x, p.y - 0.11, -1.68));

  float yaw = -(uYaw * 0.75 + uMouse.x * 0.38 + sin(uTime * 0.55) * 0.14);
  float pitch = -(uPitch * 0.45 + uMouse.y * 0.18);
  ro.xz *= rot2(yaw); rd.xz *= rot2(yaw);
  ro.yz *= rot2(pitch); rd.yz *= rot2(pitch);

  float t = 0.0;
  bool hit = false;
  vec3 pos = vec3(0.0);
  for (int i = 0; i < 48; i++) {
    pos = ro + rd * t;
    float d = sdFemaleBust(pos - vec3(0.0, sin(uTime * 1.8) * 0.025, 0.0));
    if (d < 0.0025) { hit = true; break; }
    if (t > 4.5) break;
    t += d * 0.88;
  }
  if (!hit) return vec3(0.0);

  vec3 lp = pos - vec3(0.0, sin(uTime * 1.8) * 0.025, 0.0);
  vec3 n = calcNormal(lp);
  float fresnel = pow(1.0 - max(dot(n, -rd), 0.0), 2.35);
  float spec = pow(max(dot(reflect(-normalize(vec3(0.4, 0.7, 0.9)), n), -rd), 0.0), 18.0);

  // Flowing 3D neural circuit veins etched across the bust
  vec2 cg = abs(fract(vec2(lp.x * 11.5 + sin(lp.y * 5.0) * 0.22, lp.y * 11.5 - uTime * 0.35)) - 0.5);
  float traceLine = smoothstep(0.042, 0.010, min(cg.x, cg.y));
  float pulseNode = smoothstep(0.052, 0.014, length(cg)) * (0.5 + 0.5 * sin(uTime * 4.0 + lp.y * 12.0));
  float circuits = traceLine * 0.48 + pulseNode * 0.72;
  float scan = 0.78 + 0.22 * sin(lp.y * 140.0 - uTime * 8.0);

  // Glowing irises inside the sculpted eye sockets
  float eyeL = length(lp - vec3(-0.115, 0.11, 0.255));
  float eyeR = length(lp - vec3( 0.115, 0.11, 0.255));
  float blinkCycle = mod(uTime, 4.4);
  float blink = smoothstep(0.0, 0.07, blinkCycle) * (1.0 - smoothstep(0.08, 0.16, blinkCycle));
  float eyes = smoothstep(0.055, 0.012, min(eyeL, eyeR)) * (1.0 - blink);

  // Voice-reactive luminous lips
  float lips = smoothstep(0.085, 0.02, length((lp - vec3(0.0, -0.11, 0.29)) * vec3(1.0, 2.2, 1.5)));

  vec3 baseCol = paletteColor(lp.y * 0.8 + fresnel * 0.5, uShaderMode);
  vec3 col = baseCol * (0.16 + fresnel * 1.35 + circuits * 0.72) * scan;
  col += vec3(0.85, 0.97, 1.0) * spec * (uShaderMode == 1 ? 1.15 : 0.45);
  col += mix(vec3(0.35, 0.95, 1.0), vec3(0.95, 0.40, 0.90), 0.45) * eyes * (1.55 + uPulse * 0.9);
  col += vec3(0.22, 1.0, 0.84) * lips * (0.25 + uPulse * 1.1);
  return col;
}

void main() {
  vec2 p = (gl_FragCoord.xy - 0.5 * uRes) / min(uRes.x, uRes.y);

  // Deep obsidian holographic chamber gradient
  vec3 bg = mix(vec3(0.004, 0.014, 0.032), vec3(0.012, 0.045, 0.095), exp(-dot(p, p) * 1.8));
  vec3 col = bg;

  // Perspective Emitter Base + Volumetric Upward Holographic Beam
  vec2 padP = (p - vec2(0.0, -0.315)) * vec2(1.0, 5.6);
  float padR = length(padP);
  float rings = smoothstep(0.03, 0.0, abs(fract(padR * 4.5 - uTime * 0.6) - 0.5) - 0.42) * smoothstep(0.45, 0.05, padR);
  float emitterCore = exp(-padR * padR * 22.0) * (1.35 + uPulse * 0.65);

  float beamY = clamp((p.y + 0.315) / 0.84, 0.0, 1.0);
  float coneHalfW = mix(0.08, 0.58 + uPulse * 0.04, beamY);
  float inCone = smoothstep(coneHalfW, coneHalfW * 0.25, abs(p.x)) * step(-0.315, p.y) * smoothstep(0.58, -0.26, p.y);
  float rays = 0.55 + 0.45 * sin((p.x / max(coneHalfW, 0.05)) * 18.0 + sin(uTime * 1.1) * 1.5);
  vec3 beamCol = paletteColor(beamY * 0.6, uShaderMode);

  col += beamCol * (inCone * (0.14 + rays * 0.09) * (1.0 - beamY * 0.68) * (1.0 + uPulse * 0.45));
  col += beamCol * rings * 0.72;
  col += mix(beamCol, vec3(0.92, 0.99, 1.0), 0.65) * emitterCore;

  // Central Live Holographic Face / Sculpted Entity
  if (uShowEntity == 1 && uShaderMode != 3) {
    if (uHasAvatar == 1) {
      col += renderAvatarHologram(p);
    } else {
      col += renderSdfBust(p);
    }
  }

  fragColor = vec4(col, 1.0);
}
`;

// Pass 2: GPU 3D-10D Polytope Lines + Mobius Manifold + Quantum Particles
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
void main() {
  fragColor = vCol;
}`;

const FS_POINT = `#version 300 es
precision highp float;
in vec4 vCol;
out vec4 fragColor;
void main() {
  vec2 d = gl_PointCoord - 0.5;
  float r = length(d);
  if (r > 0.5) discard;
  float glow = exp(-r * r * 14.0);
  fragColor = vec4(vCol.rgb * (0.8 + glow * 0.9), vCol.a * glow);
}`;

// Pass 3: Optical Bloom + Anamorphic Sci-Fi Flare + ACES Filmic Tone Mapping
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
  vec3 base = texture(uSceneTex, vUv).rgb;
  vec3 col = base;
  if (uEnableBloom == 1) {
    vec3 bloom = vec3(0.0);
    // Multi-radius radial glow
    const vec2 OFF[8] = vec2[](
      vec2(1.0, 0.0), vec2(-1.0, 0.0), vec2(0.0, 1.0), vec2(0.0, -1.0),
      vec2(0.707, 0.707), vec2(-0.707, 0.707), vec2(0.707, -0.707), vec2(-0.707, -0.707)
    );
    for (int i = 0; i < 8; i++) {
      vec3 s1 = texture(uSceneTex, vUv + OFF[i] * uTexel * 3.5).rgb;
      vec3 s2 = texture(uSceneTex, vUv + OFF[i] * uTexel * 9.0).rgb;
      bloom += max(s1 - 0.58, 0.0) * 0.082 + max(s2 - 0.52, 0.0) * 0.058;
    }
    // Anamorphic horizontal optical streak
    vec3 streak = vec3(0.0);
    for (int k = -4; k <= 4; k++) {
      float fk = float(k);
      vec3 sk = texture(uSceneTex, vUv + vec2(fk * uTexel.x * 7.5, 0.0)).rgb;
      streak += max(sk - 0.58, 0.0) * (0.045 / (1.0 + abs(fk) * 0.35));
    }
    col += bloom * (0.68 + uPulse * 0.30) + streak * vec3(0.45, 0.85, 1.10);
  }
  // Subtle cinematic vignette + ACES tone map
  vec2 vc = vUv * 2.0 - 1.0;
  col *= 1.0 - dot(vc, vc) * 0.14;
  col = acesFilm(col * 1.12);
  fragColor = vec4(col, 1.0);
}
`;

// ============================================================================
// WEBGL2 PIPELINE SETUP
// ============================================================================
function compileShader(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    console.error("GLSL error:", gl.getShaderInfoLog(s));
  }
  return s;
}
function linkProgram(vsSrc, fsSrc) {
  const p = gl.createProgram();
  gl.attachShader(p, compileShader(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(p, compileShader(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
    console.error("Program link error:", gl.getProgramInfoLog(p));
  }
  return p;
}

let progHolo, progLine, progPoint, progBloom;
let emptyVao, geoVao, geoBuf, fbo, fboTex, avatarTex;
let fboW = 1, fboH = 1;

// Max geometry buffer: up to 10D*2 edges (10240 lines = 20480 verts) + Mobius (~3000 verts) + 1400 points
const MAX_VERTS = 28000;
const FLOATS_PER_VERT = 8; // x, y, z, r, g, b, a, size
const lineData = new Float32Array(MAX_VERTS * FLOATS_PER_VERT);
const ptData = new Float32Array(2500 * FLOATS_PER_VERT);

// Floating quantum motes
const MOTE_COUNT = 220;
const motes = Array.from({ length: MOTE_COUNT }, (_, i) => ({
  angle: Math.random() * Math.PI * 2,
  rad: 0.18 + Math.random() * 0.72,
  y: -0.40 + Math.random() * 0.90,
  spd: 0.08 + Math.random() * 0.24,
  sz: 2.0 + Math.random() * 4.5,
  seed: i * 1.37
}));

function initGL() {
  if (!gl) {
    document.getElementById("geoStats").textContent = "WebGL2 unavailable in this browser";
    return false;
  }
  progHolo  = linkProgram(VS_QUAD, FS_HOLO);
  progLine  = linkProgram(VS_GEO,  FS_LINE);
  progPoint = linkProgram(VS_GEO,  FS_POINT);
  progBloom = linkProgram(VS_QUAD, FS_BLOOM);

  emptyVao = gl.createVertexArray();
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

  // Placeholder 1x1 black avatar texture
  avatarTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, avatarTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  fbo = gl.createFramebuffer();
  fboTex = gl.createTexture();
  resizeGL();
  return true;
}

function resizeGL() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(2, Math.floor(canvas.clientWidth * dpr));
  const h = Math.max(2, Math.floor(canvas.clientHeight * dpr));
  if (canvas.width === w && canvas.height === h && fboW === w && fboH === h) return;
  canvas.width = w;
  canvas.height = h;
  fboW = w;
  fboH = h;
  if (!gl || !fbo) return;
  gl.bindTexture(gl.TEXTURE_2D, fboTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, fboTex, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
}
window.addEventListener("resize", resizeGL);

function loadSavedAvatar() {
  const img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = () => {
    if (!gl) return;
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
  img.onerror = () => { hasAvatar = false; updateHud(); };
  img.src = "/api/entity/avatar?ts=" + Date.now();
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
      addMsg("ai", "[HOLOGRAM CORE UPDATED]: HD Face locked into WebGL2 2.5D depth-parallax shader.");
    }
  };
  reader.readAsDataURL(file);
}

// Project N-D Hypercube into NDC coordinates & push to GPU line/point arrays
function pushPolytopeToBuffers(lineCursor, ptCursor, tPhase, scale, yaw, pitch, aspect, isTwin, ms) {
  const n = dim;
  const perspD = 2.45 + (n - 3) * 0.27;
  const cosA = new Float32Array(n), sinA = new Float32Array(n);
  for (let a = 0; a < n - 1; a++) {
    const ang = tPhase * (0.56 + a * 0.14);
    cosA[a] = Math.cos(ang);
    sinA[a] = Math.sin(ang);
  }
  const cCross = Math.cos(tPhase * 0.39), sCross = Math.sin(tPhase * 0.39);
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const yCenter = 0.16;

  for (let i = 0; i < vertCount; i++) {
    const base = i * n;
    for (let k = 0; k < n; k++) workP[k] = vertsFlat[base + k];
    for (let a = 0; a < n - 1; a++) {
      const ca = cosA[a], sa = sinA[a];
      const pa = workP[a], pb = workP[a + 1];
      workP[a] = pa * ca - pb * sa;
      workP[a + 1] = pa * sa + pb * ca;
    }
    if (n >= 4) {
      const p0 = workP[0], pL = workP[n - 1];
      workP[0] = p0 * cCross - pL * sCross;
      workP[n - 1] = p0 * sCross + pL * cCross;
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

  const baseAlpha = dim >= 10 ? 0.11 : (dim === 9 ? 0.17 : (dim >= 7 ? 0.28 : 0.50));
  const aVal = (isTwin ? baseAlpha * 0.55 : baseAlpha) * (showEntity && shaderMode !== 3 ? 0.72 : 1.15);

  // 3 spectral edge color bands
  let c0, c1, c2;
  if (shaderMode === 1) {
    const h = ms * 0.0012;
    c0 = [0.55 + 0.45 * Math.cos(h), 0.55 + 0.45 * Math.cos(h + 2.1), 0.55 + 0.45 * Math.cos(h + 4.2)];
    c1 = [0.55 + 0.45 * Math.cos(h + 1.8), 0.55 + 0.45 * Math.cos(h + 3.9), 0.55 + 0.45 * Math.cos(h + 6.0)];
    c2 = [0.95, 0.45, 0.88];
  } else if (shaderMode === 2) {
    c0 = [0.15, 0.88, 1.0]; c1 = [1.0, 0.72, 0.22]; c2 = [0.22, 0.96, 0.72];
  } else if (isTwin) {
    c0 = [0.95, 0.36, 0.74]; c1 = [0.66, 0.48, 1.0]; c2 = [0.18, 0.82, 1.0];
  } else {
    c0 = [0.14, 0.88, 1.0]; c1 = [0.18, 0.96, 0.68]; c2 = [0.48, 0.54, 1.0];
  }
  const cols = [c0, c1, c2];

  for (let e = 0; e < edgeCount; e++) {
    if (lineCursor + 2 > MAX_VERTS) break;
    const iA = edgeIndices[e * 2] * 3;
    const iB = edgeIndices[e * 2 + 1] * 3;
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
  const pCol = isTwin ? [0.98, 0.46, 0.82] : (isSpeaking ? [0.98, 0.44, 0.76] : [0.35, 0.98, 0.85]);
  for (let i = 0; i < vertCount; i += pStep) {
    if (ptCursor >= 2490) break;
    const idx = i * 3;
    const o = ptCursor * FLOATS_PER_VERT;
    const sz = Math.max(2.2, (projBuf[idx + 2] + 1.5) * (dim >= 9 ? 1.8 : 3.2) + speakingPulse * 2.4);
    ptData[o] = projBuf[idx]; ptData[o + 1] = projBuf[idx + 1]; ptData[o + 2] = projBuf[idx + 2];
    ptData[o + 3] = pCol[0]; ptData[o + 4] = pCol[1]; ptData[o + 5] = pCol[2];
    ptData[o + 6] = isTwin ? 0.55 : 0.85; ptData[o + 7] = sz;
    ptCursor++;
  }
  return [lineCursor, ptCursor];
}

// Push Twisted Parametric 3D Mobius Manifold onto GPU line buffer
function pushMobiusToBuffer(lineCursor, ms, scale, yaw, pitch, aspect) {
  const U = 84, V = 5;
  const t = ms * 0.00075;
  const majR = 0.94 + speakingPulse * 0.06;
  const halfW = 0.21 + speakingPulse * 0.03;
  const cy = Math.cos(yaw + t * 0.45), sy = Math.sin(yaw + t * 0.45);
  const cp = Math.cos(pitch + 0.42 + Math.sin(t * 0.65) * 0.18);
  const sp = Math.sin(pitch + 0.42 + Math.sin(t * 0.65) * 0.18);
  const yCenter = 0.16;

  function evalPt(u, v) {
    const twist = u * 0.5 + t * 0.85;
    const wave = Math.sin(u * 4.0 - ms * 0.005) * speakingPulse * 0.055;
    const rr = majR + (v + wave) * Math.cos(twist);
    const x = rr * Math.cos(u), y = (v + wave) * Math.sin(twist), z = rr * Math.sin(u);
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy;
    const y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    const zf = 3.2 / (3.2 - z2);
    return [(x1 * scale * zf) / aspect, yCenter + y2 * scale * zf, z2];
  }

  for (let vi = 0; vi < V; vi++) {
    const v = ((vi / (V - 1)) * 2.0 - 1.0) * halfW;
    const isRim = (vi === 0 || vi === V - 1);
    const rC = shaderMode === 1 ? (0.6 + 0.4 * Math.cos(t + vi)) : (isRim ? 0.22 : 0.88);
    const gC = shaderMode === 2 ? 0.78 : (isRim ? 0.94 : 0.42);
    const bC = shaderMode === 2 ? 0.28 : (isRim ? 1.0 : 0.86);
    const al = isRim ? 0.62 : 0.24;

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

function pushMotesToBuffer(ptCursor, ms, aspect) {
  for (let i = 0; i < MOTE_COUNT; i++) {
    if (ptCursor >= 2490) break;
    const m = motes[i];
    const t = ms * 0.001;
    const yy = -0.60 + ((m.y + 0.5 + t * m.spd * 0.35) % 1.38);
    const coneW = (0.14 + Math.max(0, yy + 0.78) * 0.46) * m.rad;
    const ang = m.angle + t * m.spd * 0.7;
    const xx = (Math.cos(ang) * coneW) / aspect;
    const o = ptCursor * FLOATS_PER_VERT;
    const isPink = (i % 4 === 0);
    ptData[o] = xx; ptData[o + 1] = yy; ptData[o + 2] = 0.0;
    ptData[o + 3] = isPink ? 0.96 : 0.25;
    ptData[o + 4] = isPink ? 0.42 : 0.94;
    ptData[o + 5] = isPink ? 0.85 : 1.0;
    ptData[o + 6] = (0.35 + 0.45 * Math.sin(t * 2.5 + m.seed)) * (1.0 - Math.max(0, yy) * 0.45);
    ptData[o + 7] = m.sz + speakingPulse * 2.0;
    ptCursor++;
  }
  return ptCursor;
}

// ============================================================================
// MAIN 60 FPS GPU RENDER LOOP
// ============================================================================
function renderFrame(ms) {
  fpsFrames++;
  if (ms - fpsLast >= 600) {
    liveFps = Math.round((fpsFrames * 1000) / (ms - fpsLast));
    fpsFrames = 0;
    fpsLast = ms;
    updateHud();
  }

  if (isSpeaking && analyser && freqData) {
    analyser.getByteFrequencyData(freqData);
    let b = 0, m = 0, hi = 0;
    for (let i = 0; i < 10; i++) b += freqData[i];
    for (let i = 10; i < 32; i++) m += freqData[i];
    for (let i = 32; i < freqData.length; i++) hi += freqData[i];
    voiceBass = (b / 10) / 140.0;
    voiceMid  = (m / 22) / 110.0;
    voiceHigh = (hi / Math.max(1, freqData.length - 32)) / 90.0;
    const energy = voiceBass * 0.45 + voiceMid * 0.45 + voiceHigh * 0.25;
    speakingPulse = Math.max(speakingPulse * 0.84, Math.min(2.0, energy));
  } else {
    speakingPulse *= 0.91;
    voiceBass *= 0.88;
    voiceMid *= 0.88;
    voiceHigh *= 0.88;
  }

  if (!gl) { requestAnimationFrame(renderFrame); return; }
  resizeGL();

  const w = canvas.width, h = canvas.height;
  const aspect = w / Math.max(1, h);
  const tSec = ms * 0.001;

  // --- PASS 1: Render Volumetric Emitter + Holographic Face into Offscreen FBO ---
  gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
  gl.viewport(0, 0, w, h);
  gl.disable(gl.BLEND);
  gl.useProgram(progHolo);
  gl.uniform2f(gl.getUniformLocation(progHolo, "uRes"), w, h);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uTime"), tSec);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uPulse"), speakingPulse);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uBass"), voiceBass);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uHigh"), voiceHigh);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uThinking"), isThinking ? 1.0 : 0.0);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uSpeaking"), isSpeaking ? 1.0 : 0.0);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uYaw"), camYaw);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uPitch"), camPitch);
  gl.uniform1f(gl.getUniformLocation(progHolo, "uZoom"), zoomScale);
  gl.uniform2f(gl.getUniformLocation(progHolo, "uMouse"), normMouseX, normMouseY);
  gl.uniform1i(gl.getUniformLocation(progHolo, "uShaderMode"), shaderMode);
  gl.uniform1i(gl.getUniformLocation(progHolo, "uShowEntity"), showEntity ? 1 : 0);
  gl.uniform1i(gl.getUniformLocation(progHolo, "uHasAvatar"), hasAvatar ? 1 : 0);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, avatarTex);
  gl.uniform1i(gl.getUniformLocation(progHolo, "uAvatarTex"), 0);

  gl.bindVertexArray(emptyVao);
  gl.drawArrays(gl.TRIANGLES, 0, 6);

  // --- PASS 2: Additive GPU 3D-10D Polytope Superposition + Mobius + Quantum Motes ---
  const speed = isThinking ? 0.0011 : (isSpeaking ? 0.0009 : 0.00055);
  const tPhase = ms * speed;
  const liveYaw = camYaw + tPhase * 0.24;
  const baseScale = 0.56 * zoomScale * (1.0 + speakingPulse * 0.06);

  let lineCursor = 0, ptCursor = 0;
  [lineCursor, ptCursor] = pushPolytopeToBuffers(lineCursor, ptCursor, tPhase, baseScale, liveYaw, camPitch, aspect, false, ms);
  if (showSuperpos) {
    const shift = Math.PI * 0.36 + speakingPulse * 0.35;
    const twinScale = baseScale * (0.76 + Math.sin(tSec * 1.7) * 0.05 + speakingPulse * 0.06);
    [lineCursor, ptCursor] = pushPolytopeToBuffers(lineCursor, ptCursor, -tPhase * 0.82 + shift, twinScale, -liveYaw * 0.72, camPitch + 0.20, aspect, true, ms);
  }
  if (showMobius) {
    lineCursor = pushMobiusToBuffer(lineCursor, ms, baseScale * 1.06, liveYaw, camPitch, aspect);
  }
  ptCursor = pushMotesToBuffer(ptCursor, ms, aspect);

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

  // --- PASS 3: Optical Bloom + Anamorphic Streak + ACES Filmic Tone Mapping to Screen ---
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
  b.className = "dim-btn";
  b.dataset.d = d;
  b.textContent = d + "D";
  b.onclick = () => buildHypercube(d);
  dimControls.appendChild(b);
});

const SHADERS = [
  { id: 0, label: "SUPERPOSITION" },
  { id: 1, label: "LIQUID CHROME" },
  { id: 2, label: "MATRIX FACE" },
  { id: 3, label: "PURE POLYTOPE" }
];
const shaderControls = document.getElementById("shaderControls");
SHADERS.forEach(sh => {
  const b = document.createElement("button");
  b.className = "mode-btn" + (sh.id === shaderMode ? " active" : "");
  b.dataset.sh = sh.id;
  b.textContent = sh.label;
  b.onclick = () => {
    shaderMode = sh.id;
    document.getElementById("shaderTag").textContent = "[" + sh.label + "]";
    document.querySelectorAll("#shaderControls .mode-btn").forEach(btn => btn.classList.toggle("active", Number(btn.dataset.sh) === sh.id));
    if (sh.id === 3) { showEntity = false; } else { showEntity = true; }
    syncToggleBtns();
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
  setBtn("togEntity", "FACE CORE", showEntity);
  setBtn("togBloom", "GPU BLOOM", showBloom);
  updateHud();
}

document.getElementById("togMobius").onclick = () => { showMobius = !showMobius; syncToggleBtns(); };
document.getElementById("togSuperpos").onclick = () => { showSuperpos = !showSuperpos; syncToggleBtns(); };
document.getElementById("togEntity").onclick = () => { showEntity = !showEntity; syncToggleBtns(); };
document.getElementById("togBloom").onclick = () => { showBloom = !showBloom; syncToggleBtns(); };
document.getElementById("togCleanHud").onclick = () => { stageWrap.classList.toggle("clean-hud"); };
window.addEventListener("keydown", e => { if (e.key.toLowerCase() === "h" && document.activeElement.tagName !== "INPUT") stageWrap.classList.toggle("clean-hud"); });
document.getElementById("togCleanHud").onclick = () => { stageWrap.classList.toggle("clean-hud"); };
window.addEventListener("keydown", e => { if (e.key.toLowerCase() === "h" && document.activeElement.tagName !== "INPUT") stageWrap.classList.toggle("clean-hud"); });
document.getElementById("togCleanHud").onclick = () => { stageWrap.classList.toggle("clean-hud"); };
window.addEventListener("keydown", e => { if (e.key.toLowerCase() === "h" && document.activeElement.tagName !== "INPUT") stageWrap.classList.toggle("clean-hud"); });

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
  rec.onresult = e => {
    document.getElementById("msgInput").value = e.results[0][0].transcript;
    sendChat();
  };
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
    " | <b>v4.1 WebGL2</b> | <b>Profile:</b> " + (j.profile_fields || 0) +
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
  speakingPulse = 0.9;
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
    ? "Hey Thomas, version four WebGL hologram core is live on your GPU. Depth parallax, optical bloom, and ten-D superposition are locked in."
    : "Hey Thomas, welcome to version four. My WebGL holographic face, optical bloom, and ten-dimensional Mobius core are live and locked to your voice.";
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
refreshStatus();
requestAnimationFrame(renderFrame);
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")


if __name__ == "__main__":
    init_db()
    print("[+] M.O.N.D.A.Y. v4.1 (WebGL2 GPU Hologram Superposition) starting on http://127.0.0.1:8008")
    app.run(host="127.0.0.1", port=8008, debug=False)