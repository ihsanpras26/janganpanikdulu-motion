import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const CAP_W = 1080;
const CAP_H = 1920;
const FPS = 30;
const DURATION = 95.60;
const TOTAL_FRAMES = Math.round(DURATION * FPS); // 2868 frames
const CHUNK_SIZE = 300;
const HTTP_PORT = 8717;
const BASE_CDP_PORT = 9260;

const AUDIO_WAV = path.join(ROOT, 'audio_ep17_master.wav');
const OUT_MP4 = path.join(ROOT, 'EP17_Ganti_Oli_Motor_Matic_MASTER_1080p.mp4');
const CHUNK_DIR = path.join(ROOT, '.render_chunks_ep17');
const RENDER_TMP = path.join(ROOT, '.render_tmp_ep17');
const USE_SWIFTSHADER = process.argv.includes('--swiftshader');

try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
fs.mkdirSync(CHUNK_DIR, { recursive: true });
const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };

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
async function getJson(url) { return (await fetch(url)).json(); }

function ensureLocalServer(port) {
  return new Promise((resolve) => {
    const srv = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = urlPath === '/' ? '/ep17.html' : urlPath;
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

async function spawnWorkerBrowser(chunkIdx, targetUrl) {
  const port = BASE_CDP_PORT + chunkIdx;
  const userData = path.join(RENDER_TMP, `profile_${chunkIdx}`);
  const cacheDir = path.join(RENDER_TMP, `cache_${chunkIdx}`);
  fs.mkdirSync(userData, { recursive: true });
  fs.mkdirSync(cacheDir, { recursive: true });

  const glArgs = USE_SWIFTSHADER
    ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']
    : ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-gl=angle'];

  const chromeArgs = [
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${userData}`,
    `--disk-cache-dir=${cacheDir}`,
    '--disk-cache-size=1048576',
    '--media-cache-size=1048576',
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox',
    '--disable-setuid-sandbox', '--disable-dev-shm-usage',
    ...glArgs,
    '--ignore-certificate-errors', '--proxy-bypass-list=<-loopback>',
    `--window-size=${CAP_W},${CAP_H}`, '--force-device-scale-factor=1',
    '--hide-scrollbars', '--mute-audio',
    targetUrl
  ];

  const proc = spawn(chromeBin, chromeArgs, { stdio: 'ignore', env: CHILD_ENV });
  let targets = null;
  for (let i = 0; i < 40; i++) {
    try {
      targets = await getJson(`http://127.0.0.1:${port}/json`);
      if (targets && targets.length) break;
    } catch {}
    await sleep(250);
  }
  if (!targets || !targets.length) throw new Error(`Chunk ${chunkIdx} DevTools target not found`);

  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));

  let id = 0;
  const pending = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
  });
  const send = (method, params = {}) => new Promise(resolve => {
    const cur = ++id;
    pending.set(cur, resolve);
    ws.send(JSON.stringify({ id: cur, method, params }));
  });

  await send('Page.enable');
  await send('Runtime.enable');
  await send('Page.bringToFront');
  await send('Emulation.setDeviceMetricsOverride', { width: CAP_W, height: CAP_H, deviceScaleFactor: 1, mobile: false });

  // Poll past initial about:blank navigation until EP17 module mounts
  let mounted = false;
  for (let i = 0; i < 80; i++) {
    const r = await send('Runtime.evaluate', {
      expression: 'Boolean(window.EP17 && window.__ep17Ready)',
      returnByValue: true
    });
    if (r?.result?.result?.value) { mounted = true; break; }
    await sleep(200);
  }
  if (!mounted) throw new Error(`Chunk ${chunkIdx}: EP17 module mount timed out`);

  const readyRes = await send('Runtime.evaluate', {
    expression: `(async () => { await document.fonts.ready; const ok = await window.__ep17Ready; return ok ? 'ok' : 'glb-fail'; })()`,
    awaitPromise: true, returnByValue: true
  });
  const val = readyRes?.result?.result?.value;
  if (val !== 'ok') throw new Error(`Chunk ${chunkIdx}: EP17 ready failed: ${JSON.stringify(readyRes)}`);
  await sleep(150);

  return { proc, ws, send };
}

async function renderChunk(chunkIdx, startFrame, endFrame, url) {
  const chunkFile = path.join(CHUNK_DIR, `chunk_${String(chunkIdx).padStart(2, '0')}.mp4`);
  if (fs.existsSync(chunkFile) && fs.statSync(chunkFile).size > 20000) {
    console.log(`Chunk ${chunkIdx} (${startFrame}..${endFrame - 1}) already cached, skipping.`);
    return chunkFile;
  }

  const tmpChunk = chunkFile + '.tmp.mp4';
  try { fs.rmSync(tmpChunk, { force: true }); } catch {}

  const worker = await spawnWorkerBrowser(chunkIdx, url);
  console.log(`Chunk ${chunkIdx} (${startFrame}..${endFrame - 1}): browser ready (${USE_SWIFTSHADER ? 'swiftshader' : 'gpu-angle'}).`);

  const ffArgs = [
    '-y', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-profile:v', 'high', '-level:v', '4.2',
    '-preset', 'medium', '-crf', '14',
    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    tmpChunk
  ];

  const ff = spawn('ffmpeg', ffArgs, { env: CHILD_ENV });
  let ffErr = '';
  ff.stderr.on('data', d => { ffErr += d.toString(); });

  try {
    const t0 = Date.now();
    for (let f = startFrame; f < endFrame; f++) {
      const t = f / FPS;
      const ok = await worker.send('Runtime.evaluate', {
        expression: `(() => { window.EP17.seek(${t.toFixed(6)}); const gl = document.querySelector('#gl')?.getContext('webgl2') || document.querySelector('#gl')?.getContext('webgl'); return !(gl && gl.isContextLost()); })()`,
        returnByValue: true
      });
      if (!ok?.result?.result?.value) throw new Error(`WebGL context lost on frame ${f}`);
      const snap = await worker.send('Page.captureScreenshot', { format: 'jpeg', quality: 96 });
      if (!snap?.result?.data) throw new Error(`Empty screenshot on frame ${f}`);
      const buf = Buffer.from(snap.result.data, 'base64');
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if ((f - startFrame + 1) % 60 === 0 || f === endFrame - 1) {
        const dt = ((Date.now() - t0) / 1000).toFixed(1);
        console.log(`  Chunk ${chunkIdx}: ${f + 1}/${TOTAL_FRAMES} (${dt}s)`);
      }
    }

    ff.stdin.end();
    const exitCode = await new Promise(resolve => ff.on('close', resolve));
    if (exitCode !== 0) throw new Error(`ffmpeg chunk ${chunkIdx} exited ${exitCode}: ${ffErr.slice(-500)}`);
    fs.renameSync(tmpChunk, chunkFile);
    return chunkFile;
  } finally {
    try { worker.ws.close(); } catch {}
    try { worker.proc.kill(); } catch {}
    await sleep(300);
  }
}

(async () => {
  const srv = await ensureLocalServer(HTTP_PORT);
  const url = `http://127.0.0.1:${HTTP_PORT}/ep17.html?capture=1`;

  try {
    const totalChunks = Math.ceil(TOTAL_FRAMES / CHUNK_SIZE);
    const chunkFiles = new Array(totalChunks);
    const CONCURRENCY = 2;
    console.log(`Rendering EP17 (${TOTAL_FRAMES} frames @ ${FPS}fps in ${totalChunks} resumable chunks, ${CONCURRENCY}x parallel JPEG-96)...`);

    let nextChunk = 0;
    async function runQueue() {
      while (true) {
        const c = nextChunk++;
        if (c >= totalChunks) break;
        const s = c * CHUNK_SIZE;
        const e = Math.min(TOTAL_FRAMES, s + CHUNK_SIZE);
        chunkFiles[c] = await renderChunk(c, s, e, url);
      }
    }
    await Promise.all(Array.from({ length: CONCURRENCY }, () => runQueue()));

    const listPath = path.join(CHUNK_DIR, 'concat_list.txt');
    fs.writeFileSync(listPath, chunkFiles.map(f => `file '${f.replace(/\\/g, '/')}'`).join('\n'));

    console.log('Concatenating chunks & muxing 48kHz zero-BGM master audio...');
    execFileSync('ffmpeg', [
      '-y', '-f', 'concat', '-safe', '0', '-i', listPath,
      '-i', AUDIO_WAV, '-c:v', 'copy',
      '-c:a', 'aac', '-b:a', '320k', '-ar', '48000',
      '-movflags', '+faststart', '-shortest',
      OUT_MP4
    ], { stdio: 'inherit', env: CHILD_ENV });

    const stat = fs.statSync(OUT_MP4);
    console.log(`Done! Exported clean EP17 (${(stat.size / (1024 * 1024)).toFixed(2)} MB): ${OUT_MP4}`);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
    try { fs.rmSync(CHUNK_DIR, { recursive: true, force: true }); } catch {}
    if (srv) srv.close();
    process.exit(0);
  } catch (err) {
    console.error('Render error:', err);
    try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
    if (srv) srv.close();
    process.exit(1);
  }
})();
