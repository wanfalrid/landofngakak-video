"""Check an episode.json before rendering: unknown keys (typos are otherwise silently ignored),
missing fields, times outside their shot, gaps between shots, anchors/assets/expressions
that do not exist, and a narration length that does not match the last shot.

usage: python validate_episode.py episodes/<slug>/episode.json
exit code 1 on errors; warnings only print.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

EP_KEYS = {"title", "fps", "res", "samples", "frames_dir", "facts", "shots", "cover", "_catatan"}
SHOT_KEYS = {"name", "start", "end", "world", "at", "fade", "daylight", "najwan", "camera", "actors",
             "beam", "_catatan"}
LEGACY_SHOT_KEYS = {"water", "props", "trees", "debris", "decay", "chaos", "crowd", "vehicles", "stroller",
                    "empty_stalls", "globe", "mode", "blackout", "cycles", "floor", "dur"}
COVER_KEYS = SHOT_KEYS | {"t", "title", "kicker", "samples"}
NJ_KEYS = {"pos", "expr", "talk", "mark", "mark_dx", "mark_hop", "mark_keys", "fly_at", "slide", "hop",
           "hover", "float", "show", "appear_at", "vanish_at", "burn", "ring_at"}
CAM_KEYS = {"keys", "lens", "fstop", "focus", "focus_dist", "follow", "ease", "shake", "shake_seed", "res", "samples"}
CAMKEY_KEYS = {"u", "pos", "target", "lens"}
ACTOR_KEYS = {"id", "asset", "copies", "gap", "keys", "yaw", "yaw_rest", "spin", "act", "show", "scale"}
EXPR = {"netral", "bicara", "senang", "kaget", "terbang", "sedih"}
MARKS = {"tanya", "seru", None}

errors, warns = [], []


def err(m):
    errors.append(m)


def warn(m):
    warns.append(m)


def unknown(d, allowed, where):
    for k in d:
        if k not in allowed:
            err(f"{where}: kunci tidak dikenal '{k}' (salah ketik?)")


def is_vec(v, n=3):
    return isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) for x in v)


def is_pos(v):
    return is_vec(v) or (isinstance(v, str) and v.startswith("@")) or v == "najwan"


def load_aset():
    aset_dir = os.environ.get("LON_ASET", os.path.join(ROOT, "aset_ml"))
    p = os.path.join(aset_dir, "aset.json")
    cfg = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    anchors = {"mid", "turret_musuh", "bush", "base"} | set(cfg.get("anchors", {}))
    actors = set(cfg.get("actors", {}))
    return cfg, anchors, actors, os.path.exists(p)


def check_shot(s, where, t0, t1, anchors, actors, has_cfg):
    world = s.get("world", "landofdawn")
    allowed = (COVER_KEYS if where == "cover" else SHOT_KEYS) | (LEGACY_SHOT_KEYS if world != "landofdawn" else set())
    unknown(s, allowed, where)
    if world == "landofdawn":
        for k in LEGACY_SHOT_KEYS & set(s):
            err(f"{where}: '{k}' tidak berlaku di world landofdawn")
        at = s.get("at", "mid")
        if at not in anchors:
            err(f"{where}: anchor '{at}' tidak ada (tersedia: {', '.join(sorted(anchors))})")

    def in_range(t, what):
        if not isinstance(t, (int, float)):
            err(f"{where}: {what} harus angka, dapat {t!r}")
        elif not (t0 - 0.01 <= t <= t1 + 0.01):
            warn(f"{where}: {what}={t} di luar shot [{t0}, {t1}]")

    nj = s.get("najwan")
    if nj is not None:
        unknown(nj, NJ_KEYS, where + ".najwan")
        if "pos" in nj and not is_vec(nj["pos"]):
            err(f"{where}.najwan.pos harus [x, y, z]")
        for t, e in nj.get("expr", []):
            in_range(t, "najwan.expr")
            if e not in EXPR:
                err(f"{where}.najwan.expr: ekspresi '{e}' tidak ada ({', '.join(sorted(EXPR))})")
        for a, b in nj.get("talk", []):
            if b < a:
                err(f"{where}.najwan.talk: [{a}, {b}] terbalik")
        if nj.get("mark") not in MARKS:
            err(f"{where}.najwan.mark harus tanya/seru")
        for t, m in nj.get("mark_keys", []):
            in_range(t, "najwan.mark_keys")
            if m not in MARKS:
                err(f"{where}.najwan.mark_keys: '{m}' bukan tanya/seru")
        for k in ("fly_at", "appear_at", "vanish_at", "ring_at"):
            if k in nj:
                in_range(nj[k], "najwan." + k)
        if "slide" in nj:
            sl = nj["slide"]
            if not isinstance(sl, dict) or not {"from", "dist", "dur"} <= set(sl):
                err(f"{where}.najwan.slide harus {{from, dist, dur}}")
        for t, v in nj.get("burn", []):
            if not 0 <= v <= 1:
                err(f"{where}.najwan.burn: nilai {v} harus 0..1")
    elif where != "cover":
        warn(f"{where}: tanpa Najwan")

    cam = s.get("camera")
    if not cam:
        err(f"{where}: camera wajib")
    else:
        unknown(cam, CAM_KEYS, where + ".camera")
        keys = cam.get("keys", [])
        if not keys:
            err(f"{where}.camera.keys kosong")
        for i, k in enumerate(keys):
            unknown(k, CAMKEY_KEYS, f"{where}.camera.keys[{i}]")
            if not is_vec(k.get("pos")) or not is_vec(k.get("target")):
                err(f"{where}.camera.keys[{i}]: pos dan target harus [x, y, z]")
            if not 0 <= k.get("u", 0) <= 1:
                err(f"{where}.camera.keys[{i}].u harus 0..1")
        for sh in cam.get("shake", []):
            in_range(sh.get("t"), "camera.shake.t")

    ids = set()
    for i, a in enumerate(s.get("actors", [])):
        w = f"{where}.actors[{i}]"
        unknown(a, ACTOR_KEYS, w)
        if "id" not in a or "asset" not in a:
            err(f"{w}: id dan asset wajib")
            continue
        if a["id"] in ids:
            err(f"{w}: id '{a['id']}' dobel")
        ids.add(a["id"])
        if has_cfg and a["asset"] not in actors:
            warn(f"{w}: aset '{a['asset']}' belum ada di aset.json, pakai placeholder")
        for k in a.get("keys", []):
            if not (isinstance(k, list) and len(k) == 4):
                err(f"{w}.keys: tiap key harus [t, x, y, z]")
        for sp in a.get("spin", []):
            if len(sp) != 3:
                err(f"{w}.spin: harus [t0, t1, putaran_per_detik]")
        y = a.get("yaw", 0)
        if not (isinstance(y, (int, float)) or y == "move"):
            err(f"{w}.yaw harus angka atau \"move\"")
    for i, b in enumerate(s.get("beam", [])):
        if len(b) != 4 or not is_pos(b[2]) or not is_pos(b[3]):
            err(f"{where}.beam[{i}]: harus [t0, t1, dari, ke]")
        else:
            in_range(b[0], "beam.t0")


def main(path):
    ep = json.load(open(path, encoding="utf-8"))
    folder = os.path.dirname(os.path.abspath(path))
    _, anchors, actors, has_cfg = load_aset()
    if not has_cfg:
        warn("aset_ml/aset.json belum ada: semua aset akan placeholder")
    unknown(ep, EP_KEYS, "episode")
    shots = ep.get("shots", [])
    if not shots:
        err("episode: shots kosong")
    names = set()
    prev_end = 0.0
    for i, s in enumerate(shots):
        nm = s.get("name", f"#{i}")
        where = f"shot {nm}"
        if nm in names:
            err(f"{where}: nama dobel")
        names.add(nm)
        if not {"name", "start", "end"} <= set(s):
            err(f"{where}: name, start, end wajib")
            continue
        if s["end"] <= s["start"]:
            err(f"{where}: end <= start")
        if abs(s["start"] - prev_end) > 0.05:
            (err if i else warn)(f"{where}: mulai {s['start']} tapi shot sebelumnya selesai {prev_end} (celah/tumpang)")
        prev_end = s["end"]
        check_shot(s, where, s["start"], s["end"], anchors, actors, has_cfg)
    if "cover" in ep:
        c = ep["cover"]
        check_shot(c, "cover", c.get("start", 0), c.get("end", 1e9), anchors, actors, has_cfg)
        if not c.get("title"):
            warn("cover: title kosong")
    wp = os.path.join(folder, "words.json")
    if os.path.exists(wp):
        words = json.load(open(wp, encoding="utf-8"))
        if words and abs(words[-1]["e"] - prev_end) > 0.6:
            warn(f"shot terakhir selesai {prev_end} s, narasi selesai {words[-1]['e']} s")
    else:
        warn("words.json belum ada")
    for m in warns:
        print("PERINGATAN:", m)
    for m in errors:
        print("ERROR:", m)
    print(f"{'GAGAL' if errors else 'OK'}: {len(errors)} error, {len(warns)} peringatan")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
