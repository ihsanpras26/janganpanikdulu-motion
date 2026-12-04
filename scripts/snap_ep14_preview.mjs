import { spawn, execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import http from 'http';
import os from 'os';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const PREV_DIR = path.join(ROOT, 'previews_ep14');

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep14');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9254;
const SRV_PORT = 8784;
const USER_DATA = path.join(RENDER_TMP, 'chrome_prev14');

const SHOTS = [
  { t: 1.50,  out: 'ep14_s01_hook.png',          label: 'S01 Hook Vario' },
  { t: 4.15,  out: 'ep14_s02_stopwatch.png',     label: 'S02 10:00 Exhaust' },
  { t: 6.10,  out: 'ep14_s03_cross_x.png',       label: 'S03 Dua-duanya Keliru' },
  { t: 8.80,  out: 'ep14_s04_dive_engine.png',   label: 'S04 Dive Engine' },
  { t: 12.60, out: 'ep14_s05_oil_gravity.png',   label: 'S05 Oli Turun' },
  { t: 16.00, out: 'ep14_s06_cold_sump.png',     label: 'S06 Oli Kental' },
  { t: 18.10, out: 'ep14_s07_starter.png',       label: 'S07 Starter Ditekan' },
  { t: 21.50, out: 'ep14_s08_oil_pump.png',      label: 'S08 Pompa Oli Naik' },
  { t: 24.90, out: 'ep14_s09_rev_redline.png',   label: 'S09 Geber 8500 RPM' },
  { t: 29.20, out: 'ep14_s10_dry_friction.png',  label: 'S10 Gesekan Kering' },
  { t: 33.40, out: 'ep14_s11_10min_wrong.png',   label: 'S11 10 Menit Salah' },
  { t: 38.00, out: 'ep14_s12_ecu_injector.png',  label: 'S12 ECU & Injektor' },
  { t: 41.55, out: 'ep14_s13a_fuel_drain.png',   label: 'S13A Bensin Boros' },
  { t: 43.40, out: 'ep14_s13b_uneven_heat.png',  label: 'S13B Panas Tak Merata' },
  { t: 49.00, out: 'ep14_s14_step1_idle.png',    label: 'S14 Langkah 1' },
  { t: 53.50, out: 'ep14_s15_step2_oilfull.png', label: 'S15 Langkah 2' },
  { t: 57.20, out: 'ep14_s16_step3_ride.png',    label: 'S16 Langkah 3' },
  { t: 66.50, out: 'ep14_s17_signoff.png',       label: 'S17 Sign-Off' },
  { t: 70.50, out: 'ep14_s18_outro.png',         label: 'S18 Outro CTA' }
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
  '.json': 'application/json; charset=utf-8',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf'
};

function ensureLocalServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep14.html' : urlPath;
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
    inputs.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${inputs.length}:layout=${layoutParts.join('|')}:fill=0x090B1F[out]`;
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
    `http://127.0.0.1:${SRV_PORT}/ep14.html?clean=1`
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
  for (let i = 0; i < 100; i++) {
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
    await send('Runtime.evaluate', {
      expression: `window.OPENER.seek(${s.t})`,
      awaitPromise: true,
      returnByValue: true
    });
    await sleep(40);
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(PREV_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out);
  }

  if (pageErrors.length) console.warn('Runtime errors detected:', pageErrors);

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(PREV_DIR, s.out));
  stitchSheet(allFiles.slice(0, 10), 5, 432, 768, path.join(PREV_DIR, 'ep14_preview_part1_s01_s10.jpg'));
  stitchSheet(allFiles.slice(10), 5, 432, 768, path.join(PREV_DIR, 'ep14_preview_part2_s11_s18.jpg'));
  console.log('Stitched EP14 preview contact sheets successfully!');
  process.exit(0);
})();
