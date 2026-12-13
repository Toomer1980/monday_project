import importlib
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INJ_FP = os.path.join(ROOT, "static", "apex_v5_inject.html")
MOD_INJ_FP = os.path.join(ROOT, "modules", "static", "apex_v5_inject.html")

if not os.path.exists(INJ_FP):
    print("  [ABORT] static/apex_v5_inject.html not found.")
    sys.exit(1)

html = open(INJ_FP, encoding="utf-8-sig").read()
changed = False

if "SOVEREIGN_APEX_V51" not in html:
    v51_addon = r'''
<!-- SOVEREIGN_APEX_V51 -->
<style>
#svCinemaModal {
  position: fixed; inset: 0; z-index: 10000; display: none;
  align-items: center; justify-content: center; padding: 18px;
  background: rgba(2, 4, 12, 0.88); backdrop-filter: blur(20px);
}
#svCinemaModal.open { display: flex; }
.sv-cinema-box {
  width: 100%; max-width: 960px; border-radius: 22px; overflow: hidden;
  background: rgba(6, 11, 24, 0.96); border: 1px solid rgba(56, 189, 248, 0.55);
  box-shadow: 0 36px 110px rgba(0, 0, 0, 0.9);
}
.sv-cinema-hdr {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 18px; border-bottom: 1px solid rgba(148, 163, 184, 0.2);
  font-size: 12px; font-weight: 800; letter-spacing: 0.12em; color: #7dd3fc;
}
.sv-cinema-frame { position: relative; width: 100%; padding-top: 56.25%; background: #000; }
.sv-cinema-frame iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
.sv-cinema-bar {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: 10px; padding: 14px 18px; background: rgba(2, 6, 23, 0.9);
}
</style>
<script>
(function() {
  if (window.__SV_APEX_V51__) return;
  window.__SV_APEX_V51__ = true;

  function bootV51() {
    if (!document.getElementById('svApexRoot')) { setTimeout(bootV51, 350); return; }

    // 1. Add Embedded 4K Cinema Theatre Modal so viewers never leave checkout
    var cm = document.createElement('div');
    cm.id = 'svCinemaModal';
    cm.innerHTML =
      '<div class="sv-cinema-box">' +
        '<div class="sv-cinema-hdr"><span>ORACLE SYSTEMS // 4K UHD 60FPS CINEMA SCREENING ROOM (432Hz)</span><button class="sv-pill-btn" id="svCinemaClose" type="button">CLOSE X</button></div>' +
        '<div class="sv-cinema-frame"><iframe id="svCinemaIframe" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe></div>' +
        '<div class="sv-cinema-bar">' +
          '<span style="font-size:12px;color:#fef08a;font-weight:700;">LIKE | FOLLOW | SUBSCRIBE | SHARE | SAVE | COMMENT</span>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;">' +
            '<button class="sv-btn-buy" id="svCinemaBuy49" type="button" style="flex:none;padding:9px 16px;">GET $49 4K PACK</button>' +
            '<button class="sv-btn-buy luxury" id="svCinemaBuy499" type="button" style="flex:none;padding:9px 16px;">LICENSE STUDIO VFX ($499)</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    document.body.appendChild(cm);

    function openCinema() {
      document.getElementById('svCinemaIframe').src = 'https://www.youtube.com/embed/GB62pokYJSs?autoplay=1&rel=0&vq=hd2160';
      cm.classList.add('open');
    }
    function closeCinema() {
      cm.classList.remove('open');
      document.getElementById('svCinemaIframe').src = '';
    }
    document.getElementById('svCinemaClose').addEventListener('click', closeCinema);
    cm.addEventListener('click', function(e) { if (e.target === cm) closeCinema(); });
    document.getElementById('svCinemaBuy49').addEventListener('click', function(e) {
      if (window.svApexCheckout) window.svApexCheckout('aura_4d_starter_pack', 1, e.currentTarget);
    });
    document.getElementById('svCinemaBuy499').addEventListener('click', function(e) {
      if (window.svApexCheckout) window.svApexCheckout('animation_studio_4d_pack', 1, e.currentTarget);
    });

    // Wire "Watch 4K Master" hero button to open embedded Theatre Modal
    document.querySelectorAll('a.sv-btn-ghost').forEach(function(a) {
      if ((a.getAttribute('href') || '').indexOf('youtu.be/GB62pokYJSs') !== -1) {
        a.addEventListener('click', function(ev) { ev.preventDefault(); openCinema(); });
      }
    });

    // 2. Add Shopify Store link & 1-Click Share button to Floating Dock
    var dock = document.getElementById('svApexDock');
    if (dock && !document.getElementById('svDockShareBtn')) {
      var shopA = document.createElement('a');
      shopA.href = 'https://d71auv-1c.myshopify.com';
      shopA.target = '_blank';
      shopA.rel = 'noopener';
      shopA.textContent = 'Shopify Merch';
      dock.appendChild(shopA);

      var shareBtn = document.createElement('a');
      shareBtn.id = 'svDockShareBtn';
      shareBtn.href = '#share';
      shareBtn.textContent = 'Share Store';
      shareBtn.addEventListener('click', function(ev) {
        ev.preventDefault();
        var u = window.location.origin + '/catalog';
        if (navigator.share) {
          navigator.share({ title: 'Oracle Systems // 4K 60fps & Fibonacci Drops', url: u }).catch(function(){});
        } else if (navigator.clipboard) {
          navigator.clipboard.writeText(u);
          shareBtn.textContent = 'Link Copied!';
          setTimeout(function() { shareBtn.textContent = 'Share Store'; }, 1600);
        }
      });
      dock.appendChild(shareBtn);
    }
  }
  bootV51();
})();
</script>
'''
    html = html + "\n" + v51_addon
    with open(INJ_FP, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    shutil.copy2(INJ_FP, MOD_INJ_FP)
    changed = True
    print("  [UPGRADED] Sovereign Apex V5 -> V5.1 (Embedded 4K Theatre + Shopify Cross-Link + 1-Click Share).")
else:
    print("  [OK] Sovereign Apex V5.1 already installed.")

# Verify local Flask still serves /catalog HTTP 200 with V5.1 marker
sys.path.insert(0, ROOT)
mod = importlib.import_module("modules.revenue_streams_hub")
tc = mod.app.test_client()
r = tc.get("/catalog")
body = r.get_data(as_text=True)
print(f"  [LOCAL VERIFY] /catalog -> HTTP {r.status_code} | V51={'SOVEREIGN_APEX_V51' in body} | Bytes={len(body)}")
if r.status_code != 200:
    sys.exit(1)
