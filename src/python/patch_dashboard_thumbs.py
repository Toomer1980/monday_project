import datetime
import py_compile
import shutil
from pathlib import Path

engine = Path(r"C:\Users\toome\Desktop\SovereignCore\Talent_Launch_2026\talent_prod_engine.py")
text = engine.read_text(encoding="utf-8")

if "Queued Live-Camera Attachment Previews" not in text:
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(engine, engine.with_name(f"{engine.name}.{stamp}.bak"))

    thumb_snippet = '''    thumb_html = ""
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
'''
    text = text.replace('    score = telemetry["readiness_score_pct"]', thumb_snippet + '\n    score = telemetry["readiness_score_pct"]', 1)
    text = text.replace(
        '  <div class="card"><h2>Self-Tape Transcription &amp; Pacing QC</h2>',
        '  <div class="card"><h2>Queued Live-Camera Attachment Previews (Verify Before Dispatch)</h2><div>{thumb_html}</div></div>\n  <div class="card"><h2>Self-Tape Transcription &amp; Pacing QC</h2>',
        1
    )
    engine.write_text(text, encoding="utf-8")
    py_compile.compile(str(engine), doraise=True)
    print("[PATCHED] Dashboard upgraded with live attachment thumbnail previews.")
else:
    print("[OK] Dashboard thumbnail previews already enabled.")