import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { spawn, execFileSync } from 'node:child_process';

const ROOT = path.resolve('d:/Jangan Panik Dulu - Motion');
const OUT_DIR = path.join(ROOT, 'previews_ep24');
const RENDER_TMP = path.join(OUT_DIR, '_chrome_tmp');
const CHROME_PATH = 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const SHOTS = [
  { t: 1.40,  out: 's01_hook.png' },
  { t: 7.20,  out: 's02_direction.png' },
  { t: 11.60, out: 's03_weight_90_112.png' },
  { t: 16.40, out: 's04_xray_lumbar.png' },
  { t: 21.10, out: 's05_xray_quads.png' },
  { t: 25.20, out: 's06_solution_intro.png' },
  { t: 27.95, out: 's07a_keyless_off.png' },
  { t: 31.30, out: 's07b_side_stand.png' },
  { t: 37.80, out: 's08_squat_pelvis.png' },
  { t: 43.20, out: 's09_grip_brake.png' },
  { t: 48.80, out: 's10_leg_lift.png' },
  { t: 53.80, out: 's11_upright_lock.png' },
  { t: 57.50, out: 's12_compare.png' },
  { t: 62.40, out: 's13_poll_split.png' },
  { t: 67.60, out: 's14_signoff.png' },
  { t: 71.15, out: 's15_outro_no_raka.png' }
];

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json',
  '.glb': 'model/gltf-binary',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav'
};

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, '127.0.0.1', () => {
      const p = srv.address().port;
      srv.close(() => resolve(p));
    });
    srv.on('error', reject);
  });
}

function startStaticServer() {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const safeRel = urlPath === '/' ? 'ep24.html' : urlPath.replace(/^\/+/, '');
      const fullPath = path.join(ROOT, safeRel);
      if (!fullPath.startsWith(ROOT) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
        res.writeHead(404); res.end('Not found'); return;
      }
      const ext = path.extname(fullPath).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
      fs.createReadStream(fullPath).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

function stitchSheet(files, cols, tileW, tileH, outJpg) {
  const args = ['-y'];
  for (const f of files) args.push('-i', f);
  const filters = files.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}:flags=lanczos[v${i}]`);
  const inputs = files.map((_, i) => `[v${i}]`).join('');
  const layout = files.map((_, i) => `${(i % cols) * tileW}_${Math.floor(i / cols) * tileH}`).join('|');
  filters.push(`${inputs}xstack=inputs=${files.length}:layout=${layout}[out]`);
  args.push('-filter_complex', filters.join(';'), '-map', '[out]', '-q:v', '3', outJpg);
  execFileSync('ffmpeg', args, { stdio: 'inherit' });
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  fs.mkdirSync(RENDER_TMP, { recursive: true });

  const srv = await startStaticServer();
  const httpPort = srv.address().port;
  const cdpPort = await getFreePort();
  const pageUrl = `http://127.0.0.1:${httpPort}/ep24.html?clean=1`;

  const useSwift = process.argv.includes('--swiftshader');
  const glArgs = useSwift
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    : ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle'];

  const chrome = spawn(CHROME_PATH, [
    '--headless=new',
    `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${RENDER_TMP}`,
    '--window-size=1080,1920',
    '--enable-webgl',
    ...glArgs,
    '--no-first-run',
    '--no-default-browser-check',
    pageUrl
  ], { stdio: 'ignore' });

  let wsUrl = null;
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${cdpPort}/json/list`);
      const list = await r.json();
      const target = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
      if (target) { wsUrl = target.webSocketDebuggerUrl; break; }
    } catch {}
    await sleep(200);
  }
  if (!wsUrl) throw new Error('Chrome CDP target did not appear');

  const ws = new WebSocket(wsUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true });
    ws.addEventListener('error', reject, { once: true });
  });

  let id = 0;
  let pageErrors = 0;
  const pending = new Map();
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data.toString());
    if (m.method === 'Runtime.exceptionThrown') {
      pageErrors++;
      console.error('PAGE EXCEPTION:', JSON.stringify(m.params));
    }
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') {
      pageErrors++;
      console.error('CONSOLE ERROR:', JSON.stringify(m.params.args));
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
  await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });

  let ready = false;
  for (let i = 0; i < 150; i++) {
    const r = await send('Runtime.evaluate', { expression: 'Boolean(window.OPENER && window.OPENER.ready)', returnByValue: true });
    if (r?.result?.result?.value) { ready = true; console.log('OPENER ready at iter', i); break; }
    await sleep(200);
  }
  if (!ready) throw new Error('window.OPENER.ready timed out');

  const qaFailures = [];
  for (const s of SHOTS) {
    const evRes = await send('Runtime.evaluate', {
      expression: `(async () => {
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
    if (!info || info.lost || Math.abs(info.blur || 0) > 1e-4) qaFailures.push({ out: s.out, info });
    const snap = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT_DIR, s.out), Buffer.from(snap.result.data, 'base64'));
    console.log('Captured:', s.out, info);
  }

  try { ws.close(); } catch {}
  try { chrome.kill(); } catch {}
  srv.close();
  await sleep(350);
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}

  const allFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
  const sheet1 = path.join(OUT_DIR, 'ep24_preview_sheet_01.jpg');
  const sheet2 = path.join(OUT_DIR, 'ep24_preview_sheet_02.jpg');
  stitchSheet(allFiles.slice(0, 8), 4, 360, 640, sheet1);
  stitchSheet(allFiles.slice(8, 16), 4, 360, 640, sheet2);

  if (qaFailures.length > 0 || pageErrors > 0) {
    console.error('QA FAILED:', { qaFailures, pageErrors });
    process.exit(1);
  }
  console.log('SUCCESS: 16 EP24 preview stills + 2 contact sheets generated cleanly.');
  process.exit(0);
})();
