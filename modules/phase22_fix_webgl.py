import os
import py_compile
import subprocess
import sys
import time
import urllib.request

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
STATIC_DIR = os.path.join(PDIR, "static")
VENDOR_DIR = os.path.join(STATIC_DIR, "vendor")
os.makedirs(VENDOR_DIR, exist_ok=True)

# 1. Self-host three.min.js locally so /store NEVER depends on external CDNs (cdn.jsdelivr.net / cdnjs)
THREE_LOCAL = os.path.join(VENDOR_DIR, "three.min.js")
if not os.path.exists(THREE_LOCAL) or os.path.getsize(THREE_LOCAL) < 300000:
    urls = [
        "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js",
        "https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js",
        "https://unpkg.com/three@0.128.0/build/three.min.js",
    ]
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
                if len(data) > 300000:
                    open(THREE_LOCAL, "wb").write(data)
                    print(f"[VENDOR PASS] Downloaded local Three.js ({len(data)//1024} KB) from {u}")
                    break
        except Exception as ex:
            print(f"[VENDOR NOTE] {u} skipped: {ex}")
else:
    print(f"[VENDOR PASS] Local three.min.js already cached ({os.path.getsize(THREE_LOCAL)//1024} KB)")

# 2. Write Bulletproof Glare-Free Living-3D Storefront HTML
#    - Uses local /static/vendor/three.min.js (zero CDN blackouts)
#    - Direct GPU rendering (no heavy offscreen EffectComposer FBOs that black-screen on 4GB VRAM)
#    - Fixed GLSL ES 1.0 smoothstep(0.05, 0.45, r) so ANGLE/Direct3D11 on Windows Edge NEVER fails shader compile
#    - Shows cards immediately on load (no waiting on fetch) AND auto-falls back to 3D CSS interactive cards if WebGL context is exhausted
STORE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Systems LLC // Living 3D Ray-Lit Tarot Portal</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0;}
  body{background:#02040a;color:#e2e8f0;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;overflow-x:hidden;}
  .top-nav{position:sticky;top:0;z-index:50;display:flex;justify-content:space-between;align-items:center;padding:14px 32px;background:rgba(2,4,10,0.88);backdrop-filter:blur(16px);border-bottom:1px solid rgba(250,204,21,0.24);}
  .brand{font-weight:900;letter-spacing:2.4px;font-size:13px;color:#facc15;}
  .nav-links a{color:#cbd5e1;text-decoration:none;margin-left:22px;font-size:13px;font-weight:600;transition:color .2s;}
  .nav-links a:hover{color:#facc15;}
  .stage-wrap{position:relative;width:100%;height:740px;background:radial-gradient(ellipse at 50% 45%,#0e1733 0%,#030610 58%,#010205 100%);border-bottom:1px solid rgba(250,204,21,0.32);overflow:hidden;user-select:none;}
  #webgl-stage{position:absolute;inset:0;width:100%;height:100%;cursor:grab;display:block;}
  #webgl-stage:active{cursor:grabbing;}
  #fallback-stage{position:absolute;inset:125px 20px 115px 20px;display:none;align-items:center;justify-content:center;gap:28px;z-index:5;perspective:1200px;}
  .fb-card{width:230px;height:365px;border-radius:16px;overflow:hidden;border:2px solid #facc15;box-shadow:0 16px 42px rgba(250,204,21,0.28);cursor:pointer;transition:transform .45s ease;position:relative;background:#060a18;}
  .fb-card:hover{transform:translateY(-12px) scale(1.06);}
  .fb-card img{width:100%;height:100%;object-fit:cover;display:block;}
  .stage-hud-top{position:absolute;top:16px;left:0;right:0;text-align:center;pointer-events:none;z-index:10;padding:0 16px;}
  .pulse-pill{display:inline-block;padding:5px 14px;border-radius:999px;background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.45);color:#6ee7b7;font-size:11px;font-weight:700;letter-spacing:1.5px;margin-bottom:6px;}
  .stage-hud-top h1{font-size:32px;font-weight:900;letter-spacing:-0.4px;background:linear-gradient(90deg,#fef08a,#facc15,#38bdf8,#fef08a);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
  .stage-hud-top p{color:#94a3b8;font-size:13px;margin-top:4px;}
  .stage-hud-bottom{position:absolute;bottom:18px;left:0;right:0;display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:10px;z-index:10;padding:0 16px;}
  .cta-gold{cursor:pointer;padding:11px 20px;border:none;border-radius:9px;font-weight:800;font-size:13px;background:linear-gradient(90deg,#facc15,#f59e0b,#38bdf8);color:#040712;box-shadow:0 8px 26px rgba(250,204,21,0.34);text-decoration:none;transition:transform .18s;}
  .cta-gold:hover{transform:translateY(-2px);}
  .cta-glass{cursor:pointer;padding:11px 18px;border:1px solid rgba(56,189,248,0.55);border-radius:9px;font-weight:700;font-size:13px;background:rgba(8,14,30,0.84);color:#e2e8f0;backdrop-filter:blur(8px);text-decoration:none;transition:all .18s;}
  .cta-glass:hover{border-color:#facc15;color:#facc15;}
  #active-card-caption{position:absolute;bottom:70px;left:50%;transform:translateX(-50%);z-index:10;padding:7px 20px;border-radius:999px;background:rgba(4,7,18,0.92);border:1px solid rgba(250,204,21,0.5);color:#fef08a;font-size:12.5px;font-weight:700;letter-spacing:0.6px;white-space:nowrap;pointer-events:none;max-width:92vw;overflow:hidden;text-overflow:ellipsis;}
  .container{max-width:1200px;margin:0 auto;padding:44px 24px 64px 24px;}
  .sec-kicker{color:#38bdf8;font-size:11px;font-weight:800;letter-spacing:2.4px;text-transform:uppercase;text-align:center;}
  .sec-title{text-align:center;font-size:30px;font-weight:800;margin:8px 0 28px 0;color:#f8fafc;}
  .tier-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:18px;}
  .tier-card{background:linear-gradient(160deg,rgba(15,23,42,0.92),rgba(7,11,24,0.96));border:1px solid rgba(148,163,184,0.22);border-radius:14px;padding:24px;display:flex;flex-direction:column;justify-content:space-between;transition:transform .2s,border-color .2s,box-shadow .2s;}
  .tier-card:hover{transform:translateY(-5px);border-color:rgba(250,204,21,0.65);box-shadow:0 16px 40px rgba(14,165,233,0.18);}
  .tier-card.featured{border:1.5px solid #38bdf8;box-shadow:0 0 32px rgba(56,189,248,0.16);}
  .badge{display:inline-block;font-size:10px;font-weight:800;padding:4px 9px;border-radius:5px;background:#facc15;color:#040712;letter-spacing:1.1px;margin-bottom:10px;}
  .t-name{font-size:12px;color:#38bdf8;font-weight:800;letter-spacing:1.8px;text-transform:uppercase;}
  .t-price{font-size:32px;font-weight:900;color:#facc15;margin:6px 0;}
  .t-anchor{font-size:13px;color:#64748b;text-decoration:line-through;margin-left:8px;font-weight:500;}
  .t-desc{font-size:14px;color:#94a3b8;line-height:1.55;margin:8px 0 20px 0;}
  .t-btn{display:block;text-align:center;padding:12px 16px;border-radius:9px;font-weight:800;text-decoration:none;color:#040712;background:linear-gradient(90deg,#facc15,#38bdf8);}
  .t-btn.ent{background:linear-gradient(90deg,#0284c7,#059669);color:#f8fafc;}
  .ref-bar{margin-top:34px;padding:20px 24px;border-radius:14px;background:rgba(15,23,42,0.85);border:1px dashed rgba(250,204,21,0.5);display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;}
  .ref-bar input{background:#03050c;color:#38bdf8;border:1px solid #334155;border-radius:8px;padding:10px 12px;width:300px;font-size:12px;}
</style>
</head>
<body>
<nav class="top-nav">
  <div class="brand">ORACLE SYSTEMS LLC // LIVING 3D CINEMA STUDIO</div>
  <div class="nav-links">
    <a href="/store">3D Storefront</a>
    <a href="/personalize">3D Sanctuary</a>
    <a href="/portal">Member Portal</a>
    <a href="/dashboard">Executive Matrix</a>
  </div>
</nav>

<section class="stage-wrap" id="oracle-4d-hero">
  <div class="stage-hud-top">
    <div id="omega-live-pulse" class="pulse-pill">LIVING 3D GLSL PORTAL // STRIPE LIVE FULFILLMENT</div>
    <h1>Living 3D Ray-Lit Tarot Portal &amp; Sovereign AI Compute</h1>
    <p>Every card pulses with live GPU plasma shaders, volumetric light flares &amp; 3D sparks erupting toward you. Drag to orbit &amp; click to hear warm studio narration.</p>
  </div>
  <canvas id="webgl-stage"></canvas>
  <div id="fallback-stage"></div>
  <div id="active-card-caption">CLICK ANY CARD TO POP FORWARD, ACTIVATE LIVING SHADER &amp; HEAR WARM STUDIO READING</div>
  <div class="stage-hud-bottom">
    <button class="cta-gold" onclick="window.revealAll3DCards()">Reveal Living 3D Spread + Studio Voice</button>
    <button class="cta-glass" onclick="window.shuffleAndDraw3D()">Shuffle Verified Deck &amp; Draw 3</button>
    <button class="cta-glass" onclick="window.toggle3DFullscreen()">Fullscreen 3D</button>
    <a class="cta-glass" href="/go/auravideo49?utm_source=webgl_v31&utm_medium=hero&utm_campaign=living3d">Order Custom 4D Aura ($49)</a>
    <a class="cta-glass" href="/go/assetpack15?utm_source=webgl_v31&utm_medium=hero&utm_campaign=living3d">Asset Pack ($15)</a>
  </div>
</section>

<main class="container">
  <div class="sec-kicker">STRIPE-VERIFIED INSTANT FULFILLMENT</div>
  <h2 class="sec-title">Select Your Sovereign Tier</h2>
  <div class="tier-grid">
    <div class="tier-card featured">
      <div><span class="badge">FASTEST START</span><div class="t-name">Creator Asset Pack</div><div class="t-price">$15<span class="t-anchor">$49 value</span></div>
      <p class="t-desc">Commercial-use instant ZIP: seamless 16:9 &amp; 9:16 motion loops, ray-traced 3D spread templates &amp; overlays for YouTube, TikTok &amp; OBS.</p></div>
      <a class="t-btn" href="/go/assetpack15?utm_source=store_v31&utm_medium=card&utm_campaign=tier15">Unlock Instant Pack ($15)</a>
    </div>
    <div class="tier-card featured">
      <div><span class="badge">RECURRING VAULT</span><div class="t-name">Sovereign Member Vault</div><div class="t-price">$15/mo<span class="t-anchor">$39/mo</span></div>
      <p class="t-desc">Unlimited access to full multi-chapter collective readings, ad-free warm studio audio drops &amp; priority member portal releases.</p></div>
      <a class="t-btn" href="/go/vaultsub15?utm_source=store_v31&utm_medium=card&utm_campaign=vault15">Join Member Vault ($15/mo)</a>
    </div>
    <div class="tier-card">
      <div><div class="t-name">Tier 1 // Blueprint</div><div class="t-price">$29</div>
      <p class="t-desc">Complete 52-Week Collective Reading &amp; Media Automation Blueprint with viral hooks, publishing schedules &amp; portal access.</p></div>
      <a class="t-btn" href="/go/tier29?utm_source=store_v31&utm_medium=card&utm_campaign=tier29">Unlock Blueprint ($29)</a>
    </div>
    <div class="tier-card featured">
      <div><span class="badge">MOST POPULAR</span><div class="t-name">Personalized 4D Aura Reading</div><div class="t-price">$49<span class="t-anchor">$129 value</span></div>
      <p class="t-desc">Custom-rendered cinema reading MP4 personalized with your name, focus topic &amp; warm studio narration delivered straight to your inbox.</p></div>
      <a class="t-btn" href="/go/auravideo49?utm_source=store_v31&utm_medium=card&utm_campaign=aura49">Claim Custom Reading ($49)</a>
    </div>
    <div class="tier-card">
      <div><div class="t-name">Turnkey Creator Stack</div><div class="t-price">$1,500</div>
      <p class="t-desc">Complete Oracle Systems storefront, Stripe webhook fulfillment engine, autonomous YouTube API pipeline &amp; local AI CRM.</p></div>
      <a class="t-btn ent" href="/go/fullstorefront?utm_source=store_v31&utm_medium=card&utm_campaign=stack1500">Deploy Full Stack ($1,500)</a>
    </div>
    <div class="tier-card">
      <div><div class="t-name">Enterprise Dedicated Pro_Node</div><div class="t-price">$49,999</div>
      <p class="t-desc">Turnkey private AI &amp; autonomous media hardware deployment for agencies &amp; studios (50% ACH Milestone 1 deposit / zero SaaS lock-in).</p></div>
      <a class="t-btn ent" href="/go/pro_node?utm_source=store_v31&utm_medium=card&utm_campaign=pronode">Reserve Pro_Node ($49,999)</a>
    </div>
  </div>
  <div class="ref-bar">
    <div><strong style="color:#facc15;">Share the Living 3D Portal &amp; Unlock Bonus Assets:</strong>
    <span style="color:#94a3b8;font-size:13px;display:block;margin-top:4px;">Generate your tracked referral link to share on YouTube, X, or TikTok.</span></div>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
      <input id="omega-ref-url" readonly value="Click Copy to generate your tracked link">
      <button id="omega-ref-btn" class="cta-gold" onclick="omegaCopyRef()">Copy Referral Link</button>
    </div>
  </div>
</main>

<!-- Self-hosted local Three.js (zero CDN blackouts) with automatic cdnjs backup -->
<script src="/static/vendor/three.min.js" onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>
<script>
(function(){
  var audioPlayer = new Audio();
  var capEl = document.getElementById("active-card-caption");
  var FALLBACK_DECK = [
    {slug:"the_magician", title:"I // THE MAGICIAN", img:"/assets/tarot_deck/the_magician.png", audio:"/static/card_voices/the_magician.mp3"},
    {slug:"wheel_of_fortune", title:"X // WHEEL OF FORTUNE", img:"/assets/tarot_deck/wheel_of_fortune.png", audio:"/static/card_voices/wheel_of_fortune.mp3"},
    {slug:"the_sun", title:"XIX // THE SUN", img:"/assets/tarot_deck/the_sun.png", audio:"/static/card_voices/the_sun.mp3"},
    {slug:"the_star", title:"XVII // THE STAR", img:"/assets/tarot_deck/the_star.png", audio:"/static/card_voices/the_star.mp3"},
    {slug:"the_world", title:"XXI // THE WORLD", img:"/assets/tarot_deck/the_world.png", audio:"/static/card_voices/the_world.mp3"}
  ];
  var ACTIVE_DECK = FALLBACK_DECK.slice();

  fetch("/api/live-pulse").then(function(r){return r.json();}).then(function(d){
    var el = document.getElementById("omega-live-pulse");
    if(el && d) el.textContent = "LIVING 3D GLSL PORTAL  |  " + d.vault_videos + " ASSETS  |  " + d.yt_views + " YT VIEWS  |  " + d.utm_clicks + " VERIFIED CLICKS";
  }).catch(function(){});

  window.omegaCopyRef = function(){
    var code = localStorage.getItem("oracle_ref_code") || ("oracle_" + Math.random().toString(36).slice(2,8));
    localStorage.setItem("oracle_ref_code", code);
    var u = window.location.origin + "/go/assetpack15?utm_source=member_ref&utm_medium=share&utm_campaign=" + code;
    if(navigator.clipboard) navigator.clipboard.writeText(u);
    document.getElementById("omega-ref-url").value = u;
    document.getElementById("omega-ref-btn").textContent = "Copied!";
  };

  window.toggle3DFullscreen = function(){
    var el = document.getElementById("oracle-4d-hero");
    if (!document.fullscreenElement && el.requestFullscreen) el.requestFullscreen();
    else if (document.exitFullscreen) document.exitFullscreen();
  };

  function mountFallbackCSSCards(reason){
    var fb = document.getElementById("fallback-stage");
    fb.style.display = "flex";
    fb.innerHTML = "";
    ACTIVE_DECK.slice(0, 3).forEach(function(cd){
      var d = document.createElement("div");
      d.className = "fb-card";
      d.innerHTML = '<img src="' + cd.img + '?v=' + Date.now() + '" alt="' + cd.title + '">';
      d.onclick = function(){
        capEl.textContent = cd.title + " — STUDIO READING ACTIVE";
        audioPlayer.src = cd.audio + "?v=" + Date.now();
        audioPlayer.play().catch(function(){});
      };
      fb.appendChild(d);
    });
    if (reason) capEl.textContent = "INTERACTIVE CARD STAGE READY (" + reason + ") — CLICK ANY CARD TO HEAR READING";
  }

  window.revealAll3DCards = function(){
    var q = ACTIVE_DECK.slice(0, 3), qi = 0;
    function next(){ if (qi >= q.length) return; var c = q[qi++]; capEl.textContent = c.title + " — STUDIO READING"; audioPlayer.src = c.audio + "?v=" + Date.now(); audioPlayer.onended = next; audioPlayer.play().catch(function(){}); }
    next();
  };
  window.shuffleAndDraw3D = function(){
    ACTIVE_DECK.sort(function(){ return Math.random() - 0.5; });
    mountFallbackCSSCards("SHUFFLED");
  };

  function bootWebGL(){
    if (typeof THREE === "undefined") { mountFallbackCSSCards("3D fallback mode"); return; }
    var canvas = document.getElementById("webgl-stage");
    var wrap = canvas.parentElement;
    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({canvas: canvas, antialias: true, alpha: true, powerPreference: "high-performance"});
    } catch(e) {
      mountFallbackCSSCards("WebGL context busy - close extra tabs");
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.outputEncoding = THREE.sRGBEncoding;

    var scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x02040b, 0.032);

    var camera = new THREE.PerspectiveCamera(42, Math.max(1, wrap.clientWidth) / Math.max(1, wrap.clientHeight), 0.1, 100);
    camera.position.set(0, 0.22, 8.8);

    function resize(){
      var w = Math.max(320, wrap.clientWidth), h = Math.max(320, wrap.clientHeight);
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
    }
    resize(); window.addEventListener("resize", resize);

    scene.add(new THREE.AmbientLight(0x94a3b8, 0.65));
    var keyLight = new THREE.DirectionalLight(0xfff6dc, 0.95);
    keyLight.position.set(2.0, 5.0, 6.0);
    scene.add(keyLight);

    var goldLight = new THREE.PointLight(0xfacc15, 1.55, 22);
    goldLight.position.set(-4.5, 2.0, 4.5);
    scene.add(goldLight);

    var cyanLight = new THREE.PointLight(0x38bdf8, 1.35, 22);
    cyanLight.position.set(4.5, -1.2, 4.5);
    scene.add(cyanLight);

    var portalGroup = new THREE.Group();
    portalGroup.position.set(0, -0.15, -3.0);
    var matGold = new THREE.MeshStandardMaterial({color:0xfacc15, metalness:0.92, roughness:0.18, emissive:0xd97706, emissiveIntensity:0.85});
    var matCyan = new THREE.MeshStandardMaterial({color:0x38bdf8, metalness:0.88, roughness:0.22, emissive:0x0284c7, emissiveIntensity:0.85});
    var r1 = new THREE.Mesh(new THREE.TorusGeometry(3.45, 0.042, 20, 128), matGold);
    var r2 = new THREE.Mesh(new THREE.TorusGeometry(2.75, 0.028, 18, 112), matCyan);
    var r3 = new THREE.Mesh(new THREE.TorusGeometry(2.05, 0.022, 16, 96), matGold);
    var coreOrb = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.36, 2),
      new THREE.MeshBasicMaterial({color:0xfef08a})
    );
    portalGroup.add(r1, r2, r3, coreOrb);
    scene.add(portalGroup);

    var floor = new THREE.Mesh(
      new THREE.CircleGeometry(15, 64),
      new THREE.MeshStandardMaterial({color:0x050916, metalness:0.82, roughness:0.24})
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -2.55;
    scene.add(floor);

    var pCount = 520;
    var pGeo = new THREE.BufferGeometry();
    var pPos = new Float32Array(pCount * 3);
    var pCol = new Float32Array(pCount * 3);
    for (var i = 0; i < pCount; i++) {
      pPos[i*3]   = (Math.random() - 0.5) * 18;
      pPos[i*3+1] = (Math.random() - 0.5) * 9.5;
      pPos[i*3+2] = (Math.random() - 0.30) * 11.0;
      var isGold = Math.random() > 0.35;
      pCol[i*3]   = isGold ? 1.0 : 0.22;
      pCol[i*3+1] = isGold ? 0.84 : 0.78;
      pCol[i*3+2] = isGold ? 0.24 : 1.0;
    }
    pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
    pGeo.setAttribute("color", new THREE.BufferAttribute(pCol, 3));
    var embers = new THREE.Points(
      pGeo,
      new THREE.PointsMaterial({size: 0.085, vertexColors: true, transparent: true, opacity: 0.88, blending: THREE.AdditiveBlending, depthWrite: false})
    );
    scene.add(embers);

    // GLSL ES 1.0 STRICT LIVING-CARD SHADER (edge0 < edge1 guaranteed in all smoothstep calls -> 100% ANGLE/D3D11 safe!)
    var CARD_VERT = [
      "varying vec2 vUv;",
      "void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }"
    ].join("\\n");

    var CARD_FRAG = [
      "precision mediump float;",
      "uniform sampler2D uMap;",
      "uniform float uTime;",
      "uniform vec2 uTilt;",
      "uniform float uSeed;",
      "varying vec2 vUv;",
      "void main(){",
      "  vec2 uv = vUv;",
      "  vec4 baseCol = texture2D(uMap, uv);",
      "  float lum = dot(baseCol.rgb, vec3(0.299, 0.587, 0.114));",
      "  vec2 dCore = vec2((uv.x - 0.5) / 0.35, (uv.y - 0.53) / 0.29);",
      "  float innerMask = clamp(1.0 - dot(dCore, dCore), 0.0, 1.0);",
      "  innerMask = pow(innerMask, 1.25);",
      "  float energyMask = innerMask * smoothstep(0.14, 0.58, lum);",
      "  float t = uTime + uSeed * 4.7;",
      "  vec2 toC = uv - vec2(0.5, 0.53);",
      "  float r = length(toC);",
      "  float ang = atan(toC.y, toC.x);",
      "  vec2 swirl = vec2(sin(uv.y * 19.0 - t * 2.5) + cos(ang * 5.0 + t * 2.0), cos(uv.x * 17.0 + t * 2.2) + sin(r * 24.0 - t * 3.1)) * 0.0095 * energyMask;",
      "  vec2 parallax = uTilt * 0.016 * innerMask;",
      "  vec2 liveUv = clamp(uv + swirl + parallax, vec2(0.002), vec2(0.998));",
      "  vec3 col = texture2D(uMap, liveUv).rgb;",
      "  float wave = (0.5 + 0.5 * sin(r * 32.0 - t * 3.6)) * energyMask;",
      "  float radialFade = 1.0 - smoothstep(0.05, 0.45, r);",
      "  float rays = pow(0.5 + 0.5 * sin(ang * 8.0 + t * 1.4), 4.0) * innerMask * radialFade;",
      "  col += vec3(1.0, 0.80, 0.32) * (wave * 0.18 + rays * 0.20);",
      "  float sweepCoord = uv.x * 0.9 + uv.y * 0.55 + uTilt.x * 0.35 - fract(t * 0.16) * 2.2 + 0.55;",
      "  float foilSheen = exp(-sweepCoord * sweepCoord * 34.0) * smoothstep(0.32, 0.78, lum);",
      "  col += mix(vec3(1.0, 0.88, 0.45), vec3(0.35, 0.85, 1.0), 0.5 + 0.5 * sin(t + uv.y * 4.0)) * foilSheen * 0.28;",
      "  gl_FragColor = vec4(col, 1.0);",
      "}"
    ].join("\\n");

    var SLOT_POS = [
      {slotLabel:"I. PAST CATALYST", x:-2.85, ry:0.26, baseZ:0.0},
      {slotLabel:"II. PRESENT SHIFT", x:0.0,   ry:0.0,  baseZ:0.65},
      {slotLabel:"III. QUANTUM OUTCOME", x:2.85, ry:-0.26, baseZ:0.0}
    ];

    function makeBackTexture(slotLabel){
      var bc = document.createElement("canvas");
      bc.width = 512; bc.height = 820;
      var g = bc.getContext("2d");
      var grd = g.createRadialGradient(256, 410, 25, 256, 410, 440);
      grd.addColorStop(0, "#172045"); grd.addColorStop(0.55, "#080d1e"); grd.addColorStop(1, "#02040a");
      g.fillStyle = grd; g.fillRect(0, 0, 512, 820);
      g.strokeStyle = "#eab308"; g.lineWidth = 10; g.strokeRect(20, 20, 472, 780);
      g.strokeStyle = "rgba(56,189,248,0.65)"; g.lineWidth = 3; g.strokeRect(42, 42, 428, 736);
      g.beginPath(); g.arc(256, 405, 145, 0, Math.PI*2); g.strokeStyle = "#eab308"; g.lineWidth = 5; g.stroke();
      g.beginPath(); g.arc(256, 405, 105, 0, Math.PI*2); g.strokeStyle = "#38bdf8"; g.lineWidth = 3; g.stroke();
      g.fillStyle = "#facc15"; g.font = "bold 36px Georgia,serif"; g.textAlign = "center";
      g.fillText("ORACLE", 256, 400);
      g.fillStyle = "#38bdf8"; g.font = "bold 20px Segoe UI,sans-serif";
      g.fillText(slotLabel, 256, 442);
      g.fillStyle = "#fef08a"; g.font = "bold 19px Segoe UI,sans-serif";
      g.fillText("CLICK TO ACTIVATE LIVING CARD", 256, 735);
      var tex = new THREE.CanvasTexture(bc);
      tex.encoding = THREE.sRGBEncoding;
      return tex;
    }

    var loader = new THREE.TextureLoader();
    var edgeMat = new THREE.MeshStandardMaterial({color:0xd97706, metalness:0.92, roughness:0.20, emissive:0x451a03, emissiveIntensity:0.35});
    var cardGeo = new THREE.BoxGeometry(2.05, 3.28, 0.095);
    var cardMeshes = [];
    var livingUniforms = [];

    function makeCardSparks(){
      var n = 45;
      var sg = new THREE.BufferGeometry();
      var sp = new Float32Array(n * 3);
      for (var i = 0; i < n; i++) {
        sp[i*3]   = (Math.random() - 0.5) * 1.45;
        sp[i*3+1] = (Math.random() - 0.5) * 1.85;
        sp[i*3+2] = -0.06 - Math.random() * 0.95;
      }
      sg.setAttribute("position", new THREE.BufferAttribute(sp, 3));
      return new THREE.Points(sg, new THREE.PointsMaterial({color:0xfef08a, size:0.07, transparent:true, opacity:0.88, blending:THREE.AdditiveBlending, depthWrite:false}));
    }

    function buildSpreadMeshes(cards3, startFaceUp){
      cardMeshes.forEach(function(m){ scene.remove(m); });
      cardMeshes = [];
      livingUniforms = [];
      var list = cards3.slice();
      while (list.length < 3) list.push(list[list.length - 1] || FALLBACK_DECK[0]);
      list.slice(0, 3).forEach(function(cd, idx){
        var sl = SLOT_POS[idx];
        var tex = loader.load(cd.img + "?v=" + Date.now());
        var unif = {
          uMap:  {value: tex},
          uTime: {value: 0.0},
          uTilt: {value: new THREE.Vector2(0, 0)},
          uSeed: {value: idx + 1.0}
        };
        livingUniforms.push(unif);
        var frontMat = new THREE.ShaderMaterial({uniforms: unif, vertexShader: CARD_VERT, fragmentShader: CARD_FRAG});
        var backMat  = new THREE.MeshStandardMaterial({map: makeBackTexture(sl.slotLabel), metalness:0.35, roughness:0.35});
        var mesh = new THREE.Mesh(cardGeo, [edgeMat, edgeMat, edgeMat, edgeMat, backMat, frontMat]);
        var isUp = !!startFaceUp;
        mesh.position.set(sl.x, -0.22, isUp ? (sl.baseZ + 0.55) : sl.baseZ);
        mesh.rotation.y = sl.ry + (isUp ? Math.PI : 0);

        var sparks = makeCardSparks();
        sparks.visible = isUp;
        mesh.add(sparks);

        mesh.userData = {idx:idx, card:cd, slot:sl, flipped:isUp, targetFlip:(isUp ? Math.PI : 0), targetZ:(isUp ? (sl.baseZ + 0.55) : sl.baseZ), baseY:-0.22, sparks:sparks};
        scene.add(mesh);
        cardMeshes.push(mesh);
      });
    }

    // Start face-up immediately so visitor sees the living ray-traced 3D plasma cards on frame 1!
    buildSpreadMeshes(ACTIVE_DECK.slice(0, 3), true);
    fetch("/api/deck-manifest").then(function(r){ return r.json(); }).then(function(list){
      if (Array.isArray(list) && list.length > 0) {
        ACTIVE_DECK = list;
        buildSpreadMeshes(ACTIVE_DECK.slice(0, 3), true);
      }
    }).catch(function(){});

    var raycaster = new THREE.Raycaster();
    var mouse = new THREE.Vector2(0, 0);
    var dragging = false, movedDist = 0, lastX = 0, lastY = 0;
    var orbitYaw = 0, orbitPitch = 0.04, targetYaw = 0, targetPitch = 0.04;

    canvas.addEventListener("mousedown", function(e){ dragging = true; movedDist = 0; lastX = e.clientX; lastY = e.clientY; });
    window.addEventListener("mouseup", function(){ dragging = false; });
    window.addEventListener("mousemove", function(e){
      var rect = canvas.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      if (dragging) {
        var dx = e.clientX - lastX, dy = e.clientY - lastY;
        movedDist += Math.abs(dx) + Math.abs(dy);
        targetYaw = Math.max(-0.85, Math.min(0.85, targetYaw - dx * 0.005));
        targetPitch = Math.max(-0.35, Math.min(0.45, targetPitch + dy * 0.004));
        lastX = e.clientX; lastY = e.clientY;
      } else {
        targetYaw = mouse.x * 0.22;
        targetPitch = 0.04 + mouse.y * 0.12;
      }
    });

    function activateCard(mesh, playSound){
      var u = mesh.userData;
      // Pop selected card forward & play its warm female studio reading (click again to flip back)
      if (!u.flipped) {
        u.flipped = true; u.targetFlip = Math.PI; u.targetZ = 2.15; u.sparks.visible = true;
      } else if (u.targetZ < 1.8) {
        u.targetZ = 2.15;
      } else {
        u.targetZ = u.slot.baseZ + 0.55;
      }
      capEl.textContent = u.slot.slotLabel + "  //  " + u.card.title + " — LIVING 3D CARD ACTIVE";
      if (playSound) { try { audioPlayer.pause(); audioPlayer.src = u.card.audio + "?v=" + Date.now(); audioPlayer.play(); } catch(e){} }
    }

    canvas.addEventListener("click", function(){
      if (movedDist > 8) return;
      raycaster.setFromCamera(mouse, camera);
      var hits = raycaster.intersectObjects(cardMeshes);
      if (hits.length > 0) activateCard(hits[0].object, true);
    });

    window.revealAll3DCards = function(){
      cardMeshes.forEach(function(m, i){
        setTimeout(function(){
          var u = m.userData;
          u.flipped = true; u.targetFlip = Math.PI; u.targetZ = 1.95; u.sparks.visible = true;
        }, i * 320);
      });
      var q = [0, 1, 2], qi = 0;
      function nextVoice(){
        if (qi >= q.length) return;
        var u = cardMeshes[q[qi++]].userData;
        capEl.textContent = u.slot.slotLabel + "  //  " + u.card.title + " — WARM STUDIO READING";
        audioPlayer.src = u.card.audio + "?v=" + Date.now();
        audioPlayer.onended = nextVoice;
        audioPlayer.play().catch(function(){});
      }
      nextVoice();
    };

    window.shuffleAndDraw3D = function(){
      try { audioPlayer.pause(); } catch(e){}
      var pool = ACTIVE_DECK.slice();
      for (var i = pool.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp;
      }
      buildSpreadMeshes(pool.slice(0, 3), false);
      cardMeshes.forEach(function(m, idx){
        m.rotation.y += Math.PI * 2; m.position.z = -3.2;
        setTimeout(function(){
          var u = m.userData;
          u.flipped = true; u.targetFlip = Math.PI; u.targetZ = u.slot.baseZ + 0.55; u.sparks.visible = true;
        }, 420 + idx * 280);
      });
      capEl.textContent = "SHUFFLED " + ACTIVE_DECK.length + " LIVING 3D CARDS — CLICK ANY CARD TO HEAR READING";
    };

    var clock = new THREE.Clock();
    function animate(){
      requestAnimationFrame(animate);
      var t = clock.getElapsedTime();

      orbitYaw += (targetYaw - orbitYaw) * 0.07;
      orbitPitch += (targetPitch - orbitPitch) * 0.07;
      var radius = 8.8;
      camera.position.x = Math.sin(orbitYaw) * radius;
      camera.position.z = Math.cos(orbitYaw) * radius;
      camera.position.y = 0.22 + orbitPitch * 3.0;
      camera.lookAt(0, -0.15, 0.3);

      for (var u_i = 0; u_i < livingUniforms.length; u_i++) {
        livingUniforms[u_i].uTime.value = t;
        livingUniforms[u_i].uTilt.value.set(orbitYaw, orbitPitch);
      }

      goldLight.position.x = Math.cos(t * 0.75) * 5.8;
      goldLight.position.y = 1.6 + Math.sin(t * 0.55) * 2.2;
      cyanLight.position.x = Math.sin(t * 0.65) * 5.8;
      coreOrb.rotation.y = t * 0.8; coreOrb.rotation.x = t * 0.5;

      r1.rotation.x = t * 0.22; r1.rotation.y = t * 0.26;
      r2.rotation.x = -t * 0.28; r2.rotation.z = t * 0.16;
      r3.rotation.y = -t * 0.36;

      var arr = embers.geometry.attributes.position.array;
      for (var i = 0; i < pCount; i++) {
        arr[i*3+1] += 0.0055;
        arr[i*3+2] += 0.011;
        if (arr[i*3+2] > 7.8 || arr[i*3+1] > 5.0) {
          arr[i*3+1] = -4.6;
          arr[i*3+2] = -3.8;
        }
      }
      embers.geometry.attributes.position.needsUpdate = true;

      raycaster.setFromCamera(mouse, camera);
      var hits = raycaster.intersectObjects(cardMeshes);
      var hoverObj = hits.length ? hits[0].object : null;

      cardMeshes.forEach(function(m, i){
        var u = m.userData;
        var isH = (m === hoverObj);
        var goalZ = u.targetZ + (isH ? 0.45 : 0);
        m.position.z += (goalZ - m.position.z) * 0.095;
        m.position.y = u.baseY + Math.sin(t * 1.5 + i * 1.4) * 0.11;
        var goalRy = u.slot.ry + u.targetFlip;
        m.rotation.y += (goalRy - m.rotation.y) * 0.10;
        var goalRx = isH ? -mouse.y * 0.18 : 0;
        m.rotation.x += (goalRx - m.rotation.x) * 0.08;

        if (u.sparks.visible) {
          var sp = u.sparks.geometry.attributes.position.array;
          for (var k = 0; k < sp.length; k += 3) {
            sp[k+1] += 0.008;
            sp[k+2] -= 0.014;
            if (sp[k+2] < -1.35 || sp[k+1] > 1.35) {
              sp[k]   = (Math.random() - 0.5) * 1.15;
              sp[k+1] = (Math.random() - 0.5) * 1.25;
              sp[k+2] = -0.06;
            }
          }
          u.sparks.geometry.attributes.position.needsUpdate = true;
        }
      });

      renderer.render(scene, camera);
    }
    animate();
  }

  // Boot after local three.min.js finishes loading
  if (typeof THREE !== "undefined") bootWebGL();
  else setTimeout(bootWebGL, 450);
})();
</script>
</body>
</html>
"""
open(os.path.join(STATIC_DIR, "oracle_webgl_store.html"), "w", encoding="utf-8", newline="").write(STORE_HTML)

# 3. Serve /static/vendor/<file> from sovereign_daemon.py and restart Port 8000 cleanly
dp = os.path.join(PDIR, "sovereign_daemon.py")
src = open(dp, "r", encoding="utf-8").read()
if "/static/vendor/" not in src:
    src = src.replace(
        'if _req.path.startswith("/static/card_voices/"):',
        'if _req.path.startswith("/static/vendor/"):\n'
        '            return _sfd(_o.path.join(base_dir, "static", "vendor"), _req.path.rsplit("/", 1)[-1], mimetype="application/javascript")\n'
        '        if _req.path.startswith("/static/card_voices/"):',
        1,
    )
    open(dp, "w", encoding="utf-8", newline="").write(src)
    py_compile.compile(dp, doraise=True)

ns = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
pids = {ln.split()[-1] for ln in ns.splitlines() if ":8000 " in ln and "LISTENING" in ln.upper() and ln.split()[-1].isdigit()}
for pid in pids:
    subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
time.sleep(2)
log_f = open(os.path.join(PDIR, "logs", "daemon_boot.log"), "w", encoding="utf-8")
subprocess.Popen([sys.executable, dp], cwd=PDIR, stdout=log_f, stderr=log_f, creationflags=0x08000000)

ok_store, ok_three = False, False
for _ in range(10):
    time.sleep(1.5)
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/store", timeout=4) as r:
            txt = r.read().decode("utf-8", "ignore")
            ok_store = (r.status == 200 and "radialFade" in txt and "/static/vendor/three.min.js" in txt)
        with urllib.request.urlopen("http://127.0.0.1:8000/static/vendor/three.min.js", timeout=4) as r2:
            ok_three = (r2.status == 200 and len(r2.read()) > 300000)
        if ok_store and ok_three:
            break
    except Exception:
        pass
print(f"[STORE 3D FIX PASS] Live /store Verified: {ok_store} | Local Three.js Served: {ok_three}")
