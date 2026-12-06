import { spawn, execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import http from 'http';
import os from 'os';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep07');

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep07');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9249;
const SRV_PORT = 8779;
const USER_DATA = path.join(RENDER_TMP, 'chrome_prev7');

const SHOTS = [
  { t: 1.40,  out: 'ep07_s01_hook.png',          label: 'S01 Hook (Frame 0)' },
  { t: 5.80,  out: 'ep07_s02_xray_tease.png',    label: 'S02 X-Ray Tenggorokan' },
  { t: 11.40, out: 'ep07_s03_refleks_salah.png', label: 'S03 Refleks Mendongak' },
  { t: 16.50, out: 'ep07_s04_sekat_90pct.png',   label: 'S04 80-90% Sekat Depan' },
  { t: 21.60, out: 'ep07_s05_macro_kapiler.png', label: 'S05 Macro Kapiler' },
  { t: 26.20, out: 'ep07_s06_aliran_balik.png',  label: 'S06 Gravitasi Balik' },
  { t: 30.90, out: 'ep07_s07_lambung.png',       label: 'S07 Lambung & Tersedak' },
  { t: 34.90, out: 'ep07_s08_hero_reset.png',    label: 'S08 3 Langkah' },
  { t: 38.80, out: 'ep07_s09_condong_depan.png', label: 'S09 Condong Depan' },

  { t: 43.20, out: 'ep07_s10_pencet_cuping.png', label: 'S10 Pencet Cuping' },
  { t: 46.80, out: 'ep07_s11_timer_15m.png',     label: 'S11 Tekan 10-15 Menit' },
  { t: 50.30, out: 'ep07_s12_bekuan_pecah.png',  label: 'S12 Bekuan Pecah' },
  { t: 54.60, out: 'ep07_s13_igd_30m.png',       label: 'S13 >30 Menit ke IGD' },
  { t: 59.30, out: 'ep07_s14_split_compare.png', label: 'S14 Split Comparison' },
  { t: 63.30, out: 'ep07_s15_cta_komen.png',     label: 'S15 CTA Komen' },
  { t: 66.30, out: 'ep07_s16_signoff.png',       label: 'S16 Sign-Off' },
  { t: 70.85, out: 'ep07_s17_outro.png',         label: 'S17 Outro CTA' }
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
      const rel = urlPath === '/' ? '/ep07.html' : urlPath;
      const fp = path.join(ROOT, rel);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404);
        res.end('Not found');
        return;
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

function stitchSheet(inputs, cols, tileW, tileH, outFile) {
  const layoutParts = [];
  for (let i = 0; i < inputs.length; i++) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    layoutParts.push(`${col * tileW}_${row * tileH}`);
  }
  const filter = inputs.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}[v${i}]`).join(';') + ';' +
    inputs.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${inputs.length}:layout=${layoutParts.join('|')}:fill=0x0F141A[out]`;
  execSync(`ffmpeg -y ${inputs.map(f => `-i "${f}"`).join(' ')} -filter_complex "${filter}" -map "[out]" -q:v 2 "${outFile}"`, { stdio: 'inherit' });
}

(async () => {
  const srv = await ensureLocalServer(SRV_PORT);
  const chromeArgs = [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA}`,
    '--headless=new',
    '--no-sandbox',
    '--disable-gpu-sandbox',
    '--disable-setuid-sandbox',
    '--disable-dev-shm-usage',
    '--ignore-gpu-blocklist',
    '--enable-gpu-rasterization',
    '--ignore-certificate-errors',
    '--proxy-bypass-list=<-loopback>',
    '--window-size=1080,1920',
    '--force-device-scale-factor=1',
    '--hide-scrollbars',
    '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep07.html?clean=1`
  ];

  const chrome = spawn(chromeBin, chromeArgs, { stdio: 'ignore', env: CHILD_ENV });
  let targets = null;
  for (let i = 0; i < 35; i++) {
    try {
      targets = await getJson(`http://127.0.0.1:${PORT}/json`);
      if (targets && targets.length) break;
    } catch {}
    await sleep(250);
  }
  if (!targets || !targets.length) throw new Error('Chrome DevTools target not found');

  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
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
      console.log('OPENER ready at iter', i);
      break;
    }
    await sleep(200);
  }
  if (!ready) throw new Error('window.OPENER.ready timed out');

  fs.mkdirSync(OUT_DIR, { recursive: true });

  for (const s of SHOTS) {
    const evRes = await send('Runtime.evaluate', {
      expression: `(async () => {
        document.body.classList.remove('cap-opt-1','cap-opt-2','cap-opt-3');
        document.body.classList.add('cap-opt-1');
        await window.OPENER.seek(${s.t});
        const gl = window.OPENER.renderer.getContext();
        const px = new Uint8Array(4);
        gl.readPixels(540, 960, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        return { t: window.OPENER.tl.time(), px: Array.from(px) };
      })()`,
      awaitPromise: true,
      returnByValue: true
    });
    await sleep(30);
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, evRes?.result?.result?.value);
  }

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));

  const sheetPart1 = path.join(OUT_DIR, 'ep07_preview_part1_s01_s09.jpg');
  stitchSheet(allFiles.slice(0, 9), 3, 540, 960, sheetPart1);
  console.log('Stitched Part 1:', sheetPart1);

  const sheetPart2 = path.join(OUT_DIR, 'ep07_preview_part2_s10_s17.jpg');
  stitchSheet(allFiles.slice(9, 17), 4, 540, 960, sheetPart2);
  console.log('Stitched Part 2:', sheetPart2);

  const sheetFull = path.join(OUT_DIR, 'ep07_preview_17scenes_sheet.jpg');
  stitchSheet(allFiles, 6, 360, 640, sheetFull);
  console.log('Stitched 17-scene sheet:', sheetFull);

  process.exit(0);
})();
