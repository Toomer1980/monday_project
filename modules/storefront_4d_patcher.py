import os, py_compile, re, shutil, sys

pdir = sys.argv[1] if len(sys.argv) > 1 else os.getcwd(); bdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(pdir, "deliverables")
dp = os.path.join(pdir, "sovereign_daemon.py")
os.makedirs(bdir, exist_ok=True)
shutil.copy2(dp, os.path.join(bdir, "sovereign_daemon.py.bak"))

src = open(dp, "r", encoding="utf-8").read()
src = re.sub(r'\r?\n# === ORACLE_PORTAL_UPSELL_HOOK_START ===.*?# === ORACLE_PORTAL_UPSELL_HOOK_END ===\r?\n?', '\n', src, flags=re.DOTALL)
src = re.sub(r'\r?\n# === ORACLE_4D_STOREFRONT_HOOK_START ===.*?# === ORACLE_4D_STOREFRONT_HOOK_END ===\r?\n?', '\n', src, flags=re.DOTALL)

# Detect actual Flask app variable name (defaults to app)
m_app = re.search(r'(?m)^([A-Za-z_]\w*)\s*=\s*Flask\s*\(', src)
app_var = m_app.group(1) if m_app else "app"

hook = f'''
# === ORACLE_4D_STOREFRONT_HOOK_START ===
@{app_var}.before_request
def _oracle_handle_fast_cash_tiers():
    try:
        from flask import request as _req, redirect as _redir
        if _req.path in ("/go/assetpack15", "/go/vaultsub15"):
            import json as _j, os as _o, sqlite3 as _sq, datetime as _dt
            tier_key = _req.path.rsplit("/", 1)[-1]
            tpath = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "config", "stripe_new_tiers.json")
            target = "https://buy.stripe.com/eVq6oHgmt0Ex1OUfmZcQU05" if tier_key == "assetpack15" else "https://buy.stripe.com/aFa3cv3zH1IB65adeRcQU06"
            if _o.path.exists(tpath):
                td = _j.load(open(tpath, "r", encoding="utf-8"))
                if td.get(tier_key):
                    target = td[tier_key]
            udb = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "data", "utm_analytics.db")
            if _o.path.exists(udb):
                try:
                    c = _sq.connect(udb)
                    cols = [r[1] for r in c.execute("PRAGMA table_info(utm_clicks)").fetchall()]
                    vals_map = {{
                        "tier": tier_key,
                        "utm_source": _req.args.get("utm_source", "store_hero"),
                        "utm_medium": _req.args.get("utm_medium", "card"),
                        "utm_campaign": _req.args.get("utm_campaign", "fast_cash_v14"),
                        "target_url": target,
                        "ip": _req.remote_addr or "",
                        "user_agent": (_req.headers.get("User-Agent") or "")[:200],
                        "timestamp_utc": _dt.datetime.utcnow().isoformat() + "Z",
                        "created_utc": _dt.datetime.utcnow().isoformat() + "Z",
                        "clicked_at": _dt.datetime.utcnow().isoformat() + "Z",
                    }}
                    use_cols = [col for col in cols if col in vals_map]
                    if use_cols:
                        q = f"INSERT INTO utm_clicks ({{','.join(use_cols)}}) VALUES ({{','.join(['?']*len(use_cols))}})"
                        c.execute(q, [vals_map[col] for col in use_cols])
                        c.commit()
                    c.close()
                except Exception:
                    pass
            return _redir(target, code=302)
    except Exception:
        pass


@{app_var}.after_request
def _oracle_enhance_4d_store_and_portal(resp):
    try:
        from flask import request as _req
        import re as _re
        ct = (resp.content_type or "").lower()
        if resp.status_code != 200 or "text/html" not in ct:
            return resp
        if _req.path not in ("/store", "/portal"):
            return resp
        body = resp.get_data(as_text=True)

        if _req.path == "/store" and "oracle-4d-hero" not in body:
            hero = (
                '<style>'
                'body{{background:#050814 !important;color:#e2e8f0 !important;font-family:"Segoe UI",system-ui,sans-serif !important;}}'
                '#oracle-4d-hero{{max-width:1160px;margin:20px auto 26px auto;padding:28px 24px;'
                'background:radial-gradient(circle at 20% 20%,rgba(56,189,248,0.22),transparent 50%),'
                'radial-gradient(circle at 80% 30%,rgba(250,204,21,0.18),transparent 52%),'
                'linear-gradient(135deg,#070d1f 0%,#0f172a 55%,#091326 100%);'
                'border:1px solid rgba(56,189,248,0.45);border-radius:14px;box-shadow:0 0 36px rgba(14,165,233,0.18);}}'
                '.o4d-kicker{{color:#38bdf8;font-size:11px;letter-spacing:2px;font-weight:700;text-transform:uppercase;}}'
                '.o4d-title{{margin:8px 0 10px 0;font-size:32px;line-height:1.18;'
                'background:linear-gradient(90deg,#facc15,#38bdf8,#fef08a);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}'
                '.o4d-sub{{color:#cbd5e1;font-size:15px;max-width:820px;margin:0 0 22px 0;}}'
                '.o4d-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;}}'
                '.o4d-card{{background:rgba(15,23,42,0.90);border:1px solid rgba(250,204,21,0.35);border-radius:10px;padding:16px;'
                'display:flex;flex-direction:column;justify-content:space-between;}}'
                '.o4d-card.featured{{border:1.5px solid #38bdf8;box-shadow:0 0 22px rgba(56,189,248,0.22);}}'
                '.o4d-price{{font-size:24px;font-weight:800;color:#facc15;margin:6px 0;}}'
                '.o4d-desc{{font-size:13px;color:#94a3b8;margin:0 0 14px 0;line-height:1.45;}}'
                '.o4d-btn{{display:block;text-align:center;padding:10px 14px;border-radius:7px;font-weight:700;text-decoration:none;color:#050814;'
                'background:linear-gradient(90deg,#facc15,#38bdf8);}}'
                '.o4d-btn.alt{{background:linear-gradient(90deg,#0284c7,#059669);color:#f8fafc;}}'
                '</style>'
                '<section id="oracle-4d-hero">'
                '<div class="o4d-kicker">ORACLE SYSTEMS LLC // 4D TESSERACT &amp; MOBIUS QUANTUM ARCHITECTURE</div>'
                '<h1 class="o4d-title">Autonomous 4D Media, Precision Readings &amp; Sovereign AI Compute</h1>'
                '<p class="o4d-sub">Stripe-verified checkout with instant automated fulfillment, recurring member vault access, and turnkey enterprise compute.</p>'
                '<div class="o4d-grid">'
                '<div class="o4d-card"><div><div class="o4d-kicker">INSTANT PACK // CREATOR</div><div class="o4d-price">$15</div>'
                '<p class="o4d-desc">4D Tesseract &amp; Mobius Creator Asset Pack: seamless 16:9 + 9:16 loops &amp; 3D thumbnails (commercial license).</p></div>'
                '<a class="o4d-btn" href="/go/assetpack15?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Download Pack ($15)</a></div>'
                '<div class="o4d-card featured"><div><div class="o4d-kicker">RECURRING // MEMBER VAULT</div><div class="o4d-price">$15/mo</div>'
                '<p class="o4d-desc">Monthly Sovereign 4D Vault: unlimited 30-min transmissions, ad-free 432Hz audio &amp; member priority access.</p></div>'
                '<a class="o4d-btn" href="/go/vaultsub15?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Join 4D Vault ($15/mo)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">TIER 1 // STARTER</div><div class="o4d-price">$29</div>'
                '<p class="o4d-desc">Starter Portal Access with immediate digital delivery and verified member vault entry.</p></div>'
                '<a class="o4d-btn" href="/go/tier29?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Unlock Starter ($29)</a></div>'
                '<div class="o4d-card featured"><div><div class="o4d-kicker">MOST POPULAR // 4D AURA</div><div class="o4d-price">$49</div>'
                '<p class="o4d-desc">Custom personalized 3D/4K 4D Tesseract &amp; Mobius Aura Reading MP4 rendered with your name &amp; focus.</p></div>'
                '<a class="o4d-btn" href="/go/auravideo49?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Order 4D Aura ($49)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">CREATOR STACK</div><div class="o4d-price">$1,500</div>'
                '<p class="o4d-desc">Full Oracle Systems Storefront Bundle: autonomous 52-week 4D video pipeline, Stripe automation &amp; CRM.</p></div>'
                '<a class="o4d-btn alt" href="/go/fullstorefront?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Deploy Full Bundle ($1,500)</a></div>'
                '<div class="o4d-card"><div><div class="o4d-kicker">ENTERPRISE HARDWARE</div><div class="o4d-price">$49,999</div>'
                '<p class="o4d-desc">Dedicated Turnkey Pro_Node AI infrastructure (50% ACH Milestone 1 deposit / zero SaaS lock-in).</p></div>'
                '<a class="o4d-btn alt" href="/go/pro_node?utm_source=store_hero&utm_medium=card&utm_campaign=store_v14">Reserve Pro_Node ($49,999)</a></div>'
                '</div></section>'
            )
            if _re.search(r'<body[^>]*>', body, flags=_re.IGNORECASE):
                body = _re.sub(r'(<body[^>]*>)', r'\1' + hero, body, count=1, flags=_re.IGNORECASE)
            else:
                body = hero + body
            resp.set_data(body)

        if _req.path == "/portal" and "oracle-portal-upsell" not in body and "</body>" in body.lower():
            banner = (
                '<div id="oracle-portal-upsell" style="max-width:780px;margin:24px auto;padding:22px;'
                'background:linear-gradient(135deg,#070d1f,#111827);border:1.5px solid #f59e0b;border-radius:12px;'
                'box-shadow:0 0 28px rgba(245,158,11,0.18);font-family:sans-serif;color:#f8fafc;text-align:center;">'
                '<div style="color:#38bdf8;font-size:12px;letter-spacing:2px;font-weight:bold;">VERIFIED MEMBER UPGRADE // ORACLE SYSTEMS LLC</div>'
                '<h3 style="margin:8px 0;color:#facc15;">Unlock the $15/mo 4D Vault, $1,500 Full Bundle, or Enterprise Pro_Node</h3>'
                '<a href="/go/vaultsub15?utm_source=portal_upsell&utm_medium=banner&utm_campaign=vault_sub" target="_blank" rel="noopener" '
                'style="display:inline-block;margin:6px;padding:10px 16px;background:#f59e0b;color:#050814;text-decoration:none;border-radius:7px;font-weight:bold;">Join 4D Vault ($15/mo)</a>'
                '<a href="/go/fullstorefront?utm_source=portal_upsell&utm_medium=banner&utm_campaign=member_upgrade" target="_blank" rel="noopener" '
                'style="display:inline-block;margin:6px;padding:10px 16px;background:#059669;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Full Storefront ($1,500)</a>'
                '<a href="/go/pro_node?utm_source=portal_upsell&utm_medium=banner&utm_campaign=enterprise_upgrade" target="_blank" rel="noopener" '
                'style="display:inline-block;margin:6px;padding:10px 16px;background:#0284c7;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;">Pro_Node ($49,999)</a>'
                '</div></body>'
            )
            body = _re.sub(r'</body>', banner, body, count=1, flags=_re.IGNORECASE)
            resp.set_data(body)
    except Exception:
        pass
    return resp
# === ORACLE_4D_STOREFRONT_HOOK_END ===
'''

# Insert BEFORE the earliest server startup anchor (if __name__, .run(, or serve()
anchors = [
    re.search(r'(?m)^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src),
    re.search(r'(?m)^[ \t]*' + re.escape(app_var) + r'\.run\s*\(', src),
    re.search(r'(?m)^[ \t]*socketio\.run\s*\(', src),
    re.search(r'(?m)^[ \t]*serve\s*\(', src),
]
valid = [m.start() for m in anchors if m]
if valid:
    idx = min(valid)
    src = src[:idx] + "\n" + hook + "\n" + src[idx:]
else:
    src = src.rstrip() + "\n" + hook + "\n"

open(dp, "w", encoding="utf-8", newline="").write(src)
py_compile.compile(dp, doraise=True)
print(f"[PASS] Patched sovereign_daemon.py (app='{app_var}', anchor_pos={min(valid) if valid else 'EOF'})")