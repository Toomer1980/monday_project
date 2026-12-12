import os
import py_compile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A. Upgrade 4K Shorts overlay generator so all future renders show the full engagement bar
mvo_fp = os.path.join(ROOT, "modules", "master_visual_overhaul_4k.py")
if os.path.exists(mvo_fp):
    src = open(mvo_fp, encoding="utf-8-sig").read()
    if "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT" not in src:
        anchor = "    img.save(out_png)"
        bar_code = (
            '    # Full Engagement Reminder Bar (Safely inside Shorts/TikTok bottom margin)\n'
            '    d.rounded_rectangle((170, 3190, 1990, 3295), radius=48, fill=(5, 12, 28, 232), outline=(250, 204, 21, 220), width=4)\n'
            '    draw_centered_text(d, "LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT", 3218, load_font(44, bold=True), (250, 204, 21, 255), W, stroke_w=3)\n'
            '    img.save(out_png)'
        )
        # Apply to make_4k_vertical_reveal_png (last occurrence of img.save(out_png))
        idx = src.rfind(anchor)
        if idx != -1:
            src = src[:idx] + bar_code + src[idx + len(anchor):]
            with open(mvo_fp, "w", encoding="utf-8", newline="\n") as f:
                f.write(src)
            py_compile.compile(mvo_fp, doraise=True)
            print("  [UPGRADED] master_visual_overhaul_4k.py -> future 4K Shorts include LIKE|FOLLOW|SUBSCRIBE|SHARE|SAVE|COMMENT bar.")

# B. Upgrade master 24-asset YouTube rollout queue + TikTok/Reels captions with full engagement reminder
up_fp = os.path.join(ROOT, "modules", "upload_all_4k_master_queue.py")
if os.path.exists(up_fp):
    src = open(up_fp, encoding="utf-8-sig").read()
    changed = False
    if "SUPPORT THE SIGNAL: LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!" not in src:
        old_hdr = '    "------------------------------------------------------------\\n"\n    "ORACLE SYSTEMS LLC // OFFICIAL 4K STOREFRONT & COLLECTOR DROPS\\n"'
        new_hdr = (
            '    "============================================================\\n"\n'
            '    "SUPPORT THE SIGNAL: LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!\\n"\n'
            '    "============================================================\\n"\n'
            '    "ORACLE SYSTEMS LLC // OFFICIAL 4K STOREFRONT & COLLECTOR DROPS\\n"'
        )
        if old_hdr in src:
            src = src.replace(old_hdr, new_hdr, 1)
            changed = True
    if "LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT" not in src:
        src = src.replace("Tap the shop link to claim before the {cap} cap closes.", "Tap the shop link to claim before the {cap} cap closes. LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!")
        src = src.replace("Collector drops & 4K packs in bio.", "Collector drops & 4K packs in bio. LIKE, FOLLOW, SUBSCRIBE, SHARE, SAVE & COMMENT!")
        changed = True
    if changed:
        with open(up_fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(src)
        py_compile.compile(up_fp, doraise=True)
        print("  [UPGRADED] upload_all_4k_master_queue.py -> all future 4K YT uploads & TikTok/Reels captions include full engagement CTA.")
