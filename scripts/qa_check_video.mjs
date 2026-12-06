// Automated video QA check adapted from zeative/motion-educator (kit/tools/check.mjs)
// Usage: node scripts/qa_check_video.mjs <video.mp4> [--sheets-dir <dir>]
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';

const args = process.argv.slice(2);
const flag = (name) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
};

const videoArg = args.find((a) => !a.startsWith('--'));
if (!videoArg) {
  console.error('Usage: node scripts/qa_check_video.mjs <video.mp4> [--sheets-dir <dir>]');
  process.exit(1);
}

const videoPath = resolve(videoArg);
if (!existsSync(videoPath)) {
  console.error(`File not found: ${videoPath}`);
  process.exit(1);
}

const sheetsDir = resolve(flag('--sheets-dir') ?? join(dirname(videoPath), 'qa_sheets'));
mkdirSync(sheetsDir, { recursive: true });

const probe = (file, entries, streamSel = 'v:0') =>
  execFileSync('ffprobe', [
    '-v', 'error',
    '-select_streams', streamSel,
    '-count_frames',
    '-show_entries', entries,
    '-of', 'csv=p=0',
    file
  ]).toString().trim();

const streamInfo = probe(videoPath, 'stream=width,height,r_frame_rate,nb_read_frames');
const [wStr, hStr, rateStr, framesStr] = streamInfo.split(',');
const width = Number(wStr);
const height = Number(hStr);
const [num, den] = rateStr.split('/').map(Number);
const fps = num / (den || 1);
const frames = Number(framesStr);
const duration = Number(execFileSync('ffprobe', [
  '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', videoPath
]).toString().trim());

console.log(`=== QA REPORT: ${videoPath} ===`);
console.log(`Video: ${width}x${height}, ${frames} frames, ${duration.toFixed(3)}s at ${fps.toFixed(2)} fps`);

const decodeErrs = spawnSync('ffmpeg', ['-v', 'error', '-i', videoPath, '-f', 'null', '-']).stderr.toString().trim();
if (decodeErrs) {
  console.error(`Decode errors:\n${decodeErrs}`);
  process.exitCode = 1;
} else {
  console.log('Decode: CLEAN (0 errors)');
}

// Contact sheet at 1 fps (portrait 9x4 grid = 36 tiles/sheet, landscape 6x6)
const tile = height > width ? 'scale=216:-1,tile=9x4' : 'scale=384:-1,tile=6x6';
const count = Math.max(1, Math.ceil(duration / 36));
execFileSync('ffmpeg', [
  '-y', '-loglevel', 'error',
  '-i', videoPath,
  '-vf', `fps=1,${tile}:padding=4:color=0x1C1E26`,
  '-frames:v', String(count),
  join(sheetsDir, 'qa-sheet-%02d.png')
]);
console.log(`Contact sheets (${count}): ${sheetsDir}`);

// Frozen-time detection: sample at 10 fps downscaled to 96px wide, detect >= 0.6s holds (YMAX <= 2.5)
const diffOut = spawnSync('ffmpeg', [
  '-hide_banner', '-i', videoPath,
  '-vf', 'fps=10,scale=96:-1:flags=area,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YMAX',
  '-an', '-f', 'null', '-'
]).stderr.toString();

const still = [...diffOut.matchAll(/YMAX=([0-9.]+)/g)]
  .map((m, i) => ({ t: (i + 1) / 10, v: Number(m[1]) }))
  .filter((s) => s.v <= 2.5);

const runs = [];
for (const s of still) {
  const last = runs.at(-1);
  if (last && s.t - last.end < 0.15) last.end = s.t;
  else runs.push({ start: s.t, end: s.t });
}
const longHolds = runs.filter((r) => r.end - r.start >= 0.6);
console.log(
  `Frozen-time check: ${(still.length / 10).toFixed(1)}s low-delta total` +
  (longHolds.length
    ? ` | WARNING holds >= 0.6s at: ${longHolds.map((r) => `${r.start.toFixed(1)}-${r.end.toFixed(1)}s`).join(', ')}`
    : ' | PASS (no hold >= 0.6s)')
);

// Loudness check via EBU R128
const ebur = spawnSync('ffmpeg', [
  '-hide_banner', '-i', videoPath, '-af', 'ebur128=peak=true', '-f', 'null', '-'
]).stderr.toString();
const summary = ebur.slice(ebur.lastIndexOf('Summary:'));
const grab = (pat) => summary.match(pat)?.[1] ?? '?';
const lufs = Number(grab(/I:\s+(-?[\d.]+) LUFS/));
const lra = grab(/LRA:\s+([\d.]+) LU/);
const peak = Number(grab(/Peak:\s+(-?[\d.]+) dBFS/));
console.log(`Loudness: ${lufs} LUFS, LRA ${lra} LU, True Peak ${peak} dBFS`);

if (Number.isFinite(peak) && peak > -1.0) {
  console.warn('WARNING: True peak > -1.0 dBFS');
}
if (Number.isFinite(lufs) && (lufs < -16.0 || lufs > -12.5)) {
  console.warn(`WARNING: Integrated loudness ${lufs} LUFS outside target -14 ± 1.5 LUFS`);
}
