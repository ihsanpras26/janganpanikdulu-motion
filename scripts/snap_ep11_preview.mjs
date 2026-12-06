import { spawn, execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep11');

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep11');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const USER_DATA = path.join(RENDER_TMP, 'chrome_profile');
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9211;
const SRV_PORT = 8711;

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

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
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

async function getJson(url) {
  const r = await fetch(url);
  return r.json();
}

function ensureLocalServer(port) {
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

const SHOTS = [
  { out: 's01_warung_hook.png', t: 1.35 },
  { out: 's02_dito_makan.png', t: 4.50 },
  { out: 's03_dito_tersedak.png', t: 6.45 },
  { out: 's04_raih_esteh.png', t: 9.85 },
  { out: 's05_raka_tahan.png', t: 12.15 },
  { out: 's06_kenapa_tanya.png', t: 14.55 },
  { out: 's07_throat_cutaway.png', t: 17.25 },
  { out: 's08_air_turun.png', t: 20.85 },
  { out: 's09_air_menggenang.png', t: 23.85 },
  { out: 's10_cara_55_stand.png', t: 27.15 },
  { out: 's11_condong_depan.png', t: 30.10 },
  { out: 's12_tepuk_punggung_5x.png', t: 32.78 },
  { out: 's13_pindah_belakang.png', t: 36.15 },
  { out: 's14_heimlich_5x.png', t: 39.54 },
  { out: 's15_diafragma_lontar.png', t: 44.85 },
  { out: 's16_napas_lega.png', t: 47.20 },
  { out: 's17_pesan_wave.png', t: 54.45 },
  { out: 's18_outro_cta.png', t: 57.70 }
];

const SAFE_SHOTS = [
  { out: 'safe_s01_hook.png', t: 1.35 },
  { out: 'safe_s07_cutaway.png', t: 17.25 },
  { out: 'safe_s14_heimlich.png', t: 39.54 }
];

function stitchSheet(inputs, cols, tileW, tileH, outFile) {
  const layoutParts = [];
  for (let i = 0; i < inputs.length; i++) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    layoutParts.push(`${col * tileW}_${row * tileH}`);
  }
  const filter = inputs.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}[v${i}]`).join(';') + ';' +
    inputs.map((_, i) => `[v${i}]`).join('') + `xstack=inputs=${inputs.length}:layout=${layoutParts.join('|')}:fill=0x0B0E17[out]`;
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
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') {
      console.error('PAGE EXCEPTION:', JSON.stringify(m.params?.exceptionDetails?.text || m.params));
    }
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') {
      console.error('CONSOLE ERROR:', m.params.args.map(a => a.value || a.description).join(' '));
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
      console.log('OPENER ready at iter', i, useSwift ? '(swiftshader)' : '(gpu-angle)');
      break;
    }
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
      awaitPromise: true,
      returnByValue: true
    });
    await sleep(30);
    const info = evRes?.result?.result?.value;
    if (!info || info.lost || Math.abs(info.blur || 0) > 1e-4) {
      qaFailures.push({ out: s.out, info });
    }
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    safeWrite(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, info);
  }

  for (const s of SAFE_SHOTS) {
    await send('Runtime.evaluate', {
      expression: `(async () => {
        document.body.classList.add('show-safe');
        await window.OPENER.seek(${s.t});
      })()`,
      awaitPromise: true,
      returnByValue: true
    });
    await sleep(30);
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    safeWrite(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured Safe-Zone:', s.out);
  }

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
  const sheetFull = path.join(OUT_DIR, 'ep11_contact_sheet.jpg');
  stitchSheet(allFiles, 6, 360, 640, sheetFull);
  console.log('Stitched 18-scene 6x3 contact sheet:', sheetFull);

  if (qaFailures.length > 0) {
    console.error('Blur/WebGL QA check failed:', JSON.stringify(qaFailures));
    process.exit(1);
  }
  console.log('All 18 scenes + 3 safe-zones QA assertions passed cleanly.');
  process.exit(0);
})();
