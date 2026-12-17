# Pelajaran

Baca sebelum mulai. Setelah setiap episode, tambahkan pelajaran baru (tanggal, episode, apa
yang salah, aturan baru). Pelajaran dari Najwan Penasaran yang masih berlaku:

- Narasi dikunci sebelum render; waktu shot diambil dari words.json.
- ElevenLabs bisa salah ucap "Najwan": dengarkan sebelum lanjut.
- Efek suara pelan di bawah narasi (`SFX_GAIN=0.45`).
- Tanah/lantai kosong di sepertiga bawah frame terlihat sepi: turunkan kamera atau taruh
  objek di latar depan.
- Lembar preview dulu, render penuh setelah disetujui.

## 2026-12-16, Ep 1 "Terjebak di Land of Dawn" (persiapan)

- Kredit ElevenLabs gratis cuma cukup 1 take penuh (~820 karakter): pastikan naskah final
  sebelum generate.
- Shot plan ditulis di cloud dengan map placeholder; posisi kamera perlu disetel ulang di
  laptop setelah map asli dimuat (cek objek map yang menghalangi).
- Di shot `bush`, karakter harus di depan semak (y negatif) supaya tidak tertutup.

## 2026-12-16, setup aset di laptop (Windows, RTX 4050)

- Map `map mlbb 2022_fbx_Scene.fbx`: tanah asli di z 307,1 dan lane mid ~13-20 m. Dipakai
  skala 0,5 + offset z -153,55 (lane ~6,5-10 m, turret ~3,6 m, semak ~2,5 m). Base biru di +X
  dunia, jadi tim kita = biru dan semua anchor `yaw` 180.
- Map ini punya empty berlabel (`RED_TOWER_MID03`, `BLUE_TOWER_MID02`, ...): baca posisinya
  lewat Blender MCP, jangan menebak dari overview.
- Kamera menembus pohon/batu tidak kelihatan di overview. Cek frustum dulu: tembakkan ~60-96
  ray per posisi kamera ke arah target lewat Blender MCP; >15% kena objek map = pindah kamera
  atau anchor. Jalur lane mid bebas cuma ~6 m (skala 0,5): kamera s4 harus di y lokal ~-2,5.
- Hero dari paket 7z = OBJ statis (tanpa armature/action), importer memberi rotasi X 90 dan
  MTL memberi emisi abu-abu (Ke 0,5) sehingga model tampak putih. Siapkan `.blend` sendiri:
  rotasi 0, emisi 0, kapak dipindah ke tangan, pivot di kaki, tekstur dipaketkan.
- ffmpeg Windows (gyan.dev) crash di `drawtext` tanpa `fontfile` (fontconfig tidak punya
  config). `render_shots.py --sheet` sekarang memakai `assets/fonts/Poppins-Bold.ttf`.
- Minion belum ada modelnya: masih placeholder kapsul biru/merah.
- Render penuh 1080x1920 = ~2 MB per frame (~2,1 GB untuk 45 detik) dan ~1,1 s/frame di RTX
  4050. Cek ruang disk dulu (>= 4 GB). Disk penuh membuat PNG 0 byte atau terpotong tanpa
  error sampai Blender gagal menyimpan; cek semua frame dengan `ffmpeg -v error -i f -f null -`
  sebelum encode. Di laptop ini D: penuh, jadi frame disimpan di
  C:\Users\Asus\landofngakak-work lewat junction `work/frames`.
- Minion: "Buff Creep Pack" berisi 61 OBJ monster jungle, tidak ada minion lane asli. Dipakai
  `mon_saberguai` (robot biru) = `minion_kita` dan `mon_Survivalzhanshi` (golem gelap-oranye)
  = `minion_musuh`, tinggi ~1,1 m. OBJ dari paket ini berdiri bila diputar X 90 (beda dengan
  Balmond); part-nya terpecah per jahitan UV, jadi senjata tidak bisa dipisah otomatis.
  Pivot dihitung dari kaki (abaikan 20% tepi kiri/kanan) supaya tongkat tidak membuat model
  melayang.
- Folder kerja pindah dari D:\animasi-ml ke C:\Projek-AI\landofngakak-video: junction skill
  (~/.claude/skills) dan `work/frames` tidak ikut pindah dan harus dibuat ulang.

## 2026-12-17, v2: bisa dipakai agent lain

- Semua tahap lewat `python lon.py`; skrip satu per satu hanya untuk debug.
- `lon.py validate` (otomatis sebelum preview/render) menolak kunci salah ketik, ekspresi dan
  anchor yang tidak ada; dulu diabaikan diam-diam.
- `lon.py tts` menulis words.json dari timestamp ElevenLabs dan menambah jeda cold open.
- `lon.py render` sekarang mengecek ruang disk, melanjutkan frame yang ada, dan memeriksa PNG
  rusak sebelum encode (pelajaran disk penuh 16 Des). Frame di disk lain: `LON_FRAMES`.
