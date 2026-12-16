"""World library for Najwan Penasaran episodes: materials, character planes and ready-made
environments (village at golden hour, globe in space). Used by render_shots.py.
Add new environments as build_<name>() returning a dict; register them in BUILDERS."""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler

CHAR = os.environ.get("CHAR_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "char"))
WARGA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "warga")

# global timeline (seconds)


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


def mat(name, color, emit=0.0, rough=0.85, ecolor=None):
    m = bpy.data.materials.new(name)
    nt = m.node_tree if m.node_tree else None
    if nt is None:
        m.use_nodes = True
        nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = srgb(ecolor or color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = srgb(color)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def add_prim(kind, mat_, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, f"primitive_{kind}_add")(location=loc, rotation=rot, **kw)
    o = bpy.context.object
    o.scale = scale
    if mat_:
        o.data.materials.append(mat_)
    return o


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def image_plane(name, png, height):
    img = bpy.data.images.load(png)
    w_px, h_px = img.size
    w = height * w_px / h_px
    me = bpy.data.meshes.new(name)
    verts = [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, height), (-w / 2, 0, height)]
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = bpy.data.objects.new(name, me)
    link(o)
    m = bpy.data.materials.new(name + "_m")
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    fade = nt.nodes.new("ShaderNodeMath")          # alpha x fade, so a plane can dissolve
    fade.name = "fade"
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 1.0
    nt.links.new(t.outputs["Alpha"], fade.inputs[0])
    nt.links.new(fade.outputs[0], b.inputs["Alpha"])
    b.inputs["Emission Strength"].default_value = 0.35
    b.inputs["Roughness"].default_value = 1.0
    me.materials.append(m)
    return o


def common_render(scene, fps=24, res=(540, 960), samples=10, device="CPU"):
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = res
    r.fps = fps
    r.use_persistent_data = True
    c = scene.cycles
    c.device = device
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.08
    c.use_denoising = True
    c.max_bounces = 3
    c.diffuse_bounces = 2
    c.glossy_bounces = 1
    c.transparent_max_bounces = 8
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    r.image_settings.file_format = "PNG"



# ---------------------------------------------------------------- SKY + SUN (shared)
# palettes: (horizon, low, mid, top, ambient, sun colour, sun energy)
SKY = {
    "noon":   ("#CFE8FF", "#A9D2F5", "#7FB3EA", "#3D78C9", "#B9C9D9", "#FFF4E0", 4.5),
    "golden": ("#FFB070", "#F2836B", "#B5678A", "#3A3F78", "#C9957F", "#FFB37A", 4.2),
    "night":  ("#2A3358", "#1E2647", "#141A36", "#070A18", "#3A4670", "#9DB4FF", 0.25),
}


def golden_sky():
    """World light, emissive sky dome (invisible to lighting rays), sun disc and sun lamp.
    Returns handles for set_daylight()."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W")
    sc.world = w
    if not w.node_tree:
        w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = srgb("#C9957F")
    bg.inputs[1].default_value = 0.7
    dome = add_prim("uv_sphere", None, (0, 0, 0), (150, 150, 150), segments=32, ring_count=16)
    m = bpy.data.materials.new("sky")
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.49
    cr.elements[1].position = 0.80
    cr.elements.new(0.56)
    cr.elements.new(0.65)
    em.inputs[1].default_value = 1.0
    dome.data.materials.append(m)
    for attr in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
        setattr(dome, attr, False)
    disc_m = emit_mat("sundisc", "#FFE2A8", 6)
    disc = add_prim("uv_sphere", disc_m, (-55, 110, 9), (4.5, 4.5, 4.5))
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.angle = math.radians(3)
    sky = dict(bg=bg, ramp=cr, sun=sun, disc=disc, disc_em=disc_m.node_tree.nodes["Emission"])
    set_daylight(dict(sky=sky), 0.42)
    # keep the pilot look: key light from the left front, disc behind the houses
    sun.rotation_euler = (Vector((0, 0, 0)) - Vector((-60, -45, 20))).to_track_quat("-Z", "Y").to_euler()
    disc.location = (-55, 110, 9)
    return sky


def _mix(a, b, u):
    ca, cb = srgb(a), srgb(b)
    return tuple(x + (y - x) * u for x, y in zip(ca, cb))


def set_daylight(env, phase, win=None, lamp=None):
    """phase 0 = sunrise (east, +X), 0.25 = noon, 0.42 = golden hour (pilot look), 0.5 = sunset (west),
    0.75 = midnight. Moves the sun disc across the sky and blends sky, ambient and sun colours.
    win/lamp: materials whose emission grows at night."""
    sky = env["sky"]
    p = phase % 1.0
    # weights for the three palettes
    if p <= 0.25:
        pal = [("golden", "noon", p / 0.25)]
    elif p <= 0.42:
        pal = [("noon", "golden", (p - 0.25) / 0.17)]
    elif p <= 0.58:
        pal = [("golden", "night", (p - 0.42) / 0.16)]
    elif p <= 0.92:
        pal = [("night", "night", 0.0)]
    else:
        pal = [("night", "golden", (p - 0.92) / 0.08)]
    a, b, u = pal[0]
    A, B = SKY[a], SKY[b]
    order = sorted(sky["ramp"].elements, key=lambda e: e.position)
    for el, i in zip(order, range(4)):
        el.color = _mix(A[i], B[i], u)
    sky["bg"].inputs[0].default_value = _mix(A[4], B[4], u)
    sky["bg"].inputs[1].default_value = 0.7
    sun = sky["sun"]
    sun.data.color = _mix(A[5], B[5], u)[:3]
    sun.data.energy = A[6] + (B[6] - A[6]) * u
    # sun path: rises in the east (+X), sets in the west (-X), behind the scene (+Y)
    ang = p * 2 * math.pi
    pos = Vector((48 * math.cos(ang), 110, 62 * math.sin(ang) + 4))
    sky["disc"].location = pos
    sky["disc"].hide_render = pos.z < -6
    light_from = Vector((90 * math.cos(ang), -40, max(4.0, 75 * math.sin(ang)))) if pos.z > -6 else Vector((30, -40, 60))
    sun.rotation_euler = (Vector((0, 0, 0)) - light_from).to_track_quat("-Z", "Y").to_euler()
    night = max(0.0, min(1.0, (p - 0.47) / 0.1)) if p < 0.92 else max(0.0, 1 - (p - 0.92) / 0.08)
    for m_, base in ((win, 3.0), (lamp, 5.0)):
        if m_:
            m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = base * (0.6 + 1.6 * night)


# ---------------------------------------------------------------- VILLAGE
def build_village():
    random.seed(7)
    sky = golden_sky()

    # ground (low poly)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=120)
    g = bpy.context.object
    for v in g.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        v.co.z = random.uniform(-0.12, 0.12) * min(1, d / 6) + (0.0 if d < 25 else (d - 25) * 0.05 * random.uniform(0.4, 1.2))
    g.data.materials.append(mat("grass", "#86A955"))
    # road along X
    add_prim("plane", mat("road", "#C9A26B"), (0, 0.2, 0.03), (60, 1.5, 1))

    wall = [mat("w1", "#EBD9B4"), mat("w2", "#D9895A"), mat("w3", "#A7C3CF"), mat("w4", "#E7B9A0")]
    roof = [mat("r1", "#8E3B2E"), mat("r2", "#5E4636"), mat("r3", "#A4523A")]
    win = mat("win", "#FFC870", emit=3.0)
    door = mat("door", "#5A3A26")
    for i, x in enumerate([-15, -8.5, -2.5, 4, 10.5, 17]):
        y = 6.5 + random.uniform(-0.6, 0.8)
        sx, sy, sz = random.uniform(1.9, 2.6), random.uniform(1.6, 2.0), random.uniform(1.4, 1.9)
        add_prim("cube", wall[i % 4], (x, y, sz), (sx, sy, sz))
        rf = add_prim("cone", roof[i % 3], (x, y, 2 * sz + 0.9), (sx * 1.5, sy * 1.5, 1.0), rot=(0, 0, math.radians(45)), vertices=4, depth=1.8)
        add_prim("cube", door, (x, y - sy - 0.01, 0.75), (0.42, 0.04, 0.75))
        for wx in (-sx * 0.55, sx * 0.55):
            add_prim("cube", win, (x + wx, y - sy - 0.02, sz * 1.15), (0.33, 0.04, 0.3))
    # back row houses
    for x in [-20, -11, -1, 8, 20]:
        y = 16 + random.uniform(-1, 1)
        s = random.uniform(1.8, 2.5)
        add_prim("cube", wall[random.randrange(4)], (x, y, s), (s, s * 0.8, s))
        add_prim("cone", roof[random.randrange(3)], (x, y, 2 * s + 0.8), (s * 1.5, s * 1.2, 0.9), rot=(0, 0, math.radians(45)), vertices=4, depth=1.6)

    # trees
    trunk = mat("trunk", "#6B4A30")
    leaf = [mat("l1", "#4F8A3C"), mat("l2", "#6FA347"), mat("l3", "#3E7337")]
    trees = []
    for _ in range(34):
        x = random.uniform(-30, 30)
        y = random.choice([random.uniform(3.2, 4.6), random.uniform(9.5, 13), random.uniform(18, 30)])
        if abs(x) < 1.6 and y < 5:
            continue
        s = random.uniform(0.8, 1.4)
        root = bpy.data.objects.new("tree", None)
        link(root)
        root.location = (x, y, 0)
        t1 = add_prim("cylinder", trunk, (0, 0, 0.8 * s), (0.16 * s, 0.16 * s, 0.8 * s), vertices=6)
        if random.random() < 0.5:
            t2 = add_prim("ico_sphere", random.choice(leaf), (0, 0, 2.0 * s), (1.0 * s, 1.0 * s, 1.1 * s), subdivisions=1)
        else:
            t2 = add_prim("cone", random.choice(leaf), (0, 0, 2.3 * s), (0.95 * s, 0.95 * s, 1.0), vertices=7, depth=2.6 * s)
        t1.parent = root
        t2.parent = root
        trees.append(root)

    # mountains
    mnt = [mat("m1", "#7C7FA6"), mat("m2", "#9A8DAE"), mat("m3", "#6A6F98")]
    for i in range(9):
        x = -80 + i * 20 + random.uniform(-5, 5)
        y = random.uniform(65, 90)
        s = random.uniform(12, 22)
        add_prim("ico_sphere", random.choice(mnt), (x, y, -s * 0.2), (s, s * 0.7, s * random.uniform(0.55, 0.9)), subdivisions=1)

    # fence
    fence = mat("fence", "#A87A4E")
    for i in range(14):
        add_prim("cube", fence, (-14 + i * 2.2, 3.4, 0.45), (0.07, 0.07, 0.45))
    add_prim("cube", fence, (0.3, 3.4, 0.65), (15.5, 0.05, 0.06))

    # props that fly later
    barrel_m = mat("barrel", "#9C6A3C")
    band_m = mat("band", "#3B2B22")
    crate_m = mat("crate", "#C08A55")
    props = []
    for (x, y) in [(-2.6, 1.2), (-1.9, 1.7), (2.2, 1.0), (3.0, 1.6)]:
        b = add_prim("cylinder", barrel_m, (x, y, 0.45), (0.33, 0.33, 0.45), vertices=12)
        for z in (-0.6, 0.6):
            band = add_prim("cylinder", band_m, (0, 0, z), (1.03, 1.03, 0.06), vertices=12)
            band.parent = b
            band.matrix_parent_inverse = Matrix.Identity(4)
        props.append(b)
    for (x, y) in [(-3.4, 0.8), (1.5, 1.9), (3.9, 0.7), (-1.2, 2.0)]:
        props.append(add_prim("cube", crate_m, (x, y, 0.3), (0.3, 0.3, 0.3), rot=(0, 0, random.uniform(0, 1))))
    # lamp post
    add_prim("cylinder", band_m, (-4.6, 1.3, 1.6), (0.06, 0.06, 1.6), vertices=8)
    lamp_m = mat("lamp", "#FFD18A", emit=5)
    add_prim("ico_sphere", lamp_m, (-4.6, 1.3, 3.25), (0.22, 0.22, 0.22), subdivisions=2)

    # leaves / debris
    leaf_small = mat("leafs", "#79B04A")
    debris = []
    for i in range(40):
        d = add_prim("plane", leaf_small if i % 3 else crate_m, (random.uniform(-10, 4), random.uniform(-1.5, 4), random.uniform(0.1, 3)), (0.08, 0.12, 1),
                     rot=(random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
        d.hide_render = True
        debris.append(d)

    # character planes
    chars = {}
    for n in ["netral", "bicara", "senang", "kaget", "terbang"]:
        o = image_plane("najwan_" + n, f"{CHAR}/najwan_{n}.png", 1.75)
        o.location = (0, 0.3, 0)
        o.hide_render = n != "netral"
        chars[n] = o
    marks = {}
    for n in ["tanya", "seru"]:
        o = image_plane("mark_" + n, f"{CHAR}/mark_{n}.png", 0.42)
        o.hide_render = n != "tanya"
        marks[n] = o

    bpy.ops.object.camera_add()
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    return dict(cam=cam, chars=chars, marks=marks, props=props, debris=debris, trees=trees, sky=sky,
                win=win, lamp=lamp_m)


# ---------------------------------------------------------------- BEACH
def _palm(x, y, s, trunk_m, leaf_m):
    root = bpy.data.objects.new("palm", None)
    link(root)
    root.location = (x, y, 0)
    lean = random.uniform(-0.25, 0.25)
    top = Vector((0, 0, 0))
    for k in range(6):
        seg = add_prim("cylinder", trunk_m, (lean * k * 0.35 * s, 0, (0.45 + 0.9 * k) * s), (0.14 * s * (1 - k * 0.07), 0.14 * s * (1 - k * 0.07), 0.47 * s), vertices=6)
        seg.parent = root
        top = Vector((lean * k * 0.35 * s, 0, (0.9 + 0.9 * k) * s))
    for j in range(7):
        a = j * 2 * math.pi / 7 + random.uniform(-0.2, 0.2)
        leaf = add_prim("cone", leaf_m, top + Vector((math.cos(a) * 1.0 * s, math.sin(a) * 1.0 * s, -0.25 * s)),
                        (0.35 * s, 1.3 * s, 0.08 * s), rot=(0.35, 0, a - math.pi / 2), vertices=4, depth=1.0)
        leaf.parent = root
    return root


def build_beach():
    """Low-poly beach at golden hour: flat sand that slopes into a sea at y>2, palms, huts, rocks,
    islands. env['water'] is the sea (move its z to flood the beach). Same characters and camera as
    the village."""
    random.seed(11)
    sky = golden_sky()
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=40, size=1)
    sand = bpy.context.object
    sand.scale = (120, 60, 1)
    bpy.ops.object.transform_apply(scale=True)
    for v in sand.data.vertices:
        y = v.co.y
        v.co.z = (0.0 if y < 2 else -(y - 2) * 0.12) + random.uniform(-0.04, 0.04)
    sand.data.materials.append(mat("sand", "#E6C48C"))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=70, y_subdivisions=70, size=1)
    water = bpy.context.object
    water.scale = (260, 260, 1)
    bpy.ops.object.transform_apply(scale=True)
    for v in water.data.vertices:
        v.co.z = random.uniform(-0.06, 0.06)
    water.location = (0, 0, -0.12)
    water.data.materials.append(mat("sea", "#2E8DB5", emit=0.15, rough=0.12, ecolor="#5FB7D6"))
    foam = add_prim("plane", mat("foam", "#F4F1E6", emit=0.4), (0, 3.05, -0.05), (60, 0.25, 1))
    trunk = mat("palmtrunk", "#8A6440")
    leaf = mat("palmleaf", "#4E9A3E")
    trees = []
    for (x, y, sc) in [(-3.3, 1.7, 1.1), (3.6, 2.0, 1.25), (-6.8, 0.6, 1.3), (7.2, 0.9, 1.2), (-11, 1.2, 1.4), (11.5, 0.5, 1.2)]:
        trees.append(_palm(x, y, sc, trunk, leaf))
    wall = mat("hutwall", "#D9B383")
    roofm = mat("hutroof", "#9C5B33")
    win = mat("win", "#FFC870", emit=3.0)
    for (x, y) in [(-11.5, -4.0), (11.5, -4.5)]:
        add_prim("cube", wall, (x, y, 1.0), (1.6, 1.4, 1.0))
        add_prim("cone", roofm, (x, y, 2.6), (2.5, 2.2, 0.8), rot=(0, 0, math.radians(45)), vertices=4, depth=1.4)
        add_prim("cube", win, (x + 0.6, y - 1.41, 1.1), (0.3, 0.03, 0.28))
    rockm = mat("rock", "#7D7468")
    for _ in range(9):
        x, y = random.uniform(-12, 12), random.uniform(1.5, 3.5)
        if abs(x) < 2:
            continue
        add_prim("ico_sphere", rockm, (x, y, 0.05), (random.uniform(0.3, 0.7),) * 2 + (random.uniform(0.2, 0.45),), subdivisions=1)
    islm = [mat("isl1", "#5E7B6A"), mat("isl2", "#71849A")]
    for i in range(6):
        x = -70 + i * 28 + random.uniform(-6, 6)
        sc_ = random.uniform(6, 14)
        add_prim("ico_sphere", random.choice(islm), (x, random.uniform(60, 90), -sc_ * 0.35), (sc_, sc_ * 0.8, sc_ * 0.6), subdivisions=1)
    # props that float or get washed away
    barrel_m = mat("barrel", "#9C6A3C")
    crate_m = mat("crate", "#C08A55")
    props = []
    for (x, y) in [(-2.6, 1.0), (2.4, 1.3), (3.3, 0.6), (-3.5, 0.4)]:
        props.append(add_prim("cylinder", barrel_m, (x, y, 0.45), (0.33, 0.33, 0.45), vertices=12))
    for (x, y) in [(-1.6, 1.8), (1.6, 2.0), (4.4, 1.6)]:
        props.append(add_prim("cube", crate_m, (x, y, 0.3), (0.3, 0.3, 0.3), rot=(0, 0, random.uniform(0, 1))))
    boat = add_prim("cylinder", mat("boat", "#C6463A"), (-5.0, 2.4, 0.25), (0.5, 1.6, 0.3), rot=(math.pi / 2, 0, 0.3), vertices=10)
    props.append(boat)
    debris = []
    for i in range(30):
        d = add_prim("plane", leaf if i % 2 else crate_m, (random.uniform(-8, 4), random.uniform(-1, 3), random.uniform(0.2, 2.5)),
                     (0.1, 0.14, 1), rot=(random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
        d.hide_render = True
        debris.append(d)
    chars = {}
    for n in ["netral", "bicara", "senang", "kaget", "terbang"]:
        o = image_plane("najwan_" + n, f"{CHAR}/najwan_{n}.png", 1.75)
        o.location = (0, 0.3, 0)
        o.hide_render = n != "netral"
        chars[n] = o
    marks = {}
    for n in ["tanya", "seru"]:
        o = image_plane("mark_" + n, f"{CHAR}/mark_{n}.png", 0.42)
        o.hide_render = n != "tanya"
        marks[n] = o
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    return dict(cam=cam, chars=chars, marks=marks, props=props, debris=debris, trees=trees, sky=sky,
                win=win, lamp=None, water=water, foam=foam)


# ---------------------------------------------------------------- GLOBE
ARC_SPAN = 172  # degrees the orange arc can grow to

def build_globe():
    random.seed(3)
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W")
    sc.world = w
    if not w.node_tree:
        w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = srgb("#03040A")
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0

    # stars in one mesh
    bm = bmesh.new()
    for _ in range(500):
        v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() * 60
        if v.y < -10:
            v.y = -v.y
        r = random.uniform(0.04, 0.13)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(v))
    me = bpy.data.meshes.new("stars")
    bm.to_mesh(me)
    stars = bpy.data.objects.new("stars", me)
    link(stars)
    me.materials.append(emit_mat("star", "#FFFFFF", 6))

    tilt = bpy.data.objects.new("tilt", None)
    link(tilt)
    tilt.rotation_euler = (0, math.radians(-23.4), 0)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=2)
    globe = bpy.context.object
    globe.parent = tilt
    m = bpy.data.materials.new("globe")
    if not m.node_tree:
        m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.1
    noise.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = srgb("#2F80C6")
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = srgb("#EADDB2")
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    nt.links.new(ramp.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.12
    b.inputs["Roughness"].default_value = 0.6
    globe.data.materials.append(m)

    # atmosphere rim
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=2.13)
    atm = bpy.context.object
    am = bpy.data.materials.new("atm")
    if not am.node_tree:
        am.use_nodes = True
    nt = am.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = 0.35
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.45
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = srgb("#6FB8FF")
    em.inputs[1].default_value = 3.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(lw.outputs["Facing"], rp.inputs[0])
    nt.links.new(rp.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    atm.data.materials.append(am)
    atm.visible_shadow = False

    # marker (Indonesia-ish, near equator) as child of globe
    lat, lon = math.radians(-6), math.radians(0)
    p = Vector((math.cos(lat) * math.sin(lon), -math.cos(lat) * math.cos(lon), math.sin(lat))) * 2.02
    marker = add_prim("uv_sphere", emit_mat("pin", "#FF8A2A", 4), p, (0.09, 0.09, 0.09))
    marker.parent = globe
    ring = add_prim("torus", emit_mat("ring", "#FFB15C", 3), p, (1, 1, 1), major_radius=0.22, minor_radius=0.018)
    ring.rotation_euler = p.to_track_quat("Z", "Y").to_euler()
    ring.parent = globe

    # orange arc arrow along equator (in tilt space), grows over time
    cu = bpy.data.curves.new("arc", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.035
    cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    N = 100
    sp.points.add(N - 1)
    R = 2.28
    for i in range(N):
        a = math.radians(8) + math.radians(ARC_SPAN) * i / (N - 1)
        sp.points[i].co = (R * math.sin(a), -R * math.cos(a), R * math.sin(lat) * 0.98, 1)
    arc = bpy.data.objects.new("arc", cu)
    link(arc)
    arc.parent = tilt
    cu.materials.append(emit_mat("arcm", "#FF7A1A", 2.2))
    head = add_prim("cone", emit_mat("headm", "#FF7A1A", 2.2), (0, 0, 0), (0.12, 0.12, 0.12), vertices=12, depth=2)
    head.parent = tilt

    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy = 3.2
    sun.data.color = srgb("#FFF1DD")[:3]
    sun.rotation_euler = (Vector((0, 0, 0)) - Vector((-6, -5, 3))).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add()
    cam = bpy.context.object
    sc.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.data.lens = 50
    return dict(cam=cam, globe=globe, arc=arc, cu=cu, head=head, R=R, lat=lat)


# ---------------------------------------------------------------- helpers
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def shake(t, amp, seed=0):
    return Vector((math.sin(t * 61 + seed) * amp + math.sin(t * 37 + 2 * seed) * amp * 0.6,
                   0,
                   math.sin(t * 53 + 3 * seed) * amp + math.cos(t * 29 + seed) * amp * 0.5))


def show_char(chars, name):
    for n, o in chars.items():
        o.hide_render = n != name


def set_mark(V, name, pos, scale=1.0, rot=0.0):
    for n, o in V["marks"].items():
        o.hide_render = n != name
    if name:
        o = V["marks"][name]
        o.location = pos
        o.scale = (scale, scale, scale)
        o.rotation_euler = (0, rot, 0)



# ---------------------------------------------------------------- MARKET (busy village market)
def _tri(name, m_, pts):
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], [(0, 1, 2)])
    o = bpy.data.objects.new(name, me)
    me.materials.append(m_)
    return link(o)


def _text(body, m_, loc, size, rot=(math.radians(90), 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object
    o.data.body = body
    o.data.size = size
    o.data.align_x = "CENTER"
    o.data.align_y = "CENTER"
    o.data.extrude = 0.01
    o.data.materials.append(m_)
    return o


def _stall(x, y, w, ca, cb, goods, post_m, table_m):
    for dx in (-w / 2, w / 2):
        for dy in (-0.45, 0.45):
            add_prim("cylinder", post_m, (x + dx, y + dy, 1.1), (0.05, 0.05, 1.1), vertices=6)
    add_prim("cube", table_m, (x, y - 0.1, 0.85), (w / 2, 0.42, 0.05))
    add_prim("cube", table_m, (x, y - 0.5, 0.45), (w / 2, 0.03, 0.4))
    n = 6
    for i in range(n):
        add_prim("cube", ca if i % 2 == 0 else cb, (x - w / 2 + (i + 0.5) * w / n, y - 0.05, 2.28),
                 (w / n / 2, 0.72, 0.035), rot=(math.radians(-14), 0, 0))
    # valance (scalloped front edge)
    for i in range(n):
        add_prim("cone", ca if i % 2 else cb, (x - w / 2 + (i + 0.5) * w / n, y - 0.75, 2.02),
                 (w / n / 2, 0.02, 0.16), rot=(math.radians(180), 0, 0), vertices=3, depth=1)
    out = []
    for i in range(int(w * 5)):
        gx = x - w / 2 + 0.12 + i * (w - 0.24) / max(1, int(w * 5) - 1)
        for row, gy in enumerate((y - 0.3, y + 0.05)):
            out.append(add_prim("ico_sphere", goods[(i + row) % len(goods)], (gx, gy, 0.98 + 0.03 * row),
                                (0.085, 0.085, 0.085), subdivisions=1))
    return out


def _motor(x, y, body_m, dark_m, flip=1):
    root = bpy.data.objects.new("motor", None)
    link(root)
    root.location = (x, y, 0)
    root.scale = (flip, 1, 1)
    parts = [add_prim("cube", body_m, (0, 0, 0.55), (0.55, 0.14, 0.16)),
             add_prim("cube", dark_m, (-0.15, 0, 0.78), (0.32, 0.15, 0.06)),
             add_prim("cylinder", dark_m, (0.5, 0, 0.85), (0.03, 0.03, 0.3), rot=(0, math.radians(-20), 0), vertices=6),
             add_prim("cube", dark_m, (0.58, 0, 1.12), (0.04, 0.3, 0.03))]
    for wx in (-0.55, 0.62):
        parts.append(add_prim("torus", dark_m, (wx, 0, 0.3), (1, 1, 1), rot=(math.radians(90), 0, 0),
                              major_radius=0.27, minor_radius=0.07, major_segments=16, minor_segments=6))
    for p_ in parts:
        p_.parent = root
    return root


def build_market():
    """Busy village market at golden hour: striped stalls, bunting, motorbikes, a Puskesmas and a
    school, birds, and a crowd of townspeople (assets/warga) driven by the shot's "crowd" key."""
    import json
    random.seed(11)
    sky = golden_sky()
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=140)
    g = bpy.context.object
    for v in g.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        v.co.z = random.uniform(-0.1, 0.1) * min(1, d / 8) + (0.0 if d < 28 else (d - 28) * 0.05 * random.uniform(0.4, 1.2))
    g.data.materials.append(mat("grass", "#86A955"))
    add_prim("plane", mat("road", "#C9A26B"), (0, 0.6, 0.03), (60, 2.4, 1))
    add_prim("plane", mat("plaza", "#D8B47E"), (0, 4.6, 0.02), (16, 2.2, 1))

    post_m, table_m = mat("post", "#6B4A30"), mat("table", "#B07A48")
    stripes = [("#E05A47", "#F7EBD8"), ("#2E86AB", "#F7EBD8"), ("#F2A541", "#FFFFFF"), ("#3E9C6B", "#F7EBD8"), ("#9C6ADE", "#FFFFFF")]
    fruit = [mat(n, c) for n, c in (("jeruk", "#F28C28"), ("apel", "#C8312E"), ("sayur", "#5FA83B"),
                                     ("pisang", "#F2D14B"), ("terong", "#6B3A8E"))]
    goods = []
    for i, x in enumerate([-7.4, -3.7, 0.0, 3.7, 7.4]):
        a, b = stripes[i % len(stripes)]
        goods += _stall(x, 4.4 + (0.3 if i % 2 else 0), 3.1, mat(f"ca{i}", a), mat(f"cb{i}", b),
               random.sample(fruit, 3), post_m, table_m)

    # buildings behind the stalls
    wall = [mat("w1", "#EBD9B4"), mat("w2", "#D9895A"), mat("w3", "#A7C3CF"), mat("w4", "#E7B9A0")]
    roof = [mat("r1", "#8E3B2E"), mat("r2", "#5E4636"), mat("r3", "#A4523A")]
    win = mat("win", "#FFC870", emit=3.0)
    door = mat("door", "#5A3A26")
    ink = mat("ink", "#1B1715")
    for i, x in enumerate([-4.5, 0.5, 5.5]):
        y, sx, sy, sz = 10.5, 2.1, 1.7, 1.6 + 0.2 * i
        add_prim("cube", wall[i % 4], (x, y, sz), (sx, sy, sz))
        add_prim("cone", roof[i % 3], (x, y, 2 * sz + 0.9), (sx * 1.5, sy * 1.5, 1.0), rot=(0, 0, math.radians(45)), vertices=4, depth=1.8)
        for wx in (-sx * 0.55, sx * 0.55):
            add_prim("cube", win, (x + wx, y - sy - 0.02, sz * 1.15), (0.33, 0.04, 0.3))
    # Puskesmas (left): white, teal trim, sign and plus mark
    white, teal = mat("pusk", "#F4F1EA"), mat("teal", "#1E7480")
    add_prim("cube", white, (-12.6, 9.5, 1.8), (3.2, 2.0, 1.8))
    add_prim("cube", teal, (-12.6, 9.5, 3.72), (3.35, 2.15, 0.14))
    add_prim("cube", door, (-12.6, 7.48, 1.0), (0.7, 0.04, 1.0))
    for wx in (-2.2, 2.2):
        add_prim("cube", win, (-12.6 + wx, 7.47, 2.1), (0.55, 0.04, 0.5))
    add_prim("cube", white, (-12.6, 7.3, 4.45), (2.3, 0.08, 0.45))
    _text("PUSKESMAS", teal, (-12.6, 7.2, 4.45), 0.62)
    for sc_ in ((0.45, 0.06, 0.14), (0.14, 0.06, 0.45)):
        add_prim("cube", teal, (-12.6, 7.42, 2.95), sc_)
    # school (right): cream, red roof, sign, flag pole with red-white flag
    cream = mat("school", "#F2E3B8")
    add_prim("cube", cream, (12.6, 9.5, 1.7), (3.4, 2.0, 1.7))
    add_prim("cone", roof[0], (12.6, 9.5, 4.1), (5.0, 3.0, 1.0), rot=(0, 0, math.radians(45)), vertices=4, depth=1.6)
    for wx in (-2.3, -0.8, 0.8, 2.3):
        add_prim("cube", win, (12.6 + wx, 7.47, 1.6), (0.5, 0.04, 0.42))
    add_prim("cube", mat("sign", "#FFFFFF"), (12.6, 7.3, 2.95), (2.0, 0.06, 0.3))
    _text("SEKOLAH", ink, (12.6, 7.2, 2.95), 0.5)
    pole = mat("pole", "#CFCFCF")
    add_prim("cylinder", pole, (8.7, 7.2, 2.6), (0.05, 0.05, 2.6), vertices=8)
    add_prim("cube", mat("merah", "#D62828"), (9.25, 7.2, 4.85), (0.5, 0.02, 0.17))
    add_prim("cube", mat("putih", "#FFFFFF"), (9.25, 7.2, 4.51), (0.5, 0.02, 0.17))

    # bunting across the plaza
    flag_m = [mat(f"bunt{i}", c) for i, c in enumerate(("#E05A47", "#FFD23F", "#2E86AB", "#3E9C6B", "#F7EBD8", "#9C6ADE"))]
    rope = mat("rope", "#5A4636")
    for y, z0, x0, x1 in ((2.9, 3.6, -9.6, 9.6), (6.6, 4.6, -9.0, 9.0)):
        n = int((x1 - x0) / 0.55)
        for i in range(n):
            u = i / (n - 1)
            x = x0 + (x1 - x0) * u
            z = z0 - 0.6 * (1 - (2 * u - 1) ** 2)
            _tri("flag", flag_m[i % len(flag_m)], [(x - 0.2, y, z), (x + 0.2, y, z), (x, y, z - 0.42)])
        for xp in (x0, x1):
            add_prim("cylinder", post_m, (xp, y, z0 / 2), (0.06, 0.06, z0 / 2), vertices=6)
        add_prim("cube", rope, (0, y, z0 - 0.3), ((x1 - x0) / 2, 0.01, 0.01))

    _motor(-6.8, 2.5, mat("motor1", "#C8312E"), mat("motor_d", "#22252B"))
    _motor(7.4, 2.3, mat("motor2", "#2E86AB"), bpy.data.materials["motor_d"], flip=-1)

    # trees and far hills
    trunk, leaf = mat("trunk", "#6B4A30"), [mat("l1", "#4F8A3C"), mat("l2", "#6FA347"), mat("l3", "#3E7337")]
    trees = []
    for _ in range(26):
        x = random.choice([random.uniform(-30, -14), random.uniform(14, 30), random.uniform(-25, 25)])
        y = random.uniform(13, 30) if abs(x) < 14 else random.uniform(3, 26)
        s = random.uniform(0.9, 1.5)
        root = bpy.data.objects.new("tree", None)
        link(root)
        root.location = (x, y, 0)
        a_ = add_prim("cylinder", trunk, (0, 0, 0.8 * s), (0.16 * s, 0.16 * s, 0.8 * s), vertices=6)
        b_ = add_prim("ico_sphere", random.choice(leaf), (0, 0, 2.0 * s), (1.0 * s, 1.0 * s, 1.1 * s), subdivisions=1)
        a_.parent = b_.parent = root
        trees.append(root)
    mnt = [mat("m1", "#7C7FA6"), mat("m2", "#9A8DAE"), mat("m3", "#6A6F98")]
    for i in range(9):
        s = random.uniform(12, 22)
        add_prim("ico_sphere", random.choice(mnt), (-80 + i * 20 + random.uniform(-5, 5), random.uniform(65, 90), -s * 0.2),
                 (s, s * 0.7, s * random.uniform(0.55, 0.9)), subdivisions=1)
    cloud = mat("cloud", "#FFF1E6", emit=0.6)
    for i in range(7):
        cx, cz = random.uniform(-40, 40), random.uniform(16, 26)
        for k in range(3):
            add_prim("ico_sphere", cloud, (cx + k * 2.2, 70, cz + random.uniform(-0.6, 0.6)), (2.4, 1.2, 1.3), subdivisions=1)

    # foreground clutter so wide shots have no empty ground: baskets, sacks, crates, a food cart
    basket = mat("basket", "#A0703F")
    sack = mat("sack", "#D9C29A")
    random.seed(23)
    for i in range(16):
        x = random.uniform(-7.5, 7.5)
        y = random.uniform(-4.6, -2.6)
        k = random.random()
        if k < 0.45:
            add_prim("cylinder", basket, (x, y, 0.17), (0.32, 0.32, 0.17), vertices=10)
            for j in range(5):
                add_prim("ico_sphere", random.choice(fruit), (x + random.uniform(-0.2, 0.2), y + random.uniform(-0.2, 0.2), 0.38),
                         (0.09, 0.09, 0.09), subdivisions=1)
        elif k < 0.75:
            add_prim("ico_sphere", sack, (x, y, 0.28), (0.3, 0.26, 0.34), subdivisions=2)
        else:
            add_prim("cube", table_m, (x, y, 0.22), (0.3, 0.3, 0.22), rot=(0, 0, random.uniform(0, 1)))
    cart = mat("cart", "#E8C547")
    add_prim("cube", cart, (-4.8, -1.7, 0.75), (0.7, 0.4, 0.35))
    for wx in (-0.45, 0.45):
        add_prim("cylinder", ink, (-4.8 + wx, -2.12, 0.28), (0.26, 0.26, 0.04), rot=(math.radians(90), 0, 0), vertices=12)
    add_prim("cylinder", post_m, (-4.8, -1.7, 1.6), (0.03, 0.03, 0.55), vertices=6)
    add_prim("cone", mat("payung", "#E05A47"), (-4.8, -1.7, 2.2), (1.0, 1.0, 0.25), vertices=10, depth=1)
    for x, y in ((5.2, -2.0), (6.3, -2.6)):
        add_prim("cylinder", mat("pot", "#B5562E"), (x, y, 0.2), (0.22, 0.22, 0.2), vertices=8)
        add_prim("ico_sphere", leaf[1], (x, y, 0.6), (0.36, 0.36, 0.4), subdivisions=1)

    # lamp posts
    lamp_m = mat("lamp", "#FFD18A", emit=5)
    for x in (-3.8, 3.8):
        add_prim("cylinder", ink, (x, 2.0, 1.6), (0.06, 0.06, 1.6), vertices=8)
        add_prim("ico_sphere", lamp_m, (x, 2.0, 3.25), (0.22, 0.22, 0.22), subdivisions=2)

    # birds (V shapes) that cross the sky
    bird_m = mat("bird", "#2A2433")
    birds = []
    for i in range(7):
        root = bpy.data.objects.new("bird", None)
        link(root)
        root["home"] = (random.uniform(-30, 30), random.uniform(18, 30), random.uniform(7, 11))
        for side in (-1, 1):
            w_ = add_prim("plane", bird_m, (side * 0.22, 0, 0), (0.22, 0.06, 1))
            w_.parent = root
            w_["side"] = side
        birds.append(root)

    # empty baby stroller (hidden unless a shot sets "stroller")
    st_m, st_d, st_h = mat("stroller", "#F07FAE"), mat("stroller_d", "#3A3A3A"), mat("stroller_h", "#C2457A")
    sroot = bpy.data.objects.new("stroller", None)
    link(sroot)
    sroot.location = (1.7, 0.5, 0)
    parts = [add_prim("cube", st_m, (0, 0, 0.62), (0.38, 0.24, 0.18)),
             add_prim("uv_sphere", st_h, (-0.22, 0, 0.8), (0.24, 0.25, 0.26), segments=12, ring_count=6),
             add_prim("cylinder", st_d, (0.5, 0, 0.85), (0.025, 0.025, 0.32), rot=(0, math.radians(30), 0), vertices=6)]
    for wx in (-0.3, 0.3):
        for wy in (-0.22, 0.22):
            parts.append(add_prim("cylinder", st_d, (wx, wy, 0.11), (0.1, 0.1, 0.025), rot=(math.radians(90), 0, 0), vertices=10))
    for p_ in parts:
        p_.parent = sroot
    sroot.hide_render = True
    for p_ in parts:
        p_.hide_render = True

    # crowd: one plane per pose per person, plus sparkles for the vanish effect
    man = json.load(open(os.path.join(WARGA, "manifest.json")))
    spark_m = emit_mat("spark", "#FFF3B0", 8)
    crowd = {}
    for pid, info in [(k, v) for k, v in man.items()] + [(k + "#2", v) for k, v in man.items()]:
        base = pid.split("#")[0]
        planes = {}
        for pose in info["poses"]:
            o = image_plane(f"{pid}_{pose}", os.path.join(WARGA, f"{base}_{pose}.png"), info["height"] * 1.07)
            o.hide_render = True
            planes[pose] = o
        sparks = []
        if True:  # every person can vanish (vanish_gender picks who)
            for k in range(14):
                sp = add_prim("ico_sphere", spark_m, (0, 0, -50), (0.07, 0.07, 0.07), subdivisions=1)
                sp["seed"] = k
                sparks.append(sp)
        crowd[pid] = dict(planes=planes, gender=info["gender"], height=info["height"], sparks=sparks)

    # stopped truck and bus on the road (shown when a shot sets "vehicles")
    vehicles = []
    for kind, x, y, col in (("truk", 6.2, -0.7, "#2E86AB"), ("bus", -7.6, -0.9, "#F2A541")):
        root = bpy.data.objects.new(kind, None)
        link(root)
        root.location = (x, y, 0)
        body, glass = mat(kind + "_b", col), mat(kind + "_g", "#BFE3F2", emit=0.4)
        parts = []
        if kind == "truk":
            parts += [add_prim("cube", body, (-0.9, 0, 0.95), (0.55, 0.62, 0.55)),
                      add_prim("cube", glass, (-1.46, 0, 1.15), (0.02, 0.5, 0.22)),
                      add_prim("cube", mat("cargo", "#E8E2D0"), (0.75, 0, 1.15), (1.1, 0.68, 0.8))]
        else:
            parts += [add_prim("cube", body, (0, 0, 1.05), (2.3, 0.65, 0.75))]
            for k in range(6):
                parts.append(add_prim("cube", glass, (-1.9 + k * 0.75, -0.66, 1.3), (0.28, 0.02, 0.22)))
        for wx in ((-0.9, 1.1) if kind == "truk" else (-1.5, 1.5)):
            for wy in (-0.6, 0.6):
                parts.append(add_prim("cylinder", ink, (wx, wy, 0.32), (0.32, 0.32, 0.12), rot=(math.radians(90), 0, 0), vertices=12))
        for p_ in parts:
            p_.parent = root
            p_.hide_render = True
        root["parts"] = len(parts)
        vehicles.append((root, parts))

    nsparks = []
    for k in range(16):
        sp = add_prim("ico_sphere", spark_m, (0, 0, -50), (0.07, 0.07, 0.07), subdivisions=1)
        sp["seed"] = k
        nsparks.append(sp)

    chars = {}
    for n in ["netral", "bicara", "senang", "kaget", "terbang", "sedih"]:
        o = image_plane("najwan_" + n, f"{CHAR}/najwan_{n}.png", 1.75)
        o.location = (0, 0.3, 0)
        o.hide_render = n != "netral"
        chars[n] = o
    marks = {}
    for n in ["tanya", "seru"]:
        o = image_plane("mark_" + n, f"{CHAR}/mark_{n}.png", 0.42)
        o.hide_render = n != "tanya"
        marks[n] = o
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    return dict(cam=cam, chars=chars, marks=marks, props=[], debris=[], trees=trees, sky=sky, win=win, lamp=lamp_m,
                crowd=crowd, birds=birds, stroller=sroot, goods=goods, vehicles=vehicles, nsparks=nsparks)

# Default market crowd: [x, y, mode, direction, speed]. mode: idle, wave, walk, talk.
MARKET_CROWD = {
    "ibu_hijab_pink": [-2.6, 3.0, "idle", 1, 0],
    "pak_kumis": [-3.5, 3.1, "talk", -1, 0],
    "mbak_rambut_panjang": [-5.0, 1.25, "walk", 1, 0.9],
    "mas_topi": [4.6, 1.1, "walk", -1, 1.0],
    "nenek_sanggul": [2.9, 3.0, "idle", 1, 0],
    "adik_kuncir": [1.5, 1.6, "wave", 1, 0],
    "adik_jabrik": [-1.6, 1.8, "walk", 1, 0.7],
    "ibu_hijab_hijau": [-2.4, -1.2, "walk", 1, 0.6],
    "kakak_poni": [3.2, -1.0, "walk", -1, 0.75],
    "bapak_kacamata": [-6.8, 2.2, "walk", 1, 0.8],
    # second copies (mirrored) fill the back rows by the stalls
    "ibu_hijab_pink#2": [6.0, 3.3, "talk", -1, 0],
    "pak_kumis#2": [6.9, 3.4, "idle", -1, 0],
    "mbak_rambut_panjang#2": [-7.2, 3.3, "talk", -1, 0],
    "mas_topi#2": [-8.0, 3.2, "idle", 1, 0],
    "nenek_sanggul#2": [-0.6, 3.4, "idle", -1, 0],
    "adik_kuncir#2": [4.6, 2.5, "walk", -1, 0.5],
    "adik_jabrik#2": [-5.6, 2.6, "wave", -1, 0],
    "ibu_hijab_hijau#2": [0.9, 3.3, "talk", 1, 0],
    "kakak_poni#2": [-9.6, 1.9, "walk", 1, 0.7],
    "bapak_kacamata#2": [9.4, 2.0, "walk", -1, 0.65],
}


BUILDERS = {"village": build_village, "globe": build_globe, "beach": build_beach, "market": build_market}
