# EP22: Rahasia Fisika Standar Tengah Motor Matic

- **Channel:** @janganpanikdulu
- **Format:** 1080x1920 Vertical Motion Graphic + PBR 3D (Blender 4.2.16 LTS + Three.js r161 + GSAP)
- **Durasi Total:** 59.75s (1793 frames @ 30fps; `OUTRO_START = 55.562s`, `4.19s` Triple-Wipe Outro CTA)
- **Master Audio:** `audio_ep22_master.mp3` / `audio_ep22_master.wav` (48kHz, `0%` BGM, `I: -14.0 LUFS`, `LRA: 2.1 LU`, `Peak: -1.5 dBFS`)
- **Master Video:** `EP22_Rahasia_Fisika_Standar_Tengah_Motor_Matic_MASTER_1080p.mp4`

## 1. Script & ElevenLabs Senandika VO Alignment (`vo_ep22.mp3`: 55.562s)

| Scene | Time | Verbatim Narration | Visual Mechanics & Overlays |
| :--- | :--- | :--- | :--- |
| S01 | 0.00-4.42s | Mau standar tengah motor matic, ditarik sekuat tenaga tapi nggak naik-naik? | Sunlit parking lot hero shot; rider tugs backward helplessly (`#hook-card`: `STANDAR TENGAH SUSAH NAIK?`). |
| S02 | 4.42-8.33s | Bukan tenagamu yang kurang, tapi arah gayanya yang kebalik. | 3D Force Vectors contrast backward pull (red) vs vertical push (orange). |
| S03 | 8.33-12.12s | Kebanyakan orang refleks narik motor ke belakang pakai otot tangan. | Medium close-up left-rear showing forearm/hand strain pulling backward (`Tarik ke Belakang`). |
| S04 | 12.12-16.10s | Cara itu bikin lenganmu melawan seluruh bobot motor sendirian. | Wide shot highlighting full load fighting the arms (`Beban Penuh ke Lengan`). |
| S05 | 16.10-19.93s | Padahal, standar tengah bekerja pakai prinsip tuas pengungkit. | Transition to Deep Indigo Cutaway Studio with 3D lever-fulcrum beam demo. |
| S06 | 19.93-24.17s | Dua kaki besinya jadi titik tumpu, dan pedalnya jadi lengan tuas. | Macro cutaway highlighting `Titik Tumpu (2 Kaki)` and protruding `Lengan Tuas (Pedal)` on `ep22_center_stand.glb`. |
| S07 | 24.17-26.63s | Jadi cukup lakukan tiga langkah ini. | Return to daylight parking lot; step pill initializes. |
| S08 | 26.63-31.72s | Pertama, luruskan setang di jalan rata, lalu tangan kanan pegang behel belakang. | Step `1 / 3`: `frontSteeringPivot` rotates from +16 deg to 0 deg straight while left/right hands grasp grip & `behel belakang`. |
| S09 | 31.72-36.05s | Kedua, turunkan standar sampai kedua kakinya menapak rata di aspal. | Step `2 / 3`: S09a shows -6.5 deg lean (1 foot hovering) -> S09b upright level dual-foot `KLIK-TAP!` touchdown. |
| S10 | 36.05-40.58s | Ketiga, injak pedal lurus ke bawah pakai berat badanmu, seperti naik tangga. | Step `3 / 3`: Rider steps vertically downward onto pedal pad (`Dorong Lurus ke Bawah`), shifting body weight cleanly. |
| S11 | 40.58-44.26s | Tangan kanan cukup bantu mengarahkan, motor langsung naik ringan! | Over-center lock (`KLANG!`); rear wheel elevates +9.6 cm clearly off sunlit asphalt (`Ban Belakang Terangkat`). |
| S12 | 44.26-48.25s | Jadi yang bikin berat bukan motornya, tapi cara nariknya. | Clean white side-by-side miniature comparison (`Tarik Otot Lengan` vs `Injak Berat Badan`). |
| S13 | 48.25-53.15s | Kamu tim sekali injak naik, atau tim minta tolong tukang parkir? Tulis di komen. | Split poll showdown (`TIM A: Sekali Injak Naik` vs `TIM B: Minta Tukang Parkir`). |
| S14 | 53.15-55.562s | Jadi... jangan panik dulu. | Closing hero sign-off shot. |
| S15 | 55.562-59.75s | `vo_outro_cta.mp3` (starts `56.502s`) | 4.19s Silky Triple-Wipe Outro CTA inside circular frame (`@janganpanikdulu`). |

## 2. Blender 4.2.16 LTS & Production Assets
- `blender_pipeline/assets/motor_hero.glb` (existing Vario 150 model split cleanly into `frontSteeringPivot` + chassis; `Object_25` engine kept intact).
- `blender_pipeline/assets/ep22_center_stand.glb` (`Stand_Pivot` + `Stand_Bracket` + horizontal ribbed `Stand_PedalPad` cleared outside CVT cover + curved foot rockers).
- `blender_pipeline/assets/ep22_rider_standing.glb` (rigged `SkinnedMesh` + `Rider_Armature` solved via analytical 2-bone IK in `ep22.html`).
- `blender_pipeline/assets/ep22_sneaker_hero.glb`.

## 3. Production Scripts & Output Files
- Scene engine: `ep22.html` (`blur: 0.0` strictly enforced).
- Audio builder: `scripts/build_master_audio_ep22.py`
- Preview capture: `scripts/snap_ep22_preview.mjs`
- MP4 renderer: `scripts/render_ep22_mp4.mjs`
- Thumbnails builder: `scripts/build_ep22_thumbnails.mjs`
- Delivery kit: `Publish_Kit_EP22/` (Master MP4, IG/TikTok/FB captions, YouTube SEO metadata, 3 PNG thumbnails + 3-option comparison sheet).
