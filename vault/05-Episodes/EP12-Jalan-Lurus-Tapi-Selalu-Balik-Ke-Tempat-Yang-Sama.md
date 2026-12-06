---
title: "EP12 - Jalan Lurus di Hutan, Kok Malah Balik ke Tempat yang Sama?"
episode: 12
topic: "Navigasi Manusia & Keselamatan Tersesat (Kenapa Manusia Berjalan Memutar & Protokol Berhenti Aman)"
pillar: "Pilar D - Alam & Lingkungan (Storytelling Edition)"
cast: "Mas Raka & Dito (Outfit Mendaki / Ransel)"
palette: "[[01-Brand-Identity-Orange-Blue|Option 2: White x Deep Indigo #261A66 x Solid Orange #EF5F18]]"
status: published-ready
duration_sec: 61.20
resolution: "1080x1920 @ 30fps"
audio_lufs: "-14.0 LUFS"
audio_peak: "-1.4 dBFS"
master_mp4: "EP12_Jalan_Lurus_Hutan_Selalu_Berputar_MASTER_1080p.mp4"
---

# EP12 - Jalan Lurus di Hutan, Kok Malah Balik ke Tempat yang Sama?

**Status:** Selesai Dirender, Terverifikasi QA Video & Audio, Siap Upload (`Publish_Kit_EP12/`)

---

## 1. Validasi Sains & Fakta (Terverifikasi)

1. **Riset Navigasi Manusia (`Jan Souman et al., Current Biology 2009`, Max Planck Institute for Biological Cybernetics):**
   - Peneliti melacak jejak GPS relawan yang berjalan menembus hutan besar (*Bienwald*, Jerman) dan Gurun Sahara.
   - Saat **matahari terlihat**, peserta mampu menjaga jalur yang relatif lurus.
   - Saat langit **tertutup awan atau kabut** sehingga matahari tak terlihat, peserta mulai menyimpang dan berjalan memutar tanpa menyadarinya.
   - Saat **mata ditutup (*blindfolded*)**, peserta berputar membentuk lingkaran kecil berdiameter **kurang dari 20 meter**.
   - Arah belokannya bisa ke kiri maupun kanan pada orang yang sama, sehingga mematahkan mitos bahwa berjalan memutar disebabkan perbedaan panjang kaki. Penyebab sebenarnya adalah **akumulasi error sensorik kecil** di sistem keseimbangan dan motorik ketika otak tidak memiliki patokan visual eksternal di depan.
2. **Protokol Keselamatan Tersesat (`USDA Forest Service: S.T.O.P.`):**
   - Berhenti berjalan membuta (`Stop`) agar tidak membuang energi dan makin menjauh sehingga memperlebar radius pencarian SAR.
   - Tetap di titik aman (*Stay Put*), nyalakan cahaya/senter agar terlihat, dan beri sinyal bahaya universal (**3 tiupan peluit** berulang) agar mudah ditemukan.

---

## 2. Naskah Verbatim Sesuai Rekaman VO (`vo_ep12.mp3` - 57.97s)

```text
Pelacakan GPS membuktikan, tanpa matahari, orang yang berjalan lurus justru berputar memotong jejak sendiri.
Ini dialami Raka dan Dito di hutan pinus.
Kabut turun menutup cahaya matahari.
Dito yakin mereka melangkah lurus, sampai terhenti di pohon berpita oranye yang sama.
Riset Institut Max Planck 2009 menguji relawan di hutan Jerman dan Gurun Sahara.
Selama matahari terlihat, jalur mereka tetap lurus.
Saat mata ditutup, lingkarannya kurang dari 20 meter.
Alasannya, tiap langkah manusia pasti melenceng tipis tanpa terasa.
Mata butuh patokan jauh untuk meluruskan arah.
Tanpa patokan, badan miring tetap terasa lurus, lalu menumpuk menjadi lingkaran.
Sesuai protokol SAR, jika tersesat, berhenti agar area pencarian tidak melebar.
Diam di titik aman, nyalakan senter, dan tiup peluit tiga kali.
Jadi... jangan panik dulu.
```

*(Disambung compact Outro CTA `vo_outro_cta.mp3` mulai `58.316s` hingga total `61.20s`)*

---

## 3. Aset Produksi & Spesifikasi Teknis

- **Voiceover Utama:** `vo_ep12.mp3` (`57.965688s`) + `vo_outro_cta.mp3`
- **Audio Master (`scripts/build_master_audio_ep12.py`):** `audio_ep12_master.wav` & `audio_ep12_master.mp3` (`61.20s`, `48 kHz`, pre-mix BGM `bed-fit.mp3` + ambience angin hutan + langkah kaki + efek senter + 3 tiupan peluit SAR, hasil akhir `-14.0 LUFS`, `LRA 1.9 LU`, Peak `-1.5 dBFS`)
- **Scene Engine:** `ep12.html` (`18` scene `S01` s/d `S18`, diorama hutan pinus berkabut senja + jalur GPS menyala + pohon landmark pita oranye + bukit pasir Sahara + cincin `< 20 meter` + diagram jejak langkah melenceng + garis pandang matahari + panah persepsi + senter 3D + peluit 3 gelombang + outro `@janganpanikdulu`)
- **Render Master (`scripts/render_ep12_mp4.mjs`):** `EP12_Jalan_Lurus_Hutan_Selalu_Berputar_MASTER_1080p.mp4` (`65.12 MB`, `1080x1920`, `1836` frame @ `30.00 fps`, `H.264 High@L4.2 BT.709`, `AAC 320 kbps 48 kHz`)
- **Verifikasi `scripts/qa_check_video.mjs`:**
  - `Decode`: `CLEAN (0 errors)`
  - `Frozen-time check`: `0.1s low-delta total | PASS (no hold >= 0.6s)`
  - `Loudness`: `-14 LUFS`, `LRA 1.9 LU`, `True Peak -1.4 dBFS`
  - Contact sheets: `qa_sheets/ep12/qa-sheet-01.png` & `qa-sheet-02.png`

---

## 4. Publish Kit & Pilihan Thumbnail (`Publish_Kit_EP12/`)

- **Google Drive Folder:** [EP12 - Jalan Lurus di Hutan Kok Malah Balik ke Tempat yang Sama](https://drive.google.com/drive/folders/1txJRsdgoojq-dYphB-sXxBFGFlOp-Z9W) (`ID: 1txJRsdgoojq-dYphB-sXxBFGFlOp-Z9W`)
- `01_EP12_Jalan_Lurus_Hutan_Selalu_Berputar_MASTER_1080p.mp4` (`65.1 MB`, Drive ID: `1V5z-SIgBmAhTpZ-a9IiLOQkq1ywL-Wvy`)
- `02a_Caption_Instagram_Reels_EP12.txt` (plus Alt Text SEO, Drive ID: `1OtHGhWpyxw-kkY8ctyJRotA-jc_uLqne`)
- `02b_Caption_TikTok_Simpel_EP12.txt` (Drive ID: `11GSktrG2HzVN6Zoj5tpPJJkr2exMnijp`)
- `02c_Caption_Facebook_Reels_EP12.txt` (Drive ID: `1eBdWwx5ilUTbGJZ6WiSh0Uyq2dOSPBFJ`)
- `03_Metadata_YouTube_SEO_EP12.txt` (Drive ID: `1EHpy7iu_a_qIMJkEOlsqYKisntVl-Jge`)
- `04_Thumbnail_Opsi_1_Jalan_Lurus_Malah_Muter.png` (`[[ep12_thumb_opsi1.png]]`, Drive ID: `1J19T6n3wYye7goi0fbjihSGhCpQSi2S_`)
- `05_Thumbnail_Opsi_2_Mata_Ditutup_20_Meter.png` (`[[ep12_thumb_opsi2.png]]`, Drive ID: `1W7LnTjR2f3N7aB8jS43JZM32kfiEuTvl`)
- `06_Thumbnail_Opsi_3_Protokol_SAR_Berhenti.png` (`[[ep12_thumb_opsi3.png]]`, Drive ID: `1BOuo0xoZYTTY_wtZZkjWv_d8uUMVh17K`)
- `thumb_ep12_3_opsi_sheet.jpg` (`[[ep12_thumb_3opsi_sheet.jpg]]`, Drive ID: `1d4RciGQhjZhaoU8MzkTTdMSKA83_DK9q`)
