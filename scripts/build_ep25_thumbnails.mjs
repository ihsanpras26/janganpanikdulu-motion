import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep25');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP25');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep25');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9255;
const SRV_PORT = 8755;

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
  '.wav': 'audio/wav',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json'
};

function startServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep25.html' : urlPath;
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
#th-overlay {
  position: fixed; inset: 0; pointer-events: none; z-index: 99999;
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}
.th-scrim-top {
  position: absolute; top: 0; left: 0; right: 0; height: 620px;
  background: linear-gradient(180deg, rgba(8,11,26,0.92) 0%, rgba(8,11,26,0.56) 58%, rgba(8,11,26,0) 100%);
}
.th-scrim-bot {
  position: absolute; bottom: 0; left: 0; right: 0; height: 460px;
  background: linear-gradient(0deg, rgba(8,11,26,0.88) 0%, rgba(8,11,26,0.36) 55%, rgba(8,11,26,0) 100%);
}
.th-scrim-top.light-mode {
  height: 430px;
  background: linear-gradient(180deg, rgba(38,26,102,0.16) 0%, rgba(38,26,102,0) 100%);
}
.th-scrim-bot.light-mode {
  height: 360px;
  background: linear-gradient(0deg, rgba(38,26,102,0.18) 0%, rgba(38,26,102,0) 100%);
}
.th-head {
  position: absolute; top: 118px; left: 52px; right: 52px;
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 14px;
}
.th-title {
  margin: 0;
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  font-weight: 800; font-size: 70px; line-height: 1.05; letter-spacing: -0.032em;
  color: #FFFFFF;
  paint-order: stroke fill;
  -webkit-text-stroke: 14px #261A66;
  filter: drop-shadow(0 10px 22px rgba(6,5,24,0.45));
}
.th-title em.amber { font-style: normal; color: #FF9F43; }
.th-title em.hot { font-style: normal; color: #FF6B57; }
.th-title em.ok { font-style: normal; color: #34D399; }
.th-sub {
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  font-weight: 700; font-size: 26px; line-height: 1.3;
  color: #FFFFFF;
  background: rgba(38,26,102,0.88);
  border: 2px solid rgba(255,255,255,0.45);
  padding: 8px 22px;
  border-radius: 999px;
  max-width: 900px;
}
.th-vs-pill {
  position: absolute; left: 50%; top: 925px; transform: translate(-50%, -50%);
  display: flex; align-items: center; gap: 16px;
}
.th-vs-tag {
  padding: 8px 18px; border-radius: 999px; font-size: 21px; font-weight: 800; color: #FFFFFF;
  border: 3px solid #FFFFFF; box-shadow: 0 8px 18px rgba(10,8,30,0.22);
}
.th-vs-tag.bad { background: #E11D48; }
.th-vs-tag.good { background: #0FA968; }
.th-vs-circle {
  width: 68px; height: 68px; border-radius: 50%; background: #FFFFFF; color: #261A66;
  border: 4px solid #EF5F18; font-weight: 800; font-size: 25px;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 8px 18px rgba(10,8,30,0.25);
}
.th-bot-card {
  position: absolute; left: 52px; right: 52px; bottom: 132px;
  padding: 20px 24px; border-radius: 20px;
  background: #FFFFFF;
  border: 3px solid #261A66;
  box-shadow: 0 8px 0 #261A66, 0 18px 36px rgba(6,5,24,0.42);
  display: flex; align-items: center; justify-content: space-between; gap: 18px;
}
.th-bot-k {
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 700; font-size: 18px; line-height: 1.1; letter-spacing: 0.04em;
  color: #475569; text-transform: uppercase; margin-bottom: 6px;
}
.th-bot-v {
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  font-weight: 800; font-size: 26px; line-height: 1.18;
  color: #261A66; letter-spacing: -0.02em;
}
.th-bot-tag {
  padding: 12px 20px; border-radius: 14px; white-space: nowrap;
  font-family: 'Plus Jakarta Sans', sans-serif;
  font-weight: 800; font-size: 19px; line-height: 1; letter-spacing: 0.04em;
  background: #261A66; color: #FFFFFF;
}
.th-bot-tag.hot { background: #9F1239; color: #FFFFFF; }
.th-bot-tag.ok { background: #065F46; color: #FFFFFF; }
.th-brand {
  position: absolute; left: 50%; bottom: 50px; transform: translateX(-50%);
  display: inline-flex; align-items: center; gap: 10px;
  padding: 9px 22px 10px 16px; border-radius: 999px;
  background: #FFFFFF; border: 2.5px solid #261A66;
  box-shadow: 0 4px 0 #261A66, 0 12px 24px rgba(6,5,24,0.34);
  font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
  font-weight: 800; font-size: 20px; letter-spacing: -0.015em; color: #261A66;
}
.th-brand-dot {
  width: 10px; height: 10px; border-radius: 50%;
  background: #EF5F18; display: inline-block;
}
`;

const OPTIONS = [
  {
    key: 'opsi1',
    publishName: '04_Thumbnail_Opsi_1_Stop_Masukin_Beras.png',
    vaultName: 'ep25_thumb_opsi1.png',
    previewName: 'thumb_opsi1.png',
    t: 4.55,
    glShiftY: 38,
    line1: 'HP KECEMPLUNG AIR?',
    line2: '<em class="hot">STOP MASUKIN BERAS!</em>',
    sub: 'Bukan cepat kering, mesin justru cepat berkerak dan korslet',
    botK: 'DILARANG RESMI APPLE',
    botV: 'Butir beras cuma nyerap air di luar, bukan di dalam',
    botTag: 'JANGAN PANIK',
    botTagClass: 'hot'
  },
  {
    key: 'opsi2',
    publishName: '05_Thumbnail_Opsi_2_Kerak_Masuk_Mesin.png',
    vaultName: 'ep25_thumb_opsi2.png',
    previewName: 'thumb_opsi2.png',
    t: 24.80,
    glShiftY: 0,
    line1: 'KERAK PATI BERAS',
    line2: '<em class="amber">NYUMBAT DI PIN!</em>',
    sub: 'Debu putih & sisa air menggumpal jadi kerak lengket di port USB-C',
    botK: 'EFEK MAKRO DALAM HP',
    botV: 'Listrik mudah korslet dan komponen logam karatan',
    botTag: 'LIHAT BUKTINYA',
    botTagClass: 'hot'
  },
  {
    key: 'opsi3',
    publishName: '06_Thumbnail_Opsi_3_Beras_VS_Angin_Biasa.png',
    vaultName: 'ep25_thumb_opsi3.png',
    previewName: 'thumb_opsi3.png',
    t: 81.20,
    glShiftY: 105,
    lightMode: true,
    showVs: true,
    line1: 'KUBUR DI BERAS',
    line2: '<em class="ok">VS ANGIN BIASA</em>',
    sub: 'Atas: kerak & korslet · Bawah: kering aman 24 jam',
    botK: '3 LANGKAH PENYELAMATAN',
    botV: 'Matikan HP, hadapkan cas ke bawah, keringkan depan kipas',
    botTag: 'AMAN 24 JAM',
    botTagClass: 'ok'
  }
];

(async () => {
  const srv = await startServer(SRV_PORT);
  const chrome = spawn(chromeBin, [
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${USER_DATA}`,
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
    '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle',
    '--window-size=1080,1920', '--force-device-scale-factor=1',
    '--hide-scrollbars', '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep25.html?clean=1`
  ], { stdio: 'ignore', env: CHILD_ENV });

  try {
    const wsUrl = await waitForCDP(PORT);
    const ws = new WebSocket(wsUrl);
    await new Promise(r => ws.addEventListener('open', r));
    let id = 0;
    const pending = new Map();
    ws.addEventListener('message', ev => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    });
    const send = (method, params = {}) => new Promise((resolve, reject) => {
      const cur = ++id;
      pending.set(cur, (m) => m.error ? reject(m.error) : resolve(m));
      ws.send(JSON.stringify({ id: cur, method, params }));
    });

    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
    await sleep(600);

    for (let attempt = 0; attempt < 6; attempt++) {
      try {
        const res = await send('Runtime.evaluate', {
          expression: `(async()=>{
            const t0 = Date.now();
            while ((!window.OPENER || !window.OPENER.ready) && Date.now() - t0 < 25000) {
              await new Promise(r => setTimeout(r, 100));
            }
            await document.fonts.ready;
            return Boolean(window.OPENER && window.OPENER.ready);
          })()`,
          awaitPromise: true,
          returnByValue: true
        });
        if (res?.result?.result?.value) break;
      } catch (e) {
        if (attempt === 5) throw e;
        await sleep(500);
      }
    }

    await send('Runtime.evaluate', {
      expression: `(() => {
        const st = document.createElement('style');
        st.textContent = ${JSON.stringify(THUMB_CSS)};
        document.head.appendChild(st);
        const hud = document.getElementById('hud');
        if (hud) hud.style.display = 'none';
      })()`
    });

    fs.mkdirSync(OUT_DIR, { recursive: true });
    fs.mkdirSync(VAULT_DIR, { recursive: true });
    fs.mkdirSync(PUBLISH_DIR, { recursive: true });

    const publishImgs = [];
    for (const opt of OPTIONS) {
      const evalRes = await send('Runtime.evaluate', {
        expression: `(async () => {
          await window.OPENER.seek(${opt.t});
          const glCanvas = window.OPENER.renderer.domElement;
          if (glCanvas) glCanvas.style.transform = ${opt.glShiftY ? `'translateY(${opt.glShiftY}px)'` : `'none'`};
          const stage = document.getElementById('stage') || document.body;
          if (stage && stage.style) stage.style.background = ${opt.lightMode ? `'#F4F7FB'` : `'#DCE7F5'`};
          let ov = document.getElementById('th-overlay');
          if (!ov) {
            ov = document.createElement('div');
            ov.id = 'th-overlay';
            stage.appendChild(ov);
          }
          ov.innerHTML = \`
            <div class="th-scrim-top ${opt.lightMode ? 'light-mode' : ''}"></div>
            <div class="th-scrim-bot ${opt.lightMode ? 'light-mode' : ''}"></div>
            <div class="th-head">
              <h1 class="th-title">${opt.line1}<br>${opt.line2}</h1>
              <div class="th-sub">${opt.sub}</div>
            </div>
            ${opt.showVs ? '<div class="th-vs-pill"><span class="th-vs-tag bad">&#10005; ATAS: SALAH</span><div class="th-vs-circle">VS</div><span class="th-vs-tag good">&#10003; BAWAH: AMAN</span></div>' : ''}
            <div class="th-bot-card">
              <div>
                <div class="th-bot-k">${opt.botK}</div>
                <div class="th-bot-v">${opt.botV}</div>
              </div>
              <div class="th-bot-tag ${opt.botTagClass}">${opt.botTag}</div>
            </div>
            <div class="th-brand"><span class="th-brand-dot"></span>@janganpanikdulu</div>
          \`;
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const gl = window.OPENER.renderer.getContext();
          return { blur: window.OPENER.S.blur, lost: gl.isContextLost(), t: window.OPENER.tl.time() };
        })()`,
        awaitPromise: true,
        returnByValue: true
      });
      const info = evalRes?.result?.result?.value;
      if (!info || info.lost || Math.abs(info.blur || 0) > 1e-4) {
        throw new Error(`Thumbnail QA failed on ${opt.key}: ${JSON.stringify(info)}`);
      }
      await sleep(120);
      const snap = await send('Page.captureScreenshot', { format: 'png' });
      const buf = Buffer.from(snap.result.data, 'base64');
      const pubFile = path.join(PUBLISH_DIR, opt.publishName);
      safeWrite(pubFile, buf);
      safeWrite(path.join(VAULT_DIR, opt.vaultName), buf);
      safeWrite(path.join(OUT_DIR, opt.previewName), buf);
      publishImgs.push(pubFile);
      console.log('Generated thumbnail:', opt.publishName, info);
    }

    const pubSheet = path.join(PUBLISH_DIR, 'thumb_ep25_3_opsi_sheet.jpg');
    execFileSync('ffmpeg', [
      '-y', '-i', publishImgs[0], '-i', publishImgs[1], '-i', publishImgs[2],
      '-filter_complex', '[0:v]scale=540:960[v0];[1:v]scale=540:960[v1];[2:v]scale=540:960[v2];[v0][v1][v2]hstack=inputs=3[out]',
      '-map', '[out]', '-frames:v', '1', '-update', '1', '-q:v', '2', pubSheet
    ], { stdio: 'inherit', env: CHILD_ENV });
    fs.copyFileSync(pubSheet, path.join(OUT_DIR, 'thumb_ep25_3_opsi_sheet.jpg'));
    fs.copyFileSync(pubSheet, path.join(VAULT_DIR, 'ep25_thumb_3opsi_sheet.jpg'));
    console.log('DONE 3-option thumbnail sheet:', pubSheet);
    try { ws.close(); } catch {}
  } finally {
    try { chrome.kill(); } catch {}
    try { srv.close(); } catch {}
    await sleep(300);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  }
})();
