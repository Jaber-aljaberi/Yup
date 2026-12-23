"""The mud houses of the Hijra: battered walls that rain has eaten at the foot, gypsum on the parapets, small shuttered
windows, patches where the plaster fell off the bricks, rooms on the roofs and ceilings of palm ribs.
    python najdi.py <out prefix> [views, e.g. 02]     renders a street of four houses for a quick look;
    views 4 and up show the watchtower."""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, worlds as W
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from worlds import box, cyl, new, join, MUD, WOOD, DARK, IRON, ORN, _get

R = np.random.default_rng(44)
THICK, SPAN = 0.55, 4.5            # wall thickness; height covered once by the HouseMud texture
KINDS = 4                          # plaster patches in the atlas (2 x 2)


# ---------------------------------------------------------------- Materials

def house_mud():
    """Plaster for a whole wall height: laid in courses, wet at the foot, washed by rain from the top.
    The exporter bakes a plane that starts at z = 1.6, so height is counted from there and repeats every SPAN."""
    g = M.G("HouseMud"); a, b = (0.265, 0.180, 0.112), (0.415, 0.305, 0.200); v = g.coord(); q = g.n("Value"); q.name = "Low"; q.outputs[0].default_value = 1.6; low = q.outputs[0]
    h = g.math("MULTIPLY", g.math("FRACT", g.math("DIVIDE", g.math("SUBTRACT", g.z(), low), SPAN)), SPAN)
    big = g.noise(v, 0.8, 8, 0.6); fine = g.noise(v, 16, 8, 0.66); c = g.mix(g.ramp(big, (0.3, 0.0), (0.7, 1.0)), a, b)
    # Courses about a forearm high, each a slightly different batch of mud.
    k = g.math("ADD", g.math("DIVIDE", h, 0.5), g.math("MULTIPLY", g.math("SUBTRACT", g.noise(v, 0.9, 5, 0.55), 0.5), 0.55)); f = g.math("FRACT", k)
    batch = g.n("TexWhiteNoise", noise_dimensions="1D"); g.set(batch.inputs["W"], g.math("FLOOR", k))
    c = g.mix(g.math("MULTIPLY", batch.outputs["Value"], 0.30), c, tuple(x * 0.62 for x in a))
    seam = g.ramp(f, (0.0, 1.0), (0.05, 0.25), (0.13, 0.0), (0.94, 0.0), (1.0, 1.0)); seam = g.math("MULTIPLY", seam, g.ramp(g.noise(v, 1.7, 4), (0.35, 0.1), (0.6, 1.0)))
    c = g.mix(g.math("MULTIPLY", seam, 0.45), c, tuple(x * 0.45 for x in a))
    # Palms and fingers dragged sideways over wet mud.
    hand = g.noise(g.coord(scale=(1.4, 1.4, 9), warp=0.35), 2.4, 5, 0.6); c = g.mix(g.math("MULTIPLY", g.ramp(hand, (0.42, 1.0), (0.6, 0.0)), 0.22), c, tuple(x * 0.7 for x in a))
    c = g.mix(g.math("MULTIPLY", g.ramp(fine, (0.35, 1.0), (0.55, 0.0)), 0.40), c, tuple(x * 0.55 for x in a))
    # Chopped straw, lying mostly level.
    st = g.math("MAXIMUM", g.ramp(g.noise(g.coord(scale=(14, 14, 120), warp=0.02), 1.0, 1, 0.4), (0.70, 0.0), (0.74, 1.0)), g.ramp(g.noise(g.coord(scale=(110, 110, 18), warp=0.02), 1.0, 1, 0.4), (0.73, 0.0), (0.77, 1.0)))
    c = g.mix(g.math("MULTIPLY", st, 0.55), c, (0.56, 0.44, 0.26))
    # Hair cracks, only in patches.
    cr = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.cracks(g.coord(warp=0.35), 5.5, 0.016)), g.ramp(g.noise(v, 1.1, 4), (0.52, 0.0), (0.66, 1.0))); c = g.mix(g.math("MULTIPLY", cr, 0.8), c, (0.06, 0.038, 0.022))
    # Rain from the parapet, damp and salt from the ground.
    run = g.math("MULTIPLY", g.ramp(g.noise(g.coord(scale=(6, 6, 0.22)), 1.6, 6, 0.6), (0.48, 0.0), (0.70, 1.0)), g.ramp(g.math("DIVIDE", h, SPAN), (0.30, 0.0), (0.80, 1.0))); c = g.mix(g.math("MULTIPLY", run, 0.55), c, tuple(x * 0.42 for x in a))
    wet = g.math("SUBTRACT", h, g.math("MULTIPLY", g.noise(v, 1.6, 6, 0.6), 0.9)); wet = g.ramp(g.math("ADD", wet, 0.5), (0.18, 1.0), (0.50, 0.55), (0.62, 0.0))
    salt = g.math("MULTIPLY", g.ramp(wet, (0.02, 0.0), (0.22, 1.0), (0.50, 0.0)), g.ramp(g.noise(v, 9, 6, 0.7), (0.45, 0.0), (0.62, 1.0)))
    c = g.mix(g.math("MULTIPLY", wet, 0.62), c, (0.085, 0.056, 0.036)); c = g.mix(g.math("MULTIPLY", salt, 0.45), c, (0.50, 0.44, 0.36))
    t = g.math("ADD", g.math("MULTIPLY", fine, 0.42), g.math("MULTIPLY", g.noise(v, 75, 5, 0.7), 0.15)); t = g.math("ADD", t, g.math("MULTIPLY", hand, 0.50)); t = g.math("SUBTRACT", t, g.math("MULTIPLY", seam, 0.55))
    t = g.math("SUBTRACT", g.math("ADD", t, g.math("MULTIPLY", st, 0.10)), g.math("MULTIPLY", cr, 0.45)); t = g.math("ADD", t, g.math("MULTIPLY", g.math("MULTIPLY", wet, g.noise(v, 22, 6, 0.7)), 0.5))
    return g.out(Base_Color=c, Roughness=0.96, Normal=g.bump(t, 0.9, 0.035))


def gypsum():
    """جص: white once. Fifty years of dust and hands since."""
    g = M.G("Juss"); v = g.coord(); n = g.noise(v, 3.0, 8, 0.65); f = g.noise(v, 24, 7, 0.7); c = g.mix(g.ramp(n, (0.35, 0.0), (0.7, 1.0)), (0.40, 0.335, 0.25), (0.66, 0.60, 0.50))
    c = g.mix(g.math("MULTIPLY", g.ramp(f, (0.36, 1.0), (0.52, 0.0)), 0.6), c, (0.24, 0.17, 0.11)); c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(g.coord(scale=(8, 8, 0.6)), 2, 5), (0.52, 0.0), (0.7, 1.0)), 0.5), c, (0.20, 0.145, 0.10))
    cr = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.cracks(g.coord(warp=0.4), 6, 0.010)), g.ramp(g.noise(v, 2.2, 4), (0.54, 0.0), (0.66, 1.0))); c = g.mix(g.math("MULTIPLY", cr, 0.5), c, (0.14, 0.10, 0.07))
    off = g.ramp(g.noise(v, 5.5, 8, 0.68), (0.60, 0.0), (0.63, 1.0)); c = g.mix(g.math("MULTIPLY", off, 0.85), c, (0.27, 0.185, 0.115))      # flaked down to the mud
    return g.out(Base_Color=c, Roughness=0.9, Normal=g.bump(g.math("SUBTRACT", g.math("MULTIPLY", f, 0.5), g.math("ADD", g.math("MULTIPLY", cr, 0.3), g.math("MULTIPLY", off, 0.35))), 0.7, 0.02))


def ribs():
    """جريد: stripped palm ribs laid side by side over the beams, tied with fibre, blackened by the hearth."""
    g = M.G("Jareed"); s = g.n("SeparateXYZ", i_0=g.coord(warp=0.012)); x = g.math("DIVIDE", s.outputs[1], 1.0 / 36); f = g.math("FRACT", x); w = g.n("TexWhiteNoise", noise_dimensions="1D"); g.set(w.inputs["W"], g.math("FLOOR", x))
    r = g.ramp(f, (0.0, 0.0), (0.22, 0.8), (0.5, 1.0), (0.78, 0.8), (1.0, 0.0)); c = g.mix(w.outputs["Value"], (0.13, 0.080, 0.042), (0.30, 0.205, 0.115)); c = g.mix(g.math("MULTIPLY", g.ramp(g.noise(g.coord(), 1.5, 6), (0.4, 0.0), (0.7, 1.0)), 0.7), c, (0.045, 0.030, 0.020))
    c = g.mix(g.ramp(r, (0.0, 1.0), (0.5, 0.0)), c, (0.012, 0.008, 0.005)); tie = g.ramp(g.math("FRACT", g.math("MULTIPLY", s.outputs[0], 2.0)), (0.0, 1.0), (0.05, 1.0), (0.07, 0.0)); c = g.mix(g.math("MULTIPLY", tie, 0.7), c, (0.20, 0.14, 0.08))
    return g.out(Base_Color=c, Roughness=0.9, Normal=g.bump(g.math("ADD", r, g.math("MULTIPLY", tie, 0.35)), 1.0, 0.02))


HMUD, JUSS, RIBS = lambda: _get("housemud", house_mud), lambda: _get("juss", gypsum), lambda: _get("jareed", ribs)


def cloud(h, w, slope, seed):
    """Fractal noise that repeats at the edges, 0 mean, unit spread."""
    r = np.random.default_rng(seed); q = np.hypot(np.fft.fftfreq(h)[:, None] * h, np.fft.rfftfreq(w)[None] * w); q[0, 0] = 1e9
    a = np.fft.irfft2(np.fft.rfft2(r.normal(size=(h, w))) / q ** slope, (h, w)); return (a - a.mean()) / a.std()


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def picture(name, rgb, alpha, height, depth):
    """Colour + cut-out alpha and a normal map from a height field (depth = pixels per unit of height)."""
    gy, gx = np.gradient(height * depth); n = np.stack([-gx, gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True)
    a = M.np_image(name + "_a", np.dstack([np.clip(rgb, 0, 1) ** (1 / 2.2), alpha])); b = M.np_image(name + "_n", n * 0.5 + 0.5, False)
    m = M.decal(name, a, 0.96); m["albedo_image"], m["normal_image"] = a.name, b.name; return m


def spall():
    """Plaster gone, bricks showing: four shapes, each 1.9 x 1.42 m."""
    H, Wd = 576, 768; px = Wd / 1.9; big = [[None] * 2 for _ in range(2)]
    for k in range(KINDS):
        y, x = np.mgrid[0:H, 0:Wd].astype(float); wob = cloud(H, Wd, 1.7, 90 + k); x += wob * 7; y += cloud(H, Wd, 1.7, 80 + k) * 7
        bh, bw = 0.125 * px, 0.36 * px; row = np.floor(y / bh); u = x / bw + (row % 2) * 0.5 + 0.13 * np.sin(row * 7.3 + k); col = np.floor(u); fu, fv = (u - col) * bw, (y / bh - row) * bh
        e = np.minimum(np.minimum(fu, bw - fu), np.minimum(fv, bh - fv)); e = e + cloud(H, Wd, 1.5, 70 + k) * 3.2; brick = step(1.0, 11, e); q = np.modf(np.abs(np.sin(row * 127.1 + col * 311.7 + k * 17) * 43758.5))[0]
        g = cloud(H, Wd, 0.9, 60 + k); worn = step(0.5, 1.0, q) * 0.4; hgt = brick * (0.55 - worn) + g * 0.05
        c = np.array((0.20, 0.130, 0.078))[None, None] * (0.85 + 0.45 * q[..., None]) * (1 + 0.16 * g[..., None]); c = c * (1 - 0.35 * step(0.4, 1.6, cloud(H, Wd, 1.5, 40 + k)))[..., None]; c = c * brick[..., None] + np.array((0.115, 0.076, 0.047)) * (1 - brick[..., None]) * (1 + 0.2 * g[..., None])
        yy, xx = np.mgrid[-1:1:H * 1j, -1:1:Wd * 1j]; low = k % 2                    # odd shapes run down to the ground
        d = 1 - np.hypot(xx * 1.12, np.where(yy > 0, yy * (0.35 if low else 1.12), yy * 1.12)) + cloud(H, Wd, 1.55, 50 + k) * 0.17 * (1 - 0.4 * np.abs(xx)); d *= step(0, 0.06, 1 - np.abs(xx)) * step(0, 0.06, 1 + yy) * (1 if low else step(0, 0.06, 1 - yy))
        rim = 1 - step(0.10, 0.17, d); lip = step(0.10, 0.19, d); c = c * (0.45 + 0.55 * step(0.10, 0.34, d))[..., None]; c = c * (1 - rim[..., None]) + np.array((0.30, 0.215, 0.14)) * rim[..., None] * (1 + 0.15 * g[..., None])
        big[k // 2][k % 2] = (c, (d > 0.10).astype(float) * 1.0, hgt * lip + (1 - lip) * 1.5)
    J = lambda i: np.concatenate([np.concatenate([q[i] for q in r], 1) for r in big], 0)
    return picture("MudSpall", J(0), J(1), J(2), 9)


def frieze():
    """The carved gypsum band: triangles over rosettes, 1.2 m to a repeat."""
    H, Wd = 256, 1024; y, x = np.mgrid[0:H, 0:Wd].astype(float); g = cloud(H, Wd, 1.1, 5); x = x + cloud(H, Wd, 1.7, 6) * 1.2; y = y + cloud(H, Wd, 1.7, 7) * 1.0
    cut = np.zeros((H, Wd)); s = 64; f = np.abs((x / s) % 1 - 0.5) * 2; add = lambda m: np.maximum(cut, m)
    t = (y - 30) / 52; cut = add(step(0, 0.12, t * (t < 1) - f * 1.0 - 0.02) * (t > 0) * (t < 1))                                      # a row of triangles
    t = (y - 176) / 52; f2 = np.abs((x / s + 0.5) % 1 - 0.5) * 2; cut = add(step(0, 0.12, (1 - t) * (t > 0) - f2 - 0.02) * (t > 0) * (t < 1))      # and one upside down
    cx = ((x / 128) % 1 - 0.5) * 128; cy = y - 129; r = np.hypot(cx, cy); a = np.arctan2(cy, cx); cut = add(step(0, 3, 30 * np.abs(np.cos(3 * a)) ** 0.6 - r) * (r > 5)); cut = add(1 - step(1.5, 4, np.abs(r - 37)))
    for l in (18, 92, 166, 238):
        cut = add(1 - step(2, 4.5, np.abs(y - l)))
    c = np.array((0.60, 0.53, 0.43))[None, None] * (1 + 0.13 * g[..., None]); dirt = step(0.2, 1.6, cloud(H, Wd, 1.4, 8)); c = c * (1 - 0.55 * dirt[..., None]) + np.array((0.17, 0.12, 0.08)) * 0.55 * dirt[..., None]
    c = c * (1 - 0.72 * cut[..., None]); edge = np.minimum(y, H - y) / 40 + cloud(H, Wd, 1.5, 9) * 0.42; hole = cloud(H, Wd, 1.7, 10)
    return picture("JussFrieze", c, ((edge > -0.35) & (hole > -2.1)).astype(float), -cut + g * 0.04, 7)


SPALL, FRIEZE = lambda: _get("spall", spall), lambda: _get("frieze", frieze)


# ---------------------------------------------------------------- Pieces

def whole(o):
    o["whole"] = 1; return o             # the exporter leaves its triangles alone


def batter(z, h, foot):
    return foot * max(0, 1 - z / h) ** 1.4


class Wall:
    """One wall as a single skin. Outside is to the right of a -> b."""
    metre = 1.0                          # metres in one unit of "along"

    def __init__(self, a, b, h, doors=(), foot=0.10, trim=None, mat=None, base=0.0, bands=True, both=False, hollow=False):
        self.a, self.b = Vector((*a, 0)), Vector((*b, 0)); self.L = (self.b - self.a).length; self.d = (self.b - self.a) / self.L; self.out = Vector((self.d.y, -self.d.x, 0)); self.h, self.base, self.foot = h, base, foot
        self.rz = math.atan2(self.d.y, self.d.x); self.doors = list(doors); self.trim = trim; self.both = both; mat = mat or HMUD()
        xs = [0.0]
        for e in sorted({0.0, self.L} | {p + s * w / 2 for p, w, _ in self.doors for s in (-1, 1)})[1:]:
            n = max(1, round((e - xs[-1]) / 0.42)); xs += [xs[-1] + (e - xs[-1]) * (i + 1) / n for i in range(n)]
        dh = sorted({q for _, _, q in self.doors}); top = [h - 0.84, h - 0.825, h - 0.755, h - 0.74, h - 0.34, h - 0.325, h - 0.255, h - 0.24, h - 0.05, h] if bands else [h - 0.05, h]
        zs = [-0.3, 0.0, 0.12, 0.30] if base == 0 else [0.0]
        for e in dh + top:
            if e - zs[-1] < 0.01:
                continue
            n = max(1, round((e - zs[-1]) / 0.48)); zs += [zs[-1] + (e - zs[-1]) * (i + 1) / n for i in range(n)]
        near = lambda q: min(zs, key=lambda z: abs(z - q)); hole = [(p - w / 2, p + w / 2, near(q)) for p, w, q in self.doors]
        ring = {near(h - o) for o in (0.825, 0.755, 0.325, 0.255)} if bands else set(); bm = bmesh.new(); V = {}
        def at(s, i, j):
            if (s, i, j) not in V:
                x, z = xs[i], zs[j]; p = self.a + self.d * x; q = Vector((p.x, p.y, z + base)); w = noise.noise(q * 0.9 + Vector((9 * s, 0, 0))) * 0.035 + noise.noise(q * 2.7 + Vector((0, 9 * s, 0))) * 0.014
                e = THICK / 2 + (w if s > 0 or both else w * 0.4) + (batter(max(0, z), h, foot) if s > 0 or both else 0)
                if base == 0 and z < 0.31 and (s > 0 or both):
                    e -= (0.31 - max(0, z)) * 0.16 * (1 + 1.6 * noise.noise(q * 1.6))          # rain splashes the foot away
                if z in ring and (s > 0 or both):
                    e += 0.042
                if z > h - 0.06:
                    e -= 0.055 if z == zs[-1] else 0.012
                V[s, i, j] = bm.verts.new(p + self.out * s * e + Vector((0, 0, z + base)))
            return V[s, i, j]
        cell = lambda i, j: 0 <= i < len(xs) - 1 and 0 <= j < len(zs) - 1 and not any(u - 1e-4 < xs[i] and xs[i + 1] < v + 1e-4 and zs[j + 1] <= t + 1e-4 for u, v, t in hole); white = {near(h - 0.825), near(h - 0.325)} if trim else set()
        def face(vs, m=0, sharp=False):
            f = bm.faces.new(vs); f.smooth = True; f.material_index = m
            if sharp:
                for e in f.edges:
                    e.smooth = False
        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                if not cell(i, j):
                    continue
                m = 1 if zs[j] in white else 0; band = zs[j] in ring and zs[j + 1] in ring and zs[j + 1] - zs[j] < 0.1
                face((at(1, i, j), at(1, i + 1, j), at(1, i + 1, j + 1), at(1, i, j + 1)), m)
                if not (hollow and zs[j + 1] < h - 1.05):               # nobody sees the inside of a shut house
                    face((at(-1, i + 1, j), at(-1, i, j), at(-1, i, j + 1), at(-1, i + 1, j + 1)))
                if band:
                    for s in (1, -1) if both else (1,):
                        for q in (j, j + 1):
                            bm.edges.get((at(s, i, q), at(s, i + 1, q))).smooth = False
                if not cell(i, j + 1):
                    face((at(1, i, j + 1), at(1, i + 1, j + 1), at(-1, i + 1, j + 1), at(-1, i, j + 1)))
                if not cell(i, j - 1) and j:
                    face((at(1, i + 1, j), at(1, i, j), at(-1, i, j), at(-1, i + 1, j)), 0, True)
                if not cell(i - 1, j):
                    face((at(-1, i, j), at(1, i, j), at(1, i, j + 1), at(-1, i, j + 1)), 0, True)
                if not cell(i + 1, j):
                    face((at(1, i + 1, j), at(-1, i + 1, j), at(-1, i + 1, j + 1), at(1, i + 1, j + 1)), 0, True)
        self.o = whole(new("W", bm, mat)); self.o.data.materials.append(JUSS()); me = self.o.data; self.tree = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def on(self, x, z, side=1, off=0.0):
        """The point of the wall's face at a distance along it and a height."""
        n = self.out * side; p = self.a + self.d * x + Vector((0, 0, z + self.base)); hit = self.tree.ray_cast(p + n * 0.9, -n, 1.0)[0]
        return (hit if hit else p + n * (THICK / 2)) + n * off

    def face_rz(self, side=1, x=0):
        return self.rz if side > 0 else self.rz + math.pi      # local -Y then points out of the wall

    def free(self, x, half, taken=()):
        return half + 0.35 < x < self.L - half - 0.35 and all(abs(x - p) > half + w / 2 + 0.25 for p, w, *_ in self.doors) and all(abs(x - p) > half + w for p, w in taken)

    def decal(self, x0, x1, z0, z1, mat, uv, side=1, off=0.012, cell=0.24):
        """A picture laid over the bumps of the wall. uv = (u0, v0, u1, v1)."""
        nx, nz = max(1, round((x1 - x0) * self.metre / cell)), max(1, round((z1 - z0) / cell)); bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); G = [[(bm.verts.new(self.on(x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz, side, off)), (uv[0] + (uv[2] - uv[0]) * i / nx, uv[1] + (uv[3] - uv[1]) * j / nz)) for i in range(nx + 1)] for j in range(nz + 1)]
        for j in range(nz):
            for i in range(nx):
                q = (G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]); f = bm.faces.new([v for v, _ in (q if side > 0 else q[::-1])]); f.smooth = True
                for lp, (_, t) in zip(f.loops, q if side > 0 else q[::-1]):
                    lp[l].uv = t
        o = new("Trim", bm, mat); o["own_uv"] = 1; return o


def put(o, w, x, z, side=1, off=0.0):
    """Move a piece modelled at the origin (face towards -Y) on to the wall."""
    p = w.on(x, z, side, off); o.data.transform(Matrix.Translation(p) @ Matrix.Rotation(w.face_rz(side, x), 4, "Z")); o.data.update(); return o


def vent(w, x, z, s=0.11, side=1):
    """A triangular vent: a dark hole inside a hand-moulded lip."""
    bm = bmesh.new(); A = [(-s, 0), (s, 0), (0, s * 1.75)]; c = (0, s * 0.6); B = [(c[0] + (px - c[0]) * 1.42, c[1] + (pz - c[1]) * 1.42) for px, pz in A]
    a, m, b = ([bm.verts.new((px, y, pz)) for px, pz in q] for q, y in ((A, -0.006), ([((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(A, B)], -0.042), (B, 0.02)))
    bm.faces.new(a)
    for i in range(3):
        j = (i + 1) % 3
        for p, q in ((a, m), (m, b)):
            f = bm.faces.new((p[j], p[i], q[i], q[j])); f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index]); bm.normal_update()
    for f in bm.faces:
        if f.normal.y > 0 and not f.material_index:
            f.normal_flip()
    o = new("TrimVent", bm, DARK()); o.data.materials.append(JUSS() if w.trim else HMUD()); return put(whole(o), w, x, z, side)


def window(w, x, z, ww=0.56, wh=0.78, ajar=False):
    """A small shuttered window, high in the wall, with three vents over it."""
    t = JUSS() if w.trim else HMUD(); q = [box("Trim", (s * (ww / 2 + 0.06), -0.02, -0.10), (0.13, 0.12, wh + 0.2), t, 0.3, 0.008, 0.02) for s in (-1, 1)] + [box("Trim", (0, -0.02, wh), (ww + 0.34, 0.14, 0.13), t, 0.3, 0.008, 0.02), box("Trim", (0, -0.04, -0.12), (ww + 0.38, 0.20, 0.10), t, 0.3, 0.008, 0.02)]
    bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((-ww / 2, -0.012, 0), (ww / 2, -0.012, 0), (ww / 2, -0.012, wh), (-ww / 2, -0.012, wh))]); q.append(new("Trim", bm, DARK()))
    for s in (-1, 1):
        leaf = [box("Trim", (-s * (0.25 + k * 0.5) * ww / 2, 0, 0.01), (ww / 4 - 0.006, 0.030, wh - 0.02), WOOD(), 0, 0.003, 0.006) for k in range(2)] + [box("Trim", (-s * ww / 4, -0.022, wh * k), (ww / 2 - 0.02, 0.022, 0.07), WOOD(), 0, 0.002, 0.005) for k in (0.14, 0.76)]
        leaf += [cyl("Trim", (-s * ww * u, -0.034, wh * k + 0.035), 0.011, 0.012, IRON(), 6, 0.005, axis=(0, -1, 0)) for u in (0.12, 0.38) for k in (0.14, 0.76)]
        d = 0.075; bm = bmesh.new(); bm.faces.new([bm.verts.new((-s * ww / 4 + px * d, -0.0165, wh * 0.5 + pz * d * 1.5)) for px, pz in ((-1, 0), (0, -1), (1, 0), (0, 1))]); leaf.append(new("Trim", bm, ORN((0.42, 0.06, 0.03), "r")))
        o = join(leaf, "Trim"); o.data.transform(Matrix.Translation((s * ww / 2, -0.032, 0)) @ Matrix.Rotation((-s * 0.95) if ajar and s > 0 else 0, 4, "Z")); q.append(o)
    o = put(join(q, "TrimWindow"), w, x, z); whole(o)
    for dx, dz in ((-0.17, 0.27), (0.17, 0.27), (0, 0.55)):
        if z + wh + dz + 0.2 < w.h - 0.9:
            vent(w, x + dx, z + wh + dz, 0.085)
    return o


def surround(w, p, dw, dh):
    """What frames a door: raised plaster, and a row of small triangles over the lintel."""
    t = JUSS() if w.trim else HMUD(); q = [box("Trim", (s * (dw / 2 + 0.28), 0, -0.2), (0.24, 0.07, dh + 0.54), t, 0.4, 0.012, 0.012, smooth=False) for s in (-1, 1)] + [box("Trim", (0, 0, dh + 0.32), (dw + 0.92, 0.10, 0.17), t, 0.4, 0.012, 0.014, smooth=False)]
    for o in q:         # follows the lean of the wall
        for v in o.data.vertices:
            v.co.y -= batter(v.co.z, w.h, w.foot)
    o = join(q, "TrimDoor"); c = w.a + w.d * p + w.out * (THICK / 2); o.data.transform(Matrix.Translation(c) @ Matrix.Rotation(w.rz, 4, "Z")); whole(o)
    if dh + 1.0 < w.h - 0.86:
        for k in range(5):
            vent(w, p + (k - 2) * 0.27, dh + 0.60, 0.085)


def spout(w, x):
    """مرزاب: a hollowed log that throws the roof water clear of the wall."""
    bm = bmesh.new(); N = 7; P = [[(r * math.cos(a), -y, r * math.sin(a) - 0.10 * y) for a in np.linspace(math.pi * 0.96, math.pi * 2.04, N)] for r, y in ((0.085, -0.2), (0.080, 0.62), (0.055, 0.62), (0.058, -0.2))]
    L = [[bm.verts.new(p) for p in r] for r in P]
    for a, b in ((0, 1), (1, 2), (2, 3)):
        for i in range(N - 1):
            bm.faces.new((L[a][i], L[a][i + 1], L[b][i + 1], L[b][i]))
    for i in (0, N - 1):
        bm.faces.new([L[k][i] for k in range(4)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); put(whole(new("TrimSpout", bm, WOOD())), w, x, w.h - 0.93)


def corner(c, h, foot, mat=None, base=0.0):
    """Two walls meet in a rounded shoulder with the same lean."""
    prof = [(THICK / 2 + 0.012 + batter(max(0, z), h, foot) - (0.05 if z == h else 0) - (0.03 if z <= 0 and not base else 0), z) for z in [-0.3 if not base else 0, 0.3, 0.8, 1.6, 2.4, h - 0.05, h] if z <= h]
    bm = bmesh.new(); N = 20; L = [[bm.verts.new((c[0] + (r + 0.02 * noise.noise(Vector((c[0] + math.cos(t), c[1] + math.sin(t), z)))) * math.cos(t), c[1] + (r + 0.02 * noise.noise(Vector((c[0] + math.cos(t), c[1] + math.sin(t), z)))) * math.sin(t), base + z)) for t in np.linspace(0, 2 * math.pi, N, endpoint=False)] for r, z in prof]
    for a, b in zip(L, L[1:]):
        for i in range(N):
            bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    bm.faces.new(L[-1]); return whole(new("W", bm, mat or HMUD(), True))


def crown(a, b, z, trim):
    """شرف: the stepped teeth; on the better houses their tips are gypsum."""
    o = W.shurfa_row((*a, 0), (*b, 0), z, MUD())
    if o and trim:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, z + 0.15), plane_no=(0, 0, 1)); o.data.materials.append(JUSS())
        for f in bm.faces:
            f.material_index = int(f.calc_center_median().z > z + 0.15)
        bm.to_mesh(o.data); bm.free()
    return o


def patches(w, n, taken):
    """Where the plaster has let go of the bricks."""
    for _ in range(n):
        for _ in range(20):
            ww = R.uniform(1.1, 2.3); x = R.uniform(0.2, w.L - 0.2); k = int(R.integers(KINDS)); hh = ww * R.uniform(0.6, 0.78)
            if w.free(x, ww / 2, taken):
                z = 0.0 if k % 2 else R.uniform(0.5, max(0.55, w.h - 1.0 - hh)); u, v = (k % 2) * 0.5, 0.5 - (k // 2) * 0.5; e = 0.004; f = R.random() < 0.5; uv = (u + e, v + e, u + 0.5 - e, v + 0.5 - e)
                w.decal(x - ww / 2, x + ww / 2, z, z + hh, SPALL(), (uv[2], uv[1], uv[0], uv[3]) if f else uv); taken.append((x, ww / 2 + 0.2)); break


# ---------------------------------------------------------------- المرقب

def turn(c, r, a, z=0.0):
    return Vector((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))


def arc(name, c, r0, r1, a, b, z0, z1, mat, amp=0.0, cell=0.35, bevel=0.0):
    """A solid slice of a ring."""
    n = max(1, round((b - a) * r1 / cell)); bm = bmesh.new(); G = [[bm.verts.new(turn(c, r, a + (b - a) * i / n, z)) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))] for i in range(n + 1)]
    for p, q in zip(G, G[1:]):
        for k in range(4):
            bm.faces.new((p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]))
    bm.faces.new(G[0][::-1]); bm.faces.new(G[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.9], offset=bevel, segments=1, affect="EDGES")
    o = new(name, bm, mat); return whole(W.rough(o, amp, 1.4, 3, 0.3 * amp) if amp else o)


class Shell(Wall):
    """A round, leaning wall. "Along" is the angle in radians; holes = [(angle, width, z0, z1)] go right through."""

    def __init__(self, c, h, out, thick, holes=(), rings=(), base=0.0, tex=None, start=0.0, step=0.13, name="Tower"):
        self.c, self.h, self.base, self.out_, self.thick, self.trim, self.metre = c, h, base, out, thick, True, out(0); T2 = 2 * math.pi; tex = tex or (lambda z: z / SPAN)
        holes = [((a - start) % T2, w / 2 / out(z0), z0, z1) for a, w, z0, z1 in holes]
        def fill(marks, d):
            v = [marks[0]]
            for e in marks[1:]:
                if e - v[-1] > 1e-3:
                    n = max(1, round((e - v[-1]) / d)); v += [v[-1] + (e - v[-1]) * (i + 1) / n for i in range(n)]
            return v
        xs = fill(sorted({0.0, T2} | {a + s * w for a, w, _, _ in holes for s in (-1, 1)}), step); band = [(z - 0.05, z + 0.05) for z in rings]
        zs = fill(sorted({0.0, h - 0.05, h} | ({-0.3, 0.12, 0.30} if not base else set()) | {z for q in holes for z in q[2:]} | {z + o for p, q in band for z, o in ((p, -0.012), (p, 0), (q, 0), (q, 0.012))}), 0.36); zs = [z for z in zs if z <= h]
        N = len(xs) - 1; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = {}; near = lambda a, b: abs(a - b) < 2e-3
        def at(s, i, j):
            i %= N
            if (s, i, j) not in V:
                a, z = xs[i] + start, zs[j]; q = turn(c, out(z), a, z + base); w = noise.noise(q * 0.8 + Vector((9 * s, 0, 0))) * 0.045 + noise.noise(q * 2.6) * 0.014; r = out(max(0, z)) + w if s > 0 else out(max(0, z)) - thick(max(0, z)) + w * 0.4
                if s > 0 and not base and z < 0.31:
                    r -= (0.31 - max(0, z)) * 0.16 * (1 + 1.6 * noise.noise(q * 1.6))
                if s > 0 and any(p - 2e-3 < z < q_ + 2e-3 for p, q_ in band):
                    r += 0.05
                V[s, i, j] = bm.verts.new(turn(c, r, a, z + base))
            return V[s, i, j]
        cell = lambda i, j: 0 <= j < len(zs) - 1 and not any(a - w - 1e-4 < xs[i % N] and xs[i % N + 1] < a + w + 1e-4 and z0 - 1e-4 < zs[j] and zs[j + 1] < z1 + 1e-4 for a, w, z0, z1 in holes)
        def face(k, m=0, sharp=False):
            f = bm.faces.new([at(*p) for p in k]); f.smooth = not sharp; f.material_index = m
            for l, (s, i, j) in zip(f.loops, k):     # wrapped round the tower; every storey starts its own stretch of the picture
                l[uv].uv = (xs[i] / T2 * (8 if m == 1 else 4) + (0 if not sharp or s > 0 else 0.13), zs[j] / 2 if m == 1 else tex((zs[k[0][2]] + zs[k[2][2]]) / 2)[0] + zs[j] / SPAN)
        for i in range(N):
            for j in range(len(zs) - 1):
                if not cell(i, j):
                    continue
                white = any(near(zs[j], p) and near(zs[j + 1], q) for p, q in band); face(((1, i, j), (1, i + 1, j), (1, i + 1, j + 1), (1, i, j + 1)), int(white)); face(((-1, i + 1, j), (-1, i, j), (-1, i, j + 1), (-1, i + 1, j + 1)), 2)
                if not cell(i, j + 1):
                    face(((1, i, j + 1), (1, i + 1, j + 1), (-1, i + 1, j + 1), (-1, i, j + 1)), 0, True)
                if j and not cell(i, j - 1):
                    face(((1, i + 1, j), (1, i, j), (-1, i, j), (-1, i + 1, j)), 0, True)
                if not cell(i - 1, j):
                    face(((-1, i, j), (1, i, j), (1, i, j + 1), (-1, i, j + 1)), 0, True)
                if not cell(i + 1, j):
                    face(((1, i + 1, j), (-1, i + 1, j), (-1, i + 1, j + 1), (1, i + 1, j + 1)), 0, True)
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index:
                e.smooth = False
        self.o = whole(new(name, bm, HMUD())); me = self.o.data; me.materials.append(JUSS()); me.materials.append(HMUD()); self.o["own_uv"] = 1; self.tree = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def on(self, x, z, side=1, off=0.0):
        n = turn((0, 0), 1, x) * side; r = self.out_(max(0, z)) - (0 if side > 0 else self.thick(max(0, z))); p = turn(self.c, r, x, z + self.base); hit = self.tree.ray_cast(p + n * 0.3, -n, 0.6)[0]
        return (hit if hit else p) + n * off

    def face_rz(self, side=1, x=0):
        return x + math.pi / 2 * side

    def bend(self, o, x):
        """Wraps a piece modelled flat (face towards -Y, foot at z = 0) round the tower, lean and all."""
        for v in o.data.vertices:
            z = v.co.z; v.co = turn(self.c, self.out_(max(0, z)) - v.co.y, x + v.co.x / self.out_(max(0, z)), z + self.base)
        o.data.update(); return o


def marqab(c, h=9.5, deck=2.7):
    """The watchtower. The way up is inside: a low door the villagers walled shut, a stair in the dark with slits to
    look out of, and a hatch in the deck beside Saad. The stair takes 1.45 turns and arrives at the angle a1."""
    a0 = math.radians(200); a1 = a0 + 1.45 * 2 * math.pi; out = lambda z: 2.28 + 0.67 * (1 - min(1, z / h)) ** 1.25; thick = lambda z: 0.60 - 0.18 * z / h; n = 54; s0 = a0 + 0.27; top = h + 0.02
    rise = lambda a: top * (a - s0) / (a1 - s0); slits = [(a0 + d, rise(a0 + d) + 1.0) for d in (1.15, 2.5, 3.9, 5.3, 6.9)]; rings = (2.95, 5.75, 8.12)
    tex = lambda z: (0 if z < 2.95 else 0.27 - 2.95 / SPAN if z < 5.75 else 0.93 - h / SPAN,)
    s = Shell(c, h - 0.24, out, thick, [(a0, 1.24, 0.0, 2.04)] + [(a, 0.17, z, z + 0.66) for a, z in slits], rings, 0.0, tex, a0 - math.pi)
    # Round the door and the slits.
    q = [box("Trim", (k * 0.76, -0.01, -0.1), (0.25, 0.09, 2.36), JUSS(), 0.4, 0.012, 0.012, smooth=False) for k in (-1, 1)] + [box("Trim", (0, -0.02, 2.24), (1.92, 0.11, 0.17), JUSS(), 0.2, 0.012, 0.014, smooth=False), box("Trim", (0, 0.16, 1.98), (1.55, 0.42, 0.13), WOOD(), 0.2, 0.006, 0.02)]
    for o in q:
        whole(s.bend(o, a0))
    for a, z in slits:
        for o in [box("Trim", (k * 0.135, 0, z - 0.08), (0.10, 0.08, 0.82), JUSS(), 0, 0.006, 0.015) for k in (-1, 1)] + [box("Trim", (0, -0.01, z + 0.68), (0.44, 0.10, 0.10), JUSS(), 0, 0.006, 0.015)]:
            whole(s.bend(o, a))
        vent(s, a, z + 0.92, 0.075)
    for z, m, big in ((2.42, 0, 0.0), (3.20, 18, 0.11), (6.00, 16, 0.11), (7.72, 20, 0.085)):
        for k in range(m):
            a = a0 + 2 * math.pi * k / m
            if all(abs((a - b + math.pi) % (2 * math.pi) - math.pi) > 0.24 or not z - 0.95 < y < z + 0.35 for b, y in slits):
                vent(s, a, z, big)
    for k in range(5):
        vent(s, a0 + (k - 2) * 0.10, 2.50, 0.075)
    s.decal(a0 - math.pi, a0 + math.pi, 8.26, 8.56, FRIEZE(), (0, 0, 12, 1), 1, 0.014, 0.3)
    for d, z, k, w in ((0.95, 0.0, 1, 1.7), (-1.05, 3.65, 2, 1.7), (2.95, 0.0, 3, 1.9), (1.75, 4.05, 0, 1.5), (-0.35, 6.35, 2, 1.3), (4.1, 6.4, 0, 1.4)):
        u, v = (k % 2) * 0.5, 0.5 - (k // 2) * 0.5; e = 0.004; s.decal(a0 + d - w / 2 / out(z), a0 + d + w / 2 / out(z), z, z + w * 0.72, SPALL(), (u + e, v + e, u + 0.5 - e, v + 0.5 - e))
    # The stair: solid mud as far as a man can stoop, then slabs hung between the newel and the wall.
    for i in range(n):
        a, b = s0 + (a1 - s0) * i / n, s0 + (a1 - s0) * (i + 1) / n; z = top * (i + 1) / n; arc("Stair", c, 0.60, out(z) - thick(z) + 0.07, a, b + 0.015, -0.2 if z < 2.4 else z - 0.42, z, MUD(), 0.010, 0.30, 0.018)
    whole(cyl("TowerNewel", (*c, -0.3), 0.70, h + 0.1, MUD(), 26, 0.67, 16, 0.03))
    # The deck on its ring of logs, open over the last of the stair.
    hatch = a1 - (a1 - s0) * 2.95 / top; T2 = 2 * math.pi; z = h - 0.22
    arc("Deck", c, 0.02, 0.68, 0, T2, z, top, MUD(), 0, 0.2); arc("Deck", c, 0.67, 1.91, a1, hatch + T2, z, top, MUD(), 0); arc("Deck", c, 1.90, deck, 0, T2, z, top, MUD(), 0); new_ = arc("TrimCeiling", c, 0.6, 1.95, a1, hatch + T2, z - 0.02, z - 0.008, RIBS())
    for k in range(18):
        a = T2 * k / 18; solid = (a - a1) % T2 < hatch + T2 - a1 - 0.3; r = 0.3 if solid else 1.86; whole(cyl("Beam2", turn(c, r, a, h - 0.31), 0.075, deck + 0.24 - r, WOOD(), 9, 0.065, 5, 0.015, axis=(math.cos(a), math.sin(a), 0)))
    arc("Parapet", c, 1.90, 2.05, hatch - 0.05, a1 - 0.06, h, h + 0.42, MUD(), 0.012, 0.3, 0.03); arc("Parapet", c, 0.65, 2.05, hatch - 0.07, hatch, h, h + 0.42, MUD(), 0.012, 0.3, 0.03)
    par = Shell(c, 0.86, lambda z: deck - 0.02 - 0.05 * z, lambda z: 0.25, [(a0 + 0.42 + T2 * k / 9, 0.16, 0.34, 0.60) for k in range(9)], (0.74,), h, lambda z: (0.55,), a0 - math.pi, 0.125, "Parapet"); N = 26
    for k in range(N):
        if abs(((k + 0.5) / N * T2 - a0 + math.pi) % T2 - math.pi) > 0.20:
            crown(turn(c, deck - 0.18, T2 * k / N)[:2], turn(c, deck - 0.18, T2 * (k + 1) / N)[:2], h + 0.84, True)
    # طرمة: a box hung over the door, for stones and for looking straight down.
    m, t = turn(c, deck + 0.20, a0), Vector((-math.sin(a0), math.cos(a0), 0)); w = Wall((m - t * 0.62)[:2], (m + t * 0.62)[:2], 1.55, (), 0.0, True, MUD(), h - 0.42, bands=False)
    box("Trim", (m.x, m.y, h - 0.47), (0.66, 1.36, 0.07), WOOD(), 0, 0.004, 0.01, a0); crown((m - t * 0.62)[:2], (m + t * 0.62)[:2], h + 1.12, True); whole(put(box("Trim", (0, 0, 0), (1.32, 0.07, 0.10), JUSS(), 0.3, 0.008, 0.015), w, 0.62, 1.22))
    [vent(w, 0.62 + (k - 1) * 0.34, 0.62, 0.10) for k in range(3)]; [vent(w, 0.62 + (k - 0.5) * 0.34, 0.95, 0.075) for k in range(2)]
    for k in (-0.45, 0.45):
        p, e = turn(c, 2.22, a0, h - 1.25) + t * k, turn(c, deck + 0.42, a0, h - 0.50) + t * k; whole(cyl("Beam2", p, 0.055, (e - p).length, WOOD(), 8, axis=tuple(e - p)))
    # What the caller left behind: his mat, a jar, a lantern on the way up, and a stroke on the wall for every night.
    whole(box("Rug", turn(c, 1.75, a1 + 0.85, top), (1.30, 0.80, 0.02), W._get("wool0", lambda: W._sadu((0.28, 0.025, 0.02), 0)), 0.3, 0.004, 0.008)); import places as P; P.jar(turn(c, 2.08, a1 + 2.3, top), 0.8)
    a = a0 + 3.25; q = s.on(a, rise(a) + 1.35, -1); d = turn((0, 0), 1, a); whole(box("Trim", q - d * 0.10, (0.24, 0.30, 0.04), WOOD(), 0, 0.004, 0.008, a)); W.lantern(tuple(q - d * 0.12 + Vector((0, 0, 0.042))), 34)
    for i in range(95):
        g, k = divmod(i, 5); a = a0 + 0.75 + g * 0.40 + (k * 0.032 if k < 4 else 0.048); z = rise(a0 + 0.75 + g * 0.40) + 1.25 + R.uniform(-0.02, 0.02)
        if all(abs((a - b + math.pi) % T2 - math.pi) > 0.12 or abs(z - y - 0.3) > 0.7 for b, y in slits):
            o = box("Mark", (0, 0, 0 if k < 4 else 0.08), (0.013, 0.006, 0.19) if k < 4 else (0.17, 0.006, 0.013), P.coal(), 0, 0, 0); put(o, s, a, z, -1, 0.009)
    arc("Mastaba", c, 2.80, 3.36, a0 + 0.42, a0 + 1.05, -0.1, 0.44, MUD(), 0.02, 0.3, 0.05); W.ground("TowerFloor", (3.6, 3.6), 0.6, lambda x, y: 0.12 if math.hypot(x - c[0], y - c[1]) < 2.5 else -0.4, MUD(), c)
    # The mud that closes the door until he has no other names left to call.
    q = [box("Seal", turn(c, 2.66 + 0.03 * math.sin(j * 5 + k), a0 + (k - 1 + (0.25 if j % 2 else -0.1)) * 0.155, j * 0.338), (0.44, 0.44, 0.345), MUD(), 0.15, 0.03, 0.05, a0) for j in range(6) for k in range(3)]; join(q, "Seal").name = "KEEP_OC_SEAL_tower"
    M_ = W.marker; M_("DOOR_tower", turn(c, 3.6, a0, 0.05), a0 + math.pi / 2); M_("TOWER_top", turn(c, 1.0, a1, h + 0.05), a1 + math.pi * 1.5); M_("CREATURE_munadi", turn(c, 1.25, a1 + math.pi, h + 0.03), a1 + math.pi * 1.5); M_("TAPE_08", turn(c, 1.7, a1 + 1.7, h + 0.05))
    W.bound(*[turn(c, deck + 0.02, b)[:2] for b in np.linspace(0, T2, 25)], h=h + 2.6, z0=h - 0.3); return s


# ---------------------------------------------------------------- Whole houses

def house(x0, y0, x1, y1, h, doors=(), trim=False, foot=0.10, front="", inside=False, upper=None, worn=1):
    """doors: {side: [(pos, w, h, kind)]}, side in s,n,w,e; kind open|closed|sealed. front = the sides people see.
    inside = the player can walk in; upper = (x0, y0, x1, y1) of a room on the roof."""
    D = dict(doors); walls = {}; n0 = 0
    for side, a, b, rz in (("s", (x0, y0), (x1, y0), 0), ("n", (x1, y1), (x0, y1), math.pi), ("w", (x0, y1), (x0, y0), -math.pi / 2), ("e", (x1, y0), (x1, y1), math.pi / 2)):
        ds = D.get(side, []); w = walls[side] = Wall(a, b, h, [(p, q, dh) for p, q, dh, _ in ds], foot, trim, hollow=not inside); crown(a, b, h, trim); corner(a, h, foot); taken = []
        for p, q, dh, k in ds:
            c = w.a + w.d * p; k, _, who = k.partition(":"); o = W.door((c.x, c.y, 0), q, dh, rz, {"open": 1.9, "ajar": 0.45}.get(k, 0.0), k == "sealed"); surround(w, p, q, dh)
            if who:              # a door the game can open: kept as its own objects, with its hinge
                W.name_door(o, who, c, q, rz)
        if side in front:
            for i in range(max(1, round(w.L / 3.4))):
                x = (i + 0.5) * w.L / max(1, round(w.L / 3.4))
                if w.free(x, 0.62):
                    window(w, x, 1.72, ajar=R.random() < 0.3); taken.append((x, 0.62)); n0 += 1
            patches(w, worn + int(w.L > 11), taken)
        for i in range(int(w.L / 0.9)):
            x = 0.45 + i * 0.9
            if 0.4 < x < w.L - 0.4:
                vent(w, x, h - 0.64, 0.085)
        for i in range(int(w.L / 3.0)):
            spout(w, 1.35 + i * 3.0)
        if inside:
            z = h - 1.0 - 0.43; u = R.uniform(0, 1); w.decal(0.26, w.L - 0.26, z, z + 0.29, FRIEZE(), (u + w.L / 1.2, 0, u, 1), -1, 0.014, 0.3)
    box("Roof", ((x0 + x1) / 2, (y0 + y1) / 2, h - 1.0), (x1 - x0 - 0.3, y1 - y0 - 0.3, 0.22), MUD(), 0.4, 0.03, 0.02); n = int((x1 - x0) / 0.55)
    join([cyl("Beam", (x0 + 0.4 + i * 0.55, y0 + 0.1, h - 1.11), 0.075 + R.uniform(-0.012, 0.014), y1 - y0 - 0.2, WOOD(), 9, 0.06, 9, 0.035, axis=(R.normal(0, 0.004), 1, 0)) for i in range(max(1, n))], "Beams")
    if inside:
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in ((x0 + 0.2, y0 + 0.2, h - 1.035), (x0 + 0.2, y1 - 0.2, h - 1.035), (x1 - 0.2, y1 - 0.2, h - 1.035), (x1 - 0.2, y0 + 0.2, h - 1.035))]); new("TrimCeiling", bm, RIBS())
    if upper:
        room(*upper, h - 0.8, 2.5, trim)
    return walls


def room(x0, y0, x1, y1, z, h, trim):
    """A room on the roof, only ever seen from below or from the watchtower."""
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(P, P[1:] + P[:1]):
        w = Wall(a, b, h, (), 0.05, trim, MUD(), z, hollow=True); corner(a, h, 0.05, MUD(), z); crown(a, b, z + h, trim)
        for i in range(max(1, int(w.L / 2.4))):
            window(w, (i + 0.5) * w.L / max(1, int(w.L / 2.4)), 1.0, 0.5, 0.62, R.random() < 0.4)
    box("Roof", ((x0 + x1) / 2, (y0 + y1) / 2, z + h - 0.7), (x1 - x0 - 0.3, y1 - y0 - 0.3, 0.2), MUD(), 0.6, 0.03, 0.02)


def fence(a, b, h, foot=0.04, worn=1, crowned=True):
    """A free-standing wall, the same on both sides."""
    w = Wall(a, b, h, (), foot, both=True); crown(a, b, h, False) if crowned else None; [corner(p, h, foot) for p in (a, b)]; patches(w, worn, []); return w


def bench(c, L, rz=0.0):
    """دكة: the mud seat by the door."""
    box("Mastaba", (*c, -0.1), (L, 0.5, 0.56), MUD(), 0.3, 0.025, 0.06, rz)


def street():
    """Four houses on one alley: enough to judge a change by."""
    W.ground("Sand", (30, 40), 0.6, lambda x, y: noise.noise(Vector((x * 0.8, y * 0.8, 2))) * 0.05, W.sand("SandHijra"), (0, 12))
    house(-10, 2, -1.5, 11, 3.7, {"e": [(4.0, 1.15, 2.05, "sealed")], "s": [(6.4, 1.1, 2.0, "sealed")]}, front="se", worn=2)
    house(1.5, 2, 9.5, 9.5, 3.4, {"w": [(3.2, 1.15, 2.05, "sealed")], "s": [(1.9, 1.1, 2.0, "closed")]}, front="ws", worn=2)
    house(1.5, 10.6, 10, 23, 4.1, {"w": [(3.0, 1.15, 2.05, "sealed"), (9.4, 1.15, 2.05, "ajar")]}, True, front="w", upper=(4.4, 14.5, 9.6, 20.5))
    house(-10, 12.2, -1.5, 22.5, 3.9, {"e": [(5.0, 1.2, 2.1, "open")]}, True, front="e", inside=True); W.night(0.06, 1.7, (-0.55, 0.5, -0.62))


if __name__ == "__main__":
    import human as H, scene as S
    want = sys.argv[2] if len(sys.argv) > 2 else "0123"; H.reset(); S.setup(860, 480, 12)
    if min(want) < "4":
        street()
    else:
        W.ground("Sand", (30, 30), 0.6, lambda x, y: noise.noise(Vector((x * 0.8, y * 0.8, 2))) * 0.05, W.sand("SandHijra"), (0, 0)); marqab((0, 0)); W.night(0.06, 1.7, (-0.55, 0.5, -0.62)); bpy.data.objects.remove(bpy.data.objects["KEEP_OC_SEAL_tower"])
    HMUD().node_tree.nodes["Low"].outputs[0].default_value = 0; sc = bpy.context.scene; cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); C.link(cam); cam.data.lens = 22; sc.camera = cam; sc.view_settings.exposure = 0.6
    S.light("POINT", (0, 0, 2), (0, 0, 0), 420, (1.0, 0.80, 0.58), 0.1); lamp = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "POINT"][-1]
    for i, (a, b) in enumerate((((0, -4, 1.65), (-2.5, 6, 2.0)), ((0.9, 17.5, 1.65), (-1.8, 11, 1.8)), ((-0.9, 9.5, 1.65), (1.6, 14.5, 2.2)), ((-3.5, 14, 1.65), (-8, 21, 1.9)),
                                ((-10, -6, 1.65), (0, 0, 5.4)), ((-5.6, -1.2, 1.65), (0, 0, 2.6)), ((-1.75, -0.6, 1.7), (0.2, -2.6, 2.6)), ((1.9, 1.0, 11.2), (-1.2, -0.6, 9.6)), ((0.2, 1.5, 5.2), (-2.2, 0.6, 5.9)))):
        if str(i) not in want:
            continue
        cam.location = a; cam.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); lamp.location = Vector(a) + Vector((0.3, 0, 0.4)); lamp.data.energy = 420 if i < 4 else (900, 420, 60, 200, 60)[i - 4]; sc.render.filepath = f"{sys.argv[1]}{i}.png"; bpy.ops.render.render(write_still=True)
