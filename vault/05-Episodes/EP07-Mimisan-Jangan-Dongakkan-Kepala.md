---
title: "EP07 - Mimisan? Jangan Dongakkan Kepala!"
episode: 7
topic: "Pertolongan Pertama Mimisan (Kiesselbach's Plexus vs Mitos Mendongakkan Kepala)"
pillar: "Pilar A - Darurat Rumah, Dapur & Keseharian (P3K Keluarga)"
mascot: "[[02-Mascot-Bible-Mas-Raka|Mas Raka]]"
palette: "[[01-Brand-Identity-Orange-Blue|Option 2: White x Deep Indigo #261A66 x Solid Orange #EF5F18]]"
playbook: "[[07-Scriptwriting-DNA-Playbook]]"
status: storyboard-locked-synced-vo
---

# EP07 - Mimisan? Jangan Dongakkan Kepala! (LOCKED SCRIPT, VO SYNC & 17-SCENE STORYBOARD)

## 1. Ringkasan Riset & Validasi Sains (Faktual & Terverifikasi)

1. **Lokasi Asal Sebagian Besar Mimisan (Mayo Clinic, Cleveland Clinic, Standar Klinis Epistaksis)**:
   - Sekitar **80% sampai 90%** mimisan (*anterior epistaxis*) berasal dari bagian depan sekat hidung (*Kiesselbach's plexus* / *Little's area*), kumpulan pembuluh darah halus di bawah lapisan mukosa tipis yang mudah pecah saat udara kering atau terbentur/tercongkel.
2. **Bahaya Mendongakkan Kepala (Mayo Clinic)**:
   - Mendongakkan kepala tidak menghentikan perdarahan; darah justru mengalir balik ke belakang hidung menuju tenggorokan (nasofaring).
   - Darah yang tertelan dapat mengiritasi lambung (memicu mual dan muntah) atau masuk ke saluran napas (memicu tersedak), sekaligus menyamarkan seberapa banyak darah yang keluar.
3. **Protokol Resmi Penanganan (Mayo Clinic)**:
   - **Langkah 1**: Duduk tegak dan **condongkan badan sedikit ke depan** supaya darah mengalir keluar lewat depan.
   - **Langkah 2**: **Pencet bagian lunak cuping hidung** (di bawah tulang hidung keras) dengan ibu jari dan telunjuk, lalu **bernapas lewat mulut**.
   - **Langkah 3**: Tekan terus-menerus selama **10 sampai 15 menit** tanpa dilepas-lepas untuk mengecek karena gumpalan darah yang baru terbentuk bisa pecah kembali.
   - **Tanda Bahaya IGD**: Segera ke IGD jika perdarahan berlangsung **lebih dari 30 menit**, muncul pusing/lemas, sesak napas, atau terjadi setelah benturan kepala berat.

---

## 2. Naskah Utama Terkunci (`67,71 Detik` VO + `4,19 Detik` Outro = `71,90 Detik`)

File VO: [vo_ep07.mp3](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/vo_ep07.mp3) (`67,709 detik`).

```text
Pas mimisan, kenapa kamu dilarang keras mendongakkan kepala?
Karena darahnya bukan berhenti, tapi malah mengalir turun ke tenggorokan.
Misalnya darah tiba-tiba netes, tangan refleks megang tisu, lalu kepala nengadah ke atas.

Padahal, 80 sampai 90 persen mimisan muncul di bagian depan sekat hidung.
Di situ ada kumpulan pembuluh darah tipis yang gampang pecah pas kering atau terbentur.
Saat kepala mendongak, darah mengalir balik ke belakang menuju tenggorokan.
Darah yang tertelan bisa mengiritasi lambung, memicu muntah, bahkan bikin tersedak.

Jadi pas mimisan, lakukan 3 langkah ini:
Pertama, duduk tegak dan condongkan badan ke depan supaya darah mengalir keluar.
Kedua, pencet bagian lunak cuping hidung, lalu bernapas lewat mulut.
Ketiga, tekan terus 10 sampai 15 menit.
Jangan dilepas buat ngecek, karena gumpalan darahnya bisa pecah lagi.
Kalau lebih dari 30 menit belum berhenti atau terasa pusing, segera ke IGD.

Jadi yang bahaya bukan cuma darahnya, tapi posisi mendongak saat kita panik.
Dulu pernah diajarin mendongak pas mimisan? Ceritain di komen.
Jadi... jangan panik dulu.
```

---

## 3. Packaging & Audit (`scripts/lint_packaging.mjs`)

- **Judul (33/40 char):** `Mimisan? Jangan Dongakkan Kepala!`
- **3 Opsi Kartu Thumbnail (Semua `PASS`, 0 warning):**
  1. `TEKAN CUPING 10-15 MENIT` *(4 kata — rekomendasi utama)*
  2. `90% DI DEPAN HIDUNG` *(4 kata — rasa penasaran X-Ray)*
  3. `>30 MENIT LANGSUNG IGD` *(4 kata — urgensi medis)*

---

## 4. Storyboard Visual 3D Dinamis & Sinkronisasi Audio (`1080×1920` | 17 Scene Terkunci, `71,90 Detik`)

Timestamp dikunci langsung dari jeda akustik [vo_ep07.mp3](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/vo_ep07.mp3) (`ep07.html`).

| Scene | Rentang Waktu | Potongan Kalimat VO | Visual 3D Diorama & X-Ray (`ep07.html`) | UI Overlay (`#hook-card`, `#step-tracker`, Callout) |
| :--- | :--- | :--- | :--- | :--- |
| **S01** | `00.00 - 03.70s` | *"Pas mimisan, kenapa kamu dilarang keras mendongakkan kepala?"* | **Stage 0 (Ruang Belajar Isometrik, Frame 0)**: Mas Raka duduk di kursi dekat meja & kotak tisu, tangan kanan memberi gestur **STOP** tegas, tangan kiri memegang tisu. | `#hook-card`: `MIMISAN?` + `JANGAN DONGAKKAN KEPALA!` |
| **S02** | `03.70 - 08.14s` | *"Karena darahnya bukan berhenti, tapi malah mengalir turun ke tenggorokan."* | **Stage 1 (Flash Tease X-Ray Kepala Samping `<5s`)**: Kepala X-Ray `#261A66` mendongak; aliran partikel darah mengalir mundur dari hidung turun ke tenggorokan. | Callout `#EF5F18`: `mengalir ke tenggorokan` |
| **S03** | `08.14 - 13.82s` | *"Misalnya darah tiba-tiba netes, tangan refleks megang tisu, lalu kepala nengadah ke atas."* | **Stage 0 (Sudut Kanan Meja Belajar)**: Mas Raka ekspresi panik (`panic`), tangan menempelkan tisu lalu mendongakkan kepala ke belakang. | Callout `#EF5F18`: `refleks salah` |
| **S04** | `13.82 - 19.26s` | *"Padahal, 80 sampai 90 persen mimisan muncul di bagian depan sekat hidung."* | **Stage 1 (X-Ray Cutaway Sekat Hidung)**: Tulang hidung putih di atas vs cuping lunak hijau di bawah; titik *Kiesselbach's plexus* menyala oranye di bagian depan sekat. | Top Pill: `80–90% di depan sekat hidung` + Callout `#EF5F18` `titik pembuluh darah` |
| **S05** | `19.26 - 24.14s` | *"Di situ ada kumpulan pembuluh darah tipis yang gampang pecah pas kering atau terbentur."* | **Stage 1 (Extreme Macro Kapiler)**: Kamera mendekat ke anyaman kapiler tipis yang menyala di sekat depan hidung. | Callout `#EF5F18`: `pembuluh darah tipis` |
| **S06** | `24.14 - 28.44s` | *"Saat kepala mendongak, darah mengalir balik ke belakang menuju tenggorokan."* | **Stage 1 (X-Ray Gravitasi Mendongak)**: Kepala berputar mendongak (`+30°`), aliran partikel merah masuk ke rongga belakang hidung menuju tenggorokan. | Top Pill: `Gravitasi menarik ke tenggorokan` + Callout `#EF5F18` `mengalir ke belakang` |
| **S07** | `28.44 - 33.42s` | *"Darah yang tertelan bisa mengiritasi lambung, memicu muntah, bahkan bikin tersedak."* | **Stage 1 (Cutaway Leher–Lambung)**: Kamera turun ke percabangan saluran napas (trakea biru) dan kantung lambung yang menyala oranye iritasi. | Callout `#EF5F18`: `risiko muntah & tersedak` |
| **S08** | `33.42 - 36.43s` | *"Jadi pas mimisan, lakukan tiga langkah ini."* | **Stage 0 (Hero Reset Terang `safe-bg`)**: Mas Raka duduk tegak fokus (`focused`) di ruangan cerah. | Top Pill: `3 langkah tangani mimisan` |
| **S09** | `36.43 - 41.16s` | *"Pertama, duduk tegak dan condongkan badan ke depan supaya darah mengalir keluar."* | **Stage 0 (Postur Condong Depan)**: Mas Raka mencondongkan badan & kepala ke depan dengan tisu, panah aliran hijau `#0FA968` keluar ke depan. | Step Pill `1`: `Condongkan badan ke depan` (`seg1 on`) + Callout `#0FA968` `aliran keluar ke depan` |
| **S10** | `41.16 - 45.24s` | *"Kedua, pencet bagian lunak cuping hidung, lalu bernapas lewat mulut."* | **Stage 0 (Macro Pencet Cuping + Napas Mulut)**: Tangan kanan menjepit bagian lunak cuping hidung dengan cincin hijau; partikel udara biru keluar dari mulut. | Step Pill `2`: `Pencet cuping lunak hidung` (`seg2 on`) + Callout `#0FA968` `pencet di bawah tulang` & `bernapas lewat mulut` |
| **S11** | `45.24 - 48.33s` | *"Ketiga, tekan terus 10 sampai 15 menit."* | **Stage 0 (Timer Jam Dinding 10–15 Menit)**: Mas Raka menahan jepitan sambil ring progres hijau berputar di jam dinding belakang. | Step Pill `3`: `Tekan 10–15 menit nonstop` (`seg3 on`) + Callout `#0FA968` `tahan 10–15 menit` |
| **S12** | `48.33 - 52.30s` | *"Jangan dilepas buat ngecek, karena gumpalan darahnya bisa pecah lagi."* | **Stage 1 (Macro Bekuan Darah)**: Dinding kapiler tertekan menutup dengan gumpalan merah tua, lalu saat tekanan dilepas dinding terbuka dan darah menyembur lagi. | Step Pill `3`: `Tekan 10–15 menit nonstop` + Callout `#EF5F18` `bekuan bisa pecah lagi` |
| **S13** | `52.30 - 56.97s` | *"Kalau lebih dari 30 menit belum berhenti atau terasa pusing, segera ke IGD."* | **Stage 0 (Indikator IGD >30 Menit)**: Ring jam dinding berubah oranye darurat + muncul panel 3D palang medis IGD mengambang di samping Mas Raka. | Step Pill `3`: `>30 menit atau pusing → ke IGD` (`seg3 on`) + Callout `#EF5F18` `>30 menit → segera IGD` |
| **S14** | `56.97 - 61.66s` | *"Jadi yang bahaya bukan cuma darahnya, tapi posisi mendongak saat kita panik."* | **Stage 2 (Split Comparison)**: Kiri (ring oranye): kepala mendongak. Kanan (ring hijau): kepala condong ke depan + cuping lunak. | Callout `#EF5F18` `mendongak saat panik` + Callout `#0FA968` `condong + pencet` |
| **S15** | `61.66 - 65.11s` | *"Dulu pernah diajarin mendongak pas mimisan? Ceritain di komen."* | **Stage 0 (Hero Close-Up CTA)**: Mas Raka berdiri ramah (`smile`) menghadap kamera. | Top Pill: `Pernah diajarin mendongak? Komen!` |
| **S16** | `65.11 - 67.71s` | *"Jadi... jangan panik dulu."* | **Stage 0 (Sign-Off Mas Raka)**: Mas Raka tersenyum tenang dan melambai hangat. | Subtitle Karaoke: `Jadi... jangan panik dulu.` |
| **S17** | `67.71 - 71.90s` | **Outro CTA (`4,19s`)** | Triple Circle Wipe (`#EF5F18` -> `#261A66` -> `#FFFFFF`) + Separated Circle Badge + Mas Raka Pop-Out Rise. | Unified Profile Action Bar (`@janganpanikdulu`): `+ Ikuti` -> `✓ Mengikuti` |
