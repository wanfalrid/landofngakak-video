"""Land of Dawn world for Land of Ngakak episodes.

Loads the user's own map and hero/minion models from a local folder (aset_ml/, never
committed; override with env LON_ASET) as described by aset_ml/aset.json. Every model that is
missing is replaced by a low-poly placeholder, so shot plans can be previewed anywhere.

Each shot is placed around one anchor (a landmark in the map: mid lane, enemy turret, bush,
base). Positions in the shot plan are local to that anchor: +X along the lane toward the
enemy, Y away from the camera, Z up. Instead of moving every object, the whole map is moved
so the anchor sits at the origin.
"""
import json, math, os
import bpy
from mathutils import Matrix, Vector
import world as W

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASET_DIR = os.environ.get("LON_ASET", os.path.join(ROOT, "aset_ml"))

# anchors of the placeholder map (also the fallback for a real map without anchors)
DEFAULT_ANCHORS = {
    "mid": {"pos": [0, 0, 0], "yaw": 0},
    "turret_musuh": {"pos": [16, 0, 0], "yaw": 0, "top": 4.2},
    "bush": {"pos": [7, 4.5, 0], "yaw": 0},
    "base": {"pos": [-34, 0, 0], "yaw": 0},
}
# placeholder look per asset id prefix: colour, height, width
PLACEHOLDER = {
    "balmond": ("#7A2E2A", 2.6, 1.1),
    "minion_musuh": ("#B8433F", 0.95, 0.5),
    "minion_kita": ("#3F6FB8", 0.95, 0.5),
}


def load_cfg():
    p = os.path.join(ASET_DIR, "aset.json")
    cfg = json.load(open(p)) if os.path.exists(p) else {}
    anchors = dict(DEFAULT_ANCHORS)
    anchors.update(cfg.get("anchors", {}))
    cfg["anchors"] = anchors
    return cfg


def anchor_matrix(a):
    return Matrix.Translation(Vector(a["pos"])) @ Matrix.Rotation(math.radians(a.get("yaw", 0)), 4, "Z")


def import_file(path):
    """Import FBX / glTF / OBJ / .blend; returns the new objects."""
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".fbx":
        try:
            bpy.ops.import_scene.fbx(filepath=path, use_anim=True)
        except Exception:
            bpy.ops.wm.fbx_import(filepath=path)
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path, link=False) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is not None and o.type != "CAMERA" and o.type != "LIGHT":
                bpy.context.scene.collection.objects.link(o)
    else:
        raise ValueError("format tidak dikenal: " + path)
    return [o for o in bpy.data.objects if o not in before]


def wrap(name, objs, fix):
    """root (placed per frame) -> fix (scale/rotation/offset from aset.json) -> imported objects."""
    root = bpy.data.objects.new(name, None)
    W.link(root)
    inner = bpy.data.objects.new(name + "_fix", None)
    W.link(inner)
    inner.parent = root
    s = fix.get("scale", 1.0)
    inner.scale = (s, s, s)
    inner.rotation_euler = [math.radians(v) for v in fix.get("rot", [0, 0, 0])]
    inner.location = fix.get("offset", [0, 0, 0])
    for o in objs:
        if o.parent is None:
            o.parent = inner
    return root


# ---------------------------------------------------------------- placeholder map
def placeholder_map(anchors):
    objs = []
    rnd = __import__("random").Random(3)
    grass = W.mat("ph_grass", "#5E9E4A")
    lane = W.mat("ph_lane", "#B9A98C")
    edge = W.mat("ph_edge", "#8C7C62")
    bush_m = [W.mat("ph_b1", "#2F6B36"), W.mat("ph_b2", "#3C7F3F")]
    rock = W.mat("ph_rock", "#8A8F96")
    objs.append(W.add_prim("plane", grass, (0, 0, -0.02), (120, 120, 1)))
    objs.append(W.add_prim("plane", lane, (0, 0, 0.0), (60, 2.6, 1)))
    for y in (-2.75, 2.75):
        objs.append(W.add_prim("cube", edge, (0, y, 0.08), (60, 0.18, 0.1)))
    bx, by, _ = anchors["bush"]["pos"]
    for i in range(14):
        a = i * 2.39
        r = 0.4 + 0.25 * i ** 0.5
        objs.append(W.add_prim("ico_sphere", bush_m[i % 2], (bx + r * math.cos(a), by + 0.6 * r * math.sin(a), 0.45),
                               (0.9, 0.8, 0.75), subdivisions=1))
    for _ in range(60):
        x, y = rnd.uniform(-60, 60), rnd.choice([rnd.uniform(5, 30), rnd.uniform(-30, -6)])
        if abs(x - bx) < 4 and abs(y - by) < 3:
            continue
        s = rnd.uniform(0.6, 1.6)
        if rnd.random() < 0.6:
            objs.append(W.add_prim("cylinder", W.mat("ph_trunk", "#6B4A30"), (x, y, 1.0 * s), (0.2 * s, 0.2 * s, 1.0 * s), vertices=6))
            objs.append(W.add_prim("ico_sphere", bush_m[rnd.randrange(2)], (x, y, 2.6 * s), (1.2 * s, 1.2 * s, 1.3 * s), subdivisions=1))
        else:
            objs.append(W.add_prim("ico_sphere", rock, (x, y, 0.2 * s), (0.7 * s, 0.6 * s, 0.45 * s), subdivisions=1))
    # enemy turret
    t = anchors["turret_musuh"]
    tx, ty, tz = t["pos"]
    top = t.get("top", 4.2)
    stone = W.mat("ph_stone", "#6E5A78")
    objs.append(W.add_prim("cylinder", stone, (tx, ty, tz + 0.4), (1.5, 1.5, 0.4), vertices=8))
    objs.append(W.add_prim("cylinder", stone, (tx, ty, tz + 0.4 + (top - 1.2) / 2), (0.9, 0.9, (top - 1.2) / 2), vertices=8))
    objs.append(W.add_prim("ico_sphere", W.mat("ph_crys_r", "#FF5A4A", emit=4.0), (tx, ty, tz + top), (0.55, 0.55, 0.8), subdivisions=1))
    # our base
    b = anchors["base"]
    bx2, by2, bz2 = b["pos"]
    objs.append(W.add_prim("cylinder", W.mat("ph_plat", "#C9C2B0"), (bx2, by2, bz2 + 0.15), (4.5, 4.5, 0.15), vertices=24))
    objs.append(W.add_prim("torus", W.mat("ph_ring_b", "#4FA8FF", emit=3.0), (bx2, by2, bz2 + 0.32), (3.6, 3.6, 3.6),
                           major_radius=1.0, minor_radius=0.04))
    objs.append(W.add_prim("ico_sphere", W.mat("ph_crys_b", "#5FB4FF", emit=3.0), (bx2 + 5.5, by2 + 3, bz2 + 3.2), (0.9, 0.9, 1.6), subdivisions=1))
    return objs


# ---------------------------------------------------------------- actors
def placeholder_actor(asset):
    col, h, w = next((v for k, v in PLACEHOLDER.items() if asset.startswith(k)), ("#888888", 1.8, 0.7))
    m = W.mat("ph_" + asset, col)
    objs = [W.add_prim("cylinder", m, (0, 0, h * 0.35), (w * 0.5, w * 0.4, h * 0.35), vertices=10),
            W.add_prim("ico_sphere", m, (0, 0, h * 0.82), (w * 0.33,) * 3, subdivisions=2)]
    if asset.startswith("balmond"):        # two axes so a spin reads on screen
        steel = W.mat("ph_steel", "#C8CDD2")
        for sgn in (-1, 1):
            objs.append(W.add_prim("cube", steel, (sgn * w * 1.1, 0, h * 0.55), (w * 0.6, 0.06, 0.05)))
            objs.append(W.add_prim("cube", steel, (sgn * w * 1.6, 0, h * 0.55), (0.12, 0.05, 0.3)))
    return objs


def load_actor(cfg, aid, asset):
    spec = cfg.get("actors", {}).get(asset, {})
    path = spec.get("file")
    if path and not os.path.isabs(path):
        path = os.path.join(ASET_DIR, path)
    if path and os.path.exists(path):
        objs = import_file(path)
        real = True
    else:
        if path:
            print("WARN: aset tidak ada, pakai placeholder:", path, flush=True)
        objs = placeholder_actor(asset)
        spec = {}
        real = False
    root = wrap("actor_" + aid, objs, spec)
    arms = [o for o in objs if o.type == "ARMATURE"]
    return dict(root=root, objs=objs, arms=arms, spec=spec, real=real, asset=asset)


def setup_actions(actor, segments, fps):
    """segments: [[t, action_key], ...] -> NLA strips on each armature, looped, so that the
    scene frame (t * fps) plays the right clip. action_key is looked up in aset.json
    "actions" (name of the action in the imported file)."""
    names = actor["spec"].get("actions", {})
    segs = sorted(segments, key=lambda s: s[0])
    for arm in actor["arms"]:
        ad = arm.animation_data or arm.animation_data_create()
        ad.action = None
        track = ad.nla_tracks.new()
        for i, (t0, key) in enumerate(segs):
            act = bpy.data.actions.get(names.get(key, key))
            if act is None:
                print(f"WARN: action '{key}' tidak ditemukan untuk {actor['asset']}", flush=True)
                continue
            t1 = segs[i + 1][0] if i + 1 < len(segs) else t0 + 600
            f0, f1 = act.frame_range
            length = max(1.0, f1 - f0)
            st = track.strips.new(f"{key}_{i}", int(round(t0 * fps)), act)
            if hasattr(st, "action_slot") and getattr(act, "slots", None) and len(act.slots):
                st.action_slot = act.slots[0]
            st.repeat = max(1.0, (t1 - t0) * fps / length)
            st.extrapolation = "HOLD_FORWARD" if i + 1 == len(segs) else "NOTHING"


# ---------------------------------------------------------------- build
def build(shot, fps):
    cfg = load_cfg()
    anchors = cfg["anchors"]
    sky = W.golden_sky()
    W.set_daylight(dict(sky=sky), cfg.get("daylight", 0.3))
    for o in bpy.data.objects:                       # sky dome big enough for a real map
        if o.active_material and o.active_material.name == "sky":
            s = cfg.get("sky_radius", 400)
            o.scale = (s, s, s)

    mp = cfg.get("map", {})
    path = mp.get("file")
    if path and not os.path.isabs(path):
        path = os.path.join(ASET_DIR, path)
    if path and os.path.exists(path):
        objs = import_file(path)
        for o in objs:                               # lights/cameras from a ripped map fight ours
            if o.type in ("CAMERA", "LIGHT"):
                o.hide_render = True
    else:
        print("INFO: map placeholder (aset_ml/aset.json atau file map belum ada)", flush=True)
        objs = placeholder_map(anchors)
        mp = {}
    map_root = wrap("MAP", objs, mp)

    an = anchors[shot.get("at", "mid")]
    frame = anchor_matrix(an)
    map_root.matrix_world = frame.inverted()
    inv = frame.inverted()

    def local(name, part=None):
        a = anchors[name]
        p = Vector(a["pos"])
        if part == "top":
            p.z += a.get("top", 4.0)
        return list(inv @ p)

    # Najwan (2D planes), marks, sparkles, burn tint, respawn ring
    chars = {}
    for n in ["netral", "bicara", "senang", "kaget", "terbang", "sedih"]:
        o = W.image_plane("najwan_" + n, f"{W.CHAR}/najwan_{n}.png", 1.75)
        o.hide_render = n != "netral"
        add_tint(o)
        chars[n] = o
    marks = {}
    for n in ["tanya", "seru"]:
        o = W.image_plane("mark_" + n, f"{W.CHAR}/mark_{n}.png", 0.42)
        o.hide_render = n != "tanya"
        marks[n] = o
    spark_m = W.emit_mat("spark", "#9FE3FF", 6)
    nsparks = []
    for k in range(16):
        sp = W.add_prim("ico_sphere", spark_m, (0, 0, -50), (0.07, 0.07, 0.07), subdivisions=1)
        sp["seed"] = k
        nsparks.append(sp)
    ring = W.add_prim("torus", W.emit_mat("respawn", "#5FC8FF", 8), (0, 0, -50), (1, 1, 1),
                      major_radius=1.0, minor_radius=0.05)
    smoke_m = W.mat("smoke", "#3A3A3A")
    smoke = [W.add_prim("ico_sphere", smoke_m, (0, 0, -50), (0.15,) * 3, subdivisions=1) for _ in range(6)]
    beam = W.add_prim("cylinder", W.emit_mat("beam", "#FF6A3D", 12), (0, 0, -50), (0.07, 0.07, 0.5), vertices=10)
    hit = W.add_prim("ico_sphere", W.emit_mat("hit", "#FFC46B", 10), (0, 0, -50), (0.3,) * 3, subdivisions=2)

    actors = {}
    for a in shot.get("actors", []):
        for c in range(a.get("copies", 1)):
            aid = f"{a['id']}{c}" if a.get("copies", 1) > 1 else a["id"]
            act = load_actor(cfg, aid, a["asset"])
            act["cfg"], act["copy"] = a, c
            if a.get("act"):
                setup_actions(act, a["act"], fps)
            actors[aid] = act

    bpy.ops.object.camera_add()
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.data.clip_end = 2000
    bpy.context.scene.frame_end = 100000
    return dict(cam=cam, chars=chars, marks=marks, props=[], debris=[], trees=[], sky=sky,
                nsparks=nsparks, ring=ring, smoke=smoke, beam=beam, hit=hit, actors=actors,
                local=local, map_root=map_root)


def add_tint(o):
    """Multiply node between the texture and the shader: tint (1,1,1) = normal, dark = burnt."""
    nt = o.active_material.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    b = nt.nodes["Principled BSDF"]
    mix = nt.nodes.new("ShaderNodeMix")
    mix.name = "tint"
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs[7].default_value = (1, 1, 1, 1)       # B colour
    nt.links.new(tex.outputs["Color"], mix.inputs[6])  # A colour
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nt.links.new(mix.outputs[2], b.inputs["Emission Color"])


# ---------------------------------------------------------------- per frame
def P(env, v):
    """A position: [x, y, z] local to the shot, or "@anchor" / "@anchor:top"."""
    if isinstance(v, str) and v.startswith("@"):
        name, _, part = v[1:].partition(":")
        return Vector(env["local"](name, part or None))
    return Vector(v)


def _keys_pos(keys, t):
    keys = sorted(keys, key=lambda k: k[0])
    if t <= keys[0][0]:
        return Vector(keys[0][1:4]), Vector((0, 0, 0))
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            a, b = Vector(k0[1:4]), Vector(k1[1:4])
            return a.lerp(b, u), (b - a)
    return Vector(keys[-1][1:4]), Vector((0, 0, 0))


def apply(env, shot, t, fps, najwan_pos):
    sc = bpy.context.scene
    sc.frame_set(int(round(t * fps)))
    for aid, act in env["actors"].items():
        a = act["cfg"]
        root = act["root"]
        t0, t1 = a.get("show", [-1e9, 1e9])
        vis = t0 <= t <= t1
        for o in [root] + act["objs"]:
            o.hide_render = not vis
        if not vis:
            continue
        pos, vel = _keys_pos(a.get("keys", [[0, 0, 0, 0]]), t)
        gx, gy = a.get("gap", [0.9, 0.6])            # copies stand side by side, centred
        c = act["copy"]
        k = c - (a.get("copies", 1) - 1) / 2
        pos += Vector((gx * k, gy * k, 0))
        yaw = a.get("yaw", 0)
        if yaw == "move":
            yaw = math.degrees(math.atan2(vel.x, -vel.y)) if vel.length > 1e-4 else a.get("yaw_rest", 0)
        yaw = math.radians(yaw + act["spec"].get("fwd_yaw", 0))
        spin = 0.0
        for s0, s1, rps in a.get("spin", []):
            if t >= s0:
                spin += 2 * math.pi * rps * (min(t, s1) - s0)
        bob = 0.0
        if not act["real"] and vel.length > 1e-4:          # placeholder: hop while moving
            bob = 0.06 * abs(math.sin(t * 9 + c))
        root.location = pos + Vector((0, 0, bob))
        root.rotation_euler = (0, 0, yaw + spin)
        sc_ = a.get("scale", 1.0)
        root.scale = (sc_, sc_, sc_)

    # turret beam: [[t0, t1, from, to]], to may be "najwan"
    beam, hit = env["beam"], env["hit"]
    beam.hide_render = hit.hide_render = True
    for b0, b1, src, dst in shot.get("beam", []):
        if b0 <= t <= b1:
            p0 = P(env, src)
            p1 = (najwan_pos + Vector((0, -0.05, 0.9))) if dst == "najwan" else P(env, dst)
            d = p1 - p0
            k = min(1.0, (t - b0) / 0.12)
            end = p0 + d * k
            beam.hide_render = False
            beam.location = (p0 + end) / 2
            beam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            beam.scale = (0.07 + 0.03 * math.sin(t * 60), 0.07 + 0.03 * math.sin(t * 60), (d.length * k) / 2)
            hit.hide_render = k < 1.0
            hit.location = p1
            hit.scale = (0.25 + 0.12 * math.sin(t * 50),) * 3


def apply_najwan_fx(env, nj, t, pos):
    """burn tint + smoke, respawn ring."""
    burn = 0.0
    if nj.get("burn"):
        pairs = sorted(nj["burn"])
        burn = pairs[0][1] if t <= pairs[0][0] else pairs[-1][1]
        for (a, va), (b, vb) in zip(pairs, pairs[1:]):
            if a <= t <= b:
                burn = va + (vb - va) * (t - a) / max(1e-6, b - a)
    c = 1.0 - 0.78 * burn
    for o in env["chars"].values():
        o.active_material.node_tree.nodes["tint"].inputs[7].default_value = (c, c * 0.93, c * 0.88, 1)
    for i, s in enumerate(env["smoke"]):
        if burn > 0.05:
            k = ((t * 0.9 + i / 6) % 1.0)
            s.hide_render = False
            s.location = pos + Vector((0.25 * math.sin(i * 2.1), -0.1, 1.4 + 1.4 * k))
            s.scale = (0.12 + 0.3 * k,) * 3
        else:
            s.hide_render = True
    ring = env["ring"]
    ra = nj.get("ring_at")
    if ra is not None and 0 <= t - ra < 1.0:
        k = (t - ra) / 1.0
        ring.hide_render = False
        ring.location = pos + Vector((0, 0, 0.05 + 0.4 * k))
        r = 0.3 + 1.4 * W.ease(k)
        ring.scale = (r, r, max(0.05, 1 - k))
    else:
        ring.hide_render = True
