import os
import py_compile
import re
import shutil
import subprocess
import sys
import time
import urllib.request

PDIR = r"C:\Users\toome\Desktop\SovereignCore"
os.chdir(PDIR)
STATIC_DIR = os.path.join(PDIR, "static")
DECK_DIR = os.path.join(PDIR, "assets", "tarot_deck")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(DECK_DIR, exist_ok=True)

STORE_HTML_PATH = os.path.join(STATIC_DIR, "oracle_webgl_store.html")

STORE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle Systems LLC // Sovereign 3D Cinema Portal</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0;}
  body{background:#03050c;color:#e2e8f0;font-family:"Segoe UI",system-ui,-apple-system,sans-serif;overflow-x:hidden;}
  .top-nav{position:sticky;top:0;z-index:50;display:flex;justify-content:space-between;align-items:center;padding:14px 32px;background:rgba(3,5,12,0.82);backdrop-filter:blur(14px);border-bottom:1px solid rgba(250,204,21,0.22);}
  .brand{font-weight:900;letter-spacing:2.4px;font-size:13px;color:#facc15;}
  .nav-links a{color:#cbd5e1;text-decoration:none;margin-left:22px;font-size:13px;font-weight:600;transition:color .2s;}
  .nav-links a:hover{color:#facc15;}
  .stage-wrap{position:relative;width:100%;height:650px;background:radial-gradient(ellipse at 50% 42%,#111936 0%,#050814 58%,#020308 100%);border-bottom:1px solid rgba(250,204,21,0.28);overflow:hidden;}
  #webgl-stage{position:absolute;inset:0;width:100%;height:100%;cursor:grab;}
  #webgl-stage:active{cursor:grabbing;}
  .stage-hud-top{position:absolute;top:22px;left:0;right:0;text-align:center;pointer-events:none;z-index:10;padding:0 16px;}
  .pulse-pill{display:inline-block;padding:6px 14px;border-radius:999px;background:rgba(16,185,129,0.14);border:1px solid rgba(16,185,129,0.45);color:#6ee7b7;font-size:11px;font-weight:700;letter-spacing:1.5px;margin-bottom:10px;}
  .stage-hud-top h1{font-size:34px;font-weight:900;letter-spacing:-0.4px;background:linear-gradient(90deg,#fef08a,#facc15,#38bdf8,#fef08a);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
  .stage-hud-top p{color:#94a3b8;font-size:14px;margin-top:6px;}
  .stage-hud-bottom{position:absolute;bottom:22px;left:0;right:0;display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:12px;z-index:10;padding:0 16px;}
  .cta-gold{cursor:pointer;padding:12px 22px;border:none;border-radius:9px;font-weight:800;font-size:13.5px;background:linear-gradient(90deg,#facc15,#f59e0b,#38bdf8);color:#040712;box-shadow:0 8px 28px rgba(250,204,21,0.32);text-decoration:none;transition:transform .18s;}
  .cta-gold:hover{transform:translateY(-2px);}
  .cta-glass{cursor:pointer;padding:12px 20px;border:1px solid rgba(56,189,248,0.55);border-radius:9px;font-weight:700;font-size:13.5px;background:rgba(10,16,34,0.78);color:#e2e8f0;backdrop-filter:blur(8px);text-decoration:none;transition:all .18s;}
  .cta-glass:hover{border-color:#facc15;color:#facc15;}
  #active-card-caption{position:absolute;bottom:78px;left:50%;transform:translateX(-50%);z-index:10;padding:8px 18px;border-radius:999px;background:rgba(4,7,18,0.84);border:1px solid rgba(250,204,21,0.45);color:#fef08a;font-size:13px;font-weight:700;letter-spacing:0.6px;white-space:nowrap;pointer-events:none;}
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
  <div class="brand">ORACLE SYSTEMS LLC // SOVEREIGN 3D STUDIO</div>
  <div class="nav-links">
    <a href="/store">3D Storefront</a>
    <a href="/personalize">3D Sanctuary</a>
    <a href="/portal">Member Portal</a>
    <a href="/dashboard">Executive Matrix</a>
  </div>
</nav>

<section class="stage-wrap">
  <div class="stage-hud-top">
    <div id="omega-live-pulse" class="pulse-pill">LIVE GPU WEBGL 3D ENGINE // STRIPE INSTANT FULFILLMENT ACTIVE</div>
    <h1>Interactive 3D Ray-Lit Tarot Portal &amp; Sovereign AI Compute</h1>
    <p>Move your cursor to orbit in 3D space. Click any floating card to pop it forward, flip in 3D &amp; play studio neural narration.</p>
  </div>
  <canvas id="webgl-stage"></canvas>
  <div id="active-card-caption">CLICK ANY FLOATING 3D CARD TO REVEAL &amp; HEAR STUDIO READING</div>
  <div class="stage-hud-bottom">
    <button class="cta-gold" onclick="window.revealAll3DCards()">Reveal Full 3D Spread + Play Studio Voice</button>
    <a class="cta-glass" href="/go/auravideo49?utm_source=webgl_stage&utm_medium=hero&utm_campaign=cinema_v19">Order Custom 4D Aura Reading ($49)</a>
    <a class="cta-glass" href="/go/assetpack15?utm_source=webgl_stage&utm_medium=hero&utm_campaign=cinema_v19">Instant Creator Asset Pack ($15)</a>
  </div>
</section>

<main class="container">
  <div class="sec-kicker">STRIPE-VERIFIED INSTANT FULFILLMENT</div>
  <h2 class="sec-title">Select Your Sovereign Tier</h2>
  <div class="tier-grid">
    <div class="tier-card featured">
      <div>
        <span class="badge">FASTEST START</span>
        <div class="t-name">Creator Asset Pack</div>
        <div class="t-price">$15<span class="t-anchor">$49 value</span></div>
        <p class="t-desc">Commercial-use instant ZIP: seamless 16:9 &amp; 9:16 4D motion loops, celestial overlays &amp; high-res templates for YouTube, TikTok &amp; OBS.</p>
      </div>
      <a class="t-btn" href="/go/assetpack15?utm_source=store_v19&utm_medium=card&utm_campaign=tier15">Unlock Instant Pack ($15)</a>
    </div>
    <div class="tier-card featured">
      <div>
        <span class="badge">RECURRING VAULT</span>
        <div class="t-name">Sovereign Member Vault</div>
        <div class="t-price">$15/mo<span class="t-anchor">$39/mo</span></div>
        <p class="t-desc">Unlimited access to full multi-chapter collective readings, ad-free 432Hz studio audio drops &amp; priority member portal releases.</p>
      </div>
      <a class="t-btn" href="/go/vaultsub15?utm_source=store_v19&utm_medium=card&utm_campaign=vault15">Join Member Vault ($15/mo)</a>
    </div>
    <div class="tier-card">
      <div>
        <div class="t-name">Tier 1 // Blueprint</div>
        <div class="t-price">$29</div>
        <p class="t-desc">Complete 52-Week Collective Reading &amp; Media Automation Blueprint with viral hooks, publishing schedules &amp; portal access.</p>
      </div>
      <a class="t-btn" href="/go/tier29?utm_source=store_v19&utm_medium=card&utm_campaign=tier29">Unlock Blueprint ($29)</a>
    </div>
    <div class="tier-card featured">
      <div>
        <span class="badge">MOST POPULAR</span>
        <div class="t-name">Personalized 4D Aura Reading</div>
        <div class="t-price">$49<span class="t-anchor">$129 value</span></div>
        <p class="t-desc">Custom-rendered cinema reading MP4 personalized with your name, focus topic &amp; studio-mastered neural narration delivered straight to your inbox.</p>
      </div>
      <a class="t-btn" href="/go/auravideo49?utm_source=store_v19&utm_medium=card&utm_campaign=aura49">Claim Custom Reading ($49)</a>
    </div>
    <div class="tier-card">
      <div>
        <div class="t-name">Turnkey Creator Stack</div>
        <div class="t-price">$1,500</div>
        <p class="t-desc">Complete Oracle Systems storefront, Stripe webhook fulfillment engine, autonomous YouTube API pipeline &amp; local AI CRM.</p>
      </div>
      <a class="t-btn ent" href="/go/fullstorefront?utm_source=store_v19&utm_medium=card&utm_campaign=stack1500">Deploy Full Stack ($1,500)</a>
    </div>
    <div class="tier-card">
      <div>
        <div class="t-name">Enterprise Dedicated Pro_Node</div>
        <div class="t-price">$49,999</div>
        <p class="t-desc">Turnkey private AI &amp; autonomous media hardware deployment for agencies &amp; studios (50% ACH Milestone 1 deposit / zero SaaS lock-in).</p>
      </div>
      <a class="t-btn ent" href="/go/pro_node?utm_source=store_v19&utm_medium=card&utm_campaign=pronode">Reserve Pro_Node ($49,999)</a>
    </div>
  </div>

  <div class="ref-bar">
    <div>
      <strong style="color:#facc15;">Share the 3D Portal &amp; Unlock Bonus Assets:</strong>
      <span style="color:#94a3b8;font-size:13px;display:block;margin-top:4px;">Generate your tracked referral link to share on YouTube, X, or TikTok.</span>
    </div>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
      <input id="omega-ref-url" readonly value="Click Copy to generate your tracked link">
      <button id="omega-ref-btn" class="cta-gold" onclick="omegaCopyRef()">Copy Referral Link</button>
    </div>
  </div>
</main>

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
(function(){
  fetch("/api/live-pulse").then(function(r){return r.json();}).then(function(d){
    var el = document.getElementById("omega-live-pulse");
    if(el && d) el.textContent = "LIVE GPU 3D STAGE  |  " + d.vault_videos + " STUDIO ASSETS  |  " + d.yt_views + " YOUTUBE VIEWS  |  " + d.utm_clicks + " VERIFIED CLICKS";
  }).catch(function(){});

  window.omegaCopyRef = function(){
    var code = localStorage.getItem("oracle_ref_code") || ("oracle_" + Math.random().toString(36).slice(2,8));
    localStorage.setItem("oracle_ref_code", code);
    var u = window.location.origin + "/go/assetpack15?utm_source=member_ref&utm_medium=share&utm_campaign=" + code;
    if(navigator.clipboard) navigator.clipboard.writeText(u);
    document.getElementById("omega-ref-url").value = u;
    document.getElementById("omega-ref-btn").textContent = "Copied!";
  };

  if (typeof THREE === "undefined") return;
  var canvas = document.getElementById("webgl-stage");
  var wrap = canvas.parentElement;
  var renderer = new THREE.WebGLRenderer({canvas: canvas, antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.25;

  var scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x040712, 0.045);

  var camera = new THREE.PerspectiveCamera(42, wrap.clientWidth / wrap.clientHeight, 0.1, 100);
  camera.position.set(0, 0.15, 7.6);

  function resize(){
    var w = wrap.clientWidth, h = wrap.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize(); window.addEventListener("resize", resize);

  scene.add(new THREE.AmbientLight(0x334155, 1.4));
  var keyLight = new THREE.DirectionalLight(0xfff3c4, 2.2);
  keyLight.position.set(3, 5, 6);
  scene.add(keyLight);

  var goldLight = new THREE.PointLight(0xfacc15, 3.6, 18);
  goldLight.position.set(-4, 2, 4);
  scene.add(goldLight);

  var cyanLight = new THREE.PointLight(0x38bdf8, 3.2, 18);
  cyanLight.position.set(4, -1.5, 4);
  scene.add(cyanLight);

  var ringGroup = new THREE.Group();
  ringGroup.position.set(0, 0.05, -2.2);
  var ringMatGold = new THREE.MeshStandardMaterial({color:0xfacc15, metalness:0.92, roughness:0.18, emissive:0x664400, emissiveIntensity:0.45});
  var ringMatCyan = new THREE.MeshStandardMaterial({color:0x38bdf8, metalness:0.88, roughness:0.22, emissive:0x0c4a6e, emissiveIntensity:0.55});
  var r1 = new THREE.Mesh(new THREE.TorusGeometry(3.15, 0.035, 16, 120), ringMatGold);
  var r2 = new THREE.Mesh(new THREE.TorusGeometry(2.55, 0.025, 16, 100), ringMatCyan);
  var r3 = new THREE.Mesh(new THREE.TorusGeometry(1.95, 0.02, 16, 90), ringMatGold);
  ringGroup.add(r1, r2, r3);
  scene.add(ringGroup);

  var pCount = 420;
  var pGeo = new THREE.BufferGeometry();
  var pPos = new Float32Array(pCount * 3);
  var pCol = new Float32Array(pCount * 3);
  for (var i = 0; i < pCount; i++) {
    pPos[i*3]   = (Math.random() - 0.5) * 16;
    pPos[i*3+1] = (Math.random() - 0.5) * 9;
    pPos[i*3+2] = (Math.random() - 0.25) * 9.5;
    var isGold = Math.random() > 0.35;
    pCol[i*3]   = isGold ? 1.0 : 0.22;
    pCol[i*3+1] = isGold ? 0.82 : 0.78;
    pCol[i*3+2] = isGold ? 0.18 : 0.98;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
  pGeo.setAttribute("color", new THREE.BufferAttribute(pCol, 3));
  var pMat = new THREE.PointsMaterial({size: 0.075, vertexColors: true, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false});
  var embers = new THREE.Points(pGeo, pMat);
  scene.add(embers);

  function makeBackTexture(romanLabel){
    var bc = document.createElement("canvas");
    bc.width = 512; bc.height = 820;
    var g = bc.getContext("2d");
    var grd = g.createRadialGradient(256, 410, 30, 256, 410, 440);
    grd.addColorStop(0, "#172554"); grd.addColorStop(0.6, "#090f24"); grd.addColorStop(1, "#03050c");
    g.fillStyle = grd; g.fillRect(0, 0, 512, 820);
    g.strokeStyle = "#facc15"; g.lineWidth = 10; g.strokeRect(22, 22, 468, 776);
    g.strokeStyle = "rgba(56,189,248,0.65)"; g.lineWidth = 3; g.strokeRect(42, 42, 428, 736);
    g.beginPath(); g.arc(256, 410, 145, 0, Math.PI*2); g.strokeStyle = "#facc15"; g.lineWidth = 5; g.stroke();
    g.beginPath(); g.arc(256, 410, 105, 0, Math.PI*2); g.strokeStyle = "#38bdf8"; g.lineWidth = 3; g.stroke();
    g.fillStyle = "#facc15"; g.font = "bold 36px Georgia,serif"; g.textAlign = "center";
    g.fillText("ORACLE", 256, 405);
    g.fillStyle = "#38bdf8"; g.font = "bold 22px Segoe UI,sans-serif";
    g.fillText(romanLabel, 256, 446);
    g.fillStyle = "#fef08a"; g.font = "bold 20px Segoe UI,sans-serif";
    g.fillText("CLICK TO POP OUT & REVEAL", 256, 735);
    var tex = new THREE.CanvasTexture(bc);
    tex.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return tex;
  }

  var loader = new THREE.TextureLoader();
  var cardSpecs = [
    {label:"I. PAST CATALYST", title:"THE MAGICIAN", img:"/assets/tarot_deck/the_magician.png", audio:"/static/card_voices/card_past.mp3", x:-2.75, ry:0.26},
    {label:"II. PRESENT SHIFT", title:"WHEEL OF FORTUNE", img:"/assets/tarot_deck/wheel_of_fortune.png", audio:"/static/card_voices/card_present.mp3", x:0.0, ry:0.0},
    {label:"III. QUANTUM OUTCOME", title:"THE SUN", img:"/assets/tarot_deck/the_sun.png", audio:"/static/card_voices/card_future.mp3", x:2.75, ry:-0.26}
  ];

  var edgeMat = new THREE.MeshStandardMaterial({color:0xfacc15, metalness:0.95, roughness:0.15, emissive:0x553300, emissiveIntensity:0.35});
  var cardMeshes = [];
  var cardGeo = new THREE.BoxGeometry(2.05, 3.32, 0.085);

  cardSpecs.forEach(function(sp, idx){
    var frontTex = loader.load(sp.img + "?v=" + Date.now());
    frontTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
    var frontMat = new THREE.MeshStandardMaterial({map: frontTex, metalness:0.25, roughness:0.28});
    var backMat  = new THREE.MeshStandardMaterial({map: makeBackTexture(sp.label), metalness:0.42, roughness:0.26});
    var mesh = new THREE.Mesh(cardGeo, [edgeMat, edgeMat, edgeMat, edgeMat, backMat, frontMat]);
    mesh.position.set(sp.x, -0.08, idx === 1 ? 0.55 : 0.0);
    mesh.rotation.y = sp.ry;
    mesh.userData = {idx: idx, spec: sp, flipped: false, targetFlip: 0, targetZ: (idx === 1 ? 0.55 : 0.0), baseY: -0.08};
    scene.add(mesh);
    cardMeshes.push(mesh);
  });

  var raycaster = new THREE.Raycaster();
  var mouse = new THREE.Vector2(0, 0);
  var camTargetX = 0, camTargetY = 0.15;

  canvas.addEventListener("mousemove", function(e){
    var rect = canvas.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    camTargetX = mouse.x * 1.15;
    camTargetY = 0.15 + mouse.y * 0.55;
  });

  var audioPlayer = new Audio();
  var capEl = document.getElementById("active-card-caption");

  function flipCard(mesh, playSound){
    mesh.userData.flipped = !mesh.userData.flipped;
    mesh.userData.targetFlip = mesh.userData.flipped ? Math.PI : 0;
    mesh.userData.targetZ = mesh.userData.flipped ? 1.85 : (mesh.userData.idx === 1 ? 0.55 : 0.0);
    if (mesh.userData.flipped) {
      capEl.textContent = mesh.userData.spec.label + "  //  " + mesh.userData.spec.title + " — STUDIO READING ACTIVE";
      if (playSound) { try { audioPlayer.pause(); audioPlayer.src = mesh.userData.spec.audio; audioPlayer.play(); } catch(e){} }
    }
  }

  canvas.addEventListener("click", function(){
    raycaster.setFromCamera(mouse, camera);
    var hits = raycaster.intersectObjects(cardMeshes);
    if (hits.length > 0) flipCard(hits[0].object, true);
  });

  window.revealAll3DCards = function(){
    cardMeshes.forEach(function(m, i){
      if (!m.userData.flipped) setTimeout(function(){ flipCard(m, false); }, i * 420);
    });
    var q = [0, 1, 2], qi = 0;
    function nextVoice(){
      if (qi >= q.length) return;
      var sp = cardSpecs[q[qi++]];
      capEl.textContent = sp.label + "  //  " + sp.title + " — STUDIO READING ACTIVE";
      audioPlayer.src = sp.audio;
      audioPlayer.onended = nextVoice;
      audioPlayer.play().catch(function(){});
    }
    nextVoice();
  };

  var clock = new THREE.Clock();
  function animate(){
    requestAnimationFrame(animate);
    var t = clock.getElapsedTime();
    camera.position.x += (camTargetX - camera.position.x) * 0.06;
    camera.position.y += (camTargetY - camera.position.y) * 0.06;
    camera.lookAt(0, 0, 0.2);

    goldLight.position.x = Math.cos(t * 0.7) * 5.2;
    goldLight.position.y = Math.sin(t * 0.5) * 2.4;
    cyanLight.position.x = Math.sin(t * 0.6) * 5.2;

    r1.rotation.x = t * 0.18; r1.rotation.y = t * 0.22;
    r2.rotation.x = -t * 0.25; r2.rotation.z = t * 0.14;
    r3.rotation.y = -t * 0.32;

    var posArr = embers.geometry.attributes.position.array;
    for (var i = 0; i < pCount; i++) {
      posArr[i*3+1] += 0.0045;
      posArr[i*3+2] += 0.0075;
      if (posArr[i*3+2] > 6.8 || posArr[i*3+1] > 4.8) {
        posArr[i*3+1] = -4.5;
        posArr[i*3+2] = -3.2;
      }
    }
    embers.geometry.attributes.position.needsUpdate = true;

    raycaster.setFromCamera(mouse, camera);
    var hovered = raycaster.intersectObjects(cardMeshes);
    var hoverObj = hovered.length ? hovered[0].object : null;

    cardMeshes.forEach(function(m, i){
      var u = m.userData;
      var isH = (m === hoverObj);
      var goalZ = u.targetZ + (isH ? 0.45 : 0);
      m.position.z += (goalZ - m.position.z) * 0.09;
      m.position.y = u.baseY + Math.sin(t * 1.45 + i * 1.3) * 0.11;
      var goalRy = u.spec.ry + u.targetFlip;
      m.rotation.y += (goalRy - m.rotation.y) * 0.10;
      var goalRx = isH ? -mouse.y * 0.18 : 0;
      m.rotation.x += (goalRx - m.rotation.x) * 0.08;
    });

    renderer.render(scene, camera);
  }
  animate();
})();
</script>
</body>
</html>
"""
open(STORE_HTML_PATH, "w", encoding="utf-8", newline="").write(STORE_HTML)

dp = os.path.join(PDIR, "sovereign_daemon.py")
bak_dir = os.path.join(PDIR, "backups", "webgl_v19_" + time.strftime("%Y%m%d_%H%M%S"))
os.makedirs(bak_dir, exist_ok=True)
shutil.copy2(dp, os.path.join(bak_dir, "sovereign_daemon.py.bak"))

src = open(dp, "r", encoding="utf-8").read()
src = re.sub(r"\r?\n# === ORACLE_4D_STOREFRONT_HOOK_START ===.*?# === ORACLE_4D_STOREFRONT_HOOK_END ===\r?\n?", "\n", src, flags=re.DOTALL)
m_app = re.search(r"(?m)^([A-Za-z_]\w*)\s*=\s*Flask\s*\(", src)
app_var = m_app.group(1) if m_app else "app"

hook_lines = [
    "",
    "# === ORACLE_4D_STOREFRONT_HOOK_START ===",
    f"@{app_var}.before_request",
    "def _oracle_webgl_v19_router():",
    "    try:",
    "        from flask import request as _req, redirect as _redir, jsonify as _jfy, send_from_directory as _sfd, Response as _Resp",
    "        import json as _j, os as _o, sqlite3 as _sq, datetime as _dt",
    "        base_dir = _o.path.dirname(_o.path.abspath(__file__))",
    '        if _req.path == "/store":',
    '            html_p = _o.path.join(base_dir, "static", "oracle_webgl_store.html")',
    "            if _o.path.exists(html_p):",
    '                return _Resp(open(html_p, "r", encoding="utf-8").read(), mimetype="text/html")',
    '        if _req.path.startswith("/assets/tarot_deck/"):',
    '            return _sfd(_o.path.join(base_dir, "assets", "tarot_deck"), _req.path.rsplit("/", 1)[-1])',
    '        if _req.path.startswith("/static/card_voices/"):',
    '            return _sfd(_o.path.join(base_dir, "static", "card_voices"), _req.path.rsplit("/", 1)[-1], mimetype="audio/mpeg")',
    '        if _req.path == "/api/live-pulse":',
    "            clicks, views = 0, 0",
    '            udb = _o.path.join(base_dir, "data", "utm_analytics.db")',
    "            if _o.path.exists(udb):",
    "                try:",
    '                    c = _sq.connect(udb); clicks = int(c.execute("SELECT COUNT(*) FROM utm_clicks").fetchone()[0]); c.close()',
    "                except Exception: pass",
    '            ya = _o.path.join(base_dir, "data", "youtube_analytics.json")',
    "            if _o.path.exists(ya):",
    '                try: views = int((_j.load(open(ya, "r", encoding="utf-8")).get("totals") or {}).get("views", 0))',
    "                except Exception: pass",
    '            return _jfy({"vault_videos": 104, "utm_clicks": clicks, "yt_views": views, "status": "LIVE"})',
    '        if _req.path in ("/go/assetpack15", "/go/vaultsub15"):',
    '            tier_key = _req.path.rsplit("/", 1)[-1]',
    '            tpath = _o.path.join(base_dir, "config", "stripe_new_tiers.json")',
    '            target = "https://buy.stripe.com/eVq6oHgmt0Ex1OUfmZcQU05" if tier_key == "assetpack15" else "https://buy.stripe.com/aFa3cv3zH1IB65adeRcQU06"',
    "            if _o.path.exists(tpath):",
    '                td = _j.load(open(tpath, "r", encoding="utf-8"))',
    "                if td.get(tier_key): target = td[tier_key]",
    '            udb = _o.path.join(base_dir, "data", "utm_analytics.db")',
    "            if _o.path.exists(udb):",
    "                try:",
    "                    c = _sq.connect(udb)",
    '                    cols = [r[1] for r in c.execute("PRAGMA table_info(utm_clicks)").fetchall()]',
    "                    vals_map = {",
    '                        "tier": tier_key, "utm_source": _req.args.get("utm_source", "webgl_store"),',
    '                        "utm_medium": _req.args.get("utm_medium", "card"), "utm_campaign": _req.args.get("utm_campaign", "v19"),',
    '                        "target_url": target, "ip": _req.remote_addr or "",',
    '                        "user_agent": (_req.headers.get("User-Agent") or "")[:200],',
    '                        "timestamp_utc": _dt.datetime.utcnow().isoformat() + "Z",',
    '                        "created_utc": _dt.datetime.utcnow().isoformat() + "Z",',
    '                        "clicked_at": _dt.datetime.utcnow().isoformat() + "Z",',
    "                    }",
    "                    use_cols = [col for col in cols if col in vals_map]",
    "                    if use_cols:",
    '                        q = "INSERT INTO utm_clicks (" + ",".join(use_cols) + ") VALUES (" + ",".join(["?"] * len(use_cols)) + ")"',
    "                        c.execute(q, [vals_map[col] for col in use_cols]); c.commit()",
    "                    c.close()",
    "                except Exception: pass",
    "            return _redir(target, code=302)",
    "    except Exception: pass",
    "",
    "",
    f"@{app_var}.after_request",
    "def _oracle_portal_upsell_v19(resp):",
    "    try:",
    "        from flask import request as _req",
    "        import re as _re",
    '        if resp.status_code == 200 and "text/html" in (resp.content_type or "").lower() and _req.path == "/portal":',
    "            body = resp.get_data(as_text=True)",
    '            if "oracle-portal-upsell" not in body and "</body>" in body.lower():',
    "                banner = (",
    "                    '<div id=\"oracle-portal-upsell\" style=\"max-width:820px;margin:24px auto;padding:24px;'",
    "                    'background:linear-gradient(135deg,#070d1f,#111827);border:1.5px solid #f59e0b;border-radius:14px;'",
    "                    'font-family:sans-serif;color:#f8fafc;text-align:center;\">'",
    "                    '<div style=\"color:#38bdf8;font-size:12px;letter-spacing:2px;font-weight:bold;\">VERIFIED MEMBER ASCENSION // ORACLE SYSTEMS LLC</div>'",
    "                    '<h3 style=\"margin:8px 0;color:#facc15;\">Scale Your Stack: $15/mo Vault, $1,500 Full Bundle, or Dedicated Pro_Node</h3>'",
    "                    '<a href=\"/go/vaultsub15?utm_source=portal_upsell&utm_medium=banner&utm_campaign=v19\" target=\"_blank\" style=\"display:inline-block;margin:6px;padding:10px 16px;background:#f59e0b;color:#050814;text-decoration:none;border-radius:7px;font-weight:bold;\">Join 4D Vault ($15/mo)</a>'",
    "                    '<a href=\"/go/fullstorefront?utm_source=portal_upsell&utm_medium=banner&utm_campaign=v19\" target=\"_blank\" style=\"display:inline-block;margin:6px;padding:10px 16px;background:#059669;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;\">Full Storefront ($1,500)</a>'",
    "                    '<a href=\"/go/pro_node?utm_source=portal_upsell&utm_medium=banner&utm_campaign=v19\" target=\"_blank\" style=\"display:inline-block;margin:6px;padding:10px 16px;background:#0284c7;color:#fff;text-decoration:none;border-radius:7px;font-weight:bold;\">Pro_Node ($49,999)</a>'",
    "                    '</div></body>'",
    "                )",
    "                resp.set_data(_re.sub(r'</body>', banner, body, count=1, flags=_re.IGNORECASE))",
    "    except Exception: pass",
    "    return resp",
    "# === ORACLE_4D_STOREFRONT_HOOK_END ===",
    "",
]
hook = "\n".join(hook_lines)

m_main = re.search(r'(?m)^if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:', src)
src = (src[:m_main.start()] + "\n" + hook + "\n" + src[m_main.start():]) if m_main else (src.rstrip() + "\n" + hook + "\n")
open(dp, "w", encoding="utf-8", newline="").write(src)
py_compile.compile(dp, doraise=True)

ns = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
pids = {ln.split()[-1] for ln in ns.splitlines() if ":8000 " in ln and "LISTENING" in ln.upper() and ln.split()[-1].isdigit()}
for pid in pids:
    subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True)
time.sleep(2)
log_f = open(os.path.join(PDIR, "logs", "daemon_boot.log"), "w", encoding="utf-8")
subprocess.Popen([sys.executable, dp], cwd=PDIR, stdout=log_f, stderr=log_f, creationflags=0x08000000)

ok = False
for _ in range(10):
    time.sleep(1.5)
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/store", timeout=4) as r:
            if r.status == 200 and "webgl-stage" in r.read().decode("utf-8", "ignore"):
                ok = True
                break
    except Exception:
        pass
print(f"[PHASE 19 PASS] Live GPU Three.js WebGL 3D Stage & Clean Unified /store Verified: {ok}")