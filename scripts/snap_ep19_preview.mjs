import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep19');
const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep19');

try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };
const CDP_PORT = 9219;
const SRV_PORT = 8719;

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
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
  '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.glb': 'model/gltf-binary'
};

const SHOTS = [
  { t: 1.50,   name: '01_hook_bengkel.png' },
  { t: 4.80,   name: '02_hook_ngiung.png' },
  { t: 8.00,   name: '03_hook_two_bottles.png' },
  { t: 12.20,  name: '04_hook_push_cvt.png' },
  { t: 16.50,  name: '05_xray_dual_oil.png' },
  { t: 20.80,  name: '06_xray_rear_gardan.png' },
  { t: 24.50,  name: '07_cad_gearbox.png' },
  { t: 28.80,  name: '08_cup_120ml.png' },
  { t: 33.50,  name: '09_oil_drain_wear.png' },
  { t: 39.20,  name: '10_shavings_tray.png' },
  { t: 45.00,  name: '11_road_ngiung.png' },
  { t: 50.80,  name: '12_new_oil_fail.png' },
  { t: 55.00,  name: '13_broken_tooth_jam.png' },
  { t: 59.00,  name: '14_flood_rain.png' },
  { t: 62.50,  name: '15_breather_hose.png' },
  { t: 66.50,  name: '16_steam_close.png' },
  { t: 71.50,  name: '17_kopi_susu_seal.png' },
  { t: 79.50,  name: '18_schedule_bottles.png' },
  { t: 87.50,  name: '19_emboss_120ml.png' },
  { t: 93.20,  name: '20_overfill_seal.png' },
  { t: 98.20,  name: '21_recheck_flood.png' },
  { t: 102.50, name: '22_steam_safe_dist.png' },
  { t: 111.50, name: '23_cost_showdown.png' },
  { t: 119.50, name: '24_closing_ask.png' }
];

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJson(u) { return (await fetch(u)).json(); }

function startServer() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const u = decodeURIComponent((req.url || '/').split('?')[0]);
      const fp = path.join(ROOT, u === '/' ? '/ep19.html' : u);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404); return res.end('Not found');
      }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(SRV_PORT, '127.0.0.1', () => resolve(srv));
  });
}

async function run() {
  const srv = await startServer();
  const targetUrl = `http://127.0.0.1:${SRV_PORT}/ep19.html?capture=1`;
  const proc = spawn(chromeBin, [
    `--remote-debugging-port=${CDP_PORT}`,
    `--user-data-dir=${path.join(RENDER_TMP, 'profile')}`,
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox', '--disable-dev-shm-usage',
    '--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle',
    '--window-size=1080,1920', '--force-device-scale-factor=1', '--hide-scrollbars', '--mute-audio',
    targetUrl
  ], { stdio: 'ignore', env: CHILD_ENV });

  let targets = null;
  for (let i = 0; i < 40; i++) {
    try { targets = await getJson(`http://127.0.0.1:${CDP_PORT}/json`); if (targets?.length) break; } catch {}
    await sleep(250);
  }
  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let cid = 0;
  const pend = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') console.error('[PAGE ERR]', JSON.stringify(m.params?.exceptionDetails));
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') console.error('[CONSOLE ERR]', JSON.stringify(m.params?.args));
    if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.rej(m.error) : p.res(m.result); }
  });
  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = ++cid; pend.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method, params }));
  });

  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false });
  await sleep(600);

  let ready = null;
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      ready = await send('Runtime.evaluate', {
        expression: `(async()=>{
          const t0 = Date.now();
          while ((!window.EP19 || !window.__ep19Ready) && Date.now() - t0 < 20000) {
            await new Promise(r => setTimeout(r, 50));
          }
          await document.fonts.ready;
          const glbOk = window.__ep19Ready ? await window.__ep19Ready : false;
          return { api: !!window.EP19, glbOk };
        })()`,
        awaitPromise: true, returnByValue: true
      });
      if (ready?.result?.value?.api) break;
    } catch (e) {
      if (attempt === 3) throw e;
      await sleep(500);
    }
  }
  console.log('EP19 Ready:', ready.result.value);
  await sleep(250);

  for (const s of SHOTS) {
    await send('Runtime.evaluate', {
      expression: `window.EP19.seek(${s.t}); new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`,
      awaitPromise: true
    });
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT_DIR, s.name), Buffer.from(shot.data, 'base64'));
    console.log(`Captured ${s.name} @ ${s.t}s`);
  }

  await send('Runtime.evaluate', {
    expression: `document.body.classList.add('show-safe'); window.EP19.seek(111.50); new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`,
    awaitPromise: true
  });
  const safeShot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT_DIR, 'safe_zone_check.png'), Buffer.from(safeShot.data, 'base64'));

  ws.close();
  proc.kill();
  srv.close();

  const inputs = SHOTS.flatMap(s => ['-i', path.join(OUT_DIR, s.name)]);
  const fc = SHOTS.map((_, i) => `[${i}:v]scale=360:640[v${i}]`).join(';')
    + ';' + SHOTS.map((_, i) => `[v${i}]`).join('') + 'xstack=inputs=24:layout='
    + SHOTS.map((_, i) => `${(i % 6) * 360}_${Math.floor(i / 6) * 640}`).join('|');
  execFileSync('ffmpeg', ['-y', ...inputs, '-filter_complex', fc, '-q:v', '3', path.join(OUT_DIR, 'ep19_contact_sheet.jpg')], { stdio: 'inherit' });
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  console.log('DONE: previews_ep19/ep19_contact_sheet.jpg');
}

run().catch(e => { console.error(e); process.exit(1); });
