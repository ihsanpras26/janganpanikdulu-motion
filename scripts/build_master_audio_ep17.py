import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep17.mp3"
vo_wav = ROOT / "temp_vo_ep17_48k.wav"
out_wav = ROOT / "audio_ep17_master.wav"
out_mp3 = ROOT / "audio_ep17_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
DURATION = 95.60  # 94.198s VO + 1.40s clean visual settle (zero branding outro)
rng = np.random.default_rng(1717)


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
    gl = np.cos(ang) * gain
    gr = np.sin(ang) * gain
    buf[i0:i0 + n, 0] += clip[:n] * gl
    buf[i0:i0 + n, 1] += clip[:n] * gr


# --- Procedural Realistic Mechanical & Studio Foley SFX ---
def sfx_droplet(f_start=640.0, f_end=1550.0, dur=0.14):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    f = f_start + (f_end - f_start) * (t / dur) ** 1.6
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t * 28.0) * (1.0 - np.exp(-t * 260.0))
    return norm_peak(np.sin(ph) * env)


def sfx_engine_idle(dur=7.5, rpm=1700.0):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # 4-stroke single cylinder fires every 2 revolutions: 1700 RPM -> ~14.17 Hz firing, 28.33 Hz crank
    f_fire = rpm / 120.0
    f_crank = rpm / 60.0
    sig = (
        0.45 * np.sin(2 * np.pi * f_crank * t)
        + 0.38 * np.sin(2 * np.pi * f_crank * 2.0 * t + 0.3)
        + 0.28 * np.sin(2 * np.pi * f_crank * 3.0 * t + 0.9)
        + 0.16 * np.sin(2 * np.pi * f_crank * 4.0 * t + 1.5)
    )
    pulse = 0.65 + 0.35 * np.sin(2 * np.pi * f_fire * t)
    noise = fft_eq(pink_noise(n), hp_hz=120, lp_hz=680) * 0.25
    raw = (sig * pulse + noise)
    raw = fft_eq(raw, hp_hz=48, lp_hz=520)
    return smooth_fades(norm_peak(raw), 320.0, 500.0)


def sfx_heat_shimmer(dur=4.2):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    base = fft_eq(pink_noise(n), hp_hz=280, lp_hz=1850)
    mod = 0.72 + 0.28 * np.sin(2 * np.pi * 2.4 * t)
    hum = 0.22 * np.sin(2 * np.pi * 118.0 * t)
    return smooth_fades(norm_peak(base * mod + hum), 280.0, 400.0)


def sfx_glass_tick(freq=980.0, dur=0.11):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = (
        np.sin(2 * np.pi * freq * t)
        + 0.42 * np.sin(2 * np.pi * freq * 1.98 * t)
        + 0.18 * np.sin(2 * np.pi * freq * 3.12 * t)
    ) * np.exp(-t * 36.0)
    return smooth_fades(norm_peak(sig), 2.0, 25.0)


def sfx_dash_beep(freq=1920.0, dur=0.16):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = (np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t)) * np.exp(-t * 14.0)
    return smooth_fades(norm_peak(sig), 3.0, 25.0)


def sfx_dipstick_pull(dur=0.45):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # rubber-metal unscrew + smooth slide
    scrape = fft_eq(pink_noise(n), hp_hz=450, lp_hz=2800)
    env = np.maximum(0.0, np.sin(np.pi * (t / dur))) ** 1.4
    click = np.exp(-((t - 0.10) / 0.015) ** 2) * np.sin(2 * np.pi * 720 * t)
    return smooth_fades(norm_peak(scrape * env * 0.75 + click * 0.65), 8.0, 40.0)


def sfx_clean_chime(dur=0.65):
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
    # Clean gentle vocal polish: remove sub rumble < 75 Hz, slight clarity at 3.2 kHz
    vo = fft_eq(vo, hp_hz=75.0, lp_hz=15500.0, bell_hz=3200.0, bell_db=1.2, bell_q=1.4)

    total_samples = int(round(DURATION * SR))
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    # Place VO at 0.00s
    nv = min(len(vo), total_samples)
    mix[:nv] += vo[:nv] * 0.96

    # Load crisp tactile studio samples
    whoosh_air = load_wav_mono_48k(puck_dir / "puck_air_whoosh.wav", max_sec=0.55)
    whoosh_thump = load_wav_mono_48k(puck_dir / "puck_whoosh_thump.wav", max_sec=0.55)
    mech_snap = load_wav_mono_48k(puck_dir / "puck_mech_snap.wav", max_sec=0.40)
    step_pop = load_wav_mono_48k(puck_dir / "puck_step_pop.wav", max_sec=0.35)
    heavy_thud = load_wav_mono_48k(puck_dir / "puck_heavy_thud.wav", max_sec=0.45)

    sfx = np.zeros((total_samples, 2), dtype=np.float32)

    # ACT 1: HOOK (0.00 - 11.80s)
    add_mono(sfx, whoosh_air, 0.05, gain=0.14, pan=-0.15)
    add_mono(sfx, mech_snap, 2.85, gain=0.13, pan=0.15)       # "atau ikut bulan?"
    add_mono(sfx, step_pop, 4.40, gain=0.14, pan=0.0)         # "Jawabannya..."
    add_mono(sfx, whoosh_thump, 7.65, gain=0.16, pan=0.0)     # X-Ray dive into oil sump

    # ACT 2: JARAK DEKAT < 5 KM (12.00 - 30.80s)
    add_mono(sfx, whoosh_air, 11.95, gain=0.14, pan=-0.1)     # Cut to short-trip street/engine
    add_mono(sfx, sfx_glass_tick(880), 14.48, gain=0.12, pan=0.1)   # "< 5 km"
    add_mono(sfx, sfx_glass_tick(1040), 16.20, gain=0.12, pan=-0.1) # "2 bulan, 1.000 km"
    add_mono(sfx, mech_snap, 19.35, gain=0.11, pan=0.0)       # 10-15 min temp gauge
    # Condensation & fuel droplets falling into crankcase oil
    add_mono(sfx, sfx_droplet(620, 1480), 25.10, gain=0.16, pan=-0.2)
    add_mono(sfx, sfx_droplet(740, 1680), 26.05, gain=0.15, pan=0.18)
    add_mono(sfx, sfx_droplet(560, 1360), 27.15, gain=0.15, pan=-0.12)
    add_mono(sfx, heavy_thud, 28.85, gain=0.12, pan=0.0)      # "Olinya cepat encer, dan keruh"

    # ACT 3: MACET HARIAN 1.700 RPM (31.10 - 47.20s)
    add_mono(sfx, whoosh_thump, 31.05, gain=0.16, pan=0.1)    # Whip cut to red light traffic
    add_mono(sfx, sfx_engine_idle(11.8, rpm=1700.0), 33.80, gain=0.095, pan=0.0)
    add_mono(sfx, sfx_glass_tick(1160), 35.78, gain=0.12, pan=0.15) # 1.700 RPM piston reveal
    add_mono(sfx, sfx_heat_shimmer(4.8), 39.45, gain=0.085, pan=0.0)
    add_mono(sfx, sfx_glass_tick(780), 42.10, gain=0.11, pan=-0.15) # < 1 liter beaker
    add_mono(sfx, heavy_thud, 44.15, gain=0.11, pan=0.0)

    # ACT 4: PERBANDINGAN & KOMPARASI OLI (47.40 - 86.10s)
    add_mono(sfx, whoosh_air, 47.35, gain=0.15, pan=0.0)      # Studio Lab reveal
    add_mono(sfx, sfx_glass_tick(820), 51.18, gain=0.14, pan=-0.22)  # Mineral
    add_mono(sfx, step_pop, 54.60, gain=0.10, pan=-0.22)
    add_mono(sfx, sfx_glass_tick(980), 56.55, gain=0.14, pan=0.0)    # Semi-Sintetik
    add_mono(sfx, step_pop, 60.65, gain=0.10, pan=0.0)
    add_mono(sfx, sfx_glass_tick(1180), 62.72, gain=0.14, pan=0.22)  # Full Sintetik
    add_mono(sfx, step_pop, 66.95, gain=0.10, pan=0.22)

    # Macet / Jarak dekat -500 km penalty shift
    add_mono(sfx, mech_snap, 68.90, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_glass_tick(720), 70.85, gain=0.12, pan=-0.12)

    # Lampu OIL CHANGE warning beep (4.000 - 6.000 km)
    add_mono(sfx, whoosh_thump, 74.25, gain=0.15, pan=0.0)
    add_mono(sfx, sfx_dash_beep(1920), 74.95, gain=0.11, pan=0.0)
    add_mono(sfx, sfx_dash_beep(1920), 75.32, gain=0.10, pan=0.0)

    # Stik Ukur Oli (Dipstick 3-state macro)
    add_mono(sfx, sfx_dipstick_pull(), 80.70, gain=0.17, pan=0.0)
    add_mono(sfx, sfx_glass_tick(880), 82.10, gain=0.12, pan=-0.20)  # Hitam pekat
    add_mono(sfx, sfx_glass_tick(960), 83.25, gain=0.12, pan=0.0)    # Keruh kecokelatan
    add_mono(sfx, sfx_glass_tick(1040), 84.35, gain=0.12, pan=0.20)  # Susut
    add_mono(sfx, sfx_clean_chime(), 85.25, gain=0.12, pan=0.0)      # Langsung ganti -> clean

    # ACT 5: CLOSING QUESTION & SIGN-OFF (86.40 - 95.60s)
    add_mono(sfx, whoosh_air, 86.35, gain=0.14, pan=0.0)
    add_mono(sfx, step_pop, 90.52, gain=0.12, pan=0.0)        # "Tulis di komen"
    add_mono(sfx, sfx_clean_chime(), 92.55, gain=0.10, pan=0.0)

    # Combine VO + SFX (0% BGM)
    mix += sfx

    # Gentle safety limiter before ffmpeg loudnorm
    mix = np.nan_to_num(mix, nan=0.0, posinf=0.0, neginf=0.0)
    mix = np.tanh(mix * 1.02) * 0.96

    tmp_raw = ROOT / "temp_ep17_raw_mix.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(tmp_raw), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # EBU R128 Loudness normalization (-14.0 LUFS, TP -1.4 dBFS)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(tmp_raw),
        "-af", "loudnorm=I=-14.0:TP=-1.4:LRA=9.0",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)
    ], check=True, stderr=subprocess.DEVNULL)

    subprocess.run([
        "ffmpeg", "-y", "-i", str(out_wav),
        "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)
    ], check=True, stderr=subprocess.DEVNULL)

    tmp_raw.unlink(missing_ok=True)

    # Measure final loudness
    meas = subprocess.run([
        "ffmpeg", "-i", str(out_wav),
        "-af", "loudnorm=I=-14.0:TP=-1.4:LRA=9.0:print_format=summary",
        "-f", "null", "-"
    ], capture_output=True, text=True)
    for ln in meas.stderr.splitlines():
        if any(k in ln for k in ("Input Integrated", "Input True Peak", "Input LRA")):
            print(ln.strip())
    print(f"DONE: {out_wav.name} & {out_mp3.name} ({DURATION:.2f}s, 0% BGM)")


if __name__ == "__main__":
    main()
