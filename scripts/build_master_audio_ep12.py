import json
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep12.mp3"
vo_outro_mp3 = ROOT / "vo_outro_cta.mp3"
vo_wav = ROOT / "temp_vo_ep12_48k.wav"
vo_outro_wav = ROOT / "temp_vo_outro_ep12_48k.wav"
out_wav = ROOT / "audio_ep12_master.wav"
out_mp3 = ROOT / "audio_ep12_master.mp3"
puck_dir = ROOT / "sfx_puckermane"
studio_music = ROOT / "vendor/motion-educator/examples/noise-cancelling/music/bed-fit.mp3"

SR = 48000
rng = np.random.default_rng(1212)


def decode_wav_48k_stereo(src_path, tmp_path):
    subprocess.run([
        "ffmpeg", "-y", "-i", str(src_path),
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_path)
    ], check=True, stderr=subprocess.DEVNULL)
    with wave.open(str(tmp_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32).reshape(-1, 2) / 32768.0
    tmp_path.unlink(missing_ok=True)
    return audio


def smooth_fades(x, fade_in_ms=6.0, fade_out_ms=25.0):
    out = x.copy()
    n = len(out)
    if n < 4:
        return out
    fi = min(n // 3, max(1, int(fade_in_ms * 0.001 * SR)))
    fo = min(n // 2, max(1, int(fade_out_ms * 0.001 * SR)))
    in_env = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fi, dtype=np.float32)))
    out_env = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fo, dtype=np.float32)))
    if out.ndim == 2:
        out[:fi] *= in_env[:, None]
        out[-fo:] *= out_env[:, None]
    else:
        out[:fi] *= in_env
        out[-fo:] *= out_env
    return out


def fft_eq(x, hp_hz=None, lp_hz=None, hp_order=4, lp_order=4,
           bell_hz=None, bell_db=0.0, bell_q=1.2):
    n = len(x)
    if n < 8:
        return x.astype(np.float32)
    pad = min(SR, max(2048, n // 2))
    n_fft = 1 << int(np.ceil(np.log2(n + pad)))
    freqs = np.fft.rfftfreq(n_fft, 1.0 / SR)
    freqs_safe = np.maximum(freqs, 1.0)

    mag = np.ones_like(freqs, dtype=np.float32)
    if hp_hz is not None and hp_hz > 0:
        mag *= 1.0 / np.sqrt(1.0 + (hp_hz / freqs_safe) ** (2 * hp_order))
        mag[0] = 0.0
    if lp_hz is not None and lp_hz > 0:
        mag *= 1.0 / np.sqrt(1.0 + (freqs_safe / lp_hz) ** (2 * lp_order))
    if bell_hz is not None and abs(bell_db) > 0.01:
        bw = bell_hz / max(0.3, bell_q)
        shape = np.exp(-0.5 * ((freqs_safe - bell_hz) / (0.5 * bw)) ** 2)
        mag *= 10.0 ** ((bell_db * shape) / 20.0)

    if x.ndim == 2:
        out = np.empty_like(x, dtype=np.float32)
        for ch in range(x.shape[1]):
            spec = np.fft.rfft(x[:, ch], n=n_fft)
            out[:, ch] = np.fft.irfft(spec * mag, n=n_fft)[:n]
        return out
    spec = np.fft.rfft(x, n=n_fft)
    return np.fft.irfft(spec * mag, n=n_fft)[:n].astype(np.float32)


def pink_noise(n, seed_rng=None):
    r = seed_rng or rng
    white = r.standard_normal(n).astype(np.float32)
    n_fft = 1 << int(np.ceil(np.log2(n)))
    freqs = np.fft.rfftfreq(n_fft, 1.0 / SR)
    scale = 1.0 / np.sqrt(np.maximum(freqs, 25.0))
    scale[0] = 0.0
    spec = np.fft.rfft(white, n=n_fft) * scale
    pink = np.fft.irfft(spec, n=n_fft)[:n]
    pk = np.max(np.abs(pink)) + 1e-6
    return (pink / pk).astype(np.float32)


def moving_rms(x, ms=30.0):
    w = max(16, int(ms * 0.001 * SR))
    if w % 2 == 0:
        w += 1
    win = np.hanning(w).astype(np.float32)
    win /= np.sum(win)
    return np.sqrt(np.maximum(0.0, np.convolve(x * x, win, mode="same"))).astype(np.float32)


def norm_peak(x, target=0.95):
    pk = float(np.max(np.abs(x)))
    return (x * (target / pk)).astype(np.float32) if pk > 1e-6 else x.astype(np.float32)


def load_wav_mono_48k(path, max_sec=None, fade_in_ms=4.0, fade_out_ms=35.0, lp_hz=None):
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        n_new = int(round(len(arr) * SR / sr))
        arr = np.interp(np.linspace(0, len(arr) - 1, n_new), np.arange(len(arr)), arr).astype(np.float32)
    if max_sec is not None:
        arr = arr[:int(max_sec * SR)]
    if lp_hz is not None:
        arr = fft_eq(arr, lp_hz=lp_hz, lp_order=3)
    return norm_peak(smooth_fades(arr, fade_in_ms=fade_in_ms, fade_out_ms=fade_out_ms), 1.0)


def make_stereo_bed(mono, width=0.30, low_mono_hz=180.0):
    n = len(mono)
    side_noise = fft_eq(pink_noise(n), hp_hz=low_mono_hz, lp_hz=3200.0, hp_order=3, lp_order=3)
    delay = int(0.011 * SR)
    delayed = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]]) if delay < n else mono
    side = (0.65 * (delayed - mono) + 0.12 * side_noise * np.abs(mono)) * width
    return np.stack([mono + side, mono - side], axis=1).astype(np.float32)


def add_stereo(buf, t_sec, sig, gain_db=0.0, pan=0.0):
    idx0 = int(round(t_sec * SR))
    if idx0 >= len(buf):
        return
    if idx0 < 0:
        sig = sig[-idx0:]
        idx0 = 0
    n = min(len(sig), len(buf) - idx0)
    if n <= 0:
        return
    amp = 10.0 ** (gain_db / 20.0)
    pan_clamped = max(-1.0, min(1.0, pan))
    theta = (pan_clamped + 1.0) * (np.pi / 4.0)
    gl = amp * np.cos(theta) * np.sqrt(2.0) * 0.70710678
    gr = amp * np.sin(theta) * np.sqrt(2.0) * 0.70710678
    if sig.ndim == 2:
        buf[idx0:idx0 + n, 0] += sig[:n, 0] * gl
        buf[idx0:idx0 + n, 1] += sig[:n, 1] * gr
    else:
        buf[idx0:idx0 + n, 0] += sig[:n] * gl
        buf[idx0:idx0 + n, 1] += sig[:n] * gr


def measure_lufs(stereo_f32):
    raw = np.clip(stereo_f32, -1.0, 1.0).astype(np.float32).tobytes()
    proc = subprocess.run([
        "ffmpeg", "-hide_banner",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
        "-af", "ebur128=peak=true", "-f", "null", "-"
    ], input=raw, capture_output=True, check=True)
    err = proc.stderr.decode("utf-8", errors="replace")
    summary = err[err.rfind("Summary:"):]
    match = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summary)
    if not match:
        raise RuntimeError(f"Could not parse LUFS from ebur128 output:\n{summary}")
    return float(match.group(1))


def load_music_bed(src_path, total_samples, start_sec=0.0, tempo=None, fade_in_ms=140.0, fade_out_ms=1600.0):
    src = Path(src_path)
    if not src.exists():
        raise FileNotFoundError(f"Missing studio music bed: {src}")

    def _run_decode(af_filter):
        cmd = ["ffmpeg", "-v", "error"]
        if start_sec > 0.0:
            cmd += ["-ss", f"{start_sec:.3f}"]
        cmd += ["-i", str(src)]
        if af_filter:
            cmd += ["-af", af_filter]
        cmd += ["-f", "f32le", "-ar", str(SR), "-ac", "2", "-"]
        return subprocess.run(cmd, capture_output=True, check=True).stdout

    if tempo is not None:
        try:
            raw = _run_decode(f"rubberband=tempo={tempo}:pitchq=quality:transients=crisp")
        except subprocess.CalledProcessError:
            raw = _run_decode(f"atempo={tempo}")
    else:
        raw = _run_decode(None)

    bed = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()
    if len(bed) >= total_samples:
        bed = bed[:total_samples]
    else:
        pad = np.zeros((total_samples - len(bed), 2), dtype=np.float32)
        bed = np.concatenate([bed, pad], axis=0)

    bed = fft_eq(bed, hp_hz=45.0, hp_order=3, bell_hz=2300.0, bell_db=-2.8, bell_q=0.9)
    return smooth_fades(bed, fade_in_ms=fade_in_ms, fade_out_ms=fade_out_ms)


# ==============================================================================
# 1. VOICEOVER ASSEMBLY (vo_ep12.mp3 = 57.966s + 0.35s + vo_outro_cta.mp3 -> 61.20s)
# ==============================================================================
if not vo_mp3.exists():
    raise FileNotFoundError(f"Missing main VO: {vo_mp3}")
if not vo_outro_mp3.exists():
    raise FileNotFoundError(f"Missing mandatory Outro CTA VO: {vo_outro_mp3}")

vo_main = decode_wav_48k_stereo(vo_mp3, vo_wav)
vo_main = smooth_fades(vo_main, fade_in_ms=6.0, fade_out_ms=14.0)

outro_start_sec = len(vo_main) / SR  # ~57.966s
target_total_sec = 61.20             # 1836 frames @ 30fps
target_total_samples = int(round(target_total_sec * SR))

vo_o = decode_wav_48k_stereo(vo_outro_mp3, vo_outro_wav)
vo_o = smooth_fades(vo_o, fade_in_ms=8.0, fade_out_ms=18.0)

main_active = np.abs(vo_main[:, 0])
main_rms = float(np.sqrt(np.mean(main_active[main_active > 0.02] ** 2))) if np.any(main_active > 0.02) else 0.1
o_active = np.abs(vo_o[:, 0])
o_rms = float(np.sqrt(np.mean(o_active[o_active > 0.02] ** 2))) if np.any(o_active > 0.02) else 0.1

pk_main = float(np.max(np.abs(vo_main)))
if pk_main > 0:
    vo_main *= (0.86 / pk_main)
    main_rms *= (0.86 / pk_main)

if o_rms > 1e-5:
    vo_o *= (main_rms / o_rms)
pk_o = float(np.max(np.abs(vo_o)))
if pk_o > 0.86:
    vo_o *= (0.86 / pk_o)

pause_before = np.zeros((int(round(0.35 * SR)), 2), dtype=np.float32)  # starts ~58.316s -> ~60.83s
rem = target_total_samples - (len(vo_main) + len(pause_before) + len(vo_o))
pause_after = np.zeros((max(0, rem), 2), dtype=np.float32)
vo = np.concatenate([vo_main, pause_before, vo_o, pause_after], axis=0)[:target_total_samples]
if len(vo) < target_total_samples:
    vo = np.concatenate([vo, np.zeros((target_total_samples - len(vo), 2), dtype=np.float32)], axis=0)

vo = fft_eq(vo, hp_hz=75.0, hp_order=3)
vo_raw_lufs = measure_lufs(vo)
vo_scale = 10.0 ** ((-15.5 - vo_raw_lufs) / 20.0)
vo_pk = float(np.max(np.abs(vo)))
if vo_pk > 0.0 and vo_pk * vo_scale > 0.92:
    vo_scale = 0.92 / vo_pk
vo = (vo * vo_scale).astype(np.float32)
vo_pre_lufs = measure_lufs(vo)

sfx = np.zeros_like(vo)
ambience = np.zeros_like(vo)


# ==============================================================================
# 2. FOREST DUSK AMBIENCE & STORY-SYNCED FOLEY / SFX SYNTHESIS
# ==============================================================================
puck_whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", 0.33, fade_in_ms=5.0, fade_out_ms=45.0, lp_hz=8200.0)
puck_air_whoosh = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", 0.31, fade_in_ms=6.0, fade_out_ms=45.0, lp_hz=7600.0)
puck_step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", 0.24, fade_in_ms=4.0, fade_out_ms=40.0, lp_hz=7600.0)


def make_gps_ping(freq=1180.0, duration=0.34):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.004, 0.0, 1.0)))
    sig = (np.sin(2.0 * np.pi * freq * t) * 0.72 +
           np.sin(2.0 * np.pi * freq * 1.5 * t) * 0.18 * np.exp(-t * 22.0)) * att * np.exp(-t * 11.5)
    return norm_peak(smooth_fades(sig, fade_in_ms=3.0, fade_out_ms=45.0), 1.0)


def make_footstep(pitch_mul=1.0, duration=0.14):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    thump = np.sin(2.0 * np.pi * (88.0 * pitch_mul) * t) * np.exp(-t * 36.0) * 0.65
    grit = fft_eq(pink_noise(n), hp_hz=420.0, lp_hz=2400.0) * np.exp(-t * 32.0) * 0.55
    return norm_peak(smooth_fades(thump + grit, fade_in_ms=3.0, fade_out_ms=28.0), 1.0)


def make_fog_whoosh(duration=0.75):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.4
    air = fft_eq(pink_noise(n), hp_hz=180.0, lp_hz=1350.0, hp_order=3, lp_order=3) * env
    return norm_peak(smooth_fades(air, fade_in_ms=25.0, fade_out_ms=90.0), 1.0)


def make_sun_chime(duration=0.70):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.3
    chord = (np.sin(2.0 * np.pi * 587.33 * t) * 0.48 +
             np.sin(2.0 * np.pi * 739.99 * t) * 0.38 +
             np.sin(2.0 * np.pi * 880.00 * t) * 0.32) * env
    return norm_peak(smooth_fades(chord, fade_in_ms=16.0, fade_out_ms=95.0), 1.0)


def make_drift_tick(freq=640.0, duration=0.14):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    sig = np.sin(2.0 * np.pi * freq * t) * np.exp(-t * 44.0) * 0.78
    return norm_peak(smooth_fades(sig, fade_in_ms=2.0, fade_out_ms=24.0), 1.0)


def make_flashlight_click(duration=0.10):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    c1 = np.sin(2.0 * np.pi * 1650.0 * t) * np.exp(-t * 85.0) * 0.7
    t2 = np.maximum(0.0, t - 0.022)
    c2 = (t >= 0.022) * np.sin(2.0 * np.pi * 2450.0 * t2) * np.exp(-t2 * 95.0) * 0.55
    return norm_peak(smooth_fades(c1 + c2, fade_in_ms=1.5, fade_out_ms=18.0), 1.0)


def make_whistle_blast(duration=0.26):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.018, 0.0, 1.0)))
    rel = 0.5 * (1.0 + np.cos(np.pi * np.clip((t - max(0.0, duration - 0.045)) / 0.045, 0.0, 1.0)))
    trill = 0.84 + 0.16 * np.sin(2.0 * np.pi * 32.0 * t)
    tone = (np.sin(2.0 * np.pi * 2620.0 * t) * 0.58 +
            np.sin(2.0 * np.pi * 2810.0 * t) * 0.48) * trill
    breath = fft_eq(pink_noise(n), hp_hz=950.0, lp_hz=3600.0) * 0.18
    sig = fft_eq((tone + breath) * att * rel, lp_hz=4800.0, lp_order=4)
    return norm_peak(smooth_fades(sig, fade_in_ms=10.0, fade_out_ms=35.0), 1.0)


def make_saas_pill_in(base_freq=540.0, duration=0.24):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.005, 0.0, 1.0)))
    env = np.exp(-t * 20.0) * att
    tone = (np.sin(2.0 * np.pi * base_freq * t) + 0.16 * np.sin(2.0 * np.pi * base_freq * 1.5 * t)) * env
    return norm_peak(smooth_fades(tone, fade_in_ms=3.0, fade_out_ms=40.0), 1.0)


def make_outro_follow_click(duration=0.38):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    click = np.sin(2.0 * np.pi * 1480.0 * t) * np.exp(-t * 95.0)
    t2 = np.maximum(0.0, t - 0.042)
    m2 = (t >= 0.042).astype(np.float32)
    chime = (0.7 * np.sin(2.0 * np.pi * 783.99 * t2) + 0.8 * np.sin(2.0 * np.pi * 1046.5 * t2)) * m2 * np.exp(-t2 * 14.0)
    return norm_peak(smooth_fades(0.65 * click + 0.85 * chime, fade_in_ms=2.0, fade_out_ms=42.0), 1.0)


def build_forest_ambience(total_samples):
    t = np.arange(total_samples, dtype=np.float32) / SR
    kf_t = np.array([0.0, 10.0, 18.0, 44.0, outro_start_sec, outro_start_sec + 0.4, target_total_sec], dtype=np.float32)
    kf_v = np.array([0.28, 0.34, 0.18, 0.30, 0.26, 0.0, 0.0], dtype=np.float32)
    env = (np.interp(t, kf_t, kf_v) * (0.85 + 0.15 * np.sin(2.0 * np.pi * 0.18 * t))).astype(np.float32)
    breeze = fft_eq(pink_noise(total_samples), hp_hz=150.0, lp_hz=1100.0, hp_order=3, lp_order=3)
    bed = make_stereo_bed(breeze * env, width=0.35, low_mono_hz=180.0)
    return norm_peak(smooth_fades(bed, fade_in_ms=100.0, fade_out_ms=160.0), 1.0)


add_stereo(ambience, 0.0, build_forest_ambience(target_total_samples), gain_db=-32.5)

gps_hi = make_gps_ping(1180.0)
gps_lo = make_gps_ping(880.0)
fog_whoosh = make_fog_whoosh()
sun_chime = make_sun_chime()
click_senter = make_flashlight_click()
whistle = make_whistle_blast()
pill_523 = make_saas_pill_in(523.25)
pill_659 = make_saas_pill_in(659.25)
outro_click = make_outro_follow_click()

# Story-Synced Foley & SFX Choreography (EP12 Misty Pine Forest)
add_stereo(sfx, 0.15, puck_air_whoosh, gain_db=-19.5)
add_stereo(sfx, 0.35, gps_hi, gain_db=-19.0, pan=0.08)
add_stereo(sfx, 4.70, gps_lo, gain_db=-19.5, pan=-0.06)

add_stereo(sfx, 7.45, puck_air_whoosh, gain_db=-19.5)
for idx, ft in enumerate([7.85, 8.40, 8.95, 9.50]):
    add_stereo(sfx, ft, make_footstep(1.0 + (idx % 2) * 0.08), gain_db=-21.5, pan=0.05)

add_stereo(sfx, 10.35, fog_whoosh, gain_db=-20.5)
for idx, ft in enumerate([13.20, 13.75, 14.30]):
    add_stereo(sfx, ft, make_footstep(0.96 + (idx % 2) * 0.06), gain_db=-21.5, pan=-0.04)

add_stereo(sfx, 15.40, puck_step_pop, gain_db=-18.8)
add_stereo(sfx, 15.52, make_footstep(0.85), gain_db=-20.5)

add_stereo(sfx, 18.35, puck_air_whoosh, gain_db=-19.5)
add_stereo(sfx, 19.20, gps_hi, gain_db=-20.0, pan=0.10)
add_stereo(sfx, 23.85, sun_chime, gain_db=-20.5)

add_stereo(sfx, 27.45, puck_whoosh_thump, gain_db=-19.0)
add_stereo(sfx, 29.20, gps_lo, gain_db=-19.5)

for idx, dt in enumerate([32.40, 33.40, 34.40]):
    add_stereo(sfx, dt, make_drift_tick(620.0 - idx * 35.0), gain_db=-20.5, pan=0.08)

add_stereo(sfx, 35.85, pill_659, gain_db=-19.2)
add_stereo(sfx, 39.00, fog_whoosh, gain_db=-20.5)
for idx, dt in enumerate([40.40, 41.30, 42.30]):
    add_stereo(sfx, dt, make_drift_tick(580.0 - idx * 40.0), gain_db=-21.0, pan=-0.08)

add_stereo(sfx, 44.35, puck_air_whoosh, gain_db=-19.2)
add_stereo(sfx, 47.00, puck_step_pop, gain_db=-19.5)
add_stereo(sfx, 51.48, click_senter, gain_db=-17.5, pan=-0.05)

# 3 Crisp Universal SAR Whistle Blasts (S15)
for idx, wt in enumerate([52.75, 53.25, 53.75]):
    add_stereo(sfx, wt, whistle, gain_db=-17.5, pan=0.06)

add_stereo(sfx, 55.60, puck_step_pop, gain_db=-20.0)

# Compact Outro Triple-Wipe + Follow Click
add_stereo(sfx, outro_start_sec + 0.12, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, outro_start_sec + 0.55, pill_523, gain_db=-18.5)
add_stereo(sfx, outro_start_sec + 0.95, pill_659, gain_db=-18.2)
add_stereo(sfx, outro_start_sec + 1.85, outro_click, gain_db=-16.6)


# ==============================================================================
# 3. SIDECHAIN DUCKING & TWO-PASS -14 LUFS LOUDNESS MASTERING
# ==============================================================================
def compute_sidechain_gain(vo_stereo, max_duck=0.42, thresh=0.080,
                           lookahead_ms=16.0, attack_ms=22.0, release_ms=210.0):
    n = len(vo_stereo)
    mono_abs = 0.5 * (np.abs(vo_stereo[:, 0]) + np.abs(vo_stereo[:, 1]))
    pre = moving_rms(mono_abs, ms=24.0)
    la_samples = int(lookahead_ms * 0.001 * SR)
    pre_la = np.concatenate([pre[la_samples:], np.zeros(la_samples, dtype=np.float32)]) if 0 < la_samples < n else pre
    det_in = np.maximum(pre, pre_la)
    step = 48
    ctrl_rate = SR / step
    det_ctrl = det_in[::step]
    a_att = float(np.exp(-1.0 / max(1.0, attack_ms * 0.001 * ctrl_rate)))
    a_rel = float(np.exp(-1.0 / max(1.0, release_ms * 0.001 * ctrl_rate)))
    env_ctrl = np.empty(len(det_ctrl), dtype=np.float32)
    cur = 0.0
    for i, v in enumerate(det_ctrl):
        vf = float(v)
        cur = (a_att if vf > cur else a_rel) * cur + (1.0 - (a_att if vf > cur else a_rel)) * vf
        env_ctrl[i] = cur
    env = np.interp(np.arange(n, dtype=np.float32), np.arange(len(det_ctrl), dtype=np.float32) * step, env_ctrl).astype(np.float32)
    ratio = np.clip(env / thresh, 0.0, 1.5)
    soft_curve = np.tanh(ratio * 1.15) / np.tanh(1.5 * 1.15)
    return (1.0 - max_duck * soft_curve).astype(np.float32)


duck_sfx = compute_sidechain_gain(vo, max_duck=0.34, thresh=0.082, attack_ms=18.0, release_ms=165.0)
duck_amb = compute_sidechain_gain(vo, max_duck=0.50, thresh=0.065, attack_ms=24.0, release_ms=240.0)

sfx_ducked = sfx.copy()
sfx_ducked[:, 0] *= duck_sfx
sfx_ducked[:, 1] *= duck_sfx

amb_ducked = ambience.copy()
amb_ducked[:, 0] *= duck_amb
amb_ducked[:, 1] *= duck_amb


def render_master(bgm_bed, bgm_target_lufs, out_wav_path, out_mp3_path):
    raw_bgm_lufs = measure_lufs(bgm_bed)
    bgm_track = (bgm_bed * (10.0 ** ((bgm_target_lufs - raw_bgm_lufs) / 20.0))).astype(np.float32)
    duck_bgm = compute_sidechain_gain(
        vo, max_duck=0.44, thresh=0.065, lookahead_ms=22.0, attack_ms=35.0, release_ms=320.0
    )
    bgm_ducked = bgm_track.copy()
    bgm_ducked[:, 0] *= duck_bgm
    bgm_ducked[:, 1] *= duck_bgm

    unducked_lufs = measure_lufs(bgm_track)
    ducked_lufs = measure_lufs(bgm_ducked)

    master = vo + sfx_ducked + bgm_ducked + amb_ducked
    master = smooth_fades(master, fade_in_ms=12.0, fade_out_ms=80.0)
    master_i16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)

    tmp_raw = ROOT / "temp_ep12_raw_mix.wav"
    with wave.open(str(tmp_raw), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(master_i16.tobytes())

    try:
        pass1 = subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_raw),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json",
            "-f", "null", "-"
        ], capture_output=True, text=True, check=True)
        m = re.search(r"\{[\s\S]*\}", pass1.stderr)
        if not m:
            raise RuntimeError("Could not parse loudnorm pass1 stats")
        stats = json.loads(m.group(0))

        subprocess.run([
            "ffmpeg", "-y", "-i", str(tmp_raw),
            "-af", (
                f"loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:"
                f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
                f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
                f"offset={stats['target_offset']}"
            ),
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav_path)
        ], check=True, stderr=subprocess.DEVNULL)

        subprocess.run([
            "ffmpeg", "-y", "-i", str(out_wav_path),
            "-c:a", "libmp3lame", "-b:a", "320k", str(out_mp3_path)
        ], check=True, stderr=subprocess.DEVNULL)

        ebur = subprocess.run([
            "ffmpeg", "-hide_banner", "-i", str(out_mp3_path),
            "-af", "ebur128=peak=true", "-f", "null", "-"
        ], capture_output=True, text=True, check=True).stderr
        summary = ebur[ebur.rfind("Summary:"):]
        metrics = " | ".join(line.strip() for line in summary.splitlines() if any(k in line for k in ("I:", "LRA:", "Peak:")))

        print(f"Built 48kHz EP12 master audio: {Path(out_mp3_path).name} (+ {Path(out_wav_path).name})")
        print(f"  pre-mix LUFS -> vo={vo_pre_lufs:.2f}, bgm_unducked={unducked_lufs:.2f}, bgm_ducked={ducked_lufs:.2f}")
        print(f"  outro_start={outro_start_sec:.3f}s, outro_cta_vo={outro_start_sec + 0.35:.3f}s, total={target_total_sec:.2f}s")
        print(f"  final -> {metrics}")
    finally:
        tmp_raw.unlink(missing_ok=True)


bgm_bed = load_music_bed(
    studio_music, target_total_samples,
    start_sec=2.2, tempo=None, fade_in_ms=140.0, fade_out_ms=1600.0
)
render_master(bgm_bed, -23.5, out_wav, out_mp3)
