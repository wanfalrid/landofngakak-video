# Publikasi: caption, deskripsi, thumbnail

Setiap episode selesai dengan tiga file di folder episode, dikirim bersama MP4:

- `caption.txt` untuk TikTok dan Reels
- `deskripsi.txt` untuk YouTube Shorts
- `work/cover.png` thumbnail 1080x1920

## Gaya tulisan

- Singkat, padat, jelas, tidak alay: tanpa huruf kapital semua, tanpa deretan emoji,
  tanpa "wajib nonton", "auto kaget", "gak nyangka".
- Bahasa santai tapi rapi, sapaan "kita"/"kamu".
- Selalu ada kredit `Fan animation. Mobile Legends: Bang Bang © Moonton.`
- Tanpa em-dash sebagai pemisah.
- Selalu ada `Voice: ElevenLabs` bila narasi dari ElevenLabs paket gratis.
- Hashtag tetap 5: `#mobilelegends #mlbb #animasi #bagaimanajika #landofngakak` (ganti satu yang
  terakhir dengan topik episode bila jelas lebih cocok, misal `#luarangkasa`).

## caption.txt

```
<Pertanyaan judul. Satu kalimat pancingan singkat.>

Fan animation. Mobile Legends: Bang Bang © Moonton.
Voice: ElevenLabs
#mobilelegends #mlbb #animasi #bagaimanajika #landofngakak
```

Contoh: "Kalau bumi berputar 2x lebih cepat, sehari cuma 12 jam. Lalu apa lagi yang berubah?"

## deskripsi.txt

```
<Baris yang sama dengan caption.>

<2-5 kalimat: fakta utama berurutan seperti di video, tiap kalimat satu fakta.>

<Satu ajakan komentar berupa pertanyaan.>

Fan animation. Mobile Legends: Bang Bang © Moonton.
Voice: ElevenLabs
#mobilelegends #mlbb #animasi #bagaimanajika #landofngakak
```

## Thumbnail

1. Tambahkan kunci `cover` di episode.json: satu shot (format sama dengan shot biasa) plus
   `t` (detik yang dirender), `title`, `kicker`. Pilih momen paling ekspresif: Najwan kaget
   atau beraksi, benda beterbangan. Kamera dekat (lens ~30, jarak ~3,6 m) dan target lebih
   tinggi dari Najwan (z ~1,7), supaya Najwan besar di setengah bawah dan langit kosong di atas
   untuk judul. Contoh: `examples/pilot-bumi-berhenti/episode.json` dan
   `episodes/bumi-2x-cepat/episode.json`.
2. `python3 scripts/render_shots.py episode.json --cover work/cover_bg.png`
   (1080x1920, 48 sampel, ~2 menit di CPU; tambah `--gpu` di laptop).
3. `python3 scripts/make_cover.py work/cover_bg.png work/cover.png --kicker "BAGAIMANA JIKA... · EP <n>" --title "Baris|*baris kuning?"`
   Judul 2-3 baris, maks ~15 karakter per baris, kata kunci di baris kuning (`*`).
4. Lihat hasilnya: judul tidak menutupi wajah atau tanda "!"/"?", semua di dalam potongan 3:4
   (y 240-1680) yang tampil di grid profil.
