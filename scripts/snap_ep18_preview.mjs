import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep18');
const RENDER_TMP = path.join(ROOT, '.render_tmp_snap_ep18');

try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };
const CDP_PORT = 9218;
const SRV_PORT = 8718;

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
  { t: 1.40,  name: '01_hook_spbu_daylight.png' },
  { t: 4.95,  name: '02_hook_aman_nggak.png' },
  { t: 6.75,  name: '03_darurat_aman.png' },
  { t: 10.20, name: '04_rutin_kerak_berat.png' },
  { t: 13.80, name: '05_tank_myth_divider.png' },
  { t: 18.20, name: '06_tank_larut_homogen.png' },
  { t: 23.60, name: '07_tank_ron91.png' },
  { t: 28.80, name: '08_engine_aditif_ecer.png' },
  { t: 34.80, name: '09_engine_kerak_karbon.png' },
  { t: 39.80, name: '10_engine_knocking_flash.png' },
  { t: 45.20, name: '11_engine_kasar_berat.png' },
  { t: 52.40, name: '12_comp_beat_10.png' },
  { t: 57.10, name: '13_comp_vario125_nmax.png' },
  { t: 61.20, name: '14_comp_ideal_95.png' },
  { t: 65.10, name: '15_comp_vario160_pcx.png' },
  { t: 68.80, name: '16_comp_all_konsisten.png' },
  { t: 73.20, name: '17_ask_card.png' },
  { t: 79.40, name: '18_closing_spbu.png' }
];

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJson(u) { return (await fetch(u)).json(); }

function startServer() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const u = decodeURIComponent((req.url || '/').split('?')[0]);
      const fp = path.join(ROOT, u === '/' ? '/ep18.html' : u);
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
  const targetUrl = `http://127.0.0.1:${SRV_PORT}/ep18.html?capture=1`;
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
          while ((!window.EP18 || !window.__ep18Ready) && Date.now() - t0 < 20000) {
            await new Promise(r => setTimeout(r, 50));
          }
          await document.fonts.ready;
          const glbOk = window.__ep18Ready ? await window.__ep18Ready : false;
          return { api: !!window.EP18, glbOk };
        })()`,
        awaitPromise: true, returnByValue: true
      });
      if (ready?.result?.value?.api) break;
    } catch (e) {
      if (attempt === 3) throw e;
      await sleep(500);
    }
  }
  console.log('EP18 Ready:', ready.result.value);
  await sleep(250);

  for (const s of SHOTS) {
    await send('Runtime.evaluate', {
      expression: `window.EP18.seek(${s.t}); new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`,
      awaitPromise: true
    });
    const shot = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT_DIR, s.name), Buffer.from(shot.data, 'base64'));
    console.log(`Captured ${s.name} @ ${s.t}s`);
  }

  // Safe-zone check shot on compression card beat
  await send('Runtime.evaluate', {
    expression: `document.body.classList.add('show-safe'); window.EP18.seek(65.10); new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))`,
    awaitPromise: true
  });
  const safeShot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT_DIR, 'safe_zone_check_cmp.png'), Buffer.from(safeShot.data, 'base64'));

  ws.close();
  proc.kill();
  srv.close();

  const inputs = SHOTS.flatMap(s => ['-i', path.join(OUT_DIR, s.name)]);
  const fc = SHOTS.map((_, i) => `[${i}:v]scale=360:640[v${i}]`).join(';')
    + ';' + SHOTS.map((_, i) => `[v${i}]`).join('') + 'xstack=inputs=18:layout='
    + SHOTS.map((_, i) => `${(i % 6) * 360}_${Math.floor(i / 6) * 640}`).join('|');
  execFileSync('ffmpeg', ['-y', ...inputs, '-filter_complex', fc, '-q:v', '3', path.join(OUT_DIR, 'ep18_contact_sheet.jpg')], { stdio: 'inherit' });
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  console.log('DONE: previews_ep18/ep18_contact_sheet.jpg');
}

run().catch(e => { console.error(e); process.exit(1); });
