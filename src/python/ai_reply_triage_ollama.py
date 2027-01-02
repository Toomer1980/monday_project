import base64
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from email.mime.text import MIMEText
import requests
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
TOK_FP = os.path.join(ROOT, "config", "gmail_token.json")
STATE_FP = os.path.join(ROOT, "data", "ai_triaged_replies.json")
DRAFT_DIR = os.path.join(ROOT, "deliverables", "b2b_drafts")
OLLAMA_BASE = "http://127.0.0.1:11434"
OWNER_EMAIL = "Toomer1980@gmail.com"
CATALOG_URL = "https://sovereigncore-gateway.onrender.com/catalog"


def pick_ollama_model() -> str:
    try:
        models = [m.get("name", "") for m in (requests.get(OLLAMA_BASE + "/api/tags", timeout=5).json().get("models") or [])]
        for pref in ("llama3.2:3b", "llama3.2:1b", "llama3:latest", "llama3", "qwen2.5:0.5b"):
            for m in models:
                if m.startswith(pref):
                    return m
        return models[0] if models else ""
    except Exception:
        return ""


def draft_with_ollama(model: str, company: str, sender: str, subject: str, snippet: str) -> str:
    if not model:
        return f"Hi {company} team,\n\nThanks for getting back to me! Here is our live 24/7 catalog ({CATALOG_URL}). Let me know your project timeline and I will turn around a custom 4K 4D sample within 24 hours.\n\nBest,\nThomas Toomer\nOracle Systems LLC"
    prompt = (
        f"You are assisting Thomas Toomer, founder of Oracle Systems LLC (4D/5D VFX & Creator Stack at {CATALOG_URL}).\n"
        f"Agency: {company} ({sender})\nSubject: {subject}\nReply snippet: {snippet}\n\n"
        "First line: INTENT: one of [HOT_SAMPLE_REQUEST, PRICING_INQUIRY, GENERAL_REPLY, OOO_AUTO].\n"
        "Then write a concise, professional 4-sentence email reply moving the deal toward a sample clip or checkout."
    )
    try:
        r = requests.post(
            OLLAMA_BASE + "/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=35,
        ).json()
        return (r.get("response") or "").strip()
    except Exception:
        return "INTENT: GENERAL_REPLY\n\nThanks for replying—happy to send a custom 15s 4K 4D sample clip. Full catalog: " + CATALOG_URL


def refresh_gmail_token():
    td = json.load(open(TOK_FP, encoding="utf-8-sig"))
    creds = Credentials(
        token=td.get("token"), refresh_token=td.get("refresh_token"),
        token_uri=td.get("token_uri") or "https://oauth2.googleapis.com/token",
        client_id=td.get("client_id"), client_secret=td.get("client_secret"), scopes=td.get("scopes"),
    )
    if creds.refresh_token:
        creds.refresh(Request())
        td["token"] = creds.token
        json.dump(td, open(TOK_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    return creds.token


def main():
    model = pick_ollama_model()
    with sqlite3.connect(CRM_DB) as con:
        rows = con.execute("SELECT id, company, email FROM prospects WHERE email LIKE '%@%'").fetchall()
    by_email = {r[2].lower(): (r[0], r[1]) for r in rows}
    by_domain = {r[2].split("@")[-1].lower(): (r[0], r[1]) for r in rows if "@" in r[2]}

    tok = refresh_gmail_token()
    hdrs = {"Authorization": f"Bearer {tok}"}
    msgs = requests.get(
        "https://gmail.googleapis.com/gmail/v1/users/me/messages",
        params={"q": "newer_than:7d -from:me", "maxResults": 35},
        headers=hdrs,
        timeout=15,
    ).json().get("messages") or []

    seen = json.load(open(STATE_FP, encoding="utf-8-sig")) if os.path.exists(STATE_FP) else {}
    os.makedirs(DRAFT_DIR, exist_ok=True)
    triaged = 0

    for m in msgs:
        mid = m["id"]
        if mid in seen:
            continue
        det = requests.get(
            f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{mid}",
            params={"format": "metadata", "metadataHeaders": ["From", "Subject"]},
            headers=hdrs,
            timeout=15,
        ).json()
        hmap = {h["name"].lower(): h["value"] for h in (det.get("payload") or {}).get("headers", [])}
        frm = hmap.get("from", "")
        subj = hmap.get("subject", "")
        snip = det.get("snippet", "")
        em_m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", frm)
        if not em_m:
            continue
        em = em_m.group(0).lower()
        dom = em.split("@")[-1]
        match = by_email.get(em) or by_domain.get(dom)
        if not match:
            continue

        pid, company = match
        ai_out = draft_with_ollama(model, company, em, subj, snip)
        is_ooo = "OOO_AUTO" in ai_out.upper()
        safe_co = re.sub(r"[^A-Za-z0-9]+", "_", company).strip("_")
        draft_fp = os.path.join(DRAFT_DIR, f"AI_DRAFT_{safe_co}_{mid[:8]}.txt")
        open(draft_fp, "w", encoding="utf-8", newline="\n").write(
            f"TO: {em}\nSUBJECT: Re: {subj}\nGENERATED_BY: {model}\n\n{ai_out}\n"
        )

        sample_path = ""
        if "HOT_SAMPLE_REQUEST" in ai_out.upper():
            try:
                import subprocess, sys
                subprocess.run([sys.executable, os.path.join(ROOT, "modules", "render_agency_sample.py"), company], cwd=ROOT, timeout=60)
                sample_path = os.path.join(ROOT, "deliverables", "agency_samples", f"Sample_{safe_co}_1080p.mp4")
            except Exception:
                pass
        if not is_ooo:
            now_iso = datetime.now(timezone.utc).isoformat()
            with sqlite3.connect(CRM_DB) as con:
                con.execute("UPDATE prospects SET stage='REPLIED', updated_utc=? WHERE id=?", (now_iso, pid))
            alert = MIMEText(f"NEW B2B REPLY FROM {company} <{em}>\nSubject: {subj}\nSnippet: {snip}\n\nAI Draft Saved: {draft_fp}\nAuto-Sample Reel: {sample_path or 'N/A'}\n\n{ai_out}", "plain", "utf-8")
            alert["To"] = OWNER_EMAIL
            alert["Subject"] = f"[HOT B2B REPLY] {company} - AI Closing Draft Ready"
            requests.post(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                headers={**hdrs, "Content-Type": "application/json"},
                json={"raw": base64.urlsafe_b64encode(alert.as_bytes()).decode("ascii")},
                timeout=20,
            )

        seen[mid] = {"company": company, "email": em, "draft": draft_fp, "triaged_utc": datetime.now(timezone.utc).isoformat()}
        triaged += 1

    json.dump(seen, open(STATE_FP, "w", encoding="utf-8", newline="\n"), indent=2)
    print(f"[AI REPLY TRIAGE] OllamaModel={model or 'FALLBACK'} | TrackedCRM={len(rows)} | Scanned7d={len(msgs)} | NewlyTriaged={triaged}")


if __name__ == "__main__":
    main()