import os, re, sys, ssl, socket, smtplib, imaplib

JOB_ENV = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\.env"
OD_ENV  = r"C:\Users\toome\OneDrive\Desktop\SovereignCore\.env"
JE_ENV  = r"C:\Users\toome\Desktop\SovereignCore\JobEngine\.env"
CORE_PY = r"C:\Users\toome\Desktop\SovereignCore\JobHunter\bin\jobhunter_core.py"

class SMTP_IPv4(smtplib.SMTP):
    def _get_socket(self, host, port, timeout):
        self._host = host
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return sock
            except OSError as e:
                last = e
        raise last

class SMTP_SSL_IPv4(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        self._host = host
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return self.context.wrap_socket(sock, server_hostname=host)
            except OSError as e:
                last = e
        raise last

class IMAP4_SSL_IPv4(imaplib.IMAP4_SSL):
    def _create_socket(self, timeout):
        infos = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return self.ssl_context.wrap_socket(sock, server_hostname=self.host)
            except OSError as e:
                last = e
        raise last

def extract_passwords(path):
    found = []
    if not os.path.exists(path):
        return found
    for line in open(path, encoding="utf-8", errors="ignore"):
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        if any(w in k.upper() for w in ["PASS", "PWD", "SMTP", "GMAIL"]):
            clean = re.sub(r"\s+", "", v.strip().strip('"').strip("'"))
            if len(clean) == 16 and clean.isalpha():
                found.append((clean, os.path.basename(os.path.dirname(path)) + "\\.env"))
    return found

def try_imap(u, p):
    ctx = ssl.create_default_context()
    try:
        imap = IMAP4_SSL_IPv4("imap.gmail.com", 993, ssl_context=ctx, timeout=15)
        imap.login(u, p)
        imap.logout()
        return True, "OK"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"

def try_smtp(u, p):
    ctx = ssl.create_default_context()
    # Try 587 STARTTLS
    try:
        s = SMTP_IPv4("smtp.gmail.com", 587, timeout=15)
        s.ehlo()
        s.starttls(context=ctx)
        s.ehlo()
        s.login(u, p)
        s.quit()
        return True, 587, "OK"
    except Exception as e587:
        # Try 465 SSL
        try:
            s = SMTP_SSL_IPv4("smtp.gmail.com", 465, context=ctx, timeout=15)
            s.login(u, p)
            s.quit()
            return True, 465, "OK"
        except Exception as e465:
            return False, 0, f"587={type(e587).__name__}:{e587} | 465={type(e465).__name__}:{e465}"

def save_and_patch(u, p):
    txt = open(JOB_ENV, encoding="utf-8").read()
    txt = re.sub(r"(?m)^GMAIL_USER=.*$", f"GMAIL_USER={u}", txt)
    txt = re.sub(r"(?m)^GMAIL_APP_PASSWORD=.*$", f"GMAIL_APP_PASSWORD={p}", txt)
    open(JOB_ENV, "w", encoding="utf-8").write(txt)

    code = open(CORE_PY, "r", encoding="utf-8").read()
    if "class SMTP_SSL_IPv4" not in code:
        ins = '''class SMTP_SSL_IPv4(smtplib.SMTP_SSL):
    def _get_socket(self, host, port, timeout):
        self._host = host
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        last = None
        for af, st, pr, _, sa in infos:
            try:
                sock = socket.socket(af, st, pr)
                sock.settimeout(timeout)
                sock.connect(sa)
                return self.context.wrap_socket(sock, server_hostname=host)
            except OSError as e:
                last = e
        raise last

'''
        code = code.replace("def open_smtp(", ins + "def open_smtp(", 1)
    new_open = '''def open_smtp(u, p, timeout=25):
    ctx = ssl.create_default_context()
    try:
        s = SMTP_IPv4("smtp.gmail.com", 587, timeout=timeout)
        s.ehlo(); s.starttls(context=ctx); s.ehlo()
        s.login(u, p)
        return s, 587
    except Exception:
        s = SMTP_SSL_IPv4("smtp.gmail.com", 465, context=ctx, timeout=timeout)
        s.login(u, p)
        return s, 465'''
    code = re.sub(r"def open_smtp\(u, p, timeout=25\):.*?(?=\ndef open_imap)", new_open + "\n", code, count=1, flags=re.DOTALL)
    open(CORE_PY, "w", encoding="utf-8").write(code)

emails = ["ttoomer1027@gmail.com", "Toomer1980@gmail.com"]
seen_pw = {}
for ep in [JOB_ENV, OD_ENV, JE_ENV]:
    for pw, src in extract_passwords(ep):
        if pw not in seen_pw:
            seen_pw[pw] = src

if not seen_pw:
    print("[ERROR] No 16-char App Passwords found in local .env files.")
    sys.exit(1)

winner = None
for pw, src in seen_pw.items():
    mask = pw[:2] + "************" + pw[-2:]
    for em in emails:
        ok_i, msg_i = try_imap(em, pw)
        if ok_i:
            print(f"[IMAP MATCH!] {em} + {mask} (from {src})")
            ok_s, port_s, msg_s = try_smtp(em, pw)
            print(f"   SMTP result: {'OK on port ' + str(port_s) if ok_s else msg_s}")
            winner = (em, pw, ok_s)
            break
        else:
            print(f"[NO MATCH] {em} + {mask} ({src}) -> {msg_i}")
    if winner:
        break

if winner:
    em, pw, ok_s = winner
    save_and_patch(em, pw)
    print(f"\n[LOCKED IN] Saved {em} to JobHunter\\.env & patched jobhunter_core.py!")
    sys.exit(0 if ok_s else 3)
else:
    print("\n[ACTION NEEDED] None of the local App Passwords authenticated on either account.")
    print("Generate a fresh App Password in Edge, note which Gmail address is signed in (click top-right T), and run:")
    print(r"  python C:\Users\toome\Desktop\SovereignCore\JobHunter\bin\fix_gmail.py set EXACT_EMAIL@gmail.com xxxx xxxx xxxx xxxx")
    sys.exit(1)