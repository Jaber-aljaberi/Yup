"""The cast of "الدحل" (AD-DAHL). Run:  python characters.py <name> <outdir> [--draft]"""
import os
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human as H, garments as C, mats as M, scene as S
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------- posing

def rot(arm, bone, x=0, y=0, z=0):
    """Rotate a pose bone about its head in armature axes (degrees). +x leans forward/legs back."""
    bones = [bone.replace(".*", s) for s in (".L", ".R")] if ".*" in bone else [bone]
    for b in bones:
        sg = -1 if (".*" in bone and b.endswith(".R")) else 1
        pb = arm.pose.bones[b]
        bpy.context.view_layer.update()
        R = Euler((math.radians(x), math.radians(y * sg), math.radians(z * sg)), "XYZ").to_matrix().to_4x4()
        h = Matrix.Translation(pb.head)
        pb.matrix = h @ R @ h.inverted() @ pb.matrix
    bpy.context.view_layer.update()


def aim(arm, bone, direction, roll=None):
    """Point a pose bone along a direction (armature space)."""
    pb = arm.pose.bones[bone]
    bpy.context.view_layer.update()
    q = (pb.tail - pb.head).rotation_difference(Vector(direction))
    h = Matrix.Translation(pb.head)
    pb.matrix = h @ q.to_matrix().to_4x4() @ h.inverted() @ pb.matrix
    bpy.context.view_layer.update()


def reach(arm, side, target, pole, chain=("upperarm01", "lowerarm01")):
    """Analytic two-bone reach."""
    a, b = (arm.pose.bones[f"{c}.{side}"] for c in chain)
    bpy.context.view_layer.update()
    A = a.head.copy(); l1 = (b.head - a.head).length; l2 = (b.tail - b.head).length
    T = Vector(target); d = min((T - A).length, (l1 + l2) * 0.998); u = (T - A).normalized()
    p = Vector(pole) - u * Vector(pole).dot(u); p.normalize()
    ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); ca = max(-1, min(1, ca))
    el = A + u * l1 * ca + p * l1 * math.sqrt(1 - ca * ca)
    aim(arm, a.name, el - A); aim(arm, b.name, (A + u * d) - el)


def curl(arm, side, amount, thumb=0.4, spread=0):
    for i in range(1, 6):
        for j in range(1, 4):
            pb = arm.pose.bones[f"finger{i}-{j}.{side}"]
            k = amount[i - 1] if isinstance(amount, (list, tuple)) else (thumb if i == 1 else amount)
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, 0, 0)
            bpy.context.view_layer.update()
            # Curl around the axis perpendicular to finger and palm.
            w = arm.pose.bones[f"wrist.{side}"]
            f = (pb.tail - pb.head).normalized()
            idx, pk = arm.pose.bones[f"finger2-1.{side}"].head, arm.pose.bones[f"finger5-1.{side}"].head
            ax = (pk - idx).normalized() * (1 if side == "L" else 1)
            if i == 1:
                ax = (ax + f.cross(ax)).normalized()
            palm = (idx - w.head).cross(pk - w.head).normalized() * (1 if side == "L" else -1)
            sgn = 1 if (Matrix.Rotation(0.2, 3, ax) @ f).dot(palm) < f.dot(palm) else -1
            h = Matrix.Translation(pb.head)
            pb.matrix = h @ Matrix.Rotation(sgn * k * 1.2, 4, ax) @ h.inverted() @ pb.matrix
            bpy.context.view_layer.update()


def key(arm, frame):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        pb.keyframe_insert("scale", frame=frame)


def clear(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def drop_to_floor(arm, body, z=0.0):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    e = body.evaluated_get(dg); lo = min((e.matrix_world @ v.co).z for v in e.data.vertices)
    arm.pose.bones["root"].matrix = Matrix.Translation((0, 0, z - lo)) @ arm.pose.bones["root"].matrix
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- body parts

def jaw_break(h, deg=30, drop=0.25, forward=0.0):
    """Swing the jaw open past what a living face allows (MakeHuman space)."""
    W = h.weights()[:, H.KEEP.index("jaw")].copy()
    # Teeth and gums ride on rigid helper points; move them only as far as the lower lip itself moves.
    lip = h.joint("oris03.L____tail"); reg = h.a["regions"]
    near = (reg != 255) & (np.linalg.norm(h.p - lip, axis=1) < 0.12)
    W[reg == 255] *= np.median(W[near]) * 0.92
    j = h.joint("jaw____head")
    a = math.radians(deg) * W
    y, z = h.p[:, 1] - j[1], h.p[:, 2] - j[2]
    h.p[:, 1] = j[1] + y * np.cos(a) - z * np.sin(a) - drop * W
    h.p[:, 2] = j[2] + y * np.sin(a) + z * np.cos(a) + forward * W


def sink_eyes(h, depth=0.12, opening=0.07):
    """Hollow the sockets."""
    for s in "LR":
        c = h.joint(f"eye.{s}____head")
        d = np.linalg.norm((h.p - c) * np.array([1.0, 1.25, 0.55]), axis=1)
        k = np.clip(1 - d / 0.34, 0, 1) ** 1.5
        h.p[:, 2] -= depth * k
        # Pull the lids back from the hole.
        v = (h.p - c)[:, :2]; rr = np.linalg.norm(v, axis=1) + 1e-6
        g = np.exp(-((rr - 0.10) / 0.10) ** 2) * (np.abs(h.p[:, 2] - c[2]) < 0.5) * opening
        h.p[:, 0] += v[:, 0] / rr * g * 0.55; h.p[:, 1] += v[:, 1] / rr * g


def person(name, h, skin, teeth=True, tongue=True, eyes="eyes_darkbrown.png", brows=None, brow_color=None, extra=()):
    fl = H.floor_of(h)
    arm = H.armature(h, name, fl)
    body, _ = H.mesh_object(name + "_Body", h.body(), fl, H.visible_body_faces(h))
    body.data.materials.append(skin); H.bind(body, arm)
    parts = {"body": body}
    if teeth:
        o, _ = H.mesh_object(name + "_Teeth", h.proxy("proxies/teeth_teeth_shape03.pack"), fl)
        o.data.materials.append(M.teeth(H.img("teeth_teeth_shape03.png"))); H.bind(o, arm); parts["teeth"] = o
    if tongue:
        o, _ = H.mesh_object(name + "_Tongue", h.proxy("proxies/tongue_tongue01.pack"), fl)
        o.data.materials.append(M.flat("Tongue", (0.05, 0.016, 0.016), 0.35)); H.bind(o, arm); parts["tongue"] = o
    if eyes:
        o, _ = H.mesh_object(name + "_Eyes", h.proxy("proxies/eyes_high-poly.pack"), fl)
        if isinstance(eyes, str):
            g = M.G("Eyes"); o.data.materials.append(g.out(Base_Color=g.image(H.img(eyes)), Roughness=0.08))
        else:
            o.data.materials.append(eyes)
        H.bind(o, arm); parts["eyes"] = o
    if brows:
        o, _ = H.mesh_object(name + "_Brows", h.proxy(f"proxies/eyebrows_{brows}.pack"), fl)
        g = M.G("Brows"); im = H.img(f"eyebrows_{brows}.png")
        g.out(Base_Color=brow_color or g.image(im), Alpha=g.image(im, alpha=True), Roughness=0.9)
        o.data.materials.append(g.m); H.bind(o, arm); parts["brows"] = o
    return arm, parts, fl


def dark_sockets(h, arm, fl, r=0.0165, mat=None):
    """Something black and wet at the back of each empty socket."""
    obs = []
    for s in "LR":
        c = H.to_blender(h.joint(f"eye.{s}____head")); c[2] -= fl
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r, location=(c[0], c[1] + 0.012, c[2]))
        o = bpy.context.object; o.name = f"Socket_{s}"; bpy.ops.object.shade_smooth()
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
        g = o.vertex_groups.new(name="head"); g.add(range(len(o.data.vertices)), 1, "REPLACE")
        o.data.materials.append(mat or M.flat("Void", (0.002, 0.002, 0.002), 0.25)); H.bind(o, arm); obs.append(o)
    return obs


def mouth_threads(body, arm, h, fl, n=3, seed=3, mat=None):
    """Strings of torn skin still tying the jaws together at the corners of the mouth."""
    rng = np.random.default_rng(seed)
    P = lambda k: Vector(H.to_blender(h.joint(k))) - Vector((0, 0, fl))
    up, lo = sorted((P("oris03.L____tail"), P("oris07.L____tail")), key=lambda v: -v.z)
    w = abs(up.x) + 0.012
    bm_objs = []
    cu = bpy.data.curves.new("Threads", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0007; cu.resolution_u = 6; cu.bevel_resolution = 2
    for sx in (-1, 1):
        for i in range(n):
            x = sx * (w - 0.004 * i + rng.uniform(-0.002, 0.002)); y = up.y + 0.012 - 0.003 * i
            a = Vector((x, y, up.z + 0.002)); b = Vector((x * 0.92, y + 0.004, lo.z + 0.008))
            s = cu.splines.new("BEZIER"); s.bezier_points.add(2)
            for bp, co, r in zip(s.bezier_points, (a, a.lerp(b, 0.5) + Vector((rng.uniform(-.008, .008), rng.uniform(0, .01), rng.uniform(-.006, .006))), b), (1.8, rng.uniform(0.3, 0.7), 1.8)):
                bp.co = co; bp.radius = r; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = C.link(bpy.data.objects.new("Threads", cu))
    C.activate(o); bpy.ops.object.convert(target="MESH"); o = bpy.context.object
    gh, gj = o.vertex_groups.new(name="head"), o.vertex_groups.new(name="jaw")
    for v in o.data.vertices:
        k = min(1, max(0, (up.z - v.co.z) / max(1e-4, up.z - lo.z)))
        gh.add([v.index], 1 - k, "REPLACE"); gj.add([v.index], k, "REPLACE")
    if mat:
        o.data.materials.append(mat)
    H.bind(o, arm)
    return o


def head_shape(arm, body):
    """Crown centre and radii at the agal line, measured on the evaluated (posed) head."""
    dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg)
    hd = arm.pose.bones["head"]
    co = np.array([(e.matrix_world @ v.co)[:] for v in e.data.vertices])
    w = C.group_weights(body, ["head"]) > 0.8
    return co[w]


def put_shemagh(arm, body, colliders, mat, agal_mat, frames=40, size=1.55, tilt=0.0, fwd=0.0, agal_on=True, slip=0.0, res=0.016):
    head = head_shape(arm, body)
    top = head[:, 2].max(); cy = (head[head[:, 2] > top - 0.10][:, 1].min() + head[head[:, 2] > top - 0.10][:, 1].max()) / 2
    cx = head[head[:, 2] > top - 0.05][:, 0].mean()
    front = head[head[:, 2] > top - 0.09][:, 1].min()
    sh = C.shemagh(size, res)
    sh.data.transform(Matrix.Translation((cx, front - 0.035 + fwd, top + 0.012)) @ Matrix.Rotation(tilt, 4, "X"))
    # Hold the crown while the rest falls.
    C.pin_group(sh, lambda p: 1.0 if (Vector((p.x - cx, p.y - cy)).length < 0.045) else 0)
    C.drape(sh, colliders, frames, mass=0.2, bend=0.6, tension=14, pin="pin", quality=6, thick=0.005, damping=1.5)
    sh.data.materials.append(mat)
    ag = None
    if agal_on:
        band = head[(head[:, 2] < top - 0.045) & (head[:, 2] > top - 0.075)]
        rx, ry = (band[:, 0].max() - band[:, 0].min()) / 2 + 0.011, (band[:, 1].max() - band[:, 1].min()) / 2 + 0.013
        ag = C.agal((cx, (band[:, 1].max() + band[:, 1].min()) / 2, top - 0.055 - slip), rx, ry, math.radians(-9))
        ag.data.materials.append(agal_mat)
    return sh, ag


def cull_hidden(body, arm, keep=("head", "jaw", "neck01", "eye.L", "eye.R"), forearm=0.45, shin=0.75):
    """Delete skin that the clothes always cover, so nothing can poke through."""
    import bmesh
    w = C.group_weights(body, [k for k in keep if k in body.vertex_groups])
    hands = C.group_weights(body, [g.name for g in body.vertex_groups if g.name.startswith(("wrist", "finger", "foot", "toe"))])
    B = arm.data.bones
    def shown(v):
        if w[v.index] > 0.12 or hands[v.index] > 0.02:
            return True
        for sd in "LR":
            for bone, k in ((f"lowerarm01.{sd}", forearm), (f"lowerleg01.{sd}", shin)):
                b = B[bone]; d = b.tail_local - b.head_local
                t = (v.co - b.head_local).dot(d) / d.length_squared
                if t > k and (v.co - b.head_local - d * t).length < 0.12:
                    return True
        return False
    bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
    dead = [v for v in bm.verts if not shown(body.data.vertices[v.index])]
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    bm.to_mesh(body.data); bm.free()


def parent_to_bone(ob, arm, bone):
    ob.vertex_groups.clear()
    g = ob.vertex_groups.new(name=bone); g.add(range(len(ob.data.vertices)), 1, "REPLACE")


# ---------------------------------------------------------------- الرديد

def collar(arm):
    """Pin function: the collar and the shoulder yoke stay put, everything else hangs."""
    n = arm.data.bones["neck01"].head_local; sh = arm.data.bones["upperarm01.L"].head_local
    def f(c):
        yoke = n.z + (sh.z - n.z) * min(1, abs(c.x) / abs(sh.x))
        return max(0, min(1, (c.z - yoke + 0.03) / 0.03)) if abs(c.x) < abs(sh.x) * 1.02 else 0
    return f


def make_radeed(kneel=True, seed=1, frames=60):
    h = H.Human("male", "old", "min", "min", mods={
        "head/head-fat-decr": 0.8, "cheek/lr-cheek-volume-decr": 1.0, "cheek/lr-cheek-bones-incr": 0.8, "nose/nose-hump-incr": 0.5,
        "chin/chin-jaw-drop-incr": 0.5, "neck/neck-scale-horiz-decr": 0.3, "expr/eyebrows-left-inner-up": 0.8, "expr/eyebrows-right-inner-up": 0.8,
        "expr/mouth-open": 0.8, "expr/eye-left-opened-up": 1.0, "expr/eye-right-opened-up": 1.0})
    jaw_break(h, 24, 0.28); sink_eyes(h, 0.16)
    skin = M.dead_skin(H.img("skin_old_caucasian_male_bare.jpg"), pallor=0.9, clay=0.24)
    arm, p, fl = person("Radeed", h, skin, eyes=None, tongue=False)
    dark_sockets(h, arm, fl)
    mouth_threads(p["body"], arm, h, fl, mat=skin)
    th = C.thobe(p["body"], arm)
    th.data.materials.append(M.fabric("ThobeOld", (0.62, 0.56, 0.45), dirty=0.95, hem=0.5, blood=0.0))
    clear(arm); key(arm, 1)
    pose_kneel(arm, p["body"], seed) if kneel else pose_stand(arm, p["body"])
    key(arm, 32)
    pin = C.pin_group(th, collar(arm)).name
    # The collar follows the body while the rest is simulated through the motion.
    C.transfer_weights_collar(p["body"], th, pin, arm)
    ground = floor_plane()
    C.drape(th, [p["body"], ground], frames, mass=0.3, bend=0.08, tension=10, pin=pin, quality=7, thick=0.005)
    sh, ag = put_shemagh(arm, p["body"], [p["body"], th], SHEMAGH(), AGAL(), slip=0.004)
    ground.hide_render = True
    return arm, p


_m = {}


def SHEMAGH():
    if "s" not in _m or not _valid(_m["s"]):
        _m["s"] = M.fabric("Shemagh", (1, 1, 1), dirty=0.75, hem=-5, image=M.shemagh_image(), uvscale=9.0)
    return _m["s"]


def AGAL():
    if "a" not in _m or not _valid(_m["a"]):
        g = M.G("Agal"); v = g.coord()
        _m["a"] = g.out(Base_Color=(0.012, 0.011, 0.012), Roughness=0.75, Normal=g.bump(g.noise(v, 220, 3), 0.7, 0.002))
    return _m["a"]


def _valid(m):
    try:
        return bool(m.name)
    except ReferenceError:
        return False


def floor_plane(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, z))
    return bpy.context.object


def pose_stand(arm, body):
    """A body that has forgotten how to stand: weight hanging from the shoulders."""
    rot(arm, "spine05", x=6); rot(arm, "spine03", x=10, y=2); rot(arm, "spine01", x=9)
    rot(arm, "neck01", x=8); rot(arm, "head", x=-20, y=7)
    for s, sg in (("L", 1), ("R", -1)):
        aim(arm, f"upperleg01.{s}", (0.07 * sg, -0.05, -1)); aim(arm, f"lowerleg01.{s}", (0.0, 0.10, -1))
        aim(arm, f"foot.{s}", (0.16 * sg, -1, -0.52)); aim(arm, f"toe1-1.{s}", (0.16 * sg, -1, 0))
        aim(arm, f"upperarm01.{s}", (0.22 * sg, -0.10, -1)); aim(arm, f"lowerarm01.{s}", (0.06 * sg, -0.30, -1)); aim(arm, f"wrist.{s}", (0.0, -0.28, -1)); curl(arm, s, 0.3, 0.15)
    drop_to_floor(arm, body)


def pose_kneel(arm, body, seed=1):
    """Sitting back on the heels, hands on the thighs: how a samri row sits."""
    r = np.random.default_rng(seed)
    rot(arm, "upperleg01.*", x=-78, y=0, z=0)
    for s, sg in (("L", 1), ("R", -1)):
        k = arm.pose.bones[f"upperleg01.{s}"]
        aim(arm, k.name, (0.16 * sg, -1, -0.16))
        aim(arm, f"lowerleg01.{s}", (-0.10 * sg, 1, -0.10))
        aim(arm, f"foot.{s}", (-0.06 * sg, 0.9, -0.30)); aim(arm, f"toe1-1.{s}", (-0.06 * sg, 0.9, 0.05))
    rot(arm, "spine05", x=8); rot(arm, "spine03", x=10, z=r.uniform(-5, 5)); rot(arm, "spine01", x=8)
    rot(arm, "neck01", x=6); rot(arm, "head", x=-24, y=r.uniform(-9, 9), z=r.uniform(-8, 8))
    for s, sg in (("L", 1), ("R", -1)):
        kn = arm.pose.bones[f"lowerleg01.{s}"].head; hp = arm.pose.bones[f"upperleg01.{s}"].head
        t = hp.lerp(kn, 0.62) + Vector((0.01 * sg, 0.0, 0.105))
        reach(arm, s, t, (0.9 * sg, 0.45, -0.1))
        aim(arm, f"wrist.{s}", (-0.12 * sg, -1, -0.12))
        curl(arm, s, 0.22, 0.1)
    drop_to_floor(arm, body)


def tatter(ob, z0, depth, seed=0, freq=9.0):
    """Tear a hem: eat upward from the edge following noise."""
    import bmesh
    from mathutils import noise
    bm = bmesh.new(); bm.from_mesh(ob.data)
    dead = []
    for f in bm.faces:
        c = f.calc_center_median()
        a = math.atan2(c.y, c.x)
        n = noise.fractal(Vector((math.cos(a) * freq * 0.3, math.sin(a) * freq * 0.3, seed)), 0.8, 2.2, 4) * 0.5 + 0.5
        if c.z < z0 + depth * max(0, n - 0.15) * 1.6:
            dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(ob.data); bm.free(); C.largest_island(ob)


def strand_image(color=(0.012, 0.010, 0.010), size=256, seed=2, density=46, tip=0.35):
    r = np.random.default_rng(seed)
    a = np.zeros((size, size, 4)); a[..., :3] = np.power(np.array(color), 1 / 2.2)
    y = np.linspace(0, 1, size)
    for _ in range(density):
        x0 = r.uniform(0.04, 0.96); end = 1 - r.uniform(0, tip) ** 1.4; am, ph, fr = r.uniform(0, 0.03), r.uniform(0, 6), r.uniform(1, 4)
        w = r.uniform(0.6, 1.6); sh = r.uniform(0.55, 1.7)
        for j in range(size):
            if y[j] > end:
                break
            x = (x0 + am * math.sin(ph + fr * y[j] * 6)) * size
            for i in range(max(0, int(x - 3)), min(size, int(x + 4))):
                k = max(0, 1 - abs(i - x) / w)
                if k > a[j, i, 3]:
                    a[j, i, 3] = k; a[j, i, :3] = np.clip(np.power(np.array(color), 1 / 2.2) * sh, 0, 1)
    return M.np_image("Strands", a)


def hair_material(color=(0.012, 0.010, 0.010), rough=0.42, **k):
    g = M.G("Hair"); im = strand_image(color, **k)
    uv = g.n("TexCoord").outputs["UV"]
    return g.out(Base_Color=g.image(im, uv), Alpha=g.image(im, uv, alpha=True), Roughness=rough)


def hair_cards(arm, body, mat, n=240, length=0.8, width=0.022, seg=14, seed=4, where=None, lift=0.02, colliders=(), jitter=0.35, out=0.0, bone="head", steps=26, gravity=1.0, curl_amp=0.0, part=0.0, any_bone=False, name="Hair"):
    """Hair as textured ribbons grown from the scalp and settled under gravity against the body."""
    from mathutils.bvhtree import BVHTree
    r = np.random.default_rng(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    bv = [BVHTree.FromObject(o, dg) for o in (body, *colliders)]
    e = body.evaluated_get(dg); me = e.data
    w = C.group_weights(body, [bone])
    hc = Vector(np.mean(head_shape(arm, body), axis=0))
    # Choose growth areas on the unposed head so they do not depend on how it is tilted.
    rest = body.data; hr = np.array([v.co[:] for v in rest.vertices])[C.group_weights(body, ["head"]) > 0.8].mean(0); hr = Vector(hr)
    cand = [p for p in me.polygons if (any_bone or w[p.vertices[0]] > 0.75) and where(rest.polygons[p.index].center, rest.polygons[p.index].normal, hr)]
    area = np.array([p.area for p in cand]); pick = r.choice(len(cand), n, p=area / area.sum())
    import bmesh
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    for idx in pick:
        wide = r.uniform(-0.05, 0.02)
        p = cand[idx]; L = length * r.uniform(1 - jitter, 1 + jitter * 0.4); ds = L / seg
        d = (p.normal + Vector(r.normal(0, 0.25, 3)) + Vector((0, 0, -0.3))).normalized()
        P = [p.center + d * ds * i for i in range(seg + 1)]
        for _ in range(steps):
            for i in range(1, seg + 1):
                P[i] = P[i] + Vector((0, 0, -0.022 * gravity))
                if part and i < seg * 0.5 and abs(P[i].x - hc.x) < 0.075 + wide:
                    P[i].x += math.copysign(part, p.center.x - hc.x)
            for i in range(1, seg + 1):
                v = P[i] - P[i - 1]
                if i == 1:
                    v = v.lerp(p.normal * v.length, 0.5)
                P[i] = P[i - 1] + v.normalized() * ds
                for b in bv:
                    co, no, _, dist = b.find_nearest(P[i], 0.08)
                    if co is not None:
                        s = (P[i] - co).dot(no); m = lift * (0.35 + 0.65 * min(1, i / 3))
                        if s < m:
                            P[i] = co + no * m
        if curl_amp:
            ph = r.uniform(0, 6)
            for i in range(1, seg + 1):
                P[i] += Vector((math.sin(ph + i * 1.7), math.cos(ph + i * 1.3), 0)) * curl_amp * i / seg
        side = None; prev = None
        yaw = r.uniform(-0.7, 0.7)
        for i in range(seg + 1):
            t = (P[min(seg, i + 1)] - P[max(0, i - 1)]).normalized()
            outv = (P[i] - hc); outv.z = 0
            s = t.cross(outv).normalized() if t.cross(outv).length > 1e-4 else Vector((1, 0, 0))
            s = Matrix.Rotation(yaw, 3, t) @ s
            if side is not None and s.dot(side) < 0:
                s = -s
            side = s; hw = width * 0.5 * (1 - 0.35 * i / seg)
            row = (bm.verts.new(P[i] - s * hw), bm.verts.new(P[i] + s * hw))
            if prev:
                f = bm.faces.new((prev[0], prev[1], row[1], row[0])); f.smooth = True
                for l, (u, v) in zip(f.loops, ((0, (i - 1) / seg), (1, (i - 1) / seg), (1, i / seg), (0, i / seg))):
                    l[uvl].uv = (u, 1 - v)
            prev = row
    me2 = bpy.data.meshes.new(name); bm.to_mesh(me2); bm.free()
    o = C.link(bpy.data.objects.new(name, me2)); o.data.materials.append(mat)
    return o


# ---------------------------------------------------------------- السعلوّة

def pose_siluwa(arm):
    rot(arm, "spine05", x=18); rot(arm, "spine03", x=20, z=6); rot(arm, "spine01", x=18)
    rot(arm, "neck01", x=8); rot(arm, "head", x=-14, y=14)
    for s, sg in (("L", 1), ("R", -1)):
        aim(arm, f"upperleg01.{s}", (0.10 * sg, -0.22 if s == "L" else 0.02, -1)); aim(arm, f"lowerleg01.{s}", (0.02 * sg, 0.24, -1))
        aim(arm, f"foot.{s}", (0.12 * sg, -1, -0.55)); aim(arm, f"toe1-1.{s}", (0.1 * sg, -1, 0))
    aim(arm, "upperarm01.L", (0.32, -0.22, -1)); aim(arm, "lowerarm01.L", (0.10, -0.42, -1)); aim(arm, "wrist.L", (0.05, -0.25, -1))
    aim(arm, "upperarm01.R", (-0.38, -0.42, -0.9)); aim(arm, "lowerarm01.R", (0.02, -1.0, -0.42)); aim(arm, "wrist.R", (0.0, -1, 0.10))
    curl(arm, "L", 0.28, 0.15); curl(arm, "R", [0.1, 0.12, 0.2, 0.32, 0.42])


def siluwa_human():
    h = H.Human("female", "old", "min", "min", height=0.7, mods={
        "head/head-fat-decr": 1, "cheek/lr-cheek-volume-decr": 1, "cheek/lr-cheek-bones-incr": 1, "chin/chin-jaw-drop-incr": 0.8,
        "head/head-scale-vert-incr": 0.7, "expr/mouth-open": 0.5, "expr/eye-left-opened-up": 1, "expr/eye-right-opened-up": 1,
        "breast/female-old-minmuscle-minweight-mincup-minfirmness": 0.6})
    jaw_break(h, 14, 0.12); sink_eyes(h, 0.12, 0.05)
    h.stretch("neck01", "head____head", 1.7, 0.85)
    for s in "LR":
        h.stretch(f"upperarm01.{s}", f"lowerarm01.{s}____head", 1.55, 0.85)
        h.stretch(f"lowerarm01.{s}", f"wrist.{s}____head", 1.75, 0.8)
        for i in range(1, 6):
            for j in range(1, 4):
                b = f"finger{i}-{j}.{s}"; e = f"finger{i}-{j + 1}.{s}____head" if j < 3 else f"{b}____tail"
                h.stretch(b, e, 1.55 if i > 1 else 1.3, 0.88)
        h.stretch(f"upperleg01.{s}", f"lowerleg01.{s}____head", 1.28, 0.9)
        h.stretch(f"lowerleg01.{s}", f"foot.{s}____head", 1.3, 0.9)
    return h


def siluwa_hair(arm, body):
    top = max(v.co.z for v in body.data.vertices)
    return hair_cards(arm, body, hair_material((0.006, 0.005, 0.006), 0.38, density=20, tip=0.7), n=800, length=1.0, width=0.02, seg=20, lift=0.010, jitter=0.55,
                      where=lambda c, n, hc: c.z > top - 0.055 and c.y < hc.y + 0.10, steps=34, part=0.013, curl_amp=0.03)


def make_siluwa(frames=70):
    h = siluwa_human()
    skin = M.dead_skin(H.img("skin_old_caucasian_female_bare.jpg"), pallor=1.0, clay=0.04, tint=(0.36, 0.36, 0.39), wet=0.35)
    eye = M.flat("DeadEye", (0.62, 0.60, 0.54), 0.05)
    arm, p, fl = person("Siluwa", h, skin, eyes=eye)
    dress = C.thobe(p["body"], arm, hem=0.03, hem_r=(0.36, 0.30), cuff=0.06, offset=0.018, name="Dress")
    dress.data.materials.append(M.fabric("DressBlack", (0.014, 0.012, 0.014), dirt=(0.05, 0.036, 0.026), dirty=0.6, hem=0.2, rough=0.8))
    clear(arm); key(arm, 1); pose_siluwa(arm); drop_to_floor(arm, p["body"]); key(arm, 34)
    pin = C.pin_group(dress, collar(arm)).name
    C.transfer_weights_collar(p["body"], dress, pin, arm)
    ground = floor_plane()
    C.drape(dress, [p["body"], ground], frames, mass=0.3, bend=0.06, pin=pin, thick=0.005)
    tatter(dress, 0.02, 0.55, 3)
    hd = head_shape(arm, p["body"]); top = hd[:, 2].max(); cx, cy = hd[hd[:, 2] > top - 0.06][:, 0].mean(), hd[hd[:, 2] > top - 0.06][:, 1].mean()
    # The black abaya worn from the crown of the head, the old way.
    ab = C.cloth_disc(1.55, 2.15, 0.036, "Abaya", half_front=-0.075)
    ab.data.transform(Matrix.Translation((cx, cy, top + 0.015)))
    C.pin_group(ab, lambda c: 1 if (Vector((c.x - cx, c.y - cy)).length < 0.07) else 0)
    C.drape(ab, [p["body"], dress, ground], 60, mass=0.25, bend=0.25, tension=10, pin="pin", thick=0.008, quality=6)
    ab.data.materials.append(M.fabric("AbayaBlack", (0.010, 0.009, 0.011), dirt=(0.05, 0.036, 0.026), dirty=0.5, hem=0.05, rough=0.62))
    tatter(ab, 0.02, 0.5, 8)
    siluwa_hair(arm, p["body"])
    ground.hide_render = True
    return arm, p


# ---------------------------------------------------------------- المنادي

def pose_munadi(arm):
    rot(arm, "spine03", x=-6); rot(arm, "spine01", x=-8); rot(arm, "neck01", x=-14); rot(arm, "head", x=-26)
    for s, sg in (("L", 1), ("R", -1)):
        aim(arm, f"upperleg01.{s}", (0.08 * sg, -0.02, -1)); aim(arm, f"lowerleg01.{s}", (0.0, 0.04, -1))
        aim(arm, f"foot.{s}", (0.2 * sg, -1, -0.5)); aim(arm, f"toe1-1.{s}", (0.2 * sg, -1, 0))
        n = arm.pose.bones["neck01"]; t = n.head.lerp(n.tail, 0.62) + Vector((0.085 * sg, -0.075, -0.02))
        reach(arm, s, t, (1.0 * sg, 0.1, -0.35)); aim(arm, f"wrist.{s}", (-0.45 * sg, 0.18, 0.75)); curl(arm, s, 0.45, 0.2)


def make_munadi(frames=65):
    h = H.Human("male", "old", "min", "min", height=0.9, mods={
        "head/head-fat-decr": 1, "cheek/lr-cheek-volume-decr": 1, "nose/nose-hump-incr": 0.7, "head/head-scale-vert-incr": 0.5,
        "expr/mouth-open": 1.0, "expr/eyebrows-left-inner-up": 1, "expr/eyebrows-right-inner-up": 1, "expr/eye-left-closure": 1, "expr/eye-right-closure": 1})
    jaw_break(h, 34, 0.75); h.stretch("neck01", "head____head", 3.2, 0.8)
    skin = M.dead_skin(H.img("skin_old_caucasian_male_bare.jpg"), pallor=0.95, clay=0.16, tint=(0.40, 0.33, 0.27))
    arm, p, fl = person("Munadi", h, skin, eyes=M.flat("DeadEye", (0.5, 0.48, 0.42), 0.1), tongue=False)
    mouth_threads(p["body"], arm, h, fl, n=4, mat=skin)
    th = C.thobe(p["body"], arm); th.data.materials.append(M.fabric("ThobeGrey", (0.42, 0.38, 0.31), dirty=0.9, hem=0.6, blood=0.7))
    clear(arm); key(arm, 1); pose_munadi(arm); drop_to_floor(arm, p["body"]); key(arm, 34)
    pin = C.pin_group(th, collar(arm)).name; C.transfer_weights_collar(p["body"], th, pin, arm)
    ground = floor_plane()
    C.drape(th, [p["body"], ground], frames, mass=0.3, bend=0.08, pin=pin, thick=0.005)
    tatter(th, 0.10, 0.25, 5)
    # A camel-hair bisht hanging from the shoulders.
    sh = arm.pose.bones["spine01"].tail
    b = C.cloth_disc(0.95, 1.55, 0.032, "Bisht", half_front=-0.02)
    b.data.transform(Matrix.Translation((0, sh.y + 0.03, sh.z + 0.10)))
    C.pin_group(b, lambda c: 1 if (abs(c.x) < 0.17 and c.y < sh.y + 0.10) else 0)
    C.bisect(b, (0, sh.y + 0.03, 0), (0, -1, 0))
    C.drape(b, [p["body"], th, ground], 55, mass=0.3, bend=0.3, pin="pin", thick=0.008, quality=6)
    b.data.materials.append(M.fabric("Bisht", (0.10, 0.055, 0.028), dirty=0.6, hem=0.4, rough=0.8)); tatter(b, 0.05, 0.35, 9)
    g = M.fabric("GhutraWhite", (0.55, 0.51, 0.43), dirty=0.8, hem=-5)
    put_shemagh(arm, p["body"], [p["body"], th, b], g, AGAL(), agal_on=False, tilt=0.0, frames=45)
    ground.hide_render = True
    return arm, p


# ---------------------------------------------------------------- جار الله

def pose_jarallah(arm):
    rot(arm, "spine05", x=5); rot(arm, "spine03", x=7); rot(arm, "spine01", x=7); rot(arm, "neck01", x=6); rot(arm, "head", x=-24, y=-3)
    for s, sg in (("L", 1), ("R", -1)):
        aim(arm, f"upperleg01.{s}", (0.10 * sg, -0.05, -1)); aim(arm, f"lowerleg01.{s}", (0.02 * sg, 0.08, -1))
        aim(arm, f"foot.{s}", (0.25 * sg, -1, -0.55)); aim(arm, f"toe1-1.{s}", (0.25 * sg, -1, 0))
        c = arm.pose.bones["spine01"].head
        reach(arm, s, Vector((0.205 * sg, c.y - 0.30, c.z - 0.25)), (0.7 * sg, 0.5, -0.8))
        aim(arm, f"wrist.{s}", (-0.30 * sg, -0.75, 0.32)); curl(arm, s, 0.75, 0.35)


def jarallah_beard(arm, body, up, lo):
    white = hair_material((0.60, 0.58, 0.54), 0.6, seed=5, density=50, tip=0.6)
    lips = lambda c: abs(c.x) < 0.030 and lo.z - 0.009 < c.z < up.z + 0.004
    beard = lambda c, n, hc: c.z < up.z + 0.004 + max(0, abs(c.x) - 0.032) * 1.1 and c.z > lo.z - 0.075 and c.y < hc.y + 0.012 and not lips(c)
    stache = lambda c, n, hc: up.z + 0.003 < c.z < up.z + 0.015 and abs(c.x) < 0.030 and c.y < up.y + 0.02
    b = hair_cards(arm, body, white, n=1100, length=0.10, width=0.011, seg=6, lift=0.003, where=beard, bone="jaw", any_bone=True, steps=6, gravity=0.5, jitter=0.45, name="Beard", curl_amp=0.006)
    m = hair_cards(arm, body, white, n=150, length=0.032, width=0.007, seg=4, lift=0.002, where=stache, any_bone=True, steps=6, gravity=0.6, name="Moustache", part=0.0025)
    return b, m


def make_jarallah(frames=65):
    h = H.Human("male", "old", "average", "average", mods={
        "nose/nose-hump-incr": 0.6, "nose/nose-scale-horiz-incr": 0.25, "cheek/lr-cheek-volume-decr": 0.5, "eyes/lr-eye-bag-incr": 0.9,
        "expr/eyebrows-left-inner-up": 0.7, "expr/eyebrows-right-inner-up": 0.7, "expr/mouth-compression": 0.4, "head/head-fat-decr": 0.4})
    skin = M.living_skin(H.img("skin_old_caucasian_male.jpg"), 0.75)
    arm, p, fl = person("Jarallah", h, skin, brows="eyebrow012", brow_color=(0.55, 0.52, 0.48))
    th = C.thobe(p["body"], arm); th.data.materials.append(M.fabric("ThobeGrey2", (0.36, 0.34, 0.31), dirty=0.45, hem=0.35))
    clear(arm); key(arm, 1); pose_jarallah(arm); drop_to_floor(arm, p["body"]); key(arm, 34)
    pin = C.pin_group(th, collar(arm)).name; C.transfer_weights_collar(p["body"], th, pin, arm)
    ground = floor_plane()
    # The farwa: a heavy winter coat, open at the front.
    fw = C.thobe(p["body"], arm, hem=0.42, offset=0.05, hem_r=(0.36, 0.29), cuff=0.095, open_front=0.075, name="Farwa", voxel_size=0.018)
    pin2 = C.pin_group(fw, collar(arm)).name; C.transfer_weights_collar(p["body"], fw, pin2, arm)
    sc = bpy.context.scene; sc.frame_set(1)
    C.drape(th, [p["body"], ground], frames, mass=0.3, bend=0.08, pin=pin, thick=0.005)
    sc.frame_set(1)
    # Simulate the coat against a snapshot of the clothed body.
    C.drape(fw, [p["body"]], frames, mass=0.6, bend=3.0, tension=18, pin=pin2, thick=0.03)
    m = fw.modifiers.new("Sol", "SOLIDIFY"); m.thickness = 0.012; m.offset = 1; m.material_offset = 1; C.apply_mods(fw)
    fw.data.materials.clear()
    fw.data.materials.append(M.fabric("FarwaOuter", (0.050, 0.028, 0.017), dirt=(0.13, 0.10, 0.07), dirty=0.4, hem=0.45, rough=0.95, sheen=0.3))
    fw.data.materials.append(M.fabric("FarwaLining", (0.60, 0.53, 0.42), dirty=0.35, hem=0.1, rough=1.0))
    sh, ag = put_shemagh(arm, p["body"], [p["body"], fw], SHEMAGH(), AGAL())
    P = lambda k: Vector(H.to_blender(h.joint(k))) - Vector((0, 0, fl))
    jarallah_beard(arm, p["body"], *sorted((P("oris03.L____tail"), P("oris07.L____tail")), key=lambda v: -v.z))
    sign(arm, ["ارجع"])
    ground.hide_render = True
    return arm, p


def sign(arm, text=None):
    c = (arm.pose.bones["wrist.L"].tail + arm.pose.bones["wrist.R"].tail) / 2
    bpy.ops.mesh.primitive_cube_add(size=1, location=c + Vector((0, -0.035, 0.07))); o = bpy.context.object; o.name = "Cardboard"
    o.scale = (0.40, 0.006, 0.26); o.rotation_euler = (math.radians(-12), 0, math.radians(2))
    g = M.G("Card"); v = g.coord()
    g.out(Base_Color=g.mix(g.noise(v, 5), (0.26, 0.165, 0.09), (0.36, 0.25, 0.145)), Roughness=0.95); o.data.materials.append(g.m)
    if text and os.environ.get("FONTS"):
        bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.object; p.name = "CardText"; p.scale = (0.36, 0.225, 1); p.rotation_euler = (math.radians(78), 0, math.radians(2)); p.location = o.location + p.rotation_euler.to_matrix() @ Vector((0, 0, 0.0045))
        p.data.materials.append(M.decal("CardText", M.arabic_image(text, os.path.join(os.environ["FONTS"], "aref-ruqaa.ttf"), (1024, 640), 330, (0.012, 0.010, 0.010), 0.10, 4)))
    return o


BUILD = {"radeed_kneel": lambda: make_radeed(True), "radeed_stand": lambda: make_radeed(False), "siluwa": make_siluwa, "munadi": make_munadi, "jarallah": make_jarallah}
