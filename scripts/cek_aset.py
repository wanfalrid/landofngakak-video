"""Inspect the local ML assets and write a report + top-down map picture, so anchors and
scales in aset_ml/aset.json can be filled in without opening Blender by hand.

usage (laptop, in the repo folder):
  blender -b --python-exit-code 1 -P scripts/cek_aset.py -- [file ...]
  no files: every .fbx/.glb/.gltf/.blend/.obj in aset_ml/ (recursively)

Writes aset_ml/laporan_aset.json and, for the map in aset.json (or the biggest file),
aset_ml/overview.png: orthographic view from above with a labelled 10 m grid (after the
scale/rot in aset.json). Send both to the chat.
"""
import json, math, os, sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lod  # noqa: E402
import world as W  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
EXT = (".fbx", ".glb", ".gltf", ".blend", ".obj")
files = argv or sorted(os.path.join(r, f) for r, _, fs in os.walk(lod.ASET_DIR) for f in fs if f.lower().endswith(EXT))
cfg = lod.load_cfg()
map_file = cfg.get("map", {}).get("file")
map_path = os.path.join(lod.ASET_DIR, map_file) if map_file and not os.path.isabs(map_file) else map_file
if not map_path and files:
    map_path = max(files, key=os.path.getsize)


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


report = {}
for f in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    acts_before = set(bpy.data.actions)
    try:
        objs = lod.import_file(f)
    except Exception as e:
        report[os.path.relpath(f, lod.ASET_DIR)] = {"error": str(e)}
        continue
    is_map = os.path.abspath(f) == os.path.abspath(map_path or "")
    fix = cfg.get("map", {}) if is_map else next((v for v in cfg.get("actors", {}).values()
                                                   if v.get("file") and os.path.abspath(os.path.join(lod.ASET_DIR, v["file"])) == os.path.abspath(f)), {})
    root = lod.wrap("R", objs, fix)
    bpy.context.view_layer.update()
    bb = bbox(objs)
    missing = sorted({n.image.filepath for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes
                      if n.type == "TEX_IMAGE" and n.image and not n.image.has_data and not n.image.packed_file
                      and not os.path.exists(bpy.path.abspath(n.image.filepath))})
    info = {
        "objek": len(objs),
        "mesh": sum(o.type == "MESH" for o in objs),
        "armature": [o.name for o in objs if o.type == "ARMATURE"],
        "actions": [{"nama": a.name, "frame": list(a.frame_range)} for a in bpy.data.actions if a not in acts_before],
        "ukuran_m": [round(v, 2) for v in (bb[1] - bb[0])] if bb else None,
        "min_m": [round(v, 2) for v in bb[0]] if bb else None,
        "max_m": [round(v, 2) for v in bb[1]] if bb else None,
        "tekstur_hilang": missing[:30],
        "map": is_map,
    }
    if not is_map and bb:
        info["saran_scale_untuk_tinggi_2_5m"] = round(2.5 / max(1e-6, (bb[1] - bb[0]).z) * fix.get("scale", 1.0), 4)
    report[os.path.relpath(f, lod.ASET_DIR)] = info
    print(json.dumps({os.path.basename(f): info}, ensure_ascii=False), flush=True)

    if is_map and bb:
        sc = bpy.context.scene
        W.common_render(sc, res=(1600, 1600), samples=8)
        sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "CYCLES"
        w = bpy.data.worlds.new("W")
        sc.world = w
        w.color = (0.8, 0.8, 0.8)
        bpy.ops.object.light_add(type="SUN")
        bpy.context.object.data.energy = 3
        lo, hi = bb
        c = (lo + hi) / 2
        span = max(hi.x - lo.x, hi.y - lo.y) * 1.05
        bpy.ops.object.camera_add(location=(c.x, c.y, hi.z + 50), rotation=(0, 0, 0))
        cam = bpy.context.object
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = span
        cam.data.clip_end = hi.z - lo.z + 200
        sc.camera = cam
        # 10 m grid with labels
        step = 10 if span < 400 else 50
        gm = W.emit_mat("grid", "#FF2D55", 3)
        tm = W.emit_mat("gridtxt", "#FFFFFF", 3)
        x0, y0 = math.floor(lo.x / step) * step, math.floor(lo.y / step) * step
        x = x0
        while x <= hi.x:
            W.add_prim("cube", gm, (x, c.y, hi.z + 1), (span * 0.002, span, 0.01))
            x += step
        y = y0
        while y <= hi.y:
            W.add_prim("cube", gm, (c.x, y, hi.z + 1), (span, span * 0.002, 0.01))
            y += step
        x = x0
        while x <= hi.x:
            y = y0
            while y <= hi.y:
                if (x // step + y // step) % 2 == 0:
                    bpy.ops.object.text_add(location=(x + step * 0.08, y + step * 0.08, hi.z + 2))
                    t = bpy.context.object
                    t.data.body = f"{int(x)},{int(y)}"
                    t.data.size = step * 0.16
                    t.data.materials.append(tm)
                y += step
            x += step
        out = os.path.join(lod.ASET_DIR, "overview.png")
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        info["overview"] = "overview.png"
        print("OVERVIEW", out, flush=True)

out = os.path.join(lod.ASET_DIR, "laporan_aset.json")
json.dump(report, open(out, "w"), ensure_ascii=False, indent=1)
print("LAPORAN", out, flush=True)
