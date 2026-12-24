"""Skin, wool and cotton at the scale the eye checks first: pores, wrinkles, veins, dried clay, creases, dust in the folds.

Works on a finished character: reads the mesh and the baked pictures, finds where every texel sits in space, builds a height
field there and writes colour, normal and the packed map (G height, B hollows, A smoothness) back.

    python skins.py <Name> <Characters folder> [folder with the pictures as baked]
    python skins.py details <texture folder>          the two detail maps"""
import bpy, glob, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import surfaces as Q
from numba import njit, prange
from scipy import ndimage as nd
from PIL import Image

mix, smooth = Q.mix, Q.smooth


# ---------------------------------------------------------------- where a texel is

@njit(parallel=True, fastmath=True, cache=True)
def _raster(n, uv, P, N, pos, nor, who):
    for band in prange(16):                       # each band of rows on its own, so no two write one texel
        lo, hi = band * n // 16, (band + 1) * n // 16
        for t in range(len(uv)):
            a, b, c = uv[t, 0] * n - 0.5, uv[t, 1] * n - 0.5, uv[t, 2] * n - 0.5; det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) < 1e-9:
                continue
            y0, y1 = max(lo, int(min(a[1], b[1], c[1]))), min(hi - 1, int(max(a[1], b[1], c[1])) + 1); x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(n - 1, int(max(a[0], b[0], c[0])) + 1)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / det; w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / det; u = 1 - v - w; e = -0.02
                    if u >= e and v >= e and w >= e:
                        for k in range(3):
                            pos[y, x, k] = u * P[t, 0, k] + v * P[t, 1, k] + w * P[t, 2, k]; nor[y, x, k] = u * N[t, 0, k] + v * N[t, 1, k] + w * N[t, 2, k]
                        who[y, x] = t


class Skin:
    """The texels of one mesh: position, normal, tangent frame, and how many texels make a metre."""

    def __init__(self, ob, n):
        me = ob.data; me.calc_loop_triangles(); T = len(me.loop_triangles); vi, li = np.empty(T * 3, np.int64), np.empty(T * 3, np.int64); me.loop_triangles.foreach_get("vertices", vi); me.loop_triangles.foreach_get("loops", li)
        M = np.array(ob.matrix_world); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3) @ M[:3, :3].T; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].uv.foreach_get("vector", uv)
        self.n = n; self.pos, self.nor, self.who = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 3), np.float32), np.full((n, n), -1, np.int32); _raster(n, uv.reshape(-1, 2)[li].reshape(-1, 3, 2).astype(np.float64), co[vi].reshape(-1, 3, 3), cn[li].reshape(-1, 3, 3).astype(np.float64), self.pos, self.nor, self.who)
        self.on = self.who >= 0; self.near = nd.distance_transform_edt(~self.on, return_distances=False, return_indices=True); self.nor /= np.maximum(np.linalg.norm(self.nor, axis=2, keepdims=True), 1e-6)
        self.tu, self.tv = self.slope(self.pos, 1), self.slope(self.pos, 0); a = np.linalg.norm(self.tu, axis=2)[self.on]; self.px = float(np.median(a)) if self.on.any() else 1e-3       # metres in a texel

    def slope(self, a, ax):
        """Difference along rows or columns that never looks outside its own piece of cloth."""
        ok = self.on; f, b = np.roll(a, -1, ax), np.roll(a, 1, ax); far = 0.012; same = lambda q: q[0] & (np.linalg.norm(q[1] - self.pos, axis=2) < far); F = same((np.roll(ok, -1, ax), np.roll(self.pos, -1, ax))); B = same((np.roll(ok, 1, ax), np.roll(self.pos, 1, ax)))
        F, B, c = (F & ok), (B & ok), a
        if a.ndim == 3:
            F, B = F[..., None], B[..., None]
        return np.where(F & B, (f - b) * 0.5, np.where(F, f - c, np.where(B, c - b, 0)))

    def fill(self, a):
        return a[self.near[0], self.near[1]]

    def blur(self, a, metres):
        s = metres / self.px; w = nd.gaussian_filter(self.on.astype(np.float32), s); return nd.gaussian_filter(np.where(self.on, a, 0).astype(np.float32), s) / np.maximum(w, 1e-3)

    def normal(self, h):
        """Slopes of the height field, measured on the body and not in the picture."""
        T, B, N = self.tu, self.tv, self.nor; du, dv = self.slope(h, 1), self.slope(h, 0); t = T - N * (T * N).sum(2, keepdims=True); l = np.maximum(np.linalg.norm(t, axis=2), 1e-9); t = t / l[..., None]; b = B - N * (B * N).sum(2, keepdims=True); bt = (b * t).sum(2); b2 = b - t * bt[..., None]; lb = np.maximum(np.linalg.norm(b2, axis=2), 1e-9)
        gx = du / l; gy = (dv - gx * bt) / lb; gx, gy = np.clip(gx, -2.5, 2.5), np.clip(gy, -2.5, 2.5); return np.dstack([-gx, -gy, np.ones_like(gx)]) / np.sqrt(gx * gx + gy * gy + 1)[..., None]


# ---------------------------------------------------------------- noise in space, so no seam shows where the picture was cut

@njit(parallel=True, fastmath=True, cache=True)
def _noise(P, on, scale, oct_, rough, seed, ridge):
    n, m = P.shape[:2]; o = np.zeros((n, m), np.float32); perm = np.empty((512,), np.int64); np.random.seed(seed); q = np.random.permutation(256)
    for i in range(512):
        perm[i] = q[i & 255]
    G = np.empty((256, 3)); 
    for i in range(256):
        a, b, c = np.random.normal(0, 1), np.random.normal(0, 1), np.random.normal(0, 1); l = math.sqrt(a * a + b * b + c * c) + 1e-9; G[i, 0], G[i, 1], G[i, 2] = a / l, b / l, c / l
    for y in prange(n):
        for x in range(m):
            if not on[y, x]:
                continue
            s = 0.0; amp = 1.0; tot = 0.0; fx, fy, fz = P[y, x, 0] / scale[0] + 37.1, P[y, x, 1] / scale[1] + 11.7, P[y, x, 2] / scale[2] + 71.3
            for k in range(oct_):
                i, j, l = math.floor(fx), math.floor(fy), math.floor(fz); u, v, w = fx - i, fy - j, fz - l; a, b, c = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10), w * w * w * (w * (w * 6 - 15) + 10); r = 0.0
                for d in range(8):
                    p, q_, t = d & 1, (d >> 1) & 1, d >> 2; g = G[perm[(perm[(perm[(i + p) & 255] + j + q_) & 255] + l + t) & 255]]; r += (a if p else 1 - a) * (b if q_ else 1 - b) * (c if t else 1 - c) * (g[0] * (u - p) + g[1] * (v - q_) + g[2] * (w - t))
                r *= 1.8; r = 1 - 2 * abs(r) if ridge else r; s += r * amp; tot += amp * amp; amp *= rough; fx, fy, fz = fx * 2.03 + 5.3, fy * 2.03 + 1.9, fz * 2.03 + 8.1
            o[y, x] = s / math.sqrt(tot)
    return o


@njit(parallel=True, fastmath=True, cache=True)
def _cells(P, on, size, seed):
    """Distance to the edge between two cells in space (as a share of the cell size) and the cell's own number."""
    n, m = P.shape[:2]; e = np.ones((n, m), np.float32); num = np.zeros((n, m), np.float32)
    for y in prange(n):
        for x in range(m):
            if not on[y, x]:
                continue
            f = (P[y, x, 0] / size + 91.0, P[y, x, 1] / size + 57.0, P[y, x, 2] / size + 33.0); i0, j0, k0 = math.floor(f[0]), math.floor(f[1]), math.floor(f[2]); d1 = d2 = 1e9; who = 0.0
            for i in range(i0 - 1, i0 + 2):
                for j in range(j0 - 1, j0 + 2):
                    for k in range(k0 - 1, k0 + 2):
                        h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (seed * 2654435); h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF; a, b, c = (h & 1023) / 1023, ((h >> 10) & 1023) / 1023, ((h >> 20) & 1023) / 1023; d = math.sqrt((i + a - f[0]) ** 2 + (j + b - f[1]) ** 2 + (k + c - f[2]) ** 2)
                        if d < d1:
                            d2 = d1; d1 = d; who = a
                        elif d < d2:
                            d2 = d
            e[y, x] = d2 - d1; num[y, x] = who
    return e, num


class Paint:
    def __init__(self, sk, seed):
        self.s, self.seed = sk, seed * 1000

    def noise(self, size, octaves=4, rough=0.55, ridge=False, warp=None):
        self.seed += 1; z = np.broadcast_to(np.asarray(size, np.float64), (3,)).copy(); P = self.s.pos if warp is None else self.s.pos + warp; return _noise(P.astype(np.float64), self.s.on, z, octaves, rough, self.seed, ridge) * 1.6

    def warp(self, size, amount):
        return np.dstack([self.noise(size, 3) for _ in range(3)]) * amount

    def cells(self, size, warp=None):
        self.seed += 1; return _cells((self.s.pos if warp is None else self.s.pos + warp).astype(np.float64), self.s.on, size, self.seed)


# ---------------------------------------------------------------- the lines of a face. All MakeHuman faces are cut open the same way, so one drawing fits everybody.
# In a 2048 picture, counted from the top left: the face looks right, x runs from the scalp to the chin, y across; its middle is y = 1055.

MID = 1055
LINES = (                                      # (points as (x, half-distance from the middle), width px, depth mm, weight for a young face)
    *(((x, 0), (x - 3, 28), (x + 2, 62), (x + 7, 100 - i * 4)) + (2.6, 0.55) for i, x in enumerate((1590, 1607, 1625, 1642, 1658))),      # brow
    ((1664, 9), (1680, 8), (1704, 11), 2.6, 0.75), ((1672, 3), (1698, 4), 1.8, 0.35),                                                     # between the brows
    ((1712, 52), (1706, 66), (1708, 82), (1718, 95), 1.8, 0.60),                                                                             # fold of the lid
    ((1733, 46), (1741, 62), (1739, 82), (1729, 97), 1.8, 0.60), ((1742, 40), (1756, 62), (1754, 88), (1738, 106), 2.8, 0.60), ((1752, 44), (1770, 68), (1766, 96), 1.8, 0.30),       # bags
    *(((1722 + dx * 0.25, 99), (1722 + dx * 0.6, 118), (1722 + dx, 140 - abs(dx) * 0.25)) + (1.8, 0.55) for dx in (-34, -20, -7, 7, 21, 34)),                                       # crow's feet
    ((1794, 24), (1812, 34), (1838, 47), (1866, 55), (1890, 52), 3.6, 0.95), ((1802, 44), (1836, 62), (1872, 70), 2.2, 0.40),             # nose to mouth
    ((1866, 37), (1884, 41), (1908, 40), 2.6, 0.65), ((1888, 0), (1887, 14), (1893, 27), 2.6, 0.55),                                     # corners, chin
    *(((1826, y), (1842, y + (y % 3) - 1)) + (1.2, 0.30) for y in (3, 9, 15, 21, 27)), *(((1846 , y), (1874, y + 1)) + (1.1, 0.28) for y in (2, 6, 10, 14, 18, 22, 26)),               # lips
    ((1776, 112), (1812, 122), (1856, 108), (1890, 86), 3.0, 0.40), ((1770, 134), (1816, 146), (1866, 130), 2.4, 0.30), ((1790, 90), (1830, 96), (1862, 88), 2.0, 0.25),              # cheek
    *(((x, 0), (x - 4, 60), (x - 22, 120), (x - 46, 180)) + (3.2, 0.65) for x in (1978, 1996, 2015)))                                     # throat


@njit(parallel=True, fastmath=True, cache=True)
def _strokes(n, A, B, W, D, out, puff):
    for band in prange(16):
        lo, hi = band * n // 16, (band + 1) * n // 16
        for k in range(len(A)):
            ax, ay, bx, by = A[k, 0], A[k, 1], B[k, 0], B[k, 1]; r = W[k, 0] if W[k, 0] > W[k, 1] else W[k, 1]; q = r * 4.5 + 1; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy + 1e-9
            for y in range(max(lo, int(min(ay, by) - q)), min(hi - 1, int(max(ay, by) + q)) + 1):
                for x in range(max(0, int(min(ax, bx) - q)), min(n - 1, int(max(ax, bx) + q)) + 1):
                    t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / L)); w = W[k, 0] + (W[k, 1] - W[k, 0]) * t; d = math.hypot(x - ax - dx * t, y - ay - dy * t) / max(w, 0.35)
                    if d < 4.5:
                        z = D[k, 0] + (D[k, 1] - D[k, 0]) * t; g = z * math.exp(-abs(d) ** 1.4); u = z * math.exp(-((d - 2.0) / 0.9) ** 2) * 0.45; out[y, x] = max(out[y, x], g); puff[y, x] = max(puff[y, x], u)


def face_lines(n, r, age):
    """Every line on both sides, never the same twice, thinning out at its ends."""
    k = n / 2048; A, B, W, D = [], [], [], []
    for *pts, w, d in LINES:
        for side in (-1, 1):
            p = np.array(pts, float); p[:, 1] = MID + side * p[:, 1]; p += r.normal(0, 1.6, p.shape); s = np.linspace(0, 1, 24); t = np.linspace(0, 1, len(p)); deg = min(2, len(p) - 1); c = np.stack([np.polyval(np.polyfit(t, p[:, i], deg if len(p) < 4 else 3), s) for i in (0, 1)], 1); c += nd.gaussian_filter1d(r.normal(0, 1, c.shape), 2.5, axis=0) * 1.5
            e = np.minimum(1, np.minimum(s + (0.35 if pts[0][1] == 0 else 0.0), 1 - s) * 4) ** 0.7; q = d * age * r.uniform(0.6, 1.25) * e * (0.75 + 0.25 * np.sin(s * 9 + r.random() * 6)); ww = w * (0.45 + 0.55 * e)
            A.append(c[:-1]); B.append(c[1:]); W.append(np.stack([ww[:-1], ww[1:]], 1)); D.append(np.stack([q[:-1], q[1:]], 1))
    A, B, W, D = (np.concatenate(q) for q in (A, B, W, D)); out, puff = np.zeros((n, n)), np.zeros((n, n)); _strokes(n, A * k, B * k, W * k, D, out, puff); return out[::-1].astype(np.float32), puff[::-1].astype(np.float32)      # rows run upwards here


# ---------------------------------------------------------------- skin

LUM = np.array((0.30, 0.59, 0.11), np.float32)


def face_xy(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); k = 2048 / n; return x * k, (n - 1 - y) * k - MID


def skin(sk, base, seed, age=1.0, dead=0.0, clay=0.0, wet=0.0, tone=(1, 1, 1), hands=False, joints=(), livid=(0.36, 0.33, 0.33)):
    p = Paint(sk, seed); n = sk.n; r = np.random.default_rng(seed); h = np.zeros((n, n), np.float32); on = sk.on; X, Y = face_xy(n); head = (X > 1290) & (np.abs(Y) < 640) if not hands else np.zeros_like(on)
    w1 = p.warp(0.02, 0.0016)
    # the weave of the skin itself: diamonds a millimetre wide between fine furrows, and pores where three meet
    e, _ = p.cells(0.0016, w1); e2, num = p.cells(0.0034, w1); h += -0.00005 * np.clip(1 - e / 0.22, 0, 1) - 0.00009 * age * np.clip(1 - e2 / 0.16, 0, 1) + 0.00007 * p.noise(0.006, 3) + 0.00030 * p.noise(0.03, 3) * age
    nose = np.exp(-((X - 1775) / 55) ** 2 - (Y / 60) ** 2) if not hands else 0; pore = np.clip(1 - e2 / 0.10, 0, 1) * (num > 0.55); h -= 0.00016 * pore * (0.5 + 1.2 * nose)
    lines = np.zeros_like(h)
    if not hands:
        g, u = face_lines(n, r, age); g *= head; u *= head; h += (u * 0.6 - g) * 0.0017; lines = np.clip(g, 0, 1.2)
        fold = p.noise((0.030, 0.030, 0.0042), 3, warp=w1 * 2) ; cheek = np.exp(-((X - 1830) / 80) ** 2 - ((np.abs(Y) - 130) / 60) ** 2) + np.exp(-((X - 1985) / 60) ** 2 - (Y / 190) ** 2); h -= 0.00055 * age * cheek * np.clip(fold - 0.15, 0, 1.2); lines = np.maximum(lines, cheek * np.clip(fold - 0.5, 0, 1) * 0.5 * age)
    for a, d, w in joints:                       # skin gathers in rings round a finger's joints
        q = sk.pos - a; t = (q * d).sum(2); m = np.linalg.norm(q, axis=2) < w; k = np.exp(-(t / 0.0052) ** 2) * m; ring = np.cos(t / 0.0021 * math.pi + p.seed) * 0.5 + 0.5; back = np.clip(0.6 + 0.4 * p.noise(0.004, 2), 0, 1); h -= 0.00055 * k * ring ** 2 * back; lines = np.maximum(lines, k * ring ** 3 * 0.55 * back)
    # veins and sinews
    thread = lambda size, wide, bend: np.exp(-(p.noise(size, 1, warp=p.warp(size * 1.5, bend)) / wide) ** 2); vein = sk.blur(thread(0.055, 0.10, 0.006) * smooth(p.noise(0.07, 2), -0.3, 0.8), 0.0009); small = thread(0.018, 0.05, 0.003) * smooth(p.noise(0.03, 2), 0.0, 0.9); h += vein * (0.00050 if hands else 0.00035) * (1 + dead)
    # colour
    c = base * np.array(tone, np.float32); L = (c * LUM).sum(2, keepdims=True); c = c * (1 + 0.10 * p.noise(0.018, 4)[..., None]); red = np.array((1.20, 0.84, 0.80)); c = c * (1 + (red - 1) * (np.clip(p.noise(0.022, 3), 0, 1) * 0.5 + 0.7 * nose + (0.6 * np.clip(lines, 0, 1) if hands else 0))[..., None] if not np.isscalar(nose) else 1 + (red - 1) * (np.clip(p.noise(0.022, 3), 0, 1) * 0.45 + 0.5 * np.clip(lines, 0, 1))[..., None])
    spot = smooth(p.noise(0.0075, 2, warp=w1), 1.05, 1.35) * smooth(p.noise(0.04, 2), -0.2, 0.8); c = mix(c, c * np.array((0.52, 0.40, 0.34)), spot * 0.65 * min(1, age))
    if dead:
        gone = L * np.array(livid, np.float32) / (np.array(livid, np.float32) * LUM).sum(); c = mix(c, gone * (0.78 + 0.12 * p.noise(0.05, 3)[..., None]), dead); blot = smooth(p.noise(0.045, 5, 0.6, warp=p.warp(0.03, 0.01)), 0.15, 1.0); c = mix(c, c * np.array((0.50, 0.38, 0.44)), blot * 0.8 * dead); c = mix(c, c * np.array((0.80, 0.86, 0.62)), smooth(p.noise(0.06, 4), 0.3, 1.2) * 0.6 * dead)
        c = mix(c, c * np.array((0.42, 0.36, 0.47)), np.maximum(vein * 0.75, small * 0.65) * dead); sunk = np.exp(-((X - 1728) / 34) ** 2 - ((np.abs(Y) - 70) / 40) ** 2) if not hands else 0; c = mix(c, c * np.array((0.30, 0.22, 0.25)), sunk * 0.85 * dead)
        split = smooth(p.noise(0.05, 2), 0.35, 1.0) * dead; e3, _ = p.cells(0.0085, p.warp(0.006, 0.0018)); k = np.clip(1 - e3 / 0.075, 0, 1) * split; h -= k * 0.00045; c = mix(c, (0.045, 0.018, 0.016), k * 0.75)
    else:
        c = mix(c, c * np.array((0.80, 0.86, 0.92)), vein * 0.40)
    c = mix(c, c * np.array((0.50, 0.38, 0.33)), np.clip(lines * 1.3, 0, 1) * 0.70); c = mix(c, c * 0.72, pore * 0.5); gloss = 0.33 + 0.07 * p.noise(0.01, 2) - 0.10 * age - 0.06 * dead + 0.10 * nose + wet * 0.35
    if clay:                                     # grave dust: caked where it could settle, split into plates as it dried, flaking at its rim
        low = sk.blur(h, 0.004) - sk.blur(h, 0.0012); f = p.noise(0.055, 4, 0.55) + 0.35 * p.noise(0.010, 3) + np.clip(low / 0.00025, -0.3, 0.8) * 0.7 + 0.25 * np.clip(sk.nor[..., 2], -0.5, 1); t = 1.25 - clay * 1.7; m = smooth(f, t, t + 0.10); film = smooth(f, t - 0.9, t) * 0.45; e4, id4 = p.cells(0.0062, p.warp(0.005, 0.0016)); e5, _ = p.cells(0.0024, w1); thick = smooth(f, t + 0.05, t + 0.8); wd = 0.05 + 0.09 * thick
        k = np.clip(1 - e4 / wd, 0, 1) ** 0.6 * m; k2 = np.clip(1 - e5 / 0.08, 0, 1) * m * (1 - thick) * 0.6; h = h * (1 - 0.75 * m) + m * (0.00035 + 0.0007 * thick + (id4 - 0.5) * 0.00025 + 0.00006 * p.noise(0.002, 2)) + m * thick * 0.0003 * np.exp(-e4 / 0.16) - k * (0.0004 + 0.0008 * thick) - k2 * 0.0002
        mud = mix(np.full((n, n, 3), (0.215, 0.158, 0.108), np.float32), (0.40, 0.318, 0.235), np.clip(0.5 + 0.28 * p.noise(0.02, 4) + (id4 - 0.5) * 0.35, 0, 1)); c = mix(c, mud, np.maximum(film, m)); c = mix(c, (0.050, 0.033, 0.024), np.maximum(k * 0.9, k2)); gloss = gloss * (1 - 0.9 * np.maximum(m, film)) + 0.03
    return h, c, gloss


# ---------------------------------------------------------------- cloth

def cloth(sk, base, nr, seed, crease=1.0, dust=(0.34, 0.25, 0.165), dusty=0.5, wool=0.0, elbows=()):
    """What a fabric keeps of its wearer: sharp little creases where it is crushed, long soft ones where it hangs, dust and sweat along them."""
    p = Paint(sk, seed); w = p.warp(0.16, 0.020); long = p.noise((0.050, 0.050, 0.60), 2, 0.5, False, w); fine = p.noise((0.017, 0.017, 0.16), 2, 0.5, False, w); crush = smooth(p.noise(0.20, 2), 0.5, 1.2)
    # a crease is a short straight line pressed in, not a wave: thin zero lines of a stretched noise, only where the cloth was sat on or gripped
    line = np.exp(-(p.noise((0.045, 0.045, 0.11), 1, 0.5, False, p.warp(0.08, 0.02)) / 0.055) ** 2) * smooth(p.noise(0.05, 2), 0.1, 0.9); h = crease * (0.0020 * long + 0.00045 * fine - 0.00040 * line * crush + 0.00016 * p.noise(0.008, 3))
    for a, b, wd in elbows:                      # rings of folds where a sleeve bends
        d = b - a; l = np.linalg.norm(d); d = d / l; q = sk.pos - b; t = (q * d).sum(2); m = np.exp(-(t / 0.075) ** 2) * (np.linalg.norm(q - t[..., None] * d, axis=2) < wd); h += crease * m * 0.0028 * np.sin(t / 0.021 * math.pi + 1.8 * p.noise(0.05, 2)) * np.clip(0.55 + 0.6 * p.noise(0.045, 2), 0, 1.2)
    h = h.astype(np.float32); c = base.copy()
    if wool:
        curl = p.noise(0.0055, 3, 0.6, True); h += wool * (0.0011 * curl + 0.0006 * p.noise(0.018, 2)); c *= (1 + 0.22 * wool * np.clip(curl, -1.2, 1))[..., None]
    lo = np.clip((sk.blur(h, 0.010) - h) / 0.0016, -1, 1); lum = float(np.median((base * LUM).sum(2)[sk.on])) if sk.on.any() else 0.3; c = c * (1 - 0.30 * np.clip(lo, 0, 1) + 0.13 * np.clip(-lo, 0, 1) * (1 if lum > 0.1 else 2.5))[..., None]
    z = sk.pos[..., 2]; zz = z[sk.on]; foot = 1 - smooth(z + 0.10 * p.noise(0.10, 4), zz.min(), zz.min() + 0.38 * np.ptp(zz)) if zz.size else 0; lie = smooth(p.noise(0.13, 5, 0.6), 0.1, 1.5); d = np.clip((0.75 * foot + 0.40 * lie) * dusty * (0.65 + 0.55 * np.clip(lo, -0.6, 1)) * (0.85 + 0.25 * p.noise(0.006, 2)), 0, 0.85); c = mix(c, np.array(dust) * (1 if lum > 0.12 else 0.55), d)
    ring = p.noise(0.26, 3, 0.45); edge = np.exp(-((ring - 1.0) / 0.03) ** 2) * 0.22 + smooth(ring, 1.0, 1.3) * 0.12; c = mix(c, c * np.array((0.62, 0.52, 0.40)), edge * (0.4 + dusty)); return h, c, 0.05 + 0.03 * np.clip(-lo, 0, 1)


# ---------------------------------------------------------------- one character

LOOK = {"Radeed": dict(age=1.25, dead=0.92, clay=0.42, livid=(0.37, 0.33, 0.30)), "RadeedKneel": dict(age=1.25, dead=0.92, clay=0.42, livid=(0.37, 0.33, 0.30)), "Munadi": dict(age=1.35, dead=0.90, clay=0.30, livid=(0.36, 0.31, 0.27)),
        "Siluwa": dict(age=0.85, dead=0.95, clay=0.04, wet=0.35, livid=(0.31, 0.33, 0.35)), "Jarallah": dict(age=1.15, tone=(0.86, 0.80, 0.76)), "NayefArms": dict(age=0.45, hands=True, tone=(0.80, 0.80, 0.77))}
CLOTH = {"Thobe": dict(crease=0.9, dusty=0.45), "Dress": dict(crease=0.9, dusty=0.35), "Farwa": dict(crease=0.7, dusty=0.45, wool=0.55), "Bisht": dict(crease=0.8, dusty=0.4, wool=0.15), "Abaya": dict(crease=0.8, dusty=0.25), "Shemagh": dict(crease=0.45, dusty=0.30), "Sleeve": dict(crease=0.55, dusty=0.10)}


def details(out):
    """Pores and yarn, finer than any picture of a whole person can be."""
    F = Q.Field(0.03, 512, 3); e, num = F.cells(0.0011); e2, _ = F.cells(0.00042); h = -np.clip(1 - e / 0.00016, 0, 1) * 0.00005 - np.clip(1 - e2 / 0.00006, 0, 1) * 0.000014 + F.noise(0.004, 2.2) * 0.000022; m = Q.finish(F, h.astype(np.float32), np.full((512, 512, 3), 0.5, np.float32), 0.1); t = np.clip(0.5 + (h - F.blur(h, 0.0008)) / 0.00005 * 0.10, 0, 1)
    c = Q.cloth((0.30,) * 3, (0.62,) * 3, 0.028, 512, 5, 0.0007, wrinkle=0.0, hairy=0.12, stain=0.0); y = (c["colour"] ** 2.2).mean(2)
    for f, nr, tone, d in (("Pores", m["normal"], t, m["packed"][..., 1]), ("Yarn", c["normal"], np.clip(0.5 + (y - y.mean()) * 0.8, 0, 1), c["packed"][..., 1])):
        Image.fromarray((np.clip(np.dstack([nr[..., 0], nr[..., 1], tone + 0.5 - tone.mean(), d]), 0, 1)[::-1] * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, f + "_Grit.png"))


def occlude(ob, others, n, reach):
    """What the parts of a body keep from one another: the shade under a headcloth, between fingers, inside a fold."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.world = sc.world or bpy.data.worlds.new("W"); sc.world.light_settings.distance = reach; m = bpy.data.materials.new("AO"); m.use_nodes = True; im = bpy.data.images.new("AO", n, n, float_buffer=True); im.colorspace_settings.name = "Non-Color"; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t; ob.data.materials.clear(); ob.data.materials.append(m)
    for o in bpy.data.objects:
        o.hide_render = not (o is ob or o in others); o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob; ob.data.uv_layers.active_index = 0; sc.render.bake.margin = 4; bpy.ops.object.bake(type="AO"); a = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(a); return nd.gaussian_filter(a.reshape(n, n, 4)[..., 0], 0.8)


def run(name, folder, src=None):
    tex = os.path.join(folder, "Textures"); src = src or tex; pre = "Nayef" if name.startswith("Nayef") else name; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=os.path.join(folder, name + ".fbx")); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; arm.data.pose_position = "REST"; bpy.context.view_layer.update(); MW = np.array(arm.matrix_world)
    bone = lambda b: MW[:3, :3] @ np.array(arm.data.bones[b].head_local) + MW[:3, 3]; ms = {o.name.split(".")[0].split("_")[-1]: o for o in bpy.data.objects if o.type == "MESH"}
    load = lambda f: np.asarray(Image.open(f).convert("RGB"), np.float32)[::-1] / 255
    for k, o in ms.items():
        if k not in CLOTH and k not in ("Body", "Hands"):
            continue
        tag = f"{pre}_{k}"; a = load(f"{src}/{tag}_A.jpg") ** 2.2; nr = load(f"{src}/{tag}_N.jpg") * 2 - 1; n = 2048 if k != "Sleeve" else 1024
        if a.shape[0] != n:
            z = n / a.shape[0]; a, nr = nd.zoom(a, (z, z, 1), order=1), nd.zoom(nr, (z, z, 1), order=1)
        sk = Skin(o, n)
        if k in ("Body", "Hands"):
            J = []
            for s in "LR":
                for f in range(1, 6):
                    for i in (1, 2, 3):
                        b = arm.data.bones.get(f"finger{f}-{i}.{s}")
                        if b is not None and not (f == 1 and i == 1):
                            t = MW[:3, :3] @ np.array(b.tail_local - b.head_local); J.append((bone(b.name), t / np.linalg.norm(t), 0.016 if i > 1 else 0.011))
            if k == "Body":
                skinned = load(os.path.join(os.environ["MHDATA"], "web/textures", "skin_old_caucasian_female_bare.jpg" if name == "Siluwa" else "skin_old_caucasian_male_bare.jpg")) ** 2.2 if name != "Jarallah" else a
                if skinned.shape[0] != n:
                    skinned = np.maximum(nd.zoom(skinned, (n / skinned.shape[0],) * 2 + (1,), order=1), 0)
                a = skinned
            h, c, g = skin(sk, a, 7, joints=J, **LOOK[name]); keep = 0.0
        else:
            E = [(bone(f"upperarm01.{s}"), bone(f"lowerarm01.{s}"), 0.16) for s in "LR"] if "upperarm01.L" in arm.data.bones and k in ("Thobe", "Farwa", "Dress") else []; h, c, g = cloth(sk, a, nr, 11, elbows=E, **CLOTH[k]); keep = 1.0
        m = sk.normal(h); m = np.dstack([m[..., :2] / m[..., 2:] + keep * nr[..., :2] / np.maximum(nr[..., 2:], 0.3), np.ones((n, n))]); m /= np.linalg.norm(m, axis=2, keepdims=True)
        ao = sum(np.clip((sk.blur(h, q) - h) / q, 0, 1) * 0.6 for q in (0.0012, 0.004, 0.012)); ao = np.exp(-ao * 1.8) * np.clip(0.12 + 0.88 * occlude(o, [q for q in ms.values()], n // 2, 0.10 if k != "Hands" else 0.03).repeat(2, 0).repeat(2, 1) * 1.15, 0, 1); c = np.clip(c * (0.62 + 0.38 * ao[..., None]), 0.0015, 0.9); lo, hi = np.percentile(h[sk.on], (0.5, 99.5))
        pk = np.dstack([np.zeros((n, n)), np.clip((h - lo) / (hi - lo), 0, 1), ao, np.clip(g, 0, 1) * (0.4 + 0.6 * ao)]); Q.save(dict(colour=sk.fill(c ** (1 / 2.2)), normal=sk.fill(m * 0.5 + 0.5), packed=sk.fill(pk)), tex, tag); print(tag, "texel", round(sk.px * 1000, 2), "mm, covers", round(float(sk.on.mean()), 2), flush=True)


if __name__ == "__main__":
    details(sys.argv[2]) if sys.argv[1] == "details" else run(*sys.argv[1:4])
