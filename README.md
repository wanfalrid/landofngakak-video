# landofngakak-video

Pipeline animasi komedi Mobile Legends untuk TikTok @landofngakak. Bisa dipakai agent apa pun
(lihat `AGENTS.md`) atau manual.

```bash
pip install -r requirements.txt
cp .env.example .env          # isi BLENDER_BIN / ELEVENLABS_API_KEY
python lon.py doctor
python lon.py preview terjebak-land-of-dawn
```

Detail di `SKILL.md`. Aset ML (map, hero, minion) disimpan lokal di `aset_ml/` dan **tidak**
di-commit. Turunan dari `najwan-penasaran-video`.
