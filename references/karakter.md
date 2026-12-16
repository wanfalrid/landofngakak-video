# Karakter: Najwan

Versi kartun 2D dari pembuat akun. Ditempatkan di dunia 3D sebagai image plane (PNG
transparan, tinggi 1,75 m, menghadap kamera), jadi tetap terkena cahaya scene.

## Ciri

- Kepala sedikit besar, mata cokelat lebar, pipi merona tipis.
- Rambut hitam ikal "comma hair": poni terbelah di tengah, ujungnya melengkung ke dalam.
- Hoodie teal dengan logo "?" putih di dada kanan, tali hoodie putih.
- Celana gelap, sepatu putih.
- Tanda "?" melayang di atas kepala (objek terpisah). Berubah jadi "!" oranye saat kaget.
- Garis luar gelap tebal di sekeliling siluet supaya menyatu dengan dunia 3D.

## Palet

| Bagian | Hex |
|---|---|
| Kulit | #E2A87F (bayangan #C98A62) |
| Rambut | #1B1715 |
| Hoodie | #1E7480 (gelap #165A63) |
| Celana | #22252B |
| Sepatu | #F5F5F5 |
| Garis luar | #1B1715 |
| Aksen "!" | #F97316 |

## Aset di `assets/char/`

| File | Dipakai untuk |
|---|---|
| najwan_netral.png | diam, mendengarkan |
| najwan_bicara.png | mulut terbuka; selang-seling dengan netral tiap 3 frame saat bicara |
| najwan_senang.png | setelah catchphrase, momen lucu |
| najwan_kaget.png | tangan ke atas, mulut "O" |
| najwan_terbang.png | badan miring, kaki terbuka, saat terlempar |
| najwan_sedih.png | alis turun, mulut cemberut, momen haru |
| mark_tanya.png / mark_seru.png | tanda "?" hitam dan "!" oranye |

Ekspresi dan pose baru: tambah entri di `E` (ekspresi) atau `P` (pose) di
`scripts/gen_char.py`, lalu `python3 scripts/gen_char.py assets/char`.

## Warga (`assets/warga/`)

10 orang dari `scripts/gen_warga.py`, gaya sama dengan Najwan: 5 perempuan (dua berhijab,
rambut panjang, nenek bersanggul, anak berkuncir) dan 5 laki-laki (berkumis, bertopi,
berponi, anak jabrik, berkacamata). Pose: `idle`, `walkA`/`walkB` (selang-seling = jalan),
`wave`, dan untuk laki-laki `kaget`, `sedih`. Tinggi dewasa 1,5-1,74 m, anak ~1,15 m.
Dunia `market` memuat tiap orang dua kali (salinan `id#2`, dibalik) supaya kerumunan ramai.
