import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep06');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP06');
const ARTIFACT_DIR = 'C:/Users/krgun/.gemini/antigravity/brain/3678eeba-eba4-4d49-ada1-cda24ba26f4e';

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep06');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9286;
const SRV_PORT = 8790;

let chromeBin = 'chrome';
if (process.platform === 'win32') {
  const candidates = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    path.join(os.homedir(), 'AppData/Local/Google/Chrome/Application/chrome.exe')
  ];
  chromeBin = candidates.find(p => fs.existsSync(p)) || 'chrome';
} else if (process.platform === 'darwin') {
  chromeBin = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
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
      const rel = urlPath === '/' ? '/ep06.html' : urlPath;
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
    display: none !important;
    opacity: 0 !important;
    visibility: hidden !important;
  }
  #thumb-svg {
    position: fixed; inset: 0; width: 1080px; height: 1920px;
    z-index: 99990; pointer-events: none;
  }
  #thumb-overlay {
    position: fixed; inset: 0; width: 1080px; height: 1920px;
    z-index: 99995; pointer-events: none;
    font-family: 'Plus Jakarta Sans', sans-serif;
  }
  .th-header-wrap {
    position: absolute; top: 256px; left: 44px; right: 44px;
    display: flex; flex-direction: column; align-items: center; text-align: center; gap: 10px;
  }
  .th-kicker {
    display: inline-flex; align-items: center; gap: 10px;
    background: #EF5F18; color: #FFFFFF;
    font-size: 25px; font-weight: 800; letter-spacing: 0.04em;
    padding: 8px 26px; border-radius: 999px; border: 3px solid #FFFFFF;
    box-shadow: 0 10px 24px rgba(239, 95, 24, 0.42);
    text-transform: uppercase;
  }
  .th-kicker.indigo {
    background: #261A66;
    box-shadow: 0 10px 24px rgba(38, 26, 102, 0.38);
  }
  .th-title-card {
    background: #FFFFFF; border: 4px solid #261A66; border-radius: 30px;
    padding: 18px 32px 20px;
    box-shadow: 0 22px 48px rgba(20, 14, 56, 0.24);
  }
  .th-title-card.dark {
    background: #261A66; border: 4px solid #FFFFFF;
    box-shadow: 0 22px 48px rgba(8, 6, 26, 0.50);
  }
  .th-main {
    font-size: 62px; font-weight: 800; line-height: 1.06; letter-spacing: -0.035em;
    color: #261A66; text-transform: uppercase;
  }
  .th-title-card.dark .th-main { color: #FFFFFF; }
  .th-main .hl-badge {
    display: inline-block; background: #EF5F18; color: #FFFFFF;
    padding: 6px 22px 9px; border-radius: 14px; margin-top: 8px; font-size: 42px;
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
    '--window-size=1080,1920',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep06.html?clean=1`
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

    await send('Page.enable');
    await send('Emulation.setDeviceMetricsOverride', {
      width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false
    });

    for (let i = 0; i < 50; i++) {
      const r = await send('Runtime.evaluate', {
        expression: 'Boolean(window.OPENER && window.OPENER.ready && document.fonts.status === "loaded")',
        returnByValue: true
      });
      if (r?.result?.result?.value) break;
      await sleep(200);
    }
    await sleep(250);

    // Inject Thumbnail CSS + Lock Visual Opsi 1 (Mas Raka Bathroom Diorama + STOP Palm + 2 Bottles)
    const initRes = await send('Runtime.evaluate', {
      expression: `(() => {
        window.OPENER.tl.pause();
        const st = document.createElement('style');
        st.textContent = ${JSON.stringify(THUMB_CSS)};
        document.head.appendChild(st);

        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.id = 'thumb-svg';
        svg.setAttribute('viewBox', '0 0 1080 1920');
        document.body.appendChild(svg);

        const ov = document.createElement('div');
        ov.id = 'thumb-overlay';
        document.body.appendChild(ov);

        const { tl, S, render, renderer, scene, camera, getWorldAnchor } = window.OPENER;
        tl.time(0.25, false);
        render(0.25);

        S.stageIdx = 0;
        S.camX = 0.42; S.camY = 2.75; S.camZ = 9.25;
        S.lookX = 0.0; S.lookY = 1.62; S.lookZ = -0.15;
        S.fov = 25;
        S.gasDensity = 0.48;
        S.puddleAlpha = 0.85;

        render(0.25);
        camera.updateMatrixWorld(true);
        camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
        renderer.render(scene, camera);

        const handPt = getWorldAnchor('handR');
        handPt.project(camera);
        const sx = Math.round((handPt.x * 0.5 + 0.5) * 1080);
        const sy = Math.round((-handPt.y * 0.5 + 0.5) * 1920);

        document.getElementById('thumb-svg').innerHTML =
          '<defs><filter id="sh1" x="-30%" y="-30%" width="160%" height="160%">' +
          '<feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.45"/>' +
          '</filter></defs><g filter="url(#sh1)">' +
          '<circle cx="' + sx + '" cy="' + sy + '" r="88" fill="none" stroke="#FFFFFF" stroke-width="18"/>' +
          '<circle cx="' + sx + '" cy="' + sy + '" r="88" fill="none" stroke="#EF5F18" stroke-width="11"/>' +
          '<path d="M ' + (sx - 185) + ' ' + (sy - 175) + ' Q ' + (sx - 175) + ' ' + (sy - 45) + ' ' + (sx - 102) + ' ' + (sy - 20) + '" fill="none" stroke="#FFFFFF" stroke-width="22" stroke-linecap="round"/>' +
          '<path d="M ' + (sx - 185) + ' ' + (sy - 175) + ' Q ' + (sx - 175) + ' ' + (sy - 45) + ' ' + (sx - 102) + ' ' + (sy - 20) + '" fill="none" stroke="#EF5F18" stroke-width="13" stroke-linecap="round"/>' +
          '<polygon points="' + (sx - 74) + ',' + (sy - 12) + ' ' + (sx - 122) + ',' + (sy - 48) + ' ' + (sx - 110) + ',' + (sy + 14) + '" fill="#EF5F18" stroke="#FFFFFF" stroke-width="4"/>' +
          '</g>';

        return { injected: true, sx, sy };
      })()`,
      returnByValue: true
    });
    console.log('Init Visual Opsi 1:', JSON.stringify(initRes?.result?.result?.value));

    // =========================================================================
    // OPSI 1A (GAYA KHAS EP01-EP05): "NYIKAT KAMAR MANDI? / JANGAN CAMPUR 2 INI!"
    // Relatable kebiasaan harian + larangan menohok
    // =========================================================================
    await send('Runtime.evaluate', {
      expression: `(() => {
        document.getElementById('thumb-overlay').innerHTML =
          '<div class="th-header-wrap">' +
          '<div class="th-kicker">&#x26A0;&#xFE0F; STOP KEBIASAAN INI!</div>' +
          '<div class="th-title-card"><div class="th-main" style="font-size:58px;">NYIKAT KAMAR MANDI?<br><span class="hl-badge" style="font-size:44px;">JANGAN CAMPUR 2 INI!</span></div></div>' +
          '</div>';
      })()`
    });
    await sleep(150);
    const snap1 = await send('Page.captureScreenshot', { format: 'png' });
    const buf1 = Buffer.from(snap1.result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Jangan_Campur_2_Ini.png'), buf1);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep06_opsi_1.png'), buf1);
    safeWrite(path.join(OUT_DIR, 'thumb_ep06_opsi_1.png'), buf1);

    // =========================================================================
    // OPSI 1B (DAMPAK FATAL MENOHOK): "CAMPUR PEMUTIH & WC? / PARU-PARU TERBAKAR!"
    // Langsung jawab "kenapa gak boleh?" dengan dampak paling bikin kaget
    // =========================================================================
    await send('Runtime.evaluate', {
      expression: `(() => {
        document.getElementById('thumb-overlay').innerHTML =
          '<div class="th-header-wrap">' +
          '<div class="th-kicker">&#x1F6A8; BAHAYA DI KAMAR MANDI!</div>' +
          '<div class="th-title-card dark"><div class="th-main" style="font-size:58px;">CAMPUR PEMUTIH &amp; WC?<br><span class="hl-badge" style="font-size:44px;">PARU-PARU TERBAKAR!</span></div></div>' +
          '</div>';
      })()`
    });
    await sleep(150);
    const snap2 = await send('Page.captureScreenshot', { format: 'png' });
    const buf2 = Buffer.from(snap2.result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_Paru_Paru_Terbakar.png'), buf2);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep06_opsi_2.png'), buf2);
    safeWrite(path.join(OUT_DIR, 'thumb_ep06_opsi_2.png'), buf2);

    // =========================================================================
    // OPSI 1C (CURIOSITY + ALASAN ORANG SERING LAKUKAN): "BIAR CEPAT BERSIH? / JADI GAS BERACUN!"
    // Menyerang niat "biar cepat bersih" -> langsung berubah jadi gas beracun
    // =========================================================================
    await send('Runtime.evaluate', {
      expression: `(() => {
        document.getElementById('thumb-overlay').innerHTML =
          '<div class="th-header-wrap">' +
          '<div class="th-kicker indigo">&#x2620;&#xFE0F; JANGAN TUANG BERSAMAAN!</div>' +
          '<div class="th-title-card"><div class="th-main" style="font-size:60px;">BIAR CEPAT BERSIH?<br><span class="hl-badge" style="font-size:44px;">JADI GAS BERACUN!</span></div></div>' +
          '</div>';
      })()`
    });
    await sleep(150);
    const snap3 = await send('Page.captureScreenshot', { format: 'png' });
    const buf3 = Buffer.from(snap3.result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Jadi_Gas_Beracun.png'), buf3);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep06_opsi_3.png'), buf3);
    safeWrite(path.join(OUT_DIR, 'thumb_ep06_opsi_3.png'), buf3);

    // Remove old differently named files in Publish_Kit_EP06 if present
    for (const oldName of [
      '04_Thumbnail_Opsi_1_Klorin_25x_Lebih_Berat.png',
      '05_Thumbnail_Opsi_2_Paru_Terbakar_3_Langkah.png',
      '06_Thumbnail_Opsi_3_Fisika_Mengendap_25x.png'
    ]) {
      try { fs.rmSync(path.join(PUBLISH_DIR, oldName), { force: true }); } catch {}
    }

    // Stitch 3-up horizontal contact sheet via ffmpeg
    const p1 = path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Jangan_Campur_2_Ini.png');
    const p2 = path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_Paru_Paru_Terbakar.png');
    const p3 = path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Jadi_Gas_Beracun.png');
    for (const sheetOut of [
      path.join(PUBLISH_DIR, 'thumb_ep06_3_opsi_sheet.jpg'),
      path.join(VAULT_DIR, 'thumb_ep06_3_opsi_sheet.jpg'),
      path.join(OUT_DIR, 'thumb_ep06_3_opsi_sheet.jpg'),
      path.join(ARTIFACT_DIR, 'thumb_ep06_3_opsi_sheet.jpg')
    ]) {
      fs.mkdirSync(path.dirname(sheetOut), { recursive: true });
      execFileSync('ffmpeg', [
        '-y', '-i', p1, '-i', p2, '-i', p3,
        '-filter_complex', '[0:v]scale=720:1280[c0];[1:v]scale=720:1280[c1];[2:v]scale=720:1280[c2];[c0][c1][c2]hstack=inputs=3[out]',
        '-map', '[out]', '-q:v', '2', sheetOut
      ], { stdio: 'ignore', env: CHILD_ENV });
      console.log('Built contact sheet:', sheetOut);
    }
  } finally {
    try { if (ws) ws.close(); } catch {}
    chrome.kill();
    srv.close();
    await sleep(400);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  }
})();
