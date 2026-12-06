import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep11');
const VAULT_DIR = path.join(ROOT, 'vault', 'assets');
const PUBLISH_DIR = path.join(ROOT, 'Publish_Kit_EP11');

const RENDER_TMP = path.join(ROOT, '.render_tmp_thumb_ep11');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9223;
const SRV_PORT = 8713;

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
      const rel = urlPath === '/' ? '/ep11.html' : urlPath;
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

function runFfmpegConcatSheet(images, outSheet) {
  execFileSync('ffmpeg', [
    '-y',
    '-i', images[0],
    '-i', images[1],
    '-i', images[2],
    '-filter_complex', '[0:v]scale=540:960[v0];[1:v]scale=540:960[v1];[2:v]scale=540:960[v2];[v0][v1][v2]hstack=inputs=3[out]',
    '-map', '[out]',
    '-q:v', '2',
    outSheet
  ], { stdio: 'inherit', env: CHILD_ENV });
}

const THUMB_CSS = `
#th-overlay {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 99999;
  font-family: 'Space Grotesk', 'Plus Jakarta Sans', system-ui, sans-serif;
}
.th-scrim-top {
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 680px;
  background: linear-gradient(180deg, rgba(14,17,34,0.92) 0%, rgba(14,17,34,0.68) 54%, rgba(14,17,34,0) 100%);
}
.th-header-wrap {
  position: absolute;
  top: 148px;
  left: 60px;
  right: 60px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 14px;
}
.th-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 10px 26px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 25px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #FFFFFF;
  background: #EF5F18;
  box-shadow: 0 12px 32px rgba(239,95,24,0.45), 0 0 0 3px rgba(255,255,255,0.22);
}
.th-eyebrow.emerald {
  background: #0F9D68;
  box-shadow: 0 12px 32px rgba(16,185,129,0.42), 0 0 0 3px rgba(255,255,255,0.25);
}
.th-title {
  margin: 0;
  font-size: 88px;
  line-height: 0.98;
  font-weight: 800;
  letter-spacing: -0.025em;
  color: #FFFFFF;
  text-shadow: 0 10px 28px rgba(0,0,0,0.65), 0 3px 0 rgba(14,17,34,0.9);
}
.th-title .accent-orange { color: #FF7E3B; }
.th-title .accent-green { color: #4ADE80; }
.th-sub {
  margin: 4px 0 0;
  font-size: 36px;
  line-height: 1.2;
  font-weight: 700;
  color: #F1F5F9;
  text-shadow: 0 6px 18px rgba(0,0,0,0.7);
}
.th-float-pill {
  position: absolute;
  transform: translate(-50%, -50%);
  padding: 13px 26px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 26px;
  font-weight: 800;
  letter-spacing: 0.05em;
  color: #FFFFFF;
  background: rgba(20, 25, 54, 0.94);
  border: 3px solid #EF5F18;
  box-shadow: 0 14px 36px rgba(0,0,0,0.55);
  white-space: nowrap;
}
.th-float-pill.emerald {
  background: rgba(15, 34, 46, 0.94);
  border-color: #34D399;
}
.th-brand-chip {
  position: absolute;
  bottom: 132px;
  left: 50%;
  transform: translateX(-50%);
  padding: 10px 24px;
  border-radius: 999px;
  background: rgba(255,255,255,0.95);
  color: #261A66;
  font-size: 26px;
  font-weight: 800;
  letter-spacing: 0.02em;
  box-shadow: 0 10px 28px rgba(0,0,0,0.35);
}
#th-svg {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
}
`;

const OPTIONS = [
  {
    key: 'opsi1',
    publishName: '04_Thumbnail_Opsi_1_Tersedak_Jangan_Minum.png',
    vaultName: 'ep11_thumb_opsi1.png',
    previewName: 'thumb_opsi1.png',
    t: 11.8,
    eyebrow: 'DARURAT MAKAN',
    eyebrowClass: '',
    line1: 'TEMAN TERSEDAK?',
    line2: '<span class="accent-orange">JANGAN MINUM!</span>',
    sub: 'Air justru menyumbat jalan napas',
    pillText: 'TAHAN ES TEH!',
    pillClass: '',
    pillPos: [760, 1520],
    arrowStart: [720, 1465],
    arrowColor: '#EF5F18',
    targetExpr: `(() => {
      const O = window.OPENER;
      const THREE = O.THREE;
      O.S.az = 8; O.S.el = 13; O.S.dist = 6.75;
      O.S.tx = 0.04; O.S.ty = 1.28; O.S.tz = 0.04;
      O.S.blur = 0;
      O.render(11.8);
      const v = new THREE.Vector3();
      O.esTehGroup.getWorldPosition(v);
      v.y += 0.14;
      return v;
    })()`
  },
  {
    key: 'opsi2',
    publishName: '05_Thumbnail_Opsi_2_Masuk_Saluran_Napas.png',
    vaultName: 'ep11_thumb_opsi2.png',
    previewName: 'thumb_opsi2.png',
    t: 17.25,
    eyebrow: 'FAKTA SALURAN NAPAS',
    eyebrowClass: '',
    line1: 'AIR TAK DORONG',
    line2: '<span class="accent-orange">BAKSO TURUN!</span>',
    sub: 'Tersangkut di jalur napas',
    pillText: 'SALURAN NAPAS',
    pillClass: '',
    pillPos: [250, 880],
    arrowStart: [310, 925],
    arrowColor: '#EF5F18',
    targetExpr: `(() => {
      const O = window.OPENER;
      const THREE = O.THREE;
      O.S.az = 58; O.S.el = 8; O.S.dist = 5.45;
      O.S.tx = 0.48; O.S.ty = 1.46; O.S.tz = -0.18;
      O.S.blur = 0;
      O.render(17.25);
      const v = new THREE.Vector3();
      O.DITO.anatBakso.getWorldPosition(v);
      return v;
    })()`
  },
  {
    key: 'opsi3',
    publishName: '06_Thumbnail_Opsi_3_Cara_5_Tepukan_5_Heimlich.png',
    vaultName: 'ep11_thumb_opsi3.png',
    previewName: 'thumb_opsi3.png',
    t: 39.54,
    eyebrow: 'PROTOKOL RESMI 5-5',
    eyebrowClass: 'emerald',
    line1: 'CARA SELAMATKAN',
    line2: '<span class="accent-green">ORANG TERSEDAK</span>',
    sub: '5 tepukan punggung + 5 hentakan',
    pillText: 'ATAS PUSAR',
    pillClass: 'emerald',
    pillPos: [780, 1460],
    arrowStart: [725, 1410],
    arrowColor: '#34D399',
    targetExpr: `(() => {
      const O = window.OPENER;
      const THREE = O.THREE;
      O.S.az = 44; O.S.el = 11; O.S.dist = 8.40;
      O.S.tx = 0.16; O.S.ty = 1.50; O.S.tz = 1.44;
      O.S.blur = 0;
      O.render(39.54);
      const v = new THREE.Vector3(0, 0.28, 0.27).applyMatrix4(O.DITO.bodyPivot.matrixWorld);
      return v;
    })()`
  }
];

(async () => {
  const srv = await startServer(SRV_PORT);
  const useSwift = process.argv.includes('--swiftshader');
  const glArgs = useSwift
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    : ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle'];

  const chrome = spawn(chromeBin, [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA}`,
    '--headless=new',
    '--no-sandbox',
    '--disable-gpu-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    ...glArgs,
    '--ignore-certificate-errors',
    '--proxy-bypass-list=<-loopback>',
    '--window-size=1080,1920',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep11.html?clean=1`
  ], { stdio: 'ignore', env: CHILD_ENV });

  try {
    const wsUrl = await waitForCDP(PORT);
    const ws = new WebSocket(wsUrl);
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
    await send('Runtime.enable');
    await send('Page.bringToFront');
    await send('Emulation.setDeviceMetricsOverride', {
      width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false
    });

    let ready = false;
    for (let i = 0; i < 60; i++) {
      const r = await send('Runtime.evaluate', {
        expression: 'Boolean(window.OPENER && window.OPENER.ready)',
        returnByValue: true
      });
      if (r?.result?.result?.value) {
        ready = true;
        break;
      }
      await sleep(200);
    }
    if (!ready) throw new Error('window.OPENER.ready timed out');

    await send('Runtime.evaluate', {
      expression: `(() => {
        const st = document.createElement('style');
        st.textContent = ${JSON.stringify(THUMB_CSS)};
        document.head.appendChild(st);
        const hideIds = ['hud', 'outro-wipe', 'outro-ui', 'safe-guides'];
        for (const hid of hideIds) {
          const el = document.getElementById(hid);
          if (el) el.style.display = 'none';
        }
      })()`
    });

    fs.mkdirSync(OUT_DIR, { recursive: true });
    fs.mkdirSync(VAULT_DIR, { recursive: true });
    fs.mkdirSync(PUBLISH_DIR, { recursive: true });

    const publishImgs = [];
    for (const opt of OPTIONS) {
      const evThumb = await send('Runtime.evaluate', {
        expression: `(async () => {
          const O = window.OPENER;
          document.body.classList.remove('show-safe');
          await O.seek(${opt.t});
          const v = (${opt.targetExpr});
          const proj = v.clone().project(O.camera);
          const tx = Math.max(120, Math.min(960, (proj.x * 0.5 + 0.5) * 1080));
          const ty = Math.max(760, Math.min(1650, (-proj.y * 0.5 + 0.5) * 1920));
          const sx = ${opt.arrowStart[0]};
          const sy = ${opt.arrowStart[1]};
          const cx = sx + (tx - sx) * 0.60 - 75;
          const cy = (sy + ty) * 0.5;
          const stage = document.getElementById('stage') || document.body;
          let ov = document.getElementById('th-overlay');
          if (!ov) {
            ov = document.createElement('div');
            ov.id = 'th-overlay';
            stage.appendChild(ov);
          }
          ov.innerHTML = \`
            <div class="th-scrim-top"></div>
            <div class="th-header-wrap">
              <div class="th-eyebrow ${opt.eyebrowClass}">${opt.eyebrow}</div>
              <h1 class="th-title">${opt.line1}<br>${opt.line2}</h1>
              <div class="th-sub">${opt.sub}</div>
            </div>
            <svg id="th-svg" viewBox="0 0 1080 1920" fill="none">
              <defs>
                <marker id="th-ah-${opt.key}" markerWidth="14" markerHeight="14" refX="10" refY="7" orient="auto">
                  <path d="M1,1 L12,7 L1,13 L4,7 Z" fill="${opt.arrowColor}" stroke="#0E1122" stroke-width="1.4"/>
                </marker>
                <filter id="th-sh-${opt.key}" x="-20%" y="-20%" width="140%" height="140%">
                  <feDropShadow dx="0" dy="8" stdDeviation="8" flood-color="#000000" flood-opacity="0.55"/>
                </filter>
              </defs>
              <path d="M \${sx} \${sy} Q \${cx} \${cy} \${tx} \${ty}"
                stroke="#0E1122" stroke-width="16" stroke-linecap="round" fill="none" opacity="0.65"/>
              <path d="M \${sx} \${sy} Q \${cx} \${cy} \${tx} \${ty}"
                stroke="${opt.arrowColor}" stroke-width="10" stroke-linecap="round" fill="none"
                marker-end="url(#th-ah-${opt.key})" filter="url(#th-sh-${opt.key})"/>
            </svg>
            <div class="th-float-pill ${opt.pillClass}" style="left:${opt.pillPos[0]}px;top:${opt.pillPos[1]}px;">${opt.pillText}</div>
            <div class="th-brand-chip">@janganpanikdulu</div>
          \`;
          return { tx: Math.round(tx), ty: Math.round(ty), blur: O.S.blur };
        })()`,
        awaitPromise: true,
        returnByValue: true
      });
      if (evThumb?.result?.exceptionDetails) {
        throw new Error(`Thumbnail ${opt.key} eval error: ${JSON.stringify(evThumb.result.exceptionDetails)}`);
      }
      await sleep(80);
      const snap = await send('Page.captureScreenshot', { format: 'png' });
      const buf = Buffer.from(snap.result.data, 'base64');
      const pubFile = path.join(PUBLISH_DIR, opt.publishName);
      safeWrite(pubFile, buf);
      safeWrite(path.join(VAULT_DIR, opt.vaultName), buf);
      safeWrite(path.join(OUT_DIR, opt.previewName), buf);
      publishImgs.push(pubFile);
      console.log('Generated thumbnail:', opt.publishName);
    }

    const pubSheet = path.join(PUBLISH_DIR, 'thumb_ep11_3_opsi_sheet.jpg');
    const prevSheet = path.join(OUT_DIR, 'thumb_ep11_3_opsi_sheet.jpg');
    const vaultSheet = path.join(VAULT_DIR, 'ep11_thumb_3opsi_sheet.jpg');
    runFfmpegConcatSheet(publishImgs.slice(0, 3), pubSheet);
    fs.copyFileSync(pubSheet, prevSheet);
    fs.copyFileSync(pubSheet, vaultSheet);
    console.log('Stitched 3-option thumbnail sheet:', pubSheet);

    try { ws.close(); } catch {}
  } finally {
    try { chrome.kill(); } catch {}
    try { srv.close(); } catch {}
    await sleep(300);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  }
})();
