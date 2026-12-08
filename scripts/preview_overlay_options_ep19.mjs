import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const OUT_DIR = path.join(ROOT, 'previews_ep19', 'overlay_options');
const RENDER_TMP = path.join(ROOT, '.render_tmp_overlay_opt');
const COMPARE_HTML = path.join(OUT_DIR, '_compare.html');

try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
fs.mkdirSync(RENDER_TMP, { recursive: true });
fs.mkdirSync(OUT_DIR, { recursive: true });

const CHILD_ENV = { ...process.env, TEMP: RENDER_TMP, TMP: RENDER_TMP, TMPDIR: RENDER_TMP };
const CDP_PORT = 9221;
const SRV_PORT = 8721;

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
  '.glb': 'model/gltf-binary'
};

const SHOTS = [
  { id: 's1', t: 1.50, label: '01 Hook Daylight' },
  { id: 's2', t: 16.50, label: '02 X-Ray + 3D Pins' },
  { id: 's3', t: 79.50, label: '03 Panel Data' },
  { id: 's4', t: 119.50, label: '04 Closing + Caption' }
];

const OPTIONS = [
  {
    id: 'opt1',
    name: 'OPSI 1: FROST DAYLIGHT',
    subtitle: 'Apple visionOS Light Crystal Glass + Dark Slate Ink + Pill Highlight Caption',
    boardFile: 'opt1_frost_daylight_board.png',
    badgeBg: '#E2E8F0',
    badgeFg: '#0F172A',
    css: `
      /* R-10: Max 2 glassmorphism blur elements per frame (1 Top Focal Card + 1 Bottom Caption) */
      .title-scrim, #metric-card, #schedule-panel, #cost-panel, #ask-card {
        background: linear-gradient(155deg, rgba(255,255,255,0.82) 0%, rgba(244,248,255,0.70) 100%) !important;
        backdrop-filter: blur(26px) saturate(185%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(185%) !important;
        border: 1px solid rgba(255,255,255,0.92) !important;
        box-shadow: inset 0 1.5px 0 rgba(255,255,255,0.96), 0 18px 40px -12px rgba(15,23,42,0.22) !important;
      }
      #act-bar {
        padding: 8px 18px 8px 9px !important;
        background: rgba(255,255,255,0.96) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(15,23,42,0.12) !important;
        box-shadow: 0 8px 20px -6px rgba(15,23,42,0.18) !important;
        color: #0F172A !important;
      }
      #act-bar .dot { display: none !important; }
      #act-bar b {
        background: #1E1B4B !important;
        color: #FFFFFF !important;
        padding: 5px 11px !important;
        border-radius: 999px !important;
        font-weight: 800 !important;
      }
      .disp-kicker { color: #334155 !important; }
      .disp-kicker i {
        background: #C2410C !important;
        height: 3px !important;
        width: 22px !important;
        border-radius: 2px !important;
      }
      .disp-h1 {
        color: #0F172A !important;
        text-shadow: none !important;
      }
      .disp-h1 .hl-g { color: #065F46 !important; }
      .disp-h1 .hl-b { color: #1D4ED8 !important; }
      .disp-h1 .hl-r { color: #991B1B !important; }
      .disp-h1 em {
        background: none !important;
        -webkit-background-clip: border-box !important;
        background-clip: border-box !important;
        color: #C2410C !important;
        -webkit-text-fill-color: #C2410C !important;
        filter: none !important;
      }
      .disp-sub, .mc-s { color: #334155 !important; }
      .mc-k, .cmp-head-scale { color: #334155 !important; }
      .mc-v, .cmp-head-title, .cmp-name, .ask-q { color: #0F172A !important; }
      .mc-pill {
        background: #C2410C !important;
        color: #FFFFFF !important;
        border: none !important;
      }
      .mc-pill.cold { background: #1E1B4B !important; color: #FFFFFF !important; }
      .mc-pill.ok { background: #065F46 !important; color: #FFFFFF !important; }
      .mc-pill.hot { background: #991B1B !important; color: #FFFFFF !important; }
      .cmp-head {
        border-bottom: 1px solid rgba(15,23,42,0.10) !important;
        background: rgba(255,255,255,0.42) !important;
      }
      .cmp-head-title i { display: none !important; }
      .cmp-row {
        background: rgba(255,255,255,0.58) !important;
        border: 1px solid rgba(15,23,42,0.10) !important;
      }
      .cmp-row.is-active {
        background: rgba(255,255,255,0.92) !important;
        border-color: rgba(194,65,12,0.65) !important;
        box-shadow: 0 8px 20px -6px rgba(15,23,42,0.14) !important;
      }
      .cmp-row.is-dim { opacity: 0.68 !important; }
      .cmp-ratio {
        background: rgba(15,23,42,0.08) !important;
        color: #1E293B !important;
      }
      .cmp-ron {
        background: rgba(6,95,70,0.12) !important;
        border-color: rgba(6,95,70,0.34) !important;
        color: #065F46 !important;
      }
      .cmp-ron.amber {
        background: rgba(154,52,18,0.12) !important;
        border-color: rgba(154,52,18,0.36) !important;
        color: #9A3412 !important;
      }
      .cmp-ron.hot {
        background: rgba(153,27,27,0.12) !important;
        border-color: rgba(153,27,27,0.34) !important;
        color: #991B1B !important;
      }
      .ask-k { color: #9A3412 !important; }
      .ask-chip {
        background: rgba(255,255,255,0.86) !important;
        border: 1px solid rgba(15,23,42,0.16) !important;
        color: #0F172A !important;
      }
      .pin3d {
        background: rgba(255,255,255,0.96) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(15,23,42,0.12) !important;
        box-shadow: 0 10px 26px -6px rgba(15,23,42,0.24) !important;
        color: #0F172A !important;
      }
      .pin3d small { color: #334155 !important; }
      .pin3d.ok b { color: #065F46 !important; }
      .pin3d.cold b { color: #1E3A8A !important; }
      .pin3d.amber b { color: #9A3412 !important; }
      .pin3d.hot b { color: #991B1B !important; }
      #sub-card {
        padding: 14px 26px 16px !important;
        border-radius: 26px !important;
        background: linear-gradient(160deg, rgba(255,255,255,0.86), rgba(244,248,255,0.78)) !important;
        border: 1px solid rgba(255,255,255,0.96) !important;
        backdrop-filter: blur(26px) saturate(185%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(185%) !important;
        box-shadow: inset 0 1.5px 0 #FFFFFF, 0 16px 36px -10px rgba(15,23,42,0.24) !important;
        font: 700 38px/1.34 var(--sans) !important;
        color: #1E293B !important;
      }
      #sub-card .kw { color: #334155 !important; transition: none !important; }
      #sub-card .kw.is-spoken { color: #0F172A !important; }
      #sub-card .kw.is-active {
        display: inline-block !important;
        padding: 1px 13px 3px !important;
        margin: 0 2px !important;
        border-radius: 12px !important;
        background: #C2410C !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        text-shadow: none !important;
      }
      #sub-card .kw.is-active.c-ok { background: #047857 !important; color: #FFFFFF !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-cold { background: #1D4ED8 !important; color: #FFFFFF !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-hot { background: #B91C1C !important; color: #FFFFFF !important; text-shadow: none !important; }
    `
  },
  {
    id: 'opt2',
    name: 'OPSI 2: SMOKED LIQUID GLASS',
    subtitle: 'Translucent Dark Acrylic Glass + Specular Edge + Frosted Capsule Caption',
    boardFile: 'opt2_smoked_liquid_board.png',
    badgeBg: '#334155',
    badgeFg: '#F8FAFC',
    css: `
      /* R-10: Max 2 glassmorphism blur elements per frame (1 Top Focal Card + 1 Bottom Caption) */
      .title-scrim, #metric-card, #schedule-panel, #cost-panel, #ask-card {
        background: linear-gradient(155deg, rgba(18,24,38,0.58) 0%, rgba(10,14,24,0.70) 100%) !important;
        backdrop-filter: blur(28px) saturate(175%) !important;
        -webkit-backdrop-filter: blur(28px) saturate(175%) !important;
        border: 1px solid rgba(255,255,255,0.24) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.34), inset 0 -1px 0 rgba(255,255,255,0.06), 0 22px 44px -14px rgba(0,0,0,0.36) !important;
      }
      #act-bar {
        padding: 8px 18px 8px 10px !important;
        background: rgba(15,23,42,0.92) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(255,255,255,0.22) !important;
        box-shadow: 0 10px 24px -8px rgba(0,0,0,0.35) !important;
        color: #F1F5F9 !important;
      }
      #act-bar .dot { display: none !important; }
      #act-bar b {
        background: rgba(255,255,255,0.18) !important;
        padding: 4px 10px !important;
        border-radius: 999px !important;
        color: #FFFFFF !important;
      }
      .disp-kicker { color: #E2E8F0 !important; }
      .disp-h1 {
        font-size: 56px !important;
        color: #FFFFFF !important;
        text-shadow: 0 2px 12px rgba(0,0,0,0.28) !important;
      }
      .disp-h1 em {
        background: none !important;
        -webkit-background-clip: border-box !important;
        background-clip: border-box !important;
        color: #FFB84D !important;
        -webkit-text-fill-color: #FFB84D !important;
        filter: none !important;
      }
      .disp-sub, .mc-s { color: #E2E8F0 !important; }
      .mc-k, .cmp-head-scale { color: #E2E8F0 !important; }
      .cmp-head-title i { display: none !important; }
      .cmp-head {
        border-bottom: 1px solid rgba(255,255,255,0.14) !important;
        background: rgba(255,255,255,0.04) !important;
      }
      .cmp-row {
        background: rgba(255,255,255,0.07) !important;
        border: 1px solid rgba(255,255,255,0.14) !important;
      }
      .cmp-row.is-active {
        background: rgba(255,255,255,0.15) !important;
        border-color: rgba(255,255,255,0.40) !important;
        box-shadow: 0 10px 24px -8px rgba(0,0,0,0.28) !important;
      }
      .cmp-row.is-dim { opacity: 0.62 !important; }
      .cmp-ratio {
        background: rgba(255,255,255,0.14) !important;
        color: #F8FAFC !important;
      }
      .pin3d {
        background: rgba(15,23,42,0.94) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(255,255,255,0.20) !important;
        border-left: 4px solid rgba(255,255,255,0.75) !important;
        box-shadow: 0 12px 26px -8px rgba(0,0,0,0.40) !important;
      }
      .pin3d.ok { border-left-color: #34D399 !important; }
      .pin3d.cold { border-left-color: #60A5FA !important; }
      .pin3d.amber { border-left-color: #FBBF24 !important; }
      .pin3d.hot { border-left-color: #FB7185 !important; }
      .pin3d small { color: #E2E8F0 !important; }
      #sub-card {
        padding: 14px 26px 16px !important;
        border-radius: 26px !important;
        background: linear-gradient(160deg, rgba(16,22,34,0.64), rgba(10,14,22,0.74)) !important;
        border: 1px solid rgba(255,255,255,0.26) !important;
        backdrop-filter: blur(26px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(180%) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.32), 0 16px 36px -10px rgba(0,0,0,0.38) !important;
        font: 600 38px/1.34 var(--sans) !important;
      }
      #sub-card .kw { color: rgba(241,245,249,0.88) !important; }
      #sub-card .kw.is-spoken { color: #FFFFFF !important; }
      #sub-card .kw.is-active {
        display: inline-block !important;
        padding: 1px 12px 3px !important;
        margin: 0 2px !important;
        border-radius: 11px !important;
        background: #C2410C !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        text-shadow: none !important;
      }
      #sub-card .kw.is-active.c-ok { background: #047857 !important; color: #FFFFFF !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-cold { background: #1D4ED8 !important; color: #FFFFFF !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-hot { background: #BE123C !important; color: #FFFFFF !important; text-shadow: none !important; }
    `
  },
  {
    id: 'opt3',
    name: 'OPSI 3: INDIGO BRAND GLASS',
    subtitle: 'Signature Deep Indigo Frost + Signal Orange Tag + Clean Underline Caption',
    boardFile: 'opt3_indigo_brand_board.png',
    badgeBg: '#261A66',
    badgeFg: '#FFFFFF',
    css: `
      /* R-10: Max 2 glassmorphism blur elements per frame (1 Top Focal Card + 1 Bottom Caption) */
      .title-scrim, #metric-card, #schedule-panel, #cost-panel, #ask-card {
        background: linear-gradient(150deg, rgba(38,26,102,0.68) 0%, rgba(20,16,62,0.78) 100%) !important;
        backdrop-filter: blur(26px) saturate(190%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(190%) !important;
        border: 1px solid rgba(255,255,255,0.28) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.40), 0 20px 44px -12px rgba(20,14,58,0.42) !important;
      }
      #act-bar {
        padding: 7px 18px 7px 8px !important;
        background: #261A66 !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(255,255,255,0.24) !important;
        box-shadow: 0 10px 24px -8px rgba(20,14,58,0.42) !important;
        color: #FFFFFF !important;
      }
      #act-bar .dot { display: none !important; }
      #act-bar b {
        background: #C2410C !important;
        color: #FFFFFF !important;
        padding: 5px 11px !important;
        border-radius: 999px !important;
        font-weight: 800 !important;
      }
      .disp-kicker { color: #E0DCFC !important; }
      .disp-kicker i {
        background: #EF5F18 !important;
        width: 24px !important;
        height: 3px !important;
        border-radius: 2px !important;
      }
      .disp-h1 {
        color: #FFFFFF !important;
        text-shadow: 0 2px 10px rgba(10,6,34,0.35) !important;
      }
      .disp-h1 em {
        background: none !important;
        -webkit-background-clip: border-box !important;
        background-clip: border-box !important;
        color: #FFB067 !important;
        -webkit-text-fill-color: #FFB067 !important;
        filter: none !important;
      }
      .disp-sub, .mc-s { color: #E8E4FF !important; }
      .mc-k, .cmp-head-scale { color: #D5CEFC !important; }
      .mc-pill {
        background: #C2410C !important;
        border: none !important;
        color: #FFFFFF !important;
      }
      .mc-pill.cold {
        background: rgba(255,255,255,0.18) !important;
        border: 1px solid rgba(255,255,255,0.36) !important;
        color: #FFFFFF !important;
      }
      .mc-pill.ok { background: #047857 !important; color: #FFFFFF !important; border: none !important; }
      .mc-pill.hot { background: #BE123C !important; color: #FFFFFF !important; border: none !important; }
      .cmp-head-title i { display: none !important; }
      .cmp-head {
        border-bottom: 1px solid rgba(255,255,255,0.16) !important;
        background: rgba(255,255,255,0.05) !important;
      }
      .cmp-row {
        background: rgba(255,255,255,0.08) !important;
        border: 1px solid rgba(255,255,255,0.14) !important;
      }
      .cmp-row.is-active {
        background: rgba(239,95,24,0.22) !important;
        border-color: rgba(255,158,94,0.78) !important;
      }
      .cmp-row.is-dim { opacity: 0.62 !important; }
      .cmp-ratio {
        background: rgba(255,255,255,0.14) !important;
        color: #F3F0FF !important;
      }
      .ask-k { color: #FFB067 !important; }
      .ask-chip {
        background: rgba(255,255,255,0.14) !important;
        border: 1px solid rgba(255,255,255,0.28) !important;
        color: #FFFFFF !important;
      }
      .pin3d {
        background: rgba(255,255,255,0.96) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: 1px solid rgba(30,22,84,0.14) !important;
        box-shadow: 0 12px 26px -6px rgba(20,14,58,0.28) !important;
        color: #1E1654 !important;
      }
      .pin3d small { color: #3D3570 !important; }
      .pin3d.ok b { color: #065F46 !important; }
      .pin3d.cold b { color: #261A66 !important; }
      .pin3d.amber b { color: #9A3412 !important; }
      .pin3d.hot b { color: #991B1B !important; }
      #sub-card {
        padding: 13px 28px 15px !important;
        border-radius: 999px !important;
        background: linear-gradient(155deg, rgba(38,26,102,0.70), rgba(20,16,58,0.82)) !important;
        border: 1px solid rgba(255,255,255,0.30) !important;
        backdrop-filter: blur(26px) saturate(190%) !important;
        -webkit-backdrop-filter: blur(26px) saturate(190%) !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.38), 0 16px 36px -10px rgba(20,14,58,0.44) !important;
        font: 600 38px/1.30 var(--sans) !important;
      }
      #sub-card .kw { color: rgba(236,233,255,0.88) !important; }
      #sub-card .kw.is-spoken { color: #FFFFFF !important; }
      #sub-card .kw.is-active {
        color: #FFB057 !important;
        font-weight: 800 !important;
        text-shadow: none !important;
        border-bottom: 3.5px solid #EF5F18 !important;
        padding-bottom: 2px !important;
      }
      #sub-card .kw.is-active.c-ok { color: #6EE7B7 !important; border-bottom-color: #10B981 !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-cold { color: #93C5FD !important; border-bottom-color: #60A5FA !important; text-shadow: none !important; }
      #sub-card .kw.is-active.c-hot { color: #FDA4AF !important; border-bottom-color: #F43F5E !important; text-shadow: none !important; }
    `
  }
];

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function getJson(u) { return (await fetch(u)).json(); }

function startServer() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const u = decodeURIComponent((req.url || '/').split('?')[0]);
      const fp = path.join(ROOT, u === '/' ? '/ep19.html' : u);
      if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
        res.writeHead(404);
        return res.end('Not found');
      }
      res.writeHead(200, { 'Content-Type': MIME[path.extname(fp).toLowerCase()] || 'application/octet-stream' });
      fs.createReadStream(fp).pipe(res);
    });
    srv.listen(SRV_PORT, '127.0.0.1', () => resolve(srv));
  });
}

function buildCompareHtml() {
  const colHeaders = OPTIONS.map(o => `
    <div class="col-head">
      <div class="col-pill" style="background:${o.badgeBg};color:${o.badgeFg}">${o.name}</div>
      <div class="col-sub">${o.subtitle}</div>
    </div>
  `).join('');

  const rowsHtml = SHOTS.map(s => {
    const cells = OPTIONS.map(o => `
      <div class="cell">
        <img src="./${o.id}_${s.id}.png" alt="${o.name} ${s.label}">
      </div>
    `).join('');
    return `
      <div class="row-block">
        <div class="row-label">${s.label}</div>
        <div class="row-cells">${cells}</div>
      </div>
    `;
  }).join('');

  return `<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{
  width:1680px;height:2460px;overflow:hidden;
  background:#0E1117;color:#F8FAFC;
  font-family:"Plus Jakarta Sans",system-ui,sans-serif;
  padding:24px 32px;
  display:flex;flex-direction:column;gap:14px;
}
.hdr{
  display:flex;align-items:baseline;justify-content:space-between;
  border-bottom:1px solid rgba(255,255,255,0.12);padding-bottom:12px;
}
.hdr h1{font-size:28px;font-weight:800;letter-spacing:-0.02em}
.hdr span{font-size:16px;color:#94A3B8;font-weight:600}
.col-grid{
  display:grid;grid-template-columns:repeat(3,1fr);gap:18px;
}
.col-head{
  background:#151B26;border:1px solid rgba(255,255,255,0.10);
  border-radius:12px;padding:10px 14px;display:flex;flex-direction:column;gap:6px;
}
.col-pill{
  display:inline-block;align-self:flex-start;
  padding:4px 11px;border-radius:999px;font-size:13px;font-weight:800;letter-spacing:0.04em;
}
.col-sub{font-size:13px;color:#CBD5E1;line-height:1.3}
.rows{flex:1;display:flex;flex-direction:column;gap:12px;min-height:0}
.row-block{flex:1;display:flex;flex-direction:column;gap:6px;min-height:0}
.row-label{
  font-size:13px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;
  color:#94A3B8;padding-left:4px;
}
.row-cells{flex:1;display:grid;grid-template-columns:repeat(3,1fr);gap:18px;min-height:0}
.cell{
  background:#141923;border:1px solid rgba(255,255,255,0.10);
  border-radius:12px;padding:6px;
  display:flex;align-items:center;justify-content:center;overflow:hidden;min-height:0;
}
.cell img{width:100%;height:100%;object-fit:contain;border-radius:8px;display:block}
</style>
</head>
<body>
  <div class="hdr">
    <h1>EP19 Glassmorphism Overlay + Caption Comparison (Top 3 Options)</h1>
    <span>1080x1920 Vertical Scenes | R-10 Max 2 Glass Surfaces per Frame</span>
  </div>
  <div class="col-grid">${colHeaders}</div>
  <div class="rows">${rowsHtml}</div>
</body>
</html>`;
}

function buildSingleBoardHtml(opt) {
  const cards = SHOTS.map(s => `
    <div class="card">
      <div class="card-tag">${s.label}</div>
      <div class="card-frame">
        <img src="./${opt.id}_${s.id}.png" alt="${opt.name} ${s.label}">
      </div>
    </div>
  `).join('');

  return `<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{
  width:1160px;height:2120px;overflow:hidden;
  background:#0E1117;color:#F8FAFC;
  font-family:"Plus Jakarta Sans",system-ui,sans-serif;
  padding:24px 30px;
  display:flex;flex-direction:column;gap:16px;
}
.spec-bar{
  height:92px;flex-shrink:0;
  background:#151B26;border:1px solid rgba(255,255,255,0.12);
  border-radius:16px;padding:16px 22px;
  display:flex;align-items:center;justify-content:space-between;gap:16px;
}
.spec-left{display:flex;flex-direction:column;gap:6px}
.spec-badge{
  display:inline-block;align-self:flex-start;
  padding:5px 13px;border-radius:999px;font-size:15px;font-weight:800;letter-spacing:0.05em;
  background:${opt.badgeBg};color:${opt.badgeFg};
}
.spec-sub{font-size:17px;color:#E2E8F0;font-weight:600}
.spec-right{font-size:14px;color:#94A3B8;font-weight:700;text-align:right}
.grid{
  flex:1;display:grid;grid-template-columns:repeat(2,540px);grid-template-rows:repeat(2,960px);
  gap:20px;justify-content:center;align-content:center;
}
.card{
  position:relative;width:540px;height:960px;
  border-radius:14px;overflow:hidden;background:#141923;
  border:1px solid rgba(255,255,255,0.12);
}
.card-frame{width:100%;height:100%}
.card-frame img{width:100%;height:100%;object-fit:contain;display:block}
.card-tag{
  position:absolute;left:12px;top:12px;z-index:2;
  padding:5px 12px;border-radius:999px;
  background:rgba(14,17,23,0.82);border:1px solid rgba(255,255,255,0.22);
  font-size:13px;font-weight:700;color:#F8FAFC;
}
</style>
</head>
<body>
  <div class="spec-bar">
    <div class="spec-left">
      <div class="spec-badge">${opt.name}</div>
      <div class="spec-sub">${opt.subtitle}</div>
    </div>
    <div class="spec-right">EP19 3D Live Capture<br>2x2 Inspection Board</div>
  </div>
  <div class="grid">${cards}</div>
</body>
</html>`;
}

async function setupPage(send, width, height, url) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url });
  await sleep(450);
  await send('Runtime.evaluate', {
    expression: `new Promise(async r => {
      await document.fonts.ready;
      const imgs = Array.from(document.images);
      await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(res => { img.onload = res; img.onerror = res; })));
      requestAnimationFrame(() => requestAnimationFrame(r));
    })`,
    awaitPromise: true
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
    try {
      targets = await getJson(`http://127.0.0.1:${CDP_PORT}/json`);
      if (targets?.length) break;
    } catch {}
    await sleep(250);
  }
  if (!targets?.length) throw new Error('Chrome CDP target failed to start');

  const page = targets.find(t => t.type === 'page');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener('open', r));

  let cid = 0;
  const pend = new Map();
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data);
    if (m.method === 'Runtime.exceptionThrown') console.error('[PAGE ERR]', JSON.stringify(m.params?.exceptionDetails));
    if (m.method === 'Runtime.consoleAPICalled' && m.params?.type === 'error') console.error('[CONSOLE ERR]', JSON.stringify(m.params?.args));
    if (m.id && pend.has(m.id)) {
      const p = pend.get(m.id);
      pend.delete(m.id);
      m.error ? p.rej(m.error) : p.res(m.result);
    }
  });

  const send = (method, params = {}) => new Promise((res, rej) => {
    const id = ++cid;
    pend.set(id, { res, rej });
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
        awaitPromise: true,
        returnByValue: true
      });
      if (ready?.result?.value?.api) break;
    } catch (e) {
      if (attempt === 3) throw e;
      await sleep(500);
    }
  }
  console.log('EP19 Ready:', ready.result.value);
  await sleep(250);

  for (const opt of OPTIONS) {
    await send('Runtime.evaluate', {
      expression: `(()=>{
        let st = document.getElementById('overlay-preview-theme');
        if (!st) {
          st = document.createElement('style');
          st.id = 'overlay-preview-theme';
          document.head.appendChild(st);
        }
        st.textContent = ${JSON.stringify(opt.css)};
        return true;
      })()`,
      returnByValue: true
    });

    for (const s of SHOTS) {
      await send('Runtime.evaluate', {
        expression: `window.EP19.seek(${s.t}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`,
        awaitPromise: true
      });
      const outName = `${opt.id}_${s.id}.png`;
      const shot = await send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(OUT_DIR, outName), Buffer.from(shot.data, 'base64'));
      console.log(`Captured ${outName} @ ${s.t}s`);
    }
  }

  // Board 1: Side-by-side comparison sheet (1680x2460)
  fs.writeFileSync(COMPARE_HTML, buildCompareHtml(), 'utf8');
  await setupPage(send, 1680, 2460, `http://127.0.0.1:${SRV_PORT}/previews_ep19/overlay_options/_compare.html`);
  const cmpShot = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT_DIR, 'compare_top3_sheet.png'), Buffer.from(cmpShot.data, 'base64'));
  console.log('Saved compare_top3_sheet.png (1680x2460)');

  // Boards 2-4: High-res 2x2 individual option boards (1160x2120)
  for (const opt of OPTIONS) {
    fs.writeFileSync(COMPARE_HTML, buildSingleBoardHtml(opt), 'utf8');
    await setupPage(send, 1160, 2120, `http://127.0.0.1:${SRV_PORT}/previews_ep19/overlay_options/_compare.html`);
    const bShot = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT_DIR, opt.boardFile), Buffer.from(bShot.data, 'base64'));
    console.log(`Saved ${opt.boardFile} (1160x2120)`);
  }

  ws.close();
  proc.kill();
  srv.close();

  try { fs.rmSync(COMPARE_HTML, { force: true }); } catch {}
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  console.log('DONE: previews_ep19/overlay_options/');
}

run().catch(e => {
  console.error(e);
  try { fs.rmSync(COMPARE_HTML, { force: true }); } catch {}
  try { fs.rmSync(RENDER_TMP, { recursive: true, force: true }); } catch {}
  process.exit(1);
});
