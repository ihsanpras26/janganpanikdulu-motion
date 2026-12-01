"""
composite_overlay.py — Local Post-Production Compositor for @janganpanikdulu Blender Renders
Combines Google Colab Cycles MP4 + Master Audio WAV + Timed Subtitles (clean_minimal or jpd_solid).

Example:
  python composite_overlay.py --video demo_cycles_1080p.mp4 --subs subs.json --style clean_minimal --out final.mp4
"""

import argparse
import json
import os
import subprocess
import tempfile


def fmt_ass_time(seconds):
    s = max(0.0, float(seconds))
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s % 60.0
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{int(sec):02d}.{cs:02d}"


def escape_ass_text(text):
    return str(text).replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def resolve_fonts_dir(custom_dir=None):
    fonts_dir = custom_dir or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts"
    )
    if not os.path.isdir(fonts_dir):
        return None, "Montserrat"
    files = [f for f in os.listdir(fonts_dir) if f.lower().endswith((".ttf", ".otf"))]
    if not files:
        return None, "Montserrat"
    if any("plusjakarta" in f.lower() for f in files):
        return fonts_dir, "Plus Jakarta Sans"
    return fonts_dir, "Montserrat"


def build_ass_subtitles(subs, style_mode="clean_minimal", duration=60.0, show_handle=True, font_name="Montserrat"):
    # ASS colors are &HAABBGGRR
    if style_mode == "jpd_solid":
        sub_primary = "&H00FFFFFF"
        sub_outline = "&H00661A26"   # Deep Indigo #261A66 (BGR = 66, 1A, 26)
        sub_back = "&H00185FEF"      # Signal Orange #EF5F18 (BGR = 18, 5F, EF)
        highlight_color = "&H00185FEF"
        outline_px = 6
        shadow_px = 4
        border_style = 1
    else:
        # clean_minimal (bold white outlined lower-third + vivid Signal Orange #FF6B1A keyword highlight)
        sub_primary = "&H00FFFFFF"
        sub_outline = "&H00201014"
        sub_back = "&H66000000"
        highlight_color = "&H001A6BFF"  # RGB #FF6B1A -> BGR 1A, 6B, FF
        outline_px = 6
        shadow_px = 3
        border_style = 1

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: MainSub,{font_name},64,{sub_primary},&H000000FF,{sub_outline},{sub_back},-1,0,0,0,100,100,-0.5,0,{border_style},{outline_px},{shadow_px},2,72,72,330,1
Style: Watermark,{font_name},28,&H88FFFFFF,&H000000FF,&H8010101E,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,7,48,48,54,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]

    if show_handle:
        lines.append(
            f"Dialogue: 0,{fmt_ass_time(0.0)},{fmt_ass_time(duration)},Watermark,,0,0,0,,@janganpanikdulu\n"
        )

    for item in subs:
        st = fmt_ass_time(item["start"])
        et = fmt_ass_time(item["end"])
        raw_text = str(item["text"])
        hl = item.get("highlight")
        if hl and hl in raw_text:
            esc_hl = escape_ass_text(hl)
            colored_hl = f"{{\\c{highlight_color}}}{esc_hl}{{\\c{sub_primary}}}"
            txt = escape_ass_text(raw_text).replace(esc_hl, colored_hl, 1)
        else:
            txt = escape_ass_text(raw_text)
        lines.append(f"Dialogue: 1,{st},{et},MainSub,,0,0,0,,{txt}\n")

    return "".join(lines)


def probe_duration(video_path):
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            video_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(res.stdout.strip() or 60.0)


def escape_ffmpeg_filter_path(path):
    # FFmpeg filtergraph requires forward slashes and escaped colon on Windows drive letters
    p = os.path.abspath(path).replace("\\", "/")
    if len(p) >= 2 and p[1] == ":":
        p = p[0] + "\\:" + p[2:]
    return p


def main():
    parser = argparse.ArgumentParser(description="Composite subtitles and audio onto rendered 9:16 MP4 or preview PNG.")
    src_grp = parser.add_mutually_exclusive_group(required=True)
    src_grp.add_argument("--video", help="Input 1080x1920 MP4 from Colab Cycles")
    src_grp.add_argument("--preview-image", help="Input single preview PNG/JPG to stamp active caption + watermark")
    parser.add_argument("--time", type=float, default=0.0, help="Timestamp (seconds) for --preview-image lookup")
    parser.add_argument("--audio", default="", help="Optional master audio WAV/MP3")
    parser.add_argument("--subs", required=True, help="JSON file of [{start, end, text, highlight?}]")
    parser.add_argument("--style", choices=("clean_minimal", "jpd_solid"), default="clean_minimal")
    parser.add_argument("--no-handle", action="store_true", help="Disable @janganpanikdulu corner tag")
    parser.add_argument("--fonts-dir", default="", help="Optional custom TTF/OTF directory")
    parser.add_argument("--out", required=True, help="Output final MP4 or preview PNG path")
    args = parser.parse_args()

    with open(args.subs, "r", encoding="utf-8") as f:
        subs = json.load(f)

    fonts_dir, font_name = resolve_fonts_dir(args.fonts_dir or None)
    fonts_arg = f":fontsdir='{escape_ffmpeg_filter_path(fonts_dir)}'" if fonts_dir else ""

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        ass_path = os.path.join(tmpdir, "overlay.ass")

        if args.preview_image:
            active_subs = []
            for item in subs:
                if float(item["start"]) <= args.time < float(item["end"]):
                    entry = dict(item)
                    entry["start"] = 0.0
                    entry["end"] = 1.0
                    active_subs.append(entry)
            ass_content = build_ass_subtitles(
                active_subs,
                style_mode=args.style,
                duration=1.0,
                show_handle=not args.no_handle,
                font_name=font_name,
            )
            with open(ass_path, "w", encoding="utf-8") as af:
                af.write(ass_content)

            vf = f"scale=1080:1920:flags=lanczos,ass='{escape_ffmpeg_filter_path(ass_path)}'{fonts_arg}"
            cmd = ["ffmpeg", "-y", "-i", args.preview_image, "-vf", vf, "-frames:v", "1", args.out]
            subprocess.run(cmd, check=True)
            print(f"[JPD] Captioned preview complete (t={args.time:.2f}s, matched={len(active_subs)}): {args.out}")
            return

        dur = probe_duration(args.video)
        ass_content = build_ass_subtitles(
            subs,
            style_mode=args.style,
            duration=dur,
            show_handle=not args.no_handle,
            font_name=font_name,
        )
        with open(ass_path, "w", encoding="utf-8") as af:
            af.write(ass_content)

        vf = f"scale=1080:1920:flags=lanczos,ass='{escape_ffmpeg_filter_path(ass_path)}'{fonts_arg}"
        cmd = ["ffmpeg", "-y", "-i", args.video]
        if args.audio:
            cmd += ["-i", args.audio]

        cmd += ["-vf", vf, "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p"]
        if args.audio:
            cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += ["-movflags", "+faststart", args.out]

        subprocess.run(cmd, check=True)
        print(f"[JPD] Composite complete: {args.out}")


if __name__ == "__main__":
    main()
