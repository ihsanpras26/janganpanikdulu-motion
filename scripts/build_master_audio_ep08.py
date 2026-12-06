import json
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep08.mp3"
vo_outro_mp3 = ROOT / "vo_outro_cta.mp3"
vo_wav = ROOT / "temp_vo_ep08_48k.wav"
vo_outro_wav = ROOT / "temp_vo_outro_ep08_48k.wav"
raw_mix_wav = ROOT / "temp_ep08_raw_mix.wav"
out_wav = ROOT / "audio_ep08_master.wav"
out_mp3 = ROOT / "audio_ep08_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
rng = np.random.default_rng(808)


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


def make_stereo_bed(mono, width=0.35, low_mono_hz=180.0):
    n = len(mono)
    side_noise = fft_eq(pink_noise(n), hp_hz=low_mono_hz, lp_hz=3200.0, hp_order=3, lp_order=3)
    delay = int(0.011 * SR)
    delayed = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]]) if delay < n else mono
    side = (0.65 * (delayed - mono) + 0.15 * side_noise * np.abs(mono)) * width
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


# ==============================================================================
# 1. VOICEOVER ASSEMBLY (+ MANDATORY vo_outro_cta.mp3)
# ==============================================================================
if not vo_mp3.exists():
    raise FileNotFoundError(f"Missing main VO: {vo_mp3}")
if not vo_outro_mp3.exists():
    raise FileNotFoundError(f"Missing mandatory Outro CTA VO: {vo_outro_mp3}")

vo_main = decode_wav_48k_stereo(vo_mp3, vo_wav)
vo_main = smooth_fades(vo_main, fade_in_ms=6.0, fade_out_ms=14.0)

outro_start_sec = len(vo_main) / SR  # ~67.082s
target_total_sec = round(outro_start_sec + 4.19, 2)  # 71.27s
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

pause_before = np.zeros((int(round(0.94 * SR)), 2), dtype=np.float32)
tail_samples = max(int(round(0.35 * SR)), target_total_samples - (len(vo_main) + len(pause_before) + len(vo_o)))
pause_after = np.zeros((tail_samples, 2), dtype=np.float32)
vo = np.concatenate([vo_main, pause_before, vo_o, pause_after], axis=0)[:target_total_samples]

vo = fft_eq(vo, hp_hz=75.0, hp_order=3)
vo_peak = float(np.max(np.abs(vo)))
if vo_peak > 0:
    vo *= (0.86 / vo_peak)

sfx = np.zeros_like(vo)
ambience = np.zeros_like(vo)


# ==============================================================================
# 2. BRANDED & EP08 THEMATIC SFX SYNTHESIS
# ==============================================================================
puck_whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", 0.33, fade_in_ms=5.0, fade_out_ms=45.0, lp_hz=8500.0)
puck_air_whoosh = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", 0.31, fade_in_ms=6.0, fade_out_ms=45.0, lp_hz=8200.0)
puck_step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", 0.24, fade_in_ms=4.0, fade_out_ms=40.0, lp_hz=7800.0)
puck_mech_snap = load_wav_mono_48k(puck_dir / "puck_mech_snap.wav", 0.34, fade_in_ms=4.0, fade_out_ms=45.0, lp_hz=7200.0)


def make_saas_pill_in(base_freq=540.0, duration=0.26):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    air = fft_eq(pink_noise(n), hp_hz=420.0, lp_hz=2600.0, hp_order=3, lp_order=3)
    air_env = (np.maximum(0.0, np.sin(np.pi * np.clip(t / 0.11, 0.0, 1.0))) ** 1.8) * (t < 0.11)
    air_sig = norm_peak(air * air_env, 1.0)
    att1 = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.005, 0.0, 1.0)))
    env1 = np.exp(-t * 22.0) * att1
    f1 = base_freq * (1.0 + 0.14 * np.exp(-t * 75.0))
    p1 = 2.0 * np.pi * np.cumsum(f1) / SR
    tone1 = (np.sin(p1) + 0.16 * np.sin(2.0 * p1) * np.exp(-t * 42.0)) * env1
    t2 = np.maximum(0.0, t - 0.036)
    mask2 = (t >= 0.036).astype(np.float32)
    att2 = 0.5 * (1.0 - np.cos(np.pi * np.clip(t2 / 0.005, 0.0, 1.0)))
    env2 = mask2 * np.exp(-t2 * 19.0) * att2
    f2 = (base_freq * 1.498) * (1.0 + 0.10 * np.exp(-t2 * 80.0))
    p2 = 2.0 * np.pi * np.cumsum(f2) / SR
    tone2 = (np.sin(p2) + 0.14 * np.sin(2.0 * p2) * np.exp(-t2 * 48.0)) * env2
    out = fft_eq(0.22 * air_sig + 0.72 * tone1 + 0.85 * tone2, hp_hz=180.0, lp_hz=5800.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=4.0, fade_out_ms=40.0), 1.0)


def make_saas_callout_pop(freq=660.0, duration=0.18):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    tick_att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.003, 0.0, 1.0)))
    tick_env = np.exp(-t * 110.0) * tick_att
    tick = np.sin(2.0 * np.pi * 1320.0 * t) * tick_env
    tp = np.maximum(0.0, t - 0.022)
    mp = (t >= 0.022).astype(np.float32)
    f_chirp = freq * (0.82 + 0.34 * (1.0 - np.exp(-tp * 75.0)))
    phase = 2.0 * np.pi * np.cumsum(f_chirp) / SR
    pop_att = 0.5 * (1.0 - np.cos(np.pi * np.clip(tp / 0.0045, 0.0, 1.0)))
    pop_env = mp * np.exp(-tp * 26.0) * pop_att
    pop = (np.sin(phase) + 0.16 * np.sin(2.0 * phase) * np.exp(-tp * 52.0)) * pop_env
    out = fft_eq(0.28 * tick + 0.92 * pop, hp_hz=180.0, lp_hz=5400.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=3.5, fade_out_ms=35.0), 1.0)


def make_ice_clink(duration=0.35):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.002, 0.0, 1.0)))
    glass = (np.sin(2 * np.pi * 2380.0 * t) * np.exp(-t * 22.0) +
             0.6 * np.sin(2 * np.pi * 3560.0 * t) * np.exp(-t * 28.0)) * att
    t2 = np.maximum(0.0, t - 0.055)
    m2 = (t >= 0.055).astype(np.float32)
    glass2 = 0.7 * np.sin(2 * np.pi * 2680.0 * t2) * np.exp(-t2 * 24.0) * m2
    splash = fft_eq(pink_noise(n), hp_hz=1200.0, lp_hz=6000.0) * np.exp(-t * 16.0) * 0.25
    return norm_peak(smooth_fades(glass + glass2 + splash, fade_in_ms=2.0, fade_out_ms=40.0), 1.0)


def make_nerve_pulse(duration=0.38):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    freq = 440.0 + 780.0 * (1.0 - np.exp(-t * 10.0))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.4
    sig = (np.sin(phase) + 0.2 * np.sin(2.0 * phase)) * env
    return norm_peak(fft_eq(sig, hp_hz=260.0, lp_hz=4500.0), 1.0)


def make_shiver_tremor(duration=0.55):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    mod = 0.5 + 0.5 * np.sin(2.0 * np.pi * 18.0 * t)
    sub = np.sin(2.0 * np.pi * 95.0 * t) * mod
    tex = fft_eq(pink_noise(n), hp_hz=140.0, lp_hz=680.0) * mod * 0.45
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.1
    return norm_peak(smooth_fades((sub + tex) * env, fade_in_ms=15.0, fade_out_ms=60.0), 1.0)


def make_warm_shimmer(duration=0.48):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.3
    chord = (np.sin(2 * np.pi * 523.25 * t) * 0.55 +
             np.sin(2 * np.pi * 659.25 * t) * 0.45 +
             np.sin(2 * np.pi * 783.99 * t) * 0.35) * env
    breeze = fft_eq(pink_noise(n), hp_hz=450.0, lp_hz=2400.0) * env * 0.25
    return norm_peak(smooth_fades(chord + breeze, fade_in_ms=18.0, fade_out_ms=70.0), 1.0)


def make_alert_blip(duration=0.34):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    b1 = np.sin(2 * np.pi * 880.0 * t) * np.exp(-t * 28.0) * (t < 0.14)
    t2 = np.maximum(0.0, t - 0.12)
    b2 = np.sin(2 * np.pi * 1046.5 * t2) * np.exp(-t2 * 24.0) * (t >= 0.12)
    return norm_peak(smooth_fades(b1 + b2, fade_in_ms=3.0, fade_out_ms=35.0), 1.0)


def make_outro_follow_click(duration=0.42):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    click = np.sin(2.0 * np.pi * 1480.0 * t) * np.exp(-t * 95.0)
    t2 = np.maximum(0.0, t - 0.045)
    m2 = (t >= 0.045).astype(np.float32)
    chime = (0.7 * np.sin(2.0 * np.pi * 783.99 * t2) + 0.8 * np.sin(2.0 * np.pi * 1046.5 * t2)) * m2 * np.exp(-t2 * 14.0)
    return norm_peak(smooth_fades(0.65 * click + 0.85 * chime, fade_in_ms=2.0, fade_out_ms=45.0), 1.0)


def build_room_ambience_bed(total_samples):
    t = np.arange(total_samples, dtype=np.float32) / SR
    kf_t = np.array([0.0, 3.8, 35.1, 35.5, outro_start_sec, outro_start_sec + 0.65, target_total_sec], dtype=np.float32)
    kf_v = np.array([0.36, 0.26, 0.22, 0.34, 0.20, 0.00, 0.00], dtype=np.float32)
    env = np.interp(t, kf_t, kf_v).astype(np.float32)
    low_air = fft_eq(pink_noise(total_samples), hp_hz=80.0, lp_hz=340.0, hp_order=3, lp_order=3)
    bed = make_stereo_bed(low_air * env, width=0.30, low_mono_hz=180.0)
    return norm_peak(smooth_fades(bed, fade_in_ms=80.0, fade_out_ms=140.0), 1.0)


pill_523 = make_saas_pill_in(523.25)
pill_587 = make_saas_pill_in(587.33)
pill_659 = make_saas_pill_in(659.25)
pill_784 = make_saas_pill_in(783.99)
ice_clink = make_ice_clink()
nerve_pulse = make_nerve_pulse()
shiver_tremor = make_shiver_tremor()
warm_shimmer = make_warm_shimmer()
alert_blip = make_alert_blip()
outro_click = make_outro_follow_click(0.42)

add_stereo(ambience, 0.0, build_room_ambience_bed(target_total_samples), gain_db=-27.5)

# ==============================================================================
# 3. 18-SCENE SFX CHOREOGRAPHY (SYNCED TO vo_ep08.mp3 ACOUSTIC TIMESTAMPS)
# ==============================================================================
# S01 (0.00 - 3.80): Hook
add_stereo(sfx, 0.02, puck_whoosh_thump, gain_db=-18.5)
add_stereo(sfx, 0.06, pill_523, gain_db=-17.2)

# S02 (3.80 - 7.60): Flash Tease X-Ray Suhu Naik
add_stereo(sfx, 3.80, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 4.15, make_saas_callout_pop(620.0), gain_db=-17.5, pan=-0.10)

# S03 (7.60 - 13.70): Refleks Panik Ambil Es -> Tempel Dahi
add_stereo(sfx, 7.60, puck_whoosh_thump, gain_db=-18.4)
add_stereo(sfx, 11.12, ice_clink, gain_db=-18.8, pan=0.10)
add_stereo(sfx, 12.48, make_saas_callout_pop(640.0), gain_db=-17.6, pan=-0.08)

# S04 (13.70 - 16.30): Re-Hook "Loh, kok bisa air dingin bikin makin panas?"
add_stereo(sfx, 13.70, puck_whoosh_thump, gain_db=-17.4)
add_stereo(sfx, 13.85, pill_587, gain_db=-17.2)

# S05 (16.30 - 20.18): Saraf Kirim Sinyal Salah ke Otak
add_stereo(sfx, 16.30, puck_air_whoosh, gain_db=-18.4)
add_stereo(sfx, 17.50, nerve_pulse, gain_db=-19.0, pan=0.05)
add_stereo(sfx, 18.20, make_saas_callout_pop(700.0), gain_db=-17.5, pan=0.08)

# S06 (20.18 - 24.24): Hipotalamus Mode Tahan Panas
add_stereo(sfx, 20.18, puck_whoosh_thump, gain_db=-18.2)
add_stereo(sfx, 20.32, pill_587, gain_db=-17.4)
add_stereo(sfx, 21.10, make_saas_callout_pop(640.0), gain_db=-17.6, pan=-0.10)

# S07 (24.24 - 27.62): Pembuluh Darah Kulit Menyempit
add_stereo(sfx, 24.24, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 24.85, make_saas_callout_pop(620.0), gain_db=-17.6, pan=0.10)

# S08 (27.62 - 30.85): Otot Menggigil Produksi Panas Baru
add_stereo(sfx, 27.62, puck_whoosh_thump, gain_db=-18.0)
add_stereo(sfx, 28.45, shiver_tremor, gain_db=-19.2)
add_stereo(sfx, 29.05, make_saas_callout_pop(650.0), gain_db=-17.6, pan=-0.08)

# S09 (30.85 - 35.05): Jangan Selimut Tebal
add_stereo(sfx, 30.85, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 31.40, make_saas_callout_pop(620.0), gain_db=-17.6, pan=0.08)

# S10 (35.05 - 38.24): Hero Reset Terang - "Lakukan 3 langkah ini"
add_stereo(sfx, 35.05, puck_whoosh_thump, gain_db=-17.5)
add_stereo(sfx, 35.20, pill_659, gain_db=-17.0)

# S11 (38.24 - 43.00): Langkah 1A - Kompres Air Hangat Kuku -> Vasodilatasi
add_stereo(sfx, 38.24, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 38.38, pill_587, gain_db=-16.8)
add_stereo(sfx, 38.50, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 39.25, warm_shimmer, gain_db=-19.0)
add_stereo(sfx, 40.30, make_saas_callout_pop(740.0), gain_db=-17.2, pan=0.10)

# S12 (43.00 - 46.86): Langkah 1B - Ketiak & Selangkangan 10-15 Menit
add_stereo(sfx, 43.00, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 43.14, pill_659, gain_db=-16.8)
add_stereo(sfx, 43.26, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 43.95, make_saas_callout_pop(760.0), gain_db=-17.4, pan=-0.10)

# S13 (46.86 - 50.94): Langkah 2 - Baju Tipis & Minum Air/ASI
add_stereo(sfx, 46.86, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 47.00, pill_784, gain_db=-16.8)
add_stereo(sfx, 47.12, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 48.10, make_saas_callout_pop(740.0), gain_db=-17.4, pan=0.08)

# S14 (50.94 - 56.24): Langkah 3 - Tanda Bahaya IGD
add_stereo(sfx, 50.94, puck_whoosh_thump, gain_db=-17.8)
add_stereo(sfx, 51.08, pill_784, gain_db=-17.0)
add_stereo(sfx, 51.20, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 54.60, alert_blip, gain_db=-19.0)
add_stereo(sfx, 54.90, make_saas_callout_pop(700.0), gain_db=-17.4, pan=-0.08)

# S15 (56.24 - 61.14): Split Comparison
add_stereo(sfx, 56.24, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 56.70, make_saas_callout_pop(650.0), gain_db=-17.6, pan=-0.12)
add_stereo(sfx, 59.10, make_saas_callout_pop(760.0), gain_db=-17.6, pan=0.12)

# S16 (61.14 - 64.56): Hero Close-Up CTA Komen
add_stereo(sfx, 61.14, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 61.28, pill_659, gain_db=-17.4)

# S17 (64.56 - 67.08): Sign-Off "Jadi... jangan panik dulu."
add_stereo(sfx, 64.56, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 64.70, puck_step_pop, gain_db=-19.0)

# S18 (67.08 - 71.27): Outro CTA + vo_outro_cta.mp3 ("Follow dulu, biar nggak panikan!")
add_stereo(sfx, outro_start_sec + 0.45, puck_air_whoosh, gain_db=-17.6)
add_stereo(sfx, outro_start_sec + 1.05, pill_587, gain_db=-18.2)
add_stereo(sfx, outro_start_sec + 1.30, puck_step_pop, gain_db=-18.5)
add_stereo(sfx, outro_start_sec + 1.75, pill_659, gain_db=-18.0)
add_stereo(sfx, outro_start_sec + 2.73, outro_click, gain_db=-16.4)


# ==============================================================================
# 4. SIDECHAIN DUCKING & TWO-PASS -14 LUFS LOUDNESS MASTERING
# ==============================================================================
def compute_sidechain_gain(vo_stereo, max_duck=0.38, thresh=0.085,
                           lookahead_ms=14.0, attack_ms=18.0, release_ms=165.0):
    n = len(vo_stereo)
    mono_abs = 0.5 * (np.abs(vo_stereo[:, 0]) + np.abs(vo_stereo[:, 1]))
    pre = moving_rms(mono_abs, ms=22.0)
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


duck_sfx = compute_sidechain_gain(vo, max_duck=0.38, thresh=0.080, attack_ms=18.0, release_ms=165.0)
duck_amb = compute_sidechain_gain(vo, max_duck=0.48, thresh=0.065, attack_ms=22.0, release_ms=220.0)

sfx[:, 0] *= duck_sfx
sfx[:, 1] *= duck_sfx
ambience[:, 0] *= duck_amb
ambience[:, 1] *= duck_amb

master = vo + sfx + ambience
master = smooth_fades(master, fade_in_ms=12.0, fade_out_ms=80.0)
master_i16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)

with wave.open(str(raw_mix_wav), "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(master_i16.tobytes())

# Two-pass loudnorm to lock -14.0 LUFS & True Peak <= -1.5 dBFS
pass1 = subprocess.run([
    "ffmpeg", "-y", "-i", str(raw_mix_wav),
    "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json",
    "-f", "null", "-"
], capture_output=True, text=True, check=True)
m = re.search(r"\{[\s\S]*\}", pass1.stderr)
if not m:
    raise RuntimeError("Could not parse loudnorm pass1 stats")
stats = json.loads(m.group(0))

subprocess.run([
    "ffmpeg", "-y", "-i", str(raw_mix_wav),
    "-af", (
        f"loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    ),
    "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)
], check=True, stderr=subprocess.DEVNULL)

raw_mix_wav.unlink(missing_ok=True)
subprocess.run([
    "ffmpeg", "-y", "-i", str(out_wav),
    "-c:a", "libmp3lame", "-b:a", "320k", str(out_mp3)
], check=True, stderr=subprocess.DEVNULL)

ebur = subprocess.run([
    "ffmpeg", "-hide_banner", "-i", str(out_wav),
    "-af", "ebur128=peak=true", "-f", "null", "-"
], capture_output=True, text=True, check=True).stderr
summary = ebur[ebur.rfind("Summary:"):]
print(f"Built 48kHz EP08 master audio: {out_wav}")
print(f"  outro_start={outro_start_sec:.3f}s, outro_cta_vo={outro_start_sec + 0.94:.3f}s, total={target_total_sec:.2f}s")
print("  " + " | ".join(line.strip() for line in summary.splitlines() if any(k in line for k in ("I:", "LRA:", "Peak:"))))
