---
title: "EP21 - Kaca Helm Burem dan Silau Pas Hujan Malam: Jangan Seka atau Semprot Cairan Kaca Mobil!"
episode: 21
topic: "Fisika Dua Sisi Visor Helm Polikarbonat Saat Hujan Malam (Silau Air Melebar, Baret Pasir, Crazing Alkohol/Amonia, Embun Napas 37°C, dan Perawatan Sisi Luar vs Dalam)"
pillar: "Pilar B - Otomotif & Keselamatan Berkendara"
visual_engine: "Three.js r161 Realistic PBR + GLTFLoader (motor_hero.glb Honda Vario 150 + Blender 4.2 rider_hero.glb & glove_hero.glb) + High-Poly Full-Face Helmet & Optical Cutaways + Upgraded EP16 Brand Overlay"
mascot: "Blender 4.2.16 LTS Anatomically Posed Touring Rider (rider_hero.glb)"
audio_mode: "NO BGM / Zero Backsound - Pure VO (vo_ep21.mp3) + Realistic Rain, Visor, Spray & Rinse Foley SFX + Mandatory vo_outro_cta.mp3 (-14.0 LUFS, Peak -1.5 dBFS)"
palette: "[[01-Brand-Identity-Orange-Blue|Option 2: White x Deep Indigo #261A66 x Solid Orange #EF5F18]]"
playbook: "[[07-Scriptwriting-DNA-Playbook]]"
status: publish-kit-uploaded-gdrive
updated: 2026-12-12
---

# EP21 - Kaca Helm Burem dan Silau Pas Hujan Malam (MASTER RENDERED 1080p)

## 1. Spesifikasi Produksi Terkunci

| Parameter | Spesifikasi Terkunci |
| :--- | :--- |
| **Audio VO Utama** | `vo_ep21.mp3` (upload pengguna) dengan durasi **`69,878 detik`** (`44,1 kHz`, mono) |
| **Outro CTA Wajib** | `4,19 detik` (`69,88s - 74,07s`) dengan `vo_outro_cta.mp3` (*"Follow dulu, biar nggak panikan!"*) masuk di **`70,818s`** (`outro_start + 0,94s`) |
| **Total Durasi Master** | **`74,07 detik`** (**`2.222 frame @ 30 fps`**, `1080x1920`) |
| **Audio Master (`audio_ep21_master`)** | **0% BGM** (Pure VO + Foley hujan malam, klik visor, gesekan sarung tangan, semprotan trigger, goresan pasir, retak crazing, bilas air, angin, dan tempel stiker). Terukur **`-14.0 LUFS`**, **`LRA 2.1 LU`**, **`Peak -1.5 dBFS`**. |
| **Gaya Visual & Blur Gate** | **Realistic PBR 3D (`Three.js r161` + `RoomEnvironment` PMREM + `ACESFilmicToneMapping` + `PCFSoftShadowMap`)**, **`blur: 0.0`** tajam 100% di seluruh `24` scene. |
| **Overlay Brand (Upgrade EP16)** | Pill `@janganpanikdulu`, Hook Lockup `top: 236px`, Care Phase Tracker Pill, **Projected `.world-tag` + SVG Elbow Leader Lines** dengan titik jangkar 3D presisi, Split Showdown HUD, Karaoke Subtitle 1-4 kata (`bottom: 438px`), serta Silky Triple-Wipe Brand Outro. |

---

## 2. Validasi Fakta Teknis (Zero Angka Karangan)

1. **Material Polikarbonat & Risiko *Crazing*:** Mayoritas kaca helm (visor) terbuat dari plastik **polikarbonat** dengan lapisan pelindung anti gores di permukaannya. Cairan pembersih atau *water repellent* kaca mobil yang mengandung alkohol tinggi atau amonia dapat merusak lapisan pelindung dan menyerang rantai polimer polikarbonat hingga muncul jaringan retak rambut halus (*crazing*) dan buram permanen.
2. **Sisi Luar (Silau & Baret Pasir):** Air hujan yang menempel melebar di atas polikarbonat polos membelokkan serta memecah sorotan lampu kendaraan dari arah depan. Mengelap kaca dengan sarung tangan saat masih ada debu pasir menggores lapisan pelindung visor.
3. **Sisi Dalam (Embun Napas 37°C):** Napas manusia bersuhu sekitar **37°C** mengandung uap air hangat yang langsung mengembun menjadi jutaan titik air mikro (*kabut putih*) ketika menabrak sisi dalam plastik visor yang didinginkan udara hujan.
4. **Perawatan Terpisah Dua Sisi:**
   - **Bersih awal:** bilas pasir dengan air mengalir terlebih dulu lalu tepuk kering memakai lap *microfiber* bersih.
   - **Sisi luar:** semprot cairan *anti air* berlabel aman untuk plastik / khusus kaca helm agar air berkumpul menjadi butiran dan tersapu terpaan angin.
   - **Sisi dalam:** pasang stiker *anti embun* di balik kaca untuk meratakan uap napas menjadi lapisan bening yang tetap tembus pandang.

---

## 3. Arsitektur 6 Set 3D PBR (`ep21.html`)

1. **Stage 0 (`S01 - S05`, `S23`) - Jalan Malam Hujan:** Aspal basah reflektif dengan marka bergerak, lampu jalan hangat, siluet kota malam, mobil lawan dengan lampu depan + *starburst glare*, Honda Vario 150 (`motor_hero.glb`), pengendara berjaket Cordura, celana denim, dan sepatu bot hasil modeling **Blender 4.2.16 LTS** (`rider_hero.glb`, dibangun via `blender_pipeline/scripts/build_ep21_blender_assets.py`), helm *full-face* PBR ber-gasket mulus & visor artikulasi, sarung tangan kulit 5 jari (`glove_hero.glb`), serta 130 partikel hujan miring halus.
2. **Stage 1 (`S06 - S07`) - Studio Perbandingan Produk & Material:** Botol semprot *Cairan Kaca Mobil (Alkohol & Amonia)* menyemprot helm hingga visor ber-crazing, serta komparasi blok material **Kaca Silika** vs **Plastik Polikarbonat** berlapis pelindung.
3. **Stage 2 (`S08 - S11`) - Macro Cutaway Sisi Luar Visor:** Lempeng optik polikarbonat skala makro memperlihatkan pembiasan sinar lampu pada genangan air (*S08*), sarung tangan kulit Blender (`glove_hero.glb`) menyeret 16 butir pasir mengukir garis baret organik (*S09*), tetesan kimia mengikis lapisan pelindung secara acak alami (*S10*), dan cabang retak 3D *crazing* (*S11*).
4. **Stage 3 (`S12 - S13`) - Macro Cutaway Sisi Dalam (Embun 37°C):** Sisi luar berhujan dingin vs sisi dalam berhembus uap hangat oranye `37°C` yang mengembun menjadi 180 butir mikro putih hingga menghalangi cahaya lampu jalan.
5. **Stage 4 (`S14 - S20`) - Workshop Perawatan Visor:** Helm hero di atas dudukan studio menerima pancuran air pembilas pasir (*S15*), tepukan lap *microfiber* bertekstur (*S16*), semprotan cairan *anti air khusus visor plastik* (*S17*), sapuan angin kencang yang menerbangkan butiran air (*S18*), serta pemasangan stiker *anti embun* di sisi dalam yang membuat uap napas tetap bening (*S19 - S20*).
6. **Stage 5 (`S21 - S22`) - Dual-Side Orbit & 3D Split Showdown:** Orbit transisi luar ke dalam (*S21*) disambung split dua helm berputar (*Tutup Rapat Berkabut* vs *Buka Dikit Kena Hujan*) untuk pemicu debat komentar (*S22*), ditutup Hero Finale (*S23*) dan Silky Triple-Wipe Brand Outro (*S24*).

---

## 4. Rincian 24 Scene Preview (`00.00s - 74.07s`)

| Scene | Waktu | Potongan VO (`vo_ep21.mp3`) | Fokus Visual & Gerak Kamera |
| :---: | :---: | :--- | :--- |
| **S01** | `00.00 - 01.55s` | *"Hujan malam di jalan,"* | Tracking dolly menyusuri Vario 150 dan helm menembus hujan malam + Hook Card `KACA HELM BUREM`. |
| **S02** | `01.55 - 03.45s` | *"kaca helm ditutup berkabut,"* | Push-in ketat ke visor tertutup yang perlahan tertutupi kabut putih dari dalam. |
| **S03** | `03.45 - 05.20s` | *"dibuka mata perih."* | Visor terangkat sedikit (`+20°`), hujan miring menyusup ke celah mata. |
| **S04** | `05.20 - 06.80s` | *"Pas dilap sarung tangan,"* | Orbit rendah: sarung tangan mengusap visor basah hingga air melebar bergaris. |
| **S05** | `06.80 - 09.15s` | *"cahaya lampu malah pecah bikin silau."* | Dolly maju menembus visor basah ke arah lampu mobil lawan yang meledak silau. |
| **S06** | `09.15 - 12.60s` | *"Banyak juga yang nyemprot cairan anti air kaca mobil ke helm."* | Cut studio: botol *Cairan Kaca Mobil* menyemprot visor helm disertai ring bahaya merah. |
| **S07** | `12.60 - 16.85s` | *"Padahal bahannya plastik polikarbonat, sifatnya beda dari kaca mobil."* | Komparasi lateral blok *Kaca Silika* vs *Plastik Polikarbonat* melengkung. |
| **S08** | `16.85 - 21.10s` | *"Di sisi luar kaca, air yang melebar memecah sorotan lampu dari depan."* | Cutaway makro: sinar kuning paralel membias kacau ke segala arah di lapisan air luar. |
| **S09** | `21.10 - 24.45s` | *"Ngelap pakai sarung tangan bikin pasir menggores kaca helm."* | Tracking makro mengikuti tepi sarung tangan menyeret butiran pasir mengukir baret. |
| **S10** | `24.45 - 29.15s` | *"Alkohol atau amonia dari cairan kaca mobil juga merusak lapisan pelindung kacanya."* | Orbit ke lapisan *anti-scratch* yang melepuh terkikis tetesan kimia merah. |
| **S11** | `29.15 - 32.65s` | *"Plastik polikarbonat bisa retak halus dan buram permanen."* | Zoom lambat saat jaring retak 3D *crazing* menjalar dan memburamkan inti plastik. |
| **S12** | `32.65 - 36.80s` | *"Di sisi dalam, nafas hangat 37 derajat menabrak kaca dingin."* | Whip-pan cutaway sisi dalam: hujan biru dingin di luar vs kepulan hangat `37°C` di dalam. |
| **S13** | `36.80 - 40.70s` | *"Uap air langsung mengembun jadi kabut putih yang menghalangi pandangan."* | Pull-back saat 180 butir embun putih menutup seluruh kaca dan meredupkan lampu jalan. |
| **S14** | `40.70 - 43.50s` | *"Cara rawatnya cukup sesuaikan sisi kacanya."* | Workshop orbit helm dengan busur sorot oranye (*Sisi Luar*) dan biru (*Sisi Dalam*). |
| **S15** | `43.50 - 45.80s` | *"Kalau berpasir, bilas air mengalir,"* | Step `1`: pancuran air bening membilas debu pasir dari visor tanpa disentuh tangan. |
| **S16** | `45.80 - 48.00s` | *"lalu tepuk kering pakai lap microfiber."* | Step `1`: kain *microfiber* biru tua menepuk lembut permukaan visor hingga kering bersih. |
| **S17** | `48.00 - 51.40s` | *"Sisi luar semprot cairan anti air khusus kaca helm plastik."* | Step `2`: botol semprot aman plastik melapisi sisi luar dengan kabut pelindung hijau. |
| **S18** | `51.40 - 54.55s` | *"Air hujan jadi butiran lalu langsung tersapu angin."* | Tracking samping dinamis: butiran air bulat meluncur cepat tersapu garis angin malam. |
| **S19** | `54.55 - 56.85s` | *"Sisi dalam pasang stiker anti embun"* | Step `3`: kamera menyelam ke belakang helm saat stiker anti embun menempel presisi di sisi dalam. |
| **S20** | `56.85 - 59.15s` | *"supaya uap nafas merata dan tetap bening."* | Makro dalam: uap napas `37°C` mengenai stiker tanpa embun dan tetap tembus pandang. |
| **S21** | `59.15 - 63.20s` | *"Jadi, sisi luar butuh anti air, sisi dalam butuh anti embun."* | Orbit kontras dua sisi: dari butiran luar ke kejernihan stiker dalam. |
| **S22** | `63.20 - 67.55s` | *"Hujan malam, kamu pilih tutup kaca rapat atau buka sedikit? Tulis di komen."* | Split 3D Showdown dua helm berputar: `TUTUP RAPAT` (kabut) vs `BUKA DIKIT` (hujan). |
| **S23** | `67.55 - 69.88s` | *"Jadi... jangan panik dulu."* | Hero Finale jalan malam bersama Vario 150 dengan visor jernih bebas kabut & silau. |
| **S24** | `69.88 - 74.07s` | **Outro CTA (`4,19s`)** | Silky Triple-Wipe (`#EF5F18` -> `#261A66` -> `#FFFFFF`) + Helm 3D di badge + klik `+ Ikuti` `@janganpanikdulu`. |

## 5. Verifikasi Render Master Final

| Parameter | Nilai Terukur |
| :--- | :--- |
| **Master MP4** | `EP21_Kaca_Helm_Burem_Silau_Hujan_Malam_MASTER_1080p.mp4` (`64.92 MB`) |
| **Render Script** | `scripts/render_ep21_mp4.mjs` (8 chunk paralel `gpu-angle`, CRF 13 `yuv420p` `bt709`) |
| **Resolusi & FPS** | `1080x1920`, `2222` frame, `74.067s` pada `30.00 fps` |
| **Decode Integrity** | `CLEAN (0 errors)` |
| **Frozen-Time Check** | `0.2s low-delta total \| PASS (no hold >= 0.6s)` |
| **Audio EBU R128** | `-14 LUFS`, `LRA 2.1 LU`, True Peak `-1.4 dBFS` (`48 kHz` stereo AAC `320k`, `0% BGM`) |
| **Contact Sheets QA** | `qa_sheets_ep21/qa-sheet-01.png`, `qa-sheet-02.png`, `qa-sheet-03.png` (visual pass `0s-74s`) |

## 6. Publish Kit & Upload Google Drive

- **Folder Lokal:** `Publish_Kit_EP21/`
- **Script Thumbnail:** `scripts/build_ep21_thumbnails.mjs` (`blur: 0`, contact sheet 3 opsi di `Publish_Kit_EP21/thumb_ep21_3_opsi_sheet.jpg` dan `vault/assets/ep21_thumb_3opsi_sheet.jpg`)
- **Google Drive Folder:** `EP21 - Kaca Helm Burem dan Silau Pas Hujan Malam`
- **Google Drive Folder ID:** `1qKbyUOg_rdLr8iBx6_NBgo8rgzigWj4Q`
- **Google Drive URL:** `https://drive.google.com/drive/folders/1qKbyUOg_rdLr8iBx6_NBgo8rgzigWj4Q`

| File Publish Kit | ID Google Drive | Ukuran Terukur |
| :--- | :--- | :--- |
| `01_EP21_Kaca_Helm_Burem_Silau_Hujan_Malam_MASTER_1080p.mp4` | `1tRfJqLCCxbm4V0nmFi_nYAfjn7poJQ-d` | `64.9 MB` |
| `02a_Caption_Instagram_Reels_EP21.txt` | `153wUZWvdxB7lhBbFl5gAyPLpEUrZhbuW` | `1.3 KB` |
| `02b_Caption_TikTok_Simpel_EP21.txt` | `1o6e3orSZJ_ZCqqzDW4BbAg1rG-UE_JK_` | `515 B` |
| `02c_Caption_Facebook_Reels_EP21.txt` | `1NmdfP3kFZQ8GXx40zbQsYhjgylwYONca` | `1.3 KB` |
| `03_Metadata_YouTube_SEO_EP21.txt` | `13hQHraZuCdDptByWn0PR-4Es2HigoNyJ` | `1.9 KB` |
| `04_Thumbnail_Opsi_1_Kaca_Helm_Burem_Hujan_Malam.png` | `1dmt0G470-MsVpLpoNNuUp-rUXGOeSNKA` | `902.0 KB` |
| `05_Thumbnail_Opsi_2_Jangan_Semprot_Cairan_Kaca_Mobil.png` | `1SSXyjmXGaWlXLi7r49JSQLXUTIgmrZxH` | `580.1 KB` |
| `06_Thumbnail_Opsi_3_Tutup_Rapat_VS_Buka_Dikit.png` | `1BuO4LpcnwqKOYN1WTOzwkEkYx2UahS0x` | `786.4 KB` |
| `thumb_ep21_3_opsi_sheet.jpg` | `1xLflnU6tt4LGM-oH0v97mMgQpD9-ig7L` | `261.1 KB` |
