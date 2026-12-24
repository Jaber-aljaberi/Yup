"""Turn a world from worlds.py into game assets: decimated + merged geometry, tileable baked textures,
marker/light empties and a JSON side-car.  python export_worlds.py <station|hijra|dahl|nakhl|masarib> <Name> <outdir> [keep]
keep: bake only the textures that are not in <outdir> yet.

Object name prefixes read by the Unity scene builder:
  BD_ invisible blocker · OC_ solid and muffles sound (walls) · CO_ solid · NC_ visual only
  an object called KEEP_<name> is exported on its own as <name> (doors that open, things that move)
  every marker NAME also has NAME__F one metre ahead of it, so facing survives any axis conversion."""
import bpy, bmesh, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, human as H, scene as S, worlds as W, places, cave, cab
from mathutils import Vector, Matrix

OCC = ("KEEP_OC", "Hut", "W", "Tower", "Rim", "Shop", "Roof", "Door", "Seal", "Cave", "FamAlDahl", "Sabat", "Canopy")
NOCOL = ("Trim", "Goods", "PalmLeaf", "PalmBoot", "Card", "Kamar", "Loom", "Drag", "Trowel", "Lantern", "Flame", "Vents", "Rope", "PitRope", "Bucket", "Athel", "Sign", "Line", "Tar", "Dallah", "Coal", "Neon", "Fix", "Mark", "Rug", "WoolWall", "Spout", "Shurfa", "Water", "PitVoid", "Stalactites", "Band", "Beams", "Mahhala", "Text", "Tin", "WellRing", "WellMud", "WellRock", "WellWater", "Channel", "TroughStones")
RATIO = {"W": 0.40, "Band": 0.3, "Shurfa": 0.6, "Seal": 0.22, "Tower": 0.5, "Athel": 0.34, "Roof": 0.3, "Stair": 0.25, "Deck": 0.35, "Step": 0.25, "Parapet": 0.3, "Kamar": 0.4, "Tools": 0.4, "Stalactites": 0.6, "Tar": 0.5, "Dallah": 0.6}
FLOORLIKE = ("Jareed", "Soil", "Sand", "Asphalt", "Concrete", "ShopFloor", "Kerb", "BlackWater", "RoadLine")
TILE = {"Mud": 4.0, "HouseMud": 4.5, "Juss": 2.0, "Jareed": 1.0, "Sand": 5.0, "SandHijra": 5.0, "Soil": 5.0, "PalmBark": 1.5, "PalmBoot": 0.6, "WellStoneA": 2.0, "WellStoneB": 2.0, "WellStoneWet": 2.0, "WellRope": 0.12, "WellHide": 0.8, "Sadu0": 20 / 9, "Sadu1": 20 / 9, "Asphalt": 5.0, "Concrete": 5.0, "StationWall": 5.0, "Canopy": 5.0}
BIG = ("HouseMud", "Soil", "Mud", "Sand", "SandHijra", "StationWall", "Concrete", "Asphalt")
CELL = 16.0


def base(o):
    return o.name.split(".")[0]


def starts(n, keys):
    return any(n == k or (n.startswith(k) and len(k) > 1) for k in keys)


def decimate(o):
    n = len(o.data.polygons); b = base(o)
    r = RATIO.get(b, 0.6)
    if n < 160 or r >= 1 or o.get("own_uv") or o.get("whole"):
        return
    m = o.modifiers.new("D", "DECIMATE"); m.ratio = r
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.data = me


ROCK = [False]                       # true while a cave is exported


def box_uv(o):
    me = o.data; n = len(me.loops); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi = np.empty(n, np.int64); me.loops.foreach_get("vertex_index", vi); P = len(me.polygons); no = np.empty(P * 3); me.polygons.foreach_get("normal", no); no = np.abs(no.reshape(-1, 3))
    tot = np.empty(P, np.int64); me.polygons.foreach_get("loop_total", tot); mi = np.empty(P, np.int64); me.polygons.foreach_get("material_index", mi)
    if ROCK[0] and P > 1200:        # the side a face takes its picture from is agreed on with its neighbours, or single faces stand out
        pv = np.repeat(np.arange(P), tot); w = no ** 3
        for _ in range(7):
            v = np.zeros((len(co), 3)); np.add.at(v, vi, w[pv]); v /= np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]; q = np.zeros((P, 3)); np.add.at(q, pv, v[vi]); w = q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
        no = w
    ax = np.repeat(no.argmax(1), tot); p = co[vi]; t = np.array([TILE.get(m.name if m else "", 2.5) for m in me.materials] or [2.5])[np.clip(np.repeat(mi, tot), 0, max(0, len(me.materials) - 1))]
    uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]])) / t[:, None]
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    l = me.uv_layers.new(name="UVMap"); l.uv.foreach_set("vector", uv.astype(np.float32).ravel())


def tileable(a, n):
    e = a.shape[0] - n; w = np.linspace(0, 1, e, dtype=np.float32)
    o = a[:n].copy(); o[:e] = a[:e] * w[:, None, None] + a[n:n + e] * (1 - w[:, None, None]); a = o
    o = a[:, :n].copy(); o[:, :e] = a[:, :e] * w[None, :, None] + a[:, n:n + e] * (1 - w[None, :, None]); return o


def write(a, path, srgb):
    h, w = a.shape[:2]; im = bpy.data.images.new(os.path.basename(path), w, h, alpha=path.endswith("png")); im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"
    im.pixels.foreach_set(a.astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = "PNG" if path.endswith("png") else "JPEG"
    im.save(filepath=path, quality=88) if path.endswith("jpg") else im.save()
    bpy.data.images.remove(im)


def bake_tile(m, out, tag):
    n = 2048 if m.name in BIG else 512 if m.name in ("Iron", "Tin", "Drum", "Stripe", "Cream", "RoadLine", "Brass", "Hide", "Orn" ) or m.name.startswith("Orn") else 1024
    full = int(n * 1.125); T = TILE.get(m.name, 2.5); s = T * full / n; flat = m.name in FLOORLIKE
    bm = bmesh.new(); x0, z0 = 3.0, 1.6
    q = [(x0, z0), (x0 + s, z0), (x0 + s, z0 + s), (x0, z0 + s)]; f = bm.faces.new([bm.verts.new((a, b, 0) if flat else (a, 0.37, b)) for a, b in q]); l = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[l].uv = uv
    o = W.new("BakePlane", bm, m); C.activate(o); r = {}
    for key, typ in (("A", "DIFFUSE"), ("N", "NORMAL"), ("R", "ROUGHNESS")):
        im = bpy.data.images.new("bk", full, full, float_buffer=False); im.colorspace_settings.name = "sRGB" if key == "A" else "Non-Color"
        node = m.node_tree.nodes.new("ShaderNodeTexImage"); node.image = im; m.node_tree.nodes.active = node
        for z in m.node_tree.nodes:
            z.select = z == node
        met = m.node_tree.nodes["Principled BSDF"].inputs["Metallic"]; keep = met.default_value; met.default_value = 0     # metals have no diffuse colour to bake
        bpy.ops.object.bake(type=typ, **({"pass_filter": {"COLOR"}} if key == "A" else {})); met.default_value = keep
        a = np.empty(full * full * 4, np.float32); im.pixels.foreach_get(a); r[key] = tileable(a.reshape(full, full, 4), n); m.node_tree.nodes.remove(node); bpy.data.images.remove(im)
    if r["A"][..., :3].std() < 0.002:
        raise RuntimeError("blank bake " + m.name)
    bpy.data.objects.remove(o)
    write(r["A"], os.path.join(out, tag + "_A.jpg"), True); write(r["N"], os.path.join(out, tag + "_N.jpg"), False)
    g = np.zeros((n // 2, n // 2, 4), np.float32); g[..., 3] = 1 - r["R"][::2, ::2, 0]; g[..., 0] = keep; write(g, os.path.join(out, tag + "_S.png"), False)


def materials(used, name, out, keep):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.bake.margin = 2; rep = []
    for m in used:
        p = m.node_tree.nodes["Principled BSDF"]; tag = f"{name}_{m.name}"; d = dict(name=tag, source=m.name, albedo="", normal="", smooth="", alpha=False, color=[1, 1, 1], emission=[0, 0, 0], metallic=p.inputs["Metallic"].default_value, smoothness=0.1)
        lk = p.inputs["Base Color"].is_linked; ims = [n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
        if m.name in cave.MAPS:              # painted or baked where it was made
            if cave.MAPS[m.name]:
                a, nr, gl = (q[::-1].astype(np.float32) for q in cave.MAPS[m.name]); h, w = gl.shape; one = np.ones((h, w, 1), np.float32); write(np.dstack([a, one]), os.path.join(out, tag + "_A.jpg"), True); write(np.dstack([nr, one]), os.path.join(out, tag + "_N.jpg"), False)
                g = np.zeros((h // 2, w // 2, 4), np.float32); g[..., 3] = gl[::2, ::2]; write(g, os.path.join(out, tag + "_S.png"), False)
            d.update(albedo=tag + "_A.jpg", normal=tag + "_N.jpg", smooth=tag + "_S.png")
        elif p.inputs["Transmission Weight"].default_value > 0.5:
            d.update(alpha=True, color=[0.9, 0.8, 0.6], smoothness=0.9, metallic=0.0, opacity=0.18)
        elif p.inputs["Alpha"].is_linked and ims:
            px = lambda im: (a := np.empty(im.size[0] * im.size[1] * 4, np.float32), im.pixels.foreach_get(a), a.reshape(im.size[1], im.size[0], 4))[2]
            write(px(bpy.data.images[m["albedo_image"]] if "albedo_image" in m else ims[0]), os.path.join(out, tag + "_A.png"), True); d.update(albedo=tag + "_A.png", alpha=True, opacity=1.0)
            if "normal_image" in m:
                write(px(bpy.data.images[m["normal_image"]]), os.path.join(out, tag + "_N.jpg"), False); d["normal"] = tag + "_N.jpg"
        elif lk:
            if not (keep and all(os.path.exists(os.path.join(out, tag + e)) for e in ("_A.jpg", "_N.jpg", "_S.png"))):
                bake_tile(m, out, tag)
            d.update(albedo=tag + "_A.jpg", normal=tag + "_N.jpg", smooth=tag + "_S.png")
        else:
            d["color"] = list(p.inputs["Base Color"].default_value)[:3]; d["smoothness"] = 1 - p.inputs["Roughness"].default_value; e = p.inputs["Emission Strength"].default_value
            if e > 0:
                d["emission"] = [float(x) * min(e, 12) for x in list(p.inputs["Emission Color"].default_value)[:3]]
        d.setdefault("opacity", 1.0); d["metallic"] = float(d["metallic"]); d["smoothness"] = float(d["smoothness"]); d["color"] = [float(x) for x in d["color"]]; m.name = tag; rep.append(d); print("mat", tag, flush=True)
    return rep


def pivot(o):
    """Things that move turn about their hinge or their hub, hang from their top, or stand on their base."""
    who = o.name.split("_")[-1]; h = bpy.data.objects.get("HINGE_" + who) if "LEAF" in o.name else None; b = np.array([v[:] for v in o.bound_box])
    c = h.location.copy() if h else Vector((b.min(0) + b.max(0)) / 2) if "WHEEL" in o.name else Vector((*((b.min(0) + b.max(0)) / 2)[:2], b[:, 2].max() if "THREAD" in o.name or "CRADLE" in o.name else b[:, 2].min()))
    o.data.transform(Matrix.Translation(-c)); o.location = c


def main(world, name, outdir, keep=""):
    ROCK[0] = world in ("dahl", "masarib")
    if keep:
        cave.KEEP += [m for m in ("MouthWall", "MouthHeads", "BuriedSkin") if os.path.exists(os.path.join(outdir, "Textures", f"{name}_{m}_S.png"))]
    H.reset(); S.setup(64, 64, 1); W.BUILD[world](); TILE.update(cave.SIZE); tex = os.path.join(outdir, "Textures"); os.makedirs(tex, exist_ok=True); bpy.context.view_layer.update()
    lights = []
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        if o.data.type != "SUN":
            e = f"LGT_{len(lights)}"; W.marker(e, o.location.copy(), 0, 0.2); d = o.matrix_world.to_quaternion() @ Vector((0, 0, -1)); f = bpy.data.objects.new(e + "__F", None); C.link(f); f.location = o.location + d
            lights.append(dict(name=e, kind=base(o), type=o.data.type, color=[float(x) for x in o.data.color], energy=float(o.data.energy), angle=math.degrees(o.data.spot_size) if o.data.type == "SPOT" else 0.0))
        bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.type == "EMPTY" and not o.name.startswith("LGT_")]:
        f = bpy.data.objects.new(o.name + "__F", None); C.link(f); a = o.rotation_euler.z; f.location = o.location + Vector((math.sin(a), -math.cos(a), 0))
        o.rotation_euler = (0, 0, 0)
    groups, kept = {}, set()
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        if base(o) == "Haze":
            bpy.data.objects.remove(o); continue
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); decimate(o)
        decal = any(m and m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].is_linked for m in o.data.materials)
        if o.get("own_uv"):
            pass                             # laid out where it was modelled
        elif not decal:
            box_uv(o)
        elif o.data.uv_layers:
            o.data.uv_layers[0].name = "UVMap"
        b = base(o); pre = "BD" if b == "Bound" else "OC" if starts(b, OCC) else "NC" if starts(b, NOCOL) else "CO"; c = np.array([v[:] for v in o.bound_box]).mean(0)
        k = f"{pre}_{b}" if b in ("Sand", "Desert", "Road", "Cave", "FamAlDahl", "Water", "PitMouth", "Flame", "LanternGlass") else f"{pre}_{int(c[0] // CELL)}_{int(c[1] // CELL)}"
        if o.name.startswith("KEEP_"):
            k = o.name[5:]; kept.add(k)
        groups.setdefault(k, []).append(o)
    used = []
    for k, obs in groups.items():
        o = W.join(obs, k) if len(obs) > 1 else obs[0]; o.name = o.data.name = k
        for m in o.data.materials:
            if m and m not in used:
                used.append(m)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name in kept and "TUNNEL" not in o.name]:
        pivot(o)
    ms = [o for o in bpy.data.objects if o.type == "MESH"]; tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ms}; print("tris", sum(tris.values()), "objects", len(ms), sorted(tris.items(), key=lambda x: -x[1])[:6], flush=True)
    for o in ms:
        o.hide_render = True                 # every bake would otherwise reload the whole world for one quad
    rep = materials(used, name, tex, keep)
    for o in ms:
        o.hide_render = False
    json.dump(dict(materials=rep, lights=lights), open(os.path.join(outdir, name + ".json"), "w"), indent=1)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.fbx(filepath=os.path.join(outdir, name + ".fbx"), object_types={"EMPTY", "MESH"}, bake_anim=False, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", path_mode="STRIP", colors_type="LINEAR", mesh_smooth_type="FACE")
    print("ok", os.path.getsize(os.path.join(outdir, name + ".fbx")) // 1024, "KB", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
