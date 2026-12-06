import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep08');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP08');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep08');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9298;
const SRV_PORT = 8798;

let chromeBin = 'chrome';
if (process.platform === 'win32') {
  const candidates = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    path.join(os.homedir(), 'AppData/Local/Google/Chrome/Application/chrome.exe')
  ];
  chromeBin = candidates.find(p => fs.existsSync(p)) || 'chrome';
}

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav'
};

function startServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep08.html' : urlPath;
      const fp = path.join(ROOT, rel);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404);
        return res.end('Not found');
      }
      const ext = path.extname(fp).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(port, '127.0.0.1', () => resolve(srv));
  });
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function waitForCDP(port) {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json`);
      const list = await r.json();
      const page = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(250);
  }
  throw new Error('Timeout menunggu Chrome CDP.');
}

function safeWrite(fp, buf) {
  fs.mkdirSync(path.dirname(fp), { recursive: true });
  try { fs.rmSync(fp, { force: true }); } catch {}
  fs.writeFileSync(fp, buf);
}

const THUMB_CSS = `
  #hook-card, #step-tracker, #sub-wrap, #call1, #call2, #call3, #call4, #OverlaySVG, #outro-wipe, #outro-ui {
    display: none !important; opacity: 0 !important; visibility: hidden !important;
  }
  #thumb-svg {
    position: fixed; inset: 0; width: 1080px; height: 1920px; z-index: 99990; pointer-events: none;
  }
  #thumb-overlay {
    position: fixed; inset: 0; width: 1080px; height: 1920px; z-index: 99995; pointer-events: none;
    font-family: 'Plus Jakarta Sans', sans-serif;
  }
  .th-header-wrap {
    position: absolute; top: 268px; left: 54px; right: 54px;
    display: flex; flex-direction: column; align-items: center; text-align: center; gap: 12px;
  }
  .th-kicker {
    display: inline-flex; align-items: center; gap: 10px;
    background: #EF5F18; color: #FFFFFF; font-size: 26px; font-weight: 800; letter-spacing: 0.04em;
    padding: 8px 26px; border-radius: 999px; border: 3px solid #FFFFFF;
    box-shadow: 0 10px 24px rgba(239, 95, 24, 0.42); text-transform: uppercase;
  }
  .th-kicker.indigo {
    background: #261A66; box-shadow: 0 10px 24px rgba(38, 26, 102, 0.38);
  }
  .th-title-card {
    background: #FFFFFF; border: 4px solid #261A66; border-radius: 30px;
    padding: 20px 40px 24px; box-shadow: 0 22px 48px rgba(20, 14, 56, 0.24);
  }
  .th-title-card.dark {
    background: #261A66; border: 4px solid #FFFFFF; box-shadow: 0 22px 48px rgba(8, 6, 26, 0.50);
  }
  .th-main {
    font-size: 68px; font-weight: 800; line-height: 1.05; letter-spacing: -0.035em;
    color: #261A66; text-transform: uppercase;
  }
  .th-title-card.dark .th-main { color: #FFFFFF; }
  .th-main .hl-badge {
    display: inline-block; background: #EF5F18; color: #FFFFFF;
    padding: 6px 26px 9px; border-radius: 16px; margin-top: 10px;
  }
`;

(async () => {
  const srv = await startServer(SRV_PORT);
  const chrome = spawn(chromeBin, [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA}`,
    '--headless=new',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--ignore-gpu-blocklist',
    '--enable-gpu-rasterization',
    '--use-gl=angle',
    '--window-size=1080,1920',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep08.html?clean=1`
  ], { stdio: 'ignore', env: CHILD_ENV });

  let ws;
  try {
    const wsUrl = await waitForCDP(PORT);
    ws = new WebSocket(wsUrl);
    await new Promise(r => ws.addEventListener('open', r));

    let id = 0;
    const pending = new Map();
    ws.addEventListener('message', ev => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        pending.get(m.id)(m);
        pending.delete(m.id);
      }
    });
    const send = (method, params = {}) => new Promise(resolve => {
      const cur = ++id;
      pending.set(cur, resolve);
      ws.send(JSON.stringify({ id: cur, method, params }));
    });
    const evalJS = async (expression, awaitPromise = false) => {
      const r = await send('Runtime.evaluate', { expression, awaitPromise, returnByValue: true });
      if (r?.result?.exceptionDetails) {
        throw new Error(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text);
      }
      return r?.result?.result?.value;
    };

    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', {
      width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false
    });

    for (let i = 0; i < 45; i++) {
      const ok = await evalJS('Boolean(window.OPENER && window.OPENER.ready && document.fonts.status === "loaded")');
      if (ok) break;
      await sleep(200);
    }
    await sleep(200);

    await evalJS(`(() => {
      window.OPENER.tl.pause();
      const st = document.createElement('style');
      st.textContent = ${JSON.stringify(THUMB_CSS)};
      document.head.appendChild(st);
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.id = 'thumb-svg'; svg.setAttribute('viewBox', '0 0 1080 1920');
      document.body.appendChild(svg);
      const ov = document.createElement('div');
      ov.id = 'thumb-overlay'; document.body.appendChild(ov);
      return true;
    })()`);

    // OPSI 1: FRAME 0 HOOK — "ANAK DEMAM? STOP KOMPRES DINGIN!"
    const r1 = await evalJS(`(async () => {
      const { seek, S, render, RAKA } = window.OPENER;
      await seek(1.2);
      S.az = -22; S.el = 18; S.dist = 9.4; S.tx = 0.05; S.ty = 1.65; S.fov = 25; S.blur = 0;
      render(1.2);
      const pt = RAKA.armR.handPivot.getWorldPosition(RAKA.root.position.clone()).project(window.OPENER.camera);
      const sx = Math.round((pt.x * 0.5 + 0.5) * 1080);
      const sy = Math.round((-pt.y * 0.5 + 0.5) * 1920);
      document.getElementById('thumb-svg').innerHTML = '';
      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x26A0;&#xFE0F; ORANG TUA WAJIB TAHU!</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:66px;">ANAK DEMAM?<br><span class="hl-badge" style="font-size:44px;">STOP KOMPRES DINGIN!</span></div></div>' +
        '</div>';
      return { sx, sy };
    })()`, true);
    console.log('Opsi 1:', r1);
    await sleep(150);
    const buf1 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Anak_Demam_Stop_Dingin.png'), buf1);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep08_opsi_1.png'), buf1);
    safeWrite(path.join(OUT_DIR, 'thumb_ep08_opsi_1.png'), buf1);

    // OPSI 2: MACRO X-RAY CURIOSITY — "AIR ES BIKIN SUHU NAIK!"
    await evalJS(`(async () => {
      const { seek, S, render, camera } = window.OPENER;
      await seek(25.8);
      S.az = 8; S.el = 13; S.dist = 6.2; S.ty = 1.72; S.fov = 21; S.blur = 0.35; S.focus = 6.0;
      render(25.8);

      const pt = camera.position.clone().set(0.0, 1.42, 0.46);
      pt.project(camera);
      const rx = Math.round((pt.x * 0.5 + 0.5) * 1080);
      const ry = Math.round((-pt.y * 0.5 + 0.5) * 1920);

      document.getElementById('thumb-svg').innerHTML =
        '<defs><filter id="sh2" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.45"/></filter></defs>' +
        '<g filter="url(#sh2)">' +
        '<circle cx="' + rx + '" cy="' + ry + '" r="88" fill="none" stroke="#FFFFFF" stroke-width="18"/>' +
        '<circle cx="' + rx + '" cy="' + ry + '" r="88" fill="none" stroke="#EF5F18" stroke-width="11"/>' +
        '<path d="M ' + (rx + 210) + ' ' + (ry + 165) + ' Q ' + (rx + 185) + ' ' + (ry + 50) + ' ' + (rx + 102) + ' ' + (ry + 16) + '" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>' +
        '<path d="M ' + (rx + 210) + ' ' + (ry + 165) + ' Q ' + (rx + 185) + ' ' + (ry + 50) + ' ' + (rx + 102) + ' ' + (ry + 16) + '" fill="none" stroke="#EF5F18" stroke-width="13" stroke-linecap="round"/>' +
        '<polygon points="' + (rx + 78) + ',' + (ry + 8) + ' ' + (rx + 124) + ',' + (ry + 42) + ' ' + (rx + 114) + ',' + (ry - 16) + '" fill="#EF5F18" stroke="#FFFFFF" stroke-width="4"/>' +
        '</g>';

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x1F52C; FAKTA MEDIS X-RAY</div>' +
        '<div class="th-title-card dark"><div class="th-main" style="font-size:62px;">KOMPRES AIR ES<br><span class="hl-badge" style="font-size:44px;">SUHU MAKIN NAIK!</span></div></div>' +
        '</div>';
      return true;
    })()`, true);
    console.log('Opsi 2 done');
    await sleep(150);
    const buf2 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_XRay_Suhu_Makin_Naik.png'), buf2);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep08_opsi_2.png'), buf2);
    safeWrite(path.join(OUT_DIR, 'thumb_ep08_opsi_2.png'), buf2);

    // OPSI 3: SOLUSI MANEKIN — "KOMPRES SINI 10-15 MENIT!"
    await evalJS(`(async () => {
      const { seek, S, render, camera } = window.OPENER;
      await seek(44.9);
      S.az = -10; S.el = 12; S.dist = 8.4; S.tx = 0.0; S.ty = 1.62; S.fov = 23; S.blur = 0.15;
      // Hide floating 3D 10-15 MENIT pill so header card stays clean without duplicate badge
      window.OPENER.xrayGroup.traverse(o => {
        if (o.isMesh && o.geometry?.type === 'PlaneGeometry') o.visible = false;
      });
      render(44.9);

      const pt = camera.position.clone().set(0.32, 1.82, 0.14);
      pt.project(camera);
      const gx = Math.round((pt.x * 0.5 + 0.5) * 1080);
      const gy = Math.round((-pt.y * 0.5 + 0.5) * 1920);

      document.getElementById('thumb-svg').innerHTML =
        '<defs><filter id="sh3" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.40"/></filter></defs>' +
        '<g filter="url(#sh3)">' +
        '<path d="M ' + (gx + 195) + ' ' + (gy - 110) + ' Q ' + (gx + 165) + ' ' + (gy - 25) + ' ' + (gx + 86) + ' ' + (gy - 6) + '" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>' +
        '<path d="M ' + (gx + 195) + ' ' + (gy - 110) + ' Q ' + (gx + 165) + ' ' + (gy - 25) + ' ' + (gx + 86) + ' ' + (gy - 6) + '" fill="none" stroke="#0FA968" stroke-width="13" stroke-linecap="round"/>' +
        '<polygon points="' + (gx + 62) + ',' + (gy - 2) + ' ' + (gx + 108) + ',' + (gy - 34) + ' ' + (gx + 98) + ',' + (gy + 24) + '" fill="#0FA968" stroke="#FFFFFF" stroke-width="4"/>' +
        '</g>';

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker indigo">&#x2705; PANDUAN RESMI IDAI</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:62px;">KOMPRES DI SINI<br><span class="hl-badge" style="font-size:44px;">10–15 MENIT!</span></div></div>' +
        '</div>';
      return true;
    })()`, true);
    console.log('Opsi 3 done');
    await sleep(150);
    const buf3 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Kompres_Ketiak_15Menit.png'), buf3);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep08_opsi_3.png'), buf3);
    safeWrite(path.join(OUT_DIR, 'thumb_ep08_opsi_3.png'), buf3);

    const p1 = path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Anak_Demam_Stop_Dingin.png');
    const p2 = path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_XRay_Suhu_Makin_Naik.png');
    const p3 = path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Kompres_Ketiak_15Menit.png');
    for (const sheetOut of [
      path.join(PUBLISH_DIR, 'thumb_ep08_3_opsi_sheet.jpg'),
      path.join(VAULT_DIR, 'thumb_ep08_3_opsi_sheet.jpg'),
      path.join(OUT_DIR, 'thumb_ep08_3_opsi_sheet.jpg')
    ]) {
      fs.mkdirSync(path.dirname(sheetOut), { recursive: true });
      execFileSync('ffmpeg', [
        '-y', '-i', p1, '-i', p2, '-i', p3,
        '-filter_complex', '[0:v]scale=720:1280[c0];[1:v]scale=720:1280[c1];[2:v]scale=720:1280[c2];[c0][c1][c2]hstack=inputs=3[out]',
        '-map', '[out]', '-q:v', '2', sheetOut
      ], { stdio: 'ignore', env: CHILD_ENV });
      console.log('Built contact sheet:', path.relative(ROOT, sheetOut));
    }
  } finally {
    try { if (ws) ws.close(); } catch {}
    chrome.kill();
    srv.close();
    await sleep(400);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  }
})();
