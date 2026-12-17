"""Render an episode from its shot plan (episode.json). No per-episode code needed.

usage:
  python3 render_shots.py episode.json --sheet preview.jpg      # stills per shot -> one labelled sheet (fast)
  python3 render_shots.py episode.json --shot s2_medium          # full render of one shot
  python3 render_shots.py episode.json --all                     # full render of every shot, in order
  python3 render_shots.py episode.json --shot s6 --frames 0 20   # a frame range

Format: references/episode-format.md. Default world "landofdawn" comes from lod.py (map + heroes
from aset_ml/); the low-poly worlds in world.py (BUILDERS) still work.
Frames go to <frames_dir>/<shot>/0000.png ... (frames_dir from the JSON, default work/frames).
"""
import argparse, json, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import world as W  # noqa: E402
import lod  # noqa: E402

HEAD_Z = 1.74


def lerp(a, b, u):
    return [x + (y - x) * u for x, y in zip(a, b)]


def cam_keys(keys, u):
    keys = sorted(keys, key=lambda k: k["u"])
    if u <= keys[0]["u"]:
        return keys[0]["pos"], keys[0]["target"]
    for k0, k1 in zip(keys, keys[1:]):
        if u <= k1["u"]:
            v = (u - k0["u"]) / max(1e-6, k1["u"] - k0["u"])
            return lerp(k0["pos"], k1["pos"], v), lerp(k0["target"], k1["target"], v)
    return keys[-1]["pos"], keys[-1]["target"]


def shake_amp(shakes, t):
    amp = 0.0
    for s in shakes:
        d = t - s["t"]
        if 0 <= d < s.get("dur", 0.5):
            amp = max(amp, s["amp"] * max(s.get("floor", 0.0), 1 - d / s.get("decay", s.get("dur", 0.5))))
    return amp


def interp(pairs, t):
    """Linear interpolation over [[t, value], ...] (absolute seconds), clamped at the ends."""
    pairs = sorted(pairs, key=lambda p: p[0])
    if t <= pairs[0][0]:
        return pairs[0][1]
    for (t0, v0), (t1, v1) in zip(pairs, pairs[1:]):
        if t <= t1:
            k = (t - t0) / max(1e-6, t1 - t0)
            return v0 + (v1 - v0) * k
    return pairs[-1][1]


def step_value(pairs, t, default):
    v = default
    for tt, val in sorted(pairs, key=lambda p: p[0]):
        if t >= tt:
            v = val
    return v


class Episode:
    def __init__(self, path):
        self.cfg = json.load(open(path))
        base = os.path.dirname(os.path.abspath(path))
        self.fps = self.cfg.get("fps", 24)
        fd = self.cfg.get("frames_dir", "work/frames")
        self.frames_dir = fd if os.path.isabs(fd) else os.path.join(base, fd)
        if os.environ.get("LON_FRAMES"):          # frames on another disk: <LON_FRAMES>/<episode folder>
            self.frames_dir = os.path.join(os.environ["LON_FRAMES"], os.path.basename(os.path.abspath(base)))
        self.shots = {s["name"]: s for s in self.cfg["shots"]}
        self.order = [s["name"] for s in self.cfg["shots"]]

    def nframes(self, shot):
        s = self.shots[shot]
        return int(round((s["end"] - s["start"]) * self.fps))


GPU = {"on": False, "res": None}
RESUME = {"on": False}


def enable_gpu(sc):
    """Cycles on an NVIDIA card (OptiX, else CUDA). Falls back to CPU with a warning."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == kind]
            if devs:
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = "GPU"
                sc.cycles.denoising_use_gpu = True
                print("GPU:", kind, [d.name for d in devs], flush=True)
                return
        except Exception:
            continue
    print("WARN: no GPU found, rendering on CPU", flush=True)


def build(ep, shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    c = ep.cfg
    res = GPU["res"] or tuple(c.get("res", [540, 960]))
    W.common_render(sc, fps=ep.fps, res=tuple(res), samples=c.get("samples", 10))
    if GPU["on"]:
        enable_gpu(sc)
    sh = ep.shots[shot]
    env = lod.build(sh, ep.fps) if sh.get("world", "landofdawn") == "landofdawn" else W.BUILDERS[sh["world"]]()
    for o in env.get("props", []) + env.get("debris", []):
        o["home"] = list(o.location)
    return env


WALK_X = (-13.0, 13.0)


def apply_crowd(ep, env, s, t):
    """Townspeople in the market: walk / idle / wave / talk; men react ("men_react"), women
    dissolve into sparkles at "vanish_at" (shot key or episode key)."""
    cr = s.get("crowd", {})
    if cr is False:
        cr = {"show": False}
    layout = {} if cr.get("show") is False else dict(W.MARKET_CROWD)
    layout.update(cr.get("people", {}))
    only = cr.get("only")
    reacts = {"m": cr.get("men_react", []), "f": cr.get("women_react", [])}
    va = cr.get("vanish_at", ep.cfg.get("vanish_at"))
    vg = cr.get("vanish_gender", ep.cfg.get("vanish_gender", "f"))
    for idx, (pid, d) in enumerate(env["crowd"].items()):
        for o in d["planes"].values():
            o.hide_render = True
        for sp in d["sparks"]:
            sp.hide_render = True
        if pid not in layout or (only and pid not in only):
            continue
        x0, y, mode, dr, speed = layout[pid]
        react = reacts[d["gender"]]
        react_t = min([a for a, _ in react], default=None)
        rp = step_value(react, t, None)
        tt = min(t, react_t) if (rp and react_t is not None) else t
        x, bob, pose = x0, 0.0, "idle"
        if mode == "walk":
            lo, hi = WALK_X
            x = (x0 + dr * speed * tt - lo) % (hi - lo) + lo
            pose = "walkA" if int(tt * 4) % 2 == 0 else "walkB"
            bob = 0.03 * abs(math.sin(tt * 4 * math.pi))
        elif mode == "talk":
            pose = "wave" if (t * 0.9 + idx * 0.37) % 2.0 < 0.7 else "idle"
        elif mode == "wave":
            pose = "wave" if (t * 1.4 + idx * 0.2) % 2.0 < 1.3 else "idle"
        if rp:
            pose = rp
            bob = 0.0
        alpha, em = 1.0, 0.35
        ap = cr.get("appear_at")
        kk = None
        if va is not None and d["gender"] == vg and t >= va:
            k = (t - va) / 0.9
            em = 0.35 + 4.0 * min(1.0, k / 0.3)
            alpha = 1.0 - W.ease(max(0.0, (k - 0.25) / 0.75))
            kk = t - va
        if ap is not None and d["gender"] == vg and t >= ap:   # come back, sparkles reversed
            k = (t - ap) / 0.9
            alpha, em, kk = W.ease(min(1.0, k)), 0.35 + 4.0 * max(0.0, 1.0 - k), t - ap
        if kk is not None:
            if kk < 1.7:
                h = d["height"]
                for sp in d["sparks"]:
                    j = sp["seed"]
                    ang = j * 2.4 + kk * 3.0
                    r = 0.2 + 0.4 * kk
                    sp.hide_render = False
                    sp.location = (x + r * math.cos(ang), y - 0.05 + 0.3 * r * math.sin(ang),
                                   h * (0.1 + 0.065 * j) + 1.1 * kk)
                    sc_ = max(0.0, 1.0 - kk / 1.7) * (0.7 + 0.6 * ((j * 7) % 5) / 4)
                    sp.scale = (0.07 * sc_,) * 3
        o = d["planes"].get(pose, d["planes"]["idle"])
        if alpha <= 0.01:
            continue
        o.hide_render = False
        o.location = (x, y, bob)
        o.scale = (1 if dr >= 0 else -1, 1, 1)
        nt = o.active_material.node_tree
        nt.nodes["fade"].inputs[1].default_value = alpha
        nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = em


def apply_state(ep, env, shot, t):
    s = ep.shots[shot]
    u = (t - s["start"]) / max(1e-6, s["end"] - s["start"])
    fps = ep.fps
    nj = s.get("najwan", {})
    chaos = s.get("chaos")
    fly_at = nj.get("fly_at")
    najwan_x = 0.0

    # ---- globe
    if s.get("world", "landofdawn") == "globe":
        g = s.get("globe", {})
        if "stop_at" in g:
            ang = g.get("angle0", 0.0) + g.get("spin", 0.9) * min(t, g["stop_at"])
        else:
            a0, a1 = g.get("angle", [0.0, 0.0])
            ang = a0 + (a1 - a0) * u
        env["globe"].rotation_euler = (0, 0, ang)
        if g.get("arc"):
            if isinstance(g["arc"], list):          # [[t, degrees], ...]
                deg = interp(g["arc"], t)
            else:                                    # true: grow to 62 degrees in the first 60 % of the shot
                deg = 62 * W.ease(min(1, u * 1.6))
            grow = deg / 62.0
            env["cu"].bevel_factor_end = max(0.001, deg / W.ARC_SPAN)
            R, lat = env["R"], env["lat"]
            a = math.radians(8) + math.radians(deg)
            z = R * math.sin(lat) * 0.98
            p1 = Vector((R * math.sin(a), -R * math.cos(a), z))
            p2 = Vector((R * math.sin(a + 0.02), -R * math.cos(a + 0.02), z))
            env["head"].hide_render = grow < 0.02
            env["head"].location = p1
            env["head"].rotation_euler = (p2 - p1).to_track_quat("Z", "Y").to_euler()
        else:
            env["cu"].bevel_factor_end = 0.0
            env["head"].hide_render = True

    # ---- worlds with sky/sun: time of day
    if "daylight" in s and "sky" in env:
        W.set_daylight(env, interp(s["daylight"], t), env.get("win"), env.get("lamp"))

    # ---- sea level (beach)
    if "water" in s and "water" in env:
        lvl = interp(s["water"], t)
        env["water"].location.z = lvl + 0.04 * math.sin(t * 2.1)
        env["foam"].location.z = lvl + 0.07
        env["foam"].location.y = 3.05 - max(0.0, (lvl + 0.12)) / 0.12

    # ---- worlds with Najwan: chaos (everything not tied down flies east = +X, or floats)
    if "chars" in env:
        at = chaos["at"] if chaos else None
        dt = (t - at) if at is not None else -1
        floating = bool(chaos) and chaos.get("mode") == "float"
        for i, p in enumerate(env["props"]):
            home = Vector(p["home"])
            if floating:
                d = max(0.0, dt - 0.08 * i)
                p.location = home + Vector((0.15 * math.sin(d * 1.3 + i), 0, 2.2 * W.ease(d / 3.0) + 0.15 * math.sin(d * 2 + i)))
                p.rotation_euler = (0.6 * d * (1 + i % 2), 0.4 * d, 0.3 * d * (i % 3))
                continue
            d = max(0.0, dt - 0.05 * i) if (chaos and chaos.get("props", True)) else 0.0
            p.location = home + Vector((5 * d + 2.5 * d * d, 0.4 * d * math.sin(i), max(0, 1.6 * d - 1.0 * d * d) + (0.02 * i if d else 0)))
            p.rotation_euler = (2.5 * d * (1 + i % 3), 4 * d, 1.5 * d) if d else p.rotation_euler
        for i, dbr in enumerate(env["debris"]):
            home = Vector(dbr["home"])
            d = max(0.0, dt - 0.02 * i) if (chaos and chaos.get("debris", True)) else 0.0
            dbr.hide_render = d <= 0
            if floating:
                dbr.location = home + Vector((0.3 * math.sin(d + i), 0, 1.8 * W.ease(d / 3.0) + 0.3 * math.sin(d * 1.7 + i)))
            else:
                dbr.location = home + Vector((9 * d + 2 * d * d, 0, 0.6 * math.sin(d * 7 + i)))
            dbr.rotation_euler = (d * 9 + i, d * 7, d * 5)
        for i, tr in enumerate(env["trees"]):
            lean = (0.22 * W.ease(dt / 0.4) + 0.05 * math.sin(t * 9 + i)) if (chaos and not floating and chaos.get("trees", True) and dt >= 0) else 0.0
            tr.rotation_euler = (0, lean, 0)

        # ---- najwan
        chars = env["chars"]
        if not nj.get("show", True):
            for o in chars.values():
                o.hide_render = True
            W.set_mark(env, None, (0, 0, 0))
        else:
            px, py, pz = nj.get("pos", [0, 0.3, 0])
            expr = step_value(nj.get("expr", []), t, "netral")
            for a, b in nj.get("talk", []):
                if a <= t <= b and expr in ("netral", "senang", "bicara"):
                    expr = "bicara" if int((t - a) * fps / 3) % 2 == 0 else "netral"
            mark = step_value(nj.get("mark_keys", []), t, nj.get("mark", "tanya"))
            bob = 0.05 * math.sin(t * 5.5)
            mz = HEAD_Z + bob + sum(0.08 for a, b in nj.get("mark_hop", []) if a <= t <= b)
            mdx = nj.get("mark_dx", 0.0)
            slide = 0.0
            if "slide" in nj and t >= nj["slide"]["from"]:
                sl = nj["slide"]
                slide = sl["dist"] * W.ease((t - sl["from"]) / sl.get("dur", 2.0))
            if chaos and dt >= 0 and not floating and not (fly_at and t >= fly_at):
                expr = "kaget"
                mark = "seru"
                pop = min(1.0, dt / 0.15)
                pos = (px + slide, py, pz)
                for o in chars.values():
                    o.location, o.rotation_euler = pos, (0, 0, 0)
                W.show_char(chars, expr)
                W.set_mark(env, mark, (px + slide + mdx, py - 0.02, HEAD_Z + 0.05 + 0.04 * math.sin(t * 20)), 0.6 + 0.6 * pop)
                najwan_x = slide
            elif fly_at and t >= fly_at:
                d = t - fly_at
                x = px + slide + 0.35 + 9 * d + 10 * d * d
                for o in chars.values():
                    o.location = (x, py, pz + max(0, 2.2 * d - 1.4 * d * d))
                    o.rotation_euler = (0, 2.5 * d, 0)
                W.show_char(chars, "terbang")
                W.set_mark(env, "seru", (x + 0.6 + 2 * d, py - 0.02, HEAD_Z + 0.3 + 0.8 * d), 1.2, 4 * d)
                najwan_x = x - px
            else:
                dz, roll = 0.0, 0.0
                if nj.get("hover"):
                    dz += nj["hover"] * (0.5 + 0.5 * math.sin(t * 4.0))
                for t0, t1, h in nj.get("hop", []):
                    if t0 <= t <= t1:
                        k = (t - t0) / (t1 - t0)
                        dz += 4 * h * k * (1 - k)
                if "float" in nj and t >= nj["float"]["from"]:
                    fl = nj["float"]
                    k = (t - fl["from"]) / fl.get("dur", 2.5)
                    dz += fl["height"] * W.ease(k) + 0.06 * math.sin(t * 3)
                    roll = 0.12 * math.sin(t * 1.7) * min(1.0, k)
                for o in chars.values():
                    o.location, o.rotation_euler = (px + slide, py, pz + dz), (0, roll, 0)
                W.show_char(chars, expr)
                W.set_mark(env, mark, (px + slide + mdx, py - 0.02, mz + dz) if mark else (0, 0, 0))

    # ---- najwan vanish / reappear with sparkles; his "?" keeps floating where he was
    if "chars" in env and nj.get("show", True) and ("vanish_at" in nj or "appear_at" in nj):
        va_n, ap_n = nj.get("vanish_at"), nj.get("appear_at")
        alpha, em, kk = 1.0, 0.35, None
        if va_n is not None and t >= va_n and (ap_n is None or t < ap_n):
            k = (t - va_n) / 0.9
            em = 0.35 + 4.0 * min(1.0, k / 0.3)
            alpha = 1.0 - W.ease(max(0.0, (k - 0.25) / 0.75))
            kk = t - va_n
        if ap_n is not None:
            if t >= ap_n:
                k = (t - ap_n) / 0.9
                alpha, em, kk = W.ease(min(1.0, k)), 0.35 + 4.0 * max(0.0, 1.0 - k), t - ap_n
            elif va_n is None:
                alpha = 0.0
        for o in env["chars"].values():
            nt = o.active_material.node_tree
            nt.nodes["fade"].inputs[1].default_value = alpha
            nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = em
            if alpha <= 0.01:
                o.hide_render = True
        px, py, pz = nj.get("pos", [0, 0.3, 0])
        for sp in env.get("nsparks", []):
            sp.hide_render = True
        if kk is not None and kk < 1.7:
            for sp in env.get("nsparks", []):
                j = sp["seed"]
                ang = j * 2.4 + kk * 3.0
                r = 0.2 + 0.4 * kk
                sp.hide_render = False
                sp.location = (px + r * math.cos(ang), py - 0.05 + 0.3 * r * math.sin(ang), 1.75 * (0.1 + 0.06 * j) + 1.1 * kk)
                sp.scale = (0.07 * max(0.0, 1.0 - kk / 1.7) * (0.7 + 0.6 * ((j * 7) % 5) / 4),) * 3
        if alpha <= 0.01:
            m = step_value(nj.get("mark_keys", []), t, nj.get("mark", "tanya"))
            if m:
                W.set_mark(env, m, (px + 0.3 * math.sin(t * 1.3), py - 0.02, HEAD_Z - 0.15 + 0.12 * math.sin(t * 2.1)))

    # ---- market extras: crowd, birds, empty stroller
    if "crowd" in env:
        apply_crowd(ep, env, s, t)
    for i, b in enumerate(env.get("birds", [])):
        hx, hy, hz = b["home"]
        b.location = (((hx + 2.2 * t + 30) % 60) - 30, hy, hz + 0.3 * math.sin(t * 1.3 + i))
        for w_ in b.children:
            w_.rotation_euler = (0, w_["side"] * (0.25 + 0.45 * math.sin(t * 14 + i)), 0)
    if "goods" in env:
        empty = s.get("empty_stalls", 0)
        frac = interp(empty, t) if isinstance(empty, list) else (1.0 if empty is True else float(empty or 0))
        n = len(env["goods"])
        for i, g in enumerate(env["goods"]):
            g.hide_render = (i * 7919 % n) < int(n * frac)
    vh = s.get("vehicles")
    for root, parts in env.get("vehicles", []):
        for p_ in parts:
            p_.hide_render = not vh
        if vh:  # true = default spots in front of the stalls, or {"truk": [x, y], "bus": [x, y]}
            pos = (vh if isinstance(vh, dict) else {}).get(root.name.split(".")[0],
                                                           {"truk": [2.2, 1.0], "bus": [-3.8, -0.5]}[root.name.split(".")[0]])
            root.location = (pos[0], pos[1], 0)
    if "blackout" in s and env.get("win"):
        lvl = interp(s["blackout"], t)
        for m_, base in ((env["win"], 3.0), (env.get("lamp"), 5.0)):
            if m_:
                inp = m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
                inp.default_value = (inp.default_value if "daylight" in s else base) * lvl
    if "stroller" in env:
        on = bool(s.get("stroller"))
        env["stroller"].hide_render = not on
        for c_ in env["stroller"].children:
            c_.hide_render = not on

    # ---- Land of Dawn: actors (heroes, minions), turret beam, burn/respawn effects
    if "actors" in env:
        npos = env["chars"]["netral"].location.copy()
        lod.apply(env, s, t, fps, npos)
        lod.apply_najwan_fx(env, nj, t, npos)

    # ---- camera
    cam = env["cam"]
    cc = s["camera"]
    v = W.ease(u) if cc.get("ease", "smooth") == "smooth" else u
    pos, target = cam_keys(cc["keys"], v)
    pos, target = Vector(pos), Vector(target)
    fol = cc.get("follow")
    if fol and t > fol["after"]:
        off = fol["dx"] * W.ease((t - fol["after"]) / fol.get("dur", 1.2))
        pos.x += off
        target.x += off
    cam.location = pos + W.shake(t, shake_amp(cc.get("shake", []), t), cc.get("shake_seed", 1))
    W.look_at(cam, target)
    cam.data.lens = cc.get("lens", 35)
    f = cc.get("fstop")
    cam.data.dof.use_dof = bool(f)
    if f:
        cam.data.dof.aperture_fstop = f
        cam.data.dof.focus_distance = cc.get("focus_dist") or (cam.location - Vector(cc.get("focus", list(target)))).length


def render_range(ep, shot, f0, f1, outdir=None, samples=None, res=None):
    env = build(ep, shot)
    sc = bpy.context.scene
    if samples:
        sc.cycles.samples = samples
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    outdir = outdir or os.path.join(ep.frames_dir, shot)
    os.makedirs(outdir, exist_ok=True)
    n = ep.nframes(shot)
    s = ep.shots[shot]
    for f in range(max(0, f0), min(f1, n - 1) + 1):
        out = os.path.join(outdir, f"{f:04d}.png")
        if RESUME["on"] and os.path.exists(out) and os.path.getsize(out) > 4096:
            continue                                # --resume: keep frames already rendered
        apply_state(ep, env, shot, s["start"] + f / ep.fps)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("DONE", shot, f, flush=True)


def sheet(ep, out, per_shot=3):
    tmp = os.path.join(os.path.dirname(os.path.abspath(out)), "_sheet")
    os.makedirs(tmp, exist_ok=True)
    tiles = []
    for shot in ep.order:
        n = ep.nframes(shot)
        picks = sorted({0, n // 2, n - 1} if per_shot == 3 else {int(i * (n - 1) / (per_shot - 1)) for i in range(per_shot)})
        env = build(ep, shot)
        sc = bpy.context.scene
        sc.cycles.samples = 6
        sc.render.resolution_x, sc.render.resolution_y = 270, 480
        s = ep.shots[shot]
        for f in picks:
            apply_state(ep, env, shot, s["start"] + f / ep.fps)
            p = os.path.join(tmp, f"{shot}_{f:04d}.png")
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            tiles.append((p, f"{shot} f{f} t={s['start'] + f / ep.fps:.2f}s"))
    # label + grid with ffmpeg (rows = shots)
    labelled = []
    # explicit font: ffmpeg on Windows has no fontconfig default and crashes in drawtext
    font = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts", "Poppins-Bold.ttf")
    font = font.replace("\\", "/").replace(":", "\\:")
    for i, (p, label) in enumerate(tiles):
        q = os.path.join(tmp, f"lab_{i:03d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf",
                        f"drawbox=y=0:w=iw:h=26:color=black@0.6:t=fill,drawtext=fontfile='{font}':text='{label}':x=6:y=6:fontsize=14:fontcolor=white", q], check=True)
        labelled.append(q)
    cols = per_shot
    rows = math.ceil(len(labelled) / cols)
    layout = "|".join(f"{(i % cols) * 270}_{(i // cols) * 480}" for i in range(len(labelled)))
    inputs = sum((["-i", q] for q in labelled), [])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                    f"xstack=inputs={len(labelled)}:layout={layout}:fill=black", "-frames:v", "1", out], check=True)
    print("SHEET", out, f"{rows} rows x {cols}")


def encode(ep, out):
    """All shots, in order, as one near-lossless MP4 (small enough to upload or commit)."""
    lst = os.path.join(ep.frames_dir, "_list.txt")
    with open(lst, "w") as f:
        for shot in ep.order:
            for k in range(ep.nframes(shot)):
                p = os.path.join(ep.frames_dir, shot, f"{k:04d}.png")
                if os.path.exists(p):
                    f.write(f"file '{os.path.abspath(p)}'\nduration {1 / ep.fps:.6f}\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-r", str(ep.fps),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
    print("VIDEO", out, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--sheet")
    ap.add_argument("--shot")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--frames", nargs=2, type=int)
    ap.add_argument("--gpu", action="store_true", help="render with the GPU (laptop with NVIDIA/AMD/Apple)")
    ap.add_argument("--res", nargs=2, type=int, help="override resolution, e.g. 1080 1920 on a GPU")
    ap.add_argument("--resume", action="store_true", help="skip frames that already exist (> 4 KB)")
    ap.add_argument("--video", help="after --all, encode every shot in order into one MP4 to hand over")
    ap.add_argument("--cover", help="render the episode's \"cover\" still (1080x1920) to this PNG")
    a = ap.parse_args(argv)
    ep = Episode(a.episode)
    GPU["on"], GPU["res"] = a.gpu, a.res
    RESUME["on"] = a.resume
    if a.cover:
        cv = dict(ep.cfg["cover"], name="cover")
        cv.setdefault("start", cv.get("t", 0.0))
        cv.setdefault("end", cv["start"] + 2.0)
        ep.shots["cover"] = cv
        GPU["res"] = a.res or (1080, 1920)
        f = int(round((cv.get("t", cv["start"]) - cv["start"]) * ep.fps))
        tmp = os.path.join(os.path.dirname(os.path.abspath(a.cover)), "_cover_tmp")
        render_range(ep, "cover", f, f, outdir=tmp, samples=cv.get("samples", 48))
        os.replace(os.path.join(tmp, f"{f:04d}.png"), a.cover)
        os.rmdir(tmp)
        print("COVER", a.cover, flush=True)
    elif a.sheet:
        sheet(ep, a.sheet)
    elif a.all:
        for shot in ep.order:
            render_range(ep, shot, 0, 10 ** 6)
        if a.video:
            encode(ep, a.video)
    elif a.shot:
        f0, f1 = a.frames if a.frames else (0, 10 ** 6)
        render_range(ep, a.shot, f0, f1)
    else:
        ap.error("pick --sheet, --shot or --all")


main()
