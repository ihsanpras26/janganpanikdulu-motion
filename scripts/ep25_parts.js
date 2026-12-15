// Procedural high-detail engineering parts & live screen canvas for EP25
// Adapted from d:\motion v2\kit\engine\parts3d.js & examples\hp-lemot\hp.js
// 100% deterministic (seeded Mulberry32 PRNG, zero Math.random()).
import * as THREE from '../vendor/three.module.js';
import { RoundedBoxGeometry } from '../vendor/RoundedBoxGeometry.js';

export function makeRng(seed = 2501) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeCanvas(w, h = w) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

function normalFromCanvas(heightCanvas, strength = 1.6) {
  const w = heightCanvas.width;
  const h = heightCanvas.height;
  const src = heightCanvas.getContext('2d').getImageData(0, 0, w, h).data;
  const out = makeCanvas(w, h);
  const ctx = out.getContext('2d');
  const img = ctx.createImageData(w, h);
  const at = (x, y) => src[(((y + h) % h) * w + ((x + w) % w)) * 4] / 255;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const dx = (at(x + 1, y) - at(x - 1, y)) * strength;
      const dy = (at(x, y + 1) - at(x, y - 1)) * strength;
      const len = Math.hypot(dx, dy, 1);
      const i = (y * w + x) * 4;
      img.data[i] = (-dx / len) * 127.5 + 127.5;
      img.data[i + 1] = (dy / len) * 127.5 + 127.5;
      img.data[i + 2] = (1 / len) * 127.5 + 127.5;
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(out);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

export function makeWoodMaterials({ color = 0xC89D72, seed = 17, repeatX = 2, repeatY = 2 } = {}) {
  const w = 1024, h = 256;
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');
  const r = makeRng(seed);
  const img = ctx.createImageData(w, h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const n = Math.sin(x * 0.015 + Math.sin(y * 0.08) * 1.4) * 0.5 + 0.5;
      const ring = 0.5 + 0.5 * Math.sin((y / h) * Math.PI * 16 + n * 5.0);
      const v = 0.68 + 0.22 * Math.pow(ring, 2.2) + 0.08 * n;
      const i = (y * w + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.min(255, v * 255);
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  ctx.strokeStyle = 'rgba(70,42,20,0.16)';
  for (let p = 0; p < 480; p++) {
    const px = r() * w, py = r() * h, pl = 20 + r() * 75;
    ctx.lineWidth = 0.9;
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.lineTo(px + pl, py + (r() - 0.5) * 1.4);
    ctx.stroke();
  }
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(repeatX, repeatY);

  const nrm = normalFromCanvas(c, 0.85);
  nrm.repeat.set(repeatX, repeatY);

  return new THREE.MeshPhysicalMaterial({
    color,
    map,
    normalMap: nrm,
    normalScale: new THREE.Vector2(0.28, 0.28),
    roughness: 0.46,
    clearcoat: 0.28,
    clearcoatRoughness: 0.24
  });
}

export function makeTileTexture({ bg = '#E8EEF5', line = '#CBD5E1', cols = 6, rows = 6 } = {}) {
  const s = 512;
  const c = makeCanvas(s, s);
  const ctx = c.getContext('2d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, s, s);
  ctx.strokeStyle = line;
  ctx.lineWidth = 5;
  for (let i = 0; i <= cols; i++) {
    const x = (i / cols) * s;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, s); ctx.stroke();
  }
  for (let j = 0; j <= rows; j++) {
    const y = (j / rows) * s;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(s, y); ctx.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 4);
  return tex;
}

export function makeSkyDomeTex(topHex, botHex) {
  const c = makeCanvas(16, 256);
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, topHex);
  g.addColorStop(0.68, botHex);
  g.addColorStop(1, botHex);
  x.fillStyle = g;
  x.fillRect(0, 0, 16, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function makeShadowBlobTex() {
  const c = makeCanvas(128, 128);
  const x = c.getContext('2d');
  const g = x.createRadialGradient(64, 64, 6, 64, 64, 62);
  g.addColorStop(0, 'rgba(15,23,42,0.52)');
  g.addColorStop(0.55, 'rgba(15,23,42,0.20)');
  g.addColorStop(1, 'rgba(15,23,42,0)');
  x.fillStyle = g;
  x.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

// ---------------------------------------------------------------------------
// Live Dynamic Smartphone Screen (512 x 1024 CanvasTexture)
// ---------------------------------------------------------------------------
export function createPhoneScreen() {
  const W = 512, H = 1024;
  const c = makeCanvas(W, H);
  const g = c.getContext('2d');
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.flipY = false;

  function rr(x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }

  let lastKey = '';
  function draw(mode, t = 0, prog = 0) {
    const bucket = mode === 'power_off' || mode === 'apple_warn' || mode === 'healthy'
      ? Math.round(prog * 40)
      : Math.round(t * 2);
    const key = `${mode}|${bucket}`;
    if (key === lastKey) return;
    lastKey = key;

    g.clearRect(0, 0, W, H);
    if (mode === 'off' || mode === 'xray_dim') {
      g.fillStyle = mode === 'off' ? '#0D121D' : '#07090E';
      g.fillRect(0, 0, W, H);
      return void (tex.needsUpdate = true);
    }

    // Crisp wallpaper base
    const grad = g.createLinearGradient(0, 0, W, H);
    if (mode === 'healthy') {
      grad.addColorStop(0, '#1D4ED8');
      grad.addColorStop(0.55, '#261A66');
      grad.addColorStop(1, '#0FA968');
    } else {
      grad.addColorStop(0, '#1E3A8A');
      grad.addColorStop(0.55, '#0284C7');
      grad.addColorStop(1, '#38BDF8');
    }
    g.fillStyle = grad;
    g.fillRect(0, 0, W, H);

    // Status bar
    g.fillStyle = '#FFFFFF';
    g.font = '700 24px Plus Jakarta Sans, sans-serif';
    g.textAlign = 'left';
    g.fillText('09:41', 42, 62);
    g.textAlign = 'right';
    g.fillText('82%', W - 44, 62);

    // Clock lockscreen
    g.textAlign = 'center';
    g.font = '800 112px Plus Jakarta Sans, sans-serif';
    g.fillStyle = 'rgba(255,255,255,0.96)';
    g.fillText('09:41', W / 2, 238);
    g.font = '600 28px Plus Jakarta Sans, sans-serif';
    g.fillStyle = 'rgba(255,255,255,0.82)';
    g.fillText('Selasa, 15 Desember', W / 2, 286);

    // App icon grid
    const iconCols = ['#EF5F18', '#0FA968', '#F59E0B', '#EC4899', '#3B82F6', '#8B5CF6', '#10B981', '#6366F1'];
    for (let r = 0; r < 2; r++) {
      for (let col = 0; col < 4; col++) {
        const ix = 68 + col * 102;
        const iy = 660 + r * 112;
        rr(ix, iy, 74, 74, 18);
        g.fillStyle = iconCols[r * 4 + col];
        g.fill();
        g.fillStyle = 'rgba(255,255,255,0.28)';
        rr(ix + 12, iy + 12, 50, 20, 8);
        g.fill();
      }
    }

    if (mode === 'wet') {
      // Specular surface water droplets on glass
      const r = makeRng(99);
      for (let i = 0; i < 18; i++) {
        const dx = 48 + r() * (W - 96);
        const dy = 120 + r() * (H - 220);
        const dr = 10 + r() * 22;
        g.fillStyle = 'rgba(224,242,254,0.42)';
        g.beginPath(); g.arc(dx, dy, dr, 0, Math.PI * 2); g.fill();
        g.fillStyle = 'rgba(255,255,255,0.85)';
        g.beginPath(); g.arc(dx - dr * 0.3, dy - dr * 0.3, dr * 0.28, 0, Math.PI * 2); g.fill();
      }
    } else if (mode === 'apple_warn') {
      g.fillStyle = 'rgba(10, 14, 28, 0.72)';
      g.fillRect(0, 0, W, H);
      rr(46, 320, W - 92, 370, 32);
      g.fillStyle = '#FFFFFF';
      g.fill();
      g.strokeStyle = '#E11D48';
      g.lineWidth = 6;
      g.stroke();

      // Drop alert icon
      g.fillStyle = '#EF5F18';
      g.beginPath();
      g.arc(W / 2, 412, 44, 0, Math.PI * 2);
      g.fill();
      g.fillStyle = '#FFFFFF';
      g.font = '800 50px Plus Jakarta Sans, sans-serif';
      g.fillText('!', W / 2, 430);

      g.fillStyle = '#261A66';
      g.font = '800 32px Plus Jakarta Sans, sans-serif';
      g.fillText('Cairan Terdeteksi', W / 2, 502);
      g.fillStyle = '#475569';
      g.font = '600 24px Plus Jakarta Sans, sans-serif';
      g.fillText('Jangan cas atau masukin', W / 2, 548);
      g.fillText('HP ke dalam beras!', W / 2, 582);

      rr(96, 616, W - 192, 52, 26);
      g.fillStyle = '#E11D48';
      g.fill();
      g.fillStyle = '#FFFFFF';
      g.font = '800 24px Plus Jakarta Sans, sans-serif';
      g.fillText('DILARANG RESMI', W / 2, 650);
    } else if (mode === 'power_off') {
      const darkA = Math.min(1, Math.max(0, (prog - 0.58) / 0.35));
      g.fillStyle = 'rgba(7, 10, 22, 0.75)';
      g.fillRect(0, 0, W, H);
      rr(64, 260, W - 128, 96, 48);
      g.fillStyle = 'rgba(255,255,255,0.18)';
      g.fill();
      const knobX = 112 + Math.min(1, prog / 0.62) * (W - 224);
      g.fillStyle = '#E11D48';
      g.beginPath(); g.arc(knobX, 308, 38, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#FFFFFF';
      g.font = '800 26px Plus Jakarta Sans, sans-serif';
      g.fillText('Geser Matikan', W / 2 + 24, 317);
      if (darkA > 0.01) {
        g.fillStyle = `rgba(5, 7, 12, ${darkA.toFixed(3)})`;
        g.fillRect(0, 0, W, H);
      }
    } else if (mode === 'healthy') {
      rr(56, 360, W - 112, 250, 28);
      g.fillStyle = 'rgba(255,255,255,0.95)';
      g.fill();
      g.fillStyle = '#0FA968';
      g.beginPath(); g.arc(W / 2, 434, 42, 0, Math.PI * 2); g.fill();
      g.strokeStyle = '#FFFFFF';
      g.lineWidth = 8;
      g.lineCap = 'round';
      g.beginPath();
      g.moveTo(W / 2 - 18, 436);
      g.lineTo(W / 2 - 4, 450);
      g.lineTo(W / 2 + 20, 420);
      g.stroke();
      g.fillStyle = '#261A66';
      g.font = '800 32px Plus Jakarta Sans, sans-serif';
      g.fillText('KERING & AMAN', W / 2, 520);
      g.fillStyle = '#0FA968';
      g.font = '700 24px Plus Jakarta Sans, sans-serif';
      g.fillText('Siap Dinyalakan Normal', W / 2, 564);
    }

    tex.needsUpdate = true;
  }

  draw('wet', 0, 0);
  return { canvas: c, tex, draw };
}

// ---------------------------------------------------------------------------
// 2. Extreme Macro USB-C Receptacle + Starch Dust + Sticky Crust (S08-S09)
//    Scale: 1 unit ~ 1 cm macro display (port width ~ 1.78, height ~ 0.64)
// ---------------------------------------------------------------------------
export function buildMacroUSBC() {
  const root = new THREE.Group();
  const r = makeRng(2508);

  const steelMat = new THREE.MeshPhysicalMaterial({
    color: 0xCBD5E1, metalness: 0.92, roughness: 0.24, clearcoat: 0.35
  });
  const innerMetalMat = new THREE.MeshPhysicalMaterial({
    color: 0x64748B, metalness: 0.85, roughness: 0.32
  });
  const tongueMat = new THREE.MeshPhysicalMaterial({
    color: 0x161820, metalness: 0.1, roughness: 0.45
  });
  const goldPinMat = new THREE.MeshPhysicalMaterial({
    color: 0xF5B82E, metalness: 0.96, roughness: 0.18, clearcoat: 0.5
  });

  // Cutaway U-shaped bottom half of oval stainless steel USB-C shell so pins inside are 100% visible!
  const shellW = 1.78, shellH = 0.64, shellD = 1.65;
  const shape = new THREE.Shape();
  const rad = shellH * 0.5;
  const hw = shellW * 0.5 - rad;
  // Lower half cutaway arc (-180 deg to 0 deg) with thick wall
  shape.moveTo(-hw - rad, 0.06);
  shape.absarc(-hw, 0, rad, Math.PI, Math.PI * 1.5, false);
  shape.lineTo(hw, -rad);
  shape.absarc(hw, 0, rad, -Math.PI * 0.5, 0.0, false);
  shape.lineTo(hw + rad, 0.06);
  shape.lineTo(hw + rad - 0.07, 0.06);
  shape.absarc(hw, 0, rad - 0.07, 0.0, -Math.PI * 0.5, true);
  shape.lineTo(-hw, -(rad - 0.07));
  shape.absarc(-hw, 0, rad - 0.07, Math.PI * 1.5, Math.PI, true);
  shape.closePath();

  const shellGeo = new THREE.ExtrudeGeometry(shape, {
    depth: shellD, bevelEnabled: true, bevelSize: 0.025, bevelThickness: 0.025, bevelSegments: 3, curveSegments: 28
  });
  shellGeo.translate(0, 0, -shellD * 0.5);
  const shell = new THREE.Mesh(shellGeo, steelMat);
  shell.castShadow = true; shell.receiveShadow = true;
  root.add(shell);

  // Back wall cap inside USB-C pocket
  const backCap = new THREE.Mesh(new RoundedBoxGeometry(shellW * 0.92, shellH * 0.85, 0.10, 3, 0.04), innerMetalMat);
  backCap.position.set(0, -0.02, -shellD * 0.5);
  root.add(backCap);

  // Surrounding phone frame lip around port
  const frameLip = new THREE.Mesh(new RoundedBoxGeometry(3.2, 0.96, 0.24, 4, 0.08), new THREE.MeshPhysicalMaterial({
    color: 0x3B4457, metalness: 0.82, roughness: 0.28
  }));
  frameLip.position.set(0, -0.46, shellD * 0.42);
  root.add(frameLip);

  // Central tongue + 12 gold contact pins on top surface of tongue
  const tongue = new THREE.Mesh(new RoundedBoxGeometry(1.32, 0.14, 1.38, 3, 0.03), tongueMat);
  tongue.position.set(0, -0.04, -0.06);
  tongue.castShadow = true; tongue.receiveShadow = true;
  root.add(tongue);

  const pins = [];
  for (let i = 0; i < 12; i++) {
    const px = -0.52 + i * (1.04 / 11);
    const pin = new THREE.Mesh(new RoundedBoxGeometry(0.048, 0.036, 1.12, 2, 0.01), goldPinMat);
    pin.position.set(px, 0.038, 0.02);
    pin.castShadow = true;
    root.add(pin);
    pins.push(pin);
  }

  // Water drops trapped around pins
  const waterMat = new THREE.MeshPhysicalMaterial({
    color: 0x38BDF8, roughness: 0.06, metalness: 0.0, clearcoat: 1.0, transparent: true, opacity: 0.78
  });
  const waterDrops = [];
  for (let i = 0; i < 10; i++) {
    const wd = new THREE.Mesh(new THREE.SphereGeometry(0.065 + r() * 0.055, 16, 12), waterMat);
    wd.scale.set(1.2, 0.45, 1.2);
    wd.position.set((r() - 0.5) * 1.15, 0.05, (r() - 0.5) * 0.95);
    root.add(wd);
    waterDrops.push(wd);
  }

  // Swirling white starch dust particles (160 points)
  const dustCount = 160;
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeeds = Float32Array.from({ length: dustCount * 4 }, () => r());
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dustSprite = (() => {
    const c = makeCanvas(64, 64);
    const x = c.getContext('2d');
    const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(255,250,240,1)');
    gr.addColorStop(0.45, 'rgba(248,242,225,0.75)');
    gr.addColorStop(1, 'rgba(248,242,225,0)');
    x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })();
  const dustMat = new THREE.PointsMaterial({
    size: 0.095, map: dustSprite, color: 0xFFFBEB, transparent: true, opacity: 0.9, depthWrite: false
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  root.add(dustPoints);

  // Small rice crumb shards falling into opening
  const crumbMat = new THREE.MeshPhysicalMaterial({ color: 0xF5EFE0, roughness: 0.55 });
  const crumbsGroup = new THREE.Group();
  const crumbs = [];
  for (let i = 0; i < 20; i++) {
    const cm = new THREE.Mesh(new RoundedBoxGeometry(0.055 + r() * 0.04, 0.03 + r() * 0.025, 0.09 + r() * 0.07, 2, 0.012), crumbMat);
    const rx = (r() - 0.5) * 1.25;
    const rz0 = 1.65 + r() * 1.4;
    const rz1 = -0.35 + r() * 0.95;
    cm.rotation.set(r() * 3, r() * 3, r() * 3);
    crumbsGroup.add(cm);
    crumbs.push({ mesh: cm, x: rx, y0: 0.45 + r() * 0.45, y1: -0.05 + r() * 0.14, z0: rz0, z1: rz1, delay: r() * 0.45 });
  }
  root.add(crumbsGroup);

  // Sticky hardened starch crust blobs coating gold pins in S09
  const crustMat = new THREE.MeshPhysicalMaterial({
    color: 0xC8A878, roughness: 0.86, metalness: 0.02
  });
  const crustGroup = new THREE.Group();
  const crustBlobs = [];
  for (let i = 0; i < 28; i++) {
    const cb = new THREE.Mesh(new THREE.DodecahedronGeometry(0.052 + r() * 0.042, 1), crustMat);
    cb.scale.set(1.20, 0.55, 1.30);
    cb.position.set((r() - 0.5) * 1.12, 0.045 + r() * 0.025, -0.35 + r() * 0.82);
    cb.rotation.set(r() * 3, r() * 3, r() * 3);
    crustGroup.add(cb);
    crustBlobs.push(cb);
  }
  root.add(crustGroup);

  function update(t, dustProg = 0, crustProg = 0) {
    dustMat.opacity = Math.min(0.95, dustProg * 1.4);
    for (let i = 0; i < dustCount; i++) {
      const s0 = dustSeeds[i * 4], s1 = dustSeeds[i * 4 + 1], s2 = dustSeeds[i * 4 + 2], s3 = dustSeeds[i * 4 + 3];
      const u = Math.min(1, Math.max(0, dustProg * 1.25 - s3 * 0.25));
      const x = (s0 - 0.5) * 1.65 * (1 - u * 0.25) + Math.sin(t * 3.5 + s1 * 12) * 0.04;
      const y = (1 - u) * (0.2 + s1 * 0.85) + u * (-0.08 + s1 * 0.22);
      const z = (1 - u) * (1.8 + s2 * 1.4) + u * (-0.45 + s2 * 1.05);
      dustPos[i * 3] = x;
      dustPos[i * 3 + 1] = y;
      dustPos[i * 3 + 2] = z;
    }
    dustGeo.attributes.position.needsUpdate = true;

    crumbs.forEach((c) => {
      const u = Math.min(1, Math.max(0, (dustProg - c.delay) / 0.55));
      const ease = 1 - Math.pow(1 - u, 3);
      c.mesh.visible = dustProg > 0.02;
      c.mesh.position.set(c.x, c.y0 + (c.y1 - c.y0) * ease, c.z0 + (c.z1 - c.z0) * ease);
    });

    crustGroup.visible = crustProg > 0.01;
    crustBlobs.forEach((cb, idx) => {
      const localU = Math.min(1, Math.max(0, crustProg * 1.4 - (idx / crustBlobs.length) * 0.4));
      cb.scale.set(1.20 * localU, 0.55 * localU, 1.30 * localU);
    });
    // Water drops shrink as they mix into hardened crust
    waterDrops.forEach((wd) => {
      const wScale = Math.max(0.15, 1.0 - crustProg * 0.85);
      wd.scale.set(1.2 * wScale, 0.45 * wScale, 1.2 * wScale);
    });
  }

  return { group: root, update };
}

// ---------------------------------------------------------------------------
// 3. Detailed Motherboard PCB (parts3d.js grade) + Electric Arcs & Corrosion (S10-S11)
// ---------------------------------------------------------------------------
export function buildMacroMotherboard() {
  const root = new THREE.Group();
  const r = makeRng(2510);
  const bw = 4.2, bd = 2.8, bt = 0.16;

  // High-res PCB Canvas Texture (45 deg copper traces, gold vias, silkscreen)
  const cw = 1024, ch = 680;
  const c = makeCanvas(cw, ch);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#0A3E25';
  ctx.fillRect(0, 0, cw, ch);
  ctx.fillStyle = 'rgba(31, 122, 73, 0.24)';
  for (let i = 0; i < 12; i++) ctx.fillRect(r() * cw, r() * ch, r() * cw * 0.35, r() * ch * 0.35);

  const dirs = [0, Math.PI / 2, Math.PI, -Math.PI / 2];
  for (let b = 0; b < 22; b++) {
    const n = 2 + Math.floor(r() * 4);
    let x = 80 + r() * (cw - 160), y = 60 + r() * (ch - 120);
    let dir = dirs[Math.floor(r() * 4)];
    const pts = [[x, y]];
    for (let s = 0; s < 3; s++) {
      const len = 48 + r() * 140;
      x = Math.max(40, Math.min(cw - 40, x + Math.cos(dir) * len));
      y = Math.max(40, Math.min(ch - 40, y + Math.sin(dir) * len));
      pts.push([x, y]);
      dir += (r() < 0.5 ? -1 : 1) * (Math.PI / 4);
    }
    for (let k = 0; k < n; k++) {
      ctx.strokeStyle = 'rgba(84, 198, 128, 0.80)';
      ctx.lineWidth = 4;
      ctx.beginPath();
      pts.forEach(([px0, py0], i) => {
        const a = i < pts.length - 1 ? Math.atan2(pts[i + 1][1] - py0, pts[i + 1][0] - px0) : Math.atan2(py0 - pts[i - 1][1], px0 - pts[i - 1][0]);
        const ox = -Math.sin(a) * 11 * k, oy = Math.cos(a) * 11 * k;
        i ? ctx.lineTo(px0 + ox, py0 + oy) : ctx.moveTo(px0 + ox, py0 + oy);
      });
      ctx.stroke();
      const [ex, ey] = pts[pts.length - 1];
      const a = Math.atan2(ey - pts[pts.length - 2][1], ex - pts[pts.length - 2][0]);
      ctx.fillStyle = '#D4AF37';
      ctx.beginPath();
      ctx.arc(ex - Math.sin(a) * 11 * k, ey + Math.cos(a) * 11 * k, 5.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  ctx.strokeStyle = 'rgba(241,245,249,0.75)';
  ctx.fillStyle = 'rgba(241,245,249,0.75)';
  ctx.lineWidth = 2.5;
  ctx.font = '700 18px monospace';
  for (let i = 0; i < 16; i++) {
    const sx = 60 + r() * (cw - 160), sy = 60 + r() * (ch - 120);
    ctx.strokeRect(sx, sy, 32 + r() * 48, 22 + r() * 34);
    ctx.fillText(`${'RCUJL'[Math.floor(r() * 5)]}${10 + i}`, sx, sy - 6);
  }
  const pcbMap = new THREE.CanvasTexture(c);
  pcbMap.colorSpace = THREE.SRGBColorSpace;
  const pcbTopMat = new THREE.MeshPhysicalMaterial({ map: pcbMap, roughness: 0.36, clearcoat: 0.65, clearcoatRoughness: 0.22 });
  const pcbEdgeMat = new THREE.MeshPhysicalMaterial({ color: 0x7D7650, roughness: 0.72 });
  const board = new THREE.Mesh(new THREE.BoxGeometry(bw, bt, bd), [pcbEdgeMat, pcbEdgeMat, pcbTopMat, pcbEdgeMat, pcbEdgeMat, pcbEdgeMat]);
  board.receiveShadow = true;
  root.add(board);

  // Corner Gold Mounting Rings
  const goldMat = new THREE.MeshPhysicalMaterial({ color: 0xE5B43B, metalness: 0.96, roughness: 0.20 });
  const copperMat = new THREE.MeshPhysicalMaterial({ color: 0xD47D44, metalness: 0.94, roughness: 0.28 });
  const solderMat = new THREE.MeshPhysicalMaterial({ color: 0xCBD5E1, metalness: 0.96, roughness: 0.18 });
  for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.032, 12, 24), goldMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(sx * (bw * 0.5 - 0.22), bt * 0.5 + 0.004, sz * (bd * 0.5 - 0.22));
    root.add(ring);
  }

  // Main PMIC / SoC Chip with laser marking & 36 gold/solder gull-wing leads
  const icW = 0.92, icD = 0.92, icH = 0.14;
  const icCanvas = makeCanvas(512, 512);
  const ig = icCanvas.getContext('2d');
  ig.fillStyle = '#15171C';
  ig.fillRect(0, 0, 512, 512);
  ig.fillStyle = 'rgba(226, 232, 240, 0.88)';
  ig.textAlign = 'center';
  ig.font = '800 72px Plus Jakarta Sans, sans-serif';
  ig.fillText('PMIC', 256, 235);
  ig.font = '700 44px monospace';
  ig.fillStyle = 'rgba(148, 163, 184, 0.85)';
  ig.fillText('PWR-CTRL', 256, 305);
  ig.beginPath(); ig.arc(72, 76, 18, 0, Math.PI * 2); ig.fillStyle = '#06070A'; ig.fill();
  const icTex = new THREE.CanvasTexture(icCanvas);
  icTex.colorSpace = THREE.SRGBColorSpace;
  const icTopMat = new THREE.MeshPhysicalMaterial({ map: icTex, roughness: 0.45, clearcoat: 0.2 });
  const icSideMat = new THREE.MeshPhysicalMaterial({ color: 0x121318, roughness: 0.55 });
  const icBody = new THREE.Mesh(new RoundedBoxGeometry(icW, icH, icD, 3, 0.025), icSideMat);
  icBody.position.set(-0.35, bt * 0.5 + icH * 0.5, 0.05);
  icBody.castShadow = true;
  root.add(icBody);
  const icCap = new THREE.Mesh(new THREE.PlaneGeometry(icW - 0.04, icD - 0.04), icTopMat);
  icCap.rotation.x = -Math.PI / 2;
  icCap.position.set(-0.35, bt * 0.5 + icH + 0.002, 0.05);
  root.add(icCap);

  const chipLeads = [];
  for (let side = 0; side < 4; side++) {
    for (let i = 0; i < 9; i++) {
      const u = -0.36 + i * 0.09;
      const lead = new THREE.Mesh(new THREE.BoxGeometry(0.044, 0.045, 0.14), goldMat.clone());
      const holder = new THREE.Group();
      holder.position.set(-0.35, bt * 0.5 + 0.02, 0.05);
      holder.rotation.y = side * (Math.PI / 2);
      lead.position.set(u, 0, icD * 0.5 + 0.05);
      holder.add(lead);
      root.add(holder);
      chipLeads.push(lead);
    }
  }

  // Brushed Steel EMI Shield Can
  const shieldCan = new THREE.Mesh(
    new RoundedBoxGeometry(1.18, 0.22, 1.35, 3, 0.04),
    new THREE.MeshPhysicalMaterial({ color: 0xB8C0CC, metalness: 0.90, roughness: 0.26 })
  );
  shieldCan.position.set(1.08, bt * 0.5 + 0.11, -0.25);
  shieldCan.castShadow = true;
  root.add(shieldCan);

  // SMD Capacitors & Resistors + Exposed Copper Bus Traces
  const smdDark = new THREE.MeshPhysicalMaterial({ color: 0x1A1B20, roughness: 0.45 });
  const smdTan = new THREE.MeshPhysicalMaterial({ color: 0xB48752, roughness: 0.45 });
  for (let i = 0; i < 16; i++) {
    const sx = -1.65 + (i % 4) * 0.22;
    const sz = -0.95 + Math.floor(i / 4) * 0.26;
    const grp = new THREE.Group();
    const b = new THREE.Mesh(new RoundedBoxGeometry(0.11, 0.055, 0.065, 2, 0.01), i % 2 === 0 ? smdTan : smdDark);
    const t1 = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.058, 0.068), solderMat); t1.position.x = -0.05;
    const t2 = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.058, 0.068), solderMat); t2.position.x = 0.05;
    grp.add(b, t1, t2);
    grp.position.set(sx, bt * 0.5 + 0.028, sz);
    root.add(grp);
  }
  // Exposed hero copper bus bars right next to PMIC where water bridges pins
  const busPins = [];
  for (let i = 0; i < 6; i++) {
    const bus = new THREE.Mesh(new RoundedBoxGeometry(0.08, 0.028, 0.72, 2, 0.008), copperMat.clone());
    bus.position.set(-0.72 + i * 0.15, bt * 0.5 + 0.014, 0.92);
    root.add(bus);
    busPins.push(bus);
  }

  // Translucent Water Puddle bridging IC leads & copper bus
  const puddleMat = new THREE.MeshPhysicalMaterial({
    color: 0x38BDF8, roughness: 0.05, clearcoat: 1.0, transparent: true, opacity: 0.74
  });
  const puddle = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.74, 0.028, 32), puddleMat);
  puddle.scale.set(1.18, 1.0, 0.92);
  puddle.position.set(-0.35, bt * 0.5 + 0.018, 0.58);
  root.add(puddle);

  // Electric Short-Circuit Arcs (deterministic jagged bolts)
  const arcsGroup = new THREE.Group();
  const arcMat = new THREE.MeshBasicMaterial({ color: 0x38BDF8, toneMapped: false });
  const arcHotMat = new THREE.MeshBasicMaterial({ color: 0xFF922B, toneMapped: false });
  const arcMeshes = [];
  const arcSpecs = [
    [new THREE.Vector3(-0.68, bt * 0.5 + 0.04, 0.62), new THREE.Vector3(-0.18, bt * 0.5 + 0.06, 0.50)],
    [new THREE.Vector3(-0.22, bt * 0.5 + 0.06, 0.52), new THREE.Vector3(-0.55, bt * 0.5 + 0.05, 0.85)],
    [new THREE.Vector3(-0.72, bt * 0.5 + 0.05, 0.92), new THREE.Vector3(0.04, bt * 0.5 + 0.05, 0.72)],
  ];
  arcSpecs.forEach(([pA, pB], idx) => {
    const pts = [];
    for (let k = 0; k <= 8; k++) {
      const u = k / 8;
      const p = pA.clone().lerp(pB, u);
      if (k > 0 && k < 8) {
        p.x += (r() - 0.5) * 0.14;
        p.y += 0.04 + r() * 0.10;
        p.z += (r() - 0.5) * 0.14;
      }
      pts.push(p);
    }
    const mesh = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.018, 8, false), idx % 2 === 0 ? arcMat : arcHotMat);
    arcsGroup.add(mesh);
    arcMeshes.push(mesh);
  });
  const shortLight = new THREE.PointLight(0x38BDF8, 0.0, 2.5, 1.5);
  shortLight.position.set(-0.35, bt * 0.5 + 0.35, 0.58);
  arcsGroup.add(shortLight);
  root.add(arcsGroup);

  // Verdigris / Green-Blue Copper Oxide Corrosion Clusters (S11)
  const corrMat = new THREE.MeshPhysicalMaterial({ color: 0x10B981, roughness: 0.92, metalness: 0.05 });
  const corrDarkMat = new THREE.MeshPhysicalMaterial({ color: 0x0F766E, roughness: 0.95, metalness: 0.02 });
  const corrGroup = new THREE.Group();
  const corrNodes = [];
  for (let i = 0; i < 40; i++) {
    const cm = new THREE.Mesh(new THREE.DodecahedronGeometry(0.030 + r() * 0.036, 1), i % 2 === 0 ? corrMat : corrDarkMat);
    cm.position.set(-0.78 + r() * 0.90, bt * 0.5 + 0.028 + r() * 0.025, 0.44 + r() * 0.61);
    cm.rotation.set(r() * 3, r() * 3, r() * 3);
    corrGroup.add(cm);
    corrNodes.push(cm);
  }
  root.add(corrGroup);

  function update(t, shortProg = 0, corrProg = 0) {
    // Flickering electric arcs during short circuit
    arcsGroup.visible = shortProg > 0.02;
    if (shortProg > 0.02) {
      const pulse = 0.4 + 0.6 * Math.abs(Math.sin(t * 28.0));
      shortLight.intensity = shortProg * 3.8 * pulse;
      arcMeshes.forEach((m, idx) => {
        m.visible = Math.sin(t * 32.0 + idx * 2.1) > -0.35;
        m.scale.y = 0.8 + 0.45 * Math.sin(t * 22.0 + idx);
      });
    } else {
      shortLight.intensity = 0;
    }

    // Corrosion crystals grow & pins tarnish from gold/copper -> dark oxidized teal
    corrGroup.visible = corrProg > 0.01;
    corrNodes.forEach((cn, idx) => {
      const u = Math.min(1, Math.max(0, corrProg * 1.4 - (idx / corrNodes.length) * 0.4));
      cn.scale.setScalar(0.001 + u);
    });
    const cGold = new THREE.Color(0xE5B43B);
    const cRust = new THREE.Color(0x1E6B5C);
    chipLeads.forEach((l, idx) => {
      if (idx >= 18) l.material.color.copy(cGold).lerp(cRust, corrProg * 0.92);
    });
    const cCop = new THREE.Color(0xD47D44);
    busPins.forEach((bp) => bp.material.color.copy(cCop).lerp(cRust, corrProg * 0.95));
  }

  return { group: root, update };
}

// ---------------------------------------------------------------------------
// 4. Water Splash Crown & Dynamic Airflow Ribbons
// ---------------------------------------------------------------------------
export function buildWaterSplashCrown() {
  const grp = new THREE.Group();
  const r = makeRng(2501);
  const waterMat = new THREE.MeshPhysicalMaterial({
    color: 0x7DD3FC, roughness: 0.05, metalness: 0.0, clearcoat: 1.0, transparent: true, opacity: 0.76
  });

  // Ring puddle base
  const puddle = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.25, 0.025, 40), waterMat);
  puddle.position.y = 0.012;
  grp.add(puddle);

  // Expanding splash ring torus
  const ripple = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.022, 12, 48), waterMat);
  ripple.rotation.x = Math.PI / 2;
  ripple.position.y = 0.03;
  grp.add(ripple);

  // 16 sculpted water arcs & 22 flying splash droplets
  const drops = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2 + (r() - 0.5) * 0.2;
    const rad = 0.45 + r() * 0.48;
    const h = 0.14 + r() * 0.62;
    const sz = 0.032 + r() * 0.038;
    const d = new THREE.Mesh(new THREE.SphereGeometry(sz, 12, 10), waterMat);
    d.scale.set(0.85, 1.45, 0.85);
    d.position.set(Math.cos(a) * rad, h, Math.sin(a) * rad * 0.65);
    grp.add(d);
    drops.push({ mesh: d, a, rad, h, sz, speed: 0.8 + r() * 0.8 });
  }

  function update(t, prog = 1) {
    const s = 0.7 + prog * 0.55;
    ripple.scale.setScalar(s);
    drops.forEach((d) => {
      const dy = Math.sin(t * 4.5 * d.speed + d.a) * 0.06;
      d.mesh.position.set(
        Math.cos(d.a) * d.rad * (0.85 + 0.25 * prog),
        Math.max(0.04, d.h * (0.6 + 0.5 * prog) + dy),
        Math.sin(d.a) * d.rad * 0.65 * (0.85 + 0.25 * prog)
      );
    });
  }

  return { group: grp, update };
}

export function buildAirflowStream({ colorHex = 0x38BDF8, count = 7, length = 1.65, spread = 0.42 } = {}) {
  const grp = new THREE.Group();
  const r = makeRng(colorHex);
  const mat = new THREE.MeshBasicMaterial({
    color: colorHex, transparent: true, opacity: 0.72, toneMapped: false
  });
  const ribbons = [];
  for (let i = 0; i < count; i++) {
    const oy = ((i / (count - 1)) - 0.5) * spread;
    const oz = (r() - 0.5) * spread * 0.8;
    const pts = [];
    for (let k = 0; k <= 10; k++) {
      const u = k / 10;
      pts.push(new THREE.Vector3(u * length, oy + Math.sin(u * Math.PI * 2 + i) * 0.055, oz + Math.cos(u * Math.PI * 2 + i) * 0.045));
    }
    const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 28, 0.015, 6, false), mat.clone());
    grp.add(tube);
    // Flowing bead riding along each streamline
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.032, 10, 8), new THREE.MeshBasicMaterial({ color: 0xFFFFFF, toneMapped: false }));
    bead.scale.set(2.2, 0.7, 0.7);
    grp.add(bead);
    ribbons.push({ tube, bead, curve: new THREE.CatmullRomCurve3(pts), phase: i / count });
  }

  function update(t, alpha = 1, speed = 1.4) {
    grp.visible = alpha > 0.02;
    if (!grp.visible) return;
    ribbons.forEach((rb, idx) => {
      const u = ((t * speed + rb.phase) % 1 + 1) % 1;
      rb.curve.getPointAt(u, rb.bead.position);
      rb.tube.material.opacity = alpha * (0.45 + 0.35 * Math.sin(t * 5 + idx));
      rb.bead.visible = alpha > 0.25;
    });
  }

  return { group: grp, update };
}
