# Render di laptop (GPU)

Semua langkah episode Land of Ngakak jalan di laptop lewat Claude Code, karena aset ML hanya
ada di sana. Contoh RTX 4050 Laptop di Najwan Penasaran: ~1,25 detik per frame di 1080x1920.

```bash
# cek GPU + satu frame
blender -b --python-exit-code 1 -P scripts/render_shots.py -- episodes/<slug>/episode.json --shot s1_hook --frames 0 0 --gpu --res 1080 1920
# lembar preview
blender -b --python-exit-code 1 -P scripts/render_shots.py -- episodes/<slug>/episode.json --sheet episodes/<slug>/work/preview.jpg --gpu
# render penuh -> satu MP4
blender -b --python-exit-code 1 -P scripts/render_shots.py -- episodes/<slug>/episode.json --all --gpu --res 1080 1920 --video episodes/<slug>/render.mp4
```

- Windows: `blender` = `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"`.
- Log harus menulis `GPU: OPTIX` atau `GPU: CUDA`. "no GPU found": cek driver NVIDIA.
- Lanjutkan render yang terhenti: `--shot <nama> --frames <awal> <akhir>`.
- ffmpeg (dengan libass) wajib di PATH: `winget install Gyan.FFmpeg`.
- Map besar memperlambat render: sembunyikan bagian map yang jauh atau turunkan `samples`.
