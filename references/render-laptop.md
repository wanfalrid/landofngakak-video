# Render di laptop (GPU)

```bash
python lon.py preview <slug>                         # lembar preview, ~1 menit
python lon.py render <slug>                          # semua shot 1080x1920 -> work/render.mp4
python lon.py render <slug> --shot s4_turret --frames 0 40   # ulang sebagian
python lon.py render <slug> --fresh                  # render ulang semua frame
```

- `render` otomatis: cek ruang disk, **lanjutkan** frame yang sudah ada, cek semua PNG
  (hilang/0 byte/terpotong dihapus dan diminta render ulang), lalu encode `work/render.mp4`.
  Jalankan ulang perintah yang sama bila terhenti.
- Disk repo penuh: `LON_FRAMES=<folder di disk lain>` di `.env` (ganti junction `work/frames`).
- Log Blender harus menulis `GPU: OPTIX` atau `GPU: CUDA`; "no GPU found" = cek driver.
- RTX 4050 Laptop: ~1,1 detik per frame di 1080x1920 (45 detik video ~20 menit), ~2 MB/frame.
- Perintah Blender mentah (bila perlu): `blender -b --python-exit-code 1 -P scripts/render_shots.py -- <episode.json> [--sheet|--all|--cover] [--resume] ...`
