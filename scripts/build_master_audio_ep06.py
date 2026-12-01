import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep06.mp3"
vo_wav = ROOT / "temp_vo_ep06_48k.wav"
out_wav = ROOT / "audio_ep06_master.wav"
out_mp3 = ROOT / "audio_ep06_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
rng = np.random.default_rng(606)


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
    """Apply raised-cosine fade-in and fade-out to eliminate edge clicks."""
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
    """Zero-phase smooth Butterworth-magnitude EQ & optional peaking filter via padded RFFT."""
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
    """Generate smooth 1/f pink noise via spectral shaping."""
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
    return np.convolve(np.abs(x), win, mode="same").astype(np.float32)


def make_stereo_bed(sig, width=0.35, low_mono_hz=180.0):
    n = len(sig)
    low = fft_eq(sig, lp_hz=low_mono_hz, lp_order=3)
    side_src = pink_noise(n)
    side_src = fft_eq(side_src, hp_hz=low_mono_hz, lp_hz=3200.0, hp_order=3, lp_order=3)
    high = sig - low
    env = moving_rms(np.abs(high), ms=80.0)
    side = side_src * (env / (np.sqrt(np.mean(side_src ** 2)) + 1e-6)) * width
    l = low + high + side
    r = low + high - side
    return np.stack([l, r], axis=1).astype(np.float32)


def norm_peak(x, target=0.95):
    pk = np.max(np.abs(x)) + 1e-6
    return (x * (target / pk)).astype(np.float32)


def load_wav_mono_48k(path, max_dur=None, fade_in_ms=5.0, fade_out_ms=35.0, lp_hz=9200.0):
    tmp = ROOT / f"temp_{path.stem}_ep06_48k.wav"
    subprocess.run([
        "ffmpeg", "-y", "-i", str(path),
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)
    ], check=True, stderr=subprocess.DEVNULL)
    with wave.open(str(tmp), "rb") as wf:
        x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tmp.unlink(missing_ok=True)
    if max_dur is not None:
        m = min(len(x), int(max_dur * SR))
        x = x[:m].copy()
    x = fft_eq(x, hp_hz=45.0, lp_hz=lp_hz, hp_order=2, lp_order=3)
    x = smooth_fades(x, fade_in_ms=fade_in_ms, fade_out_ms=fade_out_ms)
    return norm_peak(x, 1.0)


def add_stereo(buf, start_sec, sig, gain_db=-19.0, pan=0.0):
    idx0 = int(round(start_sec * SR))
    if idx0 >= len(buf) or idx0 < 0:
        return
    n = min(len(sig), len(buf) - idx0)
    if n <= 0:
        return
    amp = 10.0 ** (gain_db / 20.0)
    pan_clamped = float(np.clip(pan, -1.0, 1.0))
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
# 1. VOICEOVER ASSEMBLY (vo_ep06.mp3 = 76.121s + 4.19s Outro = 80.31s)
# ==============================================================================
vo_main = decode_wav_48k_stereo(vo_mp3, vo_wav)
vo_main = smooth_fades(vo_main, fade_in_ms=6.0, fade_out_ms=14.0)

outro_start_sec = len(vo_main) / SR  # ~76.121s
target_total_sec = round(outro_start_sec + 4.19, 2)  # 80.31s
target_total_samples = int(round(target_total_sec * SR))

pad = np.zeros((max(0, target_total_samples - len(vo_main)), 2), dtype=np.float32)
vo = np.concatenate([vo_main, pad], axis=0)[:target_total_samples]

vo = fft_eq(vo, hp_hz=75.0, hp_order=3)
vo_peak = np.max(np.abs(vo))
if vo_peak > 0:
    vo *= (0.86 / vo_peak)

sfx = np.zeros_like(vo)
ambience = np.zeros_like(vo)

# ==============================================================================
# 2. CLEANED @puckermanefacts SAMPLES
# ==============================================================================
puck_whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", 0.33, fade_in_ms=5.0, fade_out_ms=45.0, lp_hz=8500.0)
puck_air_whoosh = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", 0.31, fade_in_ms=6.0, fade_out_ms=45.0, lp_hz=8200.0)
puck_step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", 0.24, fade_in_ms=4.0, fade_out_ms=40.0, lp_hz=7800.0)
puck_mech_snap = load_wav_mono_48k(puck_dir / "puck_mech_snap.wav", 0.34, fade_in_ms=4.0, fade_out_ms=45.0, lp_hz=7200.0)
puck_heavy_thud = load_wav_mono_48k(puck_dir / "puck_heavy_thud.wav", 0.38, fade_in_ms=5.0, fade_out_ms=50.0, lp_hz=7500.0)


# ==============================================================================
# 3. STUDIO SYNTHESIZED UI & EP06 CHEMISTRY / BATHROOM / AIRWAY FOLEY
# ==============================================================================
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

    out = 0.22 * air_sig + 0.72 * tone1 + 0.85 * tone2
    out = fft_eq(out, hp_hz=180.0, lp_hz=5800.0, hp_order=2, lp_order=3)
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

    out = 0.28 * tick + 0.92 * pop
    out = fft_eq(out, hp_hz=180.0, lp_hz=5400.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=3.5, fade_out_ms=35.0), 1.0)


def make_saas_callout_out(freq=520.0, duration=0.12):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    f = freq * (1.0 - 0.24 * (1.0 - np.exp(-t * 60.0)))
    phase = 2.0 * np.pi * np.cumsum(f) / SR
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.004, 0.0, 1.0)))
    env = np.exp(-t * 34.0) * att
    out = np.sin(phase) * env
    out = fft_eq(out, hp_hz=160.0, lp_hz=4500.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=3.5, fade_out_ms=30.0), 1.0)


def make_chemical_fizz(duration=1.35):
    """Effervescent chemical pouring & bubbly Cl2 release fizz."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = (np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.75) * np.exp(-u * 0.55)
    hiss = fft_eq(pink_noise(n), hp_hz=1400.0, lp_hz=6800.0, hp_order=3, lp_order=3)
    body = fft_eq(pink_noise(n), hp_hz=260.0, lp_hz=1100.0, hp_order=2, lp_order=3)
    # Sparkling micro-bubble pops
    bubbles = np.zeros(n, dtype=np.float32)
    for _ in range(38):
        pos = int(rng.uniform(0.04, duration - 0.08) * SR)
        blen = int(0.025 * SR)
        if pos + blen < n:
            tb = np.linspace(0.0, 0.025, blen, endpoint=False, dtype=np.float32)
            bf = rng.uniform(550.0, 1450.0) * (1.0 + 0.45 * tb / 0.025)
            ph = 2.0 * np.pi * np.cumsum(bf) / SR
            bubbles[pos:pos + blen] += np.sin(ph) * np.exp(-tb * 140.0) * 0.45
    out = (0.65 * norm_peak(hiss, 1.0) + 0.35 * norm_peak(body, 1.0) + 0.40 * bubbles) * env
    out = fft_eq(out, hp_hz=180.0, lp_hz=6500.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=18.0, fade_out_ms=110.0), 1.0)


def make_chlorine_hiss(duration=1.20):
    """Heavy low-mid toxic gas plume release hiss with subtle sub weight."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = np.sin(np.pi * u) ** 0.9
    hiss = fft_eq(pink_noise(n), hp_hz=650.0, lp_hz=4400.0, hp_order=3, lp_order=3)
    sub = np.sin(2.0 * np.pi * (82.0 - 24.0 * u) * t) * 0.30
    out = (0.80 * norm_peak(hiss, 1.0) + sub) * env
    return norm_peak(smooth_fades(out, fade_in_ms=22.0, fade_out_ms=110.0), 1.0)


def make_acid_sizzle(duration=0.95):
    """Sharp chemical reaction sizzle when Cl2 meets lung moisture -> HCl."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = np.exp(-t * 2.2) * (1.0 - np.exp(-t * 45.0))
    sizz = fft_eq(pink_noise(n), hp_hz=1800.0, lp_hz=7200.0, hp_order=3, lp_order=3)
    mod = 0.65 + 0.35 * np.sin(2.0 * np.pi * 16.0 * t)
    warm = np.sin(2.0 * np.pi * (145.0 - 35.0 * u) * t) * 0.28 * np.exp(-t * 4.5)
    out = (0.78 * norm_peak(sizz, 1.0) * mod + warm) * env
    return norm_peak(smooth_fades(out, fade_in_ms=8.0, fade_out_ms=95.0), 1.0)


def make_door_breeze(duration=1.15):
    """Crisp bathroom door swing latch followed by refreshing outdoor breeze rush."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    # Latch click
    att = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.003, 0.0, 1.0)))
    latch = att * (np.sin(2.0 * np.pi * 780.0 * t) * np.exp(-t * 85.0) +
                   0.7 * np.sin(2.0 * np.pi * 195.0 * t) * np.exp(-t * 40.0))
    # Smooth fresh air rush
    tb = np.maximum(0.0, t - 0.07)
    mb = (t >= 0.07).astype(np.float32)
    u = np.clip(tb / (duration - 0.07), 0.0, 1.0)
    breeze_env = mb * (np.sin(np.pi * u) ** 1.15)
    breeze = fft_eq(pink_noise(n), hp_hz=280.0, lp_hz=2800.0, hp_order=2, lp_order=3)
    out = 0.62 * latch + 0.85 * norm_peak(breeze, 1.0) * breeze_env
    return norm_peak(smooth_fades(out, fade_in_ms=4.0, fade_out_ms=100.0), 1.0)


def make_faucet_rinse(duration=1.80):
    """Clean continuous running tap water for 15-minute eye rinse."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    u = t / duration
    env = np.minimum(1.0, u / 0.14) * np.minimum(1.0, (1.0 - u) / 0.22)
    stream = fft_eq(pink_noise(n), hp_hz=580.0, lp_hz=4800.0, hp_order=3, lp_order=3)
    shimmer = 0.72 + 0.28 * np.sin(2.0 * np.pi * 11.5 * t) * np.sin(2.0 * np.pi * 4.3 * t)
    out = norm_peak(stream, 1.0) * shimmer * env
    return norm_peak(smooth_fades(out, fade_in_ms=25.0, fade_out_ms=120.0), 1.0)


def make_igd_chime(duration=0.55):
    """Calm authoritative medical double-pulse chime for IGD callout."""
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att1 = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.008, 0.0, 1.0)))
    n1 = np.sin(2.0 * np.pi * 659.25 * t) * att1 * np.exp(-t * 12.0) * (t < 0.22)
    t2 = np.maximum(0.0, t - 0.16)
    m2 = (t >= 0.16).astype(np.float32)
    att2 = 0.5 * (1.0 - np.cos(np.pi * np.clip(t2 / 0.008, 0.0, 1.0)))
    n2 = m2 * np.sin(2.0 * np.pi * 880.00 * t2) * att2 * np.exp(-t2 * 9.5)
    out = fft_eq(0.75 * n1 + 0.90 * n2, hp_hz=200.0, lp_hz=4200.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=5.0, fade_out_ms=70.0), 1.0)


def make_error_buzz_soft(duration=0.28):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att1 = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.008, 0.0, 1.0)))
    t1 = np.sin(2.0 * np.pi * 310.0 * t) * att1 * np.exp(-t * 16.0) * (t < 0.14)
    ts = np.maximum(0.0, t - 0.11)
    ms = (t >= 0.11).astype(np.float32)
    att2 = 0.5 * (1.0 - np.cos(np.pi * np.clip(ts / 0.008, 0.0, 1.0)))
    t2 = ms * np.sin(2.0 * np.pi * 225.0 * ts) * att2 * np.exp(-ts * 15.0)
    out = fft_eq(0.75 * t1 + 0.85 * t2, hp_hz=110.0, lp_hz=1800.0, hp_order=2, lp_order=3)
    return norm_peak(smooth_fades(out, fade_in_ms=6.0, fade_out_ms=45.0), 1.0)


def make_outro_follow_click(duration=0.45):
    n = int(duration * SR)
    t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float32)
    att_c = 0.5 * (1.0 - np.cos(np.pi * np.clip(t / 0.0035, 0.0, 1.0)))
    f_click = 440.0 * np.exp(-t * 45.0) + 165.0
    ph_c = 2.0 * np.pi * np.cumsum(f_click) / SR
    click = np.sin(ph_c) * att_c * np.exp(-t * 58.0)

    tc = np.maximum(0.0, t - 0.018)
    mc = (t >= 0.018).astype(np.float32)
    att_b = 0.5 * (1.0 - np.cos(np.pi * np.clip(tc / 0.010, 0.0, 1.0)))
    bloom = mc * att_b * (
        0.65 * np.sin(2.0 * np.pi * 587.33 * tc) * np.exp(-tc * 11.0) +
        0.48 * np.sin(2.0 * np.pi * 880.00 * tc) * np.exp(-tc * 14.0)
    )
    out = 0.58 * click + 0.85 * bloom
    out = fft_eq(out, hp_hz=120.0, lp_hz=4400.0, hp_order=2, lp_order=4)
    return norm_peak(smooth_fades(out, fade_in_ms=4.0, fade_out_ms=85.0), 1.0)


# ==============================================================================
# 4. BATHROOM ROOM-TONE -> X-RAY STUDIO -> FRESH AIR AMBIENCE BED (80.31s)
# ==============================================================================
def build_ep06_ambience_bed(total_samples):
    t = np.arange(total_samples, dtype=np.float32) / SR
    kf_t = np.array([
        0.00, 3.70, 7.70, 13.20, 27.55, 32.52, 43.38,
        48.80, 60.52, 70.30, outro_start_sec,
        outro_start_sec + 0.60, target_total_sec
    ], dtype=np.float32)
    kf_v = np.array([
        0.38, 0.22, 0.42, 0.16, 0.36, 0.16, 0.30,
        0.46, 0.20, 0.28, 0.14,
        0.00, 0.00
    ], dtype=np.float32)
    env = np.interp(t, kf_t, kf_v).astype(np.float32)
    w = int(0.14 * SR) | 1
    win = np.hanning(w).astype(np.float32)
    win /= np.sum(win)
    env = np.convolve(env, win, mode="same").astype(np.float32)

    low_room = fft_eq(pink_noise(total_samples), hp_hz=70.0, lp_hz=260.0, hp_order=3, lp_order=3)
    air_bed = fft_eq(
        pink_noise(total_samples), hp_hz=360.0, lp_hz=2100.0, hp_order=3, lp_order=4,
        bell_hz=1600.0, bell_db=-4.5, bell_q=1.1
    )
    mono = (0.45 * low_room + 0.55 * air_bed) * env
    bed = make_stereo_bed(mono, width=0.34, low_mono_hz=180.0)
    bed = smooth_fades(bed, fade_in_ms=90.0, fade_out_ms=140.0)
    return norm_peak(bed, 1.0)


pill_523 = make_saas_pill_in(523.25)
pill_587 = make_saas_pill_in(587.33)
pill_659 = make_saas_pill_in(659.25)
pill_784 = make_saas_pill_in(783.99)
callout_out_520 = make_saas_callout_out(520.0)
callout_out_587 = make_saas_callout_out(587.33)
chem_fizz = make_chemical_fizz(1.35)
cl2_hiss = make_chlorine_hiss(1.20)
acid_sizz = make_acid_sizzle(0.95)
door_breeze = make_door_breeze(1.15)
faucet_rinse = make_faucet_rinse(1.80)
igd_chime = make_igd_chime(0.55)
err_buzz = make_error_buzz_soft(0.28)
outro_click = make_outro_follow_click(0.45)

ambience_bed = build_ep06_ambience_bed(target_total_samples)
add_stereo(ambience, 0.0, ambience_bed, gain_db=-27.0, pan=0.0)

# ==============================================================================
# 5. 20-SCENE SFX CHOREOGRAPHY (EP06 — 80.31s, OUTRO 76.121s)
# ==============================================================================

# S01 (00.00 - 03.72s): Hook — "KLORIN 2,5x / LEBIH BERAT!"
add_stereo(sfx, 0.02, puck_whoosh_thump, gain_db=-18.5)
add_stereo(sfx, 0.06, pill_523, gain_db=-17.2)

# S02 (03.72 - 07.72s): Flash Tease X-Ray Paru-Paru Terbakar
add_stereo(sfx, 3.72, puck_whoosh_thump, gain_db=-17.6)
add_stereo(sfx, 4.45, cl2_hiss, gain_db=-18.5)
add_stereo(sfx, 5.55, acid_sizz, gain_db=-18.0)
add_stereo(sfx, 5.70, make_saas_callout_pop(620.0), gain_db=-17.6, pan=0.08)
add_stereo(sfx, 7.45, callout_out_520, gain_db=-22.5)

# S03 (07.72 - 13.20s): Micro-Scenario — Jongkok Nyikat, Pintu Ketutup, Tuang Dua-duanya
add_stereo(sfx, 7.72, puck_air_whoosh, gain_db=-18.5)
add_stereo(sfx, 10.00, puck_mech_snap, gain_db=-19.5, pan=-0.10)
add_stereo(sfx, 10.95, chem_fizz, gain_db=-17.8, pan=0.06)
add_stereo(sfx, 10.25, make_saas_callout_pop(640.0), gain_db=-17.6, pan=-0.10)
add_stereo(sfx, 12.90, callout_out_520, gain_db=-22.5)

# S04 (13.20 - 18.50s): INTERRUPT ~0:13 -> Studio Macro Botol NaOCl + HCl
add_stereo(sfx, 13.20, puck_whoosh_thump, gain_db=-17.0)
add_stereo(sfx, 13.32, pill_587, gain_db=-17.0)
add_stereo(sfx, 14.05, make_saas_callout_pop(660.0), gain_db=-17.6, pan=-0.12)
add_stereo(sfx, 16.20, make_saas_callout_pop(690.0), gain_db=-17.6, pan=0.12)
add_stereo(sfx, 18.22, callout_out_587, gain_db=-22.5)

# S05A (18.50 - 21.40s): Reaksi Cairan Bertemu -> Lepas Gas Klorin Cl2
add_stereo(sfx, 18.50, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 18.65, pill_659, gain_db=-17.2)
add_stereo(sfx, 18.85, chem_fizz, gain_db=-16.8)
add_stereo(sfx, 19.80, make_saas_callout_pop(640.0), gain_db=-17.4, pan=0.08)
add_stereo(sfx, 21.18, callout_out_520, gain_db=-22.5)

# S05B (21.40 - 23.65s): Zat Senjata Kimia + Hazard Emblem
add_stereo(sfx, 21.40, puck_heavy_thud, gain_db=-17.6)
add_stereo(sfx, 21.55, cl2_hiss, gain_db=-18.2)
add_stereo(sfx, 21.75, make_saas_callout_pop(600.0), gain_db=-17.4, pan=-0.08)
add_stereo(sfx, 23.42, callout_out_520, gain_db=-22.5)

# S06 (23.65 - 27.55s): Split-View Massa Jenis 2,5x Lebih Berat dari Udara
add_stereo(sfx, 23.65, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 23.80, pill_784, gain_db=-17.0)
add_stereo(sfx, 24.95, puck_heavy_thud, gain_db=-18.2, pan=0.12)
add_stereo(sfx, 25.10, make_saas_callout_pop(700.0), gain_db=-17.5, pan=-0.12)
add_stereo(sfx, 25.60, make_saas_callout_pop(620.0), gain_db=-17.4, pan=0.12)
add_stereo(sfx, 27.28, callout_out_587, gain_db=-22.5)

# S07 (27.55 - 32.52s): Cutaway Kamar Mandi — Ventilasi Atas Kosong, Cl2 Ngumpul Setinggi Wajah
add_stereo(sfx, 27.55, puck_whoosh_thump, gain_db=-17.8)
add_stereo(sfx, 27.70, pill_659, gain_db=-17.4)
add_stereo(sfx, 28.10, make_saas_callout_pop(740.0), gain_db=-17.6, pan=-0.10)
add_stereo(sfx, 29.75, cl2_hiss, gain_db=-18.2)
add_stereo(sfx, 29.95, make_saas_callout_pop(610.0), gain_db=-17.4, pan=0.10)
add_stereo(sfx, 32.25, callout_out_520, gain_db=-22.5)

# S08 (32.52 - 37.82s): Extreme Macro Paru-Paru — Cl2 + Air -> Asam Klorida HCl
add_stereo(sfx, 32.52, puck_whoosh_thump, gain_db=-17.4)
add_stereo(sfx, 32.68, pill_587, gain_db=-17.0)
add_stereo(sfx, 35.65, acid_sizz, gain_db=-17.2)
add_stereo(sfx, 35.85, make_saas_callout_pop(650.0), gain_db=-17.4, pan=0.08)
add_stereo(sfx, 37.55, callout_out_520, gain_db=-22.5)

# S09 (37.82 - 43.38s): Saluran Napas Terbakar + Dada Sesak + Paru Terisi Cairan
add_stereo(sfx, 37.82, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 37.98, pill_659, gain_db=-17.2)
add_stereo(sfx, 38.30, acid_sizz, gain_db=-17.8)
add_stereo(sfx, 38.60, make_saas_callout_pop(620.0), gain_db=-17.5, pan=-0.10)
add_stereo(sfx, 41.60, make_saas_callout_pop(600.0), gain_db=-17.4, pan=0.10)
add_stereo(sfx, 43.08, callout_out_520, gain_db=-22.5)

# S10 (43.38 - 46.62s): Hero Reset Cerah — 3 Langkah Ini
add_stereo(sfx, 43.38, puck_air_whoosh, gain_db=-17.6)
add_stereo(sfx, 43.55, pill_659, gain_db=-16.8)
add_stereo(sfx, 43.65, puck_step_pop, gain_db=-18.4)

# S11A (46.62 - 48.80s): Langkah 1A — Jangan Disiram Dulu (X pada Gayung)
add_stereo(sfx, 46.62, pill_587, gain_db=-16.8)
add_stereo(sfx, 46.70, puck_step_pop, gain_db=-18.2)
add_stereo(sfx, 47.45, err_buzz, gain_db=-20.2)
add_stereo(sfx, 47.65, make_saas_callout_pop(640.0), gain_db=-17.4, pan=0.08)
add_stereo(sfx, 48.60, callout_out_520, gain_db=-22.5)

# S11B (48.80 - 51.95s): Langkah 1B — Tahan Napas & Keluar ke Udara Segar
add_stereo(sfx, 48.80, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 49.85, door_breeze, gain_db=-17.5, pan=-0.06)
add_stereo(sfx, 50.10, make_saas_callout_pop(760.0), gain_db=-17.2, pan=-0.08)
add_stereo(sfx, 51.72, callout_out_587, gain_db=-22.5)

# S12 (51.95 - 56.70s): Langkah 2 — Buka Pintu dari Luar & Larang Orang Lain Masuk
add_stereo(sfx, 51.95, puck_whoosh_thump, gain_db=-18.0)
add_stereo(sfx, 52.05, pill_659, gain_db=-16.8)
add_stereo(sfx, 52.12, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 52.85, door_breeze, gain_db=-17.2, pan=0.06)
add_stereo(sfx, 53.20, make_saas_callout_pop(760.0), gain_db=-17.3, pan=-0.10)
add_stereo(sfx, 55.15, make_saas_callout_pop(650.0), gain_db=-17.4, pan=0.10)
add_stereo(sfx, 56.45, callout_out_587, gain_db=-22.5)

# S13 (56.70 - 60.52s): Langkah 3A — Mata Perih -> Bilas Air Mengalir 15 Menit
add_stereo(sfx, 56.70, puck_air_whoosh, gain_db=-18.0)
add_stereo(sfx, 56.80, pill_784, gain_db=-16.8)
add_stereo(sfx, 56.88, puck_step_pop, gain_db=-18.4)
add_stereo(sfx, 58.35, faucet_rinse, gain_db=-17.8)
add_stereo(sfx, 58.65, make_saas_callout_pop(780.0), gain_db=-17.2, pan=0.08)
add_stereo(sfx, 60.28, callout_out_587, gain_db=-22.5)

# S14 (60.52 - 65.20s): Langkah 3B — Dada Sesak -> Segera ke IGD (Delayed Pulmonary Edema)
add_stereo(sfx, 60.52, puck_whoosh_thump, gain_db=-17.8)
add_stereo(sfx, 60.68, pill_784, gain_db=-17.0)
add_stereo(sfx, 61.65, igd_chime, gain_db=-17.2)
add_stereo(sfx, 62.95, make_saas_callout_pop(650.0), gain_db=-17.4, pan=0.08)
add_stereo(sfx, 64.95, callout_out_520, gain_db=-22.5)

# S15 (65.20 - 70.30s): Contrast Payoff — Bukan Pembersihnya, Tapi Dua Cairan yang Dicampur Sendiri
add_stereo(sfx, 65.20, puck_whoosh_thump, gain_db=-18.0)
add_stereo(sfx, 65.85, make_saas_callout_pop(760.0), gain_db=-17.4, pan=-0.12)
add_stereo(sfx, 67.85, chem_fizz, gain_db=-18.5, pan=0.12)
add_stereo(sfx, 68.15, make_saas_callout_pop(640.0), gain_db=-17.3, pan=0.12)
add_stereo(sfx, 70.05, callout_out_520, gain_db=-22.5)

# S16 (70.30 - 73.65s): CTA Komen — Hero Close-Up Mas Raka
add_stereo(sfx, 70.30, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 70.42, pill_659, gain_db=-17.4)
add_stereo(sfx, 72.55, puck_step_pop, gain_db=-18.8)

# S17 (73.65 - 76.12s): Sign-Off — "Jadi... jangan panik dulu."
add_stereo(sfx, 73.65, puck_air_whoosh, gain_db=-18.2)
add_stereo(sfx, 73.85, puck_step_pop, gain_db=-19.0)

# S18 (76.121 - 80.31s): Standard Brand Outro CTA (4.19s)
add_stereo(sfx, outro_start_sec + 0.45, puck_air_whoosh, gain_db=-17.6)
add_stereo(sfx, outro_start_sec + 1.05, pill_587, gain_db=-17.2)
add_stereo(sfx, outro_start_sec + 1.30, puck_step_pop, gain_db=-17.8)
add_stereo(sfx, outro_start_sec + 1.75, pill_659, gain_db=-17.0)
add_stereo(sfx, outro_start_sec + 2.73, outro_click, gain_db=-15.8)


# ==============================================================================
# 6. TRANSPARENT VO SIDECHAIN DUCKING, LIMITER & MASTER EXPORT
# ==============================================================================
def compute_sidechain_gain(vo_stereo, max_duck=0.38, thresh=0.085,
                           lookahead_ms=14.0, attack_ms=18.0, release_ms=165.0):
    n = len(vo_stereo)
    mono_abs = 0.5 * (np.abs(vo_stereo[:, 0]) + np.abs(vo_stereo[:, 1]))

    pre = moving_rms(mono_abs, ms=22.0)
    la_samples = int(lookahead_ms * 0.001 * SR)
    if la_samples > 0 and la_samples < n:
        pre_la = np.concatenate([pre[la_samples:], np.zeros(la_samples, dtype=np.float32)])
        det_in = np.maximum(pre, pre_la)
    else:
        det_in = pre

    step = 48
    ctrl_rate = SR / step
    det_ctrl = det_in[::step]
    a_att = float(np.exp(-1.0 / max(1.0, attack_ms * 0.001 * ctrl_rate)))
    a_rel = float(np.exp(-1.0 / max(1.0, release_ms * 0.001 * ctrl_rate)))
    env_ctrl = np.empty(len(det_ctrl), dtype=np.float32)
    cur = 0.0
    for i, v in enumerate(det_ctrl):
        vf = float(v)
        coeff = a_att if vf > cur else a_rel
        cur = coeff * cur + (1.0 - coeff) * vf
        env_ctrl[i] = cur

    x_ctrl = np.arange(len(det_ctrl), dtype=np.float32) * step
    x_full = np.arange(n, dtype=np.float32)
    env = np.interp(x_full, x_ctrl, env_ctrl).astype(np.float32)

    ratio = np.clip(env / thresh, 0.0, 1.5)
    soft_curve = np.tanh(ratio * 1.15) / np.tanh(1.5 * 1.15)
    return (1.0 - max_duck * soft_curve).astype(np.float32)


duck_sfx = compute_sidechain_gain(vo, max_duck=0.34, thresh=0.085, attack_ms=18.0, release_ms=160.0)
duck_amb = compute_sidechain_gain(vo, max_duck=0.45, thresh=0.070, attack_ms=22.0, release_ms=220.0)

sfx[:, 0] *= duck_sfx
sfx[:, 1] *= duck_sfx
ambience[:, 0] *= duck_amb
ambience[:, 1] *= duck_amb

master = vo + sfx + ambience

ceiling = 0.89
peak = float(np.max(np.abs(master)))
if peak > ceiling:
    thresh_lim = 0.80
    over = np.maximum(0.0, np.abs(master) - thresh_lim)
    headroom = ceiling - thresh_lim
    compressed = thresh_lim + headroom * np.tanh(over / max(headroom, 1e-6))
    master = np.where(np.abs(master) > thresh_lim, np.sign(master) * compressed, master)

master = smooth_fades(master, fade_in_ms=12.0, fade_out_ms=80.0)
if np.isnan(master).any() or np.isinf(master).any():
    raise ValueError("Master audio buffer contains NaN or Inf values!")

master_i16 = np.clip(master * 32767.0, -32768, 32767).astype(np.int16)
with wave.open(str(out_wav), "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(master_i16.tobytes())

subprocess.run([
    "ffmpeg", "-y", "-i", str(out_wav),
    "-c:a", "libmp3lame", "-b:a", "320k", str(out_mp3)
], check=True, stderr=subprocess.DEVNULL)

print(
    f"Built 48kHz EP06 studio master audio: {out_wav} "
    f"(outro_start_sec={outro_start_sec:.3f}s, total={target_total_sec:.2f}s, peak={np.max(np.abs(master)):.4f})"
)
