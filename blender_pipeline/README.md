# @janganpanikdulu — Visual Engine v2 (Blender 4.2.16 LTS + MCP + Google Colab Cycles)

Pipeline 3D realistis berbasis **Blender 4.2.16 LTS** (`AgX`, PBR *anisotropic metals*, *cutaway*, *studio softbox lighting*) yang bisa didesain ringan via MCP di laptop lalu dirender **Cycles GPU** di device lain atau di Google Colab.

---

## A. Render di Device Lain (PC / Laptop dengan GPU NVIDIA)

1. **Pull repo & pastikan Blender 4.2+ dan `ffmpeg` terpasang:**
   ```bash
   git pull origin main
   ```
2. **Render semua frame `demo_pbr_cutaway.blend` (1080×1920, 64 samples, auto-GPU OPTIX/CUDA + auto-resume):**
   ```bash
   blender -b blender_pipeline/output/demo_pbr_cutaway.blend ^
     -P blender_pipeline/colab/colab_cycles_override.py -- ^
     --out blender_pipeline/output/frames_demo ^
     --start 1 --end 120 --samples 64
   ```
   *(Ganti `blender` dengan path lengkap ke `blender.exe` jika belum ada di `PATH`.)*
3. **Gabungkan frame PNG menjadi MP4 master:**
   ```bash
   ffmpeg -y -framerate 30 -start_number 1 ^
     -i blender_pipeline/output/frames_demo/frame_%05d.png ^
     -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -movflags +faststart ^
     blender_pipeline/output/demo_pbr_cutaway_cycles_1080p.mp4
   ```
4. **Komposit subtitle & watermark `@janganpanikdulu` (opsional tambah `--audio audio_epXX_master.wav`):**
   ```bash
   python blender_pipeline/scripts/composite_overlay.py ^
     --video blender_pipeline/output/demo_pbr_cutaway_cycles_1080p.mp4 ^
     --subs blender_pipeline/output/demo_subs.json ^
     --style clean_minimal ^
     --out blender_pipeline/output/demo_pbr_cutaway_FINAL_1080p.mp4
   ```

---

## B. Render di Google Colab (T4 / L4 GPU Gratis)

1. Upload `blender_pipeline/output/demo_pbr_cutaway.blend` (atau file `.blend` episode baru) ke Google Drive di folder **`MyDrive/JPD_Render`**.
2. Buka [colab/JPD_Blender_Cycles_Colab.ipynb](colab/JPD_Blender_Cycles_Colab.ipynb) di Google Colab.
3. Aktifkan **Runtime > Change runtime type > T4 GPU**.
4. Jalankan sel 1 sampai 5 — hasilnya otomatis tersimpan di Google Drive sebagai `<nama_blend>_cycles_1080p.mp4`.

---

## C. Setup MCP for Blender di Device Baru (Opsional untuk Edit Interaktif)

1. Install **Blender 4.2.16 LTS** dan `uv` (`winget install astral-sh.uv`), lalu jalankan:
   ```powershell
   uv tool install mcp-for-blender
   ```
2. Install add-on [tools/mcp_for_blender_addon.py](tools/mcp_for_blender_addon.py) di Blender (`Edit > Preferences > Add-ons > Install from Disk`), centang **MCP for Blender**, lalu simpan preferences.
3. Jalankan [launch_blender_mcp.bat](launch_blender_mcp.bat) (atau `launch_blender_mcp.ps1`) untuk membuka Blender dengan MCP server otomatis aktif di `localhost:9876`.
