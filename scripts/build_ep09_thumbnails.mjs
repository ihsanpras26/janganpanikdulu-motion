import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep09');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP09');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep09');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9299;
const SRV_PORT = 8799;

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
      const rel = urlPath === '/' ? '/ep09.html' : urlPath;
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
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      try { fs.rmSync(fp, { force: true }); } catch {}
      fs.writeFileSync(fp, buf);
      return;
    } catch (err) {
      if (attempt === 3) throw err;
    }
  }
}

const THUMB_CSS = `
  #hook-card, #step-tracker, #sub-wrap, #call1, #call2, #call3, #call4, #OverlaySVG, #outro-wipe, #outro-ui {
    display: none !important; opacity: 0 !important; visibility: hidden !important;
  }
  #thumb-scrim-top {
    position: fixed; top: 0; left: 0; width: 1080px; height: 560px; z-index: 99985; pointer-events: none;
    background: linear-gradient(180deg, rgba(20, 14, 56, 0.28) 0%, rgba(20, 14, 56, 0.0) 100%);
  }
  #thumb-svg {
    position: fixed; inset: 0; width: 1080px; height: 1920px; z-index: 99990; pointer-events: none;
  }
  #thumb-overlay {
    position: fixed; inset: 0; width: 1080px; height: 1920px; z-index: 99995; pointer-events: none;
    font-family: 'Plus Jakarta Sans', sans-serif;
  }
  .th-header-wrap {
    position: absolute; top: 196px; left: 46px; right: 46px;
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
  .th-kicker.emerald {
    background: #0FA968; box-shadow: 0 10px 24px rgba(15, 169, 104, 0.38);
  }
  .th-title-card {
    background: #FFFFFF; border: 4px solid #261A66; border-radius: 30px;
    padding: 20px 38px 24px; box-shadow: 0 22px 48px rgba(20, 14, 56, 0.24);
  }
  .th-title-card.dark {
    background: #261A66; border: 4px solid #FFFFFF; box-shadow: 0 22px 48px rgba(8, 6, 26, 0.50);
  }
  .th-main {
    font-size: 64px; font-weight: 800; line-height: 1.05; letter-spacing: -0.035em;
    color: #261A66; text-transform: uppercase;
  }
  .th-title-card.dark .th-main { color: #FFFFFF; }
  .th-main .hl-badge {
    display: inline-block; background: #EF5F18; color: #FFFFFF;
    padding: 6px 26px 9px; border-radius: 16px; margin-top: 10px;
  }
  .th-main .hl-badge.emerald {
    background: #0FA968;
  }
  .th-float-pill {
    position: absolute;
    background: #EF5F18; color: #FFFFFF; border: 4px solid #FFFFFF; border-radius: 999px;
    padding: 10px 26px; font-size: 32px; font-weight: 800; letter-spacing: 0.02em;
    box-shadow: 0 14px 32px rgba(20, 14, 56, 0.34); transform: translate(-50%, -50%);
    white-space: nowrap; text-transform: uppercase;
  }
  .th-float-pill.emerald { background: #0FA968; }
  .th-float-pill.indigo { background: #261A66; }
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
    `http://127.0.0.1:${SRV_PORT}/ep09.html?clean=1`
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
      const scrimTop = document.createElement('div');
      scrimTop.id = 'thumb-scrim-top'; document.body.appendChild(scrimTop);
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.id = 'thumb-svg'; svg.setAttribute('viewBox', '0 0 1080 1920');
      document.body.appendChild(svg);
      const ov = document.createElement('div');
      ov.id = 'thumb-overlay'; document.body.appendChild(ov);
      return true;
    })()`);

    // Helper injected once into page to find 3D target screen coords cleanly & tint nailRing when needed
    await evalJS(`(() => {
      window.THUMB_HELPERS = {
        getScooterRingAndAnchor: () => {
          const { roadGroup, scene, camera } = window.OPENER;
          let nailRing = null;
          let nailHead = null;
          roadGroup.traverse(o => {
            if (!o.isMesh || !o.geometry) return;
            if (o.geometry.type === 'TorusGeometry' && o.material && !nailRing) {
              const col = o.material.color ? o.material.color.getHex() : 0;
              if (col === 0xef5f18 || col === 0x0fa968) nailRing = o;
            }
          });
          scene.updateMatrixWorld(true);
          const worldPt = nailRing ? nailRing.getWorldPosition(camera.position.clone()) : camera.position.clone().set(-0.14, 0.30, 0.08);
          const proj = worldPt.clone().project(camera);
          return {
            nailRing,
            x: Math.round((proj.x * 0.5 + 0.5) * 1080),
            y: Math.round((-proj.y * 0.5 + 0.5) * 1920)
          };
        },
        projectWorld: (wx, wy, wz) => {
          const { scene, camera } = window.OPENER;
          scene.updateMatrixWorld(true);
          const p = camera.position.clone().set(wx, wy, wz);
          p.project(camera);
          return {
            x: Math.round((p.x * 0.5 + 0.5) * 1080),
            y: Math.round((-p.y * 0.5 + 0.5) * 1920)
          };
        },
        arrowSvg: (id, x1, y1, cx, cy, x2, y2, color) => {
          const ang = Math.atan2(y2 - cy, x2 - cx);
          const tipLen = 34;
          const ax1 = Math.round(x2 - tipLen * Math.cos(ang - 0.52));
          const ay1 = Math.round(y2 - tipLen * Math.sin(ang - 0.52));
          const ax2 = Math.round(x2 - tipLen * Math.cos(ang + 0.52));
          const ay2 = Math.round(y2 - tipLen * Math.sin(ang + 0.52));
          const tipX = Math.round(x2 + 12 * Math.cos(ang));
          const tipY = Math.round(y2 + 12 * Math.sin(ang));
          return '<defs><filter id="' + id + '" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#140E38" flood-opacity="0.45"/></filter></defs>' +
            '<g filter="url(#' + id + ')">' +
            '<path d="M ' + x1 + ' ' + y1 + ' Q ' + cx + ' ' + cy + ' ' + x2 + ' ' + y2 + '" fill="none" stroke="#FFFFFF" stroke-width="24" stroke-linecap="round"/>' +
            '<path d="M ' + x1 + ' ' + y1 + ' Q ' + cx + ' ' + cy + ' ' + x2 + ' ' + y2 + '" fill="none" stroke="' + color + '" stroke-width="14" stroke-linecap="round"/>' +
            '<polygon points="' + tipX + ',' + tipY + ' ' + ax1 + ',' + ay1 + ' ' + ax2 + ',' + ay2 + '" fill="' + color + '" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>' +
            '</g>';
        }
      };
      return true;
    })()`);

    // OPSI 1: CHARACTER HERO STOP + PAKU DI BAN (Uncropped Mas Raka + Orange Arrow to Paku) — "BAN KENA PAKU? STOP CABUT!"
    await evalJS(`(async () => {
      const { seek, S, render } = window.OPENER;
      await seek(1.4);
      S.az = -12; S.el = 15; S.dist = 10.05; S.tx = -0.18; S.ty = 1.44; S.fov = 24; S.blur = 0;
      S.rakaX = -0.74; S.rakaZ = 0.42; S.rakaRotY = 0.28; S.rakaStopAmt = 1.0; S.rakaMood = 0;
      S.roadNailRingVis = 1.0; S.signVis = 0.0; S.pumpVis = 0.0;
      render(1.4);

      const { nailRing, x: nx, y: ny } = window.THUMB_HELPERS.getScooterRingAndAnchor();
      if (nailRing) nailRing.material.color.setHex(0xEF5F18);
      render(1.4);

      const px = Math.min(835, nx + 305), py = ny - 255;
      document.getElementById('thumb-svg').innerHTML =
        window.THUMB_HELPERS.arrowSvg('sh1', px, py + 42, px + 40, ny - 105, nx + 54, ny - 36, '#EF5F18');

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x26A0;&#xFE0F; PEMOTOR WAJIB TAHU!</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:64px;">BAN KENA PAKU?<br><span class="hl-badge" style="font-size:44px;">STOP LANGSUNG CABUT!</span></div></div>' +
        '</div>' +
        '<div class="th-float-pill" style="left:' + px + 'px;top:' + py + 'px;">JANGAN CABUT!</div>';
      return true;
    })()`, true);
    console.log('Opsi 1 done');
    await sleep(150);
    const buf1 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    safeWrite(path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Ban_Kena_Paku_Stop_Cabut.png'), buf1);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep09_opsi_1.png'), buf1);
    safeWrite(path.join(OUT_DIR, 'thumb_ep09_opsi_1.png'), buf1);

    // OPSI 2: CHARACTER PANIK MEGANG TANG + JET ANGIN BOCOR & BAN KEMPES — "NEKAT CABUT PAKU? RUGI 700 RIBUAN!"
    await evalJS(`(async () => {
      const { seek, S, render } = window.OPENER;
      await seek(12.6);
      S.az = -6; S.el = 15; S.dist = 10.15; S.tx = -0.18; S.ty = 1.44; S.fov = 24; S.blur = 0;
      S.rakaX = -0.78; S.rakaZ = 0.44; S.rakaRotY = 0.34;
      S.rakaMood = 1; S.rakaPliersAmt = 0.58; S.rakaShockAmt = 0.72; S.roadNailPull = 0.40;
      S.pliersVis = 1.0; S.airJetVis = 1.0; S.flatSquash = 0.95; S.roadNailRingVis = 1.0; S.signVis = 0.0; S.pumpVis = 0.0;
      render(12.6);

      const { nailRing, x: nx, y: ny } = window.THUMB_HELPERS.getScooterRingAndAnchor();
      if (nailRing) nailRing.material.color.setHex(0xEF5F18);
      render(12.6);

      const px = Math.min(835, nx + 310), py = ny - 255;
      document.getElementById('thumb-svg').innerHTML =
        window.THUMB_HELPERS.arrowSvg('sh2', px, py + 42, px + 40, ny - 105, nx + 54, ny - 36, '#EF5F18');

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker">&#x1F631; EFEK SALAH TINDAKAN</div>' +
        '<div class="th-title-card dark"><div class="th-main" style="font-size:60px;">NEKAT CABUT PAKU?<br><span class="hl-badge" style="font-size:44px;">RUGI 700 RIBUAN!</span></div></div>' +
        '</div>' +
        '<div class="th-float-pill indigo" style="left:' + px + 'px;top:' + py + 'px;">CESS! BOCOR TOTAL</div>';
      return true;
    })()`, true);
    console.log('Opsi 2 done');
    await sleep(150);
    const buf2 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    try { fs.rmSync(path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_XRay_Rugi_700Rb.png'), { force: true }); } catch {}
    safeWrite(path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_Panik_Cabut_Rugi_700Rb.png'), buf2);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep09_opsi_2.png'), buf2);
    safeWrite(path.join(OUT_DIR, 'thumb_ep09_opsi_2.png'), buf2);

    // OPSI 3: CHARACTER SOLUSI CERDAS DAYLIGHT + BENGKEL BAN + BAN AMAN — "KENA PAKU DI JALAN? TAHAN → TIP-TOP!"
    await evalJS(`(async () => {
      const { seek, S, render } = window.OPENER;
      await seek(52.8);
      S.az = -9; S.el = 15; S.dist = 10.25; S.tx = -0.18; S.ty = 1.45; S.fov = 24; S.blur = 0;
      S.isDaylight = 1.0; S.rakaX = -0.78; S.rakaZ = 0.42; S.rakaRotY = 0.24; S.rakaMood = 3;
      S.rakaExplainAmt = 0.92; S.rakaWave = 0.0; S.rakaPumpAmt = 0.0; S.pumpPropVis = 0.0; S.pumpVis = 0.0;
      S.signVis = 1.0; S.roadNailRingVis = 1.0; S.roadNailPull = 0.0; S.flatSquash = 0.0;
      render(52.8);

      const { nailRing, x: nx, y: ny } = window.THUMB_HELPERS.getScooterRingAndAnchor();
      if (nailRing) nailRing.material.color.setHex(0x0FA968);
      render(52.8);

      const px = Math.min(835, nx + 315), py = ny - 230;
      document.getElementById('thumb-svg').innerHTML =
        window.THUMB_HELPERS.arrowSvg('sh3', px, py + 40, px + 40, ny - 95, nx + 54, ny - 36, '#0FA968');

      document.getElementById('thumb-overlay').innerHTML =
        '<div class="th-header-wrap">' +
        '<div class="th-kicker emerald">&#x2705; TEKNIK AMAN PEMOTOR</div>' +
        '<div class="th-title-card"><div class="th-main" style="font-size:60px;">KENA PAKU DI JALAN?<br><span class="hl-badge emerald" style="font-size:44px;">TAHAN &#x2192; TIP-TOP!</span></div></div>' +
        '</div>' +
        '<div class="th-float-pill emerald" style="left:' + px + 'px;top:' + py + 'px;">AMAN KE BENGKEL</div>';
      return true;
    })()`, true);
    console.log('Opsi 3 done');
    await sleep(150);
    const buf3 = Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).result.data, 'base64');
    try { fs.rmSync(path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Cacing_vs_TipTop.png'), { force: true }); } catch {}
    safeWrite(path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Solusi_Tahan_TipTop.png'), buf3);
    safeWrite(path.join(VAULT_DIR, 'thumb_ep09_opsi_3.png'), buf3);
    safeWrite(path.join(OUT_DIR, 'thumb_ep09_opsi_3.png'), buf3);

    const p1 = path.join(PUBLISH_DIR, '04_Thumbnail_Opsi_1_Ban_Kena_Paku_Stop_Cabut.png');
    const p2 = path.join(PUBLISH_DIR, '05_Thumbnail_Opsi_2_Panik_Cabut_Rugi_700Rb.png');
    const p3 = path.join(PUBLISH_DIR, '06_Thumbnail_Opsi_3_Solusi_Tahan_TipTop.png');
    for (const sheetOut of [
      path.join(PUBLISH_DIR, 'thumb_ep09_3_opsi_sheet.jpg'),
      path.join(VAULT_DIR, 'thumb_ep09_3_opsi_sheet.jpg'),
      path.join(OUT_DIR, 'thumb_ep09_3_opsi_sheet.jpg')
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
