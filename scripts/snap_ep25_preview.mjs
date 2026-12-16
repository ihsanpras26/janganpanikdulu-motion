import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { spawn, execFileSync } from 'node:child_process';

const ROOT = path.resolve('d:/Jangan Panik Dulu - Motion');
const OUT_DIR = path.join(ROOT, 'previews_ep25');
const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep25');
const CHROME_PATH = 'C:/Program Files/Google/Chrome/Application/chrome.exe';

const SHOTS = [
  { t: 0.70,  out: 's01_water_plunge.png' },
  { t: 2.80,  out: 's02_rice_bowl.png' },
  { t: 4.55,  out: 's03_tahan_dulu.png' },
  { t: 6.70,  out: 's04_apple_warning.png' },
  { t: 10.20, out: 's05_xray_teardown.png' },
  { t: 13.90, out: 's06_rice_surface.png' },
  { t: 17.20, out: 's07_water_trapped.png' },
  { t: 20.60, out: 's08_macro_usbc_dust.png' },
  { t: 24.80, out: 's09_crust_clog.png' },
  { t: 28.00, out: 's10_pcb_short.png' },
  { t: 31.80, out: 's11_corrosion_dead.png' },
  { t: 35.60, out: 's12_hairdryer.png' },
  { t: 39.20, out: 's13_seal_melt.png' },
  { t: 43.20, out: 's14_push_water.png' },
  { t: 47.00, out: 's15_safe_intro.png' },
  { t: 51.00, out: 's16_power_case_sim.png' },
  { t: 54.50, out: 's17_block_cable.png' },
  { t: 58.35, out: 's18_palm_tap.png' },
  { t: 61.40, out: 's19_gravity_drop.png' },
  { t: 65.20, out: 's20_block_bud.png' },
  { t: 70.10, out: 's21_desk_fan.png' },
  { t: 75.30, out: 's22_evap_24h.png' },
  { t: 81.20, out: 's23_compare_atas_bawah.png' },
  { t: 94.80, out: 's26_outro_no_raka.png' }
];

const EXTRA_FRAMES = [
  { t: 87.20, out: 's24_split_poll.png' },
  { t: 91.20, out: 's25_signoff.png' },
  { t: 1.62,  out: 'tr01_whip_plunge.png' },
  { t: 8.42,  out: 'tr02_xray_scan_sweep.png' },
  { t: 18.88, out: 'tr03_dive_port_flash.png' },
  { t: 45.36, out: 'tr06_daylight_wipe.png' }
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
      const safeRel = urlPath === '/' ? 'ep25.html' : urlPath.replace(/^\/+/, '');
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
  let target = outJpg;
  try {
    if (fs.existsSync(target)) fs.rmSync(target, { force: true });
  } catch {
    target = outJpg.replace(/\.jpg$/i, '_v2.jpg');
  }
  const args = ['-y'];
  for (const f of files) args.push('-i', f);
  const filters = files.map((_, i) => `[${i}:v]scale=${tileW}:${tileH}:flags=lanczos[v${i}]`);
  const inputs = files.map((_, i) => `[v${i}]`).join('');
  const layout = files.map((_, i) => `${(i % cols) * tileW}_${Math.floor(i / cols) * tileH}`).join('|');
  filters.push(`${inputs}xstack=inputs=${files.length}:layout=${layout}[out]`);
  args.push('-filter_complex', filters.join(';'), '-map', '[out]', '-frames:v', '1', '-update', '1', '-q:v', '3', target);
  execFileSync('ffmpeg', args, { stdio: 'inherit' });
  return target;
}

(async () => {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  if (process.argv.includes('--stitch-only')) {
    const sheetFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
    console.log('Stitched:', stitchSheet(sheetFiles.slice(0, 8), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_01.jpg')));
    console.log('Stitched:', stitchSheet(sheetFiles.slice(8, 16), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_02.jpg')));
    console.log('Stitched:', stitchSheet(sheetFiles.slice(16, 24), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_03.jpg')));
    const trFiles = ['tr01_whip_plunge.png', 'tr02_xray_scan_sweep.png', 'tr03_dive_port_flash.png', 'tr06_daylight_wipe.png']
      .map(n => path.join(OUT_DIR, n));
    console.log('Stitched:', stitchSheet(trFiles, 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_transitions.jpg')));
    process.exit(0);
  }
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  fs.mkdirSync(RENDER_TMP, { recursive: true });

  const srv = await startStaticServer();
  const httpPort = srv.address().port;
  const cdpPort = await getFreePort();
  const pageUrl = `http://127.0.0.1:${httpPort}/ep25.html?clean=1`;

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

  const allTargets = [...SHOTS, ...EXTRA_FRAMES];
  const qaFailures = [];
  for (const s of allTargets) {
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

  const sheetFiles = SHOTS.map(s => path.join(OUT_DIR, s.out));
  stitchSheet(sheetFiles.slice(0, 8), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_01.jpg'));
  stitchSheet(sheetFiles.slice(8, 16), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_02.jpg'));
  stitchSheet(sheetFiles.slice(16, 24), 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_03.jpg'));
  const trFiles = ['tr01_whip_plunge.png', 'tr02_xray_scan_sweep.png', 'tr03_dive_port_flash.png', 'tr06_daylight_wipe.png']
    .map(n => path.join(OUT_DIR, n));
  stitchSheet(trFiles, 4, 360, 640, path.join(OUT_DIR, 'qa_sheet_transitions.jpg'));

  if (qaFailures.length > 0 || pageErrors > 0) {
    console.error('QA FAILED:', { qaFailures, pageErrors });
    process.exit(1);
  }
  console.log('SUCCESS: 26 EP25 preview stills + 3 contact sheets generated cleanly.');
  process.exit(0);
})();
