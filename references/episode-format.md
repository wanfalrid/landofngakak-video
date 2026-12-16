# Format episode.json (shot plan sebagai data)

Satu file per episode. `scripts/render_shots.py` membacanya; tidak perlu menulis kode
Blender per episode. Contoh lengkap: `examples/pilot-bumi-berhenti/episode.json`.

```jsonc
{
  "title": "Bagaimana jika ...?",
  "fps": 24, "res": [540, 960], "samples": 10,
  "frames_dir": "work/frames",              // relatif terhadap file ini
  "facts": [                                // dipakai qc.py: tiap angka di subtitle harus ada di sini
    {"claim": "... 1.670 km/jam ...", "source": "https://..."}
  ],
  "shots": [ /* berurutan, waktu absolut dalam detik, mengikuti words.json */ ]
}
```

## Shot

| Kunci | Isi |
|---|---|
| `name` | nama folder frame, mis. `s1_globe` |
| `world` | lingkungan dari `world.BUILDERS`: `village`, `globe`, `beach`, `market` (pasar ramai dengan warga, Puskesmas di x -12,6, sekolah di x 12,6) |
| `start`, `end` | detik absolut; batas shot sebaiknya jatuh di jeda narasi |
| `camera` | lihat bawah |
| `najwan` | hanya untuk `village` (dan lingkungan lain yang punya karakter) |
| `globe` | hanya untuk `globe` |
| `chaos` | momen klimaks: `{"at": 13.25, "props": true, "debris": true, "trees": true}` membuat tong, peti, daun terbang ke timur (+X), pohon miring. Tambah `"mode": "float"` supaya benda melayang naik pelan (gravitasi hilang) |
| `daylight` | siklus hari `[[t, fase], ...]` diinterpolasi: 0 = matahari terbit (timur), 0,25 = siang, 0,42 = golden, 0,5 = terbenam, 0,75 = malam. Nilai > 1 = hari berikutnya. Jendela dan lampu menyala saat malam. `village` dan `beach` |
| `water` | tinggi air laut `[[t, z], ...]`, hanya `beach` (normal -0,12; banjir 0,85) |
| `crowd` | hanya `market`: warga. Tanpa kunci ini dipakai susunan default `MARKET_CROWD` (20 orang). `{"show": false}` kosong; `"only": [id, ...]` hanya orang tertentu; `"people": {id: [x, y, mode, arah, kecepatan]}` mengubah/menambah posisi (mode `idle`, `walk`, `wave`, `talk`; arah 1 kanan, -1 kiri); `"men_react": [[t, "kaget"], [t, "sedih"]]` pose warga laki-laki (yang berjalan berhenti); `"vanish_at": t` warga perempuan bersinar lalu memudar jadi kilauan (bisa juga di tingkat episode) |
| `stroller` | hanya `market`: `true` menampilkan kereta bayi kosong di samping Najwan |

### camera

```jsonc
"camera": {
  "lens": 35,                       // mm, sensor vertikal 36 mm
  "fstop": 4.0,                     // null = tanpa depth of field
  "focus": [0, 0.3, 1.0],           // titik fokus, atau "focus_dist": 4.6
  "ease": "smooth",                 // "smooth" (default) atau "linear"
  "keys": [                         // u = progres 0..1 di dalam shot
    {"u": 0, "pos": [x, y, z], "target": [x, y, z]},
    {"u": 1, "pos": [x, y, z], "target": [x, y, z]}
  ],
  "shake": [{"t": 13.25, "dur": 4.4, "amp": 0.11, "floor": 0.25, "decay": 0.7}],
  "shake_seed": 2,
  "follow": {"after": 15.82, "dx": 0.9, "dur": 1.2}   // kamera ikut bergeser ke kanan
}
```

Koordinat: X = timur/kanan layar, Y = menjauh dari kamera, Z = atas. Najwan default di
`[0, 0.3, 0]`, kepalanya di z~1,5, tanda "?" di z~1,74.

### najwan

```jsonc
"najwan": {
  "pos": [0, 0.3, 0],
  "expr": [[0, "netral"], [5.3, "senang"]],   // [waktu absolut, ekspresi]: netral bicara senang kaget terbang sedih
  "talk": [[3.64, 4.74]],                     // mulut buka-tutup tiap 3 frame
  "mark": "tanya",                            // "tanya", "seru", atau null
  "mark_dx": 0.12, "mark_hop": [[3.64, 4.2]], // geser dan lompatan kecil tanda
  "mark_keys": [[0, "tanya"], [14.4, "seru"]], // ganti tanda di waktu tertentu
  "slide": {"from": 13.25, "dist": 0.35, "dur": 2.0},
  "hover": 0.12,                              // naik-turun pelan (terasa ringan)
  "hop": [[28.1, 28.6, 0.9], [29.4, 30.0, 1.4]], // lompatan: [mulai, selesai, tinggi m]
  "float": {"from": 43.8, "height": 1.5, "dur": 1.5}, // melayang naik lalu bertahan
  "fly_at": 15.82,                            // terlempar ke timur sambil berputar
  "show": true
}
```

Saat `chaos` aktif Najwan otomatis kaget dengan "!" oranye sampai `fly_at`.

### globe

`{"spin": 0.9, "stop_at": 1.3, "angle0": -1.2}` berputar lalu berhenti mendadak, atau
`{"angle": [0.05, 0.15], "arc": true}` berputar pelan dengan panah oranye dari penanda.
`"arc": [[t, derajat], ...]` menggambar panah sedikit demi sedikit (maks 172 derajat),
cocok untuk "dalam X jam kita sudah menempuh ...".

## cover

Shot tambahan untuk thumbnail, tidak ikut video: kunci shot biasa plus `t` (detik yang
dirender), `title` dan `kicker` untuk `make_cover.py`. Render dengan
`render_shots.py episode.json --cover work/cover_bg.png`. Lihat `references/publikasi.md`.

## Alur

1. Tulis episode.json dari shot plan dan words.json.
2. `python3 scripts/render_shots.py episode.json --sheet work/preview.jpg` (sekitar 40 detik):
   3 still per shot berlabel. Tunjukkan ke pengguna, perbaiki kamera/komposisi.
3. `python3 scripts/render_shots.py episode.json --all` di latar belakang.
4. Butuh gerakan yang tidak ada di format ini? Tambah kunci baru di `apply_state` pada
   render_shots.py (dan dokumentasikan di sini), jangan menulis skrip terpisah per episode.

## Land of Dawn (default world `landofdawn`, scripts/lod.py)

Kunci `world` boleh dihilangkan. Map dan aktor dari `aset_ml/aset.json` (lihat
`aset-lokal.md`); yang belum ada diganti placeholder.

| Kunci shot | Isi |
|---|---|
| `at` | anchor tempat shot: `mid`, `turret_musuh`, `bush`, `base`, atau anchor lain di aset.json. Semua posisi di shot relatif ke anchor ini: +X menyusuri lane ke arah musuh, Y menjauh dari kamera, Z atas |
| `actors` | daftar aktor (lihat bawah) |
| `beam` | tembakan turret `[[t0, t1, dari, ke], ...]`; `dari`/`ke` = `[x,y,z]`, `"@anchor"`, `"@anchor:top"`, atau `"najwan"` |

Aktor:

```jsonc
{"id": "musuh", "asset": "minion_musuh",     // asset = id di aset.json "actors"
 "copies": 3, "gap": [0.7, 0.6],             // salinan berjajar, berpusat di posisi keys
 "keys": [[t, x, y, z], ...],                // posisi (detik absolut), interpolasi linear
 "yaw": 0,                                   // derajat; 0 = menghadap kamera; "move" = arah gerak
 "yaw_rest": -90,                            // arah saat diam bila yaw "move"
 "spin": [[t0, t1, putaran_per_detik]],      // berputar (Balmond)
 "act": [[t, "walk"], [t2, "attack"]],       // animasi dari aset.json "actions", diulang
 "show": [t0, t1],                           // terlihat hanya di rentang ini
 "scale": 1.0}
```

Tambahan `najwan`: `"burn": [[t, 0], [t2, 1]]` gosong (gelap + asap), `"ring_at": t` cincin
respawn (pakai bersama `"appear_at"`). Najwan bisa `fly_at` (terlempar ke +X) dan `slide`
(jarak negatif = lari ke kiri).
