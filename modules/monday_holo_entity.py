import asyncio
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
    # If Thomas states his birthday/DOB directly in chat, persist it automatically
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
        "and keep replies concise (2 to 4 spoken sentences) with zero markdown bullets, zero asterisks, and zero robotic disclaimers like "
        "'not publicly available' or 'I am not a personal assistant'. "
        "STRICT FACT RULE: Use ONLY the Tethered User Profile and Live SovereignCore Telemetry below. Never invent video counts, queue counts, "
        "dates of birth, or revenue projections. If date_of_birth says 'Not set yet', casually ask Thomas to tell you his exact birthday so you can lock it into memory."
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
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#030d1c"/><circle cx="32" cy="32" r="20" fill="none" stroke="#38bdf8" stroke-width="4"/><circle cx="32" cy="32" r="6" fill="#34d399"/></svg>'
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
            "version": "2.2",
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
<title>M.O.N.D.A.Y. v2.2 // Tethered Neural Core</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at 50% 35%, #07192f 0%, #02060d 75%);
    color: #e2f1ff;
    font-family: Consolas, 'Segoe UI', monospace;
    height: 100vh;
    overflow: hidden;
    display: grid;
    grid-template-columns: 1.3fr 1fr;
  }
  .stage {
    position: relative;
    display: flex;
    flex-direction: column;
    border-right: 1px solid rgba(56, 189, 248, 0.25);
  }
  .hud-top {
    position: absolute;
    top: 14px;
    left: 16px;
    right: 16px;
    z-index: 5;
    display: flex;
    justify-content: space-between;
    align-items: center;
    pointer-events: none;
  }
  .badge {
    background: rgba(6, 20, 38, 0.82);
    border: 1px solid rgba(56, 189, 248, 0.45);
    padding: 8px 12px;
    border-radius: 8px;
    font-size: 12px;
    letter-spacing: 1px;
    pointer-events: auto;
  }
  .dims {
    position: absolute;
    bottom: 16px;
    left: 16px;
    right: 16px;
    z-index: 5;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    justify-content: center;
  }
  .dim-btn {
    background: rgba(6, 20, 38, 0.85);
    color: #7dd3fc;
    border: 1px solid rgba(56, 189, 248, 0.45);
    padding: 8px 14px;
    border-radius: 6px;
    cursor: pointer;
    font-family: inherit;
    font-weight: bold;
  }
  .dim-btn.active {
    background: #0284c7;
    color: #fff;
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.8);
  }
  canvas { width: 100%; height: 100%; display: block; }
  .panel {
    display: flex;
    flex-direction: column;
    height: 100vh;
    background: rgba(3, 10, 20, 0.94);
    padding: 14px;
    gap: 8px;
  }
  .status-bar {
    font-size: 12px;
    color: #93c5fd;
    background: #081526;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 9px 11px;
    line-height: 1.5;
  }
  .chat-log {
    flex: 1;
    overflow-y: auto;
    border: 1px solid #1e3a5f;
    border-radius: 8px;
    padding: 12px;
    background: #040b16;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .msg { padding: 10px 12px; border-radius: 8px; font-size: 13px; line-height: 1.5; white-space: pre-wrap; }
  .msg.user { background: #0c2a46; border: 1px solid #0284c7; align-self: flex-end; max-width: 88%; }
  .msg.ai { background: #071929; border: 1px solid #10b981; align-self: flex-start; max-width: 92%; }
  .msg.thinking { background: #091d36; border: 1px dashed #38bdf8; color: #7dd3fc; align-self: flex-start; }
  .msg.err { background: #2c0b0e; border: 1px solid #ef4444; color: #fca5a5; }
  .controls { display: flex; gap: 7px; align-items: center; flex-wrap: wrap; }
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
    font-size: 12px;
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
    font-size: 12px;
  }
</style>
</head>
<body>
  <div class="stage">
    <div class="hud-top">
      <div class="badge">M.O.N.D.A.Y. v2.2 // LIVE <span id="dimLabel">4D</span> POLYTOPE CORE</div>
      <div class="badge" id="geoStats">Vertices: 16 | Edges: 32</div>
    </div>
    <canvas id="holo"></canvas>
    <div class="dims" id="dimControls"></div>
  </div>

  <div class="panel">
    <div class="status-bar" id="statusBar">Connecting to local Ollama, Profile & Neural Voice...</div>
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
      <label style="font-size:12px;display:flex;align-items:center;gap:5px;">
        <input type="checkbox" id="voiceOut" checked /> Neural Voice
      </label>
      <label style="font-size:12px;display:flex;align-items:center;gap:5px;">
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
      <input type="text" id="profKey" placeholder="Profile field (e.g. date_of_birth)" style="max-width:170px;" />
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
let dim = 4;
let vertices = [];
let edges = [];
let speakingPulse = 0;
let isThinking = false;
let isSpeaking = false;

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
  canvas.width = canvas.clientWidth * window.devicePixelRatio;
  canvas.height = canvas.clientHeight * window.devicePixelRatio;
}
window.addEventListener("resize", resize);
resize();

function buildHypercube(n) {
  dim = n;
  const count = 1 << n;
  const invNorm = 1 / Math.sqrt(n);
  vertices = [];
  edges = [];
  for (let i = 0; i < count; i++) {
    const v = [];
    for (let b = 0; b < n; b++) v.push(((i >> b) & 1 ? 1 : -1) * invNorm);
    vertices.push(v);
    for (let b = 0; b < n; b++) {
      if ((i & (1 << b)) === 0) edges.push([i, i | (1 << b)]);
    }
  }
  document.getElementById("dimLabel").textContent = n + "D";
  document.getElementById("geoStats").textContent = "Vertices: " + vertices.length + " | Edges: " + edges.length;
  document.querySelectorAll(".dim-btn").forEach(btn => btn.classList.toggle("active", Number(btn.dataset.d) === n));
}

const dimControls = document.getElementById("dimControls");
[3, 4, 5, 6, 7, 8].forEach(d => {
  const b = document.createElement("button");
  b.className = "dim-btn";
  b.dataset.d = d;
  b.textContent = d + "D";
  b.onclick = () => buildHypercube(d);
  dimControls.appendChild(b);
});
buildHypercube(4);

function render(ms) {
  let voiceEnergy = 0;
  if (isSpeaking && analyser && freqData) {
    analyser.getByteFrequencyData(freqData);
    let sum = 0;
    for (let i = 0; i < freqData.length; i++) sum += freqData[i];
    voiceEnergy = (sum / freqData.length) / 95.0;
    speakingPulse = Math.max(speakingPulse * 0.88, Math.min(1.8, voiceEnergy));
  } else {
    speakingPulse *= 0.92;
  }

  const speed = isThinking ? 0.0014 : (isSpeaking ? 0.0011 : 0.0007);
  const t = ms * speed;
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const cx = w / 2;
  const cy = h / 2;
  const baseRadius = Math.min(w, h) * (0.28 + speakingPulse * 0.055 + (isThinking ? Math.sin(ms * 0.008) * 0.012 : 0));

  ctx.save();
  ctx.strokeStyle = isSpeaking
    ? "rgba(244, 114, 182, 0.42)"
    : (isThinking ? "rgba(52, 211, 153, 0.35)" : "rgba(56, 189, 248, 0.22)");
  ctx.lineWidth = isSpeaking ? 2.2 : 1.5;
  for (let r = 1; r <= 3; r++) {
    ctx.beginPath();
    ctx.arc(cx, cy, baseRadius * (0.65 + r * 0.28 + speakingPulse * 0.04), 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.restore();

  const projected = new Array(vertices.length);
  for (let i = 0; i < vertices.length; i++) {
    const p = vertices[i].slice();
    for (let a = 0; a < dim - 1; a++) {
      const b = (a + 1) % dim;
      const angle = t * (0.65 + a * 0.17);
      const ca = Math.cos(angle), sa = Math.sin(angle);
      const pa = p[a], pb = p[b];
      p[a] = pa * ca - pb * sa;
      p[b] = pa * sa + pb * ca;
    }
    if (dim >= 4) {
      const angle2 = t * 0.43;
      const c2 = Math.cos(angle2), s2 = Math.sin(angle2);
      const p0 = p[0], pLast = p[dim - 1];
      p[0] = p0 * c2 - pLast * s2;
      p[dim - 1] = p0 * s2 + pLast * c2;
    }
    for (let d = dim - 1; d >= 3; d--) {
      const factor = 2.6 / (2.6 - p[d]);
      for (let k = 0; k < d; k++) p[k] *= factor;
    }
    const zFactor = 3.0 / (3.0 - p[2]);
    projected[i] = [cx + p[0] * baseRadius * zFactor, cy + p[1] * baseRadius * zFactor, p[2]];
  }

  ctx.lineWidth = dim >= 7 ? 0.85 : 1.5;
  ctx.strokeStyle = isSpeaking
    ? "rgba(56, 224, 248, 0.85)"
    : (isThinking ? "rgba(52, 211, 153, 0.55)" : (dim >= 7 ? "rgba(56, 189, 248, 0.28)" : "rgba(56, 189, 248, 0.62)"));
  ctx.beginPath();
  for (let i = 0; i < edges.length; i++) {
    const a = projected[edges[i][0]], b = projected[edges[i][1]];
    ctx.moveTo(a[0], a[1]);
    ctx.lineTo(b[0], b[1]);
  }
  ctx.stroke();

  ctx.fillStyle = isSpeaking ? "#f472b6" : (isThinking ? "#38bdf8" : "#34d399");
  for (let i = 0; i < projected.length; i++) {
    const pt = projected[i];
    const sz = Math.max(1.5, (pt[2] + 1.5) * (isSpeaking ? 1.8 : 1.4));
    ctx.fillRect(pt[0] - sz / 2, pt[1] - sz / 2, sz, sz);
  }
  requestAnimationFrame(render);
}
requestAnimationFrame(render);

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
  rec.onstart = () => { speakingPulse = 1.0; document.getElementById("micBtn").textContent = "LISTENING..."; };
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
    " | <b>Profile:</b> " + (j.profile_fields || 0) +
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
  speakingPulse = 0.7;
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
    ? "Hey Thomas, I'm online and tethered directly to your SovereignCore profile. Everything's grounded and ready."
    : "Hey Thomas, I'm online and tethered right into SovereignCore. All live telemetry is locked in—what's our next move?";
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
    print("[+] M.O.N.D.A.Y. v2.2 Tethered Neural Core starting on http://127.0.0.1:8008")
    app.run(host="127.0.0.1", port=8008, debug=False)