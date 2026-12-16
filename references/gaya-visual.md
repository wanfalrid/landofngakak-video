# Gaya visual

Referensi: video penjelasan sains sinematik bergaya low-poly (Ricks Clips dan sejenisnya):
dunia 3D sederhana tapi kaya detail, karakter datar, kamera selalu bergerak.

## Dunia

- Low-poly flat shading: tanah grid dengan noise kecil, rumah kotak + atap limas,
  pohon kerucut/ikosfer, gunung ikosfer pipih berwarna biru-ungu di kejauhan.
- Golden hour: langit gradasi oranye ke ungu (kubah emisi yang tidak menyinari scene),
  matahari rendah warna #FFB37A dari kiri depan, piringan matahari di belakang.
- Jendela dan lampu jalan beremisi hangat supaya ada titik cahaya.
- Props yang bisa diterbangkan: tong, peti, daun.

## Kamera dan render

- Lensa 28-50 mm, sensor vertikal 36 mm. Depth of field f/1.6-4 untuk medium shot.
- Selalu bergerak pelan (dolly, push-in, tracking); guncangan saat klimaks.
- Objek di latar depan menambah kedalaman.
- Cycles CPU, 540x960, 24 fps, 10-14 sampel + adaptive + denoise, AgX Medium High
  Contrast. Diperbesar ke 1080x1920 saat assembly dengan glow halus dan vignette.
- Hindari terlalu banyak tanah kosong di sepertiga bawah frame: rendahkan kamera atau
  arahkan sedikit ke atas.

## Subtitle

- Satu kata per tampilan, Poppins ExtraBold 104 px, putih, outline gelap 8 px, efek pop.
- Kata kunci kuning (#FFD23F).
- Hook dua baris di atas selama 3,5 detik pertama, baris kedua kuning.
- `@landofngakak` kecil di kanan bawah.

## Suara

- Narasi -14 LUFS, pad ambient lembut di bawahnya, boom saat kejutan, whoosh di transisi.
- Musik populer tambahkan di TikTok, jangan dibakar ke file (hak cipta).
