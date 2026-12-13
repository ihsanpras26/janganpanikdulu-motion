import json
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep22.mp3"
vo_outro_mp3 = ROOT / "vo_outro_cta.mp3"
vo_wav = ROOT / "temp_vo_ep22_48k.wav"
vo_outro_wav = ROOT / "temp_vo_outro_ep22_48k.wav"
out_wav = ROOT / "audio_ep22_master.wav"
out_mp3 = ROOT / "audio_ep22_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
rng = np.random.default_rng(2222)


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
    side_noise = fft_eq(pink_noise(n), hp_hz=low_mono_hz, lp_hz=3400.0, hp_order=3, lp_order=3)
    delay = int(0.011 * SR)
    delayed = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]]) if delay < n else mono
    side = (0.62 * (delayed - mono) + 0.10 * side_noise * np.abs(mono)) * width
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


# ==============================================================================
# 1. VOICEOVER ASSEMBLY (vo_ep22.mp3 55.562s + 4.19s outro -> 59.75s = 1793f)
#    0% BGM / Zero Music — Pure VO + Mechanical Center-Stand & Shoe Foley
# ==============================================================================
if not vo_mp3.exists():
    raise FileNotFoundError(f"Missing main VO: {vo_mp3}")
if not vo_outro_mp3.exists():
    raise FileNotFoundError(f"Missing mandatory Outro CTA VO: {vo_outro_mp3}")

vo_main = decode_wav_48k_stereo(vo_mp3, vo_wav)
vo_main = smooth_fades(vo_main, fade_in_ms=6.0, fade_out_ms=14.0)

outro_start_sec = len(vo_main) / SR  # ~55.562s
outro_dur_sec = 4.19
target_total_sec = round(outro_start_sec + outro_dur_sec, 2)  # 59.75s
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
rem = target_total_samples - (len(vo_main) + len(pause_before) + len(vo_o))
pause_after = np.zeros((max(0, rem), 2), dtype=np.float32)
vo = np.concatenate([vo_main, pause_before, vo_o, pause_after], axis=0)[:target_total_samples]
if len(vo) < target_total_samples:
    vo = np.concatenate([vo, np.zeros((target_total_samples - len(vo), 2), dtype=np.float32)], axis=0)

vo = fft_eq(vo, hp_hz=75.0, hp_order=3)
vo_raw_lufs = measure_lufs(vo)
vo_scale = 10.0 ** ((-14.8 - vo_raw_lufs) / 20.0)
vo_pk = float(np.max(np.abs(vo)))
if vo_pk > 0.0 and vo_pk * vo_scale > 0.92:
    vo_scale = 0.92 / vo_pk
vo = (vo * vo_scale).astype(np.float32)

sfx = np.zeros_like(vo)
ambience = np.zeros_like(vo)


# ==============================================================================
# 2. REALISTIC MECHANICAL CENTER-STAND, SHOE & SUSPENSION FOLEY (NO BGM!)
# ==============================================================================
puck_whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", 0.30, fade_in_ms=5.0, fade_out_ms=42.0, lp_hz=7800.0)
puck_air_whoosh = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", 0.28, fade_in_ms=6.0, fade_out_ms=42.0, lp_hz=7200.0)
puck_step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", 0.22, fade_in_ms=4.0, fade_out_ms=36.0, lp_hz=7400.0)
puck_mech_snap = load_wav_mono_48k(puck_dir / "puck_mech_snap.wav", 0.25, fade_in_ms=3.0, fade_out_ms=38.0, lp_hz=8200.0)
puck_heavy_thud = load_wav_mono_48k(puck_dir / "puck_heavy_thud.wav", 0.32, fade_in_ms=4.0, fade_out_ms=48.0, lp_hz=5600.0)


def make_tire_scuff_creak(duration=0.95):
    """Strained scooter rear suspension creak + tire rubber scuff on asphalt."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = np.sin(np.pi * u) ** 0.75
    scuff = fft_eq(pink_noise(n), hp_hz=260.0, lp_hz=2400.0) * env * 0.55
    f_creak = 190.0 + 48.0 * np.sin(u * np.pi * 2.2)
    creak = np.sin(2.0 * np.pi * np.cumsum(f_creak) / SR) * np.exp(-np.abs(u - 0.45) * 4.0) * 0.40
    return norm_peak(smooth_fades(scuff + creak, fade_in_ms=20.0, fade_out_ms=70.0), 1.0)


def make_handlebar_straighten(duration=0.42):
    """Clean fork/steering stem straightening + palm grip settle."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    env = np.sin(np.pi * (t / duration)) ** 0.8
    swish = fft_eq(pink_noise(n), hp_hz=320.0, lp_hz=2800.0) * env * 0.50
    clunk = np.sin(2.0 * np.pi * 240.0 * np.maximum(0.0, t - 0.18)) * (t >= 0.18) * np.exp(-np.maximum(0.0, t - 0.18) * 52.0) * 0.65
    return norm_peak(smooth_fades(swish + clunk, fade_in_ms=10.0, fade_out_ms=50.0), 1.0)


def make_dual_foot_asphalt_tap():
    """Crisp KLIK-TAP! Both steel center-stand feet touching asphalt simultaneously."""
    dur = 0.28
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    # Initial steel contact ring + solid asphalt thump
    tap1 = (
        np.sin(2.0 * np.pi * 165.0 * t) * np.exp(-t * 48.0) * 0.75 +
        np.sin(2.0 * np.pi * 920.0 * t) * np.exp(-t * 95.0) * 0.45 +
        np.sin(2.0 * np.pi * 2180.0 * t) * np.exp(-t * 140.0) * 0.30 +
        fft_eq(pink_noise(n), hp_hz=900.0, lp_hz=6200.0) * np.exp(-t * 110.0) * 0.45
    )
    # Tight 28ms micro-settle echo of second foot pad
    t2 = np.maximum(0.0, t - 0.028)
    m2 = (t >= 0.028).astype(np.float32)
    tap2 = (
        np.sin(2.0 * np.pi * 175.0 * t2) * np.exp(-t2 * 54.0) * 0.55 +
        np.sin(2.0 * np.pi * 1040.0 * t2) * np.exp(-t2 * 110.0) * 0.35
    ) * m2
    return norm_peak(smooth_fades(tap1 + tap2, fade_in_ms=1.5, fade_out_ms=42.0), 1.0)


def make_spring_step_press(duration=0.72):
    """Sneaker sole gripping steel pedal + helical return spring stretching under weight."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = np.sin(np.pi * u) ** 0.7
    rubber = fft_eq(pink_noise(n), hp_hz=320.0, lp_hz=2600.0) * env * 0.55
    spring_f = 420.0 + 340.0 * u
    spring = (
        np.sin(2.0 * np.pi * np.cumsum(spring_f) / SR) * 0.35 +
        np.sin(2.0 * np.pi * np.cumsum(spring_f * 2.1) / SR) * 0.16
    ) * env
    return norm_peak(smooth_fades(rubber + spring, fade_in_ms=12.0, fade_out_ms=60.0), 1.0)


def make_stand_lock_klang():
    """Satisfying heavy steel KLANG! as center stand snaps past over-center stop and rear tire lifts."""
    dur = 0.52
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
    impact = (
        np.sin(2.0 * np.pi * 118.0 * t) * np.exp(-t * 28.0) * 0.85 +
        np.sin(2.0 * np.pi * 340.0 * t) * np.exp(-t * 36.0) * 0.50 +
        np.sin(2.0 * np.pi * 1240.0 * t) * np.exp(-t * 52.0) * 0.42 +
        np.sin(2.0 * np.pi * 2460.0 * t) * np.exp(-t * 74.0) * 0.28 +
        fft_eq(pink_noise(n), hp_hz=600.0, lp_hz=7600.0) * np.exp(-t * 90.0) * 0.55
    )
    # Subtle second tire suspension settle thud 90ms later
    t2 = np.maximum(0.0, t - 0.095)
    m2 = (t >= 0.095).astype(np.float32)
    settle = np.sin(2.0 * np.pi * 92.0 * t2) * np.exp(-t2 * 32.0) * 0.40 * m2
    return norm_peak(smooth_fades(impact + settle, fade_in_ms=1.5, fade_out_ms=70.0), 1.0)


def make_saas_pill_in(base_freq=540.0, duration=0.22):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.005, 0.0, 1.0)))
    env = np.exp(-t * 21.0) * att
    tone = (np.sin(2.0 * np.pi * base_freq * t) + 0.16 * np.sin(2.0 * np.pi * base_freq * 1.5 * t)) * env
    return norm_peak(smooth_fades(tone, fade_in_ms=3.0, fade_out_ms=36.0), 1.0)


def make_outro_follow_click(duration=0.38):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    click = np.sin(2.0 * np.pi * 1480.0 * t) * np.exp(-t * 95.0)
    t2 = np.maximum(0.0, t - 0.042)
    m2 = (t >= 0.042).astype(np.float32)
    chime = (0.7 * np.sin(2.0 * np.pi * 783.99 * t2) + 0.8 * np.sin(2.0 * np.pi * 1046.5 * t2)) * m2 * np.exp(-t2 * 14.0)
    return norm_peak(smooth_fades(0.65 * click + 0.85 * chime, fade_in_ms=2.0, fade_out_ms=42.0), 1.0)


def build_daylight_parking_ambience(total_samples):
    """Very subtle natural outdoor parking lot air/distant traffic bed (ZERO BGM!)."""
    t = np.arange(total_samples, dtype=np.float32) / SR
    kf_t = np.array([0.0, 15.8, 16.5, 24.0, 24.5, 44.0, 44.6, 53.0, 53.6, outro_start_sec, target_total_sec], dtype=np.float32)
    kf_v = np.array([0.48, 0.45, 0.04, 0.04, 0.46, 0.46, 0.10, 0.10, 0.45, 0.0, 0.0], dtype=np.float32)
    env = np.interp(t, kf_t, kf_v).astype(np.float32)
    air = fft_eq(pink_noise(total_samples), hp_hz=260.0, lp_hz=3200.0, hp_order=3, lp_order=3) * 0.55
    low = fft_eq(pink_noise(total_samples), hp_hz=65.0, lp_hz=260.0, hp_order=3, lp_order=3) * 0.35
    bed = make_stereo_bed((air + low) * env, width=0.36, low_mono_hz=150.0)
    return norm_peak(smooth_fades(bed, fade_in_ms=50.0, fade_out_ms=110.0), 1.0)


add_stereo(ambience, 0.0, build_daylight_parking_ambience(target_total_samples), gain_db=-33.0)

tire_scuff = make_tire_scuff_creak(0.95)
bar_straight = make_handlebar_straighten(0.42)
dual_tap = make_dual_foot_asphalt_tap()
spring_press = make_spring_step_press(0.72)
stand_klang = make_stand_lock_klang()
pill_523 = make_saas_pill_in(523.25)
pill_659 = make_saas_pill_in(659.25)
pill_784 = make_saas_pill_in(783.99)
outro_click = make_outro_follow_click()

# Exact 15-Scene Timestamp-Synced Foley Choreography (0% BGM!)
# S01-S04: Straining backward pull -> direction flip -> hand pull vs whole bike weight X-Ray
add_stereo(sfx, 0.08, puck_step_pop, gain_db=-19.5)
add_stereo(sfx, 2.05, tire_scuff, gain_db=-15.5, pan=-0.06)
add_stereo(sfx, 4.55, puck_mech_snap, gain_db=-16.5)
add_stereo(sfx, 8.55, tire_scuff, gain_db=-16.5, pan=0.06)
add_stereo(sfx, 12.15, puck_whoosh_thump, gain_db=-17.2)
add_stereo(sfx, 13.85, puck_heavy_thud, gain_db=-16.8)

# S05-S06: Underbody lever reveal -> fulcrum & pedal lever clicks
add_stereo(sfx, 16.15, puck_air_whoosh, gain_db=-17.5)
add_stereo(sfx, 19.95, puck_mech_snap, gain_db=-16.8, pan=-0.12)
add_stereo(sfx, 22.15, puck_mech_snap, gain_db=-16.5, pan=0.14)

# S07-S08: Clean stance reset -> Step 1 straighten bar & grab rail
add_stereo(sfx, 24.20, puck_step_pop, gain_db=-18.5)
add_stereo(sfx, 26.75, pill_523, gain_db=-18.0)
add_stereo(sfx, 27.60, bar_straight, gain_db=-15.2, pan=-0.10)
add_stereo(sfx, 30.20, puck_mech_snap, gain_db=-17.8, pan=0.12)

# S09: Step 2 -> slight wrong tilt then BOTH stand feet touch asphalt KLIK-TAP!
add_stereo(sfx, 31.85, pill_659, gain_db=-18.0)
add_stereo(sfx, 34.15, dual_tap, gain_db=-13.8, pan=0.0)

# S10-S11: Step 3 -> straight vertical push + spring stretch -> stand locks KLANG!
add_stereo(sfx, 36.15, pill_784, gain_db=-18.0)
add_stereo(sfx, 37.35, spring_press, gain_db=-15.0, pan=-0.04)
add_stereo(sfx, 41.35, spring_press, gain_db=-16.2, pan=0.04)
add_stereo(sfx, 43.20, stand_klang, gain_db=-12.8, pan=0.0)

# S12-S14: Contrast -> Split debate -> Hero parked finale
add_stereo(sfx, 44.35, puck_whoosh_thump, gain_db=-17.0)
add_stereo(sfx, 48.35, puck_heavy_thud, gain_db=-17.5)
add_stereo(sfx, 49.40, puck_mech_snap, gain_db=-17.0, pan=-0.22)
add_stereo(sfx, 51.30, puck_mech_snap, gain_db=-17.0, pan=0.22)
add_stereo(sfx, 53.20, puck_step_pop, gain_db=-19.0)

# S15: Mandatory Outro CTA choreography (vo_outro_cta @ outro_start_sec + 0.94s)
add_stereo(sfx, outro_start_sec + 0.12, puck_air_whoosh, gain_db=-17.8)
add_stereo(sfx, outro_start_sec + 0.45, pill_523, gain_db=-18.2)
add_stereo(sfx, outro_start_sec + 0.94, pill_659, gain_db=-18.0)
add_stereo(sfx, outro_start_sec + 2.45, outro_click, gain_db=-16.2)


# ==============================================================================
# 3. SIDECHAIN DUCKING & TWO-PASS -14 LUFS LOUDNESS MASTERING (0% BGM!)
# ==============================================================================
def compute_sidechain_gain(vo_stereo, max_duck=0.38, thresh=0.080,
                           lookahead_ms=16.0, attack_ms=20.0, release_ms=175.0):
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


duck_sfx = compute_sidechain_gain(vo, max_duck=0.32, thresh=0.085, attack_ms=16.0, release_ms=155.0)
duck_amb = compute_sidechain_gain(vo, max_duck=0.52, thresh=0.065, attack_ms=24.0, release_ms=220.0)

sfx_ducked = sfx.copy()
sfx_ducked[:, 0] *= duck_sfx
sfx_ducked[:, 1] *= duck_sfx

amb_ducked = ambience.copy()
amb_ducked[:, 0] *= duck_amb
amb_ducked[:, 1] *= duck_amb

master = vo + sfx_ducked + amb_ducked
master = smooth_fades(master, fade_in_ms=12.0, fade_out_ms=80.0)
master_i16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)

tmp_raw = ROOT / "temp_ep22_raw_mix.wav"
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
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)
    ], check=True, stderr=subprocess.DEVNULL)

    subprocess.run([
        "ffmpeg", "-y", "-i", str(out_wav),
        "-c:a", "libmp3lame", "-b:a", "320k", str(out_mp3)
    ], check=True, stderr=subprocess.DEVNULL)

    ebur = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", str(out_mp3),
        "-af", "ebur128=peak=true", "-f", "null", "-"
    ], capture_output=True, text=True, check=True).stderr
    summary = ebur[ebur.rfind("Summary:"):]
    metrics = " | ".join(line.strip() for line in summary.splitlines() if any(k in line for k in ("I:", "LRA:", "Peak:")))

    print(f"Built 48kHz EP22 master audio (NO BGM): {out_mp3.name} (+ {out_wav.name})")
    print(f"  outro_start={outro_start_sec:.3f}s, outro_cta_vo={outro_start_sec + 0.94:.3f}s, total={target_total_sec:.2f}s ({int(round(target_total_sec * 30))} frames @ 30fps)")
    print(f"  final -> {metrics}")
finally:
    tmp_raw.unlink(missing_ok=True)
