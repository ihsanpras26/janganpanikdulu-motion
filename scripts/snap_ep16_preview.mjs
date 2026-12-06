import { spawn, execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep16');

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep16');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9216;
const SRV_PORT = 8716;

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

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function safeWrite(fp, buf) {
  fs.mkdirSync(path.dirname(fp), { recursive: true });
  try { fs.rmSync(fp, { force: true }); } catch {}
  fs.writeFileSync(fp, buf);
}
async function getJson(url) { return (await fetch(url)).json(); }

function ensureLocalServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep16.html' : urlPath;
      const fp = path.join(ROOT, rel);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); return res.end('Not found');
      }
      const ext = path.extname(fp).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(port, '127.0.0.1', () => resolve(srv));
  });
}

const SHOTS = [
  // Sheet 1 (S01 - S14)
  { out: 's01_arrive.png', t: 0.70 },
  { out: 's02_kick_stand.png', t: 2.35 },
  { out: 's03_cetek.png', t: 3.30 },
  { out: 's04_walk_away.png', t: 5.15 },
  { out: 's05_fuel_myth.png', t: 7.40 },
  { out: 's06_fuel_safe.png', t: 10.20 },
  { out: 's07_switch_macro.png', t: 13.10 },
  { out: 's08_ecu_chase.png', t: 17.50 },
  { out: 's09_spark_cut.png', t: 19.65 },
  { out: 's10_full_xray.png', t: 25.00 },
  { out: 's12_split_wire.png', t: 33.10 },
  { out: 's13_dash_batt.png', t: 37.80 },
  // Sheet 2 (S14 - S27)
  { out: 's14_spul_stop.png', t: 41.20 },
  { out: 's15_keyless_rf.png', t: 44.10 },
  { out: 's16_lupa_off.png', t: 46.60 },
  { out: 's16b_aki_low.png', t: 48.20 },
  { out: 's17_mud_splash.png', t: 51.20 },
  { out: 's18_rust_switch.png', t: 55.40 },
  { out: 's19_starter_fail.png', t: 58.20 },
  { out: 's19b_blocked.png', t: 59.80 },
  { out: 's21_step1_off.png', t: 65.10 },
  { out: 's23_step3_spray.png', t: 73.20 },
  { out: 's25_split_vs.png', t: 82.60 },
  { out: 's27_outro.png', t: 90.20 }
];

function stitchSheet(inputs, cols, tileW, tileH, outFile) {
  const layoutParts = [];
  for (let i = 0; i < inputs.length; i++) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    layoutParts.push(`${col * tileW}_${row * tileH}`);
  }
  const filter = inputs.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}[v${i}]`).join(';') + ';' +
    inputs.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${inputs.length}:layout=${layoutParts.join('|')}:fill=0x090C18[out]`;
  execSync(`ffmpeg -y ${inputs.map(f => `-i "${f}"`).join(' ')} -filter_complex "${filter}" -map "[out]" -q:v 2 "${outFile}"`, { stdio: 'inherit' });
}

(async () => {
  const srv = await ensureLocalServer(SRV_PORT);
  const useSwift = process.argv.includes('--swiftshader');
  const glArgs = useSwift
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    : ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle'];

  const chromeArgs = [
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${USER_DATA}`,
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
    '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    ...glArgs,
    '--ignore-certificate-errors', '--proxy-bypass-list=<-loopback>',
    '--window-size=1080,1920', '--force-device-scale-factor=1',
    '--hide-scrollbars', '--mute-audio',
    `http://127.0.0.1:${SRV_PORT}/ep16.html?clean=1`
  ];

  const chrome = spawn(chromeBin, chromeArgs, { stdio: 'ignore', env: CHILD_ENV });
  let targets = null;
  for (let i = 0; i < 40; i++) {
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
  let pageErrors = 0;
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') {
      pageErrors++;
      console.error('PAGE EXCEPTION:', JSON.stringify(m.params?.exceptionDetails?.text || m.params));
    }
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') {
      pageErrors++;
      console.error('CONSOLE ERROR:', (m.params.args || []).map(a => a.value ?? a.description ?? '').join(' '));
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
  await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });

  let ready = false;
  for (let i = 0; i < 100; i++) {
    const r = await send('Runtime.evaluate', { expression: 'Boolean(window.OPENER && window.OPENER.ready)', returnByValue: true });
    if (r?.result?.result?.value) { ready = true; console.log('OPENER ready at iter', i); break; }
    await sleep(200);
  }
  if (!ready) throw new Error('window.OPENER.ready timed out');

  fs.mkdirSync(OUT_DIR, { recursive: true });
  let qaFailures = [];

  for (const s of SHOTS) {
    const evRes = await send('Runtime.evaluate', {
      expression: `(async () => {
        document.body.classList.remove('show-safe');
        await window.OPENER.seek(${s.t});
        const gl = window.OPENER.renderer.getContext();
        const px = new Uint8Array(4);
        gl.readPixels(540, 960, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
        return { t: window.OPENER.tl.time(), blur: window.OPENER.S.blur, px: Array.from(px), lost: gl.isContextLost() };
      })()`,
      awaitPromise: true, returnByValue: true
    });
    await sleep(25);
    const info = evRes?.result?.result?.value;
    if (!info || info.lost || Math.abs(info.blur || 0) > 1e-4) qaFailures.push({ out: s.out, info });
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    safeWrite(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, info);
  }

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
  stitchSheet(allFiles.slice(0, 12), 4, 360, 640, path.join(OUT_DIR, 'ep16_sheet_01.jpg'));
  stitchSheet(allFiles.slice(12, 24), 4, 360, 640, path.join(OUT_DIR, 'ep16_sheet_02.jpg'));
  console.log('Stitched 24-shot contact sheets: ep16_sheet_01.jpg & ep16_sheet_02.jpg');

  if (qaFailures.length > 0 || pageErrors > 0) {
    console.error('QA failed:', { qaFailures, pageErrors });
    process.exit(1);
  }
  console.log('All 24 EP16 preview scenes passed cleanly.');
  process.exit(0);
})();
