---
name: jangan-panik-dulu
description: End-to-end automated Code-to-Video (Visual Engine v2: Realistic PBR 3D in Blender 4.2.16 LTS + MCP + Google Colab Cycles GPU, or legacy Three.js Diorama) production engine for @janganpanikdulu. Enforces the @puckermanefacts × @hasyaaap (DfYvoiyyfcH) visual-first micro-sentence scriptwriting DNA, flexible visual storytelling (Mas Raka optional starting EP14+), and Solid White × Deep Indigo (#261A66) × Signal Orange (#EF5F18) / Clean Minimal Cinematic brand system.
---

# Jangan Panik Dulu — Code-to-Video & Scriptwriting Engine

Automate the end-to-end production of `@janganpanikdulu` short-form vertical videos (`1080x1920`, `9:16`).

## 1. Core Brand & Visual DNA (Locked Constants)

* **Account Handle**: `@janganpanikdulu`
* **Mandatory Closing Catchphrase**: `"Jadi... jangan panik dulu."`
* **Mandatory Outro CTA Voiceover (`vo_outro_cta.mp3`)**: Every episode master audio MUST include `vo_outro_cta.mp3` (`"Follow dulu, biar nggak panikan!"`, `~2.51s`), RMS-matched to the main VO and placed at `outro_start_sec + 0.94s` inside the `4.19s` outro (`build_master_audio_epXX.py`). Never omit it.
* **Visual Engine v2 (Mulai EP14+ — Realistic PBR 3D via Blender MCP + Colab Cycles GPU)**:
  * **Default Visual Track**: **Realistic 3D Object / Mechanical / Anatomical / Science Cutaway Hero** built with **Blender 4.2.16 LTS** (`blender_pipeline/jpd_studio.py`) + **AgX Color Management**, procedural anisotropic metals, refracting glass, subsurface scattering (SSS), beveled edges, and softbox studio cyclorama lighting (`cyan_tech`, `indigo_jpd`, `warm_macro`, or `clean_light`).
  * **Persona & Mascot (Mas Raka — OPSIONAL mulai EP14+)**: Mas Raka (*"mas-mas simpel tapi bisa diandalkan"* — Terracotta overshirt, wristwatch, navy chinos, sculpted side-part quiff) **tidak wajib tampil** di setiap beat atau episode. Gunakan scene 100% bebas-karakter (*pure realistic object/cutaway*) saat mekanisme teknis/sains lebih kuat berdiri sendiri; hadirkan Mas Raka hanya jika konteks aksi manusia atau cameo/outro benar-benar menambah daya tarik cerita.
  * **Hybrid Workflow (`blender_pipeline/`)**: Desain & preview cepat di laptop lewat **MCP for Blender** (`blender_pipeline/launch_blender_mcp.ps1`) dalam mode `preview` (`540×960` Cycles 24 samples + OIDN), simpan `.blend` dalam mode `cycles_colab` (`1080×1920`, 64 samples), render final GPU di Google Colab (`blender_pipeline/colab/JPD_Blender_Cycles_Colab.ipynb`), lalu komposit audio + subtitle via `blender_pipeline/scripts/composite_overlay.py`.
* **Overlay Mode Pilihan**:
  * **Mode A — Solid Brand UI (`@puckermanefacts` Clean UI)**: Crisp White (`#FFFFFF`), Deep Royal Indigo (`#261A66`), and Signal Orange (`#EF5F18`); zero gradients on pills/cards/badges; top Step Pill (`#step-tracker`), contextual Bento Fact Card (`#bento-card`), and solid bottom subtitle bar.
  * **Mode B — Clean Minimal Cinematic *(Rekomendasi untuk Visual Engine v2)***: Subtitle putih tebal ber-outline gelap di lower-third (`composite_overlay.py --style clean_minimal`) + 3D glowing highlight rings / pointer arrows langsung di dalam ruang 3D (`jpd_studio.create_glow_ring`, `create_3d_pointer_arrow`) agar visual 3D realistis mendominasi 90%+ layar tanpa gangguan UI berat.
* **Mandatory Top-Bottom (`Atas-Bawah`) Comparison & Split-Poll Rule (`9:16` Vertical Canvas)**:
  * **ALWAYS stack comparisons & split polls vertically (Top vs Bottom / Atas vs Bawah)**, NEVER side-by-side Left vs Right (`Kiri vs Kanan`). Place the Wrong/Option-A panel & 3D diorama shelf in the Top zone above a horizontal divider/`VS` pill, and the Right/Option-B panel & 3D diorama shelf in the Bottom zone cleanly above the lower-third subtitle bar (`y >= 1360px`). This rule applies globally to every episode (`epXX.html`), Blender composite, and thumbnail comparison layout.
* **Camera Blur / Depth-of-Field (DoF) Hard Rules (Strict Purity Gate — Mulai EP09+)**:
  * **Default = `blur: 0.0` (100% tajam + hardware MSAA penuh).** Blur hanyalah aksen sinematik opsional untuk **switch focus / rack focus** halus antar-objek 3D, bukan look konstan sepanjang video dan bukan identitas visual utama `@janganpanikdulu`.
  * **Daftar Wajib `blur: 0.0` (Hard Zero — Dilarang Blur):**
    1. **Frame 0 / Hook (`S01`)** dan semua aset **Thumbnail**.
    2. **Semua scene dialog stabil / karakter & interaksi diorama** (`Mas Raka`, pasien/anak, properti meja/kamar, `Sign-Off`, `Outro`) agar wajah dan outline 3D tetap tajam di layar HP.
    3. **Semua scene dengan mesh transparan / ghost / X-Ray kaca** (`depthWrite: false`: kulit ghost, lobus otak transparan, manekin kaca, gelas/air transparan), karena buffer kedalaman (`tDepth`) tidak mencatat mesh transparan sehingga shader DoF membaca kedalaman latar belakang dan mem-blur subjek utama.
    4. **Semua scene teks, kartu peringatan, split comparison, dan infografis.**
  * **Fungsi Switch Focus / Rack Focus (Opsional Mulai EP09+, Maks 1–2 Beat Pendek / `≤ 15%` Durasi per Episode):**
    * Hanya dipakai untuk mengalihkan fokus secara halus antar-bidang 3D (foreground $\leftrightarrow$ objek belakang) pada scene **100% opaque** yang berjarak depth nyata (`d > focus + focusRange`) — tidak boleh berlebihan dan langsung kembali ke `blur: 0.0` begitu fokus terkunci.
    * Wajib melewati guardrail [cinematic-rig.js](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/vendor/cinematic-rig.js): `bgOnly: true` (subjek utama tidak pernah diblur), `focusRange >= 1.2` meter (zona tajam penuh di sekitar bidang fokus), dan batas keras `blur <= 0.22`.
  * **QA Verification Gate:** Log `snap_epXX_preview.mjs` wajib menunjukkan `blur: 0` di seluruh scene terlarang dan wajah/outline/X-Ray terverifikasi tajam 100% sebelum render MP4.

---

## 2. Scriptwriting DNA (`@puckermanefacts` × `@hasyaaap` `DfYvoiyyfcH` + `antislop-copywriting`)

Every script MUST combine the structural clarity of **`@puckermanefacts`** with the punchy, conversational diction and micro-analogies of **`@hasyaaap` (`DfYvoiyyfcH`)**:

1. **Hook Pertanyaan/Tuduhan + Jawaban Pendek Menohok + Skenario Mikro (`DfYvoiyyfcH`)**:
   * Open with a direct question or prohibition, answer it in a punchy 4–6 word phrase, and drop a relatable micro-scenario with tactile sound/action (*"Misalnya bangun subuh, dapur gelap, kecium bau gas, tangan refleks nyari saklar... cetek."*).
2. **Sains Berat Pakai Bahasa Tongkrongan & Kata Kerja Fisik (`DfYvoiyyfcH`)**:
   * State the exact physical numbers (`1.000 derajat`, `2 kali lebih berat`), then immediately explain the mechanism using tangible everyday verbs (*"tembaganya beradu"*, *"nyipratin bunga api"*, *"ngumpul di lantai"*, *"nyusup ke celah saklar"*).
   * Pair technical facts with a quick human analogy or contrast so the viewer never feels like they are listening to a textbook.
3. **Structured Numbered Steps (`@puckermanefacts`)**:
   * Deliver actionable survival steps using clean numbered signposts (`Pertama`, `Kedua`, `Ketiga`) with short 5–9 word sentences that sync 1:1 with the top UI Step Pill.
4. **Contrast Payoff + Mandatory Sign-off**:
   * Close with the signature contrast summary (*"Jadi yang bikin [fatal] itu bukan [A], tapi [B]."*), followed by `"Jadi... jangan panik dulu."`

---

## 3. Pre-Production Fact & Retention Gates (`yt-script` × `youtube-retention` × `youtube-shorts`)

Run these gates **before** generating ElevenLabs VO or 3D animations:

1. **No Fabricated Numbers Gate ("Jangan Mengarang Angka")**:
   * Every physical, mechanical, or medical number (`1.000°C`, `2× lebih berat`, rasio kompresi, waktu reaksi) MUST be verified against a real reference before locking the script or metadata.
   * If a specific number cannot be verified (e.g., exact residual cylinder volume in mL), **remove the fabricated number** and explain the mechanism qualitatively instead.
2. **Hook 4-Point Human Checklist** *(replaces English-tuned `hookscore.py`)*:
   * **Title-Hook Alignment**: First 3 seconds immediately fulfill or escalate the title's promise.
   * **Zero Warm-up**: Opens directly on conflict, reflex mistake, or risk—no greetings or filler.
   * **Open Loop**: Leaves an active question (*"kok bisa?"*, *"apa yang hancur?"*) that pulls the viewer into Beat 2.
   * **Natural ID Voice**: Keeps `@hasyaaap` conversational tone (*"Kamu"*, tactile verbs); never force Indonesian copy into English hook templates.
3. **Shorts Pacing & Retention Benchmarks**:
   * **Retention Targets**: `≥ 70%` viewed/retained = healthy; `< 50%` = structural retention issue that must be diagnosed before scaling.
   * **Dead-Zone Prevention**: For 60–98s episodes, ensure a clear visual shift, 3D cutaway, or tension escalation every ~8–12s so retention does not sag in the middle.

---

## 4. Packaging Guidelines (Natural & Feed-Readable — Automated Title Score Gate PAUSED)

*Note: Per user decision (2026-11-21), the automated title-scoring linter (`scripts/lint_packaging.mjs` / `yt-package` score rules) is **paused/disabled** going forward. Do not enforce automated title score checks or rigid character-count/word-overlap gates unless explicitly requested.*

1. **Clarity & Hook Alignment**: Craft titles and Frame-0 hook cards naturally in Bahasa Indonesia so they feel punchy, trustworthy, and readable at mobile feed size without forcing artificial word/number formulas.
2. **No `#Shorts` Tag Spam**: Avoid wasting title space with `#Shorts`.
3. **Visual-First Realistic 3D Thumbnails (Mas Raka Opsional Mulai EP14+)**: Every thumbnail option (`Opsi 1`, `Opsi 2`, `Opsi 3`) showcases the focal **realistic 3D hazard/mechanism or cutaway prop** (studio PBR lighting, crisp bevels, directional highlight circle/arrow) paired with a punchy top hook card. **Mas Raka is optional**—include him only when human reaction clearly strengthens the CTR hook, otherwise prioritize clean high-contrast 3D visual storytelling.

---

## 5. Blender MCP + Google Colab Hybrid Production SOP (EP14+)

1. **Launch Blender MCP Session**: Run `blender_pipeline\launch_blender_mcp.ps1` (opens Blender 4.2.16 LTS and auto-starts the `MCP for Blender` socket server on `localhost:9876`).
2. **Author Scene with `jpd_studio.py`**: Build scenes on top of [jpd_studio.py](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/blender_pipeline/jpd_studio.py) (`init_scene`, `setup_studio`, `setup_camera`, `make_material`, `add_bevel`, `apply_cutaway`, `create_helical_spring`, `create_glow_ring`, `pack_and_save`).
3. **Local Visual QA (`mode="preview"`)**: Render 2–3 key beat stills locally at `540×960` (`24` Cycles samples + OIDN) and inspect via `read_file` before committing to full render.
4. **Cloud GPU Cycles Render**: Switch to `configure_render(scene, mode="cycles_colab")`, save packed `.blend`, upload to Google Drive (`MyDrive/JPD_Render`), and execute [JPD_Blender_Cycles_Colab.ipynb](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/blender_pipeline/colab/JPD_Blender_Cycles_Colab.ipynb) on T4/L4 GPU (supports frame-by-frame resume).
5. **Local Audio + Subtitle Composite**: Merge the Colab MP4 + episode master WAV (`build_master_audio_epXX.py`) + timed captions via [composite_overlay.py](file:///d:/Jangan%20Panik%20Dulu%20-%20Motion/blender_pipeline/scripts/composite_overlay.py).

---

## 6. Periodic Channel Audit SOP (`yt-audit` — Every 4–5 Episodes)

Run this audit using **live YouTube Studio data** (never guess metrics):

1. **Median Baseline** *(never use mean/average)*:
   * **Outlier**: `≥ 3×` channel median views
   * **Miss**: `≤ 0.5×` channel median views
   * **Unlist / Re-evaluate threshold**: `≤ 0.3×` channel median views
2. **Fixed Audit Sequence**:
   * **Titles as a set** (truncation, overlap, specificity, variety) $\rightarrow$ **Thumbnails at feed size** (legibility, contrast, non-duplication) $\rightarrow$ **First 15 seconds** (retention curve drop-off).
3. **Single-Fix Rule**: Conclude every audit with **ONE** highest-leverage improvement for the next batch—never 20 scattered changes.
