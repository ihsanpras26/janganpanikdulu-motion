# How this video was made: kitabedah_oli_rantai.mp4

**In one line**: Explains why lubricating a motorcycle chain with used engine oil destroys both chain and sprockets instead of saving money, visualized inside one continuous warm 3D garage.
**How it was made**: Mixed production: 3D render 100%

- 1:00 · vertical 9:16 · 2 shots, 30.2s each on average
- Confidence 81%, based on: tool measurements + antigravity reviewed 2 shots
- ⚠️ 3 points are uncertain, see “Open questions”

![storyboard](storyboard.jpg)

# Part one · Breakdown: how this video is built

## What makes it work

- **The hook**: 0.0-4.0s opens directly on a spinning rear wheel in realistic motion blur + clean borderless top-left question ('Oli bekas di rantai: awet atau habis?') with amber highlight.
- 0-29s seamless scale-dive: starts at real bike scale, dives into microscopic oil grit & chain pins without harsh template slides.
- 41-44s drops a clean light-mode manufacturer manual comparison inset over the live 3D sprocket without obscuring the mechanical subject.
- Uses warm sunlit garage architecture (concrete floor, background wall/doorway) + word-by-word yellow pill karaoke subtitles to keep frames bright, rich, and scannable.

## Production pipeline at a glance

| Stage | What this video uses | Remake approach |
|---|---|---|
| **Base picture** | 3D render 2 shots (100%) | AI in 5 generations |
| **Packaging** | Stickers / GIFs: static sticker / image ×1, Word-by-word yellow pill (#FDE047) karaoke captions inside dark charcoal bar + thin-pin yellow pill 3D callouts + top-left manual card inset ×1; Possible SFX hits (unconfirmed signal candidates) on: sticker in ×1; 1 persistent layers (unchanged across cuts: lay each on once for its span, not per shot): Word-by-word yellow pill 0.0–60.4s | export `packaging/timeline.json` for timeline alignment |
| **Sound** | voice, music (172 BPM, to confirm), 3 sound effects | music: find a track with the same tempo and mood; effects: add from a library at the listed times |

## Content and structure

- The narrative line below comes from reading each shot; the lines were not transcribed separately, subtitle text is under “Packaging layer”

**Narrative line**

Keep this line in a remake: same order, same job at each step, with the point refilled from your own cases, numbers and material, so it is more than a change of subject.

| Time | Shots | Job | What it says |
|---|---|---|---|
| 0.0–29.9s | #1 | grab attention | Open with a relatable everyday maintenance habit in motion, state the counter-intuitive failure, then trace the microscopic mechanical cause inside the chain. |
| 29.9–60.5s | #2 | deliver the conclusion | Show the cascading damage cost (full sprocket set) backed by manufacturer manual logic, then demonstrate the right routine concisely. |

## Shot list

| # | Frame | Time | What it says | Picture | Camera |
|---|---|---|---|---|---|
| 1 | ![#1](shots/shot_001_first.jpg) | 0:00.0 · 29.9s | grab attention: Open with a relatable everyday maintenance h… | 3D CGI educational sequence set in a bright warm-toned garag… | smooth move |
| 2 | ![#2](shots/shot_002_first.jpg) | 0:29.9 · 30.6s | deliver the conclusion: Show the cascading damage cost (full… | Continuation in the same warm garage 3D environment: camera … | smooth move |

## Cast, scenes and props

- **Visual style**: Clean unoutlined 3D CGI PBR hard-surface & stylized realism, warm sunlit workshop/garage palette (#C8B294 concrete, #8B775C shadows, dark satin metal, bright yellow #FDE047 UI pills), natural soft amb

| Id | Name | Kind | Look | Role | Voice | Shots |
|---|---|---|---|---|---|---|
| A | Stylized Mechanic & Mascot Cube | other | 3D simplified mechanic brushing chain briefly + small hexagonal yellow/white mascot badge | Brief human scale cue and transition mascot | Off-screen Indonesian male narration | #1, #2 |

- Character consistency: Stylized Mechanic & Mascot Cube appear across multiple shots; lock an anchor image first and feed it as reference in later shots

**Scenes**

| Scene | Where | When | Set / light | Shots |
|---|---|---|---|---|
| S1 | Warm home garage bay with textured concrete/wood-plank floor and painted doorway | Daylight / warm indoor lamp lighting | Rich midtone architectural background with cracks, dust specks, soft wall depth, zero pitch-black void | #1, #2 |

**Props / products / logos**

- 3D Moped Rear Wheel & Drive Train (shots #1, #2): Realistic metallic chain links, sprocket teeth, coilover shock
- Used Black Oil Puddle & Metal Grit (shots #1): Glossy fluid specular + suspended iron/sand specks
- Manual Book Inset Card & Yellow Callout Pills (shots #1, #2): Light-mode wear diagram + thin white leader lines

## Packaging layer (subtitles / styled text / stickers / sound-effect hits)

- Stickers / GIFs: static sticker / image ×1, Word-by-word yellow pill (#FDE047) karaoke captions inside dark charcoal bar + thin-pin yellow pill 3D callouts + top-left manual card inset ×1
- Possible SFX hits (unconfirmed signal candidates) on: sticker in ×1
- 1 persistent layers (unchanged across cuts: lay each on once for its span, not per shot): Word-by-word yellow pill 0.0–60.4s

**Stickers / GIFs / picture-in-picture**

| Time | Kind | Position | Motion | Confidence | Crop |
|---|---|---|---|---|---|
| 57.10–58.50s | static sticker / image | x10% y11% w40% h11% | animated | confirmed | ![sticker_02](packaging/sticker_02.jpg) |
| 0.00–60.40s | Word-by-word yellow pill (#FDE047) karaoke captions inside dark charcoal bar + thin-pin yellow pill 3D callouts + top-left manual card inset | top-left and lower-third safe zone | static | confirmed | — |
- 1 more things that pop up in the picture were not counted as stickers (elements appear on their own in 3D / animation / layout shots)

- Remake: find matching stickers and GIFs in an asset library

## Sound

**Voice**

- male-leaning
- Source: to confirm
- Remake: capsule-cinema DoubaoTTSTool / UniversalTTSTool (or a MiniMax cloned voice); use duration-controlled TTS when it must fit the original time window; follow each line's delivery in the script, add tone tags only on the lines where the emotion turns, and write lines the way they are spoken (pauses, fillers), not as written copy

**Music**

- Tempo: 172 BPM; F major; ending: ends_with_video
- Source: to confirm
- Remake: The original track leans stock library music: search a library by BPM / mood / key for a similar track, or generate a royalty-free track in a similar style with AI

**Sound effects** (3)

| Time | Listen | Type | Description | On screen |
|---|---|---|---|---|
| 47.44s | [listen](sfx/sfx_01.wav) | pop | animated sticker / GIF appears | — |
| 48.23s | [listen](sfx/sfx_02.wav) | whoosh | animated sticker / GIF disappears | — |
| 57.09s | [listen](sfx/sfx_03.wav) | whoosh | static sticker / image appears | static sticker / image appears |

- Remake: take a similar effect from your editor's library and place it at that time

<details class="ref"><summary>Sound measurements and evidence</summary>

![audio](audio.png)

- Loudness -17.4 dBFS, peak -2.2 dBFS
- Voice on 70% of the duration, pitch about 123.9Hz
- Voice source: to confirm (TTS voice-over 43%, human recording 43%, native dialogue from the AI video model 14%)
- tempo may also be 86.1/344.5 BPM; music on 64% of the duration (3.5–60.0s); section changes at 4.0s, 24.0s, 31.5s, 35.5s, 44.0s, 48.0s; 0% of cuts land on a beat (chance: about 26%)
- Music source: to confirm (stock library music 52%, AI-generated music 30%, well-known song 17%)
  - The music is a bed under the picture: in a regular video the bed usually comes from a stock library (prior)
  - The voice is speech / narration, not singing (sustained-pitch ratio 0.03): a regular "voice-over + music bed" video
  - Music and video end together: edited to length or custom-made (either source possible, weak evidence)
  - Nothing about this track beyond the format prior and weak cues like the ending (no source heard, no platform music tag): source to confirm; an AI-generated bed cannot be told from a library bed here
  - How to confirm: Check the music tag on the original Douyin / Xiaohongshu / TikTok post: a song title → existing track; "original sound - @creator" → uploaded by the creator (for music videos, usually an AI song)
  - How to confirm: Run it through Shazam / ACRCloud or another song-ID service: a hit means an existing song
- Effects source: added in post from an SFX library / editor (added in post from an SFX library / editor 57%, generated with the picture by the video model (native audio) 29%, location sound 14%)
  - Cartoon SFX in 3D / animated videos are also often procedurally synthesised or added from a library (e.g. the capsule-cinema plush recipe synthesises them)

</details>

## Open questions

- No AI listened to the soundtrack (the review covered the picture only): real voice versus TTS is inferred from the waveform; the effects were picked off the mix where the sound jumps, so plosives and drum hits can be counted too. Play the stems and each effect under “Sound” to check
- music source to confirm: most likely stock library music (52%); how to check is under “Sound”
- voice source to confirm: most likely TTS voice-over (43%); how to check is under “Sound”

# Part two · Remake plan

Planned for **MiniMax H3 / H3 Max**: ≤15 s per call, several shots per call, takes reference video (3 clips, ≤15 s in all), ≤9 reference images, first / last frame, native sound. Name another model and the split, lengths and prompts are redone for it.

## Remake it yourself: do it in this order

Copy the method and the rhythm, not the pictures: keep what each part does and fill it with your own content and material.

This is a 3D / animation. Do the steps in this order; the detail for each is in the matching subsection below.

1. **Write the content**: write yours in the same 2 steps as the original (narrative line under “Content and structure”)
2. **Collect material**: one reference image per recurring character to lock appearance across shots: Stylized Mechanic & Mascot Cube
3. **Generate**: 5 calls (60 s), several shots each. Each shot gets one source frame for composition (subtitles erased, in `remake/refs/`), the swapped-in people, animals and products get reference images, and the prompt lists the shots in order
4. **Adapt the prompts to your model**: each unit's draft is already laid out in MiniMax H3 / H3 Max's shot, tag and audio format; refine it against the model's prompt guide before generating (or run `rea-video plan <folder> --rewrite-prompts`)
5. **Voice**: where the original voice comes from is to confirm; record it yourself or use TTS
6. **Edit**: follow the order and lengths in the shot list; the original has 2 shots at 30.2s each; 1 transitions under “Edit”
7. **Subtitles and styled text**: timing and style under “Packaging layer”
8. **Music**: find a track at the same tempo and mood (source: to confirm, about 172 BPM, F major)
9. **Sound effects**: 3; place similar ones from a library at the times under “Sound”
10. **Put it together and compare**: hand the shots you made to the agent; it places them on the original timeline, keeps the original where yours are missing, and renders a side-by-side comparison with the original

### AI generation

**5 generations, 60 s in total**

> ⚠️ G1, G2: the prompts are the tool's drafts, already in MiniMax H3 / H3 Max's layout. Check them against the model's conventions and good prompts for similar shots, then put the finals into `remake/prompts.json`; `rea-video plan` then checks the format.

- **How it is generated**: multi-shot from key frames

| Part | Shots | Time | Length | Prepare |
|---|---|---|---|---|
| G1 | #1 | 0.0–29.9s | 29.9s (2 calls) | reference images |
| G2 | #2 | 29.9–60.5s | generate 11s, trim to 10.2s (3 calls) | reference images |

<details class="ref"><summary>Why it is split this way</summary>

- Grouping: consecutive shots share a call where they fit, ≤10s per call, ≤4 shots; a long stretch is cut at a scene change first
- Inputs: the model also takes reference video, but key frames are used here: one key frame per shot fixes composition and look, swapped-in things get their own images
- Audio: the model can generate action sound effects and ambience along with the picture; the voice was recorded by a person: record it separately and mix it in rather than having the video model speak, so copy and timing stay editable
- Packaging: the sticker on the generated shots is post-production packaging: keep it out of the prompts (erased from source references) and lay it back on from the packaging timeline after generation

</details>

<details><summary>Frames to make first (2)</summary>

When swapping people or products, or switching to shot-by-shot image-to-video, prepare each shot's first frame as below:

| Shot | Role | How | Reference images | Save as |
|---|---|---|---|---|
| #1 | first frame | text-to-image (also serves as character anchor image) | `shots/shot_001_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot001.png` |
| #2 | first frame | image-to-image / reference edit (lock character look) | anchor frame from shot #1 (locks Stylized Mechanic & Mascot Cube look and outfit); `shots/shot_002_first.jpg` (source first frame: shot framing and pose reference) | `remake/redrawn/shot002.png` |

- **#1 first frame (text-to-image (also serves as character anchor image))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the upper middle of the frame, camera push-in. Smooth continuous 3D CGI camera tracking from spinning motorcycle rear wheel down to a macro puddle of contaminated black oil on textured concrete, then flying into a macro view of chain pins grinding with sand and iron particles
- **#2 first frame (image-to-image / reference edit (lock character look))**
  - Image prompt: Keep the exact facial features and outfit from shot #1's anchor image: Vertical 9:16. medium close-up, subject centred in frame, camera push-in. Camera pulls back smoothly from chain pins to reveal sagging loose chain and worn sprocket teeth, holds for manual inset comparison, then glides forward as a 3D hand wipes the chain clean and applies chain lube

</details>

<details><summary>G1 · shots #1 · 29.9s</summary>

- reference images: source frames of shots #1 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; soft frontal light, warm tones, background clearly blurred.
[Shot 1] Smooth continuous 3D CGI camera tracking from spinning motorcycle rear wheel down to a macro puddle of contaminated black oil on textured concrete, then flying into a macro view of chain pins grinding with sand and iron particles. (composition: <Picture 1>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G2 · shots #2 · 30.6s</summary>

- reference images: source frames of shots #2 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; soft frontal light, warm tones, background clearly blurred.
[Shot 1] Camera pulls back smoothly from chain pins to reveal sagging loose chain and worn sprocket teeth, holds for manual inset comparison, then glides forward as a 3D hand wipes the chain clean and applies chain lube. (composition: <Picture 1>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>Prompt guides for MiniMax H3 / H3 Max</summary>

- https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md
- https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md
- https://platform.minimax.io/docs/api-reference/video-generation-v2-create
- https://docs.comfy.org/tutorials/video/minimax/minimax-h3-prompt-guide.md

</details>

### Edit

- Cut in the order and lengths of the shot list
- Approach: Continuous long-take 3D choreography (~30s segments) with smooth camera morphs instead of jarring hard cuts, paired with word-by-word yellow pill karaoke captions.
- Rhythm: 30.2s per shot; transitions jump cut×1

## Appendix

### Shot by shot

Each shot has two parts: what is visible on screen, and how the tools infer it was made (with the basis); remake prompts last. Folded by default.

<details class="ref"><summary>#1 00:00.000–00:29.867 · 3D render + code / editor overlays (static sticker)</summary>

![shot_001](shots/shot_001.jpg)

**Visible on screen** (check against the frames)
- Picture: 3D CGI educational sequence set in a bright warm-toned garage with concrete plank flooring. Camera starts framing the spinning rear wheel, chain, dual shock absorbers, and exhaust of a moped in motion blur, briefly introduces a 3D hexagonal mascot badge and a stylized mechanic brushing oil onto the chain, then pushes down to a macro puddle of dark dirty used oil with metallic grit specks, and finally flies into a macro X-ray/side view of dry chain rollers and pins mixed with bright sand and iron particles.
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); hard light (sharp shadow edge); warm tone
- [antigravity review] Consistent rigid 3D geometry across 30s continuous camera choreography from spinning rear wheel with realistic rotational spoke motion blur to garage floor oil puddle and macro chain pins with no frame-to-frame warping or texture boiling.
- [antigravity review] Clean specular ring-light reflections on viscous dark used oil droplet and uniform procedural/PBR concrete planks, wall geometry, and painted metallic sprockets.
- [antigravity review] Zero 24fps-to-30fps duplicate frame pulldown (dup_ratio=0), native 30fps 3D CGI render with shallow depth-of-field blur on background garage wall.

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 79%, AI-generated video 7%, film / TV footage 3% (fused_agent)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Platform transcode (YouTube) has compressed the sensor noise away: noise cues no longer apply, live action vs AI rests on frame rate and picture content

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender
  - First-frame image prompt: True 3D CGI hard-surface automotive render in a warm sunlit Indonesian home garage, close-up of a motorcycle rear wheel, swingarm, dual coilover shock, and drive chain in motion blur, warm concrete plank floor with fine cracks and pebbles, natural warm key light and soft fill, shallow depth of field.
  - Image-to-video motion prompt: Continuous smooth camera push-in and altitude drop transitioning from spinning wheel spokes to viscous oil puddle ripple and slow-motion chain roller rotation.
  - Full video prompt: Smooth continuous 3D CGI camera tracking from spinning motorcycle rear wheel down to a macro puddle of contaminated black oil on textured concrete, then flying into a macro view of chain pins grinding with sand and iron particles.

</details>

<details class="ref"><summary>#2 00:29.867–01:00.467 · 3D render + code / editor overlays (static graphics, static sticker)</summary>

![shot_002](shots/shot_002.jpg)

**Visible on screen** (check against the frames)
- Picture: Continuation in the same warm garage 3D environment: camera pulls back from the grinding chain macro to show the full rear swingarm, loose sagging chain, worn sharp sprocket teeth, and clean replacement drive set. At 41-44s a light-mode manual diagram card overlays top-left comparing Normal/Aus/Rusak sprocket teeth, followed by a smooth transition showing cleaning cloth + spray chain lube application and a final dark summary card.
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (wide lit-to-shadow ramp); warm tone
- Motion beats within the shot: 34.10s
- [antigravity review] Same exact 3D CGI moped model, garage concrete floor texture, painted wall doorway, and hard-surface chain geometry carried seamlessly from shot_001.
- [antigravity review] Clean vector-crisp 2D motion overlays composited in post: yellow pill callouts with thin white leader lines, inset owner manual wear-comparison card, and final dark summary checklist pill.

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 74%, AI-generated video 10%, film / TV footage 4% (fused_agent)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.15, 67 colours, 13% flat blocks
  - Platform transcode (YouTube) has compressed the sensor noise away: noise cues no longer apply, live action vs AI rests on frame rate and picture content

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender
  - First-frame image prompt: True 3D CGI motorcycle side-profile rear drive train in a warm daylight garage showing front sprocket, drive chain, rear sprocket, kick stand on textured concrete floor, clean natural lighting.
  - Image-to-video motion prompt: Smooth pull-back to full rear swingarm, slow pan across drive train from front sprocket to rear sprocket, then steady hold during wipe and lube spray motion.
  - Full video prompt: Camera pulls back smoothly from chain pins to reveal sagging loose chain and worn sprocket teeth, holds for manual inset comparison, then glides forward as a 3D hand wipes the chain clean and applies chain lube.

</details>

### Metadata clues

- Encoder: `Lavf62.12.102`
- platform: YouTube

### Notes

- Deterministic forensics is reliable on motion, whole-frame pan/zoom, rendered texture and 24→30 fps conversion; telling live action from AI from 3D needs image reading (a VLM or an AI assistant's review), and a look at the frames yourself.
- Platform transcoding usually strips metadata; missing metadata proves nothing.
- The full data is in `breakdown.json`; the package for models starts at `VIDEO.md`.

---

Made with [REA-VIDEO](https://github.com/JuneYaooo/rea-video) · https://github.com/JuneYaooo/rea-video
