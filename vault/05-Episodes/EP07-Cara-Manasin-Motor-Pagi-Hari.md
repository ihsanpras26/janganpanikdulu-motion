---
title: "EP07 - Cara Manasin Motor Pagi Hari? Jangan Langsung Geber!"
episode: 7
topic: "Mekanika Pelumasan Cold-Start Mesin Motor 4-Tak (Bahaya Langsung Geber vs Mitos Manasin 10 Menit)"
pillar: "Pilar B - Otomotif & Keselamatan Berkendara"
visual_engine: "Visual Engine v2 (Blender 4.2.16 LTS PBR Cutaway + Google Colab Cycles GPU)"
mascot: "Opsional (Zero-Character Realistic Mechanical Cutaway Hero)"
palette: "[[01-Brand-Identity-Orange-Blue|Option 2: White x Deep Indigo #261A66 x Solid Orange #EF5F18]]"
playbook: "[[07-Scriptwriting-DNA-Playbook]]"
status: blueprint-ready-for-blender-v2
---

# EP07 — Cara Manasin Motor Pagi Hari? Jangan Langsung Geber! (SCRIPT, ELEVENLABS VO KIT & BLENDER v2 STORYBOARD)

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
| **Pacing** | Tempo nyaman, **~3–6 detik per sudut kamera** mengikuti jeda klausa narasi. | Durasi target **~55–58 detik** (`174` kata + `4,19s` outro), perpindahan sudut tiap **4–6 detik** agar retensi terjaga tanpa terasa terburu-buru. |
| **Camera & Transisi** | Kamera stabil saat part internal bergerak + *slow push-in* lembut ke titik macro; **100% direct crisp cut**. | Direct cut sinkron jeda kalimat: **3/4 Isometric Cutaway → Low Macro Bak Oli → Side Cutaway Pompa Oli → Extreme Macro Piston & Ring → Isometric ECU → Sequence 3 Langkah → Hero Orbit**. |
| **Caption / Subtitle** | Lower-third (~75% ke bawah), font sans tebal putih + outline hitam, tanpa kotak background, **2–4 kata/tampilan**. | **Plus Jakarta Sans ExtraBold** putih `#FFFFFF` + outline gelap tegas (`#18142E` / `#121212`), **2–4 kata per frasa** di lower-third, aksen warna brand **Signal Orange (`#EF5F18`)** pada kata kunci penting, dan watermark tipis `@janganpanikdulu` (`composite_overlay.py --style clean_minimal`). |

> [!NOTE]
> **Keputusan Kreatif Sebelum Render di Device Berikutnya:** Pilih warna *studio cyclorama backdrop* di `jpd_studio.setup_studio(style=...)`:
> - `cyan_tech` (biru-cyan bersih & cerah seperti Referensi Video 2), atau
> - `indigo_jpd` (Deep Indigo `#261A66` khas brand `@janganpanikdulu` dengan *rim light* oranye `#EF5F18`).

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

## 5. Storyboard Shot-by-Shot Blender 4.2.16 LTS (`7 Shot`)

> [!IMPORTANT]
> **Aturan Tajam 100% (`DoF Purity Gate`)**: Frame 0 / Hook (`Shot 1`) dan seluruh shot cutaway mekanis utama wajib `blur: 0.0` (tanpa DoF buram pada subjek utama).

1. **Shot 1 (`0–7s` | Hook — 3/4 Isometric Cutaway, 100% Tajam):**
   Potongan cutaway blok mesin 4-tak dingin tampil langsung sejak Frame 0. Di latar melayang **teks 3D extrude `"10 MENIT"`** lalu meredup saat kamera melakukan *slow push-in* ke bagian dalam blok silinder.
2. **Shot 2 (`7–14s` | Bak Oli Bawah — Low Macro):**
   Kamera turun ke karter bawah: terlihat genangan **oli amber-emas kental mengilap** diam tenang di dasar mesin, sementara piston dan noken as di atas tampak kering.
3. **Shot 3 (`14–21s` | Pompa Oli Mulai Kerja — Side Cutaway):**
   Kruk as mulai berputar, pompa oli menyedot cairan amber naik perlahan melewati saluran sempit (*oil gallery*) menuju bagian atas.
4. **Shot 4 (`21–29s` | Bahaya Geber Tinggi — Extreme Macro Dinding Silinder):**
   Piston melesat cepat naik-turun sebelum aliran oli sampai ke atas. Muncul **cincin glow oranye-merah (`#EF5F18` / `#E11D48`)** di celah ring piston & dinding silinder yang bergesekan kering.
5. **Shot 5 (`29–39s` | Mitos 10 Menit & ECU — Isometric Clean + Teks 3D):**
   Potongan modul **ECU / injektor** menyala singkat mengatur semprotan stabil; tampilan **teks 3D `"10 MENIT"`** memunculkan indikator panas berlebih merah-oranye pada blok silinder yang diam statis.
6. **Shot 6 (`39–51s` | 3 Langkah Aman — Sequence Cutaway Halus):**
   - **Pertama**: Piston idle tenang stabil tanpa lonjakan RPM.
   - **Kedua**: Teks 3D **`"30-60 DETIK"`** + aliran oli amber naik penuh membasahi dinding silinder hingga **noken as & pegas katup krom** di atas; muncul **cincin glow hijau (`#0FA968`)**.
   - **Ketiga**: Putaran mesin naik halus dan stabil dengan lapisan oli mengilap merata.
7. **Shot 7 (`51–58s` | Payoff & Sign-Off — Hero Orbit Pelan):**
   Kamera mundur pelan menampilkan keseluruhan mesin cutaway yang bekerja mulus terlumasi rapi → lanjut ke outro `@janganpanikdulu` (`vo_outro_cta.mp3`).

---

## 6. Checklist Eksekusi di Device Berikutnya

1. `git pull origin main`
2. Kunci pilihan backdrop studio (`cyan_tech` vs `indigo_jpd`) dan finalisasi bila ada revisi kalimat naskah.
3. Generate `vo_ep07.mp3` di ElevenLabs dan bangun `audio_ep07_master.wav` (termasuk `vo_outro_cta.mp3`).
4. Buat script scene `blender_pipeline/scenes/ep07_cold_start_engine.py` di atas `blender_pipeline/jpd_studio.py` dan simpan `.blend` mode `cycles_colab`.
5. Render **3 frame preview lokal (`540×960`, 24 samples + OIDN)** untuk QA visual sebelum render penuh.
6. Render seluruh frame (`1080×1920`, 64 samples) via GPU lokal atau Google Colab (`blender_pipeline/colab/JPD_Blender_Cycles_Colab.ipynb`).
7. Komposit video + master audio + subtitle lower-third via `blender_pipeline/scripts/composite_overlay.py --style clean_minimal`.
