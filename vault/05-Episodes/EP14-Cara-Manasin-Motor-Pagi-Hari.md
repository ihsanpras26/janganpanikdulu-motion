---
title: "EP14 - Cara Manasin Motor Pagi Hari? Jangan Langsung Geber!"
episode: 14
topic: "Mekanika Pelumasan Cold-Start Mesin Motor 4-Tak (Bahaya Langsung Geber vs Mitos Manasin 10 Menit)"
pillar: "Pilar B - Otomotif & Keselamatan Berkendara"
visual_engine: "Three.js r161 Realistic PBR + GLTFLoader (motor_hero.glb Honda Vario 150) — Local Render (Blender 4.2.16 Scene Archived)"
mascot: "Opsional (Zero-Character Realistic Mechanical Cutaway Hero)"
palette: "[[01-Brand-Identity-Orange-Blue|Option 2: White x Deep Indigo #261A66 x Solid Orange #EF5F18]]"
studio_backdrop: "indigo_jpd (Deep Indigo #261A66 + Rim Orange #EF5F18)"
playbook: "[[07-Scriptwriting-DNA-Playbook]]"
status: master-1080p-ready
---

# EP14 — Cara Manasin Motor Pagi Hari? Jangan Langsung Geber! (SCRIPT, MASTER AUDIO & BLENDER v2 STORYBOARD)

## 1. Riset & Validasi Mekanis (Faktual, Tanpa Angka Karangan)

1. **Gravitasi & Viskositas Oli Saat Mesin Dingin**:
   - Saat motor mati semalaman, gravitasi menarik hampir seluruh oli turun mengendap di bak bawah mesin (karter / *oil sump*).
   - Pada suhu dingin, viskositas oli jauh lebih kental dibanding saat mesin berada di suhu kerja.
2. **Waktu Sirkulasi Pompa Oli & Risiko Langsung Geber**:
   - Begitu tombol starter ditekan, pompa oli membutuhkan beberapa detik pertama (sekitar **2–4 detik**) untuk membangun tekanan dan mendorong oli naik melalui saluran sempit (*oil gallery*) hingga melumasi dinding silinder, piston, dan noken as (*camshaft*) di kepala silinder.
   - Menggeber tuas gas ke RPM tinggi sebelum lapisan oli merata dan sebelum komponen logam memuai ke toleransi kerja ideal memperberat gesekan langsung logam-ketemu-logam serta mempercepat keausan dinding silinder dan noken as.
3. **Kenapa Memanaskan 10 Menit di Tempat Tidak Perlu (Sistem Injeksi / EFI)**:
   - Motor injeksi (*EFI*) modern memakai **ECU** yang otomatis mengatur campuran udara-bensin dan menaikkan putaran stasioner saat mesin dingin.
   - Mendiamkan mesin menyala di tempat hingga **10 menit** hanya memboroskan bahan bakar dan menciptakan panas tidak merata pada blok mesin (terutama pada mesin berpendingin udara).
4. **Protokol Aman Standar Pabrikan (Honda / Yamaha)**:
   - **Langkah 1**: Nyalakan mesin tanpa memutar tuas gas (untuk motor karburator lama, gunakan *choke* seperlunya sesuai manual, bukan memelintir gas).
   - **Langkah 2**: Diamkan stasioner sekitar **30 sampai 60 detik** agar tekanan dan sirkulasi oli mencapai seluruh bagian atas mesin.
   - **Langkah 3**: Langsung jalankan motor secara perlahan dengan bukaan gas rendah selama beberapa menit pertama supaya suhu mesin, oli, dan komponen penggerak naik secara merata.

---

## 2. Bedah Referensi Visual (`@iqbalsuryapr` Threads) & Adaptasi Branding `@janganpanikdulu`

* **Referensi 1**: `https://www.threads.com/share/D5Xhs8dCN` (`@iqbalsuryapr` — Popcorn Kernel Explainer, `33s`): *macro* cairan minyak glossy + pencahayaan hangat terarah + bokeh lembut + potongan shot cepat mengikuti klausa narasi.
* **Referensi 2**: `https://www.threads.com/share/GiWPyhN6T` (`@iqbalsuryapr` — Pin-Tumbler Padlock Cutaway, `85s`): studio radial bersih + logam *cast steel* bertekstur + *brushed metal* + krom cermin + pegas heliks presisi + **cincin glow 3D** + **teks 3D extrude** (`"100,000"`).

| Elemen | DNA Referensi | Adaptasi Branding `@janganpanikdulu` (EP07) |
| :--- | :--- | :--- |
| **Detail Visual 3D** | Material PBR logam anisotropik, tekstur *cast metal*, krom reflektif, cairan minyak glossy, cincin glow & teks 3D extrude. | Cutaway **blok mesin 1-silinder 4-tak**: blok *cast aluminum* bertekstur, piston & ring baja *brushed*, klep + pegas katup krom, **cairan oli amber glossy** di saluran oli, **cincin glow 3D** (`#EF5F18` / `#E11D48` saat gesek kering → `#0FA968` saat oli merata), serta **teks 3D extrude** (`"10 MENIT"` & `"30-60 DETIK"`). |
| **Pacing** | Tempo nyaman, **~3–6 detik per sudut kamera** mengikuti jeda klausa narasi. | Durasi terukur **`68,21s` VO + `4,19s` outro = `72,40s` (`2172` frame @ `30 fps`)**, perpindahan sudut langsung mengikuti jeda kalimat. |
| **Camera & Transisi** | Kamera stabil saat part internal bergerak + *slow push-in* lembut ke titik macro; **100% direct crisp cut**. | Direct cut sinkron jeda kalimat: **3/4 Isometric Cutaway → Low Macro Bak Oli → Side Cutaway Pompa Oli → Extreme Macro Piston & Ring → Isometric ECU → Sequence 3 Langkah → Hero Orbit → Clean Brand Outro**. |
| **Caption / Subtitle** | Lower-third (~75% ke bawah), font sans tebal putih + outline hitam, tanpa kotak background, **2–4 kata/tampilan**. | **Plus Jakarta Sans ExtraBold** putih `#FFFFFF` + outline gelap tegas (`#18142E` / `#121212`), **2–5 kata per frasa** di lower-third, aksen warna brand **Signal Orange (`#EF5F18`)** pada kata kunci penting, dan watermark tipis `@janganpanikdulu` (`composite_overlay.py --style clean_minimal`). |

> [!NOTE]
> **Keputusan Visual Terkunci (EP14):** Memakai *studio cyclorama backdrop* **`indigo_jpd`** (Deep Indigo `#261A66` + *rim light* Signal Orange `#EF5F18`) di `jpd_studio.setup_studio(style="indigo_jpd")`.

---

## 3. Naskah Utama — Opsi C (`174 Kata` | Estimasi `~55–58 Detik` VO + `4,19 Detik` Outro)

```text
Katanya motor injeksi nggak perlu dipanasin, tapi ada juga yang manasin sampai sepuluh menit.
Dua-duanya keliru.
Lihat apa yang terjadi di dalam mesinmu saat pagi hari.

Semalaman motor mati, hampir seluruh oli turun mengendap di dasar mesin.
Saat dingin, oli juga lebih kental.
Begitu starter ditekan, pompa butuh beberapa detik pertama untuk mendorong oli naik ke silinder dan noken as.
Kalau gas langsung kamu geber tinggi, piston melesat kencang sebelum lapisan oli merata.
Gesekan logam jadi berat dan mesin lebih cepat aus.

Sebaliknya, manasin mesin sampai sepuluh menit juga nggak perlu.
Motor injeksi punya ECU yang otomatis mengatur putaran mesin saat dingin.
Diam terlalu lama cuma bikin bensin boros dan panas tidak merata.

Jadi pagi hari, cukup lakukan tiga langkah ini.
Pertama, nyalakan mesin tanpa memutar tuas gas.
Kedua, tunggu tiga puluh sampai enam puluh detik agar oli naik penuh.
Ketiga, jalan pelan dengan bukaan gas rendah di beberapa menit awal.

Jadi yang bikin mesin aus bukan lupa manasin lama, tapi memaksa mesin kerja berat saat olinya belum naik.
Jadi... jangan panik dulu.
```

---

## 4. Kit ElevenLabs Voiceover

### A. Teks Siap Copy-Paste ke ElevenLabs (Phonetic-Optimized Tanpa Tag)
*(Angka ditulis dalam huruf untuk pelafalan bahasa Indonesia yang natural dan ekstraksi timestamp yang presisi.)*

```text
Katanya motor injeksi nggak perlu dipanasin, tapi ada juga yang manasin sampai sepuluh menit.
Dua-duanya keliru.
Lihat apa yang terjadi di dalam mesinmu saat pagi hari.

Semalaman motor mati, hampir seluruh oli turun mengendap di dasar mesin.
Saat dingin, oli juga lebih kental.
Begitu starter ditekan, pompa butuh beberapa detik pertama untuk mendorong oli naik ke silinder dan noken as.
Kalau gas langsung kamu geber tinggi, piston melesat kencang sebelum lapisan oli merata.
Gesekan logam jadi berat dan mesin lebih cepat aus.

Sebaliknya, manasin mesin sampai sepuluh menit juga nggak perlu.
Motor injeksi punya ECU yang otomatis mengatur putaran mesin saat dingin.
Diam terlalu lama cuma bikin bensin boros dan panas tidak merata.

Jadi pagi hari, cukup lakukan tiga langkah ini.
Pertama, nyalakan mesin tanpa memutar tuas gas.
Kedua, tunggu tiga puluh sampai enam puluh detik agar oli naik penuh.
Ketiga, jalan pelan dengan bukaan gas rendah di beberapa menit awal.

Jadi yang bikin mesin aus bukan lupa manasin lama, tapi memaksa mesin kerja berat saat olinya belum naik.
Jadi... jangan panik dulu.
```

### B. Teks dengan Expression Tags (Opsional untuk Model v3/v4)

```text
[curious, engaging] Katanya motor injeksi nggak perlu dipanasin, tapi ada juga yang manasin sampai sepuluh menit.
[firm, punchy] Dua-duanya keliru.
Lihat apa yang terjadi di dalam mesinmu saat pagi hari.

[clear, informative] Semalaman motor mati, hampir seluruh oli turun mengendap di dasar mesin.
Saat dingin, oli juga lebih kental.
Begitu starter ditekan, pompa butuh beberapa detik pertama untuk mendorong oli naik ke silinder dan noken as.
[serious] Kalau gas langsung kamu geber tinggi, piston melesat kencang sebelum lapisan oli merata.
Gesekan logam jadi berat dan mesin lebih cepat aus.

[calm, clear] Sebaliknya, manasin mesin sampai sepuluh menit juga nggak perlu.
Motor injeksi punya ECU yang otomatis mengatur putaran mesin saat dingin.
Diam terlalu lama cuma bikin bensin boros dan panas tidak merata.

[calm, authoritative] Jadi pagi hari, cukup lakukan tiga langkah ini.
Pertama, nyalakan mesin tanpa memutar tuas gas.
Kedua, tunggu tiga puluh sampai enam puluh detik agar oli naik penuh.
Ketiga, jalan pelan dengan bukaan gas rendah di beberapa menit awal.

[thoughtful] Jadi yang bikin mesin aus bukan lupa manasin lama, tapi memaksa mesin kerja berat saat olinya belum naik.
[warm, calm smile] Jadi... jangan panik dulu.
```

### C. Catatan Produksi Audio
* **Slider Speed ElevenLabs**: `1.04` – `1.08` *(ritme tenang, jelas, namun tidak lamban)*.
* **Mandatory Outro CTA**: Wajib menyertakan `vo_outro_cta.mp3` (`"Follow dulu, biar nggak panikan!"`, `~2.51s`, RMS-matched) saat menyusun master audio episode.

---

## 5. Storyboard Director's Cut Blender 4.2.16 LTS (`18 Scene / 5 Set 3D` | `2172 Frame @ 30fps`)

> [!IMPORTANT]
> **Aturan Tajam 100% (`DoF Purity Gate`)**: Frame 0 / Hook (`S01`) dan seluruh shot mekanis/motor wajib `blur: 0.0` (tanpa DoF buram pada subjek utama). Pergantian antar-shot tiap `2.5–5.5` detik memakai direct cut sinkron jeda VO dengan `Studio_Light_Rig` bergerak mengikuti setiap set (`indigo_jpd`: Deep Indigo `#261A66` + Rim Orange `#EF5F18`).

- **Set 1 (`X = 0`) — Motor 3D Realistis (Honda Vario 150) di Garasi Pagi Reflektif:**
  - `S01` (`0.00–2.80s` | `1–84`): Hero push-in motor 3D **Honda Vario 150** (*Pearl Metallic White × Signal Orange* kaliper & shock + lampu sorot LED depan) di lantai epoksi garasi reflektif (`indigo_jpd`).
  - `S02` (`2.80–5.29s` | `85–158`): Rear 3/4 kepulan uap asap knalpot halus keluar tepat dari ujung muffler kanan + Stopwatch 3D `"10:00"` (`#EF5F18` / gelap).
  - `S03` (`5.29–7.13s` | `159–214`): Snap zoom + palang silang merah 3D `"X"` menghantam `"10:00"`.
  - `S04` (`7.13–10.27s` | `215–308`): Kamera menukik masuk ke blok mesin motor bagian bawah.
  - `S11` (`32.07–35.76s` | `963–1072`): Motor menyala stasioner di garasi + teks `"10 MENIT"` dicoret garis merah.
  - `S17` (`59.22–68.21s` | `1777–2046`): Hero orbit penuh di sekitar motor 3D (*"Jadi... jangan panik dulu."*).
- **Set 2 (`X = 12`) — Kokpit Motor Macro (Stang, Starter, Tuas Gas, Speedometer Digital):**
  - `S07` (`17.40–18.94s` | `523–568`): Tombol starter elektrik ditekan masuk + dashboard digital menyala.
  - `S09` (`23.82–25.76s` | `715–772`): Grip gas dipuntir `65°` + 10 bar takometer melesat ke REDLINE `"8500 RPM"`.
  - `S13a` (`40.35–42.33s` | `1211–1270`): Indikator bar bensin (`FUEL`) merosot cepat ke bar merah.
  - `S14` (`44.29–50.94s` | `1329–1528`): Badge `"1"` + starter ditekan halus sementara grip gas tetap diam (`#0FA968` safe ring).
- **Set 3 (`X = 24`) — Cutaway Mesin 4-Tak Organik (Silinder, Busi, Pompa Oli, Percikan Api):**
  - `S05` (`10.27–14.92s` | `309–447`): Tetesan oli amber jatuh mengikuti gravitasi menuju bak bawah.
  - `S06` (`14.92–17.40s` | `448–522`): Low macro genangan oli kental dingin di bak karter.
  - `S08` (`18.94–23.82s` | `569–714`): Dua roda gigi kuningan pompa oli berputar mendorong aliran oli naik ke galeri samping.
  - `S10` (`25.76–32.07s` | `773–962`): Piston melesat kencang kering + **percikan api gesekan 3D** + cincin merah `#E11D48`.
  - `S15` (`50.94–55.07s` | `1529–1652`): Badge `"2"` + `"30-60 DETIK"` + aliran oli amber membanjiri seluruh kepala silinder & noken as (`#0FA968`).
- **Set 4 (`X = 36`) — Sistem Injeksi EFI (Modul ECU, Pulsa Data, Kabut Injektor & Silinder Panas):**
  - `S12` (`35.76–40.35s` | `1073–1210`): Modul `ECU` mengirim pulsa hijau ke nozel injektor yang menyemprotkan kabut bensin halus ke intake port.
  - `S13b` (`42.33–44.29s` | `1271–1328`): Blok silinder statis memanas tidak merata di sirip bagian atas.
- **Set 5 (`X = 48`) — Jalan Aspal Pagi (`S16`):**
  - `S16` (`55.07–59.22s` | `1653–1776`): Badge `"3"` + **Honda Vario 150** melaju halus di atas jalan aspal bertekstur (*micro-bob* suspensi, roda depan/belakang + cakram rem berputar, tiang reflektor & marka garis putus-putus bergerak).
- **Outro (`X = 60`) — Brand Lockup `@janganpanikdulu` (`S18`):**
  - `S18` (`68.21–72.40s` | `2047–2172`): Panggung 3D `@janganpanikdulu` + pill `#EF5F18` sinkron dengan `vo_outro_cta.mp3`.

> [!NOTE]
> **Aset & Atribusi 3D Hero Motor:**
> - **File Lokal:** `blender_pipeline/assets/motor_hero.glb` (`3.33 MB`, hasil optimasi & deklimasi aman `900.571 → 74.928 faces`, panjang ternormalisasi `1.93 m`, pivot roda depan/belakang terpisah, finishing custom JPD Pearl White × Signal Orange). Mengganti file `.glb` lain di path tersebut otomatis ter-load oleh `load_hero_motorcycle()`.
> - **Kredit Lisensi (CC Attribution):** *"Honda Vario 150 0"* by **seenkonkgrng** (`@idnafaakn`), berlisensi **CC Attribution** — https://sketchfab.com/3d-models/honda-vario-150-0-7092ec8980ff4190845fd441918d89f5

---

## 6. Checklist Eksekusi EP14

1. [x] Perbaiki kode episode ke `EP14` di Vault & MOC + kunci backdrop `indigo_jpd`.
2. [x] Ingest `vo_ep14.mp3` (`68.206s`) dan bangun `audio_ep14_master.wav/.mp3` (`72.40s`, `-14 LUFS`, termasuk `vo_outro_cta.mp3`) via `scripts/build_master_audio_ep14.py`.
3. [x] Impor & optimasi aset 3D **Honda Vario 150** via Blender MCP Sketchfab (`blender_pipeline/assets/motor_hero.glb`, `74.928` faces, `3.33 MB`) serta integrasikan ke Set 1 & Set 5 di `blender_pipeline/scenes/ep14_cold_start_engine.py` (`ep14_cold_start_engine.blend`, `8.36 MB`, mode `cycles_colab`).
4. [x] Render preview lokal (`540×960`, 20 samples + OIDN) + contact sheet `ep14_v2_contact_sheet.jpg` & verifikasi visual (Vario realistis, asap knalpot uap lembut, roda berputar).
5. [x] Konversi & bangun `ep14.html` versi **Three.js r161 Realistic PBR Lokal** (`motor_hero.glb`, kokpit makro, cutaway mesin 4-tak + pompa oli + percikan gesekan, ECU + injektor, `blur: 0.0`) lalu render `EP14_Cara_Manasin_Motor_Pagi_Hari_MASTER_1080p.mp4` (`97.72 MB`, `2172 frame`, `-14 LUFS`, `0 decode errors`, `0.1s` low-delta total / PASS) via `scripts/render_ep14_mp4.mjs` + `scripts/qa_check_video.mjs`.
6. [x] Bangun 3 opsi thumbnail (`scripts/build_ep14_thumbnails.mjs`) + `Publish_Kit_EP14/` (Caption IG Reels, TikTok, Facebook Reels, Metadata YouTube Shorts) dan upload + verifikasi seluruh 9 file ke Google Drive (`https://drive.google.com/drive/folders/1M4X3YawvIsTOb9jqP_a4_ppgHGTiJoyH`).
