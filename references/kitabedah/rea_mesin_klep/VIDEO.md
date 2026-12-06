---
videomd: 1
name: kitabedah-mesin-klep
description: 'Debunks the myth of setting tappet clearance too tight to silence engine ticking noise, showing thermal expansion mechanics and valve burn in 3D CAD cutaway + full workshop scene. Made with (inferred): 3D render 100%'
source:
  file: kitabedah_mesin_klep.mp4
  sha256: 842403ea86dc4e58bb1404454d70ed7d1d848b4ea3123bae16614dab3d81991d
  duration: 63.533
  size: 1080x1920
  fps: 30.0
  aspect: '9:16'
shots: 1
lang: en
made_mix:
  cg_3d: 1.0
confidence: 0.824
readers:
- tools
- agent
open_questions: 3
generator:
  name: rea-video
  version: 0.1.0
---

# kitabedah_mesin_klep.mp4

**Verdict** (inferred): Mixed production: 3D render 100%; overlays: static graphics, static sticker (composited in code / an editor); audio: voice + music 84.7BPM (to confirm, leaning stock library music) + 4 possible sound effects (unconfirmed signal candidates); packaging: stickers / GIFs ×1
**What it says**: Debunks the myth of setting tappet clearance too tight to silence engine ticking noise, showing thermal expansion mechanics and valve burn in 3D CAD cutaway + full workshop scene.
**Narrative**: #01 add information
**Made with** (inferred, by duration): 3D render 100%
**Remake**: 1 3D render shot → 1 generation unit, 5 MiniMax H3 / H3 Max calls

## Next steps

- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- AI shots: prompts are in the generation units of `video/remake.md`; for automatic generation use Capsule Cinema: `scripts/remake_reference.py prepare <this dir>`, then `run <jobs.json> --dry-run` (paid: ask the user first)

## Open questions

- No AI listened to the soundtrack (the review covered the picture only): real voice versus TTS is inferred from the waveform; the effects were picked off the mix…
- music source to confirm: most likely stock library music (60%); how to check is under “Sound”
- voice source to confirm: most likely TTS voice-over (43%); how to check is under “Sound”

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 247 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 177 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 320 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 694 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 128 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/packaging.md | 234 | Packaging · subtitles, styled text, stickers, picture-in-picture: timing and style
video/remake.md | 1171 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 1088 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 9673 | Full raw data · for programs; a model rarely needs it
shots/ | - | contact sheet, first and last frame of each shot · checking by eye
storyboard.jpg | - | storyboard of the whole video · the whole video at a glance
sfx/ | - | a clip of each sound effect · finding matching effects
packaging/ | - | subtitle files, packaging timeline, sticker frames · remaking subtitles and packaging
audio.png | - | waveform and beat chart · seeing the rhythm
```

## How to read

- One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
- `story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
- Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).
- What is “seen” can be checked against the frames; what is “inferred” is the tools' and image readers' judgement, with the basis in each shot file. When they disagree, trust the frames.
