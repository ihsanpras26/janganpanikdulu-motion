// Studio-grade procedural engineering parts, PBR normal maps, and live screen canvas for EP25
// Built on d:\motion v2\kit\engine\parts3d.js & examples\hp-lemot\hp.js principles.
// 100% deterministic (seeded Mulberry32 PRNG, zero wall-clock or Math.random()).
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

function makeGranularNormalMap(seed = 77, size = 256, dots = 900, strength = 2.4) {
  const c = makeCanvas(size, size);
  const ctx = c.getContext('2d');
  const r = makeRng(seed);
  ctx.fillStyle = '#808080';
  ctx.fillRect(0, 0, size, size);
  for (let i = 0; i < dots; i++) {
    const x = r() * size;
    const y = r() * size;
    const rad = 2 + r() * 8;
    const bright = r() > 0.35;
    const g = ctx.createRadialGradient(x, y, 0, x, y, rad);
    g.addColorStop(0, bright ? 'rgba(255,255,255,0.75)' : 'rgba(20,20,20,0.65)');
    g.addColorStop(1, 'rgba(128,128,128,0)');
    ctx.fillStyle = g;
    ctx.fillRect(x - rad, y - rad, rad * 2, rad * 2);
  }
  return normalFromCanvas(c, strength);
}

function makeBrushedRoughnessMap(seed = 19) {
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  const r = makeRng(seed);
  ctx.fillStyle = '#7c7c7c';
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 2200; i++) {
    const y = r() * 512;
    const v = r() < 0.5 ? 235 : 25;
    ctx.strokeStyle = `rgba(${v},${v},${v},${(0.04 + r() * 0.08).toFixed(3)})`;
    ctx.lineWidth = 0.6 + r() * 1.1;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(512, y + (r() - 0.5) * 2.2);
    ctx.stroke();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(2, 2);
  return t;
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
      const v = 0.70 + 0.20 * Math.pow(ring, 2.2) + 0.08 * n;
      const i = (y * w + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.min(255, v * 255);
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  ctx.strokeStyle = 'rgba(70,42,20,0.14)';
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

  const nrm = normalFromCanvas(c, 0.80);
  nrm.repeat.set(repeatX, repeatY);

  return new THREE.MeshPhysicalMaterial({
    color,
    map,
    normalMap: nrm,
    normalScale: new THREE.Vector2(0.25, 0.25),
    roughness: 0.44,
    clearcoat: 0.30,
    clearcoatRoughness: 0.22
  });
}

export function makeTileTexture({ bg = '#EDF2F8', line = '#CBD5E1', cols = 6, rows = 6 } = {}) {
  const s = 512;
  const c = makeCanvas(s, s);
  const ctx = c.getContext('2d');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, s, s);
  ctx.strokeStyle = line;
  ctx.lineWidth = 4;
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
  g.addColorStop(0.66, botHex);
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
  g.addColorStop(0, 'rgba(15,23,42,0.50)');
  g.addColorStop(0.55, 'rgba(15,23,42,0.18)');
  g.addColorStop(1, 'rgba(15,23,42,0)');
  x.fillStyle = g;
  x.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

// ---------------------------------------------------------------------------
// 1. Live Dynamic Smartphone Screen (512 x 1024 CanvasTexture, 30fps smooth)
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
    const tBucket = Math.round(t * 20);
    const pBucket = Math.round(prog * 60);
    const key = `${mode}|${tBucket}|${pBucket}`;
    if (key === lastKey) return;
    lastKey = key;

    g.clearRect(0, 0, W, H);
    if (mode === 'off' || mode === 'xray_dim') {
      g.fillStyle = mode === 'off' ? '#0B0F18' : '#06080D';
      g.fillRect(0, 0, W, H);
      // Subtle diagonal glass specular reflection even when screen is off
      const offGlare = g.createLinearGradient(0, 0, W, H * 0.75);
      offGlare.addColorStop(0, 'rgba(255,255,255,0.06)');
      offGlare.addColorStop(0.32, 'rgba(255,255,255,0.015)');
      offGlare.addColorStop(0.5, 'rgba(255,255,255,0)');
      g.fillStyle = offGlare;
      g.fillRect(0, 0, W, H);
      return void (tex.needsUpdate = true);
    }

    // Crisp editorial wallpaper base
    const grad = g.createLinearGradient(0, 0, W * 0.85, H);
    if (mode === 'healthy') {
      grad.addColorStop(0, '#1D4ED8');
      grad.addColorStop(0.52, '#261A66');
      grad.addColorStop(1, '#0FA968');
    } else {
      grad.addColorStop(0, '#1E3A8A');
      grad.addColorStop(0.52, '#0284C7');
      grad.addColorStop(1, '#38BDF8');
    }
    g.fillStyle = grad;
    g.fillRect(0, 0, W, H);

    // Status bar (Time left, Signal bars + Battery outline right - zero fake percentages needed, clean vector icons)
    g.fillStyle = '#FFFFFF';
    g.font = '700 23px Plus Jakarta Sans, sans-serif';
    g.textAlign = 'left';
    g.fillText('09:41', 42, 60);
    for (let b = 0; b < 4; b++) {
      const bh = 7 + b * 3.5;
      rr(W - 118 + b * 8, 59 - bh, 5, bh, 2);
      g.fillStyle = '#FFFFFF';
      g.fill();
    }
    g.strokeStyle = 'rgba(255,255,255,0.9)';
    g.lineWidth = 2.4;
    rr(W - 76, 42, 34, 18, 5);
    g.stroke();
    g.fillStyle = mode === 'healthy' ? '#4ADE80' : '#FFFFFF';
    rr(W - 73, 45, 24, 12, 3);
    g.fill();
    g.fillStyle = 'rgba(255,255,255,0.9)';
    rr(W - 40, 47, 3.5, 8, 1.5);
    g.fill();

    // Lockscreen Clock
    g.textAlign = 'center';
    g.font = '800 110px Plus Jakarta Sans, sans-serif';
    g.fillStyle = 'rgba(255,255,255,0.97)';
    g.fillText('09:41', W / 2, 232);
    g.font = '600 26px Plus Jakarta Sans, sans-serif';
    g.fillStyle = 'rgba(255,255,255,0.84)';
    g.fillText('Selasa, 15 Desember', W / 2, 278);

    // App icon grid
    const iconCols = ['#EF5F18', '#0FA968', '#F59E0B', '#EC4899', '#3B82F6', '#8B5CF6', '#10B981', '#6366F1'];
    for (let row = 0; row < 2; row++) {
      for (let col = 0; col < 4; col++) {
        const ix = 68 + col * 102;
        const iy = 664 + row * 110;
        rr(ix, iy, 74, 74, 19);
        g.fillStyle = iconCols[row * 4 + col];
        g.fill();
        g.fillStyle = 'rgba(255,255,255,0.30)';
        rr(ix + 13, iy + 12, 48, 18, 7);
        g.fill();
      }
    }

    // Bottom home indicator bar
    rr(W / 2 - 74, H - 34, 148, 8, 4);
    g.fillStyle = 'rgba(255,255,255,0.75)';
    g.fill();

    if (mode === 'wet') {
      // Refractive water droplets slowly creeping down glass surface
      const r = makeRng(99);
      for (let i = 0; i < 20; i++) {
        const dx = 48 + r() * (W - 96) + Math.sin(t * 2.4 + i) * 2.5;
        const baseDy = 110 + r() * (H - 220);
        const slide = (t * (10 + (i % 5) * 6)) % 75;
        const dy = baseDy + slide * 0.45;
        const dr = 9 + r() * 21;
        // Subtle drop shadow under water bead
        g.fillStyle = 'rgba(8,28,58,0.22)';
        g.beginPath(); g.arc(dx + 2, dy + 4, dr, 0, Math.PI * 2); g.fill();
        // Translucent lens body
        g.fillStyle = 'rgba(224,242,254,0.44)';
        g.beginPath(); g.arc(dx, dy, dr, 0, Math.PI * 2); g.fill();
        g.strokeStyle = 'rgba(255,255,255,0.55)';
        g.lineWidth = 1.8;
        g.stroke();
        // Crisp upper-left specular glint
        g.fillStyle = 'rgba(255,255,255,0.92)';
        g.beginPath(); g.arc(dx - dr * 0.32, dy - dr * 0.32, dr * 0.26, 0, Math.PI * 2); g.fill();
      }
    } else if (mode === 'apple_warn') {
      const pop = Math.min(1, Math.max(0.01, prog > 0 ? prog : 1));
      const pulse = 0.5 + 0.5 * Math.sin(t * 7.5);
      g.fillStyle = 'rgba(8, 12, 24, 0.76)';
      g.fillRect(0, 0, W, H);

      g.save();
      const sc = 0.88 + 0.12 * pop;
      g.translate(W / 2, 505);
      g.scale(sc, sc);
      g.translate(-W / 2, -505);

      // Pulsing outer red alert halo
      rr(38, 312, W - 76, 386, 38);
      g.fillStyle = `rgba(225, 29, 72, ${(0.18 + 0.18 * pulse).toFixed(3)})`;
      g.fill();

      rr(46, 320, W - 92, 370, 32);
      g.fillStyle = '#FFFFFF';
      g.fill();
      g.strokeStyle = '#E11D48';
      g.lineWidth = 6;
      g.stroke();

      // Liquid-drop warning emblem
      g.fillStyle = '#FFE4E6';
      g.beginPath(); g.arc(W / 2, 404, 46, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#E11D48';
      g.beginPath();
      g.moveTo(W / 2, 372);
      g.quadraticCurveTo(W / 2 + 28, 404, W / 2 + 22, 420);
      g.arc(W / 2, 418, 22, 0.15, Math.PI - 0.15, false);
      g.quadraticCurveTo(W / 2 - 28, 404, W / 2, 372);
      g.fill();
      g.fillStyle = '#FFFFFF';
      g.font = '800 28px Plus Jakarta Sans, sans-serif';
      g.fillText('!', W / 2, 428);

      g.fillStyle = '#261A66';
      g.font = '800 33px Plus Jakarta Sans, sans-serif';
      g.fillText('Cairan Terdeteksi', W / 2, 496);
      g.fillStyle = '#475569';
      g.font = '600 24px Plus Jakarta Sans, sans-serif';
      g.fillText('Jangan cas atau masukin', W / 2, 542);
      g.fillText('HP ke dalam beras!', W / 2, 576);

      rr(86, 612, W - 172, 54, 27);
      g.fillStyle = '#E11D48';
      g.fill();
      g.fillStyle = '#FFFFFF';
      g.font = '800 23px Plus Jakarta Sans, sans-serif';
      g.fillText('DILARANG RESMI', W / 2, 647);
      g.restore();
    } else if (mode === 'power_off') {
      const slideU = Math.min(1, prog / 0.62);
      const darkA = Math.min(1, Math.max(0, (prog - 0.56) / 0.36));
      g.fillStyle = 'rgba(7, 10, 22, 0.80)';
      g.fillRect(0, 0, W, H);
      rr(58, 338, W - 116, 98, 49);
      g.fillStyle = 'rgba(255,255,255,0.18)';
      g.fill();
      g.strokeStyle = 'rgba(255,255,255,0.34)';
      g.lineWidth = 2.5;
      g.stroke();

      const knobX = 108 + slideU * (W - 216);
      // Red fill trailing the power-off slider
      rr(64, 344, Math.max(88, knobX - 20), 86, 43);
      g.fillStyle = 'rgba(225, 29, 72, 0.44)';
      g.fill();

      g.fillStyle = `rgba(255,255,255,${(1 - slideU * 0.85).toFixed(2)})`;
      g.font = '800 26px Plus Jakarta Sans, sans-serif';
      g.fillText('Geser Matikan', W / 2 + 28, 396);

      g.fillStyle = '#E11D48';
      g.beginPath(); g.arc(knobX, 387, 40, 0, Math.PI * 2); g.fill();
      // Power icon inside slider knob
      g.strokeStyle = '#FFFFFF';
      g.lineWidth = 4.5;
      g.lineCap = 'round';
      g.beginPath();
      g.arc(knobX, 389, 14, -Math.PI * 0.3, Math.PI * 1.3, false);
      g.stroke();
      g.beginPath();
      g.moveTo(knobX, 370);
      g.lineTo(knobX, 387);
      g.stroke();

      if (darkA > 0.01) {
        g.fillStyle = `rgba(5, 7, 12, ${darkA.toFixed(3)})`;
        g.fillRect(0, 0, W, H);
      }
    } else if (mode === 'healthy') {
      const pop = Math.min(1, Math.max(0.01, prog > 0 ? prog : 1));
      g.save();
      const sc = 0.90 + 0.10 * pop;
      g.translate(W / 2, 485);
      g.scale(sc, sc);
      g.translate(-W / 2, -485);

      rr(52, 354, W - 104, 258, 30);
      g.fillStyle = 'rgba(255,255,255,0.96)';
      g.fill();
      g.strokeStyle = '#0FA968';
      g.lineWidth = 4;
      g.stroke();

      g.fillStyle = '#A7F3D0';
      g.beginPath(); g.arc(W / 2, 430, 50, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#047857';
      g.beginPath(); g.arc(W / 2, 430, 39, 0, Math.PI * 2); g.fill();
      g.strokeStyle = '#FFFFFF';
      g.lineWidth = 8;
      g.lineCap = 'round';
      g.lineJoin = 'round';
      g.beginPath();
      g.moveTo(W / 2 - 17, 432);
      g.lineTo(W / 2 - 4, 446);
      g.lineTo(W / 2 + 19, 417);
      g.stroke();

      g.fillStyle = '#261A66';
      g.font = '800 33px Plus Jakarta Sans, sans-serif';
      g.fillText('KERING & AMAN', W / 2, 520);
      g.fillStyle = '#065F46';
      g.font = '800 24px Plus Jakarta Sans, sans-serif';
      g.fillText('Siap Dinyalakan Normal', W / 2, 562);
      g.restore();
    }

    // Soft glass reflection sheen across screen (hp-lemot studio finish)
    const glare = g.createLinearGradient(0, 0, W, H * 0.8);
    glare.addColorStop(0, 'rgba(255,255,255,0.08)');
    glare.addColorStop(0.35, 'rgba(255,255,255,0)');
    glare.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = glare;
    g.fillRect(0, 0, W, H);

    tex.needsUpdate = true;
  }

  draw('wet', 0, 0);
  return { canvas: c, tex, draw };
}

// ---------------------------------------------------------------------------
// 2. Extreme Macro USB-C Receptacle + Starch Dust + Granular Meniscus Crust (S08-S09)
// ---------------------------------------------------------------------------
export function buildMacroUSBC() {
  const root = new THREE.Group();
  const r = makeRng(2508);
  const brushedRough = makeBrushedRoughnessMap(2508);
  const starchNrm = makeGranularNormalMap(2509, 256, 1200, 3.0);
  starchNrm.repeat.set(3, 3);

  const steelMat = new THREE.MeshPhysicalMaterial({
    color: 0xD4DCE8, metalness: 0.94, roughness: 0.24, roughnessMap: brushedRough, clearcoat: 0.35
  });
  const innerMetalMat = new THREE.MeshPhysicalMaterial({
    color: 0x526075, metalness: 0.88, roughness: 0.32, roughnessMap: brushedRough
  });
  const tongueMat = new THREE.MeshPhysicalMaterial({
    color: 0x151821, metalness: 0.08, roughness: 0.42, clearcoat: 0.2
  });
  const goldPinMat = new THREE.MeshPhysicalMaterial({
    color: 0xF5BE38, metalness: 0.97, roughness: 0.16, clearcoat: 0.55
  });

  // Cutaway U-shaped bottom half of oval stainless steel USB-C shell
  const shellW = 1.78, shellH = 0.64, shellD = 1.65;
  const shape = new THREE.Shape();
  const rad = shellH * 0.5;
  const hw = shellW * 0.5 - rad;
  shape.moveTo(-hw - rad, 0.08);
  shape.absarc(-hw, 0, rad, Math.PI, Math.PI * 1.5, false);
  shape.lineTo(hw, -rad);
  shape.absarc(hw, 0, rad, -Math.PI * 0.5, 0.0, false);
  shape.lineTo(hw + rad, 0.08);
  shape.lineTo(hw + rad - 0.072, 0.08);
  shape.absarc(hw, 0, rad - 0.072, 0.0, -Math.PI * 0.5, true);
  shape.lineTo(-hw, -(rad - 0.072));
  shape.absarc(-hw, 0, rad - 0.072, Math.PI * 1.5, Math.PI, true);
  shape.closePath();

  const shellGeo = new THREE.ExtrudeGeometry(shape, {
    depth: shellD, bevelEnabled: true, bevelSize: 0.026, bevelThickness: 0.026, bevelSegments: 4, curveSegments: 32
  });
  shellGeo.translate(0, 0, -shellD * 0.5);
  const shell = new THREE.Mesh(shellGeo, steelMat);
  shell.castShadow = true; shell.receiveShadow = true;
  root.add(shell);

  // Back pocket wall + rear ground clips
  const backCap = new THREE.Mesh(new RoundedBoxGeometry(shellW * 0.92, shellH * 0.85, 0.10, 3, 0.04), innerMetalMat);
  backCap.position.set(0, -0.02, -shellD * 0.5);
  root.add(backCap);

  // Surrounding anodized titanium phone frame lip
  const frameLip = new THREE.Mesh(new RoundedBoxGeometry(3.3, 0.96, 0.26, 4, 0.08), new THREE.MeshPhysicalMaterial({
    color: 0x3A4356, metalness: 0.86, roughness: 0.28, roughnessMap: brushedRough
  }));
  frameLip.position.set(0, -0.47, shellD * 0.42);
  root.add(frameLip);

  // Central LCP plastic tongue + stepped 12 gold contact fingers with curved contact tips
  const tongue = new THREE.Mesh(new RoundedBoxGeometry(1.34, 0.14, 1.40, 4, 0.032), tongueMat);
  tongue.position.set(0, -0.04, -0.05);
  tongue.castShadow = true; tongue.receiveShadow = true;
  root.add(tongue);

  const pinXs = [];
  for (let i = 0; i < 12; i++) {
    const px = -0.52 + i * (1.04 / 11);
    pinXs.push(px);
    const pinGrp = new THREE.Group();
    const beam = new THREE.Mesh(new RoundedBoxGeometry(0.046, 0.034, 1.12, 2, 0.01), goldPinMat);
    beam.position.set(px, 0.038, -0.01);
    beam.castShadow = true;
    // Raised mating contact bump near front tip of each USB-C gold finger
    const bump = new THREE.Mesh(new RoundedBoxGeometry(0.044, 0.022, 0.15, 2, 0.009), goldPinMat);
    bump.position.set(px, 0.050, 0.36);
    pinGrp.add(beam, bump);
    root.add(pinGrp);
  }

  // Capillary water meniscus bridges trapped between gold pins
  const waterMat = new THREE.MeshPhysicalMaterial({
    color: 0x38BDF8, roughness: 0.04, metalness: 0.0, clearcoat: 1.0, transparent: true, opacity: 0.80
  });
  const waterDrops = [];
  for (let i = 0; i < 12; i++) {
    const wd = new THREE.Mesh(new THREE.SphereGeometry(0.058 + r() * 0.045, 16, 12), waterMat);
    wd.scale.set(1.25, 0.40, 1.35);
    wd.position.set((r() - 0.5) * 1.10, 0.046, -0.35 + r() * 0.90);
    root.add(wd);
    waterDrops.push(wd);
  }

  // Swirling fine white starch dust cloud (220 particles)
  const dustCount = 220;
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeeds = Float32Array.from({ length: dustCount * 4 }, () => r());
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dustSprite = (() => {
    const c = makeCanvas(64, 64);
    const x = c.getContext('2d');
    const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(255,252,244,1)');
    gr.addColorStop(0.45, 'rgba(248,242,226,0.78)');
    gr.addColorStop(1, 'rgba(248,242,226,0)');
    x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })();
  const dustMat = new THREE.PointsMaterial({
    size: 0.088, map: dustSprite, color: 0xFFFDF7, transparent: true, opacity: 0.92, depthWrite: false
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  root.add(dustPoints);

  // Broken translucent-white rice shard crumbs tumbling into opening
  const crumbMat = new THREE.MeshPhysicalMaterial({
    color: 0xF5F0E3, roughness: 0.48, clearcoat: 0.16, normalMap: starchNrm, normalScale: new THREE.Vector2(0.35, 0.35)
  });
  const crumbsGroup = new THREE.Group();
  const crumbs = [];
  for (let i = 0; i < 22; i++) {
    const cm = new THREE.Mesh(new RoundedBoxGeometry(0.048 + r() * 0.038, 0.028 + r() * 0.022, 0.085 + r() * 0.065, 2, 0.012), crumbMat);
    const rx = (r() - 0.5) * 1.18;
    const rz0 = 1.65 + r() * 1.35;
    const rz1 = -0.38 + r() * 0.92;
    cm.rotation.set(r() * 3, r() * 3, r() * 3);
    crumbsGroup.add(cm);
    crumbs.push({ mesh: cm, x: rx, y0: 0.42 + r() * 0.45, y1: 0.035 + r() * 0.05, z0: rz0, z1: rz1, delay: r() * 0.42 });
  }
  root.add(crumbsGroup);

  // Realistic Granular Starch-Paste Meniscus Crust bridging between adjacent gold pins (S09)
  const crustMat = new THREE.MeshPhysicalMaterial({
    color: 0xEDE0C9,
    roughness: 0.88,
    metalness: 0.01,
    normalMap: starchNrm,
    normalScale: new THREE.Vector2(0.85, 0.85),
    sheen: 0.35,
    sheenColor: new THREE.Color(0xFFF7E6)
  });
  const crustWetCol = new THREE.Color(0xF3EAD8);
  const crustDryCol = new THREE.Color(0xCCA974);
  const crustGroup = new THREE.Group();
  const crustBlobs = [];
  // 1) Low spreading meniscus bridges wedged directly between adjacent pins
  for (let gap = 0; gap < 11; gap++) {
    const gx = (pinXs[gap] + pinXs[gap + 1]) * 0.5;
    for (let seg = 0; seg < 2; seg++) {
      const bridge = new THREE.Mesh(
        new RoundedBoxGeometry(0.095 + r() * 0.035, 0.038 + r() * 0.018, 0.26 + r() * 0.18, 3, 0.016),
        crustMat
      );
      bridge.position.set(gx + (r() - 0.5) * 0.02, 0.044, -0.28 + seg * 0.44 + (r() - 0.5) * 0.14);
      bridge.rotation.set((r() - 0.5) * 0.08, (r() - 0.5) * 0.25, (r() - 0.5) * 0.08);
      crustGroup.add(bridge);
      crustBlobs.push({ mesh: bridge, sx: 1.05, sy: 0.85, sz: 1.05 });
    }
  }
  // 2) Micro granular starch clumps crusted atop the meniscus bridges (NOT giant spheres!)
  for (let i = 0; i < 34; i++) {
    const grain = new THREE.Mesh(new THREE.IcosahedronGeometry(0.024 + r() * 0.022, 1), crustMat);
    grain.position.set((r() - 0.5) * 1.08, 0.056 + r() * 0.022, -0.40 + r() * 0.88);
    grain.rotation.set(r() * 3, r() * 3, r() * 3);
    crustGroup.add(grain);
    crustBlobs.push({ mesh: grain, sx: 1.35, sy: 0.58, sz: 1.25 });
  }
  root.add(crustGroup);

  function update(t, dustProg = 0, crustProg = 0) {
    dustMat.opacity = Math.min(0.95, dustProg * 1.4) * (1.0 - crustProg * 0.55);
    for (let i = 0; i < dustCount; i++) {
      const s0 = dustSeeds[i * 4], s1 = dustSeeds[i * 4 + 1], s2 = dustSeeds[i * 4 + 2], s3 = dustSeeds[i * 4 + 3];
      const u = Math.min(1, Math.max(0, dustProg * 1.25 - s3 * 0.25));
      const x = (s0 - 0.5) * 1.60 * (1 - u * 0.28) + Math.sin(t * 3.6 + s1 * 12) * 0.035;
      const y = (1 - u) * (0.22 + s1 * 0.82) + u * (-0.04 + s1 * 0.18);
      const z = (1 - u) * (1.75 + s2 * 1.35) + u * (-0.42 + s2 * 0.98);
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
    crustMat.color.copy(crustWetCol).lerp(crustDryCol, crustProg);
    crustBlobs.forEach((cb, idx) => {
      const localU = Math.min(1, Math.max(0.001, crustProg * 1.38 - (idx / crustBlobs.length) * 0.38));
      const ease = 1 - Math.pow(1 - localU, 2.4);
      cb.mesh.scale.set(cb.sx * ease, cb.sy * ease, cb.sz * ease);
    });

    waterDrops.forEach((wd) => {
      const wScale = Math.max(0.10, 1.0 - crustProg * 0.90);
      wd.scale.set(1.25 * wScale, 0.40 * wScale, 1.35 * wScale);
    });
  }

  return { group: root, update };
}

// ---------------------------------------------------------------------------
// 3. Studio Macro Motherboard PCB + Plasma Short Arcs & Crystalline Corrosion (S10-S11)
// ---------------------------------------------------------------------------
export function buildMacroMotherboard() {
  const root = new THREE.Group();
  const r = makeRng(2510);
  const bw = 4.4, bd = 3.0, bt = 0.16;
  const brushedRough = makeBrushedRoughnessMap(2511);
  const corrNrm = makeGranularNormalMap(2512, 256, 1500, 3.4);
  corrNrm.repeat.set(4, 4);

  // High-res PCB Canvas Texture + Height/Normal Map (45-deg copper traces, gold vias, silkscreen)
  const cw = 1024, ch = 700;
  const c = makeCanvas(cw, ch);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#093923';
  ctx.fillRect(0, 0, cw, ch);
  ctx.fillStyle = 'rgba(28, 118, 72, 0.25)';
  for (let i = 0; i < 14; i++) ctx.fillRect(r() * cw, r() * ch, r() * cw * 0.32, r() * ch * 0.32);

  const dirs = [0, Math.PI / 2, Math.PI, -Math.PI / 2];
  for (let b = 0; b < 26; b++) {
    const n = 2 + Math.floor(r() * 4);
    let x = 70 + r() * (cw - 140), y = 55 + r() * (ch - 110);
    let dir = dirs[Math.floor(r() * 4)];
    const pts = [[x, y]];
    for (let s = 0; s < 3; s++) {
      const len = 46 + r() * 145;
      x = Math.max(36, Math.min(cw - 36, x + Math.cos(dir) * len));
      y = Math.max(36, Math.min(ch - 36, y + Math.sin(dir) * len));
      pts.push([x, y]);
      dir += (r() < 0.5 ? -1 : 1) * (Math.PI / 4);
    }
    for (let k = 0; k < n; k++) {
      ctx.strokeStyle = 'rgba(82, 202, 128, 0.85)';
      ctx.lineWidth = 4;
      ctx.beginPath();
      pts.forEach(([px0, py0], i) => {
        const a = i < pts.length - 1 ? Math.atan2(pts[i + 1][1] - py0, pts[i + 1][0] - px0) : Math.atan2(py0 - pts[i - 1][1], px0 - pts[i - 1][0]);
        const ox = -Math.sin(a) * 10.5 * k, oy = Math.cos(a) * 10.5 * k;
        i ? ctx.lineTo(px0 + ox, py0 + oy) : ctx.moveTo(px0 + ox, py0 + oy);
      });
      ctx.stroke();
      const [ex, ey] = pts[pts.length - 1];
      const a = Math.atan2(ey - pts[pts.length - 2][1], ex - pts[pts.length - 2][0]);
      const vx = ex - Math.sin(a) * 10.5 * k, vy = ey + Math.cos(a) * 10.5 * k;
      ctx.fillStyle = '#E5B946';
      ctx.beginPath(); ctx.arc(vx, vy, 5.8, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#072215';
      ctx.beginPath(); ctx.arc(vx, vy, 2.2, 0, Math.PI * 2); ctx.fill();
    }
  }
  ctx.strokeStyle = 'rgba(241,245,249,0.78)';
  ctx.fillStyle = 'rgba(241,245,249,0.78)';
  ctx.lineWidth = 2.4;
  ctx.font = '700 18px monospace';
  for (let i = 0; i < 18; i++) {
    const sx = 56 + r() * (cw - 150), sy = 56 + r() * (ch - 115);
    ctx.strokeRect(sx, sy, 30 + r() * 48, 20 + r() * 34);
    ctx.fillText(`${'RCUJL'[Math.floor(r() * 5)]}${10 + i}`, sx, sy - 6);
  }
  const pcbMap = new THREE.CanvasTexture(c);
  pcbMap.colorSpace = THREE.SRGBColorSpace;
  const pcbNrm = normalFromCanvas(c, 1.35);
  const pcbTopMat = new THREE.MeshPhysicalMaterial({
    map: pcbMap, normalMap: pcbNrm, normalScale: new THREE.Vector2(0.32, 0.32),
    roughness: 0.34, clearcoat: 0.65, clearcoatRoughness: 0.20
  });
  const pcbEdgeMat = new THREE.MeshPhysicalMaterial({ color: 0x7A734E, roughness: 0.72 });
  const board = new THREE.Mesh(new THREE.BoxGeometry(bw, bt, bd), [pcbEdgeMat, pcbEdgeMat, pcbTopMat, pcbEdgeMat, pcbEdgeMat, pcbEdgeMat]);
  board.receiveShadow = true;
  root.add(board);

  const goldMat = new THREE.MeshPhysicalMaterial({ color: 0xE8BA42, metalness: 0.97, roughness: 0.18 });
  const copperMat = new THREE.MeshPhysicalMaterial({ color: 0xD67F45, metalness: 0.95, roughness: 0.25 });
  const solderMat = new THREE.MeshPhysicalMaterial({ color: 0xD5DCE6, metalness: 0.97, roughness: 0.15 });

  for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.032, 12, 24), goldMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(sx * (bw * 0.5 - 0.22), bt * 0.5 + 0.004, sz * (bd * 0.5 - 0.22));
    root.add(ring);
  }

  // Main PMIC Chip with molded epoxy grain, laser marking & 36 bent Gull-Wing Leads + Solder Fillets
  const icW = 0.94, icD = 0.94, icH = 0.15;
  const icCanvas = makeCanvas(512, 512);
  const ig = icCanvas.getContext('2d');
  ig.fillStyle = '#14161B';
  ig.fillRect(0, 0, 512, 512);
  ig.strokeStyle = 'rgba(148,163,184,0.22)';
  ig.lineWidth = 4;
  ig.strokeRect(24, 24, 464, 464);
  ig.fillStyle = 'rgba(232, 238, 246, 0.90)';
  ig.textAlign = 'center';
  ig.font = '800 72px Plus Jakarta Sans, sans-serif';
  ig.fillText('PMIC', 256, 224);
  ig.font = '700 38px monospace';
  ig.fillStyle = 'rgba(160, 174, 192, 0.86)';
  ig.fillText('PWR-IC01', 256, 290);
  ig.font = '600 26px monospace';
  ig.fillStyle = 'rgba(120, 134, 152, 0.72)';
  ig.fillText('BGA-36P', 256, 342);
  ig.beginPath(); ig.arc(74, 76, 18, 0, Math.PI * 2); ig.fillStyle = '#07080B'; ig.fill();
  const icTex = new THREE.CanvasTexture(icCanvas);
  icTex.colorSpace = THREE.SRGBColorSpace;
  const icTopMat = new THREE.MeshPhysicalMaterial({
    map: icTex, roughness: 0.44, clearcoat: 0.22,
    normalMap: corrNrm, normalScale: new THREE.Vector2(0.08, 0.08)
  });
  const icSideMat = new THREE.MeshPhysicalMaterial({ color: 0x121318, roughness: 0.52, clearcoat: 0.18 });
  const icBody = new THREE.Mesh(new RoundedBoxGeometry(icW, icH, icD, 3, 0.026), icSideMat);
  icBody.position.set(-0.35, bt * 0.5 + icH * 0.5 + 0.015, 0.05);
  icBody.castShadow = true;
  root.add(icBody);
  const icCap = new THREE.Mesh(new THREE.PlaneGeometry(icW - 0.04, icD - 0.04), icTopMat);
  icCap.rotation.x = -Math.PI / 2;
  icCap.position.set(-0.35, bt * 0.5 + icH + 0.017, 0.05);
  root.add(icCap);

  // Authentic Bent Gull-Wing Leads + Silver Solder Meniscus Fillets + Gold Pads
  const gullCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0.085, 0.00),
    new THREE.Vector3(0, 0.082, 0.045),
    new THREE.Vector3(0, 0.026, 0.085),
    new THREE.Vector3(0, 0.014, 0.145),
  ]);
  const gullGeo = new THREE.TubeGeometry(gullCurve, 12, 0.016, 6, false);
  const padGeo = new THREE.BoxGeometry(0.054, 0.008, 0.11);
  const filletGeo = new THREE.SphereGeometry(0.024, 10, 8);

  const chipLeads = [];
  for (let side = 0; side < 4; side++) {
    for (let i = 0; i < 9; i++) {
      const u = -0.36 + i * 0.09;
      const leadMat = goldMat.clone();
      const holder = new THREE.Group();
      holder.position.set(-0.35, bt * 0.5, 0.05);
      holder.rotation.y = side * (Math.PI / 2);

      const lead = new THREE.Mesh(gullGeo, leadMat);
      lead.scale.set(1.25, 1.0, 1.0);
      lead.position.set(u, 0, icD * 0.5 - 0.01);

      const pad = new THREE.Mesh(padGeo, goldMat);
      pad.position.set(u, 0.004, icD * 0.5 + 0.105);

      const fillet = new THREE.Mesh(filletGeo, solderMat.clone());
      fillet.scale.set(1.0, 0.55, 1.35);
      fillet.position.set(u, 0.012, icD * 0.5 + 0.115);

      holder.add(lead, pad, fillet);
      root.add(holder);
      chipLeads.push({ lead, fillet, side });
    }
  }

  // Brushed Steel EMI Shield Can + Secondary QFN Chip + Crystal Can
  const shieldCan = new THREE.Mesh(
    new RoundedBoxGeometry(1.18, 0.22, 1.35, 3, 0.04),
    new THREE.MeshPhysicalMaterial({ color: 0xBFC7D4, metalness: 0.92, roughness: 0.24, roughnessMap: brushedRough })
  );
  shieldCan.position.set(1.10, bt * 0.5 + 0.11, -0.25);
  shieldCan.castShadow = true;
  root.add(shieldCan);

  const qfnChip = new THREE.Mesh(
    new RoundedBoxGeometry(0.52, 0.09, 0.52, 3, 0.02),
    icSideMat
  );
  qfnChip.position.set(0.78, bt * 0.5 + 0.045, 0.86);
  qfnChip.castShadow = true;
  root.add(qfnChip);

  // SMD Capacitors & Resistors + Exposed Copper Bus Traces
  const smdDark = new THREE.MeshPhysicalMaterial({ color: 0x1A1B20, roughness: 0.42 });
  const smdTan = new THREE.MeshPhysicalMaterial({ color: 0xB88952, roughness: 0.42 });
  for (let i = 0; i < 18; i++) {
    const sx = -1.72 + (i % 3) * 0.23;
    const sz = -1.02 + Math.floor(i / 3) * 0.26;
    const grp = new THREE.Group();
    const b = new THREE.Mesh(new RoundedBoxGeometry(0.115, 0.056, 0.066, 2, 0.01), i % 2 === 0 ? smdTan : smdDark);
    const t1 = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.058, 0.068), solderMat); t1.position.x = -0.052;
    const t2 = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.058, 0.068), solderMat); t2.position.x = 0.052;
    grp.add(b, t1, t2);
    grp.position.set(sx, bt * 0.5 + 0.028, sz);
    root.add(grp);
  }

  // Exposed hero copper bus bars leading into PMIC front leads
  const busPins = [];
  for (let i = 0; i < 6; i++) {
    const bus = new THREE.Mesh(new RoundedBoxGeometry(0.076, 0.026, 0.72, 2, 0.008), copperMat.clone());
    bus.position.set(-0.72 + i * 0.148, bt * 0.5 + 0.013, 0.96);
    root.add(bus);
    busPins.push(bus);
  }

  // Translucent Water Puddle + Mineral Ring Stain + Carbon Scorch Spot
  const puddleMat = new THREE.MeshPhysicalMaterial({
    color: 0x38BDF8, roughness: 0.04, clearcoat: 1.0, transparent: true, opacity: 0.72
  });
  const puddle = new THREE.Mesh(new THREE.CylinderGeometry(0.66, 0.72, 0.022, 40), puddleMat);
  puddle.scale.set(1.18, 1.0, 0.88);
  puddle.position.set(-0.35, bt * 0.5 + 0.012, 0.64);
  root.add(puddle);

  const scorchMat = new THREE.MeshBasicMaterial({ color: 0x090A0F, transparent: true, opacity: 0.0, depthWrite: false });
  const scorchDisc = new THREE.Mesh(new THREE.CircleGeometry(0.54, 32), scorchMat);
  scorchDisc.rotation.x = -Math.PI / 2;
  scorchDisc.position.set(-0.35, bt * 0.5 + 0.006, 0.62);
  root.add(scorchDisc);

  const saltRingMat = new THREE.MeshStandardMaterial({ color: 0xCCFBF1, roughness: 0.95, transparent: true, opacity: 0.0, side: THREE.DoubleSide });
  const saltRing = new THREE.Mesh(new THREE.RingGeometry(0.56, 0.74, 44), saltRingMat);
  saltRing.rotation.x = -Math.PI / 2;
  saltRing.scale.set(1.16, 0.88, 1.0);
  saltRing.position.set(-0.35, bt * 0.5 + 0.009, 0.64);
  root.add(saltRing);

  // Dual-Layer Plasma Electric Short-Circuit Arcs + Flying Spark Embers (S10)
  const arcsGroup = new THREE.Group();
  const coreWhiteMat = new THREE.MeshBasicMaterial({ color: 0xFFFFFF, toneMapped: false });
  const sheathCyanMat = new THREE.MeshBasicMaterial({ color: 0x38BDF8, transparent: true, opacity: 0.48, toneMapped: false, depthWrite: false });
  const sheathAmberMat = new THREE.MeshBasicMaterial({ color: 0xFF922B, transparent: true, opacity: 0.52, toneMapped: false, depthWrite: false });

  const arcUnits = [];
  const arcSpecs = [
    [new THREE.Vector3(-0.68, bt * 0.5 + 0.035, 0.60), new THREE.Vector3(-0.22, bt * 0.5 + 0.045, 0.54)],
    [new THREE.Vector3(-0.20, bt * 0.5 + 0.045, 0.55), new THREE.Vector3(-0.54, bt * 0.5 + 0.038, 0.86)],
    [new THREE.Vector3(-0.70, bt * 0.5 + 0.038, 0.92), new THREE.Vector3(-0.02, bt * 0.5 + 0.042, 0.72)],
    [new THREE.Vector3(-0.44, bt * 0.5 + 0.042, 0.56), new THREE.Vector3(-0.12, bt * 0.5 + 0.038, 0.92)],
  ];
  arcSpecs.forEach(([pA, pB], idx) => {
    const pts = [];
    for (let k = 0; k <= 10; k++) {
      const u = k / 10;
      const p = pA.clone().lerp(pB, u);
      if (k > 0 && k < 10) {
        p.x += (r() - 0.5) * 0.11;
        p.y += Math.sin(u * Math.PI) * 0.085 + (r() - 0.5) * 0.035;
        p.z += (r() - 0.5) * 0.11;
      }
      pts.push(p);
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const unit = new THREE.Group();
    const core = new THREE.Mesh(new THREE.TubeGeometry(curve, 28, 0.0085, 6, false), coreWhiteMat);
    const sheath = new THREE.Mesh(new THREE.TubeGeometry(curve, 28, 0.026, 8, false), idx % 2 === 0 ? sheathCyanMat : sheathAmberMat);
    unit.add(core, sheath);
    arcsGroup.add(unit);
    arcUnits.push(unit);
  });

  // Ballistic Spark Embers jumping off short-circuit points
  const sparks = [];
  const sparkMat = new THREE.MeshBasicMaterial({ color: 0xFFE066, toneMapped: false });
  for (let i = 0; i < 18; i++) {
    const sp = new THREE.Mesh(new THREE.SphereGeometry(0.015, 8, 6), sparkMat);
    sp.scale.set(0.8, 0.8, 2.2);
    arcsGroup.add(sp);
    sparks.push({
      mesh: sp,
      ox: -0.68 + r() * 0.68,
      oz: 0.54 + r() * 0.36,
      vx: (r() - 0.5) * 0.85,
      vy: 0.45 + r() * 0.55,
      vz: (r() - 0.5) * 0.85,
      phase: r()
    });
  }

  const shortLight = new THREE.PointLight(0x60A5FA, 0.0, 3.0, 1.5);
  shortLight.position.set(-0.35, bt * 0.5 + 0.38, 0.60);
  arcsGroup.add(shortLight);
  root.add(arcsGroup);

  // Dendritic Crystalline Verdigris Corrosion hugging IC leads & solder joints (S11)
  const corrTealMat = new THREE.MeshPhysicalMaterial({
    color: 0x14B8A6, roughness: 0.92, metalness: 0.03, normalMap: corrNrm, normalScale: new THREE.Vector2(1.1, 1.1)
  });
  const corrDarkMat = new THREE.MeshPhysicalMaterial({
    color: 0x0F766E, roughness: 0.96, metalness: 0.02, normalMap: corrNrm, normalScale: new THREE.Vector2(1.2, 1.2)
  });
  const corrSaltMat = new THREE.MeshPhysicalMaterial({
    color: 0x99F6E4, roughness: 0.94, metalness: 0.0, normalMap: corrNrm, normalScale: new THREE.Vector2(0.9, 0.9)
  });
  const corrGroup = new THREE.Group();
  const corrNodes = [];
  // Crust directly along the 9 front PMIC gull-wing leads + 6 copper bus traces
  for (let i = 0; i < 9; i++) {
    const lx = -0.35 + (-0.36 + i * 0.09);
    for (let k = 0; k < 4; k++) {
      const matChoice = k === 3 ? corrSaltMat : (k % 2 === 0 ? corrTealMat : corrDarkMat);
      const cm = new THREE.Mesh(new THREE.IcosahedronGeometry(0.022 + r() * 0.020, 1), matChoice);
      cm.position.set(lx + (r() - 0.5) * 0.045, bt * 0.5 + 0.018 + r() * 0.022, 0.52 + k * 0.055 + (r() - 0.5) * 0.03);
      cm.rotation.set(r() * 3, r() * 3, r() * 3);
      corrGroup.add(cm);
      corrNodes.push({ mesh: cm, sx: 1.35, sy: 0.62, sz: 1.25 });
    }
  }
  for (let i = 0; i < 24; i++) {
    const matChoice = i % 5 === 0 ? corrSaltMat : (i % 2 === 0 ? corrTealMat : corrDarkMat);
    const cm = new THREE.Mesh(new THREE.IcosahedronGeometry(0.024 + r() * 0.026, 1), matChoice);
    cm.position.set(-0.74 + r() * 0.80, bt * 0.5 + 0.020 + r() * 0.018, 0.64 + r() * 0.44);
    cm.rotation.set(r() * 3, r() * 3, r() * 3);
    corrGroup.add(cm);
    corrNodes.push({ mesh: cm, sx: 1.4, sy: 0.55, sz: 1.3 });
  }
  root.add(corrGroup);

  function update(t, shortProg = 0, corrProg = 0) {
    arcsGroup.visible = shortProg > 0.02;
    if (shortProg > 0.02) {
      const pulse = 0.45 + 0.55 * Math.abs(Math.sin(t * 34.0));
      shortLight.intensity = shortProg * 4.4 * pulse;
      arcUnits.forEach((u, idx) => {
        u.visible = Math.sin(t * 36.0 + idx * 1.9) > -0.25;
        u.scale.y = 0.82 + 0.38 * Math.sin(t * 26.0 + idx);
      });
      sparks.forEach((sp) => {
        const life = ((t * 2.8 + sp.phase) % 1 + 1) % 1;
        sp.mesh.visible = life < 0.78;
        sp.mesh.position.set(
          sp.ox + sp.vx * life * 0.42,
          bt * 0.5 + 0.03 + sp.vy * life * 0.45 - 0.65 * life * life * 0.45,
          sp.oz + sp.vz * life * 0.42
        );
        sp.mesh.scale.setScalar(Math.max(0.15, (1 - life) * 1.1));
      });
    } else {
      shortLight.intensity = 0;
    }

    scorchMat.opacity = Math.min(0.62, shortProg * 0.35 + corrProg * 0.62);
    saltRingMat.opacity = corrProg * 0.55;
    puddleMat.opacity = 0.72 * (1.0 - corrProg * 0.68);

    corrGroup.visible = corrProg > 0.01;
    corrNodes.forEach((cn, idx) => {
      const u = Math.min(1, Math.max(0.001, corrProg * 1.42 - (idx / corrNodes.length) * 0.42));
      const ease = 1 - Math.pow(1 - u, 2.2);
      cn.mesh.scale.set(cn.sx * ease, cn.sy * ease, cn.sz * ease);
    });

    const cGold = new THREE.Color(0xE8BA42);
    const cSolder = new THREE.Color(0xD5DCE6);
    const cRust = new THREE.Color(0x185B4F);
    chipLeads.forEach(({ lead, fillet, side }) => {
      if (side === 0) {
        lead.material.color.copy(cGold).lerp(cRust, corrProg * 0.94);
        fillet.material.color.copy(cSolder).lerp(cRust, corrProg * 0.88);
      }
    });
    const cCop = new THREE.Color(0xD67F45);
    busPins.forEach((bp) => bp.material.color.copy(cCop).lerp(cRust, corrProg * 0.95));
  }

  return { group: root, update };
}

// ---------------------------------------------------------------------------
// 4. Sculpted Refractive Water Splash Crown, Concentric Ripples & Palm-Tap Bursts
// ---------------------------------------------------------------------------
export function buildWaterSplashCrown() {
  const grp = new THREE.Group();
  const r = makeRng(2501);
  const waterSheetMat = new THREE.MeshPhysicalMaterial({
    color: 0x67C9F8, roughness: 0.04, metalness: 0.02, clearcoat: 1.0, transparent: true, opacity: 0.78
  });
  const crownMat = new THREE.MeshPhysicalMaterial({
    color: 0xBAE6FD, roughness: 0.03, metalness: 0.0, clearcoat: 1.0, transparent: true, opacity: 0.74, side: THREE.DoubleSide
  });

  // Glossy sink basin water pool
  const pool = new THREE.Mesh(new THREE.CylinderGeometry(1.32, 1.32, 0.05, 48), waterSheetMat);
  pool.position.y = 0.025;
  grp.add(pool);

  // Sculpted LatheGeometry impact splash crown flaring outward around plunging phone
  const crownPts = [
    new THREE.Vector2(0.36, 0.02),
    new THREE.Vector2(0.44, 0.12),
    new THREE.Vector2(0.54, 0.28),
    new THREE.Vector2(0.66, 0.44),
    new THREE.Vector2(0.63, 0.45),
    new THREE.Vector2(0.51, 0.27),
    new THREE.Vector2(0.41, 0.10),
    new THREE.Vector2(0.34, 0.02),
  ];
  const crownGeo = new THREE.LatheGeometry(crownPts, 48);
  // Modulate top rim into 12 organic liquid crown peaks
  const posAttr = crownGeo.attributes.position;
  for (let i = 0; i < posAttr.count; i++) {
    const x = posAttr.getX(i), y = posAttr.getY(i), z = posAttr.getZ(i);
    if (y > 0.15) {
      const ang = Math.atan2(z, x);
      const wave = 1.0 + 0.22 * Math.sin(ang * 12.0) + 0.08 * Math.cos(ang * 6.0);
      posAttr.setY(i, y * wave);
    }
  }
  crownGeo.computeVertexNormals();
  const crownMesh = new THREE.Mesh(crownGeo, crownMat);
  crownMesh.scale.set(1.15, 0.1, 0.85);
  grp.add(crownMesh);

  // 3 Concentric expanding surface wave rings
  const ripples = [];
  for (let k = 0; k < 3; k++) {
    const rpMat = crownMat.clone();
    const rp = new THREE.Mesh(new THREE.TorusGeometry(0.48 + k * 0.18, 0.016 - k * 0.003, 12, 52), rpMat);
    rp.rotation.x = Math.PI / 2;
    rp.position.y = 0.052;
    grp.add(rp);
    ripples.push({ mesh: rp, mat: rpMat, idx: k });
  }

  // 28 Ballistic parabolic droplets with crown-tip launch trajectories
  const drops = [];
  for (let i = 0; i < 28; i++) {
    const a = (i / 28) * Math.PI * 2 + (r() - 0.5) * 0.18;
    const r0 = 0.42 + (i % 3) * 0.06;
    const vRad = 0.32 + r() * 0.46;
    const vY = 0.72 + r() * 0.65;
    const sz = 0.022 + r() * 0.028;
    const d = new THREE.Mesh(new THREE.SphereGeometry(sz, 12, 10), crownMat);
    grp.add(d);
    drops.push({ mesh: d, a, r0, vRad, vY, delay: (i % 4) * 0.05 });
  }

  function update(t, prog = 1) {
    const u = Math.max(0, Math.min(1, prog));
    // Crown erupts rapidly to peak around u=0.45 then settles back into water
    const crownEnv = Math.sin(Math.pow(u, 0.65) * Math.PI);
    crownMesh.visible = crownEnv > 0.03;
    crownMesh.scale.set(0.88 + 0.48 * u, Math.max(0.05, 0.95 * crownEnv), 0.72 + 0.38 * u);
    crownMat.opacity = 0.78 * (0.35 + 0.65 * crownEnv);

    ripples.forEach((rp) => {
      const ru = Math.max(0, Math.min(1, (u - rp.idx * 0.12) / 0.88));
      rp.mesh.scale.set(0.75 + ru * 0.85, 0.68 + ru * 0.75, 1.0);
      rp.mat.opacity = (1.0 - ru * 0.72) * 0.75;
    });

    drops.forEach((d) => {
      const du = Math.max(0, (u - d.delay) / (1 - d.delay));
      const rad = d.r0 + d.vRad * du;
      const y = Math.max(0.04, 0.12 + d.vY * du - 0.88 * du * du);
      d.mesh.position.set(Math.cos(d.a) * rad * 1.1, y, Math.sin(d.a) * rad * 0.82);
      const stretch = 1.0 + Math.abs(d.vY - 1.76 * du) * 0.35;
      d.mesh.scale.set(0.88, stretch, 0.88);
    });
  }

  return { group: grp, update };
}

export function buildPalmTapBurst() {
  const grp = new THREE.Group();
  const r = makeRng(2518);
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x38BDF8, transparent: true, opacity: 0.0, side: THREE.DoubleSide });
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.10, 0.145, 36), ringMat);
  ring.rotation.x = -Math.PI / 2;
  grp.add(ring);

  const dropMat = new THREE.MeshPhysicalMaterial({
    color: 0x38BDF8, roughness: 0.04, clearcoat: 1.0, emissive: 0x0EA5E9, emissiveIntensity: 0.35, transparent: true, opacity: 0.88
  });
  const beads = [];
  for (let i = 0; i < 9; i++) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.018 + (i % 3) * 0.005, 10, 8), dropMat);
    grp.add(m);
    const ang = (i / 9) * Math.PI * 2 + (r() - 0.5) * 0.25;
    beads.push({ mesh: m, ang, spd: 0.12 + r() * 0.16 });
  }

  // Deterministic trigger from exact Foley tap timestamps [58.30, 58.95, 59.60]
  const TAP_TIMES = [58.30, 58.95, 59.60];
  function update(t, active = false) {
    if (!active) {
      grp.visible = false;
      return;
    }
    let bestAge = 99;
    for (const tt of TAP_TIMES) {
      const age = t - tt;
      if (age >= -0.02 && age < bestAge) bestAge = age;
    }
    if (bestAge < 0 || bestAge > 0.58) {
      grp.visible = false;
      return;
    }
    grp.visible = true;
    const u = Math.max(0, Math.min(1, bestAge / 0.55));
    ring.scale.setScalar(0.6 + u * 2.1);
    ringMat.opacity = (1 - u) * 0.82;
    beads.forEach((b) => {
      const rad = 0.03 + b.spd * u;
      const y = Math.max(0.01, 0.14 * (1 - u) + Math.sin(u * Math.PI) * 0.05);
      b.mesh.position.set(Math.cos(b.ang) * rad, y, Math.sin(b.ang) * rad);
      b.mesh.scale.setScalar(Math.max(0.15, 1 - u * 0.75));
    });
  }

  return { group: grp, update };
}

export function buildAirflowStream({ colorHex = 0x38BDF8, count = 8, length = 1.65, spread = 0.42, turbulent = false } = {}) {
  const grp = new THREE.Group();
  const r = makeRng(colorHex + (turbulent ? 99 : 0));
  const mat = new THREE.MeshBasicMaterial({
    color: colorHex, transparent: true, opacity: 0.72, toneMapped: false
  });
  const ribbons = [];
  for (let i = 0; i < count; i++) {
    const oy = ((i / (count - 1)) - 0.5) * spread;
    const oz = (r() - 0.5) * spread * 0.8;
    const pts = [];
    const amp = turbulent ? 0.085 : 0.042;
    const freq = turbulent ? 3.2 : 1.8;
    for (let k = 0; k <= 12; k++) {
      const u = k / 12;
      const flare = turbulent ? (1.0 + u * 0.42) : 1.0;
      pts.push(new THREE.Vector3(
        u * length,
        oy * flare + Math.sin(u * Math.PI * freq + i) * amp,
        oz * flare + Math.cos(u * Math.PI * freq + i) * (amp * 0.8)
      ));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 32, turbulent ? 0.016 : 0.013, 6, false), mat.clone());
    grp.add(tube);

    const beadCol = turbulent ? 0xFFF3BF : 0xFFFFFF;
    const bead = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 8), new THREE.MeshBasicMaterial({ color: beadCol, toneMapped: false }));
    bead.scale.set(2.5, 0.62, 0.62);
    grp.add(bead);
    ribbons.push({ tube, bead, curve, phase: i / count });
  }

  function update(t, alpha = 1, speed = 1.4) {
    grp.visible = alpha > 0.02;
    if (!grp.visible) return;
    ribbons.forEach((rb, idx) => {
      const u = ((t * speed + rb.phase) % 1 + 1) % 1;
      rb.curve.getPointAt(u, rb.bead.position);
      const env = Math.sin(u * Math.PI);
      rb.bead.scale.set(2.4 * (0.5 + 0.6 * env), 0.62, 0.62);
      rb.tube.material.opacity = alpha * (0.38 + 0.36 * Math.sin(t * 5.5 + idx));
      rb.bead.visible = alpha > 0.20;
    });
  }

  return { group: grp, update };
}
