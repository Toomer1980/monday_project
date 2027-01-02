import os
import smtplib
import socket
import sys

orig_getaddrinfo = socket.getaddrinfo
def ipv4_only(host, port, family=0, type=0, proto=0, flags=0):
    return orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
socket.getaddrinfo = ipv4_only

user = "Toomer1980@gmail.com"
pw = os.environ.get("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()

if len(pw) != 16:
    print(f"[WARN] GMAIL_APP_PASSWORD length is {len(pw)} (expected 16).")

for mode in ("587_STARTTLS", "465_SSL"):
    try:
        if mode == "587_STARTTLS":
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as s:
                s.ehlo()
                s.starttls()
                s.ehlo()
                s.login(user, pw)
        else:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as s:
                s.login(user, pw)
        print(f"[PASS] Gmail SMTP authenticated cleanly via IPv4 ({mode})")
        sys.exit(0)
    except Exception as exc:
        print(f"[FAIL] {mode}: {exc}")

sys.exit(1)