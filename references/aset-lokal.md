# Aset lokal: map dan hero ML

Model ML hanya ada di laptop, di folder `aset_ml/` dalam repo (sudah di `.gitignore`).
Lokasi lain bisa dipakai lewat variabel lingkungan `LON_ASET=<folder>`.

## Susunan

```
aset_ml/
  aset.json            # dibuat dari aset.contoh.json
  map/...fbx           # map Land of Dawn (beserta folder teksturnya)
  hero/...fbx|glb      # hero, mis. balmond
  minion/...           # minion merah (musuh) dan biru (kita), bila ada
  laporan_aset.json    # hasil cek_aset.py
  overview.png         # hasil cek_aset.py
```

## aset.json

- `map`: `file`, `scale`, `rot` (derajat XYZ), `offset`. FBX hasil rip sering dalam cm
  (scale 0.01) atau sumbu Y-atas (rot [90,0,0]). Targetnya: lebar lane ~5-8 m, tanah di z 0.
- `anchors`: titik penting di map, koordinat **setelah** scale/rot:
  - `mid`: tengah mid lane.
  - `turret_musuh`: turret musuh terdekat di mid lane, plus `top` = tinggi kristal/ujung tembak (m).
  - `bush`: semak dekat mid lane.
  - `base`: titik respawn base kita.
  - `yaw` (derajat): putar supaya +X lokal mengarah ke base musuh menyusuri lane.
  - Boleh tambah anchor lain (mis. `lord`, `turtle`) dan dipakai di `episode.json` lewat `"at"`.
- `actors`: id aset -> `file`, `scale`, `rot`, `fwd_yaw` (koreksi bila model tidak menghadap
  -Y), `actions` (nama kunci -> nama action di file: `idle`, `walk`, `attack`, `spin`).
  Id yang dipakai episode 1: `balmond`, `minion_musuh`, `minion_kita`. Hero lain: tambah id baru.
- `daylight` (0,25 siang, 0,3 sore cerah), `sky_radius` (perbesar bila map > 400 m).

Aset yang belum ada otomatis diganti placeholder low-poly (log `WARN`/`INFO`), jadi episode
tetap bisa dipreview.

## Langkah pertama di laptop

1. Salin map dan hero ke `aset_ml/`, buat `aset.json` dari contoh (isi path file).
2. `blender -b --python-exit-code 1 -P scripts/cek_aset.py`
   - menulis `aset_ml/laporan_aset.json`: ukuran (m), armature, daftar action, tekstur hilang,
     saran scale hero.
   - menulis `aset_ml/overview.png`: map dari atas dengan grid berlabel koordinat.
3. Isi `scale`/`rot` map sampai ukurannya masuk akal, jalankan ulang, lalu baca koordinat
   anchor dari overview (atau buka map di Blender lewat MCP dan baca posisi objek turret/semak).
4. Isi `actions` dari `laporan_aset.json`. Tanpa armature/action, hero tetap bisa bergerak
   (geser, putar/`spin`), hanya tanpa animasi tubuh.
5. Tekstur hilang: salin folder teksturnya di samping file FBX atau perbaiki path, lalu ulangi.
6. Lembar preview episode; sesuaikan kamera di `episode.json` bila ada objek map menghalangi.
