"""The sinkhole (الدحل): its rock, the three-storey passages under it and the chamber with the wall of mouths.
Registers its worlds in worlds.BUILD.   python cave.py <out.jpg>   writes a sheet of the rock textures."""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, scene as S, worlds as W, places as P
from human import img as H_img
from najdi import cloud, step, whole
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

new, cyl, box, ground, marker, _get = W.new, W.cyl, W.box, W.ground, W.marker, W._get
MAPS, SIZE, KEEP = {}, {}, []                          # finished textures (colour, normal, gloss) and metres per repeat, read by the exporter;
                                             # KEEP: materials it already has pictures of, so that the slow bake is skipped


# ---------------------------------------------------------------- Rock, painted as height fields that repeat

def grain(n, slope, seed, tall=1.0):
    """Repeating noise, stretched upright when tall > 1 and sideways when it is < 1."""
    r = np.random.default_rng(seed); q = np.hypot(np.fft.fftfreq(n)[:, None] * n * tall, np.fft.rfftfreq(n)[None] * n); q[0, 0] = 1e9
    a = np.fft.irfft2(np.fft.rfft2(r.normal(size=(n, n))) / q ** slope, (n, n)); return (a - a.mean()) / a.std()


def blur(a, px):
    f = np.hypot(np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None]); return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (math.pi * f * px) ** 2), a.shape)


def tile(name, T, h, rgb, gloss):
    """h in metres. Hollows are darkened, edges are worn pale."""
    n = h.shape[0]; k = 2 * T / n; gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / k; nr = np.stack([-gx, gy, np.ones_like(gx)], 2); nr /= np.linalg.norm(nr, axis=2, keepdims=True)
    cav = np.clip((h - blur(h, 0.035 * n / T)) / 0.010, -1, 1)[..., None]; rgb = np.clip(rgb * (1 + np.where(cav < 0, 0.62, 0.30) * cav), 0, 1)
    MAPS[name] = (rgb ** (1 / 2.2), nr * 0.5 + 0.5, np.clip(gloss, 0, 1)); SIZE[name] = T; return M.flat(name, tuple(rgb.mean((0, 1))), 0.8)


def lerp(a, b, t):
    return np.array(a) * (1 - t[..., None]) + np.array(b) * t[..., None]


def bedded(name, seed, a, b, wet, beds=9, T=4.0, n=2048):
    """Limestone in beds, with stains where water comes down."""
    r = np.random.default_rng(seed); e = np.cumsum(r.uniform(0.4, 1.6, beds)); e = np.concatenate([[0], e / e[-1]]); y = ((np.arange(n)[:, None] + 0.5) / n + 0.016 * cloud(n, n, 2.1, seed) + 0.0016 * cloud(n, n, 1.4, seed + 1)) % 1
    i = np.clip(np.searchsorted(e, y) - 1, 0, beds - 1); w = (e[i + 1] - e[i]) * T; d = np.minimum((y - e[i]) * T, (e[i + 1] - y) * T); joint = 1 - (1 - step(0.0, 0.07, d)) * step(-0.7, 0.9, cloud(n, n, 1.5, seed + 8)) * r.uniform(0.3, 1, beds)[i]; tone = r.uniform(0, 1, beds)[i]
    lam = 0.5 + 0.5 * np.sin(y * T * 2 * math.pi / T * 46 + 2 * cloud(n, n, 1.8, seed + 2)); c1, c2, c3 = cloud(n, n, 1.7, seed + 3), cloud(n, n, 1.15, seed + 4), cloud(n, n, 0.7, seed + 5)
    crack = np.abs(grain(n, 1.75, seed + 6, 0.55)); crack = 1 - step(0.0, 0.030, crack); chip = step(0.9, 1.5, c2); drip = step(0.5, 1.7, grain(n, 1.45, seed + 7, 9))
    h = joint * 0.030 + lam * 0.0035 * (0.3 + tone) + c1 * 0.012 + c2 * 0.0032 + c3 * 0.0004 - crack * 0.012 - chip * 0.008
    c = lerp(a, b, np.clip(0.42 + 0.20 * c1 + 0.13 * c2 + 0.45 * (tone - 0.5), 0, 1)) * (0.90 + 0.10 * lam)[..., None]; c = c * (1 - 0.6 * crack)[..., None]; c = c * (1 - 0.50 * drip * (0.4 + 0.6 * wet))[..., None]
    return tile(name, T, h, c, 0.10 + 0.05 * c3 + 0.06 * tone + drip * (0.10 + 0.55 * wet))


def flow(name="Flowstone", seed=40, a=(0.25, 0.205, 0.15), b=(0.52, 0.455, 0.355), T=1.6, n=1024):
    """Dripstone: fluted, pale, and wet."""
    f, c1, c2 = grain(n, 1.35, seed, 12), cloud(n, n, 1.7, seed + 1), cloud(n, n, 0.8, seed + 2); ring = 0.5 + 0.5 * np.sin((np.arange(n)[:, None] / n) * 2 * math.pi * 34 + 2.5 * c1)
    return tile(name, T, f * 0.0055 + c1 * 0.005 + c2 * 0.0007 + ring * 0.0016, lerp(a, b, np.clip(0.5 + 0.22 * f + 0.22 * c1, 0, 1)), 0.34 + 0.13 * f + 0.04 * c2)


def silt(name="CaveFloor", seed=50, T=2.5, n=1024):
    """What the floods leave: mud, dried and split, with grit in it."""
    c1, c2, c3 = cloud(n, n, 1.7, seed), cloud(n, n, 0.95, seed + 1), cloud(n, n, 0.6, seed + 2); peb = step(1.25, 1.9, blur(c3, 2.2) / blur(c3, 2.2).std()); wet = step(0.2, 1.2, -c1)
    return tile(name, T, c1 * 0.010 + c2 * 0.0028 + peb * 0.012, lerp((0.105, 0.080, 0.055), (0.225, 0.180, 0.128), np.clip(0.5 + 0.2 * c1 + 0.15 * c2, 0, 1)) + peb[..., None] * 0.07, 0.10 + 0.42 * wet)


def gullet(name="Gullet", seed=60, a=(0.075, 0.034, 0.027), b=(0.29, 0.165, 0.125), T=3.0, n=2048):
    """Rock that has started to look like the inside of something."""
    f = 1 - np.abs(grain(n, 1.7, seed, 2.6)); g = 1 - np.abs(grain(n, 1.5, seed + 1, 3.5)); c1, c2 = cloud(n, n, 1.7, seed + 2), cloud(n, n, 0.8, seed + 3); vein = 1 - step(0.0, 0.05, np.abs(grain(n, 1.8, seed + 4, 0.8)))
    return tile(name, T, f * 0.017 + g * 0.006 + c2 * 0.0004 + vein * 0.004, lerp(a, b, np.clip(0.30 + 0.22 * f + 0.18 * c1, 0, 1)) * (1 - 0.35 * vein)[..., None], 0.40 + 0.16 * f + 0.10 * c1)


ROCK = lambda: _get("tunnel", lambda: bedded("TunnelRock", 11, (0.135, 0.105, 0.075), (0.375, 0.310, 0.230), 0.25))
DRIP = lambda: _get("driprock", lambda: bedded("DripRock", 21, (0.105, 0.095, 0.082), (0.330, 0.300, 0.255), 1.0, 7))
HALL = lambda: _get("hall", lambda: bedded("Limestone", 31, (0.100, 0.075, 0.058), (0.310, 0.245, 0.190), 0.8, 8, 5.0))
FLOW, SILT, GULLET = lambda: _get("flow", flow), lambda: _get("silt", silt), lambda: _get("gullet", gullet)


def _water():
    g = M.G("BlackWater"); v = g.coord(); return g.out(Base_Color=(0.004, 0.005, 0.006), Roughness=0.03, Normal=g.bump(g.noise(v, 3.5, 3), 0.05, 0.01))


# ---------------------------------------------------------------- Shapes the water makes

def bed(z, seed):
    """How far each bed of rock stands back (+) or sticks out (-), with a groove at every joint."""
    q = z / 0.52; i = np.floor(q); t = q - i; r = np.abs(np.sin(i * 127.1 + seed * 311.7) * 43758.5453) % 1; return -0.34 * (r - 0.40) + 0.11 * (2 * t - 1) ** 6


def pieces(co, faces, mi, nr, key, mats, name):
    """Cuts a big mesh into objects by key, keeping its normals so that no seam shows."""
    out = []
    for k in np.unique(key):
        f = faces[key == k]; used, inv = np.unique(f, return_inverse=True); me = bpy.data.meshes.new(name); me.from_pydata(co[used], [], inv.reshape(f.shape)); [me.materials.append(m) for m in mats]
        me.polygons.foreach_set("material_index", mi[key == k].astype(np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.update(); me.normals_split_custom_set_from_vertices(nr[used]); o = C.link(bpy.data.objects.new(f"{name}{k}", me)); o.name = f"{name}{k}"; out.append(whole(o))
    return out


def grab(o):
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); nr = np.empty(len(co)); me.vertices.foreach_get("normal", nr); return co.reshape(-1, 3), nr.reshape(-1, 3)


def slim(o, ratio):
    m = o.modifiers.new("D", "DECIMATE"); m.ratio = ratio; m.use_collapse_triangulate = True; return C.apply_mods(o)


class Drips:
    """Stalactites, stalagmites, pillars and curtains, gathered by 16 m squares."""

    def __init__(self, tree, seed):
        self.t, self.r, self.g = tree, np.random.default_rng(seed), {}

    def bm(self, kind, p):
        return self.g.setdefault((kind, int(p[0] // 16), int(p[1] // 16), round(p[2] / 7)), bmesh.new())

    def roof(self, p, far=9):
        return self.t.ray_cast(Vector(p), Vector((0, 0, 1)), far)[0]

    def turned(self, kind, p, d, prof, seg):
        """prof = [(radius, distance along d)], starting inside the rock."""
        bm = self.bm(kind, p); r = self.r; q = Vector(d).to_track_quat("Z", "Y").to_matrix(); s = float(r.uniform(0, 50)); L = []
        for R_, z in prof:
            L.append([bm.verts.new(Vector(p) + q @ Vector((R_ * k * math.cos(a), R_ * k * math.sin(a), z))) for a in (2 * math.pi * i / seg for i in range(seg)) for k in (1 + 0.24 * noise.noise(Vector((math.cos(a) * 1.3 + s, math.sin(a) * 1.3, z * 2.5))),)])
        for a, b in zip(L, L[1:]):
            for i in range(seg):
                bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
        bm.faces.new(L[-1])

    def spike(self, kind, p, up, R_, L, blunt=0.0, seg=8):
        ph = self.r.uniform(0, 6); n = max(4, int(L / 0.13)); n = min(n, 9)
        dig = 0.12 + 1.5 * R_; self.turned(kind, Vector(p) - Vector((0, 0, dig * up)), (self.r.normal(0, 0.03), self.r.normal(0, 0.03), up), [((R_ * (1 - t) ** (0.35 if blunt else 0.80) + 0.004) * (1 + 0.13 * math.sin(t * 17 + ph)) * (1 + 0.7 * max(0, 1 - t * 6)), t * (L + dig)) for t in (i / n for i in range(n + 1))], seg)

    def pillar(self, p, top, R_, kind="Column", seg=12):
        H = top - p[2] + 0.5; n = max(6, int(H / 0.22)); ph = self.r.uniform(0, 6)
        self.turned(kind, Vector((p[0], p[1], p[2] - 0.25)), (0, 0, 1), [(R_ * (0.50 + 0.95 * abs(2 * t - 0.92) ** 1.7) * (1 + 0.10 * math.sin(t * H * 7 + ph) + 0.05 * math.sin(t * H * 17)), t * H) for t in (i / n for i in range(n + 1))], seg)

    def curtain(self, p, a, L, H, floor):
        """A thin sheet of stone hanging from a crack in the roof."""
        n, m = max(5, int(L / 0.10)), 5; s = self.r.uniform(0, 9); d = Vector((math.cos(a), math.sin(a), 0)); o = Vector((-d.y, d.x, 0)); G = []
        for i in range(n + 1):
            t = i / n; q = Vector(p) + d * (t - 0.5) * L; h = self.roof((q.x, q.y, p[2]))
            if h is None:
                return
            hang = min(H * (math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.6) * (0.75 + 0.35 * noise.noise(Vector((t * 5, s, 0)))), h.z - floor)
            if hang < 0.05:
                return
            G.append([h + Vector((0, 0, 0.10)) + o * 0.055 * (0.3 + j / m) * math.sin(t * L * 13 + s + j * 0.25) - Vector((0, 0, (hang + 0.10) * j / m)) for j in range(m + 1)])
        bm = self.bm("Stalactites", p)
        for w in (0.013, -0.013):
            V = [[bm.verts.new(q + o * w * (1.6 - j / m)) for j, q in enumerate(row)] for row in G]
            for u, v in zip(V, V[1:]):
                for j in range(m):
                    bm.faces.new((u[j], v[j], v[j + 1], u[j + 1]) if w < 0 else (u[j], u[j + 1], v[j + 1], v[j]))

    def done(self, mat):
        for (kind, *_), bm in self.g.items():
            whole(new(kind, bm, mat, True))


def heads(name, size, own=False):
    """The villagers: six heads, a hand and (own) Nayef's, thinned for the game, sharing one picture of dead skin going to stone."""
    F = {i: W.face_mesh(i % 3 != 0, i, [26, 34, 18, 0, 38, 30][i], [0.35, 0.6, 0.2, 0, 0.7, 0.5][i]) for i in range(6)}; F["hand"] = W.hand_mesh(0); thin = {}
    if own:
        F["own"] = W.face_mesh(1, 40, 0, 0)
    for i, (k, o) in enumerate(F.items()):
        o.data.transform(Matrix.Translation((i, 0, 0))); q = thin[k] = C.link(bpy.data.objects.new("thin", o.data.copy())); slim(q, min(1, (500 if k == "hand" else 1500) / (2 * len(o.data.polygons)))); l = q.data.uv_layers[0].uv; a = np.empty(2 * len(l)); l.foreach_get("vector", a); a = a.reshape(-1, 2); lo, hi = a.min(0), a.max(0)
        l.foreach_set("vector", (((a - lo) / (hi - lo) * 0.96 + 0.02 + (i % 3, i // 3)) / 3).astype(np.float32).ravel())
    m = M.dead_skin(H_img("skin_old_caucasian_male_bare.jpg"), pallor=0.95, clay=0.42, tint=(0.46, 0.38, 0.29)); g = M.G.__new__(M.G); g.m, g.t = m, m.node_tree; g.b = g.t.nodes["Principled BSDF"]; s = g.n("SeparateXYZ", i_0=g.n("TexCoord").outputs["Object"]).outputs; c = g.b.inputs["Base Color"].links[0].from_socket
    stone = g.math("MAXIMUM", g.ramp(g.math("ADD", s[1], 0.5), (0.49, 0.0), (0.56, 1.0)), g.ramp(g.math("ADD", s[2], 0.5), (0.32, 1.0), (0.40, 0.0))); c = g.mix(stone, c, g.mix(g.noise(g.coord(), 6, 8, 0.7), (0.085, 0.058, 0.044), (0.24, 0.17, 0.125))); g.out(Base_Color=g.mix(1.0, c, g.ramp(g.n("AmbientOcclusion", samples=6, i_Distance=0.05).outputs["AO"], (0.15, 0.03), (0.60, 0.60), (0.95, 1.10)), "MULTIPLY"))
    for o in F.values():
        o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
    MAPS[name] = None if name in KEEP else bake(list(F.values()), list(thin.values()), size, 4, 0.012); skin = M.flat(name, (0.4, 0.34, 0.27), 0.7)
    for i, (k, o) in enumerate(F.items()):
        bpy.data.objects.remove(o); q = thin[k]; q.data.transform(Matrix.Translation((-i, 0, 0))); bm = bmesh.new(); bm.from_mesh(q.data)
        if k != "hand":                                         # the torn edge of the neck stays inside the rock
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (c := f.calc_center_median()).z < -0.105 and c.y > -0.035], context="FACES")
        bm.to_mesh(q.data); bm.free(); q.data.materials.clear(); q.data.materials.append(skin); q.data.polygons.foreach_set("material_index", np.zeros(len(q.data.polygons), np.int32))
    return thin


def bury(src, name, at, out, s, roll):
    """Something human coming out of the rock. Models look along -Y."""
    q = C.link(bpy.data.objects.new(name, src.data.copy())); q["own_uv"] = 1; q.data.polygons.foreach_set("use_smooth", np.ones(len(q.data.polygons), bool)); f = Vector(out).normalized(); z = Vector((0, 0, 1)); x = f.cross(z).normalized() * -1; z = x.cross(-f).normalized()
    m = Matrix((x, -f, z)).transposed().to_4x4(); q.data.transform(Matrix.Translation(at) @ m @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Scale(s, 4)); return whole(q)


# ================================================================ The mouth in the ground (فتحة الدحل)

def pit_mouth(c):
    """Beds of limestone broken back in steps round the hole, with sand lying on them. Low on the side you arrive from."""
    N, zs = 168, np.concatenate([[0, 0, 0, 0], -np.arange(0.0, 3.0, 0.085), -np.arange(3.0, 12.1, 0.35)]); rs = [6.6, 5.6, 4.9, 4.3]; V = []
    for j, z in enumerate(zs):
        for i in range(N):
            a = 2 * math.pi * i / N; ca, sa = math.cos(a), math.sin(a); o = 0.30 * noise.fractal(Vector((ca * 1.6, sa * 1.6, 3)), 0.9, 2, 4)
            if j < 4:
                r_ = rs[j] + o; b = noise.noise(Vector((ca * r_ * 0.55, sa * r_ * 0.55, 8))); h = (-0.25, 0.03, 0.09, 0.13)[j] + (0.10 * round(b * 3) / 1.5 if j else 0) * (0.35 if sa < -0.4 else 1.0)
            else:
                q = z + 0.18 * noise.noise(Vector((ca * 1.2, sa * 1.2, 1))); r_ = 3.75 - 0.42 * min(1, -z / 1.4) + o * 0.8 + 1.25 * float(bed(q / 0.62, 5)) + 0.13 * noise.fractal(Vector((ca * 5, sa * 5, z * 1.6)), 0.9, 2, 4); h = z + 0.10
            V.append((c[0] + r_ * ca, c[1] + r_ * sa, h))
    K_ = len(zs); I = np.arange(N * K_).reshape(K_, N); J = np.roll(I, -1, 1); me = bpy.data.meshes.new("PitMouth"); me.from_pydata(V, [], np.stack([I[:-1], J[:-1], J[1:], I[1:]], 2).reshape(-1, 4).tolist()); me.materials.append(_get("pit", lambda: bedded("PitRock", 81, (0.20, 0.145, 0.095), (0.46, 0.355, 0.245), 0.1, 10))); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(48)); whole(C.link(bpy.data.objects.new("PitMouth", me))); r = np.random.default_rng(4)
    for _ in range(26):                                          # blocks that broke off the edge, away from the path in
        a = r.uniform(-0.5, math.pi + 0.5); d = r.uniform(4.3, 7.2); s_ = r.uniform(0.18, 0.62); box("Boulder", (c[0] + d * math.cos(a), c[1] + d * math.sin(a), -0.10), (s_ * 1.5, s_ * 1.1, s_ * 0.62), _get("pit", None), 0.12, 0.05, 0.05, r.uniform(0, 3))


# ================================================================ The passages (المسارب)

L1, L2, L3 = 0.0, -7.0, -14.0
NODES = {"S": (0, 0, L1), "A": (0, 11, L1), "B": (-13, 13, L1), "C": (11, 15, L1), "D": (-3, 23, L1), "E": (15, 27, L1), "F": (24, 11, L1), "G": (6, 35, L1), "H": (27, 33, L1),
         "P": (-15, 37, L2), "Q": (-16, 23, L2), "R": (-30, 21, L2), "T": (-4, 16, L2), "U": (-19, 8, L2), "V": (-6, 1, L2), "Wt": (10, 20, L2), "X": (-19, -7, L2), "Y": (7, -9, L2),
         "Z": (26, -12, L3), "a": (28, 4, L3), "b": (16, 11, L3), "c": (18, 25, L3), "d": (4, 28, L3), "e": (-7, 19, L3), "f": (-11, 5, L3)}
EDGES = ["SA", "AB", "AC", "AD", "CE", "CF", "EG", "EH", "GP", "PQ", "QR", "QT", "QU", "TV", ("T", "Wt"), "VX", "VY", "YZ", "Za", "ab", "bc", "cd", "de", "ef"]


def curve(a, b, seed):
    """A tunnel never runs straight: a few control points pushed sideways."""
    a, b = Vector(a), Vector(b); L = (b - a).length; n = max(4, int(L / 1.1)); s = (b - a).to_2d().normalized(); s = Vector((-s.y, s.x, 0)); P = []
    for i in range(n + 1):
        t = i / n; w = math.sin(math.pi * t); P.append(a.lerp(b, t) + s * w * (1.5 * noise.noise(Vector((seed * 3.7, t * 2.2, 1))) + 0.6 * noise.noise(Vector((seed * 1.3, t * 6, 4)))))
    return P


def masarib():
    path, r = [], np.random.default_rng(8)                      # (point, radius, tangent, metres along, metres to the nearest room)
    for i, e in enumerate(EDGES):
        c = curve(NODES[e[0]], NODES[e[1]], i + 1); s = 0.0; D = [0.0]
        for a, b in zip(c, c[1:]):
            s += (b - a).length; D.append(s)
        for k, p in enumerate(c):
            path.append((p, 1.75 + 0.45 * noise.noise(Vector((i, k * 0.33, 9))), (c[min(k + 1, len(c) - 1)] - c[max(k - 1, 0)]).normalized(), D[k], min(D[k], s - D[k])))
    for k, p in NODES.items():
        path.append((Vector(p), 2.5 if k not in "S" else 3.0, Vector((1, 0, 0)), 0.0, 0.0))
    pts = np.array([p[0][:] for p in path]); tan = np.array([p[2][:] for p in path]); along = np.array([p[3] for p in path]); room = np.array([p[4] for p in path]); bm = bmesh.new()
    for p, rad, *_ in path:         # the air: overlapping lumpy balls, fused, then turned inside out
        c = p + Vector((0, 0, rad * 0.72))
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation(c) @ Matrix.Diagonal((1, 1, 1.02, 1)))["verts"]:
            v.co = c + (v.co - c) * (1 + 0.22 * noise.noise(v.co * 0.55))
    # The hole you came down through.
    bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=1.3, radius2=1.1, depth=12, matrix=Matrix.Translation((0, -0.6, 8)))
    cave = new("Air", bm); C.voxel(cave, 0.15); co, nr = grab(cave); n = len(co); fl, ni = np.empty(n), np.empty(n, int)
    for i in range(0, n, 4000):
        q = co[i:i + 4000]; d = ((q[:, None, :2] - pts[None, :, :2]) ** 2).sum(2) + ((q[:, None, 2] - pts[None, :, 2] - 1.2) ** 2) * 1.6; w = np.exp(-d / 1.1); s = w.sum(1); ni[i:i + 4000] = d.argmin(1); fl[i:i + 4000] = np.where(s > 1e-9, (w * pts[None, :, 2]).sum(1) / np.maximum(s, 1e-12), pts[d.argmin(1), 2])
    N3 = lambda f, o=0.0: np.array([noise.noise(Vector(v) * f + Vector((o, 0, 0))) for v in co]); lvl = np.clip(np.round(-fl / 7), 0, 2).astype(int); up = co[:, 2] - fl; side = np.hypot(nr[:, 0], nr[:, 1]); big, mid, dip = N3(0.75), N3(2.1, 5), N3(0.16, 9)
    # Storey 1: beds of dry rock. Storey 2: softened by water, undercut where it stands. Storey 3: ribbed, like a throat.
    s = along[ni] + ((co - pts[ni]) * tan[ni]).sum(1); rib = np.cos(2 * math.pi * s / 0.92 + 1.6 * big + 0.8 * dip); B = bed(co[:, 2] + 0.5 * dip, 3) * side; lump = 0.30 * big + 0.13 * np.abs(mid)
    push = np.select([lvl == 0, lvl == 1], [B + 0.7 * lump, 0.35 * B + 0.9 * lump + 0.26 * np.exp(-((up - 0.24) / 0.15) ** 2) * side], -0.36 * np.maximum(0, rib) ** 1.4 * np.clip((room[ni] - 1.0) / 1.6, 0.25, 1) + 0.55 * lump)
    low = up < 0.12; flat = co.copy(); flat[:, 2] = fl + 0.09 * N3(0.7, 1) + 0.02 * mid; co = np.where(low[:, None], flat, co + nr * push[:, None]); co[:, 2] = np.where(low, co[:, 2], np.maximum(co[:, 2], flat[:, 2])); me = cave.data; me.vertices.foreach_set("co", co.ravel()); me.flip_normals(); me.update(); slim(cave, 0.38); me = cave.data
    co, nr = grab(cave); T = np.empty(len(me.polygons) * 3, np.int64); me.polygons.foreach_get("vertices", T); T = T.reshape(-1, 3); pn = np.empty(len(T) * 3); me.polygons.foreach_get("normal", pn); pn = pn.reshape(-1, 3); cen = co[T].mean(1); fz = np.empty(len(T))
    for i in range(0, len(T), 6000):
        q = cen[i:i + 6000]; fz[i:i + 6000] = pts[(((q[:, None, :2] - pts[None, :, :2]) ** 2).sum(2) + ((q[:, None, 2] - pts[None, :, 2] - 1.2) ** 2) * 1.6).argmin(1), 2]
    st = np.clip(np.round(-fz / 7), 0, 2).astype(int); mi = np.where((pn[:, 2] > 0.72) & (cen[:, 2] < fz + 0.45), 3, st); print("cave faces", len(T), flush=True)
    # Pieces of about 14 m, so that sound has several walls to cross instead of one.
    lv = np.clip(np.round(-(cen[:, 2] - 1.4) / 7), 0, 2); key = (np.floor((cen[:, 0] + 40) / 14) + 10 * np.floor((cen[:, 1] + 20) / 14) + 100 * lv).astype(int); pieces(co, T, mi, nr, key, [ROCK(), DRIP(), GULLET(), SILT()], "KEEP_OC_TUNNEL_"); tree = BVHTree.FromPolygons(co.tolist(), T.tolist()); bpy.data.objects.remove(cave)

    def clear(x, y, z):
        """Metres to the middle of the nearest passage on the same storey."""
        w = np.abs(pts[:, 2] - z) < 2.5; return math.sqrt(((pts[w, :2] - (x, y)) ** 2).sum(1).min())

    K = Drips(tree, 9); boulders = []; pick = lambda a, b: [i for i, p in enumerate(pts) if a >= p[2] > b]
    for ids, groups in ((pick(1, -3), 55), (pick(-3, -10), 105), (pick(-10, -20), 22)):
        for _ in range(groups):
            p, rad = path[int(r.choice(ids))][:2]; a = r.uniform(0, 6.28); c = p + Vector((math.cos(a), math.sin(a), 0)) * rad * r.uniform(0.1, 0.85); water = -10 < p.z < -3
            for j in range(int(r.integers(3, 10))):
                q = c + Vector((r.normal(0, 0.30), r.normal(0, 0.30), 1.0)); h = K.roof(q, 5)
                if h is None or h.z - p.z < 1.9:
                    continue
                away = clear(q.x, q.y, p.z); room_ = h.z - p.z - (1.85 if away < 1.0 else 0.9)
                if room_ < 0.12:
                    continue
                if r.random() < 0.45:                            # straws
                    K.spike("Stalactites", h, -1, r.uniform(0.008, 0.016), min(r.uniform(0.15, 0.8), room_), 1, 4); continue
                L = min(r.uniform(0.2, 1.1) * (1.5 if j == 0 else 0.7), room_); K.spike("Stalactites", h, -1, 0.035 + L * r.uniform(0.07, 0.13), L)
                f = tree.ray_cast(Vector((q.x, q.y, p.z + 0.8)), Vector((0, 0, -1)), 2)[0]
                if f is not None and away > 1.0 and r.random() < 0.7:
                    K.spike("Stalactites", f, 1, r.uniform(0.07, 0.15), r.uniform(0.12, 0.34) * (1.6 if water else 1), 1)
            if r.random() < (0.55 if water else 0.2):
                K.curtain(c + Vector((0, 0, 1.2)), r.uniform(0, 6.28), r.uniform(0.7, 1.9), r.uniform(0.25, 0.75), p.z + 1.85)
            if not water and r.random() < 0.8:                   # fallen blocks along the walls, never in the way
                a = r.uniform(0, 6.28); h = tree.ray_cast(p + Vector((0, 0, 0.35)), Vector((math.cos(a), math.sin(a), 0)), 6)[0]
                if h is not None and (h - p).length > 1.5 and clear(h.x, h.y, p.z) > 1.2:
                    s_ = r.uniform(0.25, 0.60); boulders.append(box("Boulder", h - Vector((math.cos(a), math.sin(a), 0)) * 0.08 + Vector((0, 0, -0.45)), (s_ * 1.3, s_, s_ * 0.9), ROCK() if p.z > -3 else GULLET(), 0.14, 0.10, 0.07, r.uniform(0, 3)))
    W.join(boulders, "Boulders")
    for k in "BDFPQRTUVXY":                                      # pillars at the edges of the rooms
        p = Vector(NODES[k]); done = 0
        for a in r.permutation(24) * math.pi / 12:
            d = Vector((math.cos(a), math.sin(a), 0)); h = tree.ray_cast(p + Vector((0, 0, 0.9)), d, 5)[0]
            if h is None or (h - p).to_2d().length > 3.4:
                continue
            q = p + d * ((h - p).to_2d().length - 0.20); t = K.roof((q.x, q.y, p.z + 0.8), 5)
            if t is not None and clear(q.x, q.y, p.z) > 1.35:
                K.pillar(q, t.z, r.uniform(0.13, 0.24)); done += 1
            if done == 3:
                break
    K.done(FLOW())
    # Near the bottom the rock has people in it.
    F = heads("BuriedSkin", 1024); deep = [i for i, e in enumerate(path) if e[0].z < -12 and e[4] > 0.8]; f_ = Vector(NODES["f"]); used = []
    for i in range(150):
        k = int(r.choice(deep)); p, _, t, *_ = path[k]; sgn = r.choice((-1, 1)); d = Vector((-t.y, t.x, 0)).normalized() * sgn; h, no, *_ = tree.ray_cast(p + Vector((0, 0, r.uniform(0.8, 2.0))), d, 5); near = (p - f_).length
        if h is None or r.random() > 1.15 - near / 38 or any((h - u).length < 0.62 for u in used) or len(used) > 38:
            continue
        used.append(h); hand = r.random() < 0.3; out = (no if no.dot(d) < 0 else -no); out = Vector((out.x, out.y, out.z * 0.3)); s_ = r.uniform(1.0, 1.35); bury(F["hand"] if hand else F[int(r.integers(6))], "TrimBuried", h + out * ((0.05 if hand else 0.02) * s_), out, s_, r.uniform(-0.6, 0.6) * (2 if hand else 1))
    [bpy.data.objects.remove(o) for o in F.values()]
    ground("Water", (46, 52), 2.0, lambda x, y: L2 + 0.17, _water(), (-9, 14))          # the middle storey is flooded to the ankle
    W.lantern((0.9, 1.4, 0.06), 60); S.light("SPOT", (0, -0.6, 11), (0, -0.6, 0), 700, (0.50, 0.64, 1.0), 0.6, 26, name="Shaft"); cyl("Rope", (0.0, -0.6, 0.1), 0.02, 12, _get("rope3", lambda: M.flat("Rope3", (0.16, 0.11, 0.06), 0.95)), 8)
    # Those who came down before: every dead end kept something.
    N = lambda k: NODES[k]; W.lantern((N("B")[0] - 1.0, N("B")[1] + 0.5, 0.06), 0, False); P.jar((N("D")[0] - 0.9, N("D")[1] + 0.7, 0.02), 0.7); W.drum_tar((N("R")[0] - 1.0, N("R")[1] + 0.4, L2 + 0.10), 0.35, 1); P.jar((N("X")[0] - 0.8, N("X")[1] - 0.6, L2 + 0.02), 0.8)
    mk = lambda n, k, rz=0.0, dx=0, dy=0: marker(n, (N(k)[0] + dx, N(k)[1] + dy, N(k)[2] + 0.08), rz)
    mk("SPAWN_player", "S", math.pi, 0, 0.6); mk("EXIT_dahl", "f"); mk("LEVEL_2", "P"); mk("LEVEL_3", "Z")
    for f, k, ends in (("FORK_0", "A", "BD"), ("FORK_1", "C", "F"), ("FORK_2", "E", "H"), ("FORK_3", "Q", "RU"), ("FORK_4", "T", ("Wt",)), ("FORK_5", "V", "X")):
        mk(f, k)
        for i, e in enumerate(ends):
            mk(f"{f}_END_{i}", e)
    mk("TAPE_10", "Wt", 0, 0.8, 0.5); mk("PATROL_10", "D"); mk("PATROL_11", "C"); mk("PATROL_12", "E"); mk("PATROL_20", "Q"); mk("PATROL_21", "T"); mk("PATROL_22", "V"); mk("PATROL_30", "a"); mk("PATROL_31", "c"); mk("PATROL_32", "e"); mk("DIRECTOR_0", "B"); mk("DIRECTOR_1", "H"); mk("DIRECTOR_2", "R"); mk("DIRECTOR_3", "X"); mk("DIRECTOR_4", "d")
    x = N("H"); P.paper("EV_6", (x[0] + 0.6, x[1] + 0.4, x[2] + 0.10), 0.7); S.world((0.003, 0.004, 0.006), 1)


# ================================================================ The wall of mouths (فم الدحل)

WIDE, HIGH = 11.5, 7.6


def gape(x, z):
    """1 on the lips of one huge screaming mouth, less inside it."""
    q = z - 2.50 + 0.13 * x * x; return np.hypot(x / 1.80, q / np.where(q > 0, 0.98, 1.42)) / (1 + 0.05 * np.sin(np.arctan2(q, x) * 3 + 1.0) + 0.03 * np.sin(np.arctan2(q, x) * 7))


def front(x, z):
    """How far the wall stands out towards the chamber. The edges lean in, so that it closes round you."""
    lump = np.vectorize(lambda a, b: 0.42 * noise.fractal(Vector((a * 0.45, b * 0.45, 7)), 0.9, 2, 5) + 0.05 * noise.noise(Vector((a * 2.1, b * 2.1, 3))))(x, z); e = gape(x, z); a = np.arctan2(z - 2.4, x)
    lips = 0.44 * np.exp(-((e - 1.13) / 0.15) ** 2) * (1 + 0.10 * np.sin(a * 46)); hole = np.where(e < 0.98, 3.0 * (1 - np.minimum(1, e / 0.98)) ** 0.42 - 0.07 * np.cos(e * 30), 0)
    return lump + 0.052 * x * x + 0.30 * np.maximum(0, z - 5.0) ** 2 + lips - hole


def mouth_wall(size=2048, samples=3):
    """The people of the village in one wet wall. Sculpted fine, then baked onto a light mesh seen from the front.
    The heads keep their own geometry and picture: a voxel remesh, which would fuse them with the rock, wipes out every face."""
    F = heads("MouthHeads", 2048, True); r = np.random.default_rng(11); name = (2.62, 1.52, 2.0); placed, tries = [name], 0; e_at = lambda x, z: float(gape(np.array(x), np.array(z)))
    while len(placed) < 125 and tries < 9000:                   # big heads first, small ones in the gaps, thinning out towards the edges
        tries += 1; x, z = r.normal(0, 2.5), r.uniform(0.35, HIGH - 0.7); s = r.uniform(2.1, 3.0) if tries < 500 else r.uniform(1.3, 2.1)
        if abs(x) > WIDE / 2 - 0.5 or e_at(x, z) < 1.34 + 0.055 * s or any(math.hypot((x - a) * 1.12, (z - b) * 0.88) < 0.108 * (s + c) for a, b, c in placed) or (abs(x - name[0]) < 0.62 + 0.05 * s and 0.62 < z < 1.42) or r.random() < abs(x) / 9 + max(0, z - 4.5) / 5:
            continue
        placed.append((x, z, s))
    hands = []
    while len(hands) < 46:
        x, z = r.normal(0, 2.6), r.uniform(0.2, HIGH - 1.0)
        if abs(x) > WIDE / 2 - 0.4 or e_at(x, z) < 1.22 or any(math.hypot(x - a, z - b) < 0.095 * c for a, b, c in placed) or (abs(x - name[0]) < 0.75 and 0.62 < z < 1.4):
            continue
        hands.append((x, z, r.uniform(1.4, 2.1)))
    pa = np.array(placed)
    def skin(x, z):
        """The rock swells where someone is pushing through it."""
        x, z = np.asarray(x, float), np.asarray(z, float); d = np.zeros(x.shape)
        for a, b, s in pa:
            d = np.maximum(d, 0.115 * s * np.exp(-(((x - a) * 1.1) ** 2 + ((z - b) * 0.85) ** 2) / (0.135 * s) ** 2))
        return front(x, z) + d
    def sheet(nm, res):
        nx, nz = int(WIDE / res), int(HIGH / res); X, Z = np.meshgrid(np.linspace(-WIDE / 2, WIDE / 2, nx + 1), np.linspace(-0.3, HIGH, nz + 1)); I = np.arange(X.size).reshape(X.shape); me = bpy.data.meshes.new(nm); me.from_pydata(np.stack([X, -skin(X, Z), Z], 2).reshape(-1, 3).tolist(), [], np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 4).tolist()); return C.link(bpy.data.objects.new(nm, me))
    hi, lo = sheet("High", 0.024), sheet("FamAlDahl", 0.085)
    for i, (x, z, s) in enumerate(placed + hands):
        k = "own" if i == 0 else int(r.integers(6)) if i < len(placed) else "hand"; b = float(front(np.array(x), np.array(z))); out = Vector((-0.10 * x + r.normal(0, 0.22), -1, -0.11 * (z - 1.9) + r.normal(0, 0.12))) if i else Vector((-0.25, -1, 0)); out.normalize(); c = Vector((x, -b, z)) + out * ((0.105 if i < len(placed) else 0.03) * s); roll = 0 if i == 0 else r.uniform(-0.55, 0.55) if i < len(placed) else r.uniform(-1.5, 1.5)
        bury(F[k], "FamAlDahl", c, out, s, roll)
    [bpy.data.objects.remove(o) for o in F.values()]
    # Teeth: rows of worn stumps with a few long fangs of dripstone. They and the tongue are painted on their own.
    bm = bmesh.new()
    for up in (1, -1):
        for deg in np.arange(24, 157, 8.6 if up > 0 else 9.6):
            if r.random() < 0.12:
                continue
            a = math.radians(deg + r.uniform(-1, 1)) * up; h = 0.98 if up > 0 else 1.42; x = 1.80 * 1.10 * math.cos(a); z = 2.50 - 0.13 * x * x + h * 1.10 * math.sin(a); fang = r.random() < 0.2; R_ = r.uniform(0.085, 0.120); L = (r.uniform(0.62, 0.85) if fang else r.uniform(0.34, 0.48)) * (0.6 + 0.4 * abs(math.sin(a))); d = Vector((-0.35 * math.cos(a), -0.12, -up)).normalized(); q = d.to_track_quat("Z", "Y").to_matrix(); p = Vector((x, -float(front(np.array(x), np.array(z))) + 0.16, z)); s = r.uniform(0, 50); rows = []
            for k, t in ((0.9, 0), (1.0, 0.25), (1.04, 0.5), (0.80, 0.74), (0.46, 0.92), (0.10, 1.0)) if not fang else ((1.0, 0), (0.92, 0.25), (0.66, 0.5), (0.40, 0.75), (0.16, 0.95), (0.03, 1.0)):
                rows.append([bm.verts.new(p + q @ Vector((R_ * k * w * math.cos(b), R_ * k * w * 0.8 * math.sin(b), t * L))) for b in (2 * math.pi * m / 11 for m in range(11)) for w in (1 + 0.22 * noise.noise(Vector((math.cos(b) + s, math.sin(b), t * 3))),)])
            for u, v in zip(rows, rows[1:]):
                for m in range(11):
                    bm.faces.new((u[m], u[(m + 1) % 11], v[(m + 1) % 11], v[m]))
            bm.faces.new(rows[-1])
    whole(new("FamAlDahl", bm, FLOW(), True))
    bm = bmesh.new(); P_ = [(2.2, 1.35, 0.55), (1.2, 1.42, 0.62), (0.4, 1.50, 0.60), (-0.15, 1.52, 0.56), (-0.55, 1.42, 0.52), (-0.80, 1.12, 0.46), (-0.86, 0.75, 0.42), (-0.90, 0.40, 0.45), (-1.02, 0.10, 0.62), (-1.30, -0.12, 0.85)]; L = []
    for j in range(37):                                          # the tongue, or a flow of stone that looks like one, down into the water
        q = j / 36 * (len(P_) - 1); i = min(int(q), len(P_) - 2); t = q - i; y, z, w = (a + (b - a) * t for a, b in zip(P_[i], P_[i + 1])); y2, z2, _ = P_[i + 1]; d = Vector((0, y2 - P_[i][0], z2 - P_[i][1])).normalized(); nrm = Vector((0, d.z, -d.y)) * (1 if d.y < 0 else -1); row = []
        for m in range(18):
            a = 2 * math.pi * m / 18; u = math.cos(a); row.append(bm.verts.new(Vector((0.07 * math.sin(q) + u * w, y, z)) + nrm * (math.sin(a) * 0.17 - 0.09 * math.exp(-(u * 4) ** 2) + 0.05 * noise.noise(Vector((u * 2.5, q * 1.5, 3))))))
        L.append(row)
    for a, b in zip(L, L[1:]):
        for m in range(18):
            bm.faces.new((a[m], a[(m + 1) % 18], b[(m + 1) % 18], b[m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); whole(new("FamAlDahl", bm, GULLET(), True))
    co, _ = grab(hi); print("wall", len(co), "heads", len(placed), flush=True)
    e = gape(co[:, 0], co[:, 2]); fx = np.zeros((len(co), 4), np.float32); fx[:, 3] = 1
    fx[:, 0] = np.exp(-((e - 1.10) / 0.17) ** 2); fx[:, 1] = 1 - step(0.70, 1.0, e); at_ = hi.data.color_attributes.new("FX", "FLOAT_COLOR", "POINT"); at_.data.foreach_set("color", fx.ravel())
    for o in (hi, lo):
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
    hi.data.materials.append(wall_paint(name)); me = lo.data; co, _ = grab(lo); vi = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", vi)
    uv = me.uv_layers.new(name="UVMap"); uv.uv.foreach_set("vector", np.stack([(co[vi, 0] + WIDE / 2 + 0.05) / (WIDE + 0.1), (co[vi, 2] + 0.35) / (HIGH + 0.45)], 1).astype(np.float32).ravel())
    MAPS["MouthWall"] = None if "MouthWall" in KEEP else bake([hi], [lo], size, samples, 0.05); bpy.data.objects.remove(hi); lo.data.materials.append(M.flat("MouthWall", (0.3, 0.22, 0.17), 0.5)); lo["own_uv"] = 1; return [o for o in bpy.data.objects if o.name.startswith("FamAlDahl")]


def wall_paint(name):
    g = M.G("WallHigh"); fx = g.n("SeparateColor", i_0=g.n("VertexColor", layer_name="FX").outputs[0]).outputs; v = g.coord(); n1, n2, n3 = g.noise(v, 0.9, 9, 0.65, 0.5), g.noise(v, 7, 9, 0.7), g.noise(v, 55, 5, 0.7); run = g.ramp(g.noise(g.coord(scale=(5, 5, 0.35), warp=0.3), 1.6, 7, 0.6), (0.50, 0.0), (0.66, 1.0)); vein = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=g.coord(warp=0.10), i_Scale=11.0).outputs[0], (0.0, 1.0), (0.04, 0.0))
    from PIL import ImageFont; f = os.path.join(W.FONTS, "aref-ruqaa.ttf"); im = M.arabic_image(["نايف"], f, (1024, 512), 300, (0, 0, 0), 0.0, strokes=5); t = g.n("TexCoord").outputs["Object"]; s = g.n("SeparateXYZ", i_0=t).outputs; u = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", s[0], name[0]), 1 / 0.96), 0.5); w = g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", s[2], 1.02), 1 / 0.48), 0.5)
    q = g.n("TexImage"); q.image = im; q.extension = "CLIP"; g.set(q.inputs[0], g.n("CombineXYZ", i_0=u, i_1=w).outputs[0]); cut = q.outputs[1]
    c = g.mix(n1, (0.075, 0.052, 0.040), (0.285, 0.205, 0.150)); c = g.mix(g.math("MULTIPLY", run, 0.55), c, (0.040, 0.026, 0.021))
    c = g.mix(g.math("MULTIPLY", fx[0], 0.62), c, g.mix(n2, (0.070, 0.030, 0.024), (0.205, 0.105, 0.080))); c = g.mix(fx[1], c, g.mix(n2, (0.030, 0.007, 0.006), (0.115, 0.034, 0.027)))
    ao = g.n("AmbientOcclusion", samples=6, i_Distance=0.30).outputs["AO"]; c = g.mix(1.0, c, g.ramp(ao, (0.12, 0.04), (0.55, 0.62), (0.95, 1.12)), "MULTIPLY"); c = g.mix(cut, c, (0.012, 0.007, 0.006))
    rough = g.math("SUBTRACT", g.math("ADD", 0.80, g.math("MULTIPLY", n3, 0.18)), g.math("ADD", g.math("MULTIPLY", g.math("MAXIMUM", fx[0], fx[1]), 0.45), g.math("MULTIPLY", run, 0.38)), True)
    h = g.math("ADD", g.math("MULTIPLY", n2, 0.5), g.math("MULTIPLY", n3, 0.22)); nrm = g.bump(h, 0.55, 0.02); nrm = g.bump(vein, 0.35, 0.006, nrm); nrm = g.bump(g.math("SUBTRACT", 1.0, cut), 1.0, 0.035, nrm); return g.out(Base_Color=c, Roughness=rough, Normal=nrm)


def bake(hi, lo, size, samples, reach):
    """Colour, normal and gloss of fine meshes on light ones that share one picture."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.use_denoising = False; sc.render.bake.margin = 6; sc.render.bake.use_clear = False; m = bpy.data.materials.new("Target"); m.use_nodes = True; out = []
    for o in lo:
        o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
    for typ in ("DIFFUSE", "NORMAL", "ROUGHNESS"):
        im = bpy.data.images.new("bk", size, size); im.colorspace_settings.name = "sRGB" if typ == "DIFFUSE" else "Non-Color"; im.generated_color = (0.5, 0.5, 1, 1) if typ == "NORMAL" else (0.3, 0.25, 0.2, 1); nd = m.node_tree.nodes.new("ShaderNodeTexImage"); nd.image = im; m.node_tree.nodes.active = nd; sc.cycles.samples = samples if typ == "DIFFUSE" else 1
        for a, b in zip(hi, lo):
            bpy.ops.object.select_all(action="DESELECT"); a.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.bake(type=typ, use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.4, **({"pass_filter": {"COLOR"}} if typ == "DIFFUSE" else {}))
        a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(size, size, 4)[::-1]; out.append(a[..., :3] if typ != "ROUGHNESS" else 1 - a[..., 0]); bpy.data.images.remove(im); print("baked", typ, flush=True)
    for o in lo:
        o.data.materials.clear()
    return out


# ================================================================ The chamber

def dahl():
    for o in mouth_wall():
        o.location.y += 13
    r = np.random.default_rng(5); N, K = 150, 178; sm = lambda a, b, x: step(a, b, np.asarray(x, float)); G = np.empty((K, N, 3)); ang = 2 * math.pi * np.arange(N) / N; ca, sa = np.cos(ang), np.sin(ang); sq = lambda v: np.sign(v) * np.abs(v) ** 0.62
    bottom = lambda x, y: -0.15 + 0.046 * x * x + 0.18 * float(1 - sm(-3.5, -0.5, y)) + 0.05 * noise.noise(Vector((x * 0.8, y * 0.8, 1)))
    for j in range(K):                                           # a long hall that opens out and ends at the wall
        y = -9 + j / (K - 1) * 26.4; f = float(sm(10.0, 13.0, y)); rad = 3.3 + 2.0 * max(0, min(1, (y + 1) / 9)) + 0.5 * math.sin(y * 0.8); k = np.array([1 + 0.30 * noise.fractal(Vector((c * 1.4, y * 0.28, s * 1.4)), 0.9, 2, 5) for c, s in zip(ca, sa)]); m = 1 + 0.35 * (k - 1)
        x = rad * k * ca; z = 2.1 + rad * 0.86 * k * sa; x += (4.95 * m * sq(ca) - x) * f; z += (2.9 + 3.5 * m * sq(sa) - z) * f; dip = noise.noise(Vector((3, y * 0.22, 0))); d = bed(z + 0.7 * dip, 8) * np.abs(ca) * 1.25 + np.array([0.16 * noise.fractal(Vector((a * 1.5, y * 1.5, b * 1.5)), 0.9, 2, 4) for a, b in zip(x, z)])
        x += ca * d; z += sa * d * 0.8; G[j] = np.stack([x, np.full(N, y) + 0.10 * np.sin(z * 9 + y), np.maximum(z, [bottom(a, y) for a in x])], 1)
    co = G.reshape(-1, 3); I = np.arange(N * K).reshape(K, N); J = np.roll(I, -1, 1); q = np.stack([I[:-1], J[:-1], J[1:], I[1:]], 2).reshape(-1, 4); me = bpy.data.meshes.new("Cave"); ends = [G[-1].mean(0).tolist(), G[0].mean(0).tolist()]; me.from_pydata(co.tolist() + ends, [], q.tolist() + [[int(a), int(b), N * K] for a, b in zip(I[-1], J[-1])] + [[int(b), int(a), N * K + 1] for a, b in zip(I[0], J[0])]); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    [me.materials.append(m) for m in (HALL(), SILT())]; pn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("normal", pn); ce = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("center", ce); me.polygons.foreach_set("material_index", ((np.abs(pn[2::3]) > 0.8) & (ce[2::3] < 0.75)).astype(np.int32)); cave = whole(C.link(bpy.data.objects.new("Cave", me))); tree = BVHTree.FromObject(cave, bpy.context.evaluated_depsgraph_get())
    D = Drips(tree, 6); foot = lambda x, y: tree.ray_cast(Vector((x, y, 1.0)), Vector((0, 0, -1)), 3)[0]
    for _ in range(95):
        cx, cy = r.uniform(-4.4, 4.4), r.uniform(-7.5, 11.0)
        for j in range(int(r.integers(3, 9))):
            x, y = cx + r.normal(0, 0.35), cy + r.normal(0, 0.35); h = D.roof((x, y, 1.6))
            if h is None or h.z < 2.6:
                continue
            L = min(r.uniform(0.25, 1.9) * (1 if j == 0 else 0.55), h.z - (2.2 if abs(x) < 2 else 1.2))
            if L < 0.12:
                continue
            thin = r.random() < 0.35; D.spike("Stalactites", h, -1, r.uniform(0.010, 0.018) if thin else 0.04 + L * r.uniform(0.07, 0.12), L, int(thin), 4 if thin else 9); f = foot(x, y)
            if not thin and f is not None and abs(x) > 2.1 and r.random() < 0.6 and (y < 7.6 or abs(x) > 3.6):
                D.spike("Mite", f, 1, r.uniform(0.10, 0.22), r.uniform(0.2, 0.9), 1, 9)
        if r.random() < 0.45:
            D.curtain(Vector((cx, cy, 1.6)), r.uniform(0, 6.28), r.uniform(1.0, 2.6), r.uniform(0.4, 1.3), 2.3)
    # Pillars frame the way in, and organ pipes of stone run down the walls behind them.
    for x, y, R_ in ((-3.15, 3.6, 0.42), (3.25, 4.2, 0.50), (-3.7, 7.4, 0.30), (3.9, 8.0, 0.26), (-2.7, -2.6, 0.24), (2.8, -3.4, 0.28)):
        t, f = D.roof((x, y, 1.0)), foot(x, y)
        if t is not None and f is not None:
            D.pillar(f, t.z, R_, "Column", 18); [D.pillar(f + Vector((R_ * 1.2 * math.cos(a), R_ * 1.2 * math.sin(a), 0)), t.z, R_ * r.uniform(0.25, 0.45), "Column", 10) for a in r.uniform(0, 6.28, 3)]
    for y in np.concatenate([np.arange(-6, -3.5, 0.33), np.arange(0.2, 2.6, 0.30), np.arange(5.0, 10.2, 0.32)]):
        for sx in (-1, 1):
            h = tree.ray_cast(Vector((0, y, 1.5)), Vector((sx, 0, 0)), 9)[0]
            if h is not None and r.random() < 0.72:
                x = h.x + sx * 0.10; f = foot(x - sx * 0.40, y); D.spike("Trim", (x, y, (f.z if f is not None else 0) - 0.1), 1, r.uniform(0.20, 0.36), r.uniform(0.7, 2.7), 1, 10)
    D.done(FLOW()); ground("Water", (9, 14), 1.0, lambda x, y: 0.035, _water(), (0, 6))
    # The drums of that last night came down with them.
    for i, (x, y, t) in enumerate(((-1.9, 2.4, 0.5), (2.0, 5.6, 1.2), (-1.5, 8.3, 0.25), (1.2, -3.6, 0.0))):
        W.drum_tar((x, y, max(0.02, bottom(x, y))), t, i)
    W.lantern((2.35, 9.0, bottom(2.35, 9.0) + 0.03), 62); W.lantern((-2.6, 9.4, bottom(-2.6, 9.4) + 0.03), 40); W.lantern((-2.3, 0.6, bottom(-2.3, 0.6) + 0.03), 0, False); S.light("SPOT", (0, -6.5, 12), (0, -6.5, 0), 900, (0.50, 0.64, 1.0), 0.6, 26, name="Shaft"); marker("LIGHT_shaft", (0, -6.5, 5)); S.light("AREA", (0, 14.6, 2.4), (0, 10, 2.4), 30, (0.85, 0.10, 0.05), 0.8, name="Throat"); marker("LIGHT_throat", (0, 13.8, 2.4))
    cyl("Rope", (0.0, -6.5, 0.1), 0.02, 9, _get("rope3", lambda: M.flat("Rope3", (0.16, 0.11, 0.06), 0.95)), 8); marker("SPAWN_player", (0, -6, 0.1), math.pi); marker("CREATURE_fam", (0, 11.6, 0.1)); marker("DIRECTOR_0", (-2.6, -1, 0.1)); marker("DIRECTOR_1", (2.6, -1, 0.1)); marker("DIRECTOR_2", (0, -6.5, 0.1)); marker("TRIG_wall", (0, 5.5, 0.1)); marker("TAPE_06", (1.6, 1.2, 0.1)); S.world((0.004, 0.005, 0.007), 1)


W.BUILD.update(masarib=masarib, dahl=dahl)

if __name__ == "__main__":
    from PIL import Image
    for f in (ROCK, DRIP, HALL, GULLET, FLOW, SILT):
        f()
    J = lambda a: Image.fromarray((np.dstack([a] * 3) if a.ndim == 2 else a).__mul__(255).clip(0, 255).astype(np.uint8)).resize((420, 420)); out = Image.new("RGB", (420 * len(MAPS), 1260)); [out.paste(J(a), (420 * i, 420 * k)) for i, m in enumerate(MAPS.values()) for k, a in enumerate(m)]; out.save(sys.argv[1])
