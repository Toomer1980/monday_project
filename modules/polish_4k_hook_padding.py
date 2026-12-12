import os, py_compile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FP = os.path.join(ROOT, "modules", "master_visual_overhaul_4k.py")
if os.path.exists(FP):
    src = open(FP, encoding="utf-8-sig").read()
    old_ln = 'draw_centered_text(d, top_line, 530, load_font(148, bold=True), (250, 204, 21, 255), W, stroke_w=10)'
    new_ln = (
        'hf = load_font(148, bold=True)\n'
        '    for sz in (148, 134, 122, 110, 98):\n'
        '        cand = load_font(sz, bold=True)\n'
        '        if d.textbbox((0, 0), top_line, font=cand)[2] <= 1740:\n'
        '            hf = cand; break\n'
        '    draw_centered_text(d, top_line, 545, hf, (250, 204, 21, 255), W, stroke_w=9)'
    )
    if old_ln in src:
        src = src.replace(old_ln, new_ln, 1)
        with open(FP, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(FP, doraise=True)
        print("  [POLISHED] master_visual_overhaul_4k.py -> auto-fits hook headline cleanly inside glass card.")
