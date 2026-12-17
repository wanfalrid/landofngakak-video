---
name: landofngakak-video
description: Membuat video animasi vertikal komedi bertema Mobile Legends untuk akun TikTok Land of Ngakak (@landofngakak), memakai map dan model hero ML milik pengguna di Blender plus karakter 2D Najwan, dari naskah, narasi, shot plan, render GPU di laptop, subtitle, sampai MP4 siap upload. Pakai saat diminta membuat episode, pilot, atau video baru Land of Ngakak.
---

# Land of Ngakak: animasi komedi Mobile Legends

Satu episode = video vertikal 1080x1920, 30-45 detik, bahasa Indonesia, komedi. Najwan
(kartun 2D Si Tanda Tanya, sama dengan akun Najwan Penasaran) nyasar ke Land of Dawn dan
bertemu hero, minion, turret dari model ML milik pengguna.

Pipeline ini turunan `najwan-penasaran-video`: narasi, subtitle, SFX, penggabungan, QC dan
thumbnail sama. Yang beda: dunia diambil dari file lokal (`scripts/lod.py`), naskah komedi
tanpa daftar fakta, dan semua render di laptop ber-GPU.

Referensi (baca yang relevan sebelum tahapnya):

- `references/lessons.md`: **baca pertama kali**.
- `references/aset-lokal.md`: folder `aset_ml/`, `aset.json`, anchor, `cek_aset.py`. **Wajib
  sebelum episode pertama di laptop baru.**
- `references/naskah.md`: struktur naskah komedi.
- `references/episode-format.md`: format shot plan `episode.json` (termasuk `at`, `actors`,
  `beam`, `burn`, `ring_at`).
- `references/render-laptop.md`: perintah render GPU.
- `references/karakter.md`, `references/gaya-visual.md`, `references/publikasi.md`, `references/setup.md`.

## Empat checkpoint (tunggu persetujuan pengguna)

1. **Topik + durasi** sebelum menulis naskah.
2. **Naskah final** sebelum membuat suara.
3. **Suara** (dengarkan bagian nama "Najwan") sebelum shot plan. Setelah ini narasi terkunci.
4. **Lembar preview** sebelum render penuh.

Bila pengguna sedang tidak ada, ambil keputusan paling masuk akal, tulis alasannya, lanjut.

## Alur kerja

Semua tahap lewat `python lon.py <perintah>` dari folder repo (Python 3.9+, tanpa bash). Episode
ada di `episodes/<slug>/`. Pengaturan di `.env` (salin dari `.env.example`).

| Tahap | Perintah | Hasil |
|---|---|---|
| 0. Cek lingkungan | `python lon.py doctor` | semua baris `[OK]` (yang opsional boleh `--`) |
| 1. Aset (sekali per laptop) | ikuti `references/aset-lokal.md`, `blender ... scripts/cek_aset.py` | `aset_ml/aset.json` |
| 2. Episode baru | `python lon.py new <slug> "<judul>"` | folder + template |
| 3. Naskah | tulis `naskah.txt` + `narasi_prompt.txt` (`references/naskah.md`) | **checkpoint 1-2** |
| 4. Narasi | `python lon.py tts <slug> --estimate`, lalu `python lon.py tts <slug>` | `narasi.mp3` (cold open 0,8 s sudah di depan) + `words.json` |
|  | tanpa API key: buat di elevenlabs.io, lalu `python lon.py audio <slug> file.mp3` | sama (timing via whisper) |
| 5. Shot plan | tulis `episode.json` (`references/episode-format.md`), lalu `python lon.py validate <slug>` | 0 error, **checkpoint 3 (suara) sebelum ini** |
| 6. Preview | `python lon.py preview <slug>` | `work/preview.jpg`, **checkpoint 4** |
| 7. Render | `python lon.py render <slug>` (lanjutkan: `--shot <nama> --frames <a> <b>`) | `work/render.mp4` |
| 8. Pasca | `python lon.py post <slug>` (SFX, subtitle, gabung, QC) | `Land of Ngakak - <judul>.mp4`, `RESULT: PASS` |
| 9. Thumbnail | `python lon.py cover <slug>` | `cover.png` |
| 10. Publikasi | `caption.txt`, `deskripsi.txt` (`references/publikasi.md`) | |
| 11. Pelajaran | tambah ke `references/lessons.md`, commit + push (tanpa `aset_ml/`, `.env`) | |

Catatan:
- Naskah: 90-120 kata, tag emosi ElevenLabs (`[excited]`, `[surprised]`, `[curious]`,
  `[dramatically]`, `[warmly]`), `*kata*` di `narasi_prompt.txt` = disorot kuning di subtitle.
  Satu take ~800 karakter; paket gratis 10.000/bulan, jadi naskah harus final dulu.
- Shot plan: 6-9 shot, potong di jeda kalimat dari `words.json`, tiap shot memilih anchor
  (`at`). Wajib: cold open klimaks, medium shot Najwan saat catchphrase, wide shot map, klimaks
  dengan aksi hero.
- Periksa preview: karakter tertutup objek map, kamera menembus pohon/dinding, skala hero vs
  Najwan (hero ~1,5x tinggi Najwan), map masih placeholder (berarti aset.json salah).
- Skrip dasar tetap bisa dipanggil langsung (`scripts/*.py`) bila perlu.

## Aturan

- Model, map, logo ML milik Moonton: `aset_ml/` tidak pernah di-commit atau diunggah.
- Kredit wajib di caption: "Fan animation. Mobile Legends: Bang Bang © Moonton." plus
  "Voice: ElevenLabs" (paket gratis).
- Tanpa musik dan efek suara resmi game; musik ditambahkan di aplikasi TikTok.
- Komedi ringan: tanpa SARA, politik, kekerasan berdarah, merendahkan pemain atau tokoh nyata.
- Karakter Najwan selalu dari `assets/char/`.
- Arah lane menuju musuh = +X lokal anchor; kamera di sisi -Y.
