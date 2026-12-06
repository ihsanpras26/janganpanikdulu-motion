import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep18');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP18');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep18');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9238;
const SRV_PORT = 8728;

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
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.glb': 'model/gltf-binary'
};

function startServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep18.html' : urlPath;
      const fp = path.join(ROOT, rel);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); return res.end('Not found');
      }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream' });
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
  font-family: 'Sora', 'Plus Jakarta Sans', system-ui, sans-serif;
}
.th-scrim-top {
  position: absolute; top: 0; left: 0; right: 0; height: 760px;
  background: linear-gradient(180deg, rgba(8,11,18,0.94) 0%, rgba(8,11,18,0.72) 56%, rgba(8,11,18,0) 100%);
}
.th-scrim-bot {
  position: absolute; bottom: 0; left: 0; right: 0; height: 520px;
  background: linear-gradient(0deg, rgba(8,11,18,0.92) 0%, rgba(8,11,18,0.48) 55%, rgba(8,11,18,0) 100%);
}
.th-head {
  position: absolute; top: 175px; left: 56px; right: 56px;
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 16px;
}
.th-kicker {
  display: inline-flex; align-items: center; gap: 10px;
  padding: 11px 24px; border-radius: 999px;
  font: 700 22px/1 'JetBrains Mono', monospace; letter-spacing: 0.14em; text-transform: uppercase;
  color: #F5F7FC;
  background: rgba(16,20,28,0.90);
  border: 1.5px solid rgba(245,166,35,0.58);
  box-shadow: 0 12px 28px rgba(0,0,0,0.55);
}
.th-kicker i { width: 9px; height: 9px; border-radius: 50%; background: #F5A623; box-shadow: 0 0 10px #F5A623; }
.th-kicker.hot { border-color: rgba(240,100,73,0.65); }
.th-kicker.hot i { background: #F06449; box-shadow: 0 0 10px #F06449; }
.th-kicker.ok { border-color: rgba(52,211,153,0.6); }
.th-kicker.ok i { background: #34D399; box-shadow: 0 0 10px #34D399; }

.th-title {
  margin: 0; font-family: 'Sora', sans-serif; font-weight: 800; font-size: 78px;
  line-height: 1.04; letter-spacing: -0.036em;
  background: linear-gradient(180deg, #FFFFFF 22%, #E8EDF5 64%, #AEB7C7 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 12px 28px rgba(0,0,0,0.75));
}
.th-title em.amber {
  font-style: normal;
  background: linear-gradient(180deg, #FFE4AD 12%, #F5A623 58%, #EF5F18 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.th-title em.hot {
  font-style: normal;
  background: linear-gradient(180deg, #FFC4B8 12%, #F06449 58%, #C43B22 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.th-title em.ok {
  font-style: normal;
  background: linear-gradient(180deg, #B8F7DC 12%, #34D399 58%, #0E9F6E 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.th-sub {
  font: 600 29px/1.28 'Plus Jakarta Sans', sans-serif; color: #D4DCE8;
  text-shadow: 0 6px 18px rgba(0,0,0,0.8); max-width: 880px;
}

.th-bot-card {
  position: absolute; left: 60px; right: 60px; bottom: 245px;
  padding: 20px 26px; border-radius: 22px;
  background: linear-gradient(180deg, rgba(28,32,42,0.92) 0%, rgba(12,15,21,0.96) 100%);
  border: 1px solid rgba(255,255,255,0.18);
  box-shadow: 0 22px 48px rgba(0,0,0,0.72), inset 0 1px 0 rgba(255,255,255,0.12);
  display: flex; align-items: center; justify-content: space-between; gap: 18px;
}
.th-bot-k { font: 600 18px/1 'JetBrains Mono', monospace; letter-spacing: 0.14em; color: #8B93A5; text-transform: uppercase; margin-bottom: 8px; }
.th-bot-v { font: 700 30px/1.15 'Sora', sans-serif; color: #F5F7FC; letter-spacing: -0.02em; }
.th-bot-tag {
  padding: 12px 20px; border-radius: 14px; white-space: nowrap;
  font: 700 22px/1 'JetBrains Mono', monospace;
  background: rgba(245,166,35,0.16); border: 1px solid rgba(245,166,35,0.5); color: #F5A623;
}
.th-bot-tag.hot { background: rgba(240,100,73,0.18); border-color: rgba(240,100,73,0.55); color: #FF8770; }
.th-bot-tag.ok { background: rgba(52,211,153,0.16); border-color: rgba(52,211,153,0.5); color: #34D399; }
`;

const OPTIONS = [
  {
    key: 'opsi1',
    publishName: '04_Thumbnail_Opsi_1_Oplos_SPBU_Pertalite_Pertamax.png',
    vaultName: 'ep18_thumb_opsi1.png',
    previewName: 'thumb_opsi1.png',
    t: 1.80,
    kicker: 'EDUKASI BBM MOTOR MATIC',
    kickerClass: '',
    line1: 'OPLOS PERTALITE',
    line2: '<em class="amber">&amp; PERTAMAX?</em>',
    sub: 'Darurat sekali-kali aman, tapi rutin dioplos justru merugikan mesin',
    botK: 'CAMPURAN 50 : 50 DI TANGKI',
    botV: 'Larut rata jadi sekitar RON 91',
    botTag: 'AMAN ATAU BAHAYA?',
    botTagClass: ''
  },
  {
    key: 'opsi2',
    publishName: '05_Thumbnail_Opsi_2_Kerak_Dan_Mesin_Ngelitik.png',
    vaultName: 'ep18_thumb_opsi2.png',
    previewName: 'thumb_opsi2.png',
    t: 40.40,
    glShiftY: 110,
    kicker: 'RISET BAHAN BAKAR ITB',
    kickerClass: 'hot',
    line1: 'BIKIN KERAK &amp;',
    line2: '<em class="hot">BUNYI NGELITIK!</em>',
    sub: 'Aditif detergen Pertamax jadi encer jika rutin dicampur Pertalite',
    botK: 'EFEK KE RUANG BAKAR',
    botV: 'Kerak menumpuk &amp; meledak sebelum busi',
    botTag: 'KNOCKING!',
    botTagClass: 'hot'
  },
  {
    key: 'opsi3',
    publishName: '06_Thumbnail_Opsi_3_Mitos_Terpisah_Dan_Kompresi.png',
    vaultName: 'ep18_thumb_opsi3.png',
    previewName: 'thumb_opsi3.png',
    t: 14.40,
    glShiftY: 95,
    kicker: 'CEK MITOS &amp; KOMPRESI MATIC',
    kickerClass: 'ok',
    line1: 'PISAH DI TANGKI',
    line2: '<em class="ok">ATAU LARUT RATA?</em>',
    sub: 'Plus patokan kompresi &amp; RON resmi BeAT, Scoopy, Vario, NMAX &amp; PCX',
    botK: 'PATOKAN KOMPRESI 10:1 – 12:1',
    botV: 'Konsisten minimal RON 92 sesuai spek',
    botTag: 'SIMPAN DATA',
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
    `http://127.0.0.1:${SRV_PORT}/ep18.html?capture=1`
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
      const cur = ++id; pending.set(cur, (m) => m.error ? reject(m.error) : resolve(m));
      ws.send(JSON.stringify({ id: cur, method, params }));
    });

    await send('Page.enable');
    await send('Runtime.enable');
    await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
    await sleep(600);

    for (let attempt = 0; attempt < 4; attempt++) {
      try {
        const res = await send('Runtime.evaluate', {
          expression: `(async()=>{
            const t0 = Date.now();
            while ((!window.EP18 || !window.__ep18Ready) && Date.now() - t0 < 20000) {
              await new Promise(r => setTimeout(r, 50));
            }
            await document.fonts.ready;
            await window.__ep18Ready;
            return Boolean(window.EP18);
          })()`,
          awaitPromise: true, returnByValue: true
        });
        if (res?.result?.result?.value) break;
      } catch (e) {
        if (attempt === 3) throw e;
        await sleep(500);
      }
    }

    await send('Runtime.evaluate', {
      expression: `(() => {
        const st = document.createElement('style'); st.textContent = ${JSON.stringify(THUMB_CSS)}; document.head.appendChild(st);
        const hud = document.getElementById('hud'); if (hud) hud.style.display = 'none';
        const pinSvg = document.getElementById('pin-svg'); if (pinSvg) pinSvg.style.display = 'none';
      })()`
    });

    fs.mkdirSync(OUT_DIR, { recursive: true });
    fs.mkdirSync(VAULT_DIR, { recursive: true });
    fs.mkdirSync(PUBLISH_DIR, { recursive: true });

    const publishImgs = [];
    for (const opt of OPTIONS) {
      await send('Runtime.evaluate', {
        expression: `(() => {
          window.EP18.seek(${opt.t});
          const gl = document.getElementById('gl');
          if (gl) gl.style.transform = ${opt.glShiftY ? `'translateY(${opt.glShiftY}px)'` : `'none'`};
          const stage = document.getElementById('stage') || document.body;
          let ov = document.getElementById('th-overlay');
          if (!ov) { ov = document.createElement('div'); ov.id = 'th-overlay'; stage.appendChild(ov); }
          ov.innerHTML = \`
            <div class="th-scrim-top"></div>
            <div class="th-scrim-bot"></div>
            <div class="th-head">
              <div class="th-kicker ${opt.kickerClass}"><i></i>${opt.kicker}</div>
              <h1 class="th-title">${opt.line1}<br>${opt.line2}</h1>
              <div class="th-sub">${opt.sub}</div>
            </div>
            <div class="th-bot-card">
              <div>
                <div class="th-bot-k">${opt.botK}</div>
                <div class="th-bot-v">${opt.botV}</div>
              </div>
              <div class="th-bot-tag ${opt.botTagClass}">${opt.botTag}</div>
            </div>
          \`;
          return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
        })()`,
        awaitPromise: true
      });
      await sleep(100);
      const snap = await send('Page.captureScreenshot', { format: 'png' });
      const buf = Buffer.from(snap.result.data, 'base64');
      const pubFile = path.join(PUBLISH_DIR, opt.publishName);
      safeWrite(pubFile, buf);
      safeWrite(path.join(VAULT_DIR, opt.vaultName), buf);
      safeWrite(path.join(OUT_DIR, opt.previewName), buf);
      publishImgs.push(pubFile);
      console.log('Generated thumbnail:', opt.publishName);
    }

    const pubSheet = path.join(PUBLISH_DIR, 'thumb_ep18_3_opsi_sheet.jpg');
    execFileSync('ffmpeg', [
      '-y', '-i', publishImgs[0], '-i', publishImgs[1], '-i', publishImgs[2],
      '-filter_complex', '[0:v]scale=540:960[v0];[1:v]scale=540:960[v1];[2:v]scale=540:960[v2];[v0][v1][v2]hstack=inputs=3[out]',
      '-map', '[out]', '-q:v', '2', pubSheet
    ], { stdio: 'inherit', env: CHILD_ENV });
    fs.copyFileSync(pubSheet, path.join(OUT_DIR, 'thumb_ep18_3_opsi_sheet.jpg'));
    fs.copyFileSync(pubSheet, path.join(VAULT_DIR, 'ep18_thumb_3opsi_sheet.jpg'));
    console.log('DONE 3-option thumbnail sheet:', pubSheet);
    try { ws.close(); } catch {}
  } finally {
    try { chrome.kill(); } catch {}
    try { srv.close(); } catch {}
    await sleep(300);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  }
})();
