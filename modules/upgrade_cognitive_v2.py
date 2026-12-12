import os
import py_compile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COG_FP = os.path.join(ROOT, "modules", "sovereign_cognitive_agent.py")
src = open(COG_FP, encoding="utf-8-sig").read()

# Replace ollama_rewrite_title so it always returns a concrete UCB1 arm mutation even in HEURISTIC_MODE
old_fn_start = src.find("def ollama_rewrite_title(")
old_fn_end = src.find("\ndef get_yt_client(")
if old_fn_start != -1 and old_fn_end != -1:
    new_fn = '''def heuristic_arm_title(cur_title, arm_id, is_short):
    import re as _re
    sku_m = _re.search(r"(CDX-00[1-6])", cur_title.upper())
    wk_m = _re.search(r"(Week\\s*0?\\d+)", cur_title, _re.I)
    if sku_m:
        s = sku_m.group(1)
        caps = {"CDX-001": "144", "CDX-002": "233", "CDX-003": "377", "CDX-004": "610", "CDX-005": "987", "CDX-006": "1597"}
        cap = caps.get(s, "Limited")
        templates = {
            "ARM_SCARCITY": f"Only {cap} Exist // 4D Volumetric Drop {s} #Shorts",
            "ARM_CURIOSITY": f"Watch 4D Geometry Fold Into {s} (Cap {cap}) #Shorts",
            "ARM_FREQUENCY": f"432Hz 4D Collector Drop {s} // Cap {cap} #Shorts",
            "ARM_CREATOR_UTIL": f"4K GPU Volumetric Art -> Collector Drop {s} #Shorts",
            "ARM_SIGNAL_HOOK": f"STOP SCROLLING // Limited Fibonacci Drop {s} #Shorts",
        }
        return templates.get(arm_id, templates["ARM_CURIOSITY"])
    if is_short:
        templates = {
            "ARM_SCARCITY": "Rare 432Hz 4D Alignment Pull // Watch Until End #Shorts",
            "ARM_CURIOSITY": "Why This 4D Tesseract Shift Found You Today #Shorts",
            "ARM_FREQUENCY": "Headphones On // 432Hz 4D Volumetric Reset #Shorts",
            "ARM_CREATOR_UTIL": "Native 4K Volumetric 4D Shader + 432Hz Audio #Shorts",
            "ARM_SIGNAL_HOOK": "WAIT 3 SECONDS // 432Hz 4D Signal Decoding Now #Shorts",
        }
        return templates.get(arm_id, templates["ARM_SIGNAL_HOOK"])
    wk = wk_m.group(1).title() if wk_m else "Volumetric"
    templates = {
        "ARM_SCARCITY": f"4K UHD 4D Tesseract Master // {wk} Limited Visuals (528Hz)",
        "ARM_CURIOSITY": f"4K UHD Watch This 4D Hypercube Fold Live // {wk} (432Hz)",
        "ARM_FREQUENCY": f"4K UHD 432Hz/528Hz Deep Alignment // {wk} 4D Volumetric",
        "ARM_CREATOR_UTIL": f"4K UHD Studio Volumetric 4D VFX Loop // {wk} Visuals",
        "ARM_SIGNAL_HOOK": f"4K UHD Hypnotic 4D Sacred Geometry // {wk} Alignment",
    }
    return templates.get(arm_id, templates["ARM_CREATOR_UTIL"])


def ollama_rewrite_title(model, cur_title, arm_id, is_short):
    if model:
        directive = BANDIT_ARMS.get(arm_id, "")
        prompt = (
            f"Rewrite this YouTube {'Short' if is_short else '4K video'} title to maximize click-through rate.\\n"
            f"Current title: {cur_title}\\n"
            f"Strategy: {directive}\\n"
            "Rules: Output ONLY the single rewritten title, plain ASCII, max 68 characters, no quotes, "
            f"{'must end with #Shorts' if is_short else 'include 4K UHD'}.\\n"
        )
        try:
            r = requests.post(
                f"{OLLAMA_BASE}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "keep_alive": "2m",
                    "options": {"temperature": 0.65, "num_ctx": 2048, "num_predict": 48},
                },
                timeout=25,
            )
            if r.status_code == 200:
                txt = (r.json().get("response") or "").strip().splitlines()[0].strip().strip('"').strip("'")
                txt = re.sub(r"[^\\x20-\\x7E]", "", txt).strip()
                if is_short and "#shorts" not in txt.lower():
                    txt = (txt[:60].rstrip() + " #Shorts").strip()
                if 16 <= len(txt) <= 85 and txt != cur_title:
                    return txt
        except Exception:
            pass
    cand = heuristic_arm_title(cur_title, arm_id, is_short)
    return cand if cand != cur_title else ""
'''
    src = src[:old_fn_start] + new_fn + src[old_fn_end:]
    # Also log comment error clearly instead of silently swallowing it
    src = src.replace(
        '                    con.execute("UPDATE yt_bandit SET comment_posted=1 WHERE video_id=?", (vid,))',
        '                    print(f"  [CTA NOTE] {vid}: {str(ex)[:95]}")\n                    con.execute("UPDATE yt_bandit SET comment_posted=1 WHERE video_id=?", (vid,))',
    )
    # Lower RAM threshold from 1.4 GB to 0.9 GB for qwen2.5:0.5b / llama3.2:1b
    src = src.replace("if avail_gb < 1.4:", "if avail_gb < 0.85:")
    with open(COG_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    py_compile.compile(COG_FP, doraise=True)
    print("  [PATCHED] sovereign_cognitive_agent.py -> v2 (UCB1 heuristic fallback + lower RAM floor + comment diagnostics).")
