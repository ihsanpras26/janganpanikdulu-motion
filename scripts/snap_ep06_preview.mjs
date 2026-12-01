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

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep06');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9249;
const SRV_PORT = 8779;
const USER_DATA = path.join(RENDER_TMP, 'chrome_prev6');

const SHOTS = [
  // Part 1: 10 Scene Pertama (Hook, Flash X-Ray Paru, Skenario, Reaksi Cl2, Senjata Kimia, 2.5x Berat, Cutaway Wajah, Asam HCl, Cairan Paru)
  { t: 0.25,  out: 'ep06_s01_hook.png',          label: 'S01 Hook (Frame 0)' },
  { t: 6.10,  out: 'ep06_s02_xray_tease.png',    label: 'S02 Flash X-Ray Paru' },
  { t: 11.65, out: 'ep06_s03_crouch_pour.png',   label: 'S03 Jongkok & Tuang' },
  { t: 16.80, out: 'ep06_s04_bottles_macro.png', label: 'S04 NaOCl + HCl' },
  { t: 20.15, out: 'ep06_s05a_cl2_react.png',    label: 'S05A Gas Klorin Cl2' },
  { t: 22.45, out: 'ep06_s05b_chem_weapon.png',  label: 'S05B Senjata Kimia' },
  { t: 26.05, out: 'ep06_s06_density_25x.png',   label: 'S06 2.5x Lebih Berat' },
  { t: 31.10, out: 'ep06_s07_face_height.png',   label: 'S07 Setinggi Wajah' },
  { t: 36.60, out: 'ep06_s08_hcl_lung.png',      label: 'S08 Cl2 -> HCl Paru' },
  { t: 42.30, out: 'ep06_s09_lung_fluid.png',    label: 'S09 Paru Terisi Cairan' },

  // Part 2: 10 Scene Berikutnya (Hero Reset, 3 Langkah Penyelamatan, IGD Delayed Onset, Split Payoff, CTA, Sign-Off, Outro)
  { t: 45.20, out: 'ep06_s10_hero_reset.png',    label: 'S10 3 Langkah' },
  { t: 47.95, out: 'ep06_s11a_no_rinse.png',     label: 'S11A Jangan Disiram' },
  { t: 50.65, out: 'ep06_s11b_evacuate.png',     label: 'S11B Tahan Napas Keluar' },
  { t: 55.45, out: 'ep06_s12_open_door.png',     label: 'S12 Buka Pintu & Stop' },
  { t: 59.10, out: 'ep06_s13_rinse_15m.png',     label: 'S13 Bilas 15 Menit' },
  { t: 63.80, out: 'ep06_s14_igd_delay.png',     label: 'S14 IGD Delayed Onset' },
  { t: 68.70, out: 'ep06_s15_split_payoff.png',  label: 'S15 Aman vs Campur' },
  { t: 72.10, out: 'ep06_s16_cta_comment.png',   label: 'S16 CTA Komen' },
  { t: 75.15, out: 'ep06_s17_signoff.png',       label: 'S17 Sign-Off' },
  { t: 79.25, out: 'ep06_s18_outro.png',         label: 'S18 Outro CTA' }
];

let chromeBin = 'google-chrome';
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
    `http://127.0.0.1:${SRV_PORT}/ep06.html?clean=1`
  ];
  if (process.platform === 'linux') chromeArgs.splice(6, 0, '--enable-unsafe-swiftshader');

  const chrome = spawn(chromeBin, chromeArgs, { stdio: 'ignore', env: CHILD_ENV });
  let targets = null;
  for (let i = 0; i < 40; i++) {
    try {
      targets = await getJson(`http://127.0.0.1:${PORT}/json`);
      if (targets && targets.some(t => t.type === 'page')) break;
    } catch {}
    await sleep(250);
  }
  if (!targets || !targets.some(t => t.type === 'page')) throw new Error('Chrome DevTools target not found');

  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));

  let id = 0;
  const pending = new Map();
  const pageErrors = [];
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') {
      pageErrors.push(JSON.stringify(m.params));
    }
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
      console.log('OPENER ready at iter', i);
      break;
    }
    await sleep(200);
  }
  if (!ready) {
    console.error('Page errors:', pageErrors);
    throw new Error('window.OPENER.ready timed out');
  }

  fs.mkdirSync(PREV_DIR, { recursive: true });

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
    fs.writeFileSync(path.join(PREV_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, evRes?.result?.result?.value);
  }

  if (pageErrors.length) console.warn('Runtime errors detected:', pageErrors);

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(PREV_DIR, s.out));

  // Part 1: S01-S09 (10 tiles: 5 cols x 2 rows, 432x768 per tile -> 2160x1536)
  const sheetPart1 = path.join(PREV_DIR, 'ep06_preview_part1_s01_s09.jpg');
  stitchSheet(allFiles.slice(0, 10), 5, 432, 768, sheetPart1);
  console.log('Stitched Part 1:', sheetPart1);

  // Part 2: S10-S18 (10 tiles: 5 cols x 2 rows, 432x768 per tile -> 2160x1536)
  const sheetPart2 = path.join(PREV_DIR, 'ep06_preview_part2_s10_s18.jpg');
  stitchSheet(allFiles.slice(10, 20), 5, 432, 768, sheetPart2);
  console.log('Stitched Part 2:', sheetPart2);

  // Full 20-Scene Sheet (5 cols x 4 rows, 360x640 per tile -> 1800x2560)
  const sheetFull = path.join(PREV_DIR, 'ep06_preview_20scenes_sheet.jpg');
  stitchSheet(allFiles, 5, 360, 640, sheetFull);
  console.log('Stitched 20-scene sheet:', sheetFull);

  process.exit(0);
})();
