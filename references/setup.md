# Setup laptop (sekali)

1. Blender 5.x (dites 5.3) dengan GPU NVIDIA/AMD/Apple.
2. Python 3.9+ dan `pip install -r requirements.txt`.
3. ffmpeg dengan libass di PATH (Windows: `winget install Gyan.FFmpeg`; Mac: `brew install ffmpeg`).
4. Salin `.env.example` jadi `.env`; isi `BLENDER_BIN` bila Blender tidak ada di PATH, dan
   `ELEVENLABS_API_KEY` bila narasi dibuat lewat API.
5. Aset ML ke `aset_ml/` (lihat `aset-lokal.md`).
6. `python lon.py doctor` sampai `SIAP`.

Tanpa laptop (cloud/CI): `pip install bpy==5.3.1` membuat `lon.py preview --cpu` dan `cover --cpu`
bisa jalan dengan map placeholder, berguna untuk menyusun shot plan sebelum aset tersedia.
