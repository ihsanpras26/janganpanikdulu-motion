import { spawn, execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import http from 'http';
import os from 'os';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep09');

const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep09');
try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

const PORT = 9259;
const SRV_PORT = 8789;
const USER_DATA = path.join(RENDER_TMP, 'chrome_prev9');

const SHOTS = [
  { t: 1.40,  out: 'ep09_s01_hook.png',          label: 'S01 Hook (Frame 0)' },
  { t: 5.00,  out: 'ep09_s02_tease_psi.png',     label: 'S02 Flash Tease PSI' },
  { t: 10.40, out: 'ep09_s03_ots_tang.png',      label: 'S03 OTS Tarik Tang' },
  { t: 12.80, out: 'ep09_s04_cess_bocor.png',    label: 'S04 Cess Ban Kempes' },
  { t: 17.30, out: 'ep09_s05_rehook_xray.png',   label: 'S05 Re-Hook X-Ray' },
  { t: 21.00, out: 'ep09_s06_inner_liner.png',   label: 'S06 Inner Liner Jepit' },
  { t: 24.50, out: 'ep09_s07_sumbat_angin.png',  label: 'S07 Sumbat Angin' },
  { t: 28.80, out: 'ep09_s08_velg_gilas.png',    label: 'S08 Velg Gilas Ban' },
  { t: 32.40, out: 'ep09_s09_kawat_peyang.png',  label: 'S09 Kawat Putus Peyang' },
  { t: 37.20, out: 'ep09_s10_biaya_shock.png',   label: 'S10 Biaya 20rb vs 700rb' },
  { t: 41.40, out: 'ep09_s11_hero_3langkah.png', label: 'S11 Hero 3 Langkah' },
  { t: 45.20, out: 'ep09_s12_biarkan_paku.png',  label: 'S12 Biarkan Paku' },
  { t: 49.10, out: 'ep09_s13_antibocor_korosi.png', label: 'S13 Korosi Cairan' },
  { t: 52.80, out: 'ep09_s14_tambah_angin.png',  label: 'S14 Tambah Angin' },
  { t: 57.40, out: 'ep09_s15_tiptop_vs_cacing.png', label: 'S15 Tip-Top vs Cacing' },
  { t: 62.60, out: 'ep09_s16_kontras.png',       label: 'S16 Split Kontras' },
  { t: 70.10, out: 'ep09_s17_signoff.png',       label: 'S17 Sign-Off Wave' },
  { t: 74.40, out: 'ep09_s18_outro.png',         label: 'S18 Outro CTA' }
];

const SAFE_SHOTS = [
  { t: 1.40,  out: 'ep09_safe_s01.png' },
  { t: 28.80, out: 'ep09_safe_s08.png' },
  { t: 57.40, out: 'ep09_safe_s15.png' }
];

const EXTRA_MOTION_SHOTS = [
  { t: 0.35,  out: 'ep09_s01_motion_start.png' },
  { t: 7.80,  out: 'ep09_s03_switch_focus.png' },
  { t: 67.20, out: 'ep09_s17_cta_komen.png' }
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
      const rel = urlPath === '/' ? '/ep09.html' : urlPath;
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
    `http://127.0.0.1:${SRV_PORT}/ep09.html?clean=1`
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
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    safeWrite(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, evRes?.result?.result?.value);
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

  for (const s of EXTRA_MOTION_SHOTS) {
    const evExtra = await send('Runtime.evaluate', {
      expression: `(async () => {
        document.body.classList.remove('show-safe');
        await window.OPENER.seek(${s.t});
        return { t: window.OPENER.tl.time(), blur: window.OPENER.S.blur, focus: window.OPENER.S.focus };
      })()`,
      awaitPromise: true,
      returnByValue: true
    });
    await sleep(30);
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    safeWrite(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured Motion/Focus Check:', s.out, evExtra?.result?.result?.value);
  }

  try { ws.close(); } catch {}
  chrome.kill();
  if (srv) srv.close();
  await sleep(400);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
  const sheetFull = path.join(OUT_DIR, 'ep09_contact_sheet.jpg');
  stitchSheet(allFiles, 6, 360, 640, sheetFull);
  console.log('Stitched 18-scene contact sheet:', sheetFull);

  process.exit(0);
})();
