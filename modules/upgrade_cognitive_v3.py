import os
import py_compile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COG_FP = os.path.join(ROOT, "modules", "sovereign_cognitive_agent.py")
src = open(COG_FP, encoding="utf-8-sig").read()

if "cinema_mastering_pipeline.py" not in src:
    hook = '''    # Auto-master up to 2 pending current or newly added videos in 4K bt709 + -14 LUFS
    cm_fp = os.path.join(ROOT, "modules", "cinema_mastering_pipeline.py")
    if os.path.exists(cm_fp):
        subprocess.run([sys.executable, cm_fp, "--limit", "2"], cwd=ROOT, check=False)
    # Auto-run Wave 6 studio harvester whenever QUEUED_B2B drops below 15
    if os.path.exists(CRM_DB):
        with sqlite3.connect(CRM_DB) as _con:
            _q = _con.execute("SELECT COUNT(*) FROM prospects WHERE UPPER(stage)='QUEUED_B2B'").fetchone()[0]
        if _q < 15:
            w6_fp = os.path.join(ROOT, "modules", "b2b_wave6_studio_harvester.py")
            if os.path.exists(w6_fp):
                subprocess.run([sys.executable, w6_fp], cwd=ROOT, check=False)
'''
    target = "    yt_res = step1_youtube_bandit_and_view_fixer(model)"
    if target in src:
        src = src.replace(target, hook + "\n" + target, 1)
        src = src.replace("SOVEREIGNCORE COGNITIVE AUTOPILOT v1.0", "SOVEREIGNCORE COGNITIVE JUGGERNAUT v3.0")
        with open(COG_FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(COG_FP, doraise=True)
        print("  [UPGRADED] sovereign_cognitive_agent.py -> v3.0 (auto-masters all future content + auto-refills B2B queue).")
else:
    print("  [OK] sovereign_cognitive_agent.py already on v3.0.")
