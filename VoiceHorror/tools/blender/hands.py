"""Nayef's arms for the first-person view: real hands, a thobe sleeve with a French cuff, and the lantern he carries.
The armature's origin is the player's eye; it faces -Y (Blender) = +Z (Unity).
   python hands.py preview <outdir> [pose ...]
   python hands.py export <Assets/_Project/Art/Characters> [nobake]"""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human as H, garments as C, mats as M, scene as S, characters as K
from mathutils import Vector, Matrix

NAME = "NayefArms"
FINGERS = [f"finger{i}-{j}" for i in range(1, 6) for j in range(1, 4)]
SLEEVE_END = 0.90          # where along the forearm the cuff stops
rng = np.random.default_rng(7)


def V(right, up, fwd):
    """View space (metres from the eye) to Blender."""
    return Vector((-right, -fwd, up))


# ---------------------------------------------------------------- hand frames

class Frame:
    """d: wrist to knuckles, n: out of the palm, r: towards the thumb side."""

    def __init__(self, get, s):
        w, i, m, p = (get(b) for b in (f"wrist.{s}", f"finger2-1.{s}", f"finger3-1.{s}", f"finger5-1.{s}"))
        self.w = w; self.d = (m - w).normalized()
        n = (i - w).cross(p - w) * (-1 if s == "L" else 1)
        self.n = (n - self.d * n.dot(self.d)).normalized()
        self.r = self.d.cross(self.n); self.r *= 1 if self.r.dot(i - p) > 0 else -1

    def at(self, d, n, r):
        return self.w + self.vec(d, n, r)

    def vec(self, d, n, r):
        return self.d * d + self.n * n + self.r * r


def basis(d, n):
    d = Vector(d).normalized(); n = Vector(n); n = (n - d * n.dot(d)).normalized()
    return Matrix((d, n, d.cross(n))).transposed()


GRIP = {"L": (0.098, 0.027, 0.004), "R": (0.092, 0.033, 0.004)}     # centre of a held bar, in the hand's frame


def build():
    H.reset(); S.setup(800, 450, 16)
    h = H.Human("male", "young", "average", "average", mods={
        "armslegs/lr-hand-fingers-diameter-incr": 0.25, "armslegs/lr-lowerarm-muscle-incr": 0.5})
    arm = H.armature(h, NAME)
    # Only the forearms and hands are kept.
    face = h.a["faceVerts"].reshape(-1, 4); W = h.weights(); keep = np.zeros(len(h.p), bool); q = H.to_blender(h.p)
    for s in "LR":
        e, w = (np.array(H.to_blender(h.joint(f"{b}.{s}____head"))) for b in ("lowerarm01", "wrist"))
        t = (q - e) @ (w - e) / ((w - e) @ (w - e))
        mine = W[:, [i for i, b in enumerate(H.KEEP) if b.endswith("." + s) and b.startswith(("lowerarm", "wrist", "finger"))]].sum(1)
        keep |= (mine > 0.5) & (t > 0.72)
    ok = H.visible_body_faces(h) & keep[face].all(1)
    body, _ = H.mesh_object("Body", h.body(), 0.0, ok)
    names = {"lowerarm01", "wrist", *FINGERS}
    C.activate(arm); bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
    for b in list(eb):
        if b.name.split(".")[0] not in names:
            eb.remove(b)
    bpy.ops.object.mode_set(mode="OBJECT")
    for g in list(body.vertex_groups):
        if g.name not in arm.data.bones:
            body.vertex_groups.remove(g)
    m = body.modifiers.new("Sub", "SUBSURF"); m.levels = m.render_levels = 1; C.apply_mods(body)
    get = lambda n: arm.data.bones[n].head_local.copy(); fr = {s: Frame(get, s) for s in "LR"}
    knuckles(body, arm, fr)
    # Sockets: the held bar's centre, plus one marker along the bar and one along the hand, so no axis conversion matters.
    C.activate(arm); bpy.ops.object.mode_set(mode="EDIT"); eb = arm.data.edit_bones
    for s in "LR":
        g = fr[s].at(*GRIP[s])
        for n, off in (("grip", Vector()), ("grip_up", fr[s].r * 0.1), ("grip_fwd", fr[s].d * 0.1)):
            b = eb.new(f"{n}.{s}"); b.head = g + off; b.tail = b.head + Vector((0, 0, 0.02)); b.parent = eb[f"wrist.{s}" if n == "grip" else f"grip.{s}"]
    bpy.ops.object.mode_set(mode="OBJECT")
    body.data.materials.append(skin()); H.bind(body, arm)
    parts = [body]
    for s in "LR":
        parts += sleeve(arm, s)
    return arm, parts, fr


def body_normals(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("normal", a); return a.reshape(-1, 3)


def knuckles(body, arm, fr):
    """Paint where the skin folds over the back of each joint; the skin material turns it into creases and colour."""
    a = body.data.attributes.new("Fold", "FLOAT", "POINT"); red = body.data.attributes.new("Blood", "FLOAT", "POINT")
    co = np.array([v.co[:] for v in body.data.vertices]); f = np.zeros(len(co)); b = np.zeros(len(co))
    for s in "LR":
        n = np.array(fr[s].n)
        for i in range(2, 6):
            for j in (1, 2, 3):
                bn = arm.data.bones[f"finger{i}-{j}.{s}"]; c = np.array(bn.head_local); ax = np.array((bn.tail_local - bn.head_local).normalized())
                v = co - c; t = v @ ax; back = np.clip(-(v @ n) / 0.006, 0, 1); near = np.linalg.norm(v - np.outer(t, ax), axis=1) < (0.013 if j > 1 else 0.016)
                f = np.maximum(f, near * back * np.exp(-(t / (0.0065 if j == 2 else 0.0045)) ** 2) * (0.35 if j == 1 else 1))
                b = np.maximum(b, near * np.exp(-(t / 0.010) ** 2) * 0.7)
        for i in range(1, 6):
            tip = np.array(arm.data.bones[f"finger{i}-3.{s}"].tail_local); b = np.maximum(b, np.exp(-(np.linalg.norm(co - tip, axis=1) / 0.014) ** 2))
    # Tendons fan out from the wrist to the knuckles, and a couple of veins cross them.
    push = np.zeros(len(co))
    for s in "LR":
        n, r, w = np.array(fr[s].n), np.array(fr[s].r), np.array(fr[s].w); hand = np.array([sum(g.weight for g in v.groups if body.vertex_groups[g.group].name in (f"wrist.{s}", *(f"finger{i}-1.{s}" for i in range(2, 6)))) for v in body.data.vertices])
        lines = [(w + r * (0.004 * (3.5 - i)), np.array(arm.data.bones[f"finger{i}-1.{s}"].head_local), 0.0032, 0.0016) for i in range(2, 6)]
        k3, k4, k5 = (np.array(arm.data.bones[f"finger{i}-1.{s}"].head_local) for i in (3, 4, 5)); lines += [(w - r * 0.020, k4 * 0.6 + w * 0.4, 0.0018, 0.0010), (k4 * 0.6 + w * 0.4, (k3 + k4) / 2, 0.0018, 0.0009), (k4 * 0.6 + w * 0.4, (k4 + k5) / 2, 0.0018, 0.0009)]
        back = np.clip(-(body_normals(body) @ n) * 1.6, 0, 1) * hand
        for p0, p1, wide, high in lines:
            d = p1 - p0; L = np.linalg.norm(d); d = d / L; q = co - p0; t = q @ d; side = q - np.outer(t, d); side = np.linalg.norm(side - np.outer(side @ n, n), axis=1)
            push = np.maximum(push, high * np.exp(-(side / wide) ** 2) * np.clip(t / 0.02, 0, 1) * np.clip((L + 0.006 - t) / 0.012, 0, 1) * back)
        for i, v in enumerate(body.data.vertices):
            if push[i] > 1e-5 and hand[i] > 0:
                v.co -= Vector(n) * push[i]
        push[:] = 0
    a.data.foreach_set("value", f.astype(np.float32)); red.data.foreach_set("value", b.astype(np.float32))


# ---------------------------------------------------------------- materials

def skin():
    g = M.G("ArmSkin"); v = g.coord(); im = g.image(H.img("skin_young_caucasian_male.jpg"))
    fold = g.n("Attribute", attribute_name="Fold").outputs["Fac"]; blood = g.n("Attribute", attribute_name="Blood").outputs["Fac"]
    c = g.mix(0.72, im, g.mix(1.0, im, (0.60, 0.42, 0.30), "MULTIPLY"))
    c = g.mix(g.math("MULTIPLY", blood, 0.38), c, g.mix(1.0, c, (0.95, 0.60, 0.50), "MULTIPLY"))
    c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(v, 38, 6, 0.65), (0.45, 0.0), (0.75, 1.0)), 0.30), c, g.mix(1.0, c, (0.74, 0.60, 0.52), "MULTIPLY"))
    c = g.mix(g.math("MULTIPLY", fold, 0.35), c, g.mix(1.0, c, (0.62, 0.45, 0.38), "MULTIPLY"))
    # Skin grain: two scales of fine plates, plus wrinkles gathered on the joints.
    p1 = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=g.coord(warp=0.004), i_Scale=620.0).outputs[0], (0.0, 0.0), (0.10, 1.0))
    p2 = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=g.coord(warp=0.006), i_Scale=260.0).outputs[0], (0.0, 0.0), (0.05, 1.0))
    wr = g.noise(g.coord(scale=(1, 1, 1)), 330, 3, 0.6, 1.5)
    n = g.bump(p1, 0.30, 0.0007); n = g.bump(p2, 0.30, 0.0009, n); n = g.bump(g.noise(v, 55, 3, 0.5), 0.25, 0.003, n)
    n = g.bump(g.math("MULTIPLY", wr, fold), 0.50, 0.0020, n)
    m = g.out(Base_Color=c, Roughness=g.ramp(g.noise(v, 90, 4), (0.3, 0.50), (0.7, 0.66)), Normal=n)
    g.b.inputs["Subsurface Weight"].default_value = 0.12; g.b.inputs["Subsurface Radius"].default_value = (0.010, 0.004, 0.002)
    return m


def cloth(name, cuff=False):
    g = M.G(name); v = g.coord(); base = (0.60, 0.575, 0.53)
    c = g.mix(g.noise(v, 30, 5), base, tuple(x * 0.86 for x in base))
    dust = g.ramp(g.noise(v, 14, 8, 0.7, 0.5), (0.48, 0.0), (0.74, 1.0)); c = g.mix(g.math("MULTIPLY", dust, 0.42), c, (0.33, 0.245, 0.165))
    a = g.n("Attribute", attribute_name="Edge").outputs["Fac"]; c = g.mix(g.math("MULTIPLY", a, 0.45), c, (0.24, 0.175, 0.12))
    w = g.n("TexVoronoi", i_Vector=v, i_Scale=1500.0).outputs[0]
    n = g.bump(w, 0.25, 0.0005); n = g.bump(g.noise(v, 45, 4, 0.55), 0.15 if cuff else 0.40, 0.004, n)
    n = g.bump(g.ramp(g.noise(g.coord(scale=(1, 2.2, 1)), 15, 2, 0.4, 0.3), (0.25, 0.0), (0.75, 1.0)), 0.10 if cuff else 0.30, 0.007, n)     # creases from wearing it all day
    st = g.n("Attribute", attribute_name="Stitch").outputs["Fac"]; n = g.bump(st, 0.8, 0.0012, n); c = g.mix(g.math("MULTIPLY", st, 0.18), c, (0.20, 0.17, 0.13))
    return g.out(Base_Color=c, Roughness=0.92, Normal=n)


# ---------------------------------------------------------------- sleeve

def tube_mesh(name, rings, close=False):
    """rings: list of (seg, 3) arrays. Returns an object with a clean UV strip."""
    seg = len(rings[0]); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); R = [[bm.verts.new(p) for p in r] for r in rings]
    for a in range(len(R) - 1):
        for i in range(seg):
            f = bm.faces.new((R[a][i], R[a][(i + 1) % seg], R[a + 1][(i + 1) % seg], R[a + 1][i])); f.smooth = True
            for l, (x, y) in zip(f.loops, ((i, a), (i + 1, a), (i + 1, a + 1), (i, a + 1))):
                l[uv].uv = (x / seg, y / (len(R) - 1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return C.link(bpy.data.objects.new(name, me))


def attr(o, name, fn):
    a = o.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", np.array([fn(i) for i in range(len(o.data.vertices))], np.float32))


def sleeve(arm, s):
    """The thobe's sleeve gathers in soft slanting folds above a stiff turned-back cuff with one stud."""
    B = arm.data.bones; e, w = B[f"lowerarm01.{s}"].head_local.copy(), B[f"wrist.{s}"].head_local.copy(); L = (w - e).length; u = (w - e).normalized()
    f = Frame(lambda n: B[n].head_local.copy(), s); n0 = (f.n - u * f.n.dot(u)).normalized(); r0 = u.cross(n0); r0 *= 1 if r0.dot(f.r) > 0 else -1
    seg = 96; ang = np.linspace(0, 2 * np.pi, seg, endpoint=False); ph = rng.uniform(0, 6.28, 8)
    ring = lambda t, rad, sq=0.80: [e + u * (t * L) + n0 * (math.cos(a) * rad[i] * sq) + r0 * (math.sin(a) * rad[i]) for i, a in enumerate(ang)]
    rows, meta = [], []
    for k, t in enumerate(np.linspace(-0.42, SLEEVE_END - 0.17, 90)):
        x = (t + 0.42) / (SLEEVE_END - 0.17 + 0.42)
        base = 0.052 - 0.010 * x; gather = np.exp(-((x - 0.93) / 0.13) ** 2) + 0.55 * np.exp(-((x - 0.30) / 0.22) ** 2) + 0.28
        ridge = np.zeros(seg)
        for j, (fr_, tw, am) in enumerate(((3, 11, 1.0), (4, -15, 0.8), (2, 23, 0.7), (7, 9, 0.35))):
            ridge += am * (0.5 + 0.5 * np.cos(fr_ * ang + tw * t + ph[j] + 0.9 * np.sin(5 * t + ph[j + 4]))) ** 2.2
        end = np.clip((1 - x) / 0.05, 0, 1); rad = base + 0.0105 * gather * (ridge - 0.9) * (0.35 + 0.65 * end) + 0.0045 * gather * end; rows.append(ring(t, rad))
    sl = tube_mesh(f"Sleeve_{s}", rows); attr(sl, "Edge", lambda i: 0); attr(sl, "Stitch", lambda i: 1.0 if (i // seg) in (86, 87) else 0.0)
    # Cuff: out along the wrist, over a rounded lip and back inside.
    rows = []; t0, t1 = SLEEVE_END - 0.205, SLEEVE_END + 0.045; R0, R1 = 0.0405, 0.0385; prof = [(t0, R0 - 0.004), (t0 - 0.004, R0 - 0.001), (t0, R0 + 0.0014)]
    prof += [(t0 + (t1 - t0) * k / 20, R0 + 0.0014 + (R1 - R0) * k / 20) for k in range(1, 21)]
    prof += [(t1 + 0.006, R1 + 0.0006), (t1 + 0.007, R1 - 0.001), (t1 + 0.003, R1 - 0.0024)] + [(t1 - (t1 - t0) * 0.55 * k / 6, R1 - 0.0026) for k in range(1, 7)]
    for t, rad in prof:
        wob = 0.0009 * np.sin(2 * ang + 14 * t + ph[0]) + 0.0006 * np.sin(5 * ang - 25 * t + ph[1]); rows.append(ring(t, rad + wob))
    cf = tube_mesh(f"Cuff_{s}", rows); attr(cf, "Edge", lambda i: math.exp(-((i // seg - 24) / 2.0) ** 2)); attr(cf, "Stitch", lambda i: 1.0 if (i // seg) in (5, 21) else 0.0)
    sl.data.materials.append(cloth("SleeveCloth")); cf.data.materials.append(cloth("CuffCloth", True))
    # The stud (كبك), on the little-finger side.
    p = e + u * ((t0 + t1) / 2 * L) - r0 * 0.0405 * 0.80 - n0 * 0.0405 * 0.45; nn = (-r0 * 0.9 - n0 * 0.55).normalized()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0062); st = bpy.context.object; st.name = f"Stud_{s}"; bpy.ops.object.shade_smooth()
    st.data.transform(Matrix.Translation(p + nn * 0.001) @ nn.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 0.45, 1)))
    st.data.materials.append(M.flat("Stud", (0.55, 0.50, 0.42), 0.28, 1.0))
    for o in (sl, cf, st):
        g = o.vertex_groups.new(name=f"lowerarm01.{s}"); g.add(range(len(o.data.vertices)), 1, "REPLACE"); H.bind(o, arm)
    return [sl, cf, st]


# ---------------------------------------------------------------- poses

def place(arm, s, wrist, fore, d, n, twist=0.6):
    """Put the wrist at a point: fore = forearm direction, d/n = hand direction and palm direction."""
    B, P = arm.data.bones, arm.pose.bones; f = Frame(lambda q: B[q].head_local.copy(), s)
    la, wr = f"lowerarm01.{s}", f"wrist.{s}"; f0 = (B[wr].head_local - B[la].head_local); L = f0.length; fore = Vector(fore).normalized()
    # The forearm follows part of the hand's roll, as the two bones in it do.
    want = basis(fore, n) @ basis(f0, f.n).transposed(); aimed = f0.normalized().rotation_difference(fore).to_matrix()
    R = aimed.to_quaternion().slerp(want.to_quaternion(), 1.0 if twist >= 1 else twist).to_matrix(); R = (R @ f0).normalized().rotation_difference(fore).to_matrix() @ R
    P[la].matrix = Matrix.Translation(Vector(wrist) - fore * L) @ R.to_4x4() @ B[la].matrix_local.to_3x3().to_4x4(); bpy.context.view_layer.update()
    R = basis(d, n) @ basis(f.d, f.n).transposed(); P[wr].matrix = Matrix.Translation(P[wr].head) @ R.to_4x4() @ B[wr].matrix_local.to_3x3().to_4x4(); bpy.context.view_layer.update()


def bend(arm, s, fingers, thumb, spread=(0, 0, 0, 0)):
    """fingers: four (knuckle, middle, tip) angles in degrees; thumb: three directions in the hand's frame."""
    P = arm.pose.bones; f = Frame(lambda q: P[q].head.copy(), s)
    for i, (angs, sp) in enumerate(zip(fingers, spread), start=2):
        for j, a in enumerate(angs, start=1):
            pb = P[f"finger{i}-{j}.{s}"]; t = (pb.tail - pb.head).normalized(); ax = f.r - t * f.r.dot(t); ax.normalize()
            sg = 1 if f.r.cross(f.d).dot(f.n) > 0 else -1
            m = Matrix.Rotation(sg * math.radians(a), 4, ax)
            if j == 1 and sp:
                m = Matrix.Rotation(math.radians(sp) * (1 if f.n.cross(f.d).dot(f.r) > 0 else -1), 4, f.n) @ m
            h = Matrix.Translation(pb.head); pb.matrix = h @ m @ h.inverted() @ pb.matrix; bpy.context.view_layer.update()
    for j, v in enumerate(thumb, start=1):
        K.aim(arm, f"finger1-{j}.{s}", f.vec(*v))


FIST = [(52, 78, 42), (56, 82, 44), (60, 84, 44), (64, 84, 42)]
HOOK = [(58, 70, 44), (62, 73, 46), (66, 75, 46), (70, 75, 44)]
RIM = [(74, 14, 8), (77, 14, 8), (79, 16, 10), (80, 20, 12)]
SOFT = [(12, 24, 14), (17, 28, 16), (22, 32, 18), (26, 36, 20)]
CUP = [(20, 12, 6), (22, 12, 6), (24, 14, 6), (26, 16, 8)]
T_OVER = [(0.70, 0.55, 0.45), (0.62, 0.72, -0.30), (0.30, 0.45, -0.85)]
T_REST = [(0.70, 0.52, 0.48), (0.88, 0.42, 0.16), (0.95, 0.30, -0.02)]
T_FLAT = [(0.74, 0.52, 0.42), (0.95, 0.28, 0.02), (0.98, 0.18, -0.06)]
T_FRONT = [(0.22, 0.62, 0.72), (0.06, 0.98, 0.12), (0.10, 0.99, -0.03)]

POSES = {
    # side, wrist, forearm, hand, palm, fingers, thumb, spread
    "L_Lantern": ("L", V(-0.285, -0.075, 0.410), V(0.10, 0.62, 1), V(0.14, 0.10, 1), V(0.35, -1, 0.05), HOOK, T_OVER, (0, 0, 0, 0)),
    "L_Raise": ("L", V(-0.250, -0.035, 0.420), V(0.14, 0.66, 1), V(0.18, 0.12, 1), V(0.35, -1, 0.05), HOOK, T_OVER, (0, 0, 0, 0)),
    "R_Stick": ("R", V(0.235, -0.225, 0.335), V(-0.12, 0.38, 1), V(-0.20, 0.22, 1), V(-1, -0.22, -0.12), FIST, T_OVER, (0, 0, 0, 0)),
    "R_StickSing": ("R", V(0.140, -0.185, 0.330), V(-0.40, 0.55, 1), V(-0.45, 0.30, 1), V(-1, -0.25, -0.35), FIST, T_OVER, (0, 0, 0, 0)),
    "R_Drum": ("R", V(0.300, -0.225, 0.330), V(-0.10, 0.36, 1), V(-0.08, 0.42, 1), V(-1, 0.10, -0.10), RIM, T_FRONT, (0, 0, 0, 0)),
    "R_DrumSing": ("R", V(0.235, -0.165, 0.330), V(-0.22, 0.45, 1), V(-0.18, 0.30, 1), V(-1, 0.10, -0.15), RIM, T_FRONT, (0, 0, 0, 0)),
    "R_Open": ("R", V(0.225, -0.225, 0.345), V(-0.15, 0.42, 1), V(-0.28, 0.16, 1), V(-0.80, -0.62, 0.0), SOFT, T_REST, (4, 1, -2, -6)),
    "R_Call": ("R", V(0.130, -0.195, 0.235), V(-0.45, 0.80, 0.70), V(-0.25, 0.80, 0.65), V(-0.80, 0.0, -0.60), CUP, T_FLAT, (2, 0, -1, -3)),
}


def pose(arm, *names):
    for n in names:
        s, w, fore, d, p, fing, th, sp = POSES[n]
        for pb in arm.pose.bones:
            if pb.name.endswith("." + s):
                pb.matrix_basis = Matrix.Identity(4)
        place(arm, s, w, fore, d, p); bend(arm, s, fing, th, sp)


# ---------------------------------------------------------------- things in the hands

def lantern():
    """Hurricane lantern hanging from its bail; the origin is where the fingers hold it."""
    m = M.G("Tin"); v = m.coord(); rust = m.ramp(m.noise(v, 28, 8, 0.7, 0.6), (0.50, 0.0), (0.66, 1.0))
    m.out(Base_Color=m.mix(rust, (0.040, 0.075, 0.062), (0.17, 0.075, 0.032)), Metallic=m.math("SUBTRACT", 0.75, m.math("MULTIPLY", rust, 0.65)), Roughness=m.mix(rust, (0.38,) * 3, (0.88,) * 3), Normal=m.bump(m.noise(v, 90, 6, 0.7), 0.35, 0.002)); m = m.m
    seg = 28; ang = np.linspace(0, 2 * np.pi, seg, endpoint=False); lathe = lambda n, pr: tube_mesh(n, [[(r * math.cos(a), r * math.sin(a), z) for a in ang] for r, z in pr])
    z0 = -0.268; o = []
    o.append(lathe("tank", [(0.001, z0), (0.050, z0), (0.054, z0 + 0.004), (0.054, z0 + 0.030), (0.050, z0 + 0.038), (0.030, z0 + 0.044), (0.022, z0 + 0.048), (0.022, z0 + 0.060), (0.036, z0 + 0.062), (0.037, z0 + 0.067), (0.020, z0 + 0.069), (0.001, z0 + 0.069)]))
    o.append(lathe("cap", [(0.030, z0 + 0.158), (0.034, z0 + 0.160), (0.034, z0 + 0.168), (0.024, z0 + 0.176), (0.022, z0 + 0.196), (0.030, z0 + 0.198), (0.030, z0 + 0.204), (0.014, z0 + 0.212), (0.001, z0 + 0.213)]))
    wire = lambda pts, r: curve(pts, r)
    for sx in (-1, 1):
        o.append(wire([(sx * 0.050, 0, z0 + 0.020), (sx * 0.063, 0, z0 + 0.050), (sx * 0.064, 0, z0 + 0.110), (sx * 0.060, 0, z0 + 0.165), (sx * 0.044, 0, z0 + 0.186), (sx * 0.022, 0, z0 + 0.190)], 0.0042))
    for k in range(2):      # guard wires round the globe
        zz = z0 + 0.092 + 0.040 * k; o.append(wire([(0.043 * math.cos(a), 0.043 * math.sin(a), zz) for a in np.linspace(0, 2 * np.pi, 25)], 0.0011))
    o.append(wire([(-0.062, 0, z0 + 0.150), (-0.066, 0, z0 + 0.200), (-0.050, 0, -0.030), (-0.030, 0, -0.004), (0, 0, 0), (0.030, 0, -0.004), (0.050, 0, -0.030), (0.066, 0, z0 + 0.200), (0.062, 0, z0 + 0.150)], 0.0019))
    for q in o:
        q.data.materials.clear(); q.data.materials.append(m)
    C.activate(o[0]); [q.select_set(True) for q in o]; bpy.ops.object.join(); tin = bpy.context.object; tin.name = "Tin"
    glass = lathe("Glass", [(0.022, z0 + 0.067), (0.031, z0 + 0.080), (0.0375, z0 + 0.105), (0.036, z0 + 0.128), (0.029, z0 + 0.150), (0.026, z0 + 0.162)]); g = M.G("Glass")
    g.out(Base_Color=(1, 0.85, 0.6), Alpha=0.16, Roughness=0.1); glass.data.materials.append(g.m)
    flame = lathe("Flame", [(0.0005, z0 + 0.070), (0.006, z0 + 0.076), (0.0075, z0 + 0.084), (0.005, z0 + 0.098), (0.0005, z0 + 0.114)]); flame.data.materials.append(M.flat("Flame", (1, 0.5, 0.1), 1, 0, (1.0, 0.45, 0.12), 14))
    return [tin, glass, flame]


def curve(pts, r):
    cu = bpy.data.curves.new("w", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.resolution_u = 5; s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts):
        b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    o = C.link(bpy.data.objects.new("w", cu)); C.activate(o); bpy.ops.object.convert(target="MESH"); bpy.ops.object.shade_smooth(); return bpy.context.object


def grip(arm, s):
    """World frame of the held bar: x = across the palm, y = along the bar (thumb side), z = along the hand."""
    P = arm.pose.bones; g = P[f"grip.{s}"].head; y = (P[f"grip_up.{s}"].head - g).normalized(); z = (P[f"grip_fwd.{s}"].head - g).normalized(); x = y.cross(z)
    return Matrix.Translation(g) @ Matrix((x, y, z)).transposed().to_4x4()


def preview(out, which, close=False):
    arm, parts, fr = build(); lan = lantern(); wood = M.flat("W", (0.16, 0.08, 0.035), 0.6); hide = M.flat("Hide", (0.52, 0.40, 0.26), 0.7)
    stick = C.tube("Stick", (0, -0.30, 0), (0, 0.58, 0), 0.011, 0.014, 12); stick.data.materials.append(wood)
    drum = tube_mesh("Drum", [[(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, 6.283, 48, endpoint=False)] for r, z in ((0.102, -0.017), (0.110, -0.017), (0.110, 0.017), (0.102, 0.017))]); drum.data.materials.append(wood)
    memb = C.loft("Memb", [(0, 0, -0.0165, 0.108, 0.108), (0, 0, -0.0155, 0.108, 0.108)]); memb.data.materials.append(hide)
    cam = S.camera((0, 0, 0), V(0, 0, 1)); cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(70); cam.data.clip_start = 0.05
    S.world((0.02, 0.025, 0.04), 1.0); S.light("SPOT", V(0.25, -0.2, 0.1) * 1.0, V(0, 0, 5), 4, (1, .86, .65), 0.05, 60); S.light("AREA", V(0.3, 1.2, -0.3), V(0, -0.2, 0.4), 5, (0.6, 0.72, 1.0), 0.8)
    pl = S.light("POINT", (0, 0, 0), (0, 0, 1), 1.1, (1.0, 0.62, 0.30), 0.03); K.clear(arm)
    for o in lan:
        o.visible_shadow = o.name != "Glass" and o.name != "Flame"
    for r in which or [n for n in POSES if n[0] == "R"]:
        l = "L_Raise" if r.endswith(("Sing", "Call")) else "L_Lantern"; pose(arm, l, r)
        G = grip(arm, "L"); up = Vector((0, 0, 1)); x = (G.col[1].xyz - up * G.col[1].z).normalized(); mat = Matrix.Translation(G.translation) @ Matrix((x, up.cross(x), up)).transposed().to_4x4()
        for o in lan:
            o.matrix_world = mat
        pl.location = mat @ Vector((0, 0, -0.19)); G = grip(arm, "R")
        stick.hide_render = "Stick" not in r; drum.hide_render = memb.hide_render = "Drum" not in r
        stick.matrix_world = G; drum.matrix_world = memb.matrix_world = G @ Matrix.Translation(DRUM)
        if close:
            for s in ("L", "R"):
                if s == "L" and r != "R_Stick":
                    continue
                g = grip(arm, s).translation; cam.location = g + V(-0.10, 0.10, -0.24) if s == "R" else g + V(0.13, 0.06, -0.22); S.look(cam, g); cam.data.angle = math.radians(52); pl.data.energy = 1.5; S.render(os.path.join(out, "close_" + (r if s == "R" else "L_Lantern") + ".png"))
            continue
        cam.data.angle = math.radians(62 if l == "L_Raise" else 70); S.render(os.path.join(out, r + ".png"))


DRUM = Vector((0.112, 0, -0.022))     # the drum's centre in the grip's frame (FirstPersonRig uses the same offset)


def join(name, parts):
    C.activate(parts[0]); [o.select_set(True) for o in parts]
    bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name; return o


def bake_layer(o, smart=False):
    """A second UV layer that fills the texture; the first keeps feeding the source material."""
    base = o.data.uv_layers[0].name; o.data.uv_layers.active = o.data.uv_layers.new(name="Bake"); C.activate(o)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    if smart:
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.004)
    else:
        bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT"); o.data.uv_layers[base].active_render = True


def fbx(path, objs, anim):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=anim, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                             bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", path_mode="STRIP", mesh_smooth_type="FACE", use_armature_deform_only=False)


def export(out, bake=True):
    import export_chars as X
    arm, parts, _ = build(); hands = parts[0]; hands.name = hands.data.name = "Hands"; sl = join("Sleeve", parts[1:]); lan = lantern(); tin, _, flame = lan
    wick = Vector((0, 0, min(v.co.z for v in flame.data.vertices))); flame.data.transform(Matrix.Translation(-wick)); flame.location = wick     # it grows from the wick
    bake_layer(hands); bake_layer(sl); bake_layer(tin, True)
    if bake:
        X.SIZE.update(Hands=1.0, Sleeve=0.5, Tin=0.25); tex = os.path.join(out, "Textures"); X.bake([hands, sl, tin], "Nayef", tex, 2048)
        for k in ("Hands", "Sleeve", "Tin"):
            a = np.empty(4 * 65536, np.float32); im = bpy.data.images.load(os.path.join(tex, f"Nayef_{k}_A.jpg")); im.scale(256, 256); im.pixels.foreach_get(a)
            if a.reshape(-1, 4)[:, :3].std() < 0.004:
                raise RuntimeError("blank bake: " + k)
    else:       # geometry and poses only: the textures already exist
        for o in (hands, sl, tin):
            o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new("Nayef_" + o.name)); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32)); o.data.uv_layers.remove(o.data.uv_layers[0])
    arm.animation_data_create()
    for n in POSES:
        a = bpy.data.actions.new(n); a.use_fake_user = True; arm.animation_data.action = a; K.clear(arm); pose(arm, n)
        for f in (0, 2):
            K.key(arm, f)
        arm.animation_data.action = None
    K.clear(arm); print({o.name: len(o.data.polygons) for o in (hands, sl, *lan)})
    fbx(os.path.join(out, NAME + ".fbx"), [arm, hands, sl], True); fbx(os.path.join(out, "NayefLantern.fbx"), lan, False)

if __name__ == "__main__":
    if sys.argv[1] in ("preview", "close"):
        preview(sys.argv[2], sys.argv[3:], sys.argv[1] == "close")
    else:
        export(sys.argv[2], "nobake" not in sys.argv)
