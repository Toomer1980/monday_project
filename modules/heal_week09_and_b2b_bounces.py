import os
import py_compile
import shutil
import sqlite3
import subprocess
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT_DIR = os.path.join(ROOT, "Content_Vault_52Weeks")
BACKUP_VAULT = r"C:\SovereignCore_Backup\Content_Vault_52Weeks"
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
DISP_FP = os.path.join(ROOT, "modules", "dispatch_untouched_b2b.py")
ULTRA_FP = os.path.join(ROOT, "modules", "ultra_4k60_cinema_remaster.py")
NOW_ISO = datetime.now(timezone.utc).isoformat()

ffmpeg = shutil.which("ffmpeg")
ffprobe = shutil.which("ffprobe")


def is_valid_mp4(fp):
    if not os.path.exists(fp) or os.path.getsize(fp) < 2_000_000:
        return False
    if not ffprobe:
        return True
    r = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", fp],
        capture_output=True, text=True, timeout=15,
    )
    return r.returncode == 0 and bool((r.stdout or "").strip())


print("=" * 78)
print(" [1/3] REPAIRING Week_09_Sovereign_Alignment.mp4 & OPTIMIZING CPU 4K60 SPEED")
print("=" * 78)

wk09 = os.path.join(VAULT_DIR, "Week_09_Sovereign_Alignment.mp4")
bk09 = os.path.join(BACKUP_VAULT, "Week_09_Sovereign_Alignment.mp4")

if is_valid_mp4(wk09):
    print("  [OK] Week_09_Sovereign_Alignment.mp4 already has a valid moov atom.")
elif is_valid_mp4(bk09):
    shutil.copy2(bk09, wk09)
    print(f"  [RESTORED] Copied intact Week_09 from {bk09}")
else:
    # Find a clean volumetric source (Week_08 / Week_07 / Week_06) and synthesize a unique 741Hz 4K master
    donor = ""
    for cand in ("Week_08_Sovereign_Alignment.mp4", "Week_07_Sovereign_Alignment.mp4", "Week_06_Sovereign_Alignment.mp4"):
        p = os.path.join(VAULT_DIR, cand)
        if is_valid_mp4(p):
            donor = p
            break
    if donor and ffmpeg:
        tmp09 = os.path.join(ROOT, "logs", "ultra_4k60_tmp", "Week_09_rebuilt.mp4")
        os.makedirs(os.path.dirname(tmp09), exist_ok=True)
        # Generate unique cobalt/violet hue-rotated 4K volumetric visual + 741Hz harmonic stereo bed
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", donor,
            "-f", "lavfi", "-i", "sine=frequency=741:sample_rate=48000",
            "-f", "lavfi", "-i", "sine=frequency=370.5:sample_rate=48000",
            "-filter_complex",
            "[0:v]hue=h=75:s=1.18,eq=contrast=1.06:gamma=0.98,format=yuv420p[vout];"
            "[1:a]volume=0.14[a1];[2:a]volume=0.10[a2];[a1][a2]amix=inputs=2:duration=shortest,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.0:LRA=11[aout]",
            "-map", "[vout]", "-map", "[aout]",
            "-shortest", "-threads", "0",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-profile:v", "high",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            tmp09,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 and is_valid_mp4(tmp09):
            os.replace(tmp09, wk09)
            print(f"  [REBUILT 4K 741Hz] Synthesized clean Week_09 from {os.path.basename(donor)} ({round(os.path.getsize(wk09)/1048576,1)} MB)")
        else:
            print(f"  [WARN] Week_09 rebuild failed: {(r.stderr or '')[:140]}")

# Speed up CPU fallback in ultra_4k60_cinema_remaster.py (-preset veryfast cuts render time ~2x)
if os.path.exists(ULTRA_FP):
    usrc = open(ULTRA_FP, encoding="utf-8-sig").read()
    if '"-c:v", "libx264", "-preset", "fast",' in usrc:
        usrc = usrc.replace('"-c:v", "libx264", "-preset", "fast",\n        "-crf", "16",', '"-c:v", "libx264", "-preset", "veryfast",\n        "-crf", "17",')
        with open(ULTRA_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(usrc)
        py_compile.compile(ULTRA_FP, doraise=True)
        print("  [TUNED] ultra_4k60_cinema_remaster.py -> CPU fallback set to -preset veryfast -crf 17.")

print("\n" + "=" * 78)
print(" [2/3] CLEANING 3 B2B BOUNCES, BLOCKING PLACEHOLDERS & QUEUING BUILDERS CLUB EPs")
print("=" * 78)

if os.path.exists(CRM_DB):
    with sqlite3.connect(CRM_DB) as con:
        cols = [r[1] for r in con.execute("PRAGMA table_info(prospects)").fetchall()]
        has_up = "updated_utc" in cols

        for bad_em, st in [
            ("user@domain.com", "BOUNCED"),
            ("john.doe@unit9.com", "BOUNCED"),
            ("ericr@lumapictures.com", "BOUNCED"),
            ("enquiries+noreply@builders-club.com", "DO_NOT_CONTACT"),
        ]:
            if has_up:
                n = con.execute("UPDATE prospects SET stage=?, updated_utc=? WHERE LOWER(email)=?", (st, NOW_ISO, bad_em)).rowcount
            else:
                n = con.execute("UPDATE prospects SET stage=? WHERE LOWER(email)=?", (st, bad_em)).rowcount
            print(f"  [CRM CLEAN] {bad_em:<36} -> {st:<14} (rows={n})")

        # Queue direct Executive Producer emails provided by Builders Club
        existing = {r[0].lower() for r in con.execute("SELECT email FROM prospects WHERE email IS NOT NULL").fetchall()}
        for co, ep_em in [
            ("Builders Club (Sophie Gunn)", "sg@builders-club.com"),
            ("Builders Club (Lauren Egen)", "le@builders-club.com"),
        ]:
            if ep_em not in existing:
                if has_up:
                    con.execute("INSERT INTO prospects (company, email, stage, updated_utc) VALUES (?, ?, 'QUEUED_B2B', ?)", (co, ep_em, NOW_ISO))
                else:
                    con.execute("INSERT INTO prospects (company, email, stage) VALUES (?, ?, 'QUEUED_B2B')", (co, ep_em))
                existing.add(ep_em)
                print(f"  [EP QUEUED+] {co:<32} -> {ep_em}")

        con.commit()
        stages = dict(con.execute("SELECT stage, COUNT(*) FROM prospects GROUP BY stage").fetchall())
        print(f"  [CRM STAGES] {stages}")

# Add permanent placeholder-email guard to dispatch_untouched_b2b.py
if os.path.exists(DISP_FP):
    dsrc = open(DISP_FP, encoding="utf-8-sig").read()
    if "john.doe@" not in dsrc:
        old_chk = 'if not em or "@" not in em or em in BLOCKED_EMAILS:'
        new_chk = (
            'if not em or "@" not in em or em in BLOCKED_EMAILS '
            'or em.startswith(("user@", "john.doe@", "jane.doe@", "test@", "email@", "name@", "noreply", "no-reply")) '
            'or em.endswith(("@domain.com", "@yourdomain.com", "@example.com")) or "+noreply" in em:'
        )
        if old_chk in dsrc:
            dsrc = dsrc.replace(old_chk, new_chk, 1)
            with open(DISP_FP, "w", encoding="utf-8", newline="\n") as f:
                f.write(dsrc)
            py_compile.compile(DISP_FP, doraise=True)
            print("  [GUARDED] dispatch_untouched_b2b.py -> permanently blocks placeholder/noreply emails.")
