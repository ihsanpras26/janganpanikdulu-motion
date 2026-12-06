import json
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep10.mp3"
vo_outro_mp3 = ROOT / "vo_outro_cta.mp3"
vo_wav = ROOT / "temp_vo_ep10_48k.wav"
vo_outro_wav = ROOT / "temp_vo_outro_ep10_48k.wav"
raw_mix_wav = ROOT / "temp_ep10_raw_mix.wav"
out_wav = ROOT / "audio_ep10_master.wav"
out_mp3 = ROOT / "audio_ep10_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
rng = np.random.default_rng(1010)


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
# 1. VOICEOVER ASSEMBLY (+ MANDATORY vo_outro_cta.mp3 IN COMPACT 3.18s OUTRO)
# ==============================================================================
if not vo_mp3.exists():
    raise FileNotFoundError(f"Missing main VO: {vo_mp3}")
if not vo_outro_mp3.exists():
    raise FileNotFoundError(f"Missing mandatory Outro CTA VO: {vo_outro_mp3}")

vo_main = decode_wav_48k_stereo(vo_mp3, vo_wav)
vo_main = smooth_fades(vo_main, fade_in_ms=6.0, fade_out_ms=14.0)

outro_start_sec = len(vo_main) / SR  # ~69.721s
target_total_sec = 72.90  # compact 3.18s outro window (outro_start + 3.18s)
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

pause_before = np.zeros((int(round(0.35 * SR)), 2), dtype=np.float32)  # starts 70.071s -> ~72.579s
tail_samples = max(int(round(0.20 * SR)), target_total_samples - (len(vo_main) + len(pause_before) + len(vo_o)))
pause_after = np.zeros((tail_samples, 2), dtype=np.float32)
vo = np.concatenate([vo_main, pause_before, vo_o, pause_after], axis=0)[:target_total_samples]

vo = fft_eq(vo, hp_hz=75.0, hp_order=3)
vo_peak = float(np.max(np.abs(vo)))
if vo_peak > 0:
    vo *= (0.86 / vo_peak)

sfx = np.zeros_like(vo)
ambience = np.zeros_like(vo)


# ==============================================================================
# 2. EP10 AUTOMOTIVE, CO CABIN & MEDICAL X-RAY SFX SYNTHESIS
# ==============================================================================
puck_whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", 0.33, fade_in_ms=5.0, fade_out_ms=45.0, lp_hz=8500.0)
puck_air_whoosh = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", 0.31, fade_in_ms=6.0, fade_out_ms=45.0, lp_hz=8200.0)
puck_step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", 0.24, fade_in_ms=4.0, fade_out_ms=40.0, lp_hz=7800.0)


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


def make_window_motor_whirr(duration=0.72):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 0.75
    f = 240.0 + 45.0 * np.sin(np.pi * t / duration)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    motor = (np.sin(ph) * 0.55 + np.sin(2.0 * ph) * 0.25 + np.sin(4.0 * ph) * 0.10) * env
    air = fft_eq(pink_noise(n), hp_hz=600.0, lp_hz=2400.0) * env * 0.28
    click = np.sin(2 * np.pi * 1120.0 * t) * np.exp(-t * 85.0) * 0.45
    return norm_peak(smooth_fades(motor + air + click, fade_in_ms=6.0, fade_out_ms=65.0), 1.0)


def make_exhaust_seep_rumble(duration=0.95):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.3
    sub = (np.sin(2 * np.pi * 64.0 * t) * 0.65 + np.sin(2 * np.pi * 96.0 * t) * 0.30) * env
    hiss = fft_eq(pink_noise(n), hp_hz=320.0, lp_hz=1850.0, hp_order=2, lp_order=3) * env * 0.48
    return norm_peak(smooth_fades(sub + hiss, fade_in_ms=18.0, fade_out_ms=110.0), 1.0)


def make_co_lock_click(duration=0.30):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.002, 0.0, 1.0)))
    c1 = np.sin(2 * np.pi * 1680.0 * t) * np.exp(-t * 44.0) * att
    t2 = np.maximum(0.0, t - 0.042)
    c2 = np.sin(2 * np.pi * 1240.0 * t2) * np.exp(-t2 * 38.0) * (t >= 0.042) * 0.85
    thud = np.sin(2 * np.pi * 185.0 * t2) * np.exp(-t2 * 30.0) * (t >= 0.042) * 0.45
    return norm_peak(smooth_fades(c1 + c2 + thud, fade_in_ms=2.0, fade_out_ms=40.0), 1.0)


def make_dim_pulse(duration=0.80):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.4
    f = 155.0 - 52.0 * (t / duration)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    tone = (np.sin(ph) * 0.72 + np.sin(0.5 * ph) * 0.35) * env
    return norm_peak(smooth_fades(tone, fade_in_ms=20.0, fade_out_ms=90.0), 1.0)


def make_ignition_off_click(duration=0.28):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    c1 = np.sin(2 * np.pi * 2420.0 * t) * np.exp(-t * 68.0)
    t2 = np.maximum(0.0, t - 0.055)
    c2 = np.sin(2 * np.pi * 1380.0 * t2) * np.exp(-t2 * 52.0) * (t >= 0.055)
    power_down = np.sin(2 * np.pi * (420.0 - 240.0 * (t2 / 0.22)) * t2) * np.exp(-t2 * 14.0) * (t >= 0.055) * 0.65
    return norm_peak(smooth_fades(c1 + c2 + power_down, fade_in_ms=2.0, fade_out_ms=35.0), 1.0)


def make_rest_breeze_chime(duration=0.48):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * np.clip(t / duration, 0.0, 1.0)) ** 1.4
    chord = (np.sin(2 * np.pi * 523.25 * t) * 0.50 +
             np.sin(2 * np.pi * 659.25 * t) * 0.42 +
             np.sin(2 * np.pi * 783.99 * t) * 0.32) * env
    breeze = fft_eq(pink_noise(n), hp_hz=900.0, lp_hz=3600.0) * env * 0.22
    return norm_peak(smooth_fades(chord + breeze, fade_in_ms=14.0, fade_out_ms=70.0), 1.0)


def make_outro_follow_click(duration=0.38):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    click = np.sin(2.0 * np.pi * 1480.0 * t) * np.exp(-t * 95.0)
    t2 = np.maximum(0.0, t - 0.042)
    m2 = (t >= 0.042).astype(np.float32)
    chime = (0.7 * np.sin(2.0 * np.pi * 783.99 * t2) + 0.8 * np.sin(2.0 * np.pi * 1046.5 * t2)) * m2 * np.exp(-t2 * 14.0)
    return norm_peak(smooth_fades(0.65 * click + 0.85 * chime, fade_in_ms=2.0, fade_out_ms=42.0), 1.0)


def build_car_ambience_bed(total_samples):
    t = np.arange(total_samples, dtype=np.float32) / SR
    kf_t = np.array([0.0, 14.8, 15.3, 33.4, 38.2, 42.9, outro_start_sec, outro_start_sec + 0.45, target_total_sec], dtype=np.float32)
    kf_v = np.array([0.42, 0.38, 0.22, 0.36, 0.30, 0.16, 0.14, 0.00, 0.00], dtype=np.float32)
    env = np.interp(t, kf_t, kf_v).astype(np.float32)
    idle_air = fft_eq(pink_noise(total_samples), hp_hz=68.0, lp_hz=310.0, hp_order=3, lp_order=3)
    ac_fan = np.sin(2 * np.pi * 74.0 * t) * 0.14 * (t < 42.9)
    bed = make_stereo_bed((idle_air + ac_fan) * env, width=0.32, low_mono_hz=170.0)
    return norm_peak(smooth_fades(bed, fade_in_ms=70.0, fade_out_ms=130.0), 1.0)


pill_523 = make_saas_pill_in(523.25)
pill_587 = make_saas_pill_in(587.33)
pill_659 = make_saas_pill_in(659.25)
pill_784 = make_saas_pill_in(783.99)
window_whirr = make_window_motor_whirr()
exhaust_seep = make_exhaust_seep_rumble()
co_lock = make_co_lock_click()
dim_pulse = make_dim_pulse()
ignition_off = make_ignition_off_click()
rest_chime = make_rest_breeze_chime()
outro_click = make_outro_follow_click()

add_stereo(ambience, 0.0, build_car_ambience_bed(target_total_samples), gain_db=-27.0)

# ==============================================================================
# 3. 16-SCENE SFX CHOREOGRAPHY (SYNCED TO vo_ep10.mp3 TIMESTAMPS)
# ==============================================================================
# S01 (00.00 - 02.95s): Night Car Hook
add_stereo(sfx, 0.02, puck_whoosh_thump, gain_db=-18.4)
add_stereo(sfx, 0.06, pill_523, gain_db=-17.2)

# S02 (02.95 - 05.50s): Continuous Push-in + Window Drops 1-2 cm
add_stereo(sfx, 3.10, window_whirr, gain_db=-17.8, pan=-0.10)
add_stereo(sfx, 3.65, make_saas_callout_pop(620.0), gain_db=-17.6, pan=-0.12)

# S03 (05.50 - 10.30s): Smooth Orbit to Rear Exhaust + Door Seal Seep
add_stereo(sfx, 5.55, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 6.20, exhaust_seep, gain_db=-18.6, pan=-0.06)
add_stereo(sfx, 7.15, make_saas_callout_pop(640.0), gain_db=-17.4, pan=-0.08)

# S04 (10.30 - 15.05s): Cabin CO vs Freon AC + Subtle Switch Focus
add_stereo(sfx, 10.35, puck_whoosh_thump, gain_db=-18.4)
add_stereo(sfx, 12.50, exhaust_seep, gain_db=-18.8, pan=0.06)
add_stereo(sfx, 12.80, make_saas_callout_pop(660.0), gain_db=-17.4, pan=0.10)

# S05 (15.05 - 19.35s): X-Ray Airway & Lungs (tanpa warna, bau & rasa)
add_stereo(sfx, 15.05, puck_whoosh_thump, gain_db=-17.4)
add_stereo(sfx, 15.22, pill_587, gain_db=-17.2)
add_stereo(sfx, 16.40, make_saas_callout_pop(650.0), gain_db=-17.6, pan=0.08)

# S06 (19.35 - 23.50s): CO Merebut Sel Darah Merah
add_stereo(sfx, 19.35, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 20.60, co_lock, gain_db=-18.0, pan=0.05)
add_stereo(sfx, 21.10, make_saas_callout_pop(680.0), gain_db=-17.4, pan=0.10)

# S07 (23.50 - 28.15s): Daya Ikat 200-250x Lebih Kuat
add_stereo(sfx, 23.50, puck_step_pop, gain_db=-18.0)
add_stereo(sfx, 24.40, make_saas_callout_pop(720.0), gain_db=-17.4, pan=-0.08)

# S08 (28.15 - 33.45s): O2 Terkunci & Otak / Jantung Kekurangan Oksigen
add_stereo(sfx, 28.15, puck_whoosh_thump, gain_db=-18.0)
add_stereo(sfx, 28.35, co_lock, gain_db=-17.4, pan=0.0)
add_stereo(sfx, 30.20, make_saas_callout_pop(620.0), gain_db=-17.6, pan=0.10)

# S09 (33.45 - 38.15s): Night Cabin Slump / Pingsan Tanpa Sadar
add_stereo(sfx, 33.50, dim_pulse, gain_db=-18.6)
add_stereo(sfx, 35.10, make_saas_callout_pop(600.0), gain_db=-17.6, pan=-0.10)

# S10 (38.15 - 42.15s): Daylight Reset - 3 Langkah Aman
add_stereo(sfx, 38.15, rest_chime, gain_db=-17.8)
add_stereo(sfx, 38.30, pill_659, gain_db=-17.0)

# S11 (42.15 - 46.95s): Langkah 1 - Matikan Mesin & AC Total
add_stereo(sfx, 42.15, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 42.32, pill_587, gain_db=-16.8)
add_stereo(sfx, 42.85, ignition_off, gain_db=-16.8, pan=0.04)
add_stereo(sfx, 43.90, make_saas_callout_pop(720.0), gain_db=-17.4, pan=0.08)

# S12 (46.95 - 51.10s): Langkah 2 - Split Buka Kaca vs Mesin Mati
add_stereo(sfx, 46.95, puck_whoosh_thump, gain_db=-17.8)
add_stereo(sfx, 47.12, pill_659, gain_db=-17.0)
add_stereo(sfx, 47.25, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 48.20, make_saas_callout_pop(660.0), gain_db=-17.5, pan=-0.10)

# S13 (51.10 - 56.20s): Langkah 3 - Parkir Terbuka & Keluar ke Musala / Rest Area
add_stereo(sfx, 51.10, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 51.25, rest_chime, gain_db=-17.4)
add_stereo(sfx, 51.38, pill_784, gain_db=-17.0)
add_stereo(sfx, 52.80, make_saas_callout_pop(740.0), gain_db=-17.4, pan=0.10)

# S14 (56.20 - 62.65s): Contrast Split (Bukan Dingin AC vs Asap Knalpot CO)
add_stereo(sfx, 56.20, puck_whoosh_thump, gain_db=-17.8)
add_stereo(sfx, 56.95, make_saas_callout_pop(640.0), gain_db=-17.6, pan=-0.12)
add_stereo(sfx, 59.35, make_saas_callout_pop(760.0), gain_db=-17.4, pan=0.12)

# S15 (62.65 - 69.72s): Hero CTA Komen & Sign-Off "Jadi... jangan panik dulu."
add_stereo(sfx, 62.65, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 62.80, pill_659, gain_db=-17.2)
add_stereo(sfx, 67.25, puck_step_pop, gain_db=-18.8)

# S16 (69.72 - 72.90s): Compact 3.18s Outro CTA + vo_outro_cta.mp3
add_stereo(sfx, outro_start_sec + 0.12, puck_air_whoosh, gain_db=-17.6)
add_stereo(sfx, outro_start_sec + 0.55, pill_587, gain_db=-18.2)
add_stereo(sfx, outro_start_sec + 0.95, pill_659, gain_db=-18.0)
add_stereo(sfx, outro_start_sec + 1.85, outro_click, gain_db=-16.4)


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
master = smooth_fades(master, fade_in_ms=12.0, fade_out_ms=65.0)
master_i16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)

with wave.open(str(raw_mix_wav), "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(master_i16.tobytes())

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
print(f"Built 48kHz EP10 master audio: {out_wav}")
print(f"  outro_start={outro_start_sec:.3f}s, outro_cta_vo={outro_start_sec + 0.35:.3f}s, total={target_total_sec:.2f}s")
print("  " + " | ".join(line.strip() for line in summary.splitlines() if any(k in line for k in ("I:", "LRA:", "Peak:"))))
