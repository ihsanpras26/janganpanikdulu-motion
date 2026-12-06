import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
vo_mp3 = ROOT / "vo_ep18.mp3"
vo_wav = ROOT / "temp_vo_ep18_48k.wav"
out_wav = ROOT / "audio_ep18_master.wav"
out_mp3 = ROOT / "audio_ep18_master.mp3"
puck_dir = ROOT / "sfx_puckermane"

SR = 48000
DURATION = 82.50  # 81.084s VO + 1.42s clean settle
rng = np.random.default_rng(1818)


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


def sfx_nozzle_clack(dur=0.22):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    # crisp metallic latch + secondary spring click
    c1 = np.exp(-t * 48.0) * (np.sin(2 * np.pi * 1120 * t) + 0.6 * np.sin(2 * np.pi * 2450 * t))
    c2 = np.exp(-np.maximum(0.0, t - 0.055) * 60.0) * np.where(t > 0.055, np.sin(2 * np.pi * 1680 * t), 0.0)
    return smooth_fades(norm_peak(c1 + 0.7 * c2), 2.0, 20.0)


def sfx_fuel_pour_swirl(dur=3.8):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    flow = fft_eq(pink_noise(n), hp_hz=320, lp_hz=2600)
    swirl = 0.65 + 0.35 * np.sin(2 * np.pi * 1.45 * t)
    env = np.maximum(0.0, np.sin(np.pi * (t / dur))) ** 0.75
    return smooth_fades(norm_peak(flow * swirl * env), 180.0, 320.0)


def sfx_ui_tick(freq=1040.0, dur=0.10):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.04 * t)) * np.exp(-t * 38.0)
    return smooth_fades(norm_peak(sig), 2.0, 22.0)


def sfx_engine_knock_burst(dur=5.4):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, dtype=np.float32)
    sig = np.zeros(n, dtype=np.float32)
    # 11 subtle irregular premature metallic pinging impulses across ~5.4s
    hit_times = np.linspace(0.25, dur - 0.35, 12)
    for idx, ht in enumerate(hit_times):
        i0 = int(ht * SR)
        hlen = int(0.11 * SR)
        if i0 + hlen >= n:
            continue
        lt = np.linspace(0, 0.11, hlen, dtype=np.float32)
        f0 = 2250.0 + (idx % 3) * 280.0
        ping = (
            np.sin(2 * np.pi * f0 * lt)
            + 0.55 * np.sin(2 * np.pi * (f0 * 1.47) * lt)
            + 0.35 * np.sin(2 * np.pi * 420.0 * lt)
        ) * np.exp(-lt * 46.0)
        sig[i0:i0 + hlen] += ping * (0.75 + 0.25 * (idx % 2))
    low_rumble = fft_eq(pink_noise(n), hp_hz=65, lp_hz=320) * 0.22
    return smooth_fades(norm_peak(sig + low_rumble), 140.0, 280.0)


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

    # 0.00-12.0s: SPBU bay intro & hook
    add_mono(sfx, sfx_nozzle_clack(), 0.16, gain=0.14, pan=-0.12)
    add_mono(sfx, step_pop, 4.70, gain=0.13, pan=0.0)           # "Aman nggak sih?"
    add_mono(sfx, sfx_ui_tick(1120), 6.00, gain=0.11, pan=-0.15) # "darurat aman"
    add_mono(sfx, mech_snap, 8.45, gain=0.12, pan=0.12)          # "rutin cepat berkerak"

    # 12.40-25.30s: Cutaway Tank (Pertalite + Pertamax homogenuos mixing -> RON 91)
    add_mono(sfx, whoosh_air, 12.35, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_fuel_pour_swirl(4.2), 16.30, gain=0.11, pan=0.0)
    add_mono(sfx, sfx_ui_tick(940), 22.45, gain=0.12, pan=0.0)   # "RON 91"

    # 25.40-48.00s: CAD Engine Cutaway (Aditif encer + Kerak -> Knocking)
    add_mono(sfx, whoosh_thump, 25.35, gain=0.15, pan=0.0)
    add_mono(sfx, sfx_ui_tick(980), 27.20, gain=0.11, pan=-0.15)
    add_mono(sfx, heavy_thud, 34.40, gain=0.11, pan=0.0)         # "kerak karbon numpuk"
    add_mono(sfx, mech_snap, 38.40, gain=0.13, pan=0.0)          # "Dua, meledak sebelum busi"
    add_mono(sfx, sfx_engine_knock_burst(6.2), 39.20, gain=0.115, pan=0.0)

    # 48.10-82.50s: Daylight SPBU Pull-back & Compression Table
    add_mono(sfx, whoosh_air, 48.10, gain=0.14, pan=0.0)
    add_mono(sfx, sfx_ui_tick(880), 50.80, gain=0.13, pan=-0.1)  # Beat / Scoopy 10:1
    add_mono(sfx, sfx_ui_tick(980), 55.00, gain=0.13, pan=0.0)   # Vario 125 / NMAX 11:1
    add_mono(sfx, sfx_ui_tick(1120), 62.85, gain=0.13, pan=0.1) # Vario 160 / PCX 160 12:1
    add_mono(sfx, sfx_clean_chime(), 67.35, gain=0.11, pan=0.0)  # Consisten
    add_mono(sfx, step_pop, 75.25, gain=0.12, pan=0.0)           # Tulis di komen
    add_mono(sfx, sfx_clean_chime(), 78.75, gain=0.09, pan=0.0)

    mix += sfx
    mix = np.nan_to_num(mix, nan=0.0, posinf=0.0, neginf=0.0)
    mix = np.tanh(mix * 1.02) * 0.96

    tmp_raw = ROOT / "temp_ep18_raw_mix.wav"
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
