# EP24: Cara Angkat Motor Matic Roboh Sendirian

- **Channel:** @janganpanikdulu
- **Format:** 1080x1920 Vertical Motion Graphic + Realistic PBR 3D (Blender 4.2.16 LTS + Three.js r161 + GSAP)
- **Overlay:** EP23 Solid White x Deep Indigo (`#261A66`) x Signal Orange (`#EF5F18`)
- **Outro:** 4.19s Triple-Circle Wipe Outro WITHOUT Mas Raka (clean upright Honda Vario 150 inside circle badge + follow bar)
- **Durasi Total:** 72.94s (2188 frames @ 30fps; `OUTRO_START = 68.754s`, `vo_outro_cta.mp3` @ `69.694s`)
- **Master Audio:** `audio_ep24_master.mp3` / `audio_ep24_master.wav` (48kHz stereo, `0%` BGM, `I: -14.0 LUFS`, `LRA: 2.1 LU`, `Peak: -1.5 dBFS`)
- **Master Video:** `EP24_Cara_Angkat_Motor_Matic_Roboh_MASTER_1080p.mp4`

## 1. Script & VO Alignment (`vo_ep24.mp3`: 68.754s)

| Scene | Time | Verbatim Narration | Visual Mechanics & Overlays |
| :--- | :--- | :--- | :--- |
| S01 | 0.00-5.25s | Motor metik roboh di parkiran, udah ditarik sekuat tenaga tapi nggak keangkat juga? | Sunlit parking lot; Vario fallen right (+73 deg); hunched rider tugs hopelessly (`MOTOR MATIC ROBOH? / JANGAN TARIK PAKAI TANGAN!`). |
| S02 | 5.25-9.45s | Bukan tenagamu yang kurang, tapi posisi badanmu yang kebalik. | Camera swings to highlight hunched pulling mistake + crimson upward pull vector (`POSISI BADAN KEBALIK`). |
| S03 | 9.45-13.95s | Berat motor metik itu sekitar sembilan puluh sampai seratus dua belas kilogram. | Low angle framing full fallen scooter silhouette (`90 - 112 KILOGRAM`). |
| S04 | 13.95-18.60s | Kalau kamu narik sambil membungkuk, beban itu langsung menekan tulang punggung bawah. | Deep Indigo X-Ray Studio: translucent hunched body shell showing sculpted L1-L5 lumbar discs glowing crimson under torque. |
| S05 | 18.60-23.85s | Padahal, otot terkuat di tubuh manusia bukan di lengan, tapi di paha dan kaki. | Deep Indigo X-Ray Studio: upright squat mannequin highlighting sculpted Quadriceps, Glute, and Calf muscles glowing orange. |
| S06 | 23.85-26.45s | Jadi, cukup pakai tiga langkah ini. | Return to sunlit parking lot (`3 LANGKAH RINGAN`). |
| S07a | 26.45-28.50s | Pertama, matikan mesin dulu. | Macro Keyless Cockpit Studio (`1/3 MATIKAN MESIN DULU`): rotary knob turns `I (ON)` -> `O (OFF)`, blue LED turns off. |
| S07b | 28.50-34.45s | Kalau motor jatuh ke kanan, turunkan standar sampingnya. Biar pas tegak, nggak kebablasan roboh ke kiri. | Left side stand (`ep24_side_stand.glb`) deploys cleanly (`STANDAR SAMPING SIAGA`) before lifting. |
| S08 | 34.45-40.45s | Kedua, berdiri membelakangi jok, jongkok sedikit, lalu tempelkan panggulmu ke sisi jok motor. | Step `2/3`: Rider turns 180 deg back-to-bike squat, pressing pelvis against the saddle (`PANGGUL NEMPEL JOK`). |
| S09 | 40.45-45.52s | Satu tangan pegang setang sambil tahan tuas rem, tangan satunya pegang behel belakang. | Rear-3/4 macro: left hand grips handlebar + brake lever, right hand grips rear grab rail (`TAHAN REM & BEHEL`). |
| S10 | 45.52-51.75s | Ketiga, jaga punggung tetap lurus. Dorong naik pelan pakai otot paha, sambil melangkah mundur. | Step `3/3`: Neutral straight spine + vibrant orange leg drive arrows + backward step cycle raising scooter cleanly. |
| S11 | 51.75-55.06s | Tangan cukup menahan pegangan, motor langsung tegak ringan! | Scooter lands smoothly at -10.5 deg resting on pre-deployed left side stand with green ground ripple (`MOTOR TEGAK AMAN!`). |
| S12 | 55.06-59.84s | Jadi, yang bikin terasa berat bukan motornya, tapi otot yang dipakai. | Clean White TOP-BOTTOM vertical comparison: Top fallen scooter + hunched lumbar red vs Bottom upright scooter + squat quad orange (`MEMBUNGKUK` vs `MEMBELAKANGI`). |
| S13 | 59.84-65.69s | Pas motor pernah ambruk, kamu tim angkat sendiri, atau tim nunggu abang-abang lewat? Tulis di komen. | Sunlit lot TOP-BOTTOM vertical poll (`TIM ANGKAT SENDIRI` on top, hero rider + Vario center, `TIM ABANG LEWAT` on bottom). |
| S14 | 65.69-68.754s | Jadi... jangan panik dulu. | Closing hero orbit beside parked Vario (`Jadi... jangan panik dulu.`). |
| S15 | 68.754-72.94s | `vo_outro_cta.mp3` (starts `69.694s`) | 4.19s Triple-Circle Wipe Outro WITHOUT Mas Raka: clean upright Vario hero orbit inside circle badge + follow bar. |

## 2. Blender 4.2.16 LTS & Production Assets
- Reused: `blender_pipeline/assets/motor_hero.glb`
- Upgraded Character Rig (`blender_pipeline/scripts/build_ep24_rider.py`):
  - `blender_pipeline/assets/ep24_rider.glb` (`~6.5 MB`, 23-bone hierarchical armature with `Hand_L/R` + articulated `Fingers_L/R`, sculpted 3D anatomical face + eyes/lips/brows/nose, closed-forehead Pearl-Ivory open-face helmet with Indigo stripe & smoked-clear visor, layered ponytail, sloped terracotta utility jacket + zipper/collar, indigo denim, flat athletic sneakers).
  - Exact hand-orientation + grip-pocket IK solver (`solveArmAndGripIK` + `alignFootFlat` in `ep24.html`) binding left/right hands 1:1 to near-side handlebar grips (`anchGripR`/`anchGripL`), rear grab rails (`anchBehelR`/`anchBehelL`), and `anchSideStand`.
- New (`blender_pipeline/scripts/build_ep24_blender_assets.py`):
  - `blender_pipeline/assets/ep24_side_stand.glb` (`SideStand_Bracket` + `SideStand_Pivot`)
  - `blender_pipeline/assets/ep24_biomech_xray.glb` (`Hunched_Pose_Root` + `Squat_Pose_Root`)
  - `blender_pipeline/assets/ep24_keyless_macro.glb` (`Keyless_Housing`, `Keyless_DialPlate`, `Keyless_LED_Ring`, `Knob_Pivot`)

## 3. Rules Updated (v2 Revision)
- Enforced permanent **Top-Bottom (`Atas-Bawah`) Vertical Comparison Rule** across `C:\Users\HP\.gemini\config\rules\jpd-comparison-vertical.md`, `.agents\rules\jpd-comparison-vertical.md`, `AGENTS.md`, `.agents\skills\jangan-panik-dulu\SKILL.md`, and `panduan_master_janganpanikdulu.md`.

## 3. Production Scripts & Delivery Kit
- Scene engine: `ep24.html` (`blur: 0.0` strictly enforced across all scenes)
- Audio builder: `scripts/build_master_audio_ep24.py`
- Preview capture: `scripts/snap_ep24_preview.mjs`
- MP4 renderer: `scripts/render_ep24_mp4.mjs`
- Thumbnails builder: `scripts/build_ep24_thumbnails.mjs`
- Delivery kit: `Publish_Kit_EP24/` (Master MP4, IG/TikTok/FB captions, YouTube SEO metadata, 3 PNG thumbnails + 3-option comparison sheet).
