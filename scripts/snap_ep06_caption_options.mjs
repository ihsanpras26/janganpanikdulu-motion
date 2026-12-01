import { spawn, execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import http from 'http';
import os from 'os';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const PREV_DIR = path.join(ROOT, 'previews_ep06');
const ARTIFACT_DIR = 'C:/Users/krgun/.gemini/antigravity/brain/3678eeba-eba4-4d49-ada1-cda24ba26f4e';

const RENDER_TMP = path.join(ROOT, '.render_tmp_cap_ep06');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9252;
const SRV_PORT = 8784;
const USER_DATA = path.join(RENDER_TMP, 'chrome_cap6');

const SCENES = [
  { t: 16.80, tag: 's04' }, // Dark pedestal + bright studio
  { t: 31.10, tag: 's07' }, // Yellow-green Cl2 cloud background
  { t: 59.10, tag: 's13' }  // Bright bathroom/corridor + step pill
];
const OPTS = [
  { id: 1, title: 'OPSI 1: Solid White (Brand Locked · 0% Blur)' },
  { id: 2, title: 'OPSI 2: Soft Milky Glass (Blur Ringan 10px · 88%)' },
  { id: 3, title: 'OPSI 3: Solid Deep Indigo (High-Contrast Dark)' }
];

let chromeBin = 'google-chrome';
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
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
  '.png': 'image/png',
  '.jpg': 'image/jpeg'
};

function ensureLocalServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep06.html' : urlPath;
      const fp = path.join(ROOT, rel);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); res.end('Not found'); return;
      }
      const ext = path.extname(fp).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.on('error', () => resolve(null));
    srv.listen(port, '127.0.0.1', () => resolve(srv));
  });
}

function getJson(url) {
  return new Promise((resolve, reject) => {
    http.get(url, res => {
      let d = '';
      res.on('data', c => d += c);
      res.on('end', () => { try { resolve(JSON.parse(d)); } catch (e) { reject(e); } });
    }).on('error', reject);
  });
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const srv = await ensureLocalServer(SRV_PORT);
  const chrome = spawn(chromeBin, [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA}`,
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox', '--disable-setuid-sandbox',
    '--disable-dev-shm-usage', '--ignore-gpu-blocklist', '--enable-gpu-rasterization',
    '--ignore-certificate-errors', '--proxy-bypass-list=<-loopback>',
    '--window-size=1080,1920', '--force-device-scale-factor=1', '--hide-scrollbars', '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep06.html?clean=1`
  ], { stdio: 'ignore', env: CHILD_ENV });

  let targets = null;
  for (let i = 0; i < 40; i++) {
    try {
      targets = await getJson(`http://127.0.0.1:${PORT}/json`);
      if (targets && targets.some(t => t.type === 'page')) break;
    } catch {}
    await sleep(250);
  }
  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));

  let id = 0;
  const pending = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  });
  const send = (method, params = {}) => new Promise(resolve => {
    const cur = ++id; pending.set(cur, resolve);
    ws.send(JSON.stringify({ id: cur, method, params }));
  });

  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });

  for (let i = 0; i < 60; i++) {
    const r = await send('Runtime.evaluate', { expression: 'Boolean(window.OPENER && window.OPENER.ready)', returnByValue: true });
    if (r?.result?.result?.value) break;
    await sleep(200);
  }

  fs.mkdirSync(PREV_DIR, { recursive: true });
  const files = [];

  for (const sc of SCENES) {
    for (const opt of OPTS) {
      await send('Runtime.evaluate', {
        expression: `(async () => {
          document.body.classList.remove('cap-opt-1','cap-opt-2','cap-opt-3');
          document.body.classList.add('cap-opt-${opt.id}');
          await window.OPENER.seek(${sc.t});
          let tag = document.getElementById('opt-banner');
          if (!tag) {
            tag = document.createElement('div');
            tag.id = 'opt-banner';
            tag.style.cssText = 'position:absolute;left:0;right:0;bottom:0;height:86px;background:#0F141A;color:#FFFFFF;font:800 32px "Plus Jakarta Sans",sans-serif;display:flex;align-items:center;justify-content:center;z-index:99;border-top:4px solid #EF5F18;';
            document.getElementById('stage').appendChild(tag);
          }
          tag.textContent = ${JSON.stringify(opt.title)};
          return true;
        })()`,
        awaitPromise: true, returnByValue: true
      });
      await sleep(30);
      const snap = await send('Page.captureScreenshot', { format: 'png' });
      const outFp = path.join(RENDER_TMP, `cap_${sc.tag}_opt${opt.id}.png`);
      fs.writeFileSync(outFp, Buffer.from(snap.result.data, 'base64'));
      files.push(outFp);
      console.log('Captured:', path.basename(outFp));
    }
  }

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(300);

  // Stitch 3x3 comparison sheet (3 columns = Opsi 1 | Opsi 2 | Opsi 3; 3 rows = S04, S07, S13)
  const tileW = 540, tileH = 960;
  const layoutParts = [];
  for (let i = 0; i < files.length; i++) {
    const col = i % 3;
    const row = Math.floor(i / 3);
    layoutParts.push(`${col * tileW}_${row * tileH}`);
  }
  const outSheet = path.join(PREV_DIR, 'ep06_caption_3_opsi_sheet.jpg');
  const filter = files.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}[v${i}]`).join(';') + ';' +
    files.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${files.length}:layout=${layoutParts.join('|')}:fill=0x0F141A[out]`;
  execSync(`ffmpeg -y ${files.map(f => `-i "${f}"`).join(' ')} -filter_complex "${filter}" -map "[out]" -q:v 2 "${outSheet}"`, { stdio: 'inherit' });
  fs.copyFileSync(outSheet, path.join(ARTIFACT_DIR, 'ep06_caption_3_opsi_sheet.jpg'));
  console.log('Stitched comparison sheet:', outSheet);

  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  process.exit(0);
})();
