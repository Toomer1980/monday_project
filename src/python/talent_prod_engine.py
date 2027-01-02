from __future__ import annotations

import argparse
import csv
import datetime
import email.message
import hashlib
import html
import json
import mimetypes
import os
import shutil
import smtplib
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "talent_config.json"
TELEMETRY_PATH = ROOT / "08_LOGS_TELEMETRY" / "TalentLaunch_Telemetry.json"
LEARNING_PATH = ROOT / "08_LOGS_TELEMETRY" / "learning_memory.json"
TRACKER_CSV = ROOT / "08_LOGS_TELEMETRY" / "Agency_Submission_Tracker.csv"

AI_HINTS = ("watermarked_img", "gemini", "midjourney", "dalle", "ai_", "lookbook", "generated", "imagen")
VALID_IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
VALID_MEDIA_EXTS = {".mp4", ".mov", ".mkv", ".wav", ".mp3", ".m4a", ".webm"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_learning_memory() -> dict:
    if LEARNING_PATH.exists():
        try:
            return json.loads(LEARNING_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "total_runs": 0,
        "remediations_applied": [],
        "error_signatures_seen": {},
        "transcription_benchmarks": [],
        "ai_coaching_history": [],
        "readiness_trajectory": [],
        "dispatched_hashes": {},
    }


def save_learning_memory(mem: dict) -> None:
    LEARNING_PATH.write_text(json.dumps(mem, indent=2), encoding="utf-8")


def check_blackout_windows(cfg: dict) -> dict:
    today = datetime.date.today()
    warnings = []
    in_blackout = False
    for bw in cfg.get("blackout_windows", []):
        start = datetime.date.fromisoformat(bw["start"])
        end = datetime.date.fromisoformat(bw["end"])
        if start <= today <= end:
            in_blackout = True
            warnings.append(f"ACTIVE BLACKOUT ({start} to {end}): {bw['reason']}")
        elif 0 < (start - today).days <= 25:
            warnings.append(
                f"BLACKOUT APPROACHING in {(start - today).days} days ({start} to {end}): "
                "Finish Central Casting 14-day EMP Trust I-9 before Jan 5 or defer until mid-March."
            )
    return {"today": today.isoformat(), "in_blackout": in_blackout, "warnings": warnings}


def detect_ollama_model(cfg: dict) -> tuple[str | None, str]:
    ocfg = cfg.get("ollama", {})
    if not ocfg.get("enabled", True):
        return None, "disabled_in_config"
    endpoint = ocfg.get("endpoint", "http://127.0.0.1:11434").rstrip("/")
    try:
        req = urllib.request.Request(f"{endpoint}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        installed = [m.get("name", "") for m in data.get("models", [])]
        for pref in ocfg.get("preferred_models", []):
            if pref in installed:
                return pref, "online"
        if installed:
            return installed[0], "online_fallback_model"
        return None, "online_no_models"
    except Exception as exc:
        return None, f"offline ({exc.__class__.__name__})"


def query_ollama(cfg: dict, model: str, prompt: str) -> str | None:
    endpoint = cfg.get("ollama", {}).get("endpoint", "http://127.0.0.1:11434").rstrip("/")
    timeout = int(cfg.get("ollama", {}).get("timeout_seconds", 35))
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.35, "num_predict": 260}
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{endpoint}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        return (out.get("response") or "").strip()
    except Exception:
        return None


def audit_images(folder: Path, label: str, enforce_real_camera: bool) -> dict:
    report = {"folder": str(folder), "label": label, "files": [], "passed": False, "blockers": []}
    if not folder.exists():
        report["blockers"].append(f"Missing folder: {folder}")
        return report

    pil_bundle = None
    try:
        from PIL import Image, ExifTags  # type: ignore
        pil_bundle = (Image, ExifTags)
    except Exception:
        pass

    candidates = sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VALID_IMAGE_EXTS])
    if not candidates:
        report["blockers"].append(f"No JPG/PNG files in {folder.name}.")
        return report

    for p in candidates:
        lower = p.name.lower()
        item = {
            "name": p.name,
            "path": str(p),
            "size_kb": round(p.stat().st_size / 1024.0, 2),
            "sha256": sha256_file(p),
            "width": None,
            "height": None,
            "camera_make": None,
            "camera_model": None,
            "ai_flag": any(h in lower for h in AI_HINTS),
            "issues": [],
        }
        if pil_bundle:
            Image, ExifTags = pil_bundle
            try:
                with Image.open(p) as im:
                    item["width"], item["height"] = im.size
                    if min(im.size) < 1000:
                        item["issues"].append(f"Resolution {im.size[0]}x{im.size[1]} below 1000px short-edge target.")
                    exif = im.getexif()
                    if exif:
                        tag_map = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
                        item["camera_make"] = str(tag_map.get("Make", "")).strip() or None
                        item["camera_model"] = str(tag_map.get("Model", "")).strip() or None
                        sw = str(tag_map.get("Software", "")).lower()
                        if any(k in sw for k in ("midjourney", "dall-e", "stable diffusion", "imagen", "gemini")):
                            item["ai_flag"] = True
            except Exception as exc:
                item["issues"].append(f"PIL inspection warning: {exc}")

        if enforce_real_camera and item["ai_flag"]:
            item["issues"].append("COMPLIANCE BLOCK: AI lookbook image cannot be dispatched as a live agency headshot.")
        if enforce_real_camera and pil_bundle and not item["camera_make"]:
            item["issues"].append("ADVISORY: No camera EXIF Make/Model found—confirm authentic live photographer export.")

        report["files"].append(item)

    if enforce_real_camera:
        clean = [f for f in report["files"] if not f["ai_flag"]]
        if clean:
            report["passed"] = True
        else:
            report["blockers"].append(f"Zero compliant real-camera photos in {folder.name}.")
    else:
        report["passed"] = len(report["files"]) > 0
    return report


def transcribe_all_media(raw_dir: Path, out_dir: Path, selftest_wav: Path | None, mem: dict) -> dict:
    """
    Uses faster-whisper (int8 CPU, optimized for 7.82 GB RAM / RTX 2050 4GB VRAM).
    PyAV (av) decodes MP4/MOV/MP3/WAV directly without requiring system ffmpeg.exe.
    """
    result = {"engine": "unavailable", "selftest_passed": False, "processed": [], "warnings": []}

    media_files = sorted([p for p in raw_dir.iterdir() if p.is_file() and p.suffix.lower() in VALID_MEDIA_EXTS])
    targets = list(media_files)
    if not targets and selftest_wav and selftest_wav.exists():
        targets = [selftest_wav]
        result["warnings"].append("04_SELFTAPE_RAW empty—ran live transcription verification on synthetic probe audio.")

    if not targets:
        result["warnings"].append("No self-tape audio/video found in 04_SELFTAPE_RAW.")
        return result

    model = None
    try:
        from faster_whisper import WhisperModel  # type: ignore
        t0 = time.perf_counter()
        model = WhisperModel("base.en", device="cpu", compute_type="int8")
        result["engine"] = f"faster-whisper:base.en(int8) loaded in {round(time.perf_counter() - t0, 2)}s"
    except Exception as exc:
        result["warnings"].append(f"faster-whisper load error: {exc}")
        return result

    def fmt_ts(sec: float) -> str:
        ms = int(round((sec - int(sec)) * 1000))
        s_tot = int(sec)
        hh, rem = divmod(s_tot, 3600)
        mm, ss = divmod(rem, 60)
        return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"

    for m in targets:
        is_probe = (selftest_wav is not None and m.resolve() == selftest_wav.resolve())
        t1 = time.perf_counter()
        rec = {
            "file": m.name,
            "is_selftest_probe": is_probe,
            "sha256": sha256_file(m),
            "duration_sec": None,
            "word_count": 0,
            "wpm": None,
            "transcript_preview": "",
            "txt_path": None,
            "srt_path": None,
            "qc": [],
        }
        try:
            segs_gen, info = model.transcribe(str(m), vad_filter=True, initial_prompt="Thomas Toomer II, Thomas Toomer, Oracle Systems LLC, SovereignCore, New York.")
            segs = list(segs_gen)
            dur = round(float(getattr(info, "duration", 0.0) or 0.0), 2)
            rec["duration_sec"] = dur
            lines = []
            srt_blocks = []
            for idx, s in enumerate(segs, start=1):
                txt = s.text.strip().replace("Thomas Tumor", "Thomas Toomer").replace("Tumor II", "Toomer II")
                if txt:
                    lines.append(txt)
                    srt_blocks.append(f"{idx}\n{fmt_ts(s.start)} --> {fmt_ts(s.end)}\n{txt}\n")

            full_text = " ".join(lines).strip()
            words = full_text.split()
            rec["word_count"] = len(words)
            rec["transcript_preview"] = full_text[:280]
            if dur > 0 and words:
                rec["wpm"] = round((len(words) / dur) * 60.0, 1)
                if not is_probe:
                    if dur > 90:
                        rec["qc"].append("Clip exceeds 90s—trim to 45-60s for maximum agent retention.")
                    if rec["wpm"] > 175:
                        rec["qc"].append(f"Fast delivery ({rec['wpm']} WPM)—slow down slightly to project calm leading-man confidence.")
                    elif rec["wpm"] < 95:
                        rec["qc"].append(f"Slow pacing ({rec['wpm']} WPM)—tighten beats for commercial energy.")

            txt_out = out_dir / f"{m.stem}.transcript.txt"
            srt_out = out_dir / f"{m.stem}.captions.srt"
            txt_out.write_text(full_text + "\n", encoding="utf-8")
            srt_out.write_text("\n".join(srt_blocks), encoding="utf-8")
            rec["txt_path"] = str(txt_out)
            rec["srt_path"] = str(srt_out)

            elapsed = round(time.perf_counter() - t1, 2)
            if is_probe and len(words) >= 3:
                result["selftest_passed"] = True
            mem["transcription_benchmarks"].append({
                "ts": datetime.datetime.now().isoformat(timespec="seconds"),
                "file": m.name,
                "duration_sec": dur,
                "process_sec": elapsed,
                "words": len(words),
            })
            mem["transcription_benchmarks"] = mem["transcription_benchmarks"][-20:]
        except Exception as exc:
            rec["qc"].append(f"Transcription error: {exc}")
        result["processed"].append(rec)

    return result


def build_packets_and_dashboard(
    cfg: dict,
    out_dir: Path,
    telemetry: dict,
    ai_coaching: str,
) -> dict:
    actor = cfg["actor"]
    resume_path = out_dir / "Thomas_Toomer_II_Acting_Resume.html"
    cc_path = out_dir / "Central_Casting_NY_Onboarding_Packet.md"
    dash_path = out_dir / "SovereignCore_Talent_Dashboard.html"

    # 1. Print-Ready Acting Resume HTML
    resume_html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(actor['full_name'])} — Acting &amp; Commercial Resume</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; max-width: 820px; margin: 32px auto; color: #16181d; line-height: 1.45; }}
  header {{ border-bottom: 2px solid #16181d; padding-bottom: 12px; display: flex; justify-content: space-between; }}
  h1 {{ margin: 0; font-size: 28px; }}
  .stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; background: #f3f5f8; padding: 12px; border-radius: 6px; margin: 16px 0; font-size: 13px; }}
  h2 {{ font-size: 14px; text-transform: uppercase; letter-spacing: 1px; border-bottom: 1px solid #cbd3df; padding-bottom: 4px; margin-top: 20px; }}
</style></head><body>
<header>
  <div><h1>{html.escape(actor['full_name'])}</h1><div>{html.escape(actor['union_status'])} &bull; {html.escape(actor['work_market'])}</div></div>
  <div style="text-align:right;font-size:13px;">{html.escape(actor['email'])}<br>{html.escape(actor['phone'])}<br>{html.escape(actor['home_city'])}</div>
</header>
<div class="stats">
  <div><strong>Age Range:</strong> {html.escape(actor['age_range'])}</div>
  <div><strong>Eyes:</strong> {html.escape(actor['eye_color'])}</div>
  <div><strong>Hair:</strong> {html.escape(actor['hair'])}</div>
  <div><strong>Height / Weight:</strong> {html.escape(actor['height'])} / {html.escape(actor['weight'])}</div>
  <div><strong>Suit / Shirt:</strong> {html.escape(actor['suit_size'])} / {html.escape(actor['shirt_neck_sleeve'])}</div>
  <div><strong>Waist / Shoe:</strong> {html.escape(actor['waist_inseam'])} / {html.escape(actor['shoe_size'])}</div>
</div>
<h2>Casting Archetypes</h2>
<p>Charismatic Leading Man &bull; Upscale Corporate Executive &bull; Warm Relatable Dad &bull; Authentic First Responder / EMT &bull; Sharp Dramatic Character Lead</p>
<h2>On-Camera, Hosting &amp; Procedural Experience</h2>
<ul>
  <li><strong>Oracle Systems LLC (Digital Media &amp; Video)</strong> &mdash; On-Camera Host, Scripted Delivery &amp; Voiceover (New York)</li>
  <li><strong>Emergency Medical Simulation</strong> &mdash; High-pressure realistic clinical &amp; EMT procedural portrayal (NYS EMT Trained)</li>
</ul>
<h2>Special Skills</h2>
<ul>
  <li>Emergency Medical Technician (EMT) training &mdash; authentic paramedic/ER/hospital terminology and camera realism</li>
  <li>Executive, AI/technology, and finance terminology fluency; teleprompter &amp; improvised commercial hosting</li>
  <li>Valid NYS Driver's License; available as New York City Local Hire</li>
</ul>
</body></html>"""
    resume_path.write_text(resume_html, encoding="utf-8")

    # 2. Central Casting Digital Onboarding Packet
    cc_md = f"""# Central Casting New York — Digital Onboarding Execution Packet
**Applicant:** {actor['full_name']} ({actor['email']} | {actor['phone']})
**Portal:** https://www.centralcasting.com/ny/

- [ ] **Real-Camera Headshot:** Shoulders-up, solid white/light wall, torso covered, `.jpg` or `.png` (NO selfies/AI/filters).
- [ ] **Real-Camera Full-Body Shot:** Head-to-toe, neutral stance, solid white/light wall, `.jpg` or `.png`.
- [ ] **Exact Measurements:** Height `{actor['height']}`, Weight `{actor['weight']}`, Suit `{actor['suit_size']}`, Shirt `{actor['shirt_neck_sleeve']}`, Waist/Inseam `{actor['waist_inseam']}`, Shoe `{actor['shoe_size']}`.
- [ ] **EMP Trust Form I-9 (Strict 14-Day Window):** Watch for `notifications@emptrust.com` (7-10 business days post-submit). Complete Section 2 with an adult **I-9 Aide** verifying original unexpired US Passport (or Driver's License + Social Security Card/Birth Certificate).
- [ ] **Mandatory NY Training:** Complete emailed NY onboarding module to unlock bookings.
- [ ] **Blackout Guardrail:** Avoid triggering the 14-day I-9 clock right before `2027-01-22` to `2027-03-22`.
"""
    cc_path.write_text(cc_md, encoding="utf-8")

    # 3. Interactive SovereignCore Command Dashboard HTML
    blockers_li = "".join(f"<li class='blk'>{html.escape(b)}</li>" for b in telemetry["live_blockers"]) or "<li class='ok'>ALL PRE-FLIGHT GATES GREEN — READY FOR LIVE DISPATCH</li>"
    bw_li = "".join(f"<li class='warn'>{html.escape(w)}</li>" for w in telemetry["blackout_check"]["warnings"]) or "<li class='ok'>No active blackout conflict today.</li>"
    portal_btns = ""
    for ag in cfg["agencies"]:
        portal_btns += f"<a class='btn' href='{html.escape(ag['portal_url'])}' target='_blank'>{html.escape(ag['name'])}</a> "
    for co in cfg["casting_offices"]:
        portal_btns += f"<a class='btn btn2' href='{html.escape(co['url'])}' target='_blank'>{html.escape(co['name'])}</a> "

    t_rows = ""
    for p in telemetry["transcription_and_qc"]["processed"]:
        t_rows += (
            f"<tr><td>{html.escape(p['file'])}</td><td>{p['duration_sec']}s</td>"
            f"<td>{p['word_count']} ({p['wpm']} WPM)</td>"
            f"<td>{html.escape(p['transcript_preview'])}</td></tr>"
        )
    if not t_rows:
        t_rows = "<tr><td colspan='4'>Drop your 45-60s self-tape (.mp4/.mov/.wav) in 04_SELFTAPE_RAW and re-run.</td></tr>"

    thumb_html = ""
    for fobj in telemetry["audits"]["live_camera_headshots"].get("files", [])[:4]:
        fp = Path(fobj["path"]).resolve().as_uri()
        cam = f"{fobj.get('camera_make') or ''} {fobj.get('camera_model') or ''}".strip() or "No EXIF Camera Tag"
        flag = " [AI BLOCKED]" if fobj.get("ai_flag") else " [VERIFIED]"
        thumb_html += (
            f"<div style='display:inline-block;margin:8px;text-align:center;vertical-align:top;'>"
            f"<img src='{fp}' style='height:190px;border-radius:8px;border:2px solid #30363d;display:block;margin:0 auto 6px;'>"
            f"<div style='font-size:12px;max-width:190px;word-break:break-all;'>{html.escape(fobj['name'])}{flag}</div>"
            f"<div style='font-size:11px;color:#8b949e;'>{fobj.get('width')}x{fobj.get('height')} | {html.escape(cam)}</div></div>"
        )
    if not thumb_html:
        thumb_html = "<p class='warn'>No real-camera headshots queued yet in 02_LIVE_CAMERA_HEADSHOTS.</p>"

    score = telemetry["readiness_score_pct"]
    dash_html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>SovereignCore Talent Launch Command Dashboard</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0d1117; color: #e6edf3; margin: 0; padding: 28px; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 18px; }}
  .card {{ background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 18px; margin-bottom: 16px; }}
  .metric {{ font-size: 32px; font-weight: 700; color: #58a6ff; }}
  .ok {{ color: #3fb950; }} .warn {{ color: #d29922; }} .blk {{ color: #f85149; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #30363d; padding: 8px; text-align: left; }}
  .btn {{ display: inline-block; padding: 8px 13px; margin: 4px 4px 4px 0; background: #238636; color: #fff; text-decoration: none; border-radius: 6px; font-size: 13px; font-weight: 600; }}
  .btn2 {{ background: #1f6feb; }}
  pre {{ white-space: pre-wrap; background: #0d1117; padding: 12px; border-radius: 8px; border: 1px solid #30363d; font-size: 13px; }}
</style></head><body><div class="wrap">
  <h1>SovereignCore Autonomous Talent Command Center</h1>
  <p style="color:#8b949e;">Actor: <strong>{html.escape(actor['full_name'])}</strong> | Mode: <strong>{html.escape(telemetry['mode'])}</strong> | Run #{telemetry['learning_run_number']} | {html.escape(telemetry['timestamp'])}</p>
  <div class="grid">
    <div class="card"><div>Launch Readiness</div><div class="metric">{score}%</div></div>
    <div class="card"><div>Transcription Engine</div><div style="font-size:15px;margin-top:8px;color:#3fb950;">{html.escape(telemetry['transcription_and_qc']['engine'])}</div></div>
    <div class="card"><div>Local AI Intelligence (Ollama)</div><div style="font-size:15px;margin-top:8px;color:#d2a8ff;">{html.escape(telemetry['ollama_status'])}</div></div>
  </div>
  <div class="card"><h2>Pre-Flight Compliance Gates &amp; Blockers</h2><ul>{blockers_li}</ul><h3>Schedule &amp; I-9 Blackout Guard</h3><ul>{bw_li}</ul></div>
  <div class="card"><h2>One-Click Submission Portals &amp; Casting Offices</h2>{portal_btns}
    <p style="margin-top:12px;"><a class="btn btn2" href="Thomas_Toomer_II_Acting_Resume.html" target="_blank">Open Acting Resume (Print to PDF)</a></p>
  </div>
  <div class="card"><h2>Queued Live-Camera Attachment Previews (Verify Before Dispatch)</h2><div>{thumb_html}</div></div>
  <div class="card"><h2>Self-Tape Transcription &amp; Pacing QC</h2><table><tr><th>File</th><th>Duration</th><th>Words / Pace</th><th>Transcript Preview</th></tr>{t_rows}</table></div>
  <div class="card"><h2>Local AI Strategic Coaching &amp; Next Actions</h2><pre>{html.escape(ai_coaching)}</pre></div>
</div></body></html>"""
    dash_path.write_text(dash_html, encoding="utf-8")
    return {"resume_html": str(resume_path), "central_casting_md": str(cc_path), "dashboard_html": str(dash_path)}


def compose_agency_email(cfg: dict, agency: dict, attachments: list[Path], custom_hook: str) -> email.message.EmailMessage:
    actor = cfg["actor"]
    msg = email.message.EmailMessage()
    msg["From"] = f"{actor['full_name']} <{actor['email']}>"
    msg["To"] = agency["to"]
    divs = ", ".join(agency["divisions"])
    msg["Subject"] = f"New York Talent Submission — {actor['full_name']} | {divs} ({actor['union_status']} / Local Hire NYC)"

    reel_line = ""
    reel = actor["casting_links"].get("self_tape_reel_url", "")
    if reel and not reel.startswith("UPDATE_"):
        reel_line = f"* Self-Tape / Reel Link: {reel}\n"

    body = f"""Dear {agency['name']} Team,

My name is {actor['full_name']}, a New York-based actor and commercial/print talent submitting to your {agency['office']} office for representation across your {divs} divisions.

{custom_hook}

I am available as a New York local hire for self-tapes, callbacks, and on-set bookings. Per your guidelines, I have attached {len(attachments)} current real-camera headshot(s) along with my stats below (no video/audio attachments). I would welcome the opportunity to self-tape or meet at your convenience.

STATS & CONTACT:
* Location: {actor['work_market']} ({actor['home_city']})
* Union Status: {actor['union_status']}
* Age Range: {actor['age_range']}
* Height / Weight: {actor['height']} / {actor['weight']}
* Suit / Shirt / Shoe: {actor['suit_size']} | {actor['shirt_neck_sleeve']} | {actor['shoe_size']}
* Eyes / Hair: {actor['eye_color']} / {actor['hair']}
* Phone: {actor['phone']}
* Email: {actor['email']}
{reel_line}
Thank you for your time and consideration.

Best regards,
{actor['full_name']}
"""
    msg.set_content(body)
    for att in attachments[: agency.get("max_photo_attachments", 2)]:
        ctype, _ = mimetypes.guess_type(str(att))
        maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
        msg.add_attachment(att.read_bytes(), maintype=maintype, subtype=subtype, filename=att.name)
    return msg



def send_smtp_ipv4(host: str, port: int, username: str, password: str, msg: email.message.EmailMessage) -> str:
    orig_getaddrinfo = socket.getaddrinfo
    def ipv4_only(h, p, family=0, type=0, proto=0, flags=0):
        return orig_getaddrinfo(h, p, socket.AF_INET, type, proto, flags)
    socket.getaddrinfo = ipv4_only
    try:
        try:
            with smtplib.SMTP(host, int(port), timeout=30) as srv:
                srv.ehlo()
                srv.starttls()
                srv.ehlo()
                srv.login(username, password)
                srv.send_message(msg)
            return f"{host}:{port} (STARTTLS/IPv4)"
        except Exception:
            with smtplib.SMTP_SSL(host, 465, timeout=30) as srv:
                srv.login(username, password)
                srv.send_message(msg)
            return f"{host}:465 (SSL/IPv4 fallback)"
    finally:
        socket.getaddrinfo = orig_getaddrinfo

def append_tracker(row: dict) -> None:
    exists = TRACKER_CSV.exists()
    fields = ["timestamp", "mode", "agency", "recipient", "status", "attachments", "followup_policy", "notes"]
    with TRACKER_CSV.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            w.writeheader()
        w.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["Auto", "Test", "Stage", "Live"], default="Auto")
    parser.add_argument("--confirm-live", action="store_true")
    parser.add_argument("--allow-blackout-override", action="store_true")
    parser.add_argument("--sovereign-root", default=str(ROOT.parent))
    parser.add_argument("--selftest-wav", default="")
    args = parser.parse_args()

    mem = load_learning_memory()
    mem["total_runs"] += 1
    now_iso = datetime.datetime.now().isoformat(timespec="seconds")

    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        blackout = check_blackout_windows(cfg)
        lookbook_audit = audit_images(ROOT / "01_LOOKBOOK_REFERENCE", "Lookbook Reference", enforce_real_camera=False)
        live_audit = audit_images(ROOT / "02_LIVE_CAMERA_HEADSHOTS", "Live Camera Headshots", enforce_real_camera=True)
        cc_audit = audit_images(ROOT / "03_CENTRAL_CASTING_PHOTOS", "Central Casting Photos", enforce_real_camera=True)

        probe = Path(args.selftest_wav) if args.selftest_wav else None
        transcription = transcribe_all_media(ROOT / "04_SELFTAPE_RAW", ROOT / "05_TRANSCRIPTS_AND_QC", probe, mem)

        unresolved = [k for k, v in cfg["actor"].items() if isinstance(v, str) and "UPDATE_IN_CONFIG" in v]
        smtp_cfg = cfg["smtp"]
        app_pw = os.environ.get(smtp_cfg["app_password_env_var"], "")
        if app_pw == "YOUR_16_CHAR_GMAIL_APP_PASSWORD":
            app_pw = ""

        # Compute readiness score & blockers
        gates = {
            "transcription_verified": bool(transcription["selftest_passed"] or any(not p["is_selftest_probe"] for p in transcription["processed"])),
            "measurements_filled": len(unresolved) == 0,
            "live_headshots_compliant": live_audit["passed"],
            "central_casting_photos_ready": cc_audit["passed"],
            "gmail_app_password_set": bool(app_pw),
            "blackout_clear": (not blackout["in_blackout"]) or args.allow_blackout_override,
        }
        score_pct = int(round((sum(1 for v in gates.values() if v) / len(gates)) * 100))

        live_blockers = []
        if not live_audit["passed"]:
            live_blockers.extend(live_audit["blockers"])
        if unresolved:
            live_blockers.append(f"Fill real measurements in talent_config.json: {', '.join(unresolved)}")
        if not app_pw:
            live_blockers.append("Set real 16-char Google App Password in $env:GMAIL_APP_PASSWORD (not placeholder text).")
        if blackout["in_blackout"] and not args.allow_blackout_override:
            live_blockers.append("Active blackout window detected.")

        # Intelligent Auto Mode routing
        effective_mode = args.mode
        if args.mode == "Auto":
            if len(live_blockers) == 0 and args.confirm_live:
                effective_mode = "Live"
            elif live_audit["passed"] and len(unresolved) == 0:
                effective_mode = "Stage"
            else:
                effective_mode = "Test"

        # Local Ollama Self-Learning Intelligence Layer
        ollama_model, ollama_state = detect_ollama_model(cfg)
        ollama_status = f"{ollama_model} ({ollama_state})" if ollama_model else ollama_state

        default_hook = (
            "Casting-wise, I naturally play the charismatic, approachable leading man, upscale corporate professional, "
            "warm relatable dad, authentic first responder/EMT (completed NYS EMT training), or sharp dramatic character lead "
            f"(age range: {cfg['actor']['age_range']}), with naturally shifting green/hazel/grey eyes and high-warmth on-camera presence."
        )
        ai_coaching = (
            "Deterministic Coaching Brief (Ollama offline or idle):\n"
            f"- Readiness Score: {score_pct}% (Run #{mem['total_runs']})\n"
            "- Priority 1: Fill exact Height/Weight/Suit/Shirt/Waist/Shoe in talent_config.json.\n"
            "- Priority 2: Save your live photographer 85mm headshots into 02_LIVE_CAMERA_HEADSHOTS (keep AI lookbook strictly in 01_LOOKBOOK_REFERENCE).\n"
            "- Priority 3: Drop your 45-60s self-tape into 04_SELFTAPE_RAW for automatic Whisper transcription + pacing QC.\n"
            "- Priority 4: Complete Central Casting NY digital signup + 14-day EMP Trust I-9 before Jan 5, 2027 (well ahead of your Jan 22 blackout)."
        )
        if ollama_model:
            sample_tx = transcription["processed"][0]["transcript_preview"] if transcription["processed"] else "None yet"
            coach_prompt = (
                f"You are a sharp NYC theatrical & commercial talent manager advising Thomas Toomer II (age range 35-45, "
                f"NYS EMT trained, Oracle Systems LLC host, shifting green/hazel/grey eyes). "
                f"Current readiness: {score_pct}%. Blockers: {live_blockers}. Latest self-tape transcript sample: '{sample_tx}'. "
                f"Give 4 concise, high-ROI tactical actions (max 120 words total) to land CESD or TAKE 3 representation."
            )
            resp = query_ollama(cfg, ollama_model, coach_prompt)
            if resp:
                ai_coaching = f"[Ollama {ollama_model} Adaptive Brief — Run #{mem['total_runs']}]\n{resp}"
                mem["ai_coaching_history"].append({"ts": now_iso, "model": ollama_model, "brief": resp[:500]})
                mem["ai_coaching_history"] = mem["ai_coaching_history"][-10:]

        # Draft & optional Live Dispatch with Duplicate-Send Guard
        outbox = ROOT / "07_OUTBOX_DRAFTS"
        valid_live_photos = [Path(f["path"]) for f in live_audit["files"] if not f["ai_flag"]]
        dispatch_results = []

        for ag in cfg["agencies"]:
            if not ag.get("to"):
                dispatch_results.append({"agency": ag["name"], "status": "PORTAL_SUBMISSION_REQUIRED", "portal_url": ag["portal_url"]})
                append_tracker({
                    "timestamp": now_iso, "mode": effective_mode, "agency": ag["name"],
                    "recipient": ag["portal_url"], "status": "PORTAL_MANUAL_STEP",
                    "attachments": "", "followup_policy": ag["followup_policy"],
                    "notes": "Use Dashboard 1-click portal button with verified real-camera headshots"
                })
                continue

            _mpath = ROOT / "06_SUBMISSION_PACKETS" / "Agency_Portfolios" / "agency_portfolios_manifest.json"
            _ag_hook = default_hook
            _ag_port = None
            if _mpath.exists():
                try:
                    _mdata = json.loads(_mpath.read_text(encoding="utf-8")).get("portfolios", {})
                    if ag["name"] in _mdata:
                        _ag_hook = _mdata[ag["name"]].get("email_hook") or default_hook
                        _cand = Path(_mdata[ag["name"]].get("html_path", ""))
                        if _cand.exists():
                            _ag_port = _cand
                except Exception:
                    pass
            msg = compose_agency_email(cfg, ag, valid_live_photos, _ag_hook)
            if _ag_port is not None:
                msg.add_attachment(_ag_port.read_bytes(), maintype="text", subtype="html", filename=_ag_port.name)
            safe_name = "".join(c if c.isalnum() else "_" for c in ag["name"])
            eml_path = outbox / f"{safe_name}_{effective_mode.lower()}.eml"
            eml_bytes = msg.as_bytes()
            eml_path.write_bytes(eml_bytes)
            msg_hash = hashlib.sha256(eml_bytes).hexdigest()[:16]

            if effective_mode == "Live":
                if not args.confirm_live:
                    live_blockers.append("Missing -ConfirmLive flag.")
                if mem["dispatched_hashes"].get(ag["to"]) == msg_hash:
                    status = "SKIPPED_DUPLICATE_GUARD"
                    notes = f"Identical submission ({msg_hash}) already dispatched; prevented spam violation."
                elif live_blockers:
                    status = "BLOCKED_PREFLIGHT"
                    notes = " | ".join(sorted(set(live_blockers)))
                else:
                    try:
                        via = send_smtp_ipv4(smtp_cfg["host"], int(smtp_cfg["port"]), smtp_cfg["username"], app_pw, msg)
                        status = "SENT_LIVE"
                        notes = f"Sent individualized packet ({msg_hash}) via {via}"
                        mem["dispatched_hashes"][ag["to"]] = msg_hash
                        time.sleep(int(smtp_cfg.get("rate_limit_seconds", 18)))
                    except Exception as exc:
                        status = "SMTP_ERROR"
                        notes = str(exc)
            else:
                status = f"DRAFT_READY_{effective_mode.upper()}"
                notes = f"Saved verified draft -> {eml_path.name}"

            dispatch_results.append({"agency": ag["name"], "status": status, "eml": str(eml_path), "notes": notes})
            append_tracker({
                "timestamp": now_iso, "mode": effective_mode, "agency": ag["name"],
                "recipient": ag["to"], "status": status,
                "attachments": ";".join(p.name for p in valid_live_photos[: ag.get("max_photo_attachments", 2)]),
                "followup_policy": ag["followup_policy"], "notes": notes
            })

        mem["readiness_trajectory"].append({"ts": now_iso, "mode": effective_mode, "score_pct": score_pct})
        mem["readiness_trajectory"] = mem["readiness_trajectory"][-30:]
        save_learning_memory(mem)

        telemetry = {
            "timestamp": now_iso,
            "requested_mode": args.mode,
            "mode": effective_mode,
            "learning_run_number": mem["total_runs"],
            "readiness_score_pct": score_pct,
            "gates": gates,
            "ready_for_live_launch": len(live_blockers) == 0,
            "live_blockers": sorted(set(live_blockers)),
            "ollama_status": ollama_status,
            "blackout_check": blackout,
            "audits": {
                "lookbook_reference": lookbook_audit,
                "live_camera_headshots": live_audit,
                "central_casting_photos": cc_audit,
            },
            "transcription_and_qc": transcription,
            "dispatch": dispatch_results,
        }
        packets = build_packets_and_dashboard(cfg, ROOT / "06_SUBMISSION_PACKETS", telemetry, ai_coaching)
        telemetry["packets"] = packets
        TELEMETRY_PATH.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

        # Sync live status into SovereignCore sovereign_state.json if present
        sov_state = Path(args.sovereign_root) / "sovereign_state.json"
        if sov_state.exists():
            try:
                st = json.loads(sov_state.read_text(encoding="utf-8"))
                st["talent_launch_pipeline"] = {
                    "last_run": now_iso,
                    "mode": effective_mode,
                    "readiness_score_pct": score_pct,
                    "ready_for_live_launch": telemetry["ready_for_live_launch"],
                    "dashboard_html": packets["dashboard_html"],
                    "telemetry_path": str(TELEMETRY_PATH),
                }
                sov_state.write_text(json.dumps(st, indent=2), encoding="utf-8")
            except Exception:
                pass

        print(json.dumps({
            "run_number": mem["total_runs"],
            "effective_mode": effective_mode,
            "readiness_score_pct": score_pct,
            "ready_for_live_launch": telemetry["ready_for_live_launch"],
            "ollama_status": ollama_status,
            "transcription_engine": transcription["engine"],
            "selftest_transcription_passed": transcription["selftest_passed"],
            "live_blockers": telemetry["live_blockers"],
            "dashboard_html": packets["dashboard_html"],
            "dispatch": [{"agency": d["agency"], "status": d["status"]} for d in dispatch_results],
        }, indent=2))
        return 0 if (args.mode != "Live" or telemetry["ready_for_live_launch"]) else 2

    except Exception as exc:
        sig = f"{exc.__class__.__name__}:{str(exc)[:120]}"
        mem["error_signatures_seen"][sig] = mem["error_signatures_seen"].get(sig, 0) + 1
        save_learning_memory(mem)
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())