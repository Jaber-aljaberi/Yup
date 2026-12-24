"""Turn a built character (.blend) into a game asset: applied cloth, skin weights, baked textures, clips, FBX.
   python export_chars.py <in.blend> <Name> <outdir> [texture size]"""
import bpy, math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import characters as K, garments as C, human as H, clips as A
from mathutils import Vector, Matrix

SKIRTED = ("Thobe", "Dress", "Farwa", "Abaya", "Bisht")
RATIO = {"Thobe": 0.55, "Dress": 0.45, "Farwa": 0.45, "Abaya": 1.0, "Bisht": 0.6, "Shemagh": 1.0, "Agal": 0.45, "Teeth": 0.40, "Hair": 0.75, "Beard": 0.8, "Body": 0.8, "Eyes": 0.5, "Threads": 0.5}
SIZE = {"Body": 1.0, "Thobe": 1.0, "Dress": 1.0, "Farwa": 1.0, "Abaya": 1.0, "Bisht": 1.0, "Agal": 0.25, "Shemagh": 1.0, "Hair": 0.25, "Beard": 0.25, "Moustache": 0.25, "Eyes": 0.25, "Teeth": 0.25, "Cardboard": 0.25}


def kind(o):
    n = o.name.split(".")[0]
    return n.split("_")[-1] if "_" in n and not n.startswith("Socket") else n


def without(src, parts):
    """The skin-weight source minus some limbs, so cloth resting against a hand never sticks to it."""
    import bmesh
    o = src.copy(); o.data = src.data.copy(); C.link(o); w = C.group_weights(o, [g.name for g in o.vertex_groups if g.name.startswith(parts)])
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if w[v.index] > 0.5], context="VERTS"); bm.to_mesh(o.data); bm.free(); return o


def finalize(arm, kneel, name=""):
    ms = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("Plane")]
    for o in list(bpy.data.objects):
        if o.type in ("LIGHT", "CAMERA") or o.name.startswith("Plane"):
            bpy.data.objects.remove(o)
    body = [o for o in ms if kind(o) == "Body"][0]
    dg = bpy.context.evaluated_depsgraph_get()

    def freeze(o):
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); M_ = o.matrix_world.copy()
        o.modifiers.clear(); o.parent = None; o.data = me; me.transform(M_); o.matrix_world = Matrix.Identity(4)
    src = body.copy(); src.data = body.data.copy(); C.link(src); src.name = "Source"
    K.cull_hidden(body, arm, forearm=-0.25 if name == "Munadi" else 0.45)      # his arms are raised and the sleeves have slid down to the elbow
    dg = bpy.context.evaluated_depsgraph_get()
    for o in ms + [src]:
        freeze(o)
    C.activate(arm); bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.select_all(action="SELECT"); bpy.ops.pose.armature_apply(); bpy.ops.object.mode_set(mode="OBJECT")
    arm.animation_data_clear()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    K.clear(arm)
    handless = without(src, ("wrist", "finger")); torso = without(src, ("wrist", "finger", "lowerarm", "upperarm", "upperleg", "lowerleg", "foot", "toe"))
    for o in ms:
        k = kind(o)
        if k in SKIRTED or k == "Shemagh":
            C.transfer_weights(torso if k == "Shemagh" else handless, o, arm=arm if (k in SKIRTED and not kneel) else None); o.modifiers.clear(); o.parent = None
            if k in ("Thobe", "Dress", "Farwa") and not kneel:
                own_sleeves(arm, o)
        elif k in ("Agal", "Beard", "Moustache"):
            K.parent_to_bone(o, arm, "head" if k != "Beard" else "jaw")
        elif k == "Hair":
            K.parent_to_bone(o, arm, "head"); g = o.vertex_groups.new(name="spine01"); hz = arm.data.bones["head"].head_local.z
            for v in o.data.vertices:
                w = min(0.8, max(0, (hz - 0.05 - v.co.z) / 0.45))
                if w > 0.01:
                    g.add([v.index], w, "REPLACE"); o.vertex_groups["head"].add([v.index], 1 - w, "REPLACE")
        elif k in ("Cardboard", "CardText"):
            K.parent_to_bone(o, arm, "spine01")
        r = RATIO.get(k, 1.0) * (0.6 if kneel and k in ("Thobe", "Body", "Teeth") else 1)      # eighteen of them are on screen at once
        if r < 1:
            m = o.modifiers.new("D", "DECIMATE"); m.ratio = r; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me
        H.bind(o, arm)
    for o in (src, handless, torso):
        bpy.data.objects.remove(o)
    if any(kind(o) == "Dress" for o in ms):
        hang_sleeves(arm, [o for o in ms if kind(o) in ("Abaya", "Dress")])
    for o in ms:
        if kind(o) in SWAY:
            sway(arm, o, *SWAY[kind(o)][int(kneel)])
    return ms


def own_sleeves(arm, o, reach=0.24):
    """A cuff that rests against the thigh in the built pose picks up the leg's weights, and stays behind as a blade when the hand
    rises. Walking up the cloth from the cuff tells the sleeve from the skirt; the sleeve belongs to the arm alone."""
    import heapq
    me = o.data; co = [v.co.copy() for v in me.vertices]; nb = [[] for _ in co]; use = {}
    for f in me.polygons:
        for e in f.edge_keys:
            use[e] = use.get(e, 0) + 1
    for a, b in use:
        l = (co[a] - co[b]).length; nb[a].append((b, l)); nb[b].append((a, l))
    rim = {v for e, n in use.items() if n == 1 for v in e}; names = {g.index: g.name for g in o.vertex_groups}
    for s in "LR":
        w = arm.data.bones[f"wrist.{s}"].head_local; e = arm.data.bones[f"lowerarm01.{s}"].head_local; seed = [i for i in rim if (co[i] - w).length < 0.14] or [i for i, c in enumerate(co) if (c - w).length < 0.09 and (c - w).dot(w - e) > -0.02]
        D = {i: 0.0 for i in seed}; q = [(0.0, i) for i in seed]; heapq.heapify(q)
        while q:
            d, i = heapq.heappop(q)
            if d > D[i]:
                continue
            for j, l in nb[i]:
                if d + l < min(reach, D.get(j, 9)):
                    D[j] = d + l; heapq.heappush(q, (d + l, j))
        G = o.vertex_groups.get(f"lowerarm01.{s}") or o.vertex_groups.new(name=f"lowerarm01.{s}")
        for i, d in D.items():
            k = min(1, (reach - d) / (0.35 * reach)); lost = 0.0; mine = 0.0
            for g in me.vertices[i].groups:
                if g.group == G.index:
                    mine = g.weight
                elif not names[g.group].startswith(("lowerarm", "upperarm", "wrist", "finger", "metacarpal")) or not names[g.group].endswith(s):
                    lost += g.weight * k; g.weight *= 1 - k
            if lost > 0:
                G.add([i], mine + lost, "REPLACE")
        print("sleeve", o.name, s, len(seed), len(D), flush=True)


# kind: (standing, kneeling) = pendulum length, where the free cloth starts (share of the way from hem to neck), panels as degrees from the front
SWAY = {"Shemagh": ((0.36, 0.80, (-38, 38, 180)), (0.30, 0.80, (-38, 38, 180))), "Abaya": ((0.75, 0.80, (-40, 40, -115, 115, 180)),) * 2, "Bisht": ((0.90, 0.72, (-35, 35, 180)),) * 2, "Farwa": ((0.60, 0.62, (-35, 35, 180)),) * 2}


def sway(arm, o, length, start, panels):
    """Free-hanging panels get a bone each; Assets/.../ClothSway.cs swings them like pendulums in the game."""
    co = np.array([v.co[:] for v in o.data.vertices]); nk = arm.data.bones["neck01"].head_local.copy(); hd = arm.data.bones["head"].head_local.copy(); cx, cy = nk.x, nk.y; lo = np.percentile(co[:, 2], 1); hi = (hd if kind(o) == "Shemagh" else nk).z; z0 = lo + (hi - lo) * start
    ang = np.degrees(np.arctan2(co[:, 0] - cx, -(co[:, 1] - cy))); P = np.array(panels, float); D = np.abs((ang[:, None] - P[None] + 180) % 360 - 180); K = np.exp(-(D / 42.0) ** 2); K /= K.sum(1, keepdims=True)
    t = np.clip((z0 - co[:, 2]) / max(0.05, z0 - lo), 0, 1); w = t * t * (3 - 2 * t) * 0.92
    limb = C.group_weights(o, [g.name for g in o.vertex_groups if g.name.startswith(("upperarm", "lowerarm", "wrist", "finger", "hang", "upperleg", "lowerleg"))]) if kind(o) != "Shemagh" else 0; w = w * (1 - np.clip(limb, 0, 1) * 0.85)
    C.activate(arm); bpy.ops.object.mode_set(mode="EDIT"); names = []
    for i, p in enumerate(panels):
        near = (D[:, i] < 30) & (np.abs(co[:, 2] - z0) < 0.10); c = co[near].mean(0) if near.any() else np.array((cx, cy, z0)); e = arm.data.edit_bones.new(f"sway.{int(length * 100)}.{kind(o)}{i}"); e.head = Vector((c[0], c[1], z0)); e.tail = e.head + Vector((0, 0, -length)); e.parent = arm.data.edit_bones["spine01"]; names.append(e.name)
    bpy.ops.object.mode_set(mode="OBJECT"); G = [o.vertex_groups.new(name=n) for n in names]
    for v in o.data.vertices:
        if w[v.index] < 0.01:
            continue
        for g in v.groups:
            g.weight *= 1 - w[v.index]
        for g, k in zip(G, K[v.index]):
            if k > 0.02:
                g.add([v.index], w[v.index] * k, "REPLACE")


def segs(arm, s):
    B = arm.data.bones; e = B[f"lowerarm01.{s}"].head_local; return (B[f"upperarm01.{s}"].head_local.copy(), e.copy()), (e.copy(), B[f"wrist.{s}"].head_local.copy())


def hang_sleeves(arm, cloths):
    """Wide sleeves hang from extra bones that keep pointing down (see hang in clips.py); weighted to the arm they would swing over the head like boards."""
    pts = {s: segs(arm, s) for s in "LR"}
    C.activate(arm); bpy.ops.object.mode_set(mode="EDIT")
    for s in "LR":
        for (a, b), par in zip(pts[s], ("upperarm01", "lowerarm01")):
            e = arm.data.edit_bones.new(f"hang.{par}.{s}"); e.head = (a + b) / 2; e.tail = e.head + Vector((0, 0, -0.12)); e.parent = arm.data.edit_bones[f"{par}.{s}"]
    bpy.ops.object.mode_set(mode="OBJECT"); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
    for o in cloths:
        names = {g.index: g.name for g in o.vertex_groups}
        for s in "LR":
            up, lo = pts[s]; G = [o.vertex_groups.new(name=f"hang.{p}.{s}") for p in ("upperarm01", "lowerarm01")]
            for v in o.data.vertices:
                mine = [g for g in v.groups if names.get(g.group, "").endswith("." + s) and names[g.group].startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "shoulder"))]; W = sum(g.weight for g in mine)
                if W < 0.05:
                    continue
                best = None
                for i, (a, b) in enumerate((up, lo)):
                    d = b - a; t = min(1, max(0, (v.co - a).dot(d) / d.length_squared)); q = (v.co - a - d * t).length
                    if best is None or q < best[0]:
                        best = (q, i + t)
                w = ss(0.06, 0.20, best[0]); f = ss(0.6, 1.4, best[1])
                if w <= 0.01:
                    continue
                for g in mine:
                    g.weight *= 1 - w
                G[0].add([v.index], W * w * (1 - f), "REPLACE"); G[1].add([v.index], W * w * f, "REPLACE")


def double_sided(o):
    """Single-layer cloth and hair cards get real back faces, so any Unity shader shows both sides."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); d = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces)); bmesh.ops.reverse_faces(bm, faces=[g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)]); bm.to_mesh(o.data); bm.free()


def bake(ms, name, out, size):
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_selected_to_active = False
    os.makedirs(out, exist_ok=True); report = {}
    for o in ms:
        k = kind(o)
        if not o.data.materials:
            continue
        if k in ("Thobe", "Dress", "Farwa", "Bisht", "Cardboard", "Threads") or not o.data.uv_layers:      # head cloths and abayas are already flat cuts
            base = o.data.uv_layers[0].name if o.data.uv_layers else None
            uv = o.data.uv_layers.new(name="Bake"); o.data.uv_layers.active = uv
            C.activate(o); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002); bpy.ops.object.mode_set(mode="OBJECT")
            if base:       # keep the pattern coming from the original map while baking into the new one
                o.data.uv_layers[base].active_render = True
        px = max(128, int(size * SIZE.get(k, 0.125))); mats = [m for m in o.data.materials if m]
        alpha = k in ("Hair", "Beard", "Moustache", "Brows", "CardText"); tag = f"{name}_{k}"
        maps = {"A": ("DIFFUSE", True), "N": ("NORMAL", False), "R": ("ROUGHNESS", False)}
        if alpha:
            im = [n.image for n in mats[0].node_tree.nodes if n.type == "TEX_IMAGE"][0]; save(im, os.path.join(out, tag + "_A.png"))
            report[k] = {"alpha": True}
        else:
            got = {}
            for key, (typ, col) in maps.items():
                full = px; px = full // 2 if key == "R" else full; sc.cycles.samples = 2 if key == "N" else 4      # the roughness is saved at half size
                im = bpy.data.images.new(tag + key, px, px, float_buffer=False); im.colorspace_settings.name = "sRGB" if col else "Non-Color"
                for m in mats:
                    n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; n.name = "BAKE"; m.node_tree.nodes.active = n
                    for q in m.node_tree.nodes:
                        q.select = q == n      # wrappers are recreated on access, so identity never holds
                C.activate(o); kw = {"pass_filter": {"COLOR"}} if typ == "DIFFUSE" else {}
                bpy.ops.object.bake(type=typ, uv_layer=o.data.uv_layers.active.name, **kw); got[key] = im
                px_ = np.empty(px * px * 4, np.float32); im.pixels.foreach_get(px_)
                if k in ("Body", "Thobe", "Shemagh", "Dress", "Farwa", "Abaya", "Bisht") and px_.reshape(-1, 4)[:, :3].std() < 0.004:
                    raise RuntimeError(f"blank bake: {tag} {typ}")
                for m in mats:
                    m.node_tree.nodes.remove(m.node_tree.nodes["BAKE"])
                px = full
            save(got["A"], os.path.join(out, tag + "_A.jpg"))
            if k not in ("Socket_L", "Socket_R", "Eyes", "Threads", "Tongue"):
                save(got["N"], os.path.join(out, tag + "_N.jpg"))
            a = np.empty((px // 2) ** 2 * 4, np.float32); got["R"].pixels.foreach_get(a); a = a.reshape(px // 2, px // 2, 4); q = np.zeros((px // 2, px // 2, 4), np.float32); q[..., 3] = 1 - a[..., 0]
            im = bpy.data.images.new(tag + "S", px // 2, px // 2, alpha=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(q.ravel()); save(im, os.path.join(out, tag + "_S.png"))
            report[k] = {"alpha": False}
        nm = bpy.data.materials.new(tag); nm.use_nodes = True
        n = nm.node_tree.nodes.new("ShaderNodeTexImage"); p = os.path.join(out, tag + ("_A.png" if alpha else "_A.jpg")); n.image = bpy.data.images.load(p); nm.node_tree.links.new(n.outputs[0], nm.node_tree.nodes["Principled BSDF"].inputs[0])
        if alpha:
            nm.node_tree.links.new(n.outputs[1], nm.node_tree.nodes["Principled BSDF"].inputs["Alpha"])
        elif os.path.exists(os.path.join(out, tag + "_N.jpg")):
            t = nm.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(out, tag + "_N.jpg")); t.image.colorspace_settings.name = "Non-Color"; b = nm.node_tree.nodes.new("ShaderNodeNormalMap"); nm.node_tree.links.new(t.outputs[0], b.inputs["Color"]); nm.node_tree.links.new(b.outputs[0], nm.node_tree.nodes["Principled BSDF"].inputs["Normal"])
        o.data.materials.clear(); o.data.materials.append(nm); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        while len(o.data.uv_layers) > 1:
            act = o.data.uv_layers.active.name; o.data.uv_layers.remove([u for u in o.data.uv_layers if u.name != act][0])
    return report


def save(im, path):
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)        # copy: file-backed images lose their pixels when repointed
    q = bpy.data.images.new("save", w, h, alpha=path.endswith("png")); q.colorspace_settings.name = im.colorspace_settings.name; q.alpha_mode = im.alpha_mode if path.endswith("png") else "NONE"; q.pixels.foreach_set(a); im = q
    im.filepath_raw = path; im.file_format = "PNG" if path.endswith("png") else "JPEG"
    im.save(filepath=path, quality=88) if path.endswith("jpg") else im.save()


if __name__ == "__main__":
    src, name, out = sys.argv[1:4]; size = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
    bpy.ops.wm.open_mainfile(filepath=src); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; kneel = "Kneel" in name
    ms = finalize(arm, kneel, name); print("finalized", {kind(o): len(o.data.polygons) for o in ms}, flush=True)
    bake(ms, name, os.path.join(out, "Textures"), size); print("baked", flush=True)
    for o in ms:
        if kind(o) in ("Shemagh", "Hair", "Beard", "Moustache", "Abaya", "Bisht", "Farwa", "Dress", "Thobe"):
            double_sided(o)
    for o in ms:
        o.name = o.data.name = f"{name}_{kind(o)}"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(src), "game_" + name + ".blend"))      # clips.py starts from here when only the movement changes
    A.soften(); A.make(arm, name); arm.name = name; A.export(os.path.join(out, name + ".fbx")); print("ok", os.path.getsize(os.path.join(out, name + ".fbx")) // 1024, "KB")
