import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep19.mp3"
vo_wav = ROOT / "temp_vo_ep19_48k.wav"
out_wav = ROOT / "audio_ep19_master.wav"
out_mp3 = ROOT / "audio_ep19_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
DURATION = 124.00  # 122.20s VO + 1.80s clean settle
rng = np.random.default_rng(1919)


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


def apply_cosine_mute_gate(buf, t_start, t_end, fade_ms=25.0):
    """Smoothly mute a breath/throat-clear window without shifting timeline duration."""
    i0 = max(0, int(round(t_start * SR)))
    i1 = min(len(buf), int(round(t_end * SR)))
    if i1 <= i0:
        return buf
    fn = min((i1 - i0) // 2, max(1, int(fade_ms * 0.001 * SR)))
    env = np.zeros(i1 - i0, dtype=np.float32)
    env[:fn] = 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fn, dtype=np.float32)))
    env[-fn:] = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fn, dtype=np.float32)))
    if buf.ndim == 2:
        buf[i0:i1] *= env[:, None]
    else:
        buf[i0:i1] *= env
    return buf


def load_wav_mono_48k(path, max_sec=None, fade_in_ms=3.0, fade_out_ms=30.0):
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
    return smooth_fades(arr, fade_in_ms, fade_out_ms)


def fft_eq(x, hp_hz=None, lp_hz=None, hp_order=4, lp_order=4, bell_hz=None, bell_db=0.0, bell_q=1.2):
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


def pink_noise(n):
    white = rng.standard_normal(n).astype(np.float32)
    n_fft = 1 << int(np.ceil(np.log2(n)))
    freqs = np.fft.rfftfreq(n_fft, 1.0 / SR)
    scale = 1.0 / np.sqrt(np.maximum(freqs, 25.0))
    scale[0] = 0.0
    pink = np.fft.irfft(np.fft.rfft(white, n=n_fft) * scale, n=n_fft)[:n]
    return (pink / (np.max(np.abs(pink)) + 1e-6)).astype(np.float32)


def norm_peak(x, target=0.92):
    pk = float(np.max(np.abs(x)))
    return (x * (target / pk)).astype(np.float32) if pk > 1e-6 else x.astype(np.float32)


def add_mono(buf, clip, t_sec, gain=1.0, pan=0.0):
    i0 = int(round(t_sec * SR))
    if i0 >= len(buf) or len(clip) == 0:
        return
    if i0 < 0:
        clip = clip[-i0:]
        i0 = 0
    n = min(len(clip), len(buf) - i0)
    if n <= 0:
        return
    ang = (pan * 0.5 + 0.5) * (np.pi * 0.5)
    buf[i0:i0 + n, 0] += clip[:n] * (np.cos(ang) * gain)
    buf[i0:i0 + n, 1] += clip[:n] * (np.sin(ang) * gain)


def sfx_ngiung_whine(dur=2.4, f_start=920.0, f_end=560.0):
    """Harmonic descending gear whine resembling worn final-gear deceleration."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    freq = f_start + (f_end - f_start) * (t / dur) ** 0.85
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    tone = (
        0.58 * np.sin(phase)
        + 0.28 * np.sin(2.0 * phase + 0.4)
        + 0.14 * np.sin(3.0 * phase)
    )
    grit = fft_eq(pink_noise(n), hp_hz=900, lp_hz=3200) * 0.22
    env = np.sin(np.pi * (t / dur)) ** 0.65
    return smooth_fades(norm_peak((tone + grit) * env), 140.0, 320.0)


def sfx_wrench_clink(dur=0.28):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    c1 = np.exp(-t * 36.0) * (np.sin(2 * np.pi * 1940 * t) + 0.65 * np.sin(2 * np.pi * 3420 * t))
    c2 = np.exp(-np.maximum(0.0, t - 0.048) * 48.0) * np.where(t > 0.048, np.sin(2 * np.pi * 2680 * t), 0.0)
    return smooth_fades(norm_peak(c1 + 0.6 * c2), 2.0, 40.0)


def sfx_gear_grind(dur=4.0):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    base = fft_eq(pink_noise(n), hp_hz=450, lp_hz=3800)
    pulse = 0.55 + 0.45 * np.sin(2 * np.pi * 16.0 * t)
    metal = 0.28 * np.sin(2 * np.pi * 1120 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 9.0 * t))
    env = np.sin(np.pi * (t / dur)) ** 0.55
    return smooth_fades(norm_peak((base * pulse + metal) * env), 140.0, 260.0)


def sfx_oil_drain_glitter(dur=4.8):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    bolt = np.exp(-t * 55.0) * (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1920 * t))
    flow = fft_eq(pink_noise(n), hp_hz=280, lp_hz=2400)
    pour_env = np.maximum(0.0, np.sin(np.pi * np.clip((t - 0.12) / (dur - 0.15), 0.0, 1.0))) ** 0.7
    glug = 0.68 + 0.32 * np.sin(2 * np.pi * 3.1 * t)
    shimmer = np.zeros(n, dtype=np.float32)
    for k in range(14):
        idx = int((0.45 + k * 0.28) * SR)
        cl = int(0.07 * SR)
        if idx + cl < n:
            lt = np.linspace(0, 0.07, cl, dtype=np.float32)
            shimmer[idx:idx + cl] += np.exp(-lt * 65.0) * np.sin(2 * np.pi * (3200 + (k % 4) * 420) * lt) * 0.25
    return smooth_fades(norm_peak(bolt * 0.7 + flow * pour_env * glug + shimmer), 15.0, 280.0)


def sfx_gear_snap_lock(dur=0.65):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    snap = np.exp(-t * 44.0) * (np.sin(2 * np.pi * 1650 * t) + 0.8 * np.sin(2 * np.pi * 3100 * t))
    thud = np.exp(-np.maximum(0.0, t - 0.05) * 26.0) * np.where(t > 0.05, np.sin(2 * np.pi * 115 * t), 0.0)
    noise = fft_eq(pink_noise(n), hp_hz=220, lp_hz=2800) * np.exp(-t * 28.0) * 0.6
    return smooth_fades(norm_peak(snap + thud * 1.1 + noise), 2.0, 80.0)


def sfx_flood_water(dur=3.8):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    splash = fft_eq(pink_noise(n), hp_hz=320, lp_hz=4200)
    slosh = 0.60 + 0.40 * np.sin(2 * np.pi * 2.2 * t)
    env = np.sin(np.pi * (t / dur)) ** 0.65
    return smooth_fades(norm_peak(splash * slosh * env), 160.0, 260.0)


def sfx_steam_jet(dur=2.8):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    hiss = fft_eq(pink_noise(n), hp_hz=1200, lp_hz=8500)
    env = np.sin(np.pi * (t / dur)) ** 0.55
    return smooth_fades(norm_peak(hiss * env), 120.0, 240.0)


def sfx_ui_tick(freq=1040.0, dur=0.10):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.04 * t)) * np.exp(-t * 38.0)
    return smooth_fades(norm_peak(sig), 2.0, 22.0)


def sfx_clean_chime(dur=0.62):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = (
        0.55 * np.sin(2 * np.pi * 587.33 * t) * np.exp(-t * 5.2)
        + 0.45 * np.sin(2 * np.pi * 880.00 * t) * np.exp(-t * 6.0)
        + 0.25 * np.sin(2 * np.pi * 1174.66 * t) * np.exp(-t * 7.5)
    )
    return smooth_fades(norm_peak(sig), 5.0, 120.0)


def main():
    vo = decode_wav_48k_stereo(vo_mp3, vo_wav)
    vo = fft_eq(vo, hp_hz=75.0, lp_hz=15500.0, bell_hz=3200.0, bell_db=1.2, bell_q=1.4)
    # Remove throat-clear ("ehem") at 104.18s - 104.80s cleanly without shifting timestamps
    apply_cosine_mute_gate(vo, 104.18, 104.80, fade_ms=25.0)

    total_samples = int(round(DURATION * SR))
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    nv = min(len(vo), total_samples)
    mix[:nv] += vo[:nv] * 0.96

    whoosh_air = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", max_sec=0.52)
    whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", max_sec=0.52)
    mech_snap = load_wav_mono_48k(puck_dir / "puck_mech_snap.wav", max_sec=0.38)
    step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", max_sec=0.32)
    heavy_thud = load_wav_mono_48k(puck_dir / "puck_heavy_thud.wav", max_sec=0.42)

    sfx = np.zeros((total_samples, 2), dtype=np.float32)

    # World 0 (0.00-14.55s): Workshop hook
    add_mono(sfx, sfx_wrench_clink(), 0.25, gain=0.14, pan=-0.15)
    add_mono(sfx, sfx_ngiung_whine(2.3, 940.0, 580.0), 4.10, gain=0.085, pan=0.08)
    add_mono(sfx, sfx_wrench_clink(), 6.55, gain=0.11, pan=0.15)
    add_mono(sfx, step_pop, 9.20, gain=0.12, pan=0.0)

    # World 1 (14.55-22.45s): X-Ray Dual Oil Anatomy
    add_mono(sfx, whoosh_air, 14.55, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_ui_tick(960.0), 18.00, gain=0.11, pan=-0.12)
    add_mono(sfx, sfx_ui_tick(1140.0), 19.35, gain=0.11, pan=0.12)

    # World 2 (22.45-42.30s): CAD Gear Overhaul & Metal Shavings
    add_mono(sfx, whoosh_thump, 22.45, gain=0.15, pan=0.0)
    add_mono(sfx, mech_snap, 26.50, gain=0.12, pan=0.0)
    add_mono(sfx, sfx_gear_grind(4.0), 31.80, gain=0.095, pan=0.0)
    add_mono(sfx, sfx_oil_drain_glitter(4.8), 36.45, gain=0.125, pan=0.0)

    # World 3A (42.30-48.00s): Asphalt Road Coasting Ngiung
    add_mono(sfx, whoosh_air, 42.30, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_ngiung_whine(3.4, 960.0, 540.0), 43.00, gain=0.090, pan=0.0)

    # World 2 Return (48.00-56.85s): New Oil Fails + Gear Snap Wheel Lock
    add_mono(sfx, whoosh_thump, 48.00, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_oil_drain_glitter(2.8), 50.20, gain=0.10, pan=-0.05)
    add_mono(sfx, sfx_gear_snap_lock(), 53.40, gain=0.15, pan=0.0)
    add_mono(sfx, heavy_thud, 55.10, gain=0.13, pan=0.0)

    # World 3B (56.85-74.55s): Overcast Flood, Breather Hose, Steam & Kopi Susu
    add_mono(sfx, whoosh_air, 56.85, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_flood_water(3.8), 64.20, gain=0.105, pan=-0.10)
    add_mono(sfx, sfx_steam_jet(2.8), 66.30, gain=0.095, pan=0.12)
    add_mono(sfx, mech_snap, 71.10, gain=0.12, pan=0.0)

    # World 4 (74.55-116.65s): Universal Prevention & Cost Showdown
    add_mono(sfx, whoosh_air, 74.55, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_ui_tick(920.0), 78.00, gain=0.12, pan=-0.10)
    add_mono(sfx, sfx_ui_tick(1080.0), 86.00, gain=0.12, pan=0.10)
    add_mono(sfx, sfx_flood_water(2.6), 96.00, gain=0.095, pan=-0.10)
    add_mono(sfx, sfx_steam_jet(2.8), 100.80, gain=0.090, pan=0.12)
    add_mono(sfx, whoosh_thump, 104.50, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_ui_tick(880.0), 105.10, gain=0.12, pan=-0.12)
    add_mono(sfx, heavy_thud, 111.50, gain=0.12, pan=0.12)

    # Closing World 0 (116.65-124.00s)
    add_mono(sfx, whoosh_air, 116.65, gain=0.13, pan=0.0)
    add_mono(sfx, sfx_ngiung_whine(2.2, 860.0, 560.0), 118.40, gain=0.075, pan=0.0)
    add_mono(sfx, sfx_clean_chime(), 121.25, gain=0.11, pan=0.0)

    mix += sfx
    mix = np.nan_to_num(mix, nan=0.0, posinf=0.0, neginf=0.0)
    mix = np.tanh(mix * 1.02) * 0.96

    tmp_raw = ROOT / "temp_ep19_raw_mix.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(tmp_raw), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run([
        "ffmpeg", "-y", "-i", str(tmp_raw),
        "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=7.0",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)
    ], check=True, stderr=subprocess.DEVNULL)

    subprocess.run([
        "ffmpeg", "-y", "-i", str(out_wav),
        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stderr=subprocess.DEVNULL)

    tmp_raw.unlink(missing_ok=True)

    meas = subprocess.run([
        "ffmpeg", "-i", str(out_wav),
        "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=7.0:print_format=summary",
        "-f", "null", "-"
    ], capture_output=True, text=True)
    for ln in meas.stderr.splitlines():
        if any(k in ln for k in ("Input Integrated", "Input True Peak", "Input LRA")):
            print(ln.strip())
    print(f"DONE: {out_wav.name} & {out_mp3.name} ({DURATION:.2f}s, 0% BGM)")


if __name__ == "__main__":
    main()
