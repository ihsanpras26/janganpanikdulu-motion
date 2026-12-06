---
title: "10 — Reference Visual Standard: Bedah Gaya @kitabedah.id (`rea-video` Forensics)"
tags:
  - reference
  - visual-standard
  - rea-video
  - kitabedah
  - cg-3d
  - blender
  - threejs
updated: 2026-12-06
status: active
---

# 10 — Reference Visual Standard: Bedah Gaya `@kitabedah.id`

Dokumen ini menjadi benchmark visual resmi mulai **EP18+** hasil reverse-engineering dua video referensi otomotif dari **`@kitabedah.id` (`@KitaBedah`)** menggunakan **`rea-video`** dan inspeksi langsung *contact sheet* serta 8 *keyframe* penuh `1080×1920`.

---

## 1. Ringkasan Forensik `rea-video` (2 Video Referensi)

| Metrik | Video 1: *Oli Bekas untuk Rantai Motor* (`QEONyICg1DM`) | Video 2: *Klep Mesin Disetel Rapat* (`kMzBbnpqwT0`) |
| :--- | :--- | :--- |
| **File Lokal** | [kitabedah_oli_rantai.mp4](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/kitabedah_oli_rantai.mp4) | [kitabedah_mesin_klep.mp4](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/kitabedah_mesin_klep.mp4) |
| **Performa Publik (YT Mirror)** | ~72.000 views | ~7.400 views |
| **Resolusi & FPS** | `1080×1920` (9:16), `30,00 fps`, `60,47s` | `1080×1920` (9:16), `30,00 fps`, `63,53s` |
| **Deteksi Shot & Ritme** | **2 segmen kontinu** (`0–29,87s`, `29,87–60,47s`), kamera `smooth_move` tanpa hard cut PPT | **1 segmen kontinu** (`0–63,53s`), kamera terus bergerak halus dari makro ruang bakar ke bengkel |
| **Pipeline Produksi (Terverifikasi Mata)** | **`100% cg_3d`** (*True 3D CGI* — Blender/UE, zero AI morphing, zero `24→30` pulldown, `dup_ratio=0` / `0,0084`, **Confidence `0,808`**) | **`100% cg_3d`** (*CAD-style 3D CGI* + lingkungan bengkel penuh, **Confidence `0,824`**) |
| **Kompleksitas Warna & Bidang** | `palette95 = 60–67` warna terukur, `flat_ratio = 12,8%–22,6%` | `palette95 = 103` warna terukur, `flat_ratio = 30,0%` |
| **Audio & Musik** | VO Narasi pria (`70%` durasi, `-17,4 dBFS`), BGM `172,3 BPM F major` + 3 *SFX* pop/whoosh ringan | VO Narasi pria (`60%` durasi, `-17,1 dBFS`), BGM `84,7 BPM F major` + 4 *SFX* whoosh/pop/ding |
| **Laporan Lengkap `rea-video`** | [VIDEO.md](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/rea_oli_rantai/VIDEO.md) · [report.html](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/rea_oli_rantai/report.html) | [VIDEO.md](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/rea_mesin_klep/VIDEO.md) · [report.html](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/rea_mesin_klep/report.html) |
| **Contact Sheet & Stills** | [sheet_oli_rantai.jpg](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/sheet_oli_rantai.jpg) | [sheet_mesin_klep.jpg](file:///d:/Jangan Panik Dulu - Motion/references/kitabedah/sheet_mesin_klep.jpg) |

---

## 2. Tujuh Pilar Visual `@kitabedah.id` (Standar yang Dikejar)

1. **Lingkungan Arsitektural Terang & Hangat (Zero Void Hitam):**  
   Tidak ada latar belakang hitam pekat kosong. Seluruh adegan berada di ruang nyata bernuansa hangat/siang (*garasi rumah berlantai papan/beton retak dengan dinding & pintu*, serta *bengkel motor multi-ruangan dengan lift hidrolik biru, APAR merah, bangku, hingga pemandangan jalan luar & ruko di balik pintu terbuka*).
2. **Koreografi Kamera 3D Kontinu (Satu Dunia Berkesinambungan):**  
   Hanya 1–2 shot besar per ~60 detik. Kamera melakukan *scale-dive* halus dari objek motor utuh → tetesan oli / pin rantai / ruang bakar → mundur kembali ke konteks motor utuh di garasi/bengkel, menciptakan rasa kedalaman spasial yang nyata.
3. **Bahasa Cutaway Teknik CAD yang Sangat Rapi:**  
   Setiap dinding logam yang terpotong (*cutaway*) diberi **arsiran diagonal abu-abu 45° (*cross-section hatch*)** seperti gambar teknik CAD (`kf_klep_01_tappet.png`, `kf_klep_02_cutaway.png`). Mata penonton langsung bisa membedakan mana dinding diam dan mana komponen bergerak (klep, rocker arm, sekrup, per).
4. **Mikro-Realisme Fisik PBR:**  
   Terlihat jelas adanya *rotational motion blur* pada jari-jari pelek roda yang berputar (`00:00–00:04`), refleksi ring-light tajam pada genangan oli kental & partikel serbuk besi/pasir, serta *shallow Depth of Field* yang mengaburkan dinding garasi secara lembut pada shot makro.
5. **UI Mengambang Minimalis & Kontras Tinggi:**  
   Tidak ada kotak kaca besar berwarna gelap yang memakan separuh layar. Judul hook di kiri atas tampil *borderless* (putih tebal + satu kata aksen warna), dipadukan pil kuning mungil `#FDE047` ber-pin garis putih tipis (`oli bekas`, `pasir + serbuk besi`, `sekrup`, `celah`) serta tag tipis `ILUSTRASI` saat memperbesar skala/gerak lambat.
6. **Subtitle Karaoke *Word-by-Word* Pil Kuning:**  
   Di area aman bawah terdapat bilah arang gelap ringkas (`rgba(20,20,24,0.82)`) berteks putih tebal dengan **sorotan pil kuning solid (`#FDE047`, teks gelap tebal)** yang melompat aktif kata demi kata mengikuti ucapan VO.
7. **Inset Referensi Manual Pabrikan yang Bersih:**  
   Saat menampilkan data teknis (tabel keausan gir atau jadwal servis klep buku manual Honda BeAT hal. 56), cukup munculkan kartu referensi kompak di kiri atas sehingga subjek 3D utama tetap mendominasi panggung.

> [!IMPORTANT]
> **Tone Override Channel Kita (EP18+): Bright & Clean Cool-Daylight**  
> Berbeda dengan tone *warm/amber beige* pada `@kitabedah.id`, produksi kita mulai **EP18+** mengadaptasi lingkungan 3D mereka ke palet **lebih cerah, bersih, dan segar (*Bright & Clean Cool-Daylight*: `#F4F6FA` / `#E9EEF5`, lantai beton abu-abu terang, cahaya langit siang/skylight jernih)** — tetap menjaga 3 lapis kedalaman arsitektural, kamera 3D kontinu, arsir potongan CAD 45°, dan *word-by-word* karaoke tanpa kesan kekuningan/kusam maupun void studio gelap.

---

## 3. Audit Gap: EP17 (*Dark Studio Void*) vs Standar `@kitabedah.id`

| Dimensi Visual | Kondisi EP17 Sebelumnya | Standar Target `@kitabedah.id` (Mulai EP18) |
| :--- | :--- | :--- |
| **Background & Cahaya** | Studio gelap `#090A0D` dengan shader *lit silk* & lantai plinth polos — terasa berat dan kurang segar. | **Environment siang / garasi / SPBU / bengkel hangat-terang** (`#D8C7AE` / `#EDEBE6` daylight concrete & cahaya alami), **0% void hitam**. |
| **Environment & Depth** | 5 set 3D terpisah berdiri di platform kosong tanpa latar ruangan/bangunan nyata (kurang *foreground/midground/background*). | **Satu dunia 3D utuh berlapis 3 kedalaman**: lantai bertekstur (retak/nat ubin/pasir), properti menengah (pompa SPBU, tiang kanopi, lift), plus eksterior jalan/cahaya langit di belakang. |
| **Cutaway Mekanis** | Silinder transparan / shader terbuka di atas panggung hitam tanpa arsiran potongan teknik. | **Cutaway blok mesin/tangki berarsiran diagonal CAD 45°** pada tepi logam terpotong agar mekanika internal langsung terbaca jelas. |
| **Komposisi UI & Overlay** | Panel `.glass` gelap berukuran besar (`#cmp-panel` & `#oilchange-panel`) menumpuk di bawah objek 3D. | **UI ringan, terang/bersih, minimal**: judul atas *borderless*, callout pil `#FDE047` + pin tipis langsung ke komponen 3D, kartu data/manual kompak di sudut atas. |
| **Subtitle & Pacing** | Subtitle statis per segmen kalimat dengan *hard cut* antar set terpisah (`X=0, 22, 44, 66, 88`). | **Karaoke pil kuning *word-by-word*** + kamera 3D kontinu (*macro dive* & *pull-back* mulus dalam satu environment). |

---

## 4. Blueprint Produksi EP18 (*Campur Pertalite & Pertamax*) — Upgrade Visual Terang & Berdepth

Untuk mempraktikkan langsung standar `@kitabedah.id` pada **EP18**:

### Rancangan Environment & Alur Kamera Kontinu (`0:00 → ~80s`)
1. **Bay SPBU Terang Siang Hari (Opening & Hook, `0–14s`):**
   - Motor matic putih/silver mutiara parkir di atas **lantai beton SPBU bertekstur realistis** lengkap dengan bayangan kanopi, dua dispenser **Hijau RON 90 (`Pertalite`)** vs **Biru RON 92 (`Pertamax`)**, selang & nozzle di *foreground*, serta jalan & kanopi terang di kedalaman *background* (*shallow DoF*).
   - Kamera bergerak kontinu mengelilingi tangki terbuka → memperlihatkan campuran Pertalite & Pertamax di ruang transparan tangki.
2. **Macro Pencampuran Homogen vs Mitos Terpisah (`14–28s`):**
   - Kamera masuk ke potongan *cutaway* tangki terang (dinding arsir CAD 45°) → mematahkan mitos terpisah seperti air & minyak; kedua aliran hijau-kekuningan & biru pucat menyatu rata dengan label pin `RON 90 + RON 92 -> ~RON 91`.
3. **Dive ke Ruang Bakar Cutaway Aluminium Terang (`28–54s`):**
   - Kamera meluncur menembus *throttle body* dan klep masuk langsung ke **ruang bakar cutaway CAD berarsiran diagonal 45°**:
     - Membandingkan efek **aditif detergen utuh** vs **aditif encer (*harm effect*) + endapan kerak karbon gelap** di payung klep & mahkota piston.
     - Memperlihatkan perbedaan jelas **api normal saat busi memercik** vs **pembakaran prematur (*knocking* / ngelitik)** sebelum piston mencapai TMA.
4. **Pull-Back ke Bay SPBU + Kartu Data Rasio Kompresi (`54–80s`):**
   - Kamera mundur halus ke motor utuh di SPBU terang, sementara kartu referensi bersih (gaya *manual book* kompak di kiri atas) membandingkan rasio kompresi resmi: `BeAT/Scoopy 10:1`, `Vario 125 11:1`, `NMAX New 11,6:1`, dan `Vario/PCX 160 12:1`.

### Pilihan Engine Produksi untuk EP18
| Opsi Engine | Kelebihan untuk Mengejar Standar `@kitabedah.id` | Catatan Kecepatan |
| :--- | :--- | :--- |
| **Opsi A — Blender 4.2.16 LTS (`Cycles/EEVEE` via Blender MCP + Compositing HTML/FFmpeg)** | Hasil paling dekat 1:1 dengan `@kitabedah.id` (**true GI, pantulan cairan bensin/tangki nyata, depth of field optik, motion blur, CAD section shader 45°**, & arsitektur SPBU multi-ruangan realistis). | Render EEVEE cepat / Cycles lebih lama (bisa *Google Colab* / chunking), overlay subtitle karaoke + kartu manual di-komposit deterministik di atas render Blender. |
| **Opsi B — Three.js Architectural Daylight PBR (`glTF` + HD Environment Light + CAD Hatch Shader + Karaoke Word-Sync)** | Iterasi cepat langsung di HTML (`6–8 menit` render 1080p lokal), kontrol UI/kartu & word-by-word karaoke 100% akurat. | Membutuhkan upgrade besar aset 3D lingkungan SPBU/bengkel utuh, cahaya langit terang, *custom hatch shader*, dan *DoF/motion-blur* agar tidak terasa seperti studio mini. |
