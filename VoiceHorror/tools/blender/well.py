"""القليب: a hand-dug well. A dry-stone ring over a real shaft with water at the bottom, forked trunks (الزرانيق),
the wooden pulley (المحّالة), its rope (الرشا), the leather bucket (الدلو) and the trough (الحوض).
Every mesh lays out its own UVs in metres (own_uv), so export_worlds.py keeps them and does not thin the mesh.
   python well.py preview <outdir>"""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, scene as S, worlds as W
from mathutils import Vector, Matrix, noise

HUB, GROOVE = 2.15, 0.30     # the pulley's axle height and the radius the rope runs on (LevelBuilders.cs uses both)
WATER = -6.2
STONE_T, WOOD_T, ROPE_T, SKIN_T = 2.0, 2.5, 0.12, 0.8      # metres per texture tile (TILE in export_worlds.py)


# ---------------------------------------------------------------- materials

def stone_mat(name, a, b, rough=0.9):
    g = M.G(name); v = g.coord(); n = g.noise(v, 2.6, 9, 0.62, 0.4); fine = g.noise(v, 42, 7, 0.7); pit = g.ramp(g.noise(v, 21, 5, 0.6), (0.30, 1.0), (0.42, 0.0))
    c = g.mix(g.ramp(n, (0.30, 0.0), (0.70, 1.0)), a, b); c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(v, 6.5, 8, 0.7, 0.6), (0.52, 0.0), (0.70, 1.0)), 0.55), c, tuple(x * 0.45 for x in a)); c = g.mix(g.math("MULTIPLY", pit, 0.6), c, tuple(x * 0.3 for x in a))
    c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(v, 11, 7, 0.75), (0.58, 0.0), (0.72, 1.0)), 0.35), c, tuple(min(1, x * 1.35) for x in b))
    h = g.math("SUBTRACT", g.math("ADD", g.math("MULTIPLY", n, 0.5), g.math("MULTIPLY", fine, 0.35)), g.math("MULTIPLY", pit, 0.5))
    return g.out(Base_Color=c, Roughness=g.mix(n, (rough,) * 3, (max(0.05, rough - 0.12),) * 3), Normal=g.bump(h, 0.9, 0.022))


def rope_mat():
    """Twisted palm fibre; the strands repeat exactly once per tile side, so the texture is seamless."""
    g = M.G("WellRope"); s = g.n("SeparateXYZ", i_0=g.n("TexCoord").outputs["Object"]).outputs; ph = g.math("MULTIPLY", g.math("ADD", s[0], s[2]), 2 * math.pi * 4 / ROPE_T)
    w = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", ph, 0.5))); f = g.noise(g.coord(scale=(1, 1, 1)), 260, 5, 0.7)
    c = g.mix(w, (0.060, 0.036, 0.018), (0.34, 0.23, 0.125)); c = g.mix(g.math("MULTIPLY", f, 0.55), c, (0.15, 0.092, 0.046))
    return g.out(Base_Color=c, Roughness=0.93, Normal=g.bump(g.math("ADD", w, g.math("MULTIPLY", f, 0.35)), 0.9, 0.004))


def hide_mat():
    g = M.G("WellHide"); v = g.coord(); n = g.noise(v, 7, 8, 0.65, 0.5); cr = g.cracks(g.coord(warp=0.1), 26, 0.05)
    c = g.mix(n, (0.055, 0.026, 0.014), (0.17, 0.085, 0.042)); c = g.mix(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, cr), 0.5), c, (0.020, 0.011, 0.007))
    return g.out(Base_Color=c, Roughness=g.mix(n, (0.50,) * 3, (0.78,) * 3), Normal=g.bump(g.math("ADD", g.math("MULTIPLY", cr, 0.4), g.noise(v, 60, 5)), 0.6, 0.004))


def water_mat():
    """Still, dark water with dust and a little scum on it."""
    g = M.G("WellWater"); v = g.coord(); dust = g.ramp(g.noise(v, 5, 9, 0.75, 1.2), (0.54, 0.0), (0.72, 1.0)); speck = g.ramp(g.noise(v, 90, 3, 0.6), (0.62, 0.0), (0.68, 1.0))
    c = g.mix(g.math("MULTIPLY", dust, 0.6), (0.006, 0.007, 0.006), (0.060, 0.048, 0.028)); c = g.mix(g.math("MULTIPLY", speck, 0.7), c, (0.13, 0.10, 0.055))
    return g.out(Base_Color=c, Roughness=g.mix(g.math("MAXIMUM", dust, speck), (0.10,) * 3, (0.60,) * 3), Normal=g.bump(g.math("ADD", g.noise(v, 7, 3), g.math("MULTIPLY", speck, 0.1)), 0.25, 0.02))


STONES = (("WellStoneA", (0.25, 0.185, 0.125), (0.43, 0.34, 0.235), 0.92), ("WellStoneB", (0.17, 0.120, 0.082), (0.32, 0.235, 0.160), 0.92), ("WellStoneWet", (0.050, 0.042, 0.034), (0.125, 0.102, 0.078), 0.50))
def STONE(i): return W._get("ws%d" % i, lambda: stone_mat(*STONES[i]))
def ROPE(): return W._get("wrope", rope_mat)
def HIDE(): return W._get("whide", hide_mat)
def WET(): return W._get("wwater", water_mat)


# ---------------------------------------------------------------- meshes with their own UVs

def make(name, V, F, UV, mats, mi=None, sharp=38):
    """UV: one (u, v) per face corner, in the order of F."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in f) for f in F]); l = me.uv_layers.new(name="UVMap"); l.uv.foreach_set("vector", np.asarray(UV, np.float32).ravel())
    for m in mats:
        me.materials.append(m)
    if mi is not None:
        me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); o = C.link(bpy.data.objects.new(name, me)); o["own_uv"] = 1
    if sharp:
        me.set_sharp_from_angle(angle=math.radians(sharp))
    return o


def project(V, F, t, off=(0, 0)):
    """Box projection per face, in tiles."""
    out = []
    for f in F:
        q = V[f]; n = np.abs(np.cross(q[1] - q[0], q[2] - q[0]) + (np.cross(q[2] - q[0], q[3] - q[0]) if len(f) > 3 else 0)); a = int(n.argmax()); out.append(q[:, [[1, 2], [0, 2], [0, 1]][a]] / t + off)
    return np.concatenate(out)


_grid = {}
def grid(k):
    """A cube of k x k faces a side: points in [-1, 1] and quads that face outward."""
    if k not in _grid:
        idx, P, F = {}, [], []
        def at(p):
            q = tuple(np.round(p, 5))
            if q not in idx:
                idx[q] = len(P); P.append(q)
            return idx[q]
        for ax in range(3):
            for s in (-1, 1):
                e = np.zeros(3); e[ax] = s; u = np.zeros(3); u[(ax + 1) % 3] = 1; v = np.cross(e, u); T = np.linspace(-1, 1, k + 1)
                for i in range(k):
                    for j in range(k):
                        F.append([at(e + u * T[a] + v * T[b]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
        _grid[k] = np.array(P), np.array(F)
    return _grid[k]


class Pile:
    """Many stones in one mesh."""
    def __init__(self, seed):
        self.r = np.random.default_rng(seed); self.V, self.F, self.U, self.M, self.n = [], [], [], [], 0

    def shape(self, k, round_=7.0, chips=5, bump=0.055):
        r = self.r; P, F = grid(k); a = np.abs(P); p = P * (a.max(1) / (a ** round_).sum(1) ** (1 / round_))[:, None]
        for _ in range(chips):       # knocked-off corners leave flat faces
            n = r.normal(size=3); n /= np.linalg.norm(n); d = p @ n; lim = d.max() * r.uniform(0.72, 0.92); p = p - np.outer(np.maximum(0, d - lim), n)
        s = Vector(r.uniform(-50, 50, 3)); p = p + p * np.array([noise.fractal(Vector(q) * 1.5 + s, 0.9, 2.1, 3) for q in p])[:, None] * bump * 1.6
        return p, F

    def add(self, V, F, mat, keep=None):
        F = F if keep is None else F[keep]; self.U.append(project(V, F, STONE_T, self.r.uniform(0, 1, 2))); self.V.append(V); self.F.append(F + self.n); self.M.append(np.full(len(F), mat)); self.n += len(V)

    def course(self, z0, z1, r0, r1, wide, mats, k=4, gap=0.012, front=0, wobble=0.012, worn=False):
        """One ring of stones. front: +1 keeps only what shows from outside, -1 from inside."""
        r = self.r; w = []
        while sum(w) < 2 * math.pi:
            w.append(r.uniform(*wide) / ((r0 + r1) / 2))
        w = np.array(w) * 2 * math.pi / sum(w); a0 = r.uniform(0, 1)
        for da in w:
            p, F = self.shape(k); g = gap / ((r0 + r1) / 2); h = r.normal(0, wobble); a = a0 + da / 2 + p[:, 1] * (da / 2 - g) + p[:, 2] * r.normal(0, 0.018); rr = (r0 + r1) / 2 + p[:, 0] * (r1 - r0) / 2 + r.normal(0, wobble) + p[:, 2] * r.normal(0, 0.012)
            z = (z0 + z1) / 2 + h * 0.4 + p[:, 2] * ((z1 - z0) / 2 - gap * 0.5) * r.uniform(0.94, 1.04) + p[:, 1] * r.normal(0, 0.012)
            if worn:                 # the rope of generations has cut into the lip
                d = np.arctan2(np.sin(a + math.pi / 2), np.cos(a + math.pi / 2)); z = z - 0.030 * np.exp(-(d / 0.20) ** 2) * np.clip((1.30 - rr) / 0.25, 0, 1) * np.clip(p[:, 2], 0, 1)
            V = np.stack([rr * np.cos(a), rr * np.sin(a), z], 1); c = V[F].mean(1); rc = np.hypot(c[:, 0], c[:, 1]); mid = (r0 + r1) / 2
            keep = None if not front else (rc > mid - 0.02 if front > 0 else rc < mid + 0.02)
            self.add(V, F, r.choice(len(mats[0]), p=mats[1]) if len(mats[0]) > 1 else 0, keep); self.M[-1][:] = mats[0][self.M[-1][0]]; a0 += da

    def loose(self, c, size, mat, k=3):
        p, F = self.shape(k, 3.2); q = Matrix.Rotation(self.r.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(self.r.normal(0, 0.25), 3, "X"); V = (p * size) @ np.array(q).T + np.asarray(c); self.add(V, F, mat)

    def done(self, name):
        return make(name, np.concatenate(self.V), np.concatenate(self.F), np.concatenate(self.U), [STONE(0), STONE(1), STONE(2)], np.concatenate(self.M), 42)


def tube(name, pts, radius, mat, seg=12, tile=WOOD_T, step=None, amp=0.0, seed=0, cap=True, turns=1.0):
    """A limb, rope or rod along a smooth path. radius: number or list per point; the grain runs along it."""
    P = [Vector(p) for p in pts]; R0 = radius if hasattr(radius, "__len__") else [radius] * len(P); Q, R_ = [], []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; n = max(1, int((c - b).length / step)) if step else 1
        for j in range(n):
            t = j / n; Q.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) if n > 1 else b.copy()); R_.append(R0[i] + (R0[i + 1] - R0[i]) * t)
    Q.append(P[-1]); R_.append(R0[-1]); t0 = (Q[1] - Q[0]).normalized(); x = t0.orthogonal().normalized(); V, L, s = [], [], 0.0
    for i, q in enumerate(Q):
        t = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); x = (x - t * x.dot(t)).normalized(); y = t.cross(x); s += (q - Q[i - 1]).length if i else 0; L.append(s)
        for k in range(seg):
            a = 2 * math.pi * k / seg; d = x * math.cos(a) + y * math.sin(a); r = R_[i]
            if amp:
                r *= 1 + amp * (noise.fractal(Vector((d.x * 1.3, d.y * 1.3 + seed * 9.1, s * 1.7)), 0.9, 2.1, 3) + 0.5 * noise.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, s * 0.8 + seed))))
            V.append(q + d * r)
    F, UV = [], []; per = max(1, round(2 * math.pi * max(R_) / tile * 4)) / 4 * turns if tile > 0.5 else max(1, round(2 * math.pi * max(R_) / tile))
    for i in range(len(Q) - 1):
        for k in range(seg):
            j = (k + 1) % seg; F.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k)); u, w = k / seg * per + seed * 0.37, (k + 1) / seg * per + seed * 0.37; UV += [(u, L[i] / tile), (w, L[i] / tile), (w, L[i + 1] / tile), (u, L[i + 1] / tile)]
    if cap:
        for ring, q in ((range(seg)[::-1], 0), (range(seg), (len(Q) - 1) * seg)):
            F.append([q + k for k in ring]); UV += [(0.5 + 0.02 * math.cos(6.283 * k / seg), 0.5 + 0.02 * math.sin(6.283 * k / seg)) for k in ring]
    return make(name, V, F, UV, [mat], None, 50)


def plank(name, p, q, w, h, mat, up=(0, 0, 1), bevel=0.008, seed=0):
    """A squared timber from p to q, grain along it."""
    p, q = Vector(p), Vector(q); d = q - p; n = d.length; y = d.normalized(); x = y.cross(Vector(up)).normalized(); z = x.cross(y); b = bevel; sec = [(w / 2 - b, -h / 2), (w / 2, -h / 2 + b), (w / 2, h / 2 - b), (w / 2 - b, h / 2), (-w / 2 + b, h / 2), (-w / 2, h / 2 - b), (-w / 2, -h / 2 + b), (-w / 2 + b, -h / 2)]
    V, F, UV = [], [], []; T = (0, 0.33, 0.67, 1.0); r = np.random.default_rng(seed + 77)
    for t in T:
        e = r.normal(0, 0.0025, 2); V += [p + y * (n * t) + x * (a + e[0]) + z * (c + e[1]) for a, c in sec]
    per = np.concatenate([[0], np.cumsum([math.dist(sec[i], sec[(i + 1) % 8]) for i in range(8)])]) / WOOD_T + seed * 0.29
    for i in range(3):
        for k in range(8):
            F.append((i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k)); UV += [(per[k], T[i] * n / WOOD_T), (per[k + 1], T[i] * n / WOOD_T), (per[k + 1], T[i + 1] * n / WOOD_T), (per[k], T[i + 1] * n / WOOD_T)]
    for ring in ([7, 6, 5, 4, 3, 2, 1, 0], [24 + k for k in range(8)]):
        F.append(ring); UV += [(0.5 + sec[k % 8][0] / WOOD_T, 0.5 + sec[k % 8][1] / WOOD_T) for k in ring]
    return make(name, V, F, UV, [mat], None, 30)


def coil(c, axis, r, turns, thick=0.013, pitch=0.026, start=0.0, jitter=0.0, seed=0):
    """Rope wound about an axis."""
    a = Vector(axis).normalized(); x = a.orthogonal().normalized(); y = a.cross(x); c = Vector(c); g = np.random.default_rng(seed); n = int(turns * 14)
    return tube("Rope", [c + a * ((i / 14 - turns / 2) * pitch) + (x * math.cos(start + i * 6.2832 / 14) + y * math.sin(start + i * 6.2832 / 14)) * (r + g.normal(0, jitter)) for i in range(n + 1)], thick, ROPE(), 6, ROPE_T)


def orient(o):
    """Consistent winding, outside out, for closed parts."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


# ---------------------------------------------------------------- parts

def ring(deep):
    """The stone ring above ground and the lined shaft below it."""
    p = Pile(21); dry = ((0, 1), (0.62, 0.38)); z = -0.06; tops = (0.10, 0.27, 0.43, 0.58, 0.72)
    for i, t in enumerate(tops):
        p.course(z, t, 1.17, 1.43 - 0.012 * i, (0.26, 0.52), dry, 4, front=1); z = t
    z = 0.72
    for i in range(5 + deep):
        h = p.r.uniform(0.15, 0.22); m = dry if z > -0.35 else ((1, 2), (0.6, 0.4)) if z > -1.3 else ((2,), (1,)); p.course(z - h, z, 0.96 + 0.01 * i, 1.22 + 0.01 * i, (0.26, 0.50), m, 3, front=-1, wobble=0.016); z -= h
    p.course(0.71, 0.87, 0.91, 1.49, (0.42, 0.74), dry, 7, 0.010, wobble=0.014, worn=True)
    r = p.r
    for i in range(16):
        a = r.uniform(0, 6.28); d = 1.62 + abs(r.normal(0, 0.45)); s = r.uniform(0.04, 0.12)
        if abs(d * math.cos(a)) < 0.7 and math.sin(a) < 0:      # leave the standing place clear
            continue
        p.loose((d * math.cos(a), d * math.sin(a), s * 0.35), (s * 1.25, s, s * 0.72), int(r.integers(2)))
    o = [p.done("WellRing")]
    def shell(name, prof, mat, seg=40, amp=0.0, inward=False, t=STONE_T):
        V, F, UV = [], [], []
        for j, (rr, zz) in enumerate(prof):
            for k in range(seg):
                a = 2 * math.pi * k / seg; q = rr * (1 + amp * noise.fractal(Vector((math.cos(a) * 2, math.sin(a) * 2, zz * 1.3)), 0.9, 2, 4)); V.append((q * math.cos(a), q * math.sin(a), zz))
        for j in range(len(prof) - 1):
            for k in range(seg):
                m = (k + 1) % seg; f = [j * seg + k, j * seg + m, (j + 1) * seg + m, (j + 1) * seg + k]; u = [(k / seg * 4, prof[j][1] / t), ((k + 1) / seg * 4, prof[j][1] / t), ((k + 1) / seg * 4, prof[j + 1][1] / t), (k / seg * 4, prof[j + 1][1] / t)]
                F.append(f[::-1] if inward else f); UV += u[::-1] if inward else u
        return make(name, V, F, UV, [mat], None, 50)
    # Mud packed behind the stones, so no light comes through the joints.
    o.append(shell("WellMud", [(1.33, -0.2), (1.33, 0.70)], W.MUD(), t=4.0)); o.append(shell("WellMud", [(1.02 + 0.02 * i, zz) for i, zz in enumerate((0.76, 0.0, -1.0, z))], W.MUD(), inward=True, t=4.0))
    o.append(shell("WellMud", [(1.33, 0.735), (1.0, 0.745)], W.MUD(), t=4.0))
    # Below the lining, the bare rock they dug through.
    zs = np.linspace(z + 0.12, WATER - 0.1, 22); o.append(shell("WellRock", [(1.06 + 0.10 * min(1, i / 3), q) for i, q in enumerate(zs)][::-1], STONE(2), 48, 0.13, False)); o[-1].data.flip_normals()
    n = 40; o.append(make("WellWater", [(1.35 * math.cos(6.2832 * k / n), 1.35 * math.sin(6.2832 * k / n), WATER) for k in range(n)], [range(n)], [(1.35 * math.cos(6.2832 * k / n) / 2.5, 1.35 * math.sin(6.2832 * k / n) / 2.5) for k in range(n)], [WET()], None, 0))
    return o


def frame():
    """Two forked trunks, the beam that lies in the forks, and the cheeks that hold the pulley."""
    wd = W.WOOD(); o = []
    for s in (-1, 1):
        k = 0 if s < 0 else 1; b = [(s * 1.72, 0.05 - 0.1 * k, -0.15), (s * 1.66, 0.02, 0.6), (s * 1.60, 0.07 * s, 1.35), (s * 1.545, 0.0, 2.10), (s * 1.53, 0.0, 2.36)]
        o.append(tube("Trunk", b, [0.165, 0.135, 0.118, 0.112, 0.105], wd, 16, step=0.09, amp=0.16, seed=3 + k))
        for t in (-1, 1):
            o.append(tube("Trunk", [(s * 1.535, 0.0, 2.24), (s * 1.53, t * 0.085, 2.42), (s * (1.52 + 0.02 * t), t * 0.155, 2.62), (s * 1.51, t * (0.19 + 0.02 * k), 2.84 + 0.07 * t * s)], [0.092, 0.080, 0.066, 0.050], wd, 12, step=0.06, amp=0.16, seed=7 + 2 * k + t))
        o.append(tube("Trunk", [(s * 1.62, 0.02, 1.62), (s * 1.70, 0.12, 1.74), (s * 1.745, 0.17, 1.79)], [0.050, 0.040, 0.034], wd, 9, step=0.05, amp=0.12, seed=12 + k))       # a sawn-off branch
        o.append(coil((s * 1.525, 0, 2.52), (0, 0.25, 1), 0.135, 3.5, jitter=0.004, seed=k)); o.append(coil((s * 1.47, 0, 2.60), (1, 0, 0.1), 0.110, 3.5, start=1.0, jitter=0.003, seed=4 + k))
    o.append(tube("Bar", [(-1.95, 0.02, 2.585), (-0.9, -0.015, 2.625), (0.1, 0.01, 2.635), (1.0, 0.0, 2.61), (1.98, -0.02, 2.60)], [0.082, 0.090, 0.094, 0.088, 0.078], wd, 14, step=0.10, amp=0.13, seed=20))
    for s in (-1, 1):
        o.append(plank("Cheek", (s * 0.185, 0, 2.74), (s * 0.165, 0, HUB - 0.13), 0.115, 0.052, wd, (1, 0, 0), 0.010, 5 + s)); o.append(coil((s * 0.18, 0, 2.632), (1, 0, 0), 0.105, 3, start=s, jitter=0.003, seed=9 + s))
    o.append(tube("Axle", [(-0.25, 0, HUB), (0.25, 0, HUB)], 0.017, W.IRON(), 10, 1.0)); return o


def wheel():
    """المحّالة: hub, spokes and a rim of pegged segments with a groove for the rope. It turns about X."""
    wd = W.WOOD(); o = [orient(tube("Wh", [(-0.135, 0, 0), (-0.115, 0, 0), (-0.06, 0, 0), (0.06, 0, 0), (0.115, 0, 0), (0.135, 0, 0)], [0.052, 0.062, 0.080, 0.080, 0.062, 0.052], wd, 18))]
    for s in (-1, 1):
        o.append(tube("Wh", [(s * 0.088, 0, 0), (s * 0.106, 0, 0)], 0.0745, W.IRON(), 18, 1.0))
    def seg(x0, x1, r0, r1, a0, a1, seed):
        n = 5; V, F, UV = [], [], []; b = 0.004
        for a in np.linspace(a0, a1, n + 1):
            V += [Vector((x, r * math.cos(a), r * math.sin(a))) for x, r in ((x0 + b, r0), (x1 - b, r0), (x1, r0 + b), (x1, r1 - b), (x1 - b, r1), (x0 + b, r1), (x0, r1 - b), (x0, r0 + b))]
        for i in range(n):
            for k in range(8):
                F.append((i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k)); L = (a1 - a0) * r1 / n / WOOD_T; UV += [(k * 0.02 + seed * 0.13, i * L), (k * 0.02 + 0.02 + seed * 0.13, i * L), (k * 0.02 + 0.02 + seed * 0.13, (i + 1) * L), (k * 0.02 + seed * 0.13, (i + 1) * L)]
        for q in (range(7, -1, -1), range(n * 8, n * 8 + 8)):
            F.append(list(q)); UV += [(0.5 + 0.004 * k, 0.5) for k in range(8)]
        return orient(make("Wh", V, F, UV, [wd], None, 30))
    for i in range(8):
        a = 2 * math.pi * i / 8; d = Vector((0, math.cos(a), math.sin(a))); o.append(plank("Wh", d * 0.06, d * 0.262, 0.040, 0.030, wd, (1, 0, 0), 0.006, i)); g = 0.012
        o.append(seg(-0.030, 0.030, 0.245, GROOVE - 0.012, a - math.pi / 8 + g, a + math.pi / 8 - g, i))
        for s in (-1, 1):
            b = a + math.pi / 8 * (s > 0); x0, x1 = sorted((s * 0.028, s * 0.056)); o.append(seg(x0, x1, 0.235, 0.352 + 0.004 * math.sin(i * 2.4), b - math.pi / 8 + g, b + math.pi / 8 - g, i + 8 * (s > 0)))
            for e in (-0.22, 0.22):
                q = Vector((0, math.cos(b + e), math.sin(b + e))) * 0.27; o.append(tube("Wh", [q + Vector((s * 0.050, 0, 0)), q + Vector((s * 0.062, 0, 0))], 0.0085, wd, 6))
    return o


def ropes(down):
    """The rope over the pulley, hitched to a post, and what is left of it coiled on the ground. down: hang it in the shaft too."""
    A = np.linspace(math.pi, 0.35, 12); P = [(0, GROOVE * math.cos(a), HUB + GROOVE * math.sin(a)) for a in A]
    if down:
        P = [(0, -GROOVE, WATER + 0.3), (0, -GROOVE, 0.0), (0, -GROOVE, 1.6)] + P
    P += [(0.35, 0.34, 1.93), (0.95, 0.24, 1.42), (1.50, 0.135, 0.98)]; o = [tube("Rope", P, 0.0155, ROPE(), 8, ROPE_T, step=0.10), coil((1.635, 0.01, 0.93), (-0.08, 0, 1), 0.143, 4.5, 0.0155, 0.031, seed=3)]
    r = np.random.default_rng(8); q = []
    for i in range(75):
        a = i * 0.40; R_ = 0.23 + 0.035 * math.sin(i * 0.11) + r.normal(0, 0.006); q.append((2.02 + R_ * math.cos(a), -0.62 + R_ * math.sin(a), 0.030 + 0.0011 * i + r.normal(0, 0.003)))
    o.append(tube("Rope", [(1.70, -0.14, 0.85), (1.76, -0.22, 0.35), (1.82, -0.40, 0.05)] + q, 0.0155, ROPE(), 6, ROPE_T)); return o


def bucket(cords=True, seed=0, hide=None, rope=None, wood=None, cross=True):
    """الدلو: goat hide laced to a hoop, held open by crossed sticks. Its mouth is at z = 0; the cords meet at z = 0.36."""
    hide, rope, wood = hide or HIDE(), rope or ROPE(), wood or W.WOOD(); n = 48; prof = [(0.232, 0.0), (0.240, -0.02), (0.236, -0.05), (0.247, -0.12), (0.252, -0.20), (0.238, -0.28), (0.200, -0.345), (0.135, -0.385), (0.05, -0.40)]
    def skin(k, off, inward):
        V, F, UV = [], [], []
        for j, (r, z) in enumerate(prof):
            f = min(1, max(0, -z / 0.12))
            for i in range(n):
                a = 2 * math.pi * i / n; w = (r - off) * (1 + f * (0.030 * math.sin(7 * a + seed + z * 5) + 0.020 * math.sin(13 * a + 2 * seed) + 0.05 * noise.noise(Vector((math.cos(a) * 1.6 + seed, math.sin(a) * 1.6, z * 5))))); V.append((w * math.cos(a), w * math.sin(a), z + off * (z < -0.3)))
        for j in range(len(prof) - 1):
            for i in range(n):
                m = (i + 1) % n; f = [j * n + i, (j + 1) * n + i, (j + 1) * n + m, j * n + m]; u = [(i / n * 2, prof[j][1] / SKIN_T), (i / n * 2, prof[j + 1][1] / SKIN_T), ((i + 1) / n * 2, prof[j + 1][1] / SKIN_T), ((i + 1) / n * 2, prof[j][1] / SKIN_T)]; F.append(f[::-1] if inward else f); UV += u[::-1] if inward else u
        b = [(len(prof) - 1) * n + i for i in range(n)]; F.append(b if inward else b[::-1]); UV += [(0.1 * math.cos(6.28 * i / n), 0.1 * math.sin(6.28 * i / n)) for i in range(n)]
        return make("Dalu", V, F, UV, [hide], None, 60)
    o = [skin(0, 0.0, False), skin(1, 0.008, True), tube("Dalu", [(0.238 * math.cos(a), 0.238 * math.sin(a), 0.003) for a in np.linspace(0, 6.2832, 41)], 0.013, wood, 8, cap=False)]
    for i in range(30):          # lacing
        a = 2 * math.pi * i / 30; e = Vector((math.cos(a), math.sin(a), 0)); o.append(tube("Dalu", [e * 0.221 + Vector((0, 0, -0.030)), e * 0.222 + Vector((0, 0, 0.012)), e * 0.240 + Vector((0, 0, 0.020)), e * 0.256 + Vector((0, 0, 0.004)), e * 0.250 + Vector((0, 0, -0.030))], 0.0032, rope, 5, ROPE_T))
    for a in (0.3, 0.3 + math.pi / 2) if cross else ():
        d = Vector((math.cos(a), math.sin(a), 0)); o.append(tube("Dalu", [d * -0.285 + Vector((0, 0, 0.022 + 0.018 * (a > 1))), d * 0.285 + Vector((0, 0, 0.026 + 0.018 * (a > 1)))], [0.013, 0.015], wood, 9, step=0.05, amp=0.1, seed=2))
        for s in (-1, 1):
            p = d * (0.262 * s); o.append(coil(p + Vector((0, 0, 0.022)), d, 0.018, 3, 0.0055, 0.011))
            if cords:
                o.append(tube("Dalu", [p + Vector((0, 0, 0.03)), p * 0.55 + Vector((0, 0, 0.19)), p * 0.05 + Vector((0, 0, 0.345))], 0.0075, rope, 6, ROPE_T, step=0.05))
    if cords:
        o.append(coil((0, 0, 0.335), (0, 0, 1), 0.017, 4.5, 0.0085, 0.016))
    return o


def trough():
    """الحوض: a basin of mud and stone, its lip worn round by muzzles, fed by a hollowed palm log."""
    N = 72; prof = [(1.05, -0.10), (1.02, 0.12), (0.99, 0.30), (0.965, 0.42), (0.925, 0.465), (0.86, 0.472), (0.80, 0.450), (0.765, 0.40), (0.745, 0.30), (0.71, 0.14), (0.60, 0.10)]; V, F, UV = [], [], []; a = 0.52; b = 1.36
    for j, (k, z) in enumerate(prof):
        for i in range(N):
            t = 2 * math.pi * i / N; c, s = math.cos(t), math.sin(t); e = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5); d = (1 - k) * 0.52; x, y = c * e * (a - d), s * e * (b - d); q = Vector((x * 2.2, y * 2.2, z * 2.2)); w = noise.fractal(q, 0.9, 2.1, 4)
            V.append((x + c * w * 0.03, y + s * w * 0.03, z + (noise.noise(q * 0.8 + Vector((9, 0, 0))) * 0.05 + w * 0.012) * (z > 0.2)))
    V_ = np.array(V)
    for j in range(len(prof) - 1):
        for i in range(N):
            F.append([j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i])
    F_ = np.array(F); o = make("Trough", V, F, project(V_, F_, 4.0), [W.MUD()], None, 60); n = 72; w = []
    for i in range(n):
        t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); e = (abs(c) ** 5 + abs(s) ** 5) ** (-1 / 5); w.append((c * e * 0.42, s * e * 1.26, 0.335))
    q = make("WellWater", w, [range(n)], [(x / 2.5, y / 2.5) for x, y, _ in w], [WET()], None, 0)
    # The channel: half a palm trunk, hollowed.
    P, Q = Vector((-1.12, 0.62, 0.90)), Vector((-0.22, 0.50, 0.60)); d = (Q - P); y = d.normalized(); x = y.cross(Vector((0, 0, 1))).normalized(); z = x.cross(y); V, F, UV = [], [], []; sec = [(0.125, t) for t in np.linspace(math.pi, 2 * math.pi, 11)] + [(0.088, t) for t in np.linspace(2 * math.pi, math.pi, 11)]; m = len(sec); K = 9
    for i in range(K + 1):
        for j, (r, t) in enumerate(sec):
            g = 1 + 0.07 * noise.fractal(Vector((math.cos(t) * 2, math.sin(t) * 2, i * 0.5)), 0.9, 2, 3); V.append(P + d * (i / K) + x * (r * g * math.cos(t)) + z * (r * g * math.sin(t)))
    for i in range(K):
        for j in range(m):
            k = (j + 1) % m; F.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j)); L = d.length / K / WOOD_T; UV += [(j * 0.015, i * L), (j * 0.015 + 0.015, i * L), (j * 0.015 + 0.015, (i + 1) * L), (j * 0.015, (i + 1) * L)]
    for r_ in (0, K):
        for j in range(10):
            F.append((r_ * m + j, r_ * m + j + 1, r_ * m + m - 2 - j, r_ * m + m - 1 - j)); UV += [(0.5, 0.5), (0.51, 0.5), (0.51, 0.51), (0.5, 0.51)]
    ch = orient(make("Channel", V, F, UV, [W.WOOD()], None, 50)); p = Pile(33)
    for zz, s in ((0.10, 0.17), (0.28, 0.14), (0.42, 0.11)):
        p.loose((-0.63, 0.55, zz), (s, s * 0.9, 0.10), int(p.r.integers(2)), 4)
    return [o, q, ch, p.done("TroughStones")]


# ---------------------------------------------------------------- in a world

def cut_ground(ground, c, r=1.2, n=24):
    """A round hole for the shaft, hidden under the ring."""
    bm = bmesh.new(); bm.from_mesh(ground.data); c = Vector((c[0], c[1], 0)); near = lambda: [f for f in bm.faces if (f.calc_center_median().xy - c.xy).length < r + 1.6]
    for i in range(n):
        a = 2 * math.pi * i / n; d = Vector((math.cos(a), math.sin(a), 0)); f = near(); bmesh.ops.bisect_plane(bm, geom=list({e for q in f for e in q.edges} | {v for q in f for v in q.verts} | set(f)), plane_co=c + d * r, plane_no=d)
    inside = [f for f in bm.faces if all((f.calc_center_median() - c).xy.dot(Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)))) < r - 1e-4 for i in range(n))]
    bmesh.ops.delete(bm, geom=inside, context="FACES"); bmesh.ops.remove_doubles(bm, verts=list({v for f in near() for v in f.verts}), dist=0.004); bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=list({e for f in near() for e in f.edges})); bmesh.ops.triangulate(bm, faces=near()); bm.to_mesh(ground.data); bm.free(); return len(inside)


def move(obs, c):
    for o in obs:
        o.data.transform(Matrix.Translation(c))
    return obs


def build(c, ground=None, works=False):
    """works: the well of the puzzle, with a pulley that turns and a rope and bucket that Unity moves (props.py: Bucket)."""
    c = Vector(c)
    if ground is not None:
        print("well: ground faces cut", cut_ground(ground, c), flush=True)
    for o in move(ring(12 if works else 6), c):
        pass
    W.join(move(frame(), c), "WellFrame"); W.join(move(ropes(not works), c), "Rope"); w = W.join(move(wheel(), c + Vector((0, 0, HUB))), "KEEP_NC_WHEEL" if works else "Mahhala"); w["own_uv"] = 1
    b = W.join(bucket(False, 3, cross=not works), "Bucket")      # the puzzle lays the drum in this one
    b.data.transform(Matrix.Translation(c + Vector((0.75, -1.80, 0.40)))); b["own_uv"] = 1
    W.cyl("Bound", tuple(c + Vector((0, 0, -0.3))), 1.45, 1.12, None, 20)      # what bodies touch; nobody falls in


def preview(out):
    import human as H
    H.reset(); S.setup(800, 500, 10); W.ground("Sand", (14, 14), 0.6, lambda x, y: 0.03 * noise.noise(Vector((x, y, 0))), W.mud("Soil", (0.115, 0.078, 0.050), (0.215, 0.150, 0.098), True, 1.4)); g = bpy.data.objects["Sand"]
    build((0, 0, 0.02), g, True); move(trough(), (2.35, 0, 0)); b = W.join(bucket(True, 1), "Hanging"); b.data.transform(Matrix.Translation((0, -GROOVE, 1.26))); tube("Rope", [(0, -GROOVE, 1.6), (0, -GROOVE, HUB)], 0.0155, ROPE(), 8, ROPE_T); bpy.data.objects["Bound"].hide_render = True
    print({o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH"}); S.world((0.05, 0.06, 0.09), 1.0); S.light("AREA", (-2.5, -4.5, 3.6), (0, 0, 0.6), 190, (1.0, 0.78, 0.52), 0.6); S.light("AREA", (4, 3, 5), (0, 0, 0.5), 120, (0.55, 0.7, 1.0), 2.0); cam = S.camera((0, 0, 0), (0, 1, 0))
    for n, at, to, lens in (("front", (0.6, -4.8, 1.7), (0.4, 0, 1.15), 30), ("down", (0.25, -1.55, 1.75), (0.05, 0.35, -0.6), 22), ("pulley", (1.2, -1.7, 2.1), (0, 0, 2.2), 40), ("side", (4.9, -2.6, 1.7), (1.2, 0, 0.7), 32)):
        cam.location = at; S.look(cam, to); cam.data.lens = lens; S.render(os.path.join(out, n + ".png"))


if __name__ == "__main__":
    preview(sys.argv[2])
