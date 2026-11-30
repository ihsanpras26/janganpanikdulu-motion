"""
colab_cycles_override.py — Standalone Blender GPU Cycles render helper for Google Colab.
Usage:
  blender -b /path/to/scene.blend -P colab_cycles_override.py -- --out /drive/frames --start 1 --end 120 --samples 64
"""

import argparse
import os
import sys
import bpy


def enable_cycles_gpu(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    selected_backend = None
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                selected_backend = backend
                break
        except Exception:
            continue

    if selected_backend:
        for d in prefs.devices:
            d.use = (d.type == selected_backend)
        scene.cycles.device = "GPU"
        gpu_names = [d.name for d in prefs.devices if d.use]
        print(f"[COLAB] Cycles GPU active ({selected_backend}): {gpu_names}")
    else:
        scene.cycles.device = "CPU"
        print("[COLAB] WARNING: No CUDA/OPTIX GPU detected, falling back to CPU!")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Output folder for PNG frames")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=0, help="0 = use scene.frame_end")
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--adaptive-threshold", type=float, default=0.02)
    parser.add_argument("--res-pct", type=int, default=100)
    parser.add_argument("--resume", action="store_true", default=True)
    parser.add_argument("--no-resume", dest="resume", action="store_false")
    args = parser.parse_args(argv)

    scene = bpy.context.scene
    enable_cycles_gpu(scene)

    os.makedirs(args.out, exist_ok=True)
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = args.res_pct
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_placeholder = False
    scene.render.use_overwrite = not args.resume

    c = scene.cycles
    c.samples = args.samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = args.adaptive_threshold
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    if hasattr(c, "denoising_prefilter"):
        c.denoising_prefilter = "ACCURATE"
    c.use_persistent_data = True

    start_f = max(scene.frame_start, args.start)
    end_f = args.end if args.end > 0 else scene.frame_end

    rendered = 0
    skipped = 0
    for frame in range(start_f, end_f + 1):
        frame_path = os.path.join(args.out, f"frame_{frame:05d}.png")
        if args.resume and os.path.exists(frame_path) and os.path.getsize(frame_path) > 1024:
            skipped += 1
            continue
        scene.frame_set(frame)
        scene.render.filepath = frame_path
        bpy.ops.render.render(write_still=True)
        rendered += 1
        print(f"[COLAB] Frame {frame}/{end_f} OK ({rendered} rendered, {skipped} skipped)")

    print(f"[COLAB] DONE: {rendered} frames rendered, {skipped} skipped -> {args.out}")


if __name__ == "__main__":
    main()
