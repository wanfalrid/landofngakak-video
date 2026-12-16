# Naskah

## Gaya

- Bahasa Indonesia santai, "aku" dan "kalian", kalimat pendek dan gampang diucapkan.
- Najwan: penasaran, ekspresif, sedikit konyol tapi cerdas.
- Komedi ala pemain ML: istilah game (lane, turret, bush, recall, respawn, last hit) dipakai
  apa adanya, lelucon dari logika game yang dibawa ke "dunia nyata".
- Tidak perlu daftar fakta; kalau menyebut angka atau mekanik game, pastikan benar.
- Hindari politik, agama, SARA, tokoh nyata, menghina pemain atau hero tertentu.

## Struktur 30-45 detik (90-120 kata)

0. Cold open (0-1 s): potongan momen paling dramatis dari klimaks, tanpa narasi atau
   dengan satu kata/efek suara, lalu langsung masuk hook.
1. Hook (1-3 s): "Bagaimana jika ...?"
2. Catchphrase (3-6 s): "Najwan nyasar, nih!"
3. Konteks (6-15 s): situasi awal di Land of Dawn.
4. Eskalasi (15-35 s): dampak bertahap, detik pertama, lalu jam/hari, makin dramatis.
5. Punchline / twist (35-42 s).
6. Penutup (42-45 s): pertanyaan untuk penonton supaya berkomentar.

## Open loop dan close loop (wajib)

Open loop = membuka rasa penasaran tanpa langsung menjawab. Close loop = menjawabnya.
Penonton bertahan karena otak ingin tahu jawabannya.

- **Loop pertama di 3-6 detik**: tepat setelah catchphrase, janjikan sesuatu yang baru
  dijawab di detik 30-40. Contoh: "...dan dampak terakhirnya bikin manusia punah."
- **Loop sambung-menyambung**: buka loop berikutnya sebelum loop lama ditutup, supaya selalu
  ada alasan untuk lanjut. Kalimat jembatan: "Tapi itu belum seberapa...", "Yang paling
  serius justru...", "Dan ini yang jarang orang tahu...".
- **Setiap loop wajib ditutup** di video yang sama. Janji yang tidak ditepati = penonton
  merasa tertipu dan berhenti percaya.
- **Maksimal 2-3 loop** per video 45 detik. Terlalu banyak terasa seperti clickbait.
- Loop harus jujur: yang dijanjikan benar-benar ada di fakta (`facts`), bukan dilebih-lebihkan.
- Cek akhir: tandai tiap loop di naskah (BUKA/TUTUP) dan pastikan jumlahnya sama.

## Teknik retensi (wajib)

- **Visual hook di detik 0**: frame pertama sudah bergerak atau ganjil (benda melayang,
  orang menghilang, kamera melesat). Jangan mulai dari pemandangan diam.
- **Cold open (in medias res)**: 0,6-1 detik shot klimaks diletakkan paling depan, lalu
  potong ke hook. Di episode.json: shot pertama memakai keadaan klimaks (mis. `chaos`,
  `vanish_at`) dengan waktu 0-1 s, dan narasi hook dimulai sekitar 0,8 s.
- **Hening sebelum fakta besar**: jeda "..." 0,4-0,6 detik di narasi tepat sebelum angka
  atau twist terpenting, dan di sfx.json turunkan pad/hentikan dengungan di titik itu.
- **Seamless loop di akhir**: kalimat penutup menyambung ke kalimat pembuka, dan frame
  terakhir mirip frame pertama, supaya video terasa berputar dan ditonton ulang. Contoh:
  penutup "...jadi, kamu masih mau tahu..." disambung pembuka "...bagaimana jika ...?".
  Pertanyaan komentar boleh tetap ada, asalkan kalimat terakhir tetap menyambung ke awal.

## Format keluaran

```
JUDUL:
HOOK DI LAYAR (2 baris, baris 2 kuning): ... | ...
ADEGAN n (mulai-selesai)
- Narasi: (dengan tag emosi ElevenLabs bila dipakai, mis. [excited])
- Najwan: ekspresi (netral/bicara/senang/kaget/terbang) + aksi
- Kamera: (wide / medium / close-up, gerak)
- Lingkungan & props:
LOOP: BUKA "..." (detik) -> TUTUP "..." (detik)
RETENSI: cold open (shot apa), visual hook detik 0, titik hening (detik), sambungan akhir ke awal
SUMBER FAKTA:
- klaim -> sumber
CAPTION + 5 HASHTAG:
```

## Contoh (pilot)

"[curious] Bagaimana jika bumi berhenti berputar... satu detik saja? [excited] Najwan
penasaran, nih! [warmly] Di Indonesia, kita sebenarnya ikut berputar lebih dari 1.600
kilometer per jam. [dramatically] Kalau bumi tiba-tiba berhenti... semua yang tidak
terikat, termasuk aku... [surprised] langsung terlempar ke timur!"
