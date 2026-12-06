import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep07');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP07');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep07');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9288;
const SRV_PORT = 8792;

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
      const rel = urlPath === '/' ? '/ep07.html' : urlPath;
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
  .th-split-tags {
    position: absolute; top: 750px; left: 54px; right: 54px;
    display: flex; justify-content: space-between; padding: 0 42px;
  }
  .th-tag-pill {
    font-size: 28px; font-weight: 800; padding: 8px 26px; border-radius: 999px;
    color: #FFFFFF; border: 3px solid #FFFFFF;
    box-shadow: 0 10px 24px rgba(20, 14, 56, 0.28); text-transform: uppercase;
  }
  .th-tag-pill.ok { background: #0FA968; }
  .th-tag-pill.no { background: #EF5F18; }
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
    '--window-size=1080,1920',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep07.html?clean=1`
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

    // OPSI 1: REKOMENDASI UTAMA — "MIMISAN? JANGAN DONGAK!"
    // Dipasangkan dengan Judul YT: "Hidung Berdarah? Pencet Sini 15 Menit!" (PASS strict, nol overlap)
    const r1 = await evalJS(`(async () => {
      const { seek, S, render, renderer, scene, camera, RAKA } = window.OPENER;
      await seek(42.5);
      S.camX = -2.25; S.camY = 2.65; S.camZ = 7.8;
      S.lookX = -0.15; S.lookY = 1.88; S.lookZ = 0.15;
      S.fov = 25;
      S.nosePinchRing = 0.0;
      S.mouthAirVis = 0.0;
      render(42.5);
      renderer.render(scene, camera);

      const nosePt = RAKA.nosePinchRing.position.clone();
      RAKA.headPivot.localToWorld(nosePt);
      nosePt.project(camera);
      const sx = Math.round((nosePt.x * 0.5 + 0.5) * 1080);
      const sy = Math.round((-nosePt.y * 0.5 + 0.5) * 1920);

      document.getElementById('thumb-svg').innerHTML =
        '<defs><filter id="sh1" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.45"/></filter></defs>' +
        '<g filter="url(#sh1)">' +
        '<circle cx="' + sx + '" cy="' + sy + '" r="88" fill="none" stroke="#FFFFFF" stroke-width="18"/>' +
        '<circle cx="' + sx + '" cy="' + sy + '" r="88" fill="none" stroke="#0FA968" stroke-width="11"/>' +
        '<path d="M ' + (sx + 215) + ' ' + (sy - 135) + ' Q ' + (sx + 185) + ' ' + (sy - 20) + ' ' + (sx + 102) + ' ' + (sy - 8) + '" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>' +
        '<path d="M ' + (sx + 215) + ' ' + (sy - 135) + ' Q ' + (sx + 185) + ' ' + (sy - 20) + ' ' + (sx + 102) + ' ' + (sy - 8) + '" fill="none" stroke="#0FA968" stroke-width="13" stroke-linecap="round"/>' +
        '<polygon points="' + (sx + 78) + ',' + (sy - 2) + ' ' + (sx + 124) + ',' + (sy - 36) + ' ' + (sx + 114) + ',' + (sy + 24) + '" fill="#0FA968" stroke="#FFFFFF" stroke-width="4"/>' +
        '</g>';

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x26A0;&#xFE0F; STOP REFLEKS INI!</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:74px;">MIMISAN?<br><span class="hl-badge" style="font-size:50px;">JANGAN DONGAK!</span></div></div>' +
        '</div>';
      return { sx, sy };
    })()`, true);
    console.log('Opsi 1:', r1);
    await sleep(150);
    const buf1 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Mimisan_Jangan_Dongak.png'), buf1);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep07_opsi_1.png'), buf1);
    safeWrite(path.join(OUT_DIR, 'thumb_ep07_opsi_1.png'), buf1);

    // OPSI 2: X-RAY ANATOMI CURIOSITY GAP — "90% DI DEPAN HIDUNG!"
    const r2 = await evalJS(`(async () => {
      const { seek, S, render, renderer, scene, camera } = window.OPENER;
      await seek(26.2);
      S.stageIdx = 1; S.clotMode = 0.0;
      S.camX = 0.02; S.camY = 1.80; S.camZ = 9.4;
      S.lookX = 0.0; S.lookY = 1.72; S.lookZ = 0.0;
      S.fov = 25;
      render(26.2);
      renderer.render(scene, camera);

      const nosePt = camera.position.clone().set(0.36, 1.98, 0.15);
      nosePt.project(camera);
      const rx = Math.round((nosePt.x * 0.5 + 0.5) * 1080);
      const ry = Math.round((-nosePt.y * 0.5 + 0.5) * 1920);

      document.getElementById('thumb-svg').innerHTML =
        '<defs><filter id="sh2" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.50"/></filter></defs>' +
        '<g filter="url(#sh2)">' +
        '<circle cx="' + rx + '" cy="' + ry + '" r="98" fill="none" stroke="#FFFFFF" stroke-width="18"/>' +
        '<circle cx="' + rx + '" cy="' + ry + '" r="98" fill="none" stroke="#EF5F18" stroke-width="11"/>' +
        '<path d="M ' + (rx + 195) + ' ' + (ry + 165) + ' Q ' + (rx + 175) + ' ' + (ry + 45) + ' ' + (rx + 108) + ' ' + (ry + 18) + '" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>' +
        '<path d="M ' + (rx + 195) + ' ' + (ry + 165) + ' Q ' + (rx + 175) + ' ' + (ry + 45) + ' ' + (rx + 108) + ' ' + (ry + 18) + '" fill="none" stroke="#EF5F18" stroke-width="13" stroke-linecap="round"/>' +
        '<polygon points="' + (rx + 82) + ',' + (ry + 10) + ' ' + (rx + 128) + ',' + (ry + 46) + ' ' + (rx + 118) + ',' + (ry - 14) + '" fill="#EF5F18" stroke="#FFFFFF" stroke-width="4"/>' +
        '</g>';

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x1F52C; FAKTA MEDIS X-RAY</div>' +
        '<div class="th-title-card dark"><div class="th-main" style="font-size:68px;">90% DI DEPAN<br><span class="hl-badge" style="font-size:48px;">HIDUNG!</span></div></div>' +
        '</div>';
      return { rx, ry };
    })()`, true);
    console.log('Opsi 2:', r2);
    await sleep(150);
    const buf2 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_XRay_90_Persen_Hidung.png'), buf2);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep07_opsi_2.png'), buf2);
    safeWrite(path.join(OUT_DIR, 'thumb_ep07_opsi_2.png'), buf2);

    // OPSI 3: SPLIT COMPARISON + URGENSI — ">30 MENIT? LANGSUNG IGD!"
    await evalJS(`(async () => {
      const { seek, S, render, renderer, scene, camera } = window.OPENER;
      await seek(59.3);
      S.stageIdx = 2;
      S.camX = 0.0; S.camY = 1.70; S.camZ = 9.4;
      S.lookX = 0.0; S.lookY = 1.66; S.lookZ = 0.0;
      S.fov = 25;
      render(59.3);
      renderer.render(scene, camera);

      document.getElementById('thumb-svg').innerHTML = '';
      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker indigo">&#x1F6A8; P3K DARURAT</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:68px;">&gt;30 MENIT?<br><span class="hl-badge" style="font-size:48px;">LANGSUNG IGD!</span></div></div>' +
        '</div>' +
        '<div class="th-split-tags">' +
        '<div class="th-tag-pill no">&#x2717; DONGAK</div>' +
        '<div class="th-tag-pill ok">&#x2713; CONDONG</div>' +
        '</div>';
      return true;
    })()`, true);
    console.log('Opsi 3 done');
    await sleep(150);
    const buf3 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Lebih_30_Menit_IGD.png'), buf3);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep07_opsi_3.png'), buf3);
    safeWrite(path.join(OUT_DIR, 'thumb_ep07_opsi_3.png'), buf3);

    const p1 = path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Mimisan_Jangan_Dongak.png');
    const p2 = path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_XRay_90_Persen_Hidung.png');
    const p3 = path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Lebih_30_Menit_IGD.png');
    for (const sheetOut of [
      path.join(PUBLISH_DIR, 'thumb_ep07_3_opsi_sheet.jpg'),
      path.join(VAULT_DIR, 'thumb_ep07_3_opsi_sheet.jpg'),
      path.join(OUT_DIR, 'thumb_ep07_3_opsi_sheet.jpg')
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
