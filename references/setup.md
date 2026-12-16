# Setup dan masalah umum

## Paket

```bash
pip install bpy==5.3.1            # Blender sebagai modul Python, render Cycles di CPU
pip install cairosvg opencv-python-headless faster-whisper piper-tts numpy soundfile
# ffmpeg dengan libass harus ada di PATH
# font Poppins ExtraBold: npm pack @fontsource/poppins, salin poppins-latin-800-normal.woff ke ~/.fonts, fc-cache -f
```

Clone suara (opsional, berat):

```bash
pip install torch torchaudio                       # dari PyPI; index pytorch.org sering diblokir
pip install --no-deps chatterbox-tts
pip install conformer librosa omegaconf pyloudnorm resemble-perth s3tokenizer "diffusers<0.36" "huggingface-hub>=0.34,<1.0"
```

## Domain jaringan yang dibutuhkan

- `huggingface.co` dan `*.hf.co` (model Whisper, Piper, Chatterbox).
- ElevenLabs lewat konektor MCP, atau `api.elevenlabs.io` bila memakai API key.

## Masalah yang pernah terjadi

| Gejala | Penyebab / solusi |
|---|---|
| Eevee render 80 detik/frame dan EGL error | Tidak ada GPU. Pakai Cycles CPU (sekitar 5-12 s/frame di 540x960). |
| faster-whisper: `open() got an unexpected keyword argument 'metadata_errors'` | Versi PyAV. Decode audio sendiri dengan ffmpeg ke float32 (sudah di `word_timings.py`). |
| Chatterbox: `TorchCodec is required` | Simpan dengan soundfile, bukan torchaudio. |
| `huggingface-hub>=0.34.0,<1.0 is required` | Turunkan huggingface-hub dan diffusers seperti di atas. |
| Nama "Najwan" salah diucapkan | Generate beberapa kali dan pilih yang paling akurat (`tts_clone.py` otomatis); di ElevenLabs coba take lain. Whisper sering menulis "Najuan": itu wajar, perbaiki di words.json. |
| Qwen3-TTS Indonesia | Terlalu cepat dan salah ucap ("berputar" jadi "berkuta"). Jangan dipakai. |
| Subtitle menutupi badan karakter | Ubah `--y` di make_subs.py atau geser kamera. |

## Perkiraan waktu (CPU 2 core, tanpa GPU)

- Narasi ElevenLabs: beberapa detik. Clone Chatterbox: ~30 detik per kalimat per percobaan.
- Render: shot globe ~6 s/frame, shot desa ~7-12 s/frame. Video 17 detik sekitar 55 menit.
  Dengan GPU (mis. RTX 4050, Eevee) jauh lebih cepat.
