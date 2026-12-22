"""Turn a built character (.blend) into a game asset: applied cloth, skin weights, baked textures, clips, FBX.
   python export_chars.py <in.blend> <Name> <outdir> [texture size]"""
import bpy, math, os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import characters as K, garments as C, human as H
from mathutils import Vector, Matrix

SKIRTED = ("Thobe", "Dress", "Farwa", "Abaya", "Bisht")
RATIO = {"Thobe": 0.42, "Dress": 0.40, "Farwa": 0.40, "Abaya": 1.0, "Bisht": 1.0, "Shemagh": 1.0, "Agal": 0.45, "Teeth": 0.40, "Hair": 0.75, "Beard": 0.8, "Body": 0.8, "Eyes": 0.5, "Threads": 0.5}
SIZE = {"Body": 1.0, "Thobe": 1.0, "Dress": 1.0, "Farwa": 1.0, "Abaya": 0.5, "Bisht": 0.5, "Shemagh": 1.0, "Hair": 0.25, "Beard": 0.25, "Moustache": 0.25, "Eyes": 0.25, "Teeth": 0.25, "Cardboard": 0.25}


def kind(o):
    n = o.name.split(".")[0]
    return n.split("_")[-1] if "_" in n and not n.startswith("Socket") else n


def without(src, parts):
    """The skin-weight source minus some limbs, so cloth resting against a hand never sticks to it."""
    import bmesh
    o = src.copy(); o.data = src.data.copy(); C.link(o); w = C.group_weights(o, [g.name for g in o.vertex_groups if g.name.startswith(parts)])
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if w[v.index] > 0.5], context="VERTS"); bm.to_mesh(o.data); bm.free(); return o


def finalize(arm, kneel):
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
    K.cull_hidden(body, arm)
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
    return ms


def segs(arm, s):
    B = arm.data.bones; e = B[f"lowerarm01.{s}"].head_local; return (B[f"upperarm01.{s}"].head_local.copy(), e.copy()), (e.copy(), B[f"wrist.{s}"].head_local.copy())


def hang_sleeves(arm, cloths):
    """Wide sleeves hang from extra bones that keep pointing down (see Clips.hang); weighted to the arm they would swing over the head like boards."""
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
        if k in ("Thobe", "Dress", "Farwa", "Abaya", "Bisht", "Agal", "Cardboard", "Threads") or not o.data.uv_layers or k == "Shemagh":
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
            save(got["A"], os.path.join(out, tag + "_A.jpg"))
            if k not in ("Socket_L", "Socket_R", "Eyes", "Threads", "Tongue"):
                save(got["N"], os.path.join(out, tag + "_N.jpg"))
            a = np.empty(px * px * 4, np.float32); got["R"].pixels.foreach_get(a); a = a.reshape(px, px, 4); q = np.zeros((px // 2, px // 2, 4), np.float32); q[..., 3] = 1 - a[::2, ::2, 0]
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


# ---------------------------------------------------------------- clips

class Clips:
    FPS = 30

    def __init__(self, arm):
        self.arm = arm; arm.animation_data_create()
        for o in bpy.data.objects:
            for m in o.modifiers:
                if m.type == "ARMATURE":
                    m.show_viewport = False
        B = arm.data.bones; self.B = B
        self.ank = {s: B[f"foot.{s}"].head_local.copy() for s in "LR"}; self.wri = {s: B[f"wrist.{s}"].head_local.copy() for s in "LR"}
        self.leg = {s: (B[f"foot.{s}"].tail_local - B[f"foot.{s}"].head_local) for s in "LR"}; self.h = B["head"].head_local.z

    def clip(self, name, frames, fn, step=2, loop=True):
        a = bpy.data.actions.new(name); a.use_fake_user = True; self.arm.animation_data.action = a
        for f in range(0, frames + 1, step):
            K.clear(self.arm); t = f / frames; fn(t if not loop else (t % 1.0)); self.hang(); K.key(self.arm, f)
        self.arm.animation_data.action = None; K.clear(self.arm)

    def hang(self):
        for pb in self.arm.pose.bones:
            if pb.name.startswith("hang."):
                bpy.context.view_layer.update(); m = pb.matrix.copy(); rest = pb.bone.matrix_local.to_quaternion(); q = rest.slerp(m.to_quaternion(), 0.12)
                pb.matrix = Matrix.Translation(m.translation) @ q.to_matrix().to_4x4()

    def r(self, b, **k):
        K.rot(self.arm, b, **k)

    def root(self, dx=0, dy=0, dz=0, rx=0, ry=0, rz=0):
        pb = self.arm.pose.bones["root"]; bpy.context.view_layer.update()
        from mathutils import Euler
        h = Matrix.Translation(pb.head); pb.matrix = Matrix.Translation((dx, dy, dz)) @ h @ Euler([math.radians(q) for q in (rx, ry, rz)]).to_matrix().to_4x4() @ h.inverted() @ pb.matrix; bpy.context.view_layer.update()

    def feet(self, off):
        """off[s] = (dy, dz, pitch): ankle offset from idle; feet stay planted under a moving body."""
        for s in "LR":
            dy, dz, pit = off[s]; K.reach(self.arm, s, self.ank[s] + Vector((0, dy, dz)), (0, -1, 0.05), ("upperleg01", "lowerleg01"))
            K.aim(self.arm, f"foot.{s}", Matrix.Rotation(math.radians(pit), 3, "X") @ self.leg[s])

    def gait(self, t, stride, lift, bob, duty=0.6):
        off = {}
        for s, ph in (("L", 0.0), ("R", 0.5)):
            p = (t + ph) % 1.0
            if p < duty:
                off[s] = (-stride / 2 + stride * p / duty, 0.0, 0)
            else:
                q = (p - duty) / (1 - duty); e = q * q * (3 - 2 * q); off[s] = (stride / 2 - stride * e, lift * math.sin(math.pi * q), 28 * math.sin(math.pi * q) * (1 - q) - 10 * q * math.sin(math.pi * q))
        self.root(dz=-bob + bob * 0.8 * abs(math.sin(2 * math.pi * t))); return off


S_ = lambda t, k=1, p=0.0: math.sin(2 * math.pi * (k * t + p))
E_ = lambda t: t * t * (3 - 2 * t)


def P_(t, *ks):
    """Piecewise eased curve through (time, value) keys."""
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b:
            return x + (y - x) * E_(max(0, (t - a) / (b - a)))
    return ks[-1][1]


def stand_clips(arm, who):
    c = Clips(arm); si = who == "Siluwa"; mu = who == "Munadi"; ja = who == "Jarallah"; plant = {"L": (0, 0, 0), "R": (0, 0, 0)}

    def idle(t):
        c.root(dx=0.012 * S_(t)); c.r("spine05", y=1.5 * S_(t)); c.r("spine03", x=1.2 * S_(t, 2)); c.r("spine01", x=1.0 * S_(t, 2, .1), y=-1.5 * S_(t))
        tw = 9 * math.exp(-((t - .62) / .012) ** 2) if not ja else 0; c.r("head", y=3 * S_(t, 1, .2) + tw, z=2.5 * S_(t, 1, .5) - tw, x=1.5 * S_(t, 2, .3)); c.r("jaw", x=1.5 * S_(t, 2)); c.feet(plant)
    c.clip("Idle", 120, idle, 3)
    if ja:
        def nod(t):
            c.r("spine03", x=P_(t, (0, 0), (.4, 4), (1, 0))); c.r("head", x=P_(t, (0, 0), (.25, 9), (.45, 1), (.65, 10), (1, 0)), z=0)
        c.clip("Nod", 60, nod, 3, False)

        def refuse(t):
            c.r("head", z=P_(t, (0, 0), (.2, 22), (.45, -22), (.7, 16), (1, 0)), x=4 * math.sin(math.pi * t))
        c.clip("Refuse", 66, refuse, 3, False); return

    def listen(t):
        c.r("spine03", z=5 * S_(t), x=-3); c.r("neck01", z=12 * S_(t)); c.r("head", z=20 * S_(t), y=17 + 5 * S_(t, 2), x=-3); c.feet(plant)
    c.clip("Listen", 90, listen, 3)

    def walk(t):
        off = c.gait(t, 0.62 if not si else 0.95, 0.07 if not si else 0.12, 0.035); c.r("spine05", y=3 * S_(t), z=5 * S_(t), x=4); c.r("spine01", z=-8 * S_(t), x=3); c.r("head", y=6 * S_(t, 1, .15), z=3 * S_(t))
        for s, sg in (("L", 1), ("R", -1)):
            c.r(f"upperarm01.{s}", x=-10 * sg * S_(t, 1, .02)); c.r(f"lowerarm01.{s}", x=-5 - 5 * sg * S_(t, 1, -.08))
        c.feet(off)
    c.clip("Walk", 36, walk, 2)

    if si:
        # Hunting, she drops to all fours.
        def run(t):
            off = c.gait(t, 1.35, 0.20, 0.0, 0.5); c.root(dz=-0.42 + 0.05 * S_(t, 2), dy=0.18, rx=32 + 4 * S_(t, 2, .1)); c.r("spine05", x=16, z=6 * S_(t)); c.r("spine03", x=16); c.r("spine01", x=10, z=-7 * S_(t)); c.r("neck01", x=-34); c.r("head", x=-42, y=8 * S_(t, 1, .2)); c.r("jaw", x=12)
            for s, ph in (("L", .5), ("R", 0)):
                p = (t + ph + .12) % 1.0; sh = arm.pose.bones[f"upperarm01.{s}"].head; sg = 1 if s == "L" else -1
                y, z = (-0.62 + 1.1 * p / .5, 0.06) if p < .5 else (0.48 - 1.1 * E_((p - .5) / .5), 0.06 + 0.24 * math.sin(math.pi * (p - .5) / .5)); K.reach(arm, s, Vector((sg * 0.30, sh.y + y, z)), (0.7 * sg, 0.8, 0.5)); K.aim(arm, f"wrist.{s}", (0.05 * sg, -1, -0.25))
            c.feet(off)
        c.clip("Run", 20, run, 1)
    else:
        def run(t):
            off = c.gait(t, 1.15, 0.17, 0.05, 0.45); c.r("spine05", x=11, z=8 * S_(t)); c.r("spine03", x=8); c.r("spine01", z=-10 * S_(t), x=4); c.r("neck01", x=-10); c.r("head", x=-12, y=11 * S_(t, 2, .1)); c.r("jaw", x=9 + 5 * S_(t, 2))
            for s, sg in (("L", 1), ("R", -1)):
                if not mu:
                    c.r(f"upperarm01.{s}", x=-72 - 9 * sg * S_(t), z=-6 * sg); c.r(f"lowerarm01.{s}", x=-6 - 9 * S_(t, 2, .2 * sg)); c.r(f"wrist.{s}", x=-24)
            c.feet(off)
        c.clip("Run", 22, run, 1)

    def attack(t):
        w = P_(t, (0, 0), (.30, -1), (.48, 1.25), (.62, 1), (1, 0)); c.root(dy=-0.16 * max(0, w)); c.r("spine05", x=8 * w); c.r("spine03", x=11 * w, z=-14 * w); c.r("spine01", x=8 * w); c.r("neck01", x=-6 * w); c.r("head", x=-10 * w); c.r("jaw", x=16 * max(0, w))
        c.r("upperarm01.R", x=-55 - 52 * w + 55 * (1 - abs(w)) * (1 if t > .7 or t < .1 else 0) * 1.0); c.r("upperarm01.L", x=-40 * abs(w)); c.r("lowerarm01.R", x=-30 + 24 * w); c.r("lowerarm01.L", x=-20 * abs(w)); c.feet(plant)
    c.clip("Attack", 30, attack, 1, False)

    def stagger(t):
        k = P_(t, (0, 0), (.12, 1), (.45, .8), (1, 0)); q = k * S_(t, 7) * 5; c.root(dy=0.16 * k, dz=-0.05 * k); c.r("spine05", x=-12 * k); c.r("spine03", x=-14 * k, z=q); c.r("spine01", x=-10 * k); c.r("head", x=-24 * k, y=q * 3); c.r("jaw", x=14 * k)
        for s, sg in (("L", 1), ("R", -1)):
            c.r(f"upperarm01.{s}", x=-26 * k + q, y=-34 * k * sg)
        c.feet(plant)
    c.clip("Stagger", 36, stagger, 2, False)

    def death(t):
        a = P_(t, (0, 0), (.38, 1), (1, 1)); b = P_(t, (0, 0), (.38, 0), (.72, 1), (1, 1)); L = c.ank["L"].z; hip = arm.data.bones["upperleg01.L"].head_local.z
        c.root(dz=-(hip - 0.52) * a - 0.33 * b, dy=-0.12 * a - 0.55 * b, rx=66 * b); c.r("spine05", x=10 * a); c.r("spine03", x=12 * a); c.r("head", x=22 * a - 10 * b, y=22 * b)
        for s, sg in (("L", 1), ("R", -1)):
            K.aim(arm, f"upperleg01.{s}", Vector((0.12 * sg, -0.05 - 0.72 * a * (1 - b), -1 + 0.35 * a + 0.9 * b * 0.55)).lerp(Vector((0.12 * sg, 0.9, -0.28)), b)); K.aim(arm, f"lowerleg01.{s}", Vector((0, 0.1, -1)).lerp(Vector((0.05 * sg, 1, -0.12)), a)); K.aim(arm, f"foot.{s}", Vector((0, -1, -.5)).lerp(Vector((0, 0.8, -0.5)), a)); c.r(f"upperarm01.{s}", x=-34 * b, y=-24 * a * sg)
    c.clip("Death", 54, death, 2, False)

    def wail(t):
        c.root(dz=0.0); k = 1 + .12 * S_(t, 9); c.r("spine05", x=-6); c.r("spine03", x=-9 * k); c.r("spine01", x=-8, z=6 * S_(t, 2)); c.r("neck01", x=-8 * k, z=8 * S_(t, 1)); c.r("head", x=-16 * k, z=16 * S_(t, 1)); c.r("jaw", x=17 * k); c.feet(plant)
    c.clip("Wail", 60, wail, 2)


def kneel_clips(arm):
    c = Clips(arm)

    def sway(t):
        c.r("spine05", y=7 * S_(t), x=1.5 * S_(t, 2)); c.r("spine03", y=4 * S_(t)); c.r("spine01", y=2 * S_(t, 1, -.03)); c.r("neck01", y=-4 * S_(t, 1, -.05)); c.r("head", y=-3 * S_(t, 1, -.08), x=2 * S_(t, 2)); hands(1)

    def hands(k):
        for s, sg in (("L", 1), ("R", -1)):
            K.reach(arm, s, c.wri[s], (0.9 * sg, 0.45, -0.1)); K.aim(arm, f"wrist.{s}", c.B[f"wrist.{s}"].tail_local - c.B[f"wrist.{s}"].head_local)
    c.clip("Idle", 96, sway, 3)

    def stop(t):
        k = P_(t, (0, 0), (.10, 0), (.16, 1), (1, 1)); c.r("spine03", x=-10 * k); c.r("spine01", x=-8 * k); c.r("neck01", x=-10 * k); c.r("head", x=-14 * k, y=9 * k); c.r("jaw", x=P_(t, (0, 0), (.45, 0), (.8, 18), (1, 16))); hands(1)
    c.clip("Listen", 60, stop, 2, False)

    def clap(t):
        o = max(0, S_(t)) ** 0.6; c.r("spine05", x=4 + 2 * o); c.r("head", x=-10, y=6)
        for s, sg in (("L", 1), ("R", -1)):
            K.reach(arm, s, Vector((sg * (0.055 + 0.20 * o), c.B["spine01"].head_local.y - 0.30, c.B["spine01"].head_local.z - 0.04)), (0.9 * sg, 0.3, -0.5)); K.aim(arm, f"wrist.{s}", (-0.15 * sg, -0.9, 0.35)); K.curl(arm, s, 0.05, 0.1)
    c.clip("Clap", 24, clap, 1)

    def hit(t):
        k = P_(t, (0, 0), (.12, 1), (.5, .7), (1, 0)); c.r("spine05", x=-8 * k); c.r("spine03", x=-14 * k, z=6 * k * S_(t, 6)); c.r("head", x=-26 * k); c.r("jaw", x=12 * k); hands(1)
    c.clip("Stagger", 36, hit, 2, False)

    def death(t):
        k = P_(t, (0, 0), (.6, 1), (1, 1)); c.r("spine05", x=34 * k, y=26 * k); c.r("spine03", x=24 * k, y=16 * k); c.r("spine01", x=16 * k); c.r("neck01", x=14 * k); c.r("head", x=22 * k, y=24 * k)
        for s in "LR":
            c.r(f"upperarm01.{s}", x=-30 * k)
    c.clip("Death", 48, death, 2, False)


def export(path):
    for o in bpy.data.objects:
        for m in o.modifiers:
            m.show_viewport = True
    bpy.context.scene.render.fps = 30; bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.fbx(filepath=path, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.4, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", path_mode="STRIP", mesh_smooth_type="FACE", use_armature_deform_only=False)


if __name__ == "__main__":
    src, name, out = sys.argv[1:4]; size = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
    bpy.ops.wm.open_mainfile(filepath=src); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; kneel = "Kneel" in name
    ms = finalize(arm, kneel); print("finalized", {kind(o): len(o.data.polygons) for o in ms}, flush=True)
    bake(ms, name, os.path.join(out, "Textures"), size); print("baked", flush=True)
    for o in ms:
        if kind(o) in ("Shemagh", "Hair", "Beard", "Moustache", "Abaya", "Bisht", "Farwa", "Dress", "Thobe"):
            double_sided(o)
    for o in ms:
        o.name = o.data.name = f"{name}_{kind(o)}"
    kneel_clips(arm) if kneel else stand_clips(arm, name); print("clips", [a.name for a in bpy.data.actions], flush=True)
    arm.name = name; export(os.path.join(out, name + ".fbx")); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(src), "game_" + name + ".blend")); print("ok", os.path.getsize(os.path.join(out, name + ".fbx")) // 1024, "KB")
