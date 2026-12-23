"""النخل: date palms that died in the year of the drought and are still standing. A trunk armoured with the cut bases of
old leaves (الكرب), fibre (الليف) round the neck, a dry crown, a skirt of dead leaves and empty date stalks (العذوق).
The leaves are cards: one leaf is modelled blade by blade, photographed flat into an atlas, and bent over the tree.
Their vertex colours tell the wind (Art/Shaders/PalmLeaf.shader) what to do: R metres of give, G the leaf's own number,
B how much the edge trembles.
Every mesh lays out its own UVs (own_uv), so export_worlds.py keeps them and does not thin the mesh.
   python palm.py preview <outdir>      python palm.py atlas <outdir>"""
import bpy, math, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, scene as S, worlds as W
from well import make
from mathutils import Vector, Matrix, noise

BARK_T, BOOT_T = 1.5, 0.6           # metres per texture tile (TILE in export_worlds.py)
PX = 2048                           # the atlas is square: four rows, each 1 unit long and 1/4 high
CROWN, THIN, SKIRT, ODDS = 0, 1, 2, 3      # its rows; ODDS holds a date stalk (left half) and a sheet of fibre (right half)
WIDE = 1.0 / 3.0                    # a leaf's width over its length, as drawn


# ---------------------------------------------------------------- the atlas

class Flat:
    """Coloured strips in the plane of the atlas: x along the leaf 0..4, y across 0..4 (one unit is one row)."""

    def __init__(self):
        self.V, self.F, self.K = [], [], []

    def ribbon(self, pts, width, col, z, fold=0.35, tip=0.55):
        """A narrow blade creased along its middle."""
        b = len(self.V); n = len(pts)
        for i, p in enumerate(pts):
            a, c = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]; d = np.array([c[0] - a[0], c[1] - a[1]]); d /= max(1e-9, np.hypot(*d)); q = np.array([-d[1], d[0]]); t = i / (n - 1); w = width[i] if hasattr(width, "__len__") else width * (1 - t ** 3) * (0.55 + 0.45 * min(1, t * 5)); k = np.array(col) * (0.62 + 0.38 * min(1, t * 3)) * (1 + (tip - 0.5) * t)
            for s in (-1, 0, 1):
                self.V.append((p[0] + q[0] * w * s / 2, p[1] + q[1] * w * s / 2, z + (0 if s else w * fold))); self.K.append(k)
        for i in range(n - 1):
            for s in (0, 1):
                j = b + i * 3 + s; self.F.append((j, j + 3, j + 4, j + 1))


def fit(P, row, ends=(0.0, 4.0)):
    """Shrinks a strand about its root until it stays inside its row, so nothing is cut square by the edge."""
    q = np.array(P); d = q - q[0]; k = 1.0
    for lo, hi, a in ((row + 0.015, row + 0.985, 1), (ends[0] + 0.02, ends[1] - 0.02, 0)):
        k = min(k, *(((hi if e > 0 else lo) - q[0][a]) / e if e else 1.0 for e in (d[:, a].max(), d[:, a].min())))
    return [tuple(p) for p in q[0] + d * max(0.05, k)]


def leaf_art(f, row, r, blades, keep, broken, droop, col, spread):
    """One pinnate leaf lying along its row, base at the left."""
    y0 = row + 0.5; L = 3.96; bow = lambda x: y0 + 0.025 * math.sin(x * 1.7 + row * 2); spine = [(0.02 + L * i / 40, bow(L * i / 40)) for i in range(41)]
    for i in range(blades):
        t = 0.10 + 0.895 * (i / blades) ** 0.96; x = L * t
        for s in (-1, 1):
            if r.random() > keep:
                continue
            grow = min(1, (t - 0.06) / 0.16) * (1 - 0.72 * max(0, (t - 0.55) / 0.45) ** 1.6); l = 0.70 * grow * r.uniform(0.80, 1.08) * spread; a = math.radians((66 - 44 * t) + r.normal(0, 7)); bend = r.normal(0.10, 0.22) * droop; n = 7; p = np.array([x, bow(x)]); P = [tuple(p)]; snap = r.integers(2, 6) if r.random() < broken else 99
            for j in range(n):
                g = a + bend * (j / n) * 1.5 + (r.uniform(0.7, 1.7) * r.choice((-1, 1)) if j == snap else 0)
                if j >= snap:
                    a = g; bend = 0
                p = p + np.array([math.cos(g), s * math.sin(g)]) * l / n; P.append(tuple(p))
            if r.random() < broken * 0.6:
                P = P[:int(r.integers(3, 7))]
            tone = r.uniform(0.60, 1.25); c = np.array(col) * tone * (1 + r.normal(0, 0.022, 3)); f.ribbon(fit(P, row), 0.036 * r.uniform(0.75, 1.15) * (0.6 + 0.4 * grow), c, r.uniform(0.0, 0.05))
    f.ribbon(spine, [0.075 * (1 - 0.86 * i / 40) for i in range(41)], np.array(col) * 1.45, 0.07, 0.5, 0.5)


def art():
    f = Flat(); r = np.random.default_rng(7)
    leaf_art(f, CROWN, r, 104, 0.96, 0.10, 1.0, (0.215, 0.172, 0.098), 1.0)
    leaf_art(f, THIN, r, 92, 0.66, 0.38, 1.6, (0.185, 0.140, 0.082), 0.95)
    leaf_art(f, SKIRT, r, 100, 0.86, 0.30, 2.4, (0.150, 0.100, 0.056), 0.80)
    # A date stalk stripped of its fruit: one flat stem, then a broom of strands.
    y = ODDS + 0.5; f.ribbon([(0.02 + 0.09 * i, y + 0.02 * math.sin(i)) for i in range(9)], [0.085 - 0.002 * i for i in range(9)], (0.30, 0.20, 0.085), 0.08, 0.4)
    for i in range(70):
        x = 0.45 + 0.35 * r.random(); a = r.normal(0, 0.42); l = r.uniform(0.7, 1.12); p = np.array([x, y + r.uniform(-0.02, 0.02)]); P = [tuple(p)]
        for j in range(9):
            a += r.normal(0, 0.10) - 0.05 * a; p = p + np.array([math.cos(a), math.sin(a)]) * l / 9; P.append(tuple(p))
        f.ribbon(fit(P, ODDS, (0.0, 2.0)), [0.014] * 10, np.array((0.25, 0.165, 0.075)) * r.uniform(0.6, 1.2), r.uniform(0, 0.05), 0.4)
    # The fibre: two crossing sets of coarse threads, ragged at the edge.
    for i in range(430):
        s = 1 if i % 2 else -1; a = s * r.normal(0.55, 0.09); x, yy = 2.15 + 1.75 * r.beta(1.0, 1.5), ODDS + 0.5 + 0.40 * (2 * r.beta(1.7, 1.7) - 1); l = r.uniform(0.30, 0.80); P = []
        for j in range(8):
            q = (x + math.cos(a) * l * (j / 7 - 0.5) + r.normal(0, 0.006), yy + math.sin(a) * l * (j / 7 - 0.5) + r.normal(0, 0.006)); P.append(q)
        f.ribbon(fit(P, ODDS, (2.0, 4.0)), [r.uniform(0.012, 0.026)] * 8, np.array((0.170, 0.112, 0.066)) * r.uniform(0.45, 1.35), r.uniform(0, 0.04) + 0.02 * (s > 0), 0.4)
    return f


def atlas(out):
    """Photographs art() from above: colour with alpha, and a normal map. Returns the two paths."""
    f = art(); sc = bpy.data.scenes.new("Atlas"); me = bpy.data.meshes.new("Atlas"); me.from_pydata(f.V, [], f.F); at = me.color_attributes.new("K", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.c_[np.array(f.K), np.ones(len(f.K))].astype(np.float32).ravel()); o = bpy.data.objects.new("Atlas", me); sc.collection.objects.link(o)
    cam = bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam")); sc.collection.objects.link(cam); cam.location = (2, 2, 3); cam.data.type = "ORTHO"; cam.data.ortho_scale = 4; sc.camera = cam
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = PX; sc.view_settings.view_transform = "Raw"; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; got = []
    for kind in ("A", "N"):
        m = bpy.data.materials.new("Atlas" + kind); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new("ShaderNodeEmission"); w = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(e.outputs[0], w.inputs[0])
        if kind == "A":
            a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "K"; t.links.new(a.outputs["Color"], e.inputs["Color"])
        else:
            g = t.nodes.new("ShaderNodeNewGeometry"); v = t.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = v.inputs[2].default_value = (0.5, 0.5, 0.5); t.links.new(g.outputs["Normal"], v.inputs[0]); t.links.new(v.outputs[0], e.inputs["Color"])
        me.materials.clear(); me.materials.append(m); p = os.path.join(out, f"palm_{kind}.exr"); sc.render.filepath = p; bpy.ops.render.render(write_still=True, scene=sc.name)
        im = bpy.data.images.load(p); q = np.empty(PX * PX * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); os.remove(p); q = q.reshape(PX, PX, 4); al = q[..., 3:4].copy(); q[..., :3] = np.where(al > 0.01, q[..., :3] / np.maximum(al, 0.01), 0); got.append(bleed(q))
    bpy.data.objects.remove(o); bpy.data.objects.remove(cam); bpy.data.scenes.remove(sc)
    a, n = got; a[..., :3] = np.where(a[..., :3] <= 0.0031308, a[..., :3] * 12.92, 1.055 * np.maximum(a[..., :3], 1e-6) ** (1 / 2.4) - 0.055); n[..., 3] = 1; paths = []
    for q, name in ((a, "PalmLeaf_A.png"), (n, "PalmLeaf_N.png")):
        im = bpy.data.images.new(name, PX, PX, alpha=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(np.clip(q, 0, 1).astype(np.float32).ravel()); p = os.path.join(out, name); im.filepath_raw = p; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); paths.append(p)
    return paths


def bleed(q):
    """Fills the empty texels with the colour of their neighbours, so the small mips do not grow dark edges."""
    lv = [np.concatenate([q[..., :3] * q[..., 3:4], q[..., 3:4]], -1)]
    while lv[-1].shape[0] > 4:
        a = lv[-1]; lv.append((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4)
    c = lv[-1][..., :3] / np.maximum(lv[-1][..., 3:4], 1e-6)
    for a in lv[-2::-1]:
        c = c.repeat(2, 0).repeat(2, 1); k = np.minimum(1, a[..., 3:4] * 4); c = c * (1 - k) + k * a[..., :3] / np.maximum(a[..., 3:4], 1e-6)
    return np.concatenate([c, q[..., 3:4]], -1)


# ---------------------------------------------------------------- materials

def leaf_mat():
    d = tempfile.mkdtemp(prefix="palm"); a, n = atlas(d); g = M.G("PalmLeaf"); ia = bpy.data.images.load(a); ia.alpha_mode = "CHANNEL_PACKED"; ia.pack(); im = bpy.data.images.load(n); im.colorspace_settings.name = "Non-Color"; im.pack()
    x = g.n("TexImage"); x.image = ia; nm = g.n("NormalMap"); y = g.n("TexImage"); y.image = im; g.t.links.new(y.outputs[0], nm.inputs["Color"]); m = g.out(Base_Color=x.outputs[0], Alpha=x.outputs[1], Roughness=0.9, Normal=nm.outputs[0]); m["albedo_image"] = ia.name; m["normal_image"] = im.name; return m


def bark_mat():
    """What shows between the leaf bases: matted fibre, nearly black in the creases."""
    g = M.G("PalmBark"); a = g.noise(g.coord(scale=(16, 16, 3), warp=0.03), 4, 7, 0.7, 0.4); b = g.noise(g.coord(scale=(4, 4, 14), warp=0.05), 4, 7, 0.7); h = g.math("ADD", g.math("MULTIPLY", a, 0.6), g.math("MULTIPLY", b, 0.4)); c = g.mix(g.ramp(h, (0.35, 0.0), (0.68, 1.0)), (0.020, 0.014, 0.010), (0.115, 0.080, 0.052))
    return g.out(Base_Color=c, Roughness=0.95, Normal=g.bump(h, 0.9, 0.02))


def boot_mat():
    """A leaf base after thirty summers: grey, split along the grain."""
    g = M.G("PalmBoot"); v = g.coord(scale=(9, 9, 0.8), warp=0.02); n = g.noise(v, 6, 8, 0.7, 0.2); w = g.noise(g.coord(), 5, 6, 0.6); ck = g.ramp(g.noise(g.coord(scale=(11, 11, 0.6), warp=0.02), 7, 3), (0.32, 1.0), (0.40, 0.0))
    c = g.mix(n, (0.070, 0.050, 0.034), (0.225, 0.172, 0.118)); c = g.mix(g.math("MULTIPLY", g.ramp(w, (0.45, 0.0), (0.70, 1.0)), 0.55), c, (0.150, 0.132, 0.110)); c = g.mix(g.math("MULTIPLY", ck, 0.85), c, (0.016, 0.010, 0.007))
    return g.out(Base_Color=c, Roughness=0.92, Normal=g.bump(g.math("SUBTRACT", n, ck), 0.8, 0.012))


LEAF = lambda: W._get("palmleaf", leaf_mat)
BARK = lambda: W._get("palmbark", bark_mat)
BOOT = lambda: W._get("palmboot", boot_mat)


# ---------------------------------------------------------------- geometry

class Mesh:
    def __init__(self):
        self.V, self.F, self.U, self.K = [], [], [], []

    def face(self, pts, uv, both=False):
        b = len(self.V); n = len(pts); self.V += [tuple(p) for p in pts]; self.F.append(tuple(range(b, b + n))); self.U += list(uv); self.K += [(0, 0, 0, 1)] * n * (2 if both else 1)
        if both:
            self.V += [tuple(p) for p in pts]; self.F.append(tuple(range(b + 2 * n - 1, b + n - 1, -1))); self.U += list(uv)[::-1]

    def strip(self, A, B, ua, ub, both=True, ka=None, kb=None):
        """ka, kb: vertex colours along the rails. Quads between two rails, with shared vertices so the light rolls over them; the back is a second sheet."""
        n = len(A)
        for back in ((False, True) if both else (False,)):
            b = len(self.V); self.V += [tuple(p) for p in A] + [tuple(p) for p in B]; self.K += (ka or [(0, 0, 0, 1)] * n) + (kb or [(0, 0, 0, 1)] * n)
            for i in range(n - 1):
                f = (b + i, b + i + 1, b + n + i + 1, b + n + i); u = (ua[i], ua[i + 1], ub[i + 1], ub[i]); self.F.append(f[::-1] if back else f); self.U += u[::-1] if back else u

    def obj(self, name, mat, sharp=0):
        if not self.F:
            return None
        o = make(name, self.V, self.F, self.U, [mat], None, sharp)
        if name == "PalmLeaf":
            o.data.color_attributes.new("Wind", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.asarray(self.K, np.float32).ravel())
        return o


def frond(m, base, d, L, droop, row, r, vee=0.5, wide=1.0, n=6, kink=None, wood=None, roll=0.0, floor=None, loose=1.0):
    """A leaf bent over the tree. loose: how freely it swings. vee: how far the two sides fold up (+) or hang down (-), in radians."""
    p = Vector(base); d = Vector(d).normalized(); P, D = [p.copy()], []
    for i in range(n):
        d = (d + Vector((0, 0, -droop * (0.35 + i / n) * 9 / n))).normalized()
        if kink == i:
            d = (d * 0.35 + Vector((r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), -1))).normalized()
        D.append(d.copy()); p = p + d * L / n
        if floor is not None:
            p.z = max(p.z, floor(p.x, p.y))
        P.append(p.copy())
    D.append(D[-1]); s0 = D[0].cross(Vector((0, 0, 1))); s0 = s0.normalized() if s0.length > 0.05 else Vector((math.cos(r.uniform(0, 6)), math.sin(r.uniform(0, 6)), 0)); w = L * WIDE / 2 * wide; v0 = row / 4; rails = {-1: [], 1: []}; tw = r.normal(0, 0.35) + roll
    for i in range(n + 1):
        s = (s0 - D[i] * s0.dot(D[i])).normalized(); u = s.cross(D[i]).normalized(); a = tw * i / n; s, u = s * math.cos(a) + u * math.sin(a), u * math.cos(a) - s * math.sin(a); f = vee * (0.6 + 0.6 * i / n)
        for k in (-1, 1):
            rails[k].append(P[i] + (s * k * math.cos(f) + u * math.sin(f)) * w)
    x = [0.004 + 0.99 * i / n for i in range(n + 1)]; mid = [(q, v0 + 0.125) for q in x]
    g, give = r.random(), [min(1, 0.40 * L / 3 * loose * (1.5 if kink is not None and i > kink else 1) * max(0, (i - n * 0.25) / (n * 0.75)) ** 1.6) for i in range(n + 1)]; km = [(k, g, 0, 1) for k in give]; ke = [(k, g, min(1, 0.35 + loose) * (0 < i), 1) for i, k in enumerate(give)]
    m.strip(P, rails[1], mid, [(q, v0 + 0.248) for q in x], True, km, ke); m.strip(rails[-1], P, [(q, v0 + 0.002) for q in x], mid, True, ke, km)
    if wood is not None:                       # the stem has a body near the tree
        q = [P[0], P[1], P[2]]; k = [0.030, 0.019, 0.008]; o = [[c + (s0 * math.cos(a) + s0.cross(D[0]) * math.sin(a)) * e for c, e in zip(q, k)] for a in (0.5, 2.6, 4.7)]; z = [0, L / n / BOOT_T, 2 * L / n / BOOT_T]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            wood.strip(o[b], o[a], [(0.0, t) for t in z], [(0.06, t) for t in z], False)


def card(m, a, b, side, u0, u1, v0, v1, bow=0.0, n=3, give=0.0, g=0.0):
    """A flat piece of the atlas from a to b."""
    a, b, side = Vector(a), Vector(b), Vector(side); up = side.cross(b - a).normalized(); c = [a.lerp(b, i / n) + up * bow * math.sin(math.pi * i / n) for i in range(n + 1)]; x = [u0 + (u1 - u0) * i / n for i in range(n + 1)]; m.strip([q - side for q in c], [q + side for q in c], [(q, v0) for q in x], [(q, v1) for q in x], True, *[[(give * (i / n) ** 1.5, g, 0, 1) for i in range(n + 1)]] * 2)


def palm(seed, h, dead=0, cap=False, loose=1.0):
    """dead: 0 a full dry crown, 1 the head has snapped off, 2 the head has fallen over to one side and hangs there."""
    r = np.random.default_rng(seed); bend = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.5; nod = r.uniform(0, 6.28); fall = lambda t: (max(0, (t - 0.80) / 0.20) ** 2 if dead == 2 else 0); ctr = lambda t: Vector((bend.x * t * t + 0.62 * fall(t) * math.cos(nod), bend.y * t * t + 0.62 * fall(t) * math.sin(nod), h * t - 0.42 * fall(t))); rad = lambda t: (0.20 - 0.05 * t + 0.10 * max(0, 1 - t * 9)) * 1.02
    core, boots, leaves = Mesh(), Mesh(), Mesh(); N = 10; K = max(5, int(h / 0.75)); ts = [0, 0.035, 0.1] + [0.1 + 0.9 * i / K for i in range(1, K + 1)]
    rings = [[ctr(t) + Vector((math.cos(a), math.sin(a), 0)) * rad(t) * (1 + 0.05 * math.sin(3 * a + seed)) for a in np.linspace(0, 2 * math.pi, N + 1)] for t in ts]; uv = [[(i / N, t * h / BARK_T) for i in range(N + 1)] for t in ts]
    for a, b, c, d in zip(rings, rings[1:], uv, uv[1:]):
        core.strip(b, a, d, c, False)
    core.face(rings[-1][:-1], [(0.1 * math.cos(i), 0.1 * math.sin(i)) for i in range(N)])
    if cap:
        core.face(rings[0][:-1][::-1], [(0.1 * math.cos(i), 0.1 * math.sin(i)) for i in range(N)])
    # الكرب: each sawn leaf base overlaps the two below it; near the ground a century of climbers and goats has worn them down.
    step, M_ = 0.165, 6; rows = int((h - 0.10) / step)
    for j in range(rows):
        for i in range(M_):
            t = (0.05 + (j + 0.13 * i) * step) / h
            if t > 0.99 or r.random() < 0.05:
                continue
            a = 2 * math.pi * (i + 0.5 * (j % 2)) / M_ + 0.06 * j + r.normal(0, 0.05); e = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-e.y, e.x, 0)); R = rad(t); wear = min(1, 0.30 + 1.1 * t) * r.uniform(0.75, 1.25); neck = max(0, (t - 0.86) / 0.14); out = 0.052 * wear + 0.07 * neck; hi = 0.200 * r.uniform(0.78, 1.18) + 0.14 * neck; c = ctr(t); w0, w1 = math.pi * R / M_ * 1.16, math.pi * R / M_ * r.uniform(0.62, 0.80); lean = r.normal(0, 0.028)
            A = c + e * (R * 0.93) - s * w0; B = c + e * (R * 0.93) + s * w0; T = c + Vector((0, 0, hi)) + e * (R + out) + s * lean; t0, t1 = T - s * w1 + Vector((0, 0, r.normal(0, 0.016))), T + s * w1 + Vector((0, 0, r.normal(0, 0.016))); tm = (t0 + t1) / 2 + e * 0.016 + Vector((0, 0, r.normal(0.006, 0.014))); back = c + Vector((0, 0, hi * 0.80)) + e * (R * 0.90); mid = c + e * (R + out * 0.75) + Vector((0, 0, hi * 0.42)); ma, mb = mid - s * (w0 + w1) * 0.5, mid + s * (w0 + w1) * 0.5; mm = mid + e * 0.022; bm_ = (A + B) / 2 + e * 0.018
            x, y = r.uniform(0, 1), r.uniform(0, 1); q = lambda p: (x + (p - c).dot(s) / BOOT_T, y + (p.z - c.z) / BOOT_T)
            boots.strip([B, mb, t1], [bm_, mm, tm], [q(p) for p in (B, mb, t1)], [q(p) for p in (bm_, mm, tm)], False); boots.strip([bm_, mm, tm], [A, ma, t0], [q(p) for p in (bm_, mm, tm)], [q(p) for p in (A, ma, t0)], False); boots.face((t0, tm, back), [(x, y), (x + 0.15, y), (x + 0.15, y + 0.06)]); boots.face((tm, t1, back), [(x + 0.15, y), (x + 0.3, y), (x + 0.15, y + 0.06)]); boots.face((B, back, t1, mb), [(x, y), (x, y + 0.3), (x + 0.08, y + 0.3), (x + 0.08, y + 0.1)]); boots.face((A, ma, t0, back), [(x, y), (x + 0.08, y + 0.1), (x + 0.08, y + 0.3), (x, y + 0.3)])
    top = ctr(1); z0 = ODDS / 4; low = lambda x, y: 2.35      # nothing hangs in a walker's face
    ring = lambda i, k=2.4: 2 * math.pi * 0.381966 * i + r.uniform(-0.2, 0.2)
    if dead == 1:                             # splinters where the head was
        for i in range(9):
            a = ring(i); e = Vector((math.cos(a), math.sin(a), 0)); p = top + e * 0.10 - Vector((0, 0, 0.1)); q = p + e * r.uniform(0, 0.06) + Vector((0, 0, r.uniform(0.25, 0.75))); s = Vector((-e.y, e.x, 0)) * 0.045; boots.face((p - s, p + s, q), [(0, 0), (0.15, 0), (0.07, 0.9)], True)
    else:
        head = top; tip = Vector((0, 0, 1))
        if dead == 2:
            tip = Vector((math.cos(nod), math.sin(nod), 0.05)).normalized()
        Q = Vector((0, 0, 1)).rotation_difference(tip)
        for i in range(21 if dead == 0 else 13):
            a = ring(i); up = 1.75 - 0.105 * i; e = Q @ Vector((math.cos(a), math.sin(a), up)); L = r.uniform(2.3, 3.1) * (0.80 if i < 3 else 1); frond(leaves, head + Q @ Vector((math.cos(a) * 0.07, math.sin(a) * 0.07, 0.05 - 0.012 * i)), e, L, 0.13 + 0.011 * i + r.uniform(0, 0.05), THIN if r.random() < 0.36 else CROWN, r, 0.42 - 0.035 * i + r.normal(0, 0.12), r.uniform(0.85, 1.1), 6, int(r.integers(2, 5)) if r.random() < 0.20 else None, boots, 0.0, low, loose)
        for i in range(int(r.integers(1, 4)) if dead == 0 else 1):      # empty date stalks
            a = r.uniform(0, 6.28); e = Vector((math.cos(a), math.sin(a), 0)); p = top + e * 0.12; q = p + e * 0.62 - Vector((0, 0, 0.25)); s = Vector((-e.y, e.x, 0)) * 0.40; card(leaves, p, q + e * 0.10 - Vector((0, 0, 0.95)), s, 0.004, 0.496, z0 + 0.002, z0 + 0.248, -0.30, 4, 0.30 * loose, r.random())
    # The skirt: leaves that dried and never fell, hanging against the trunk. They stop above a man's head.
    room = max(1.0, h - 3.0)
    for i in range(15 if dead == 0 else 6 if dead == 1 else 11):
        a = ring(i) + 1; e = Vector((math.cos(a), math.sin(a), 0)); L = min(room, r.uniform(1.7, 2.6)); frond(leaves, top + e * 0.13 - Vector((0, 0, 0.12 + 0.035 * i)), e * (0.85 - 0.035 * i) + Vector((0, 0, 0.05 - 0.05 * i)), L, 0.36 + 0.02 * i, SKIRT, r, -0.55 + r.normal(0, 0.2), r.uniform(0.75, 1.0), 5, None, None, 0.0, low, 0.8 * loose)
    for i in range(6 if dead != 1 else 3):   # الليف
        a = 2 * math.pi * i / 6 + r.uniform(-0.2, 0.2); e = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-e.y, e.x, 0)) * 0.17; p = top + e * 0.17 + Vector((0, 0, 0.16)); card(leaves, p, p + e * 0.10 - Vector((0, 0, r.uniform(0.55, 0.95))), s, 0.506, 0.996, z0 + 0.002, z0 + 0.248, 0.03, 2, 0.02)
    return [o for o in (core.obj("PalmTrunk", BARK(), 0), boots.obj("PalmBoot", BOOT(), 40), leaves.obj("PalmLeaf", LEAF())) if o]


def litter(spots, h, seed=5):
    """Fallen leaves about the roots, and the dead shoots that some palms put out. spots: (x, y, number of leaves, shoots)."""
    r = np.random.default_rng(seed); m = Mesh(); f = lambda x, y: h(x, y) + 0.045
    for x, y, n, shoots in spots:
        for i in range(n):
            a = r.uniform(0, 6.28); q = r.uniform(0.5, 1.3); b = r.uniform(0, 6.28); px, py = x + q * math.cos(a), y + q * math.sin(a); frond(m, (px, py, f(px, py)), (math.cos(b), math.sin(b), 0.05), r.uniform(1.6, 2.5), 0.03, int(r.choice((THIN, SKIRT, SKIRT))), r, 0.10, r.uniform(0.7, 1.0), 4, None, None, 0.0, f, 0.0)
        for i in range(shoots):
            a = 2.4 * i + r.uniform(-0.3, 0.3); frond(m, (x + 0.42 + 0.05 * math.cos(a), y + 0.1 + 0.05 * math.sin(a), h(x, y)), (math.cos(a), math.sin(a), 1.9), r.uniform(0.9, 1.4), 0.16, int(r.choice((CROWN, THIN))), r, 0.3, 0.9, 4, None, None, 0.0, None, 0.8)
    return m.obj("PalmLeaf", LEAF())


# ---------------------------------------------------------------- preview

def preview(out, only=""):
    import human as H
    H.reset(); S.setup(900, 700, 12); S.world((0.10, 0.12, 0.17), 1.0); W.ground("Sand", (40, 40), 0.8, lambda x, y: 0.0, W.mud("Soil", (0.115, 0.078, 0.050), (0.215, 0.150, 0.098), True, 1.4)); k = [(palm(100, 5.4), 0, 0), (palm(103, 4.6), -3.6, 2.5), (palm(120, 5.0, 1), 3.2, 1.5), (palm(122, 5.6, 2), 4.6, 3.0), (palm(102, 7.0), -1.5, 8.0)]
    for obs, x, y in k:
        print({o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}, flush=True)
        for o in obs:
            o.data.transform(Matrix.Translation((x, y, 0)))
    litter([(x, y, 3, 5 if i < 2 else 0) for i, (_, x, y) in enumerate(k)], lambda x, y: 0.0)
    S.light("AREA", (-4, -7, 3), (0, 0, 3), 900, (1.0, 0.80, 0.55), 1.0); S.light("AREA", (6, 8, 10), (0, 2, 3), 900, (0.55, 0.7, 1.0), 3.0); cam = S.camera((0, 0, 0), (0, 1, 0))
    for n, at, to, lens in (("grove", (0.8, -9.5, 1.7), (0.6, 0, 3.0), 26), ("trunk", (0.8, -1.7, 1.65), (0, 0, 1.45), 30), ("crown", (1.6, -4.2, 2.4), (0, 0, 5.2), 30), ("up", (0.7, -1.3, 1.6), (0, 0, 4.8), 24)):
        if only and n not in only:
            continue
        cam.location = at; S.look(cam, to); cam.data.lens = lens; S.render(os.path.join(out, n + ".png"))


if __name__ == "__main__":
    if sys.argv[1] == "atlas":
        import human as H
        H.reset(); print(atlas(sys.argv[2]))
    else:
        preview(*sys.argv[2:4])
