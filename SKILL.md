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

Semua di satu folder episode (`episodes/<slug>/`). Jalankan Blender sebagai
`blender -b --python-exit-code 1 -P scripts/<skrip>.py -- <argumen>` (Windows: path lengkap
`blender.exe`). Skrip non-Blender cukup `python`.

1. **Aset** (sekali per laptop): ikuti `references/aset-lokal.md` sampai `aset_ml/aset.json`
   berisi map, anchor, dan aktor, lalu lembar preview tidak lagi memakai placeholder.
2. **Naskah** (`references/naskah.md`): 90-120 kata, tag emosi ElevenLabs.
3. **Narasi**: ElevenLabs (`eleven_v4`, suara Masfi `i7MffmMHvKSkDidp3iXj`), lewat MCP atau
   web elevenlabs.io. Simpan `narasi.mp3`. Paket gratis 10.000 karakter/bulan, satu take
   ~800 karakter: cek kredit dulu.
4. **Timing per kata** ke `words.json` (`[{"w","s","e","hl"}]`): dari timestamp ElevenLabs
   bila ada, atau `python scripts/word_timings.py narasi.wav words.json`. Cold open = narasi
   digeser 0,8 detik (tambahkan hening di depan `narasi.wav`, geser semua timing).
5. **Shot plan** `episode.json`: 6-9 shot, potong di jeda kalimat, tiap shot memilih anchor
   (`at`). Wajib: cold open klimaks, medium shot Najwan saat catchphrase, wide shot map, klimaks
   dengan aksi hero.
6. **Lembar preview** (GPU): `... render_shots.py -- episodes/<slug>/episode.json --sheet
   episodes/<slug>/work/preview.jpg --gpu`. Periksa: karakter tertutup objek map, kamera
   menembus dinding/pohon, skala hero vs Najwan (hero ~1,5x tinggi Najwan), map placeholder
   (berarti aset.json salah). Tunjukkan ke pengguna (checkpoint 4).
7. **Render penuh**: `... --all --gpu --res 1080 1920 --video episodes/<slug>/render.mp4`.
8. **SFX**: `python scripts/make_sfx.py sfx.json sfx.wav` (pelan, narasi dominan).
9. **Subtitle**: `python scripts/make_subs.py words.json subs.ass --dur <durasi> --hook "baris 1|baris 2"`.
10. **Gabung**: `bash scripts/assemble.sh render.mp4 - narasi.wav sfx.wav subs.ass "Land of Ngakak - <Judul>.mp4" <durasi>`
    (Windows: Git Bash).
11. **QC**: `python scripts/qc.py "<video>.mp4" --episode episode.json --words words.json --sheet work/qc_sheet.jpg`.
    Cek `angka` boleh diabaikan bila naskah memang tanpa angka.
12. **Publikasi** (`references/publikasi.md`): `caption.txt`, `deskripsi.txt`, thumbnail
    (`render_shots.py --cover`, lalu `make_cover.py`).
13. **Pelajaran** baru ke `references/lessons.md`, commit dan push (tanpa `aset_ml/`).

## Aturan

- Model, map, logo ML milik Moonton: `aset_ml/` tidak pernah di-commit atau diunggah.
- Kredit wajib di caption: "Fan animation. Mobile Legends: Bang Bang © Moonton." plus
  "Voice: ElevenLabs" (paket gratis).
- Tanpa musik dan efek suara resmi game; musik ditambahkan di aplikasi TikTok.
- Komedi ringan: tanpa SARA, politik, kekerasan berdarah, merendahkan pemain atau tokoh nyata.
- Karakter Najwan selalu dari `assets/char/`.
- Arah lane menuju musuh = +X lokal anchor; kamera di sisi -Y.
