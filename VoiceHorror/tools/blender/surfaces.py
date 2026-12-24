"""Surfaces built the way the real ones came to be, instead of from layered noise.

A wall here is a height field that things happened to: plaster was smeared on by hand, chopped straw and grit were in the mix,
it dried and split, rain ran down it, and it lost pieces. Colour, normal, occlusion and gloss are all read off that same field,
so a crack is dark because it is deep and a pebble has a lit side and a dirty foot.

Everything wraps at the edges. Lengths are metres; v (rows) runs upwards. build(name) gives colour (sRGB), normal, and the packed
map that Surface.shader reads: R metal, G height, B occlusion, A smoothness.

    python surfaces.py <Material>... <folder>          lit previews
    python surfaces.py write <Material>... <folder>    the maps themselves, as Common_<Material>"""
import math, sys
import numpy as np
from numba import njit, prange
from scipy import ndimage as nd

W = "wrap"


class Field:
    """One square of ground: n pixels, `side` metres across."""

    def __init__(self, side, n=2048, seed=1):
        self.side, self.n, self.px = side, n, side / n
        self.r = np.random.default_rng(seed)
        self.y, self.x = np.meshgrid(np.arange(n) * self.px, np.arange(n) * self.px, indexing="ij")

    def noise(self, size, falloff=2.0, stretch=(1, 1), octaves=9):
        """Cloudy noise whose largest feature is `size` metres. falloff 1 is gritty, 3 is smooth. 0 on average, 1 deviation."""
        f = np.fft.fftfreq(self.n, self.px).astype(np.float32); fx = np.fft.rfftfreq(self.n, self.px).astype(np.float32)
        q = np.hypot(f[:, None] * stretch[1], fx[None] * stretch[0]); a = np.where(q > 1e-9, np.maximum(q, 1 / size) ** (-falloff * 0.5 - 0.5), 0) * np.where(q < 1 / size, (q * size) ** 2, 1)
        s = np.fft.rfft2(self.r.standard_normal((self.n, self.n)).astype(np.float32)) * a
        o = np.fft.irfft2(s, s=(self.n, self.n)).astype(np.float32); return o / o.std()

    def blur(self, a, metres):
        return nd.gaussian_filter(a, metres / self.px, mode=W) if metres > self.px * 0.3 else a

    def warp(self, a, dx, dy):
        i = np.arange(self.n); return nd.map_coordinates(a, (i[:, None] + dy / self.px, i[None] + dx / self.px), order=1, mode="grid-wrap").astype(np.float32)

    def scatter(self, count, lo, hi, power=2.6, where=None):
        """Things of many sizes: few large, very many small. Returns x, y, radius (metres), a random number each."""
        r = self.r; u = r.random(count); e = 1 - power; s = (lo ** e + u * (hi ** e - lo ** e)) ** (1 / e); x, y = r.random(count) * self.side, r.random(count) * self.side
        if where is not None:
            k = where[(y / self.px).astype(int) % self.n, (x / self.px).astype(int) % self.n] > r.random(count); x, y, s = x[k], y[k], s[k]
        o = np.argsort(s)[::-1]; return x[o], y[o], s[o], r.random(len(s)), r.random(len(s))

    def cells(self, size, jitter=1.0):
        """Voronoi: distance to the nearest edge (metres) and a number for each cell."""
        g = max(2, round(self.side / size)); r = self.r; c = self.side / g; i, j = np.meshgrid(np.arange(g), np.arange(g), indexing="ij")
        py, px = (i + 0.5 + (r.random((g, g)) - 0.5) * jitter) * c, (j + 0.5 + (r.random((g, g)) - 0.5) * jitter) * c; return _cells(self.n, self.px, g, c, py, px, r.random((g, g)))


@njit(parallel=True, fastmath=True, cache=True)
def _cells(n, d, g, c, py, px, idn):
    edge = np.empty((n, n), np.float32); num = np.empty((n, n), np.float32); L = g * c
    for a in prange(n):
        for b in range(n):
            y, x = a * d, b * d; i0, j0 = int(y / c), int(x / c); best = 1e9; bx = by = 0.0; bi = 0.0
            for i in range(i0 - 2, i0 + 3):
                for j in range(j0 - 2, j0 + 3):
                    qy = py[i % g, j % g] + math.floor(i / g) * L - y; qx = px[i % g, j % g] + math.floor(j / g) * L - x; e = qx * qx + qy * qy
                    if e < best:
                        best = e; bx, by = qx, qy; bi = idn[i % g, j % g]
            m = 1e9
            for i in range(i0 - 2, i0 + 3):
                for j in range(j0 - 2, j0 + 3):
                    qy = py[i % g, j % g] + math.floor(i / g) * L - y; qx = px[i % g, j % g] + math.floor(j / g) * L - x; ex, ey = qx - bx, qy - by; l = math.sqrt(ex * ex + ey * ey)
                    if l > 1e-7:
                        m = min(m, ((bx + qx) * ex + (by + qy) * ey) * 0.5 / l)
            edge[a, b] = m; num[a, b] = bi
    return edge, num


@njit(fastmath=True, cache=True)
def _stones(h, who, d, x, y, s, u, v, bury, flat, seed):
    """Lumps with a hard, faceted outline, partly sunk. The highest thing at a pixel wins it."""
    n = h.shape[0]; np.random.seed(seed)
    for k in range(len(x)):
        r = s[k]; w = int(r * 1.35 / d) + 1; cx, cy = x[k] / d, y[k] / d; ix, iy = int(cx), int(cy); base = h[iy % n, ix % n]
        a0 = u[k] * 6.2832; el = 0.62 + 0.38 * v[k]; ca, sa = math.cos(a0), math.sin(a0); m = 7
        fa = np.random.random(m) * 0.5; fr = 0.72 + 0.3 * np.random.random(m); tx, ty = (np.random.random() - 0.5) * 0.5, (np.random.random() - 0.5) * 0.5
        for a in range(iy - w, iy + w + 1):
            for b in range(ix - w, ix + w + 1):
                px, py = (b - cx) * d / r, (a - cy) * d / r; qx, qy = ca * px + sa * py, (-sa * px + ca * py) / el; q = qx * qx + qy * qy
                if q > 1.7:
                    continue
                e = math.sqrt(q)
                for f in range(m):
                    t = (f + fa[f]) * 6.2832 / m; e = max(e, (qx * math.cos(t) + qy * math.sin(t)) / fr[f])
                if e >= 1.0:
                    continue
                z = base + r * (math.sqrt(1 - e * e) * flat * (1 + tx * qx + ty * qy) - bury)
                i, j = a % n, b % n
                if z > h[i, j]:
                    h[i, j] = z; who[i, j] = k


@njit(fastmath=True, cache=True)
def _fibres(h, cov, tone, d, x, y, ln, wd, ang, bend, lift, t):
    """Chopped straw, thread, hair: thin bent strokes lying on the surface."""
    n = h.shape[0]
    for k in range(len(x)):
        steps = int(ln[k] / d * 1.3) + 2; px, py, a = x[k], y[k], ang[k]; w = wd[k]; q = int(w / d) + 1; base = h[int(y[k] / d) % n, int(x[k] / d) % n]
        for s in range(steps):
            f = s / steps; px += math.cos(a) * ln[k] / steps; py += math.sin(a) * ln[k] / steps; a += bend[k] / steps; cx, cy = px / d, py / d; ix, iy = int(math.floor(cx)), int(math.floor(cy)); up = lift[k] * math.sin(3.14159 * f)
            for i in range(iy - q, iy + q + 1):
                for j in range(ix - q, ix + q + 1):
                    e = math.hypot(j - cx, i - cy) * d / w
                    if e < 1:
                        z = max(h[i % n, j % n], base) + 0.0; c = 1 - e * e; g = base + up + w * math.sqrt(c) * 0.9
                        if g > h[i % n, j % n]:
                            h[i % n, j % n] = g; cov[i % n, j % n] = max(cov[i % n, j % n], min(1.0, c * 2.5)); tone[i % n, j % n] = t[k]


@njit(fastmath=True, cache=True)
def _rain(h, d, drops, cut, x, drift, seed):
    """Water coming down a wall: each drop follows the lowest way, takes a little with it and leaves it lower down."""
    n = h.shape[0]; np.random.seed(seed); wet = np.zeros_like(h)
    for k in range(drops):
        cx = int(x[k]); cy = np.random.randint(n); load = 0.0; life = np.random.randint(n // 6, n)
        for s in range(life):
            i, j = cy % n, cx % n; lo = h[(cy - 1) % n, j]; m = 0
            for q in (-1, 1):
                v = h[(cy - 1) % n, (cx + q) % n] + d * drift * (0.4 + np.random.random())
                if v < lo:
                    lo = v; m = q
            take = cut * (1 - load); h[i, j] -= take; h[i, (j - 1) % n] -= take * 0.4; h[i, (j + 1) % n] -= take * 0.4; wet[i, j] += 1; load = min(1.0, load + 0.004); cx += m; cy -= 1
    return wet


@njit(fastmath=True, cache=True)
def _sweeps(o, d, x, y, s, u, v):
    """The palm goes round in an arc and leaves shallow, uneven finger tracks."""
    n = o.shape[0]
    for k in range(len(x)):
        R = s[k] * 1.7; t = u[k] * 6.2832; cx, cy = R * math.cos(t), R * math.sin(t); w = int((s[k] * 1.15 + 0.07) / d); ix, iy = int(x[k] / d), int(y[k] / d); lam = 0.017 + 0.010 * v[k]; amp = 0.0007 * (0.3 + u[k])
        for a in range(iy - w, iy + w + 1):
            for b in range(ix - w, ix + w + 1):
                dx, dy = b * d - x[k] - cx, a * d - y[k] - cy; q = math.sqrt(dx * dx + dy * dy) - R; e = 0.055 - abs(q)
                if e <= 0:
                    continue
                al = math.atan2(dy, dx) - t - 3.14159265; al = (al + 9.42477796) % 6.2831853 - 3.14159265; f = 0.62 - abs(al)
                if f <= 0:
                    continue
                e = min(1.0, e / 0.02); f = min(1.0, f / 0.30); m = e * e * (3 - 2 * e) * f * f * (3 - 2 * f); i, j = a % n, b % n
                o[i, j] = o[i, j] * (1 - m) + m * (amp * math.cos(q * 6.2832 / lam + v[k] * 6) - 0.0012 + 0.030 * abs(q))


@njit(fastmath=True, cache=True)
def _drip(src, keep):
    """What is washed out of a spot and dries on its way down (rows run upwards)."""
    n = src.shape[0]; o = np.zeros_like(src); acc = np.zeros(n, src.dtype)
    for k in range(2 * n - 1, -1, -1):
        i = k % n
        for j in range(n):
            acc[j] = max(acc[j] * keep[j], src[i, j]); o[i, j] = acc[j]
    return o


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.clip(t, 0, 1); t = t[..., None] if t.ndim == 2 else t; return a * (1 - t) + np.asarray(b, np.float32) * t


def tint(c, t):
    return c * (1 + t[..., None])


def paint(f, *stops):
    """Colour along a value: stops of (value, rgb)."""
    p = [s[0] for s in stops]; return np.dstack([np.interp(f, p, [s[1][i] for s in stops]) for i in range(3)]).astype(np.float32)


def occlusion(F, h, reach=(0.004, 0.012, 0.04, 0.12)):
    """How much of the sky a point misses because its surroundings stand higher, at several distances."""
    o = np.zeros_like(h)
    for r in reach:
        o += np.clip((F.blur(h, r) - h) / r, 0, 1.2) * 0.55
    return np.exp(-o * 1.6).astype(np.float32)


def finish(F, h, c, gloss, metal=None, depth=None, dirt=0.35):
    """The four maps of one field. dirt: how far the hollows are darkened in the colour itself."""
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * F.px); dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * F.px); l = np.sqrt(dx * dx + dy * dy + 1); n = np.dstack([-dx / l, -dy / l, 1 / l]) * 0.5 + 0.5
    ao = occlusion(F, h); c = c * (1 - dirt * (1 - ao[..., None])); lo, hi = np.percentile(h, (0.3, 99.7)); H = np.clip((h - lo) / max(hi - lo, 1e-6), 0, 1)
    c = np.clip(c, 0.0015, 0.95); srgb = np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    g = np.broadcast_to(np.asarray(gloss, np.float32), h.shape) * (0.35 + 0.65 * ao)
    return dict(colour=srgb.astype(np.float32), normal=n.astype(np.float32), packed=np.dstack([np.zeros_like(h) if metal is None else metal, H, ao, g]).astype(np.float32), depth=float(hi - lo))


def stones(F, h, count, lo, hi, bury=0.35, flat=0.8, power=2.6, where=None):
    x, y, s, u, v = F.scatter(count, lo, hi, power, where); h = h.astype(np.float32).copy(); who = np.full(h.shape, -1, np.int32); _stones(h, who, F.px, x, y, s, u, v, bury, flat, int(F.r.integers(1 << 30))); return h, who, s


def straw(F, h, count, length, width, where=None, lift=0.0006, flow=None, curl=0.9):
    x, y, s, u, v = F.scatter(count, length[0], length[1], 2.0, where); k = len(x); r = F.r; h = h.astype(np.float32).copy(); cov, tone = np.zeros_like(h), np.zeros_like(h)
    a = u * 6.2832 if flow is None else flow + r.normal(0, 0.5, k); _fibres(h, cov, tone, F.px, x, y, s, r.uniform(*width, k), a, r.normal(0, curl, k), r.exponential(lift, k), v); return h, cov, tone


# ---------------------------------------------------------------- mud

def cracks(F, h, size, width, depth, where, curl=0.002):
    """Drying splits: a line that wanders, open in some places and closed in others, with the rims lifted a little."""
    w = [F.noise(size * 0.5, 2.6) * size * 0.045 + F.noise(size * 0.08, 2.6) * size * 0.007 for _ in (0, 1)]; e, num = F.cells(size); e, num = F.warp(e, *w), F.warp(num, *w)
    c = np.clip(1 - e / (width * where + 1e-5), 0, 1) ** 0.5; return h + curl * np.exp(-e / (size * 0.05)) * where - depth * c * where, c * where, num


def adobe(side, n=2048, seed=3, a=(0.265, 0.172, 0.103), b=(0.42, 0.302, 0.192), old=0.5, wall=False):
    """Mud plaster laid on by hand, with tibn (chopped straw) and grit in it, dried, split and rained on.
    wall: v = 0 is the ground and v = 1 the parapet: damp and salt at the foot, rain from the top."""
    F = Field(side, n, seed); r = F.r; k = (side / 4.5) ** 2; up = F.y / side
    h = F.noise(1.6, 3.2) * 0.009 + F.noise(0.35, 2.8) * 0.0030; sw = np.zeros_like(h); _sweeps(sw, F.px, *F.scatter(int(260 * k), 0.14, 0.34, 1.5)); h += sw * (0.25 + 0.75 * smooth(F.noise(0.5, 2.4), -0.6, 1.0))
    if wall:                                                          # built in courses a forearm high, each its own batch
        q = up * round(side / 0.5) + F.noise(1.2, 2.8) * 0.10; c = q - np.floor(q); rows = F.r.random(round(side / 0.5) + 2)[np.floor(q).astype(int) % round(side / 0.5)]; seam = np.exp(-np.minimum(c, 1 - c) / 0.035) * smooth(F.noise(0.9), -0.4, 0.8); h -= seam * 0.0045
    else:
        rows = np.full_like(h, 0.5); seam = np.zeros_like(h)
    h += F.noise(0.03, 1.7) * 0.00055; h, who, _ = stones(F, h, int(6500 * k), 0.0025, 0.014, 0.60, 0.8, 3.0); grit = who >= 0
    h, cov, tone = straw(F, h, int(17000 * k), (0.012, 0.060), (0.0009, 0.0021)); _, ct, _ = straw(F, h, int(6000 * k), (0.012, 0.050), (0.0009, 0.0019)); h = np.where((ct > 0) & (cov == 0) & (F.noise(0.4) > 0.2), h - 0.0011, h)
    h, c1, _ = cracks(F, h, 0.46, 0.0050, 0.011, smooth(F.noise(0.9, 2.6), -0.3, 1.1)); h, c2, num = cracks(F, h, 0.15, 0.0024, 0.0045, smooth(F.noise(0.6, 2.4), 0.3, 1.4), 0.001)
    top = smooth(up, 0.35, 0.95) if wall else 0.6; src = np.exp(1.1 * nd.gaussian_filter1d(r.standard_normal(n), 14, mode="wrap") * 5); wet = _rain(F.blur(h, 0.002).astype(np.float32).copy(), F.px, int(1400 * old * n / 1024), 0.00016, r.choice(n, 9000, p=src / src.sum()).astype(np.float64), 0.5, int(r.integers(1 << 30)))
    run = F.blur(np.minimum(wet, 14.0), 0.005); run = run / (run.max() + 1e-6) * top; h -= 0.0040 * run
    foot = 1 - smooth(up + F.noise(0.9, 2.4) * 0.030, 0.06, 0.20) if wall else np.zeros_like(h)
    lose = smooth(F.noise(0.7, 2.7) + 0.10 * F.noise(0.06, 2.2) + foot * 0.9, 2.50 - old * 0.35, 2.56 - old * 0.35); rub = F.noise(0.05, 1.9) * 0.0016 - 0.0085; h = h * (1 - lose) + (F.blur(h, 0.03) + rub) * lose; cov = cov * (1 - lose)
    batch = np.clip(0.5 + 0.18 * F.noise(1.4, 2.6) + 0.10 * F.noise(0.12, 2.0) + 0.05 * F.noise(0.012, 1.0) + (num - 0.5) * 0.10 + (rows - 0.5) * 0.35, 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, batch); c *= (1 - 0.35 * seam)[..., None]
    sc = paint(np.where(grit, (who * 0.61803) % 1, 0), (0, (0.17, 0.12, 0.085)), (0.4, (0.36, 0.29, 0.22)), (0.75, (0.50, 0.43, 0.34)), (1, (0.24, 0.14, 0.09))); c = np.where(grit[..., None], c * 0.35 + sc * 0.65, c)
    c = mix(c, paint(tone, (0, (0.36, 0.245, 0.12)), (0.6, (0.58, 0.44, 0.25)), (1, (0.70, 0.58, 0.37))), cov * 0.8); c = mix(c, c * np.array((0.66, 0.62, 0.58)), np.clip(run * 1.3, 0, 1))
    c = mix(c, np.array(a, np.float32) * (0.80 + 0.12 * F.noise(0.06, 1.8)[..., None]) * np.array((1.0, 0.94, 0.88)), lose); c = mix(c, c * np.array((0.50, 0.46, 0.44)), foot * 0.75)
    salt = smooth(F.noise(0.10, 1.9), 0.2, 1.6) * np.exp(-((up + F.noise(0.9, 2.4) * 0.030 - 0.17) / 0.035) ** 2) if wall else 0; c = mix(c, (0.50, 0.44, 0.36), salt * 0.7); c = mix(c, (0.030, 0.019, 0.012), np.maximum(c1, c2 * 0.85))
    return finish(F, h, c, 0.05 + 0.05 * cov + 0.10 * foot, dirt=0.55)


# ---------------------------------------------------------------- ground

@njit(fastmath=True, cache=True)
def _prints(h, d, x, y, a, deep):
    """Feet: ball and heel pressed in, sand pushed up round them."""
    n = h.shape[0]
    for k in range(len(x)):
        ca, sa = math.cos(a[k]), math.sin(a[k]); w = int(0.24 / d)
        for i in range(-w, w + 1):
            for j in range(-w, w + 1):
                u, v = (j * ca + i * sa) * d, (-j * sa + i * ca) * d; e = min(math.hypot((u - 0.055) / 0.085, (v - 0.004) / 0.050), math.hypot((u + 0.085) / 0.048, v / 0.036)); e = min(e, math.hypot(u / 0.11, (v + 0.012) / 0.030) + 0.12)
                p = -1 / (1 + math.exp((e - 1) * 14)) + 0.30 * math.exp(-((e - 1.28) / 0.22) ** 2); q = (int(y[k] / d) + i) % n, (int(x[k] / d) + j) % n; t = 1 / (1 + math.exp((e - 1.1) * 10)); h[q] = h[q] * (1 - 0.7 * t) + deep[k] * p


def drift(side=5.0, n=2048, seed=21, trodden=0.5, a=(0.33, 0.205, 0.118), b=(0.52, 0.345, 0.205), pebbles=1.0, prints=16, litter=0.0):
    """Blown sand: skewed ripples that fork, coarse dark grains gathered on their crests, trodden flat here and there, stones lying in it."""
    F = Field(side, n, seed); r = F.r; w = F.noise(1.1, 3.0) * 0.045 + F.noise(0.28, 2.8) * 0.010; m = round(side / 0.085); ph = (F.y + w + 0.25 * F.x * 0) * m / side + F.noise(0.5, 2.6) * 0.10; f = ph - np.floor(ph); rip = np.where(f < 0.68, f / 0.68, (1 - f) / 0.32); rip = F.blur((rip * rip * (3 - 2 * rip)).astype(np.float32), 0.004)
    on = smooth(F.noise(1.3, 2.6) - trodden * 1.6 + 0.8, -0.5, 0.9); h = F.noise(1.5, 3.2) * 0.010 + F.noise(0.3, 2.8) * 0.0030 + rip * 0.0075 * on + (1 - on) * F.noise(0.05, 2.2) * 0.0013
    if prints:
        x, y = r.random(prints) * side, r.random(prints) * side; h = h.astype(np.float32); _prints(h, F.px, x, y, r.random(prints) * 6.2832, r.uniform(0.008, 0.016, prints))
    h += F.noise(0.008, 1.0) * 0.00030; h, who, sz = stones(F, h, int(5200 * pebbles), 0.0022, 0.021, 0.42, 0.75, 2.9, smooth(F.noise(0.8, 2.2), -0.8, 1.3)); st = who >= 0; cov = tone = np.zeros_like(h)
    if litter:
        h, cov, tone = straw(F, h, int(1500 * litter), (0.02, 0.11), (0.0010, 0.0024), lift=0.002)
    t = np.clip(0.55 + 0.16 * F.noise(1.2, 2.6) + 0.09 * F.noise(0.02, 1.2) + 0.05 * F.noise(0.004, 0.4), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); coarse = smooth(rip * on, 0.55, 1.0) * (0.55 + 0.45 * np.clip(F.noise(0.005, 0.6), -1, 1)); c = mix(c, np.array(a) * 0.72, coarse * 0.45)
    speck = F.r.random((n, n)); c = np.where((speck > 0.985)[..., None], c * 0.45, np.where((speck < 0.012)[..., None], np.minimum(c * 1.6, 0.8), c))
    sc = paint((who * 0.61803) % 1, (0, (0.13, 0.095, 0.07)), (0.35, (0.27, 0.205, 0.15)), (0.7, (0.44, 0.37, 0.29)), (1, (0.21, 0.11, 0.07))) * (0.85 + 0.15 * F.noise(0.01, 1.2)[..., None]); c = np.where(st[..., None], sc, c); c = mix(c, paint(tone, (0, (0.17, 0.11, 0.06)), (1, (0.46, 0.35, 0.21))), cov)
    return finish(F, h, c, 0.05 + 0.10 * st, dirt=0.60)


def soil(side=5.0, n=2048, seed=31, a=(0.085, 0.056, 0.035), b=(0.205, 0.142, 0.090)):
    """Watered garden earth: crumbs and clods, a dried skin that split between them, fallen palm litter."""
    F = Field(side, n, seed); h = F.noise(1.2, 3.0) * 0.011 + F.noise(0.16, 2.3) * 0.0042; h, c1, num = cracks(F, h, 0.13, 0.0055, 0.010, smooth(F.noise(1.0, 2.4), -0.1, 1.0), 0.002)
    h, clod, _ = stones(F, h, 26000, 0.003, 0.034, 0.45, 0.85, 2.9, smooth(F.noise(0.6, 2.2), -0.7, 1.0)); h += F.noise(0.012, 1.3) * 0.0006; h, peb, _ = stones(F, h, 1500, 0.003, 0.016, 0.4, 0.8, 2.8); h, cov, tone = straw(F, h, 2600, (0.02, 0.13), (0.0010, 0.0028), lift=0.003)
    t = np.clip(0.42 + 0.20 * F.noise(1.0, 2.4) + 0.12 * F.noise(0.02, 1.3) + np.where(clod >= 0, ((clod * 0.61803) % 1 - 0.4) * 0.5, 0), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = np.where((peb >= 0)[..., None], paint((peb * 0.61803) % 1, (0, (0.12, 0.09, 0.07)), (1, (0.38, 0.31, 0.24))), c)
    c = mix(c, paint(tone, (0, (0.15, 0.095, 0.05)), (1, (0.42, 0.31, 0.18))), cov * 0.9); c = mix(c, (0.022, 0.014, 0.009), c1 * 0.9); return finish(F, h, c, 0.06 + 0.05 * cov, dirt=0.6)


def asphalt(side=5.0, n=2048, seed=41):
    """Chippings standing out of worn tar, split in plates, with the desert blown over it."""
    F = Field(side, n, seed); h = F.noise(1.5, 3.0) * 0.004; h, who, _ = stones(F, h, 230000, 0.0035, 0.0085, 0.35, 0.42, 2.0); h, c1, _ = cracks(F, h, 0.9, 0.010, 0.012, smooth(F.noise(1.3, 2.4), -0.5, 0.8), 0.0); h, c2, _ = cracks(F, h, 0.16, 0.006, 0.008, smooth(F.noise(1.3, 2.4), 0.9, 1.7), 0.0)
    st = who >= 0; c = np.where(st[..., None], paint((who * 0.61803) % 1, (0, (0.035, 0.033, 0.031)), (0.6, (0.085, 0.078, 0.070)), (1, (0.17, 0.15, 0.13))), np.array((0.016, 0.015, 0.014))) * (1 + 0.12 * F.noise(0.6, 2.2)[..., None]); lv = F.noise(1.1, 2.3) * 0.0030 + F.noise(0.03, 1.6) * 0.0006 + 0.0010; bed = F.blur(h, 0.02)
    dust = smooth(bed + lv - 0.0022 - h, -0.0006, 0.0016); h = np.where(dust > 0, h * (1 - dust) + (bed + lv * 0.7) * dust, h); sand = mix(np.full((n, n, 3), (0.31, 0.195, 0.115), np.float32), (0.45, 0.30, 0.18), 0.5 + 0.2 * F.noise(0.02, 1.2)); c = mix(c, sand, dust * 0.92); k = np.maximum(c1, c2) * (1 - dust * 0.8); c = mix(c, (0.006,) * 3, k)
    return finish(F, h, c, 0.16 * (1 - dust) + 0.05, dirt=0.45)


# ---------------------------------------------------------------- masonry, plaster, stone

def concrete(side=5.0, n=2048, seed=51, a=(0.20, 0.185, 0.16), b=(0.37, 0.345, 0.305), sand=0.6, oil=0.5):
    """Floated by hand forty years ago: trowel sweeps, blowholes, aggregate where the skin wore off, splits, oil."""
    F = Field(side, n, seed); h = F.noise(1.8, 3.2) * 0.003 + F.noise(0.2, 2.4) * 0.0005; sw = np.zeros_like(h); x, y, s, u, v = F.scatter(300, 0.2, 0.5, 1.4); _sweeps(sw, F.px, x, y, s, u, v); h += sw * 0.35; worn = smooth(F.noise(0.6, 2.2), 0.5, 1.3); g, who, _ = stones(F, h - 0.002, 60000, 0.003, 0.010, 0.4, 0.5, 2.2); h = np.where(worn > 0.05, h * (1 - worn) + g * worn, h)
    x, y, s, u, v = F.scatter(5000, 0.0012, 0.006, 2.6); hole = np.zeros_like(h); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x, y, s, u, v, 0.0, 1.0, 1); h -= hole; h, c1, _ = cracks(F, h, 1.4, 0.0050, 0.008, smooth(F.noise(1.5, 2.6), -0.9, 0.3), 0.0)
    t = np.clip(0.5 + 0.20 * F.noise(1.3, 2.3) + 0.09 * F.noise(0.05, 1.7) + 0.05 * F.noise(0.005, 0.7), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = np.where(((who >= 0) & (worn > 0.4))[..., None], paint((who * 0.61803) % 1, (0, (0.12, 0.105, 0.09)), (1, (0.40, 0.36, 0.30))), c)
    o = smooth(F.noise(0.7, 2.5), 1.5, 2.4) * oil; c = mix(c, (0.035, 0.030, 0.026), o * 0.85); d = smooth(F.noise(1.2, 2.2) + 0.5 * (F.blur(h, 0.05) - h) / 0.001, 0.5, 2.2) * sand; c = mix(c, (0.40, 0.265, 0.16), d * 0.8); c = mix(c, (0.020, 0.016, 0.012), c1); return finish(F, h, c, 0.10 + 0.22 * o, dirt=0.5)


def gypsum(side=2.0, n=1024, seed=61):
    """جص: white once; cut and smoothed with a blade, chipped to the mud, handled for fifty years."""
    F = Field(side, n, seed); h = F.noise(0.7, 3.0) * 0.003 + F.noise(0.10, 2.4) * 0.0007; sw = np.zeros_like(h); _sweeps(sw, F.px, *F.scatter(70, 0.10, 0.3, 1.5)); h += sw * 0.5; h, c1, _ = cracks(F, h, 0.22, 0.0026, 0.004, smooth(F.noise(0.5, 2.4), 0.2, 1.3), 0.0004)
    off = smooth(F.noise(0.35, 2.5) + 0.12 * F.noise(0.03, 2.0), 2.00, 2.07); h = h * (1 - off) + (F.blur(h, 0.02) - 0.0065 + F.noise(0.03, 1.8) * 0.0009) * off; x, y, s, u, v = F.scatter(900, 0.0012, 0.005, 2.5); hole = np.zeros_like(h); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x, y, s, u, v, 0.0, 0.8, 1); h -= hole * (1 - off)
    t = np.clip(0.60 + 0.18 * F.noise(0.6, 2.4) + 0.07 * F.noise(0.03, 1.6), 0, 1); c = mix(np.full((n, n, 3), (0.41, 0.345, 0.26), np.float32), (0.66, 0.605, 0.51), t); run = _drip((F.noise(0.05, 1.8) > 2.0).astype(np.float32), (0.985 + 0.012 * F.r.random(n)).astype(np.float32)); c = mix(c, (0.24, 0.175, 0.12), F.blur(run, 0.003) * 0.45)
    c = mix(c, np.array((0.29, 0.20, 0.125)) * (1 + 0.14 * F.noise(0.03, 1.7)[..., None]), off); c = mix(c, (0.10, 0.072, 0.05), c1); return finish(F, h, c, 0.12 * (1 - off) + 0.04, dirt=0.55)


def painted_wall(col, side=5.0, n=2048, seed=71, under=(0.30, 0.27, 0.23), peel=0.5):
    """Whitewash and distemper over cement: many coats, blistered, curling off in plates, dirt running from every ledge."""
    F = Field(side, n, seed); base = F.noise(1.6, 3.2) * 0.003 + F.noise(0.02, 1.7) * 0.00035; sw = np.zeros_like(base); _sweeps(sw, F.px, *F.scatter(280, 0.2, 0.5, 1.4)); base += sw * 0.35; e, num = F.cells(0.07); w = F.noise(0.05, 2.4) * 0.006; e, num = F.warp(e, w, w[::-1]), F.warp(num, w, w[::-1])
    p = F.noise(0.9, 2.3) + (num - 0.5) * 0.45 + 0.10 * F.noise(0.02, 1.9); L = 2.05 - peel * 1.2; off = smooth(p, L, L + 0.025); lift = smooth(p, L - 0.5, L) * (1 - off); old = smooth(p, L - 0.06, L - 0.03) * (1 - off); coat = 0.0011 + F.noise(0.004, 0.9) * 0.00005 + F.noise(0.012, 1.4) * 0.00012 + lift * 0.0016 * np.exp(-e / 0.008); h = base + coat * (1 - off); cr = np.clip(1 - e / 0.0012, 0, 1) * smooth(p, L - 0.7, L - 0.2) * (1 - off); h -= cr * 0.0009
    col = np.array(col, np.float32); chalk = np.clip(0.5 + 0.22 * F.noise(1.2, 2.4) + 0.06 * F.noise(0.01, 1.1), 0, 1); c = mix(np.broadcast_to(col * 0.80, (n, n, 3)).astype(np.float32), col * 0.82 + 0.10, chalk); c = mix(c, col * 0.5 + 0.22, old * 0.8); un = np.array(under) * (1 + 0.16 * F.noise(0.05, 1.7) + 0.05 * F.noise(0.004, 0.6))[..., None]; c = mix(c, un, off); c = mix(c, (0.06, 0.05, 0.04), cr * 0.8)
    s = F.noise(0.12, 2.0, (0.25, 1)) > 2.1; run = F.blur(_drip(s.astype(np.float32), (0.990 + 0.008 * F.r.random(n)).astype(np.float32)), 0.004); c = mix(c, c * np.array((0.55, 0.46, 0.38)), run * 0.75); dust = smooth(F.noise(1.0, 2.2) + np.clip((F.blur(h, 0.03) - h) / 0.001, -1, 1), 0.4, 2.2); c = mix(c, (0.36, 0.25, 0.155), dust * 0.35); return finish(F, h, c, 0.20 * (1 - off) * (1 - dust * 0.7) + 0.05, dirt=0.4)


def limestone(a, b, side=2.0, n=1024, seed=81, wet=0.0, chisel=0.6):
    """Dressed by pick: bedding, chisel strokes, pits with dirt in them, lichen-dark weathering."""
    F = Field(side, n, seed); r = F.r; h = F.noise(0.8, 2.7) * 0.010 + F.noise(0.12, 2.4) * 0.0022 + F.noise(0.015, 1.5) * 0.00035 + np.abs(F.noise(0.5, 2.6, (5, 1))) * 0.0028; k = 1500; x, y = r.random(k) * side, r.random(k) * side; g = np.zeros_like(h); cov, tone = np.zeros_like(h), np.zeros_like(h); _fibres(g, cov, tone, F.px, x, y, r.uniform(0.02, 0.07, k), r.uniform(0.003, 0.006, k), 0.9 + r.normal(0, 0.3, k), r.normal(0, 0.2, k), np.zeros(k), r.random(k)); h -= g * chisel * 0.8
    x, y, s, u, v = F.scatter(2600, 0.0018, 0.014, 2.7, smooth(F.noise(0.4, 2.2), -0.6, 1.2)); hole = np.zeros_like(h); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x, y, s, u, v, 0.0, 0.9, 1); h -= hole; h, c1, _ = cracks(F, h, 0.6, 0.0035, 0.008, smooth(F.noise(0.8, 2.4), 0.1, 1.0), 0.0)
    t = np.clip(0.5 + 0.22 * F.noise(0.7, 2.3) + 0.10 * F.noise(0.03, 1.6) + 0.2 * np.clip((h - F.blur(h, 0.02)) / 0.003, -1, 1), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = mix(c, np.array(a) * 0.42, smooth(F.noise(0.25, 1.9), 0.8, 1.8) * 0.6); c = mix(c, np.array(a) * 0.15, c1); return finish(F, h, c, 0.08 + wet * (0.55 + 0.25 * np.clip(F.noise(0.2, 2.2), -1, 1)), dirt=0.65)


# ---------------------------------------------------------------- under the ground

def karst(a, b, side=4.0, n=2048, seed=151, wet=0.35, drip=0.5):
    """Rock that water made: beds of uneven hardness, scallops the current cut, joints it opened, calcite where it seeped, black manganese where it ran."""
    F = Field(side, n, seed); r = F.r; k = (side / 4) ** 2; dip = F.noise(1.8, 2.8) * 0.10 + F.noise(0.35, 2.4) * 0.018; m = round(side / 0.02); t = ((F.y + dip) / side * m) % m; hard = nd.gaussian_filter1d(r.standard_normal(m), 1.1, mode="wrap") + 1.6 * nd.gaussian_filter1d(r.standard_normal(m), 6, mode="wrap") * 2.5; bed = np.interp(t, np.arange(m + 1), np.r_[hard, hard[0]]).astype(np.float32)
    h = F.noise(1.1, 2.8) * 0.016 + bed * 0.0042 * smooth(F.noise(1.2, 2.4), -1.2, 0.8) + F.noise(0.10, 2.3) * 0.0022
    s1, id1 = F.cells(0.13); s2, _ = F.cells(0.055); flow = smooth(F.noise(0.9, 2.4), -0.5, 0.8); h -= flow * (0.0085 * np.clip(s1 / 0.05, 0, 1) ** 0.7 + 0.0030 * np.clip(s2 / 0.02, 0, 1) ** 0.7)
    x, y, s, u, v = F.scatter(int(5200 * k), 0.0022, 0.022, 2.6, smooth(F.noise(0.5, 2.2), -0.4, 1.2)); hole = np.zeros_like(h); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x, y, s, u, v, 0.0, 0.9, 1); h -= hole; h += F.noise(0.018, 1.7) * 0.0005
    h, c1, num = cracks(F, h, 0.85, 0.0060, 0.016, smooth(F.noise(1.0, 2.4), 0.0, 0.9), 0.004); h, c2, _ = cracks(F, h, 0.28, 0.0020, 0.005, smooth(F.noise(0.7, 2.4), 0.5, 1.4), 0.002)
    e, _ = F.cells(0.60); seam = np.exp(-((e + F.noise(0.08, 2.2) * 0.004) / 0.0035) ** 2) * smooth(F.noise(0.5, 2.2), 0.5, 1.1); h += seam * 0.0022
    src = (np.maximum(c1, c2) > 0.4) & (F.noise(0.25, 1.8) > 0.7); run = _drip(src.astype(np.float32), (0.990 + 0.009 * r.random(n)).astype(np.float32)); run = np.clip(F.blur(run, 0.006) * 1.6, 0, 1) * drip
    t = np.clip(0.48 + 0.13 * bed + 0.16 * F.noise(0.9, 2.5) + 0.08 * F.noise(0.04, 1.8) + 0.22 * np.clip((h - F.blur(h, 0.03)) / 0.006, -1, 1), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = mix(c, c * np.array((1.16, 0.86, 0.62)), smooth(F.noise(0.5, 2.6), 0.3, 1.5) * 0.7); c = mix(c, np.array(b) * np.array((1.45, 1.50, 1.55)), seam * 0.75)
    c = mix(c, np.array(a) * np.array((0.26, 0.24, 0.25)), run * 0.85); c = mix(c, np.array(a) * 0.13, np.maximum(c1, c2 * 0.8)); damp = np.clip(run + smooth(F.noise(0.6, 2.4), 1.1 - wet, 2.0 - wet) * 0.8, 0, 1); return finish(F, h, c * (1 - 0.35 * damp)[..., None], 0.09 + 0.62 * wet * damp, dirt=0.7)


def calcite(side=1.6, n=1024, seed=161, a=(0.30, 0.235, 0.160), b=(0.56, 0.485, 0.375)):
    """Flowstone: sheets laid down drop by drop, ribs running with the water, tiny dams across them, sugar crystals, tea-coloured bands."""
    F = Field(side, n, seed); w = F.noise(0.5, 2.6) * 0.03; rib = F.noise(0.045, 3.4, (1, 12)); big = F.noise(0.16, 3.4, (1, 6)); m = round(side / 0.016); q = (F.y + w + big * 0.008) / side * m; dam = np.abs(((q % 1) - 0.35)); dam = np.exp(-(dam / 0.18) ** 2) * smooth(F.noise(0.25, 2.2), -0.2, 1.0); e, num = F.cells(0.0065)
    h = big * 0.007 + rib * 0.0011 + dam * 0.0011 + np.clip(e / 0.002, 0, 1) * 0.00018 + F.noise(0.8, 3.0) * 0.006; band = F.noise(0.10, 2.2, (1, 12)); t = np.clip(0.55 + 0.18 * rib + 0.16 * F.noise(0.5, 2.4) + 0.10 * (num - 0.5) + 0.10 * dam, 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = mix(c, c * np.array((0.78, 0.52, 0.32)), smooth(band, 0.4, 1.7) * 0.75); c = mix(c, np.array(a) * 0.25, smooth(F.noise(0.22, 2.0, (1, 6)), 1.3, 2.2) * 0.7); return finish(F, h, c, 0.34 + 0.12 * np.clip(rib, -1, 1), dirt=0.6)


def cavefloor(side=2.5, n=1024, seed=171, a=(0.085, 0.062, 0.041), b=(0.215, 0.165, 0.115)):
    """Clay the last flood left: rubble half sunk in it, drip pits, a skin of water in the low places."""
    F = Field(side, n, seed); h = F.noise(0.9, 2.8) * 0.010 + F.noise(0.12, 2.3) * 0.0030 + F.noise(0.015, 1.6) * 0.0005; h, c1, _ = cracks(F, h, 0.11, 0.0030, 0.006, smooth(F.noise(0.6, 2.4), 0.2, 1.1), 0.001); h, who, _ = stones(F, h, 900, 0.006, 0.055, 0.45, 0.75, 2.6); h, wh2, _ = stones(F, h, 9000, 0.0018, 0.007, 0.4, 0.75, 2.6); st = (who >= 0) | (wh2 >= 0)
    x, y, s, u, v = F.scatter(500, 0.004, 0.012, 2.0); hole = np.zeros_like(h); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x, y, s, u, v, 0.0, 0.9, 1); h -= hole * ~st; t = np.clip(0.45 + 0.18 * F.noise(0.6, 2.4) + 0.10 * F.noise(0.03, 1.7), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); sc = paint(np.where(who >= 0, (who * 0.61803) % 1, (wh2 * 0.61803) % 1), (0, (0.13, 0.105, 0.080)), (0.5, (0.27, 0.225, 0.165)), (1, (0.40, 0.345, 0.265)))
    c = np.where(st[..., None], c * 0.25 + sc * 0.75 * (0.85 + 0.15 * F.noise(0.01, 1.4)[..., None]), c); c = mix(c, np.array(a) * 0.2, c1); low = smooth(-(F.blur(h, 0.03)), 0.0, 0.010) * smooth(F.noise(0.4, 2.2), -0.2, 1.0); return finish(F, h, c * (1 - 0.45 * low)[..., None], 0.10 + 0.55 * low, dirt=0.7)


def gullet(side=3.0, n=2048, seed=181, a=(0.060, 0.021, 0.017), b=(0.225, 0.092, 0.072)):
    """Stone that has begun to look like a throat: folds that ring it, veins just under, a wet film."""
    F = Field(side, n, seed); w = F.noise(0.6, 3.8) * 0.055 + F.noise(0.12, 3.4) * 0.006; m = 21; q = (F.y + w) / side * m; fold = np.abs(np.sin(q * np.pi)) ** 0.55; soft = smooth(F.noise(0.8, 2.4), -1.0, 0.6); h = fold * 0.017 * soft + F.noise(0.10, 3.2) * 0.0026 + F.noise(0.9, 3.4) * 0.010 + F.noise(0.006, 1.8) * 0.00012; e, num = F.cells(0.011); h += np.clip(e / 0.004, 0, 1) * 0.00035; ev, _ = F.cells(0.17); ev = ev + F.noise(0.05, 3.2) * 0.005; vein = np.exp(-(ev / 0.0065) ** 2) * smooth(F.noise(0.4, 2.2), -0.2, 0.9); h += F.blur(vein, 0.003) * 0.0040
    t = np.clip(0.42 + 0.22 * (fold - 0.6) + 0.16 * F.noise(0.5, 2.4) + 0.08 * F.noise(0.02, 1.6), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = mix(c, (0.045, 0.014, 0.026), vein * 0.7); c = mix(c, (0.30, 0.215, 0.135), smooth(F.noise(0.30, 3.0), 1.0, 2.2) * 0.45); c = mix(c, np.array(a) * 0.3, (1 - np.clip(fold / 0.35, 0, 1)) * soft * 0.8); return finish(F, h, c, 0.34 + 0.24 * np.clip(F.noise(0.25, 2.2), -1, 1), dirt=0.7)


# ---------------------------------------------------------------- wood, metal, clay, cloth

def timber(a, b, side=1.6, n=1024, seed=91, across=False, checks=1.0, paint_=None, gloss=0.10):
    """Tamarisk or palm: grain that swings round knots, sun-silvered ridges, long drying checks, worm holes. The grain runs up unless `across`."""
    F = Field(side, n, seed); r = F.r; x = F.x + F.noise(0.5, 3.0, (1, 5)) * 0.012; y = F.y; knots = 7
    for _ in range(knots):                                             # fibres part round a knot
        kx, ky, s = r.random() * side, r.random() * side, r.uniform(0.010, 0.026); dx = (F.x - kx + side / 2) % side - side / 2; dy = (F.y - ky + side / 2) % side - side / 2; x = x + s * 1.1 * np.tanh(dx / s) * np.exp(-(dx / (3.2 * s)) ** 2 - (dy / (6 * s)) ** 2)
    q = (x / side * n) % n; i = np.arange(n); line = lambda size, p: np.interp(q, np.arange(n + 1), np.r_[(z := nd.gaussian_filter1d(r.standard_normal(n), size / F.px, mode="wrap")), z[0]] / z.std()); ring = line(0.012, 0) * 0.6 + line(0.0045, 0) * 0.5; pore = F.noise(0.05, 1.3, (1, 26)); fine = F.noise(0.02, 0.9, (1, 18))
    h = ring * 0.0007 + pore * 0.00035 + F.noise(0.6, 3.0, (1, 4)) * 0.0022; ck = smooth(F.noise(0.10, 2.0, (1, 14)) + ring * 0.35, 2.45 - 0.45 * checks, 2.95 - 0.45 * checks); h -= ck * 0.0045; x_, y_, s, u, v = F.scatter(90, 0.0011, 0.0022, 2.0); hole = np.zeros_like(h).astype(np.float32); _stones(hole, np.full(h.shape, -1, np.int32), F.px, x_, y_, s, u, v, 0.0, 2.0, 1); h -= hole
    t = np.clip(0.45 + 0.20 * ring + 0.10 * pore + 0.06 * fine + 0.14 * F.noise(0.7, 2.4), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); grey = smooth(h - F.blur(h, 0.006), 0, 0.0012) * smooth(F.noise(0.5, 2.3), -0.8, 1.0); c = mix(c, np.array((0.30, 0.255, 0.20)) * (np.mean(b) / 0.10) ** 0.5 * 0.8, grey * 0.35); c = mix(c, np.array(a) * 0.12, np.maximum(ck, hole > 0))
    m = finish(F, h, c, gloss + 0.08 * (1 - t), dirt=0.5)
    if across:
        nr = np.rot90(m["normal"]).copy(); nr = np.dstack([1 - nr[..., 1], nr[..., 0], nr[..., 2]]); m.update(colour=np.rot90(m["colour"]).copy(), normal=nr, packed=np.rot90(m["packed"]).copy())
    return m


def enamel(col, side=2.0, n=1024, seed=101, rust=0.5, gloss=0.45, steel=(0.13, 0.045, 0.018)):
    """Paint on sheet steel: rust starts at a scratch, creeps under the film, lifts its edge and bleeds down."""
    F = Field(side, n, seed); r = F.r; dents = F.noise(0.5, 3.0) * 0.0016; k = 160; g, sc, tone = (np.zeros((n, n), np.float32) for _ in range(3)); _fibres(g, sc, tone, F.px, r.random(k) * side, r.random(k) * side, r.exponential(0.09, k) + 0.01, r.uniform(0.0006, 0.0016, k) + F.px * 0.5, r.normal(0.1, 0.8, k), r.normal(0, 0.3, k), np.zeros(k), r.random(k))
    f = F.noise(0.45, 2.3) + 0.22 * F.noise(0.04, 1.9) + 0.9 * F.blur(sc, 0.004) + 0.5 * F.blur(sc, 0.02); L = 2.35 - rust * 1.25; off = smooth(f, L, L + 0.10); lift = smooth(f, L - 0.35, L) * (1 - off); pit = np.clip(F.noise(0.02, 1.5), -2, 2); h = dents + (0.0007 + 0.0009 * lift + F.noise(0.006, 1.6) * 0.000025) * (1 - off) + off * pit * 0.00055 - sc * (1 - off) * 0.0004
    col = np.array(col, np.float32); chalk = np.clip(0.45 + 0.25 * F.noise(0.8, 2.3) + 0.04 * F.noise(0.006, 1.0), 0, 1); c = mix(np.broadcast_to(col * 0.78, (n, n, 3)).astype(np.float32), col * 0.78 + 0.09, chalk); st = np.array(steel, np.float32); bleed = F.blur(_drip(off.astype(np.float32), (1 - (0.004 + 0.014 * r.random(n)) * 1024 / n).astype(np.float32)), 0.002); c = mix(c, st * 1.3, bleed * 0.55 * (0.6 + 0.4 * np.clip(F.noise(0.05, 1.4, (1, 12)), -1, 1))); c = mix(c, st * 1.6, lift * 0.5)
    c = mix(c, paint(pit, (-1.6, st * 0.35), (0, st), (1.2, st * np.array((2.0, 2.2, 2.0))), (2, st * np.array((2.8, 3.2, 3.0)))), off); c = mix(c, st * 1.2 + 0.03, sc * (1 - off) * 0.8); dust = smooth(F.noise(0.7, 2.1), 0.4, 2.4) * 0.35; c = mix(c, (0.33, 0.225, 0.14), dust)
    return finish(F, h, c, (gloss * (1 - off) * (1 - 0.55 * chalk) * (1 - dust) + 0.07) * (1 - 0.6 * bleed), dirt=0.35)


def iron(side=0.8, n=512, seed=111, a=(0.045, 0.022, 0.013), b=(0.165, 0.072, 0.034)):
    """Forged, then rusted through and through: scale, blisters, orange in the low places."""
    F = Field(side, n, seed); h = F.noise(0.12, 2.6) * 0.0014 + F.noise(0.02, 1.7) * 0.0006; h, who, _ = stones(F, h, 900, 0.002, 0.010, 0.75, 0.6, 2.4); t = np.clip(0.42 + 0.22 * F.noise(0.2, 2.1) + 0.14 * F.noise(0.01, 1.2), 0, 1); c = paint(t, (0, np.array(a) * 0.7), (0.5, np.array(a) * 0.5 + np.array(b) * 0.5), (1, np.array(b) * 1.5)); return finish(F, h, c, 0.22 - 0.14 * t, dirt=0.5)


def earthenware(side=0.9, n=512, seed=121, a=(0.17, 0.070, 0.034), b=(0.31, 0.145, 0.075)):
    """Thrown on a wheel: throwing rings, grog, smoke clouds from the firing, a bloom of salt."""
    F = Field(side, n, seed); m = round(side / 0.011); h = np.sin(F.y / side * m * 2 * math.pi + F.noise(0.3, 2.8) * 0.7) * 0.00028 + F.noise(0.10, 2.6) * 0.0007 + F.noise(0.008, 1.3) * 0.00016; h, who, _ = stones(F, h, 1500, 0.0012, 0.0035, 0.6, 0.6, 2.6); t = np.clip(0.5 + 0.2 * F.noise(0.35, 2.4) + 0.08 * F.noise(0.01, 1.3), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t); c = mix(c, (0.045, 0.030, 0.024), smooth(F.noise(0.35, 2.7), 0.7, 1.9) * 0.7); c = mix(c, (0.46, 0.37, 0.28), smooth(F.noise(0.12, 2.0), 1.0, 2.2) * 0.4); return finish(F, h, c, 0.10, dirt=0.45)


def cloth(a, b, side=0.5, n=1024, seed=131, thread=0.0022, stripe=None, hairy=0.4, wrinkle=1.0, stain=0.5):
    """Yarn over and under yarn, no two of the same thickness, with loose fibre, creases and stains."""
    F = Field(side, n, seed); r = F.r; m = 2 * round(side / thread / 2); wx, wy = F.noise(0.08, 2.6) * thread * 0.45, F.noise(0.08, 2.6) * thread * 0.45; u, v = (F.x + wx) / side * m, (F.y + wy) / side * m; i, j = np.floor(u).astype(int) % m, np.floor(v).astype(int) % m; tu, tv = r.normal(1, 0.16, m)[i], r.normal(1, 0.16, m)[j]
    warp = np.sqrt(np.clip(1 - ((u % 1 - 0.5) * 2 / np.clip(tu, 0.6, 1.1)) ** 2, 0, 1)); weft = np.sqrt(np.clip(1 - ((v % 1 - 0.5) * 2 / np.clip(tv, 0.6, 1.1)) ** 2, 0, 1)); over = np.where((i + j) % 2 == 0, 1.0, -1.0); zu, zv = warp + 0.55 * over * np.cos((v % 1 - 0.5) * math.pi), weft - 0.55 * over * np.cos((u % 1 - 0.5) * math.pi); top = zu > zv; y = np.maximum(zu, zv)
    ply = np.where(top, np.sin((v * 5 + (u % 1) * 3) * 2 * math.pi), np.sin((u * 5 + (v % 1) * 3) * 2 * math.pi)); h = (y * 0.32 + ply * 0.03) * thread + (F.noise(0.22, 3.0) * 0.0035 + F.noise(0.07, 3.0) * 0.0010) * wrinkle; h = h.astype(np.float32); h, cov, tone = straw(F, h, int(2600 * hairy), (0.004, 0.022), (0.00012, 0.00028), lift=0.0006, curl=2.0)
    ton = np.where(top, r.normal(0, 1, m)[i], r.normal(0, 1, m)[j]); t = np.clip(0.55 + 0.10 * ton + 0.06 * ply + 0.10 * F.noise(0.25, 2.4), 0, 1); c = mix(np.full((n, n, 3), a, np.float32), b, t)
    if stripe:
        for col, period, wide in stripe:
            on = (F.x % (side / round(side / period))) < wide; c = np.where((on & top)[..., None], np.array(col) * (0.85 + 0.15 * t[..., None]), c)
    c = c * (0.45 + 0.55 * np.clip(y, 0, 1))[..., None]; c = mix(c, np.array(b) * 1.15, cov * 0.5); c = mix(c, c * np.array((0.55, 0.45, 0.35)), smooth(F.noise(0.3, 2.3), 0.5, 1.9) * stain); return finish(F, h, c, 0.06, dirt=0.25)


def card(side=1.0, n=512, seed=141):
    """Corrugated board: the flutes show through, creased, water-marked."""
    F = Field(side, n, seed); m = round(side / 0.0075); h = np.sin(F.x / side * m * 2 * math.pi) * 0.00018 + F.noise(0.4, 2.8) * 0.0010; h, c1, _ = cracks(F, h, 0.35, 0.0035, 0.0010, smooth(F.noise(0.5), 0, 1), -0.0006); t = np.clip(0.5 + 0.18 * F.noise(0.4, 2.4) + 0.06 * F.noise(0.01, 1.0, (1, 5)), 0, 1); c = mix(np.full((n, n, 3), (0.24, 0.155, 0.082), np.float32), (0.35, 0.245, 0.140), t); c = mix(c, (0.13, 0.085, 0.05), smooth(F.noise(0.4, 2.6), 0.9, 1.3) * 0.5); return finish(F, h, c, 0.12, dirt=0.3)


def relief(colour, normal, side):
    """For a surface drawn elsewhere: get its height back out of its normals, and from that the hollows. Pictures come and go bottom row first."""
    nn = normal.astype(np.float32) * 2 - 1; z = np.maximum(nn[..., 2], 0.25); p, q = -nn[..., 0] / z, -nn[..., 1] / z; ny, nx = p.shape; d = side / nx; fy, fx = np.fft.fftfreq(ny, d)[:, None], np.fft.rfftfreq(nx, d)[None]; k = (fx * fx + fy * fy) * (2 * math.pi) ** 2; k[0, 0] = 1
    H = (np.fft.rfft2(p) * -2j * math.pi * fx + np.fft.rfft2(q) * -2j * math.pi * fy) / k; H[0, 0] = 0; h = np.fft.irfft2(H, (ny, nx)).astype(np.float32); F = Field.__new__(Field); F.px = d; h -= nd.gaussian_filter(h, 0.12 / d if 0.12 / d < nx / 6 else nx / 6, mode=W); ao = occlusion(F, h); lo, hi = np.percentile(h, (0.3, 99.7)); return np.clip((h - lo) / max(hi - lo, 1e-6), 0, 1), ao, float(hi - lo)


# ---------------------------------------------------------------- what the worlds are made of: material name -> maps; SIDE is metres per picture

SIDE = {"Wood": 1.6, "ChestWood": 1.6, "StickWood": 1.6, "Clay": 0.9, "Iron": 0.8, "Tin": 0.8, "ThobCloth": 0.5, "BishtWool": 0.5, "Blanket": 0.6, "Cardboard": 1.0, "Drum": 1.6, "PumpRed": 1.6, "Cream": 1.6, "Stripe": 1.6, "CarPaint": 2.4, "FencePost": 1.0, "Kerb": 2.0, "ShopFloor": 4.0, "RoadLine": 2.0}
S = lambda k, d: SIDE.get(k, d)
PAINTS = {"PumpRed": ((0.36, 0.030, 0.022), 0.5), "Cream": ((0.50, 0.45, 0.33), 0.4), "Stripe": ((0.36, 0.030, 0.022), 0.45), "CarPaint": ((0.42, 0.38, 0.30), 0.45), "Drum": ((0.055, 0.085, 0.13), 0.75), "FencePost": ((0.30, 0.30, 0.27), 0.7), "RoadLine": ((0.42, 0.40, 0.34), 1.0), "Orn": ((0.36, 0.030, 0.022), 0.5),
          "BedPaint": ((0.10, 0.24, 0.23), 0.6), "GasPaint": ((0.055, 0.13, 0.20), 0.6), "CoolerPaint": ((0.36, 0.42, 0.42), 0.5), "CratePaint": ((0.30, 0.022, 0.018), 0.45), "TrunkPaint": ((0.040, 0.20, 0.15), 0.4), "TrunkBand": ((0.42, 0.28, 0.045), 0.35), "Tanaka": ((0.40, 0.29, 0.06), 0.62), "ThermosPaint": ((0.34, 0.045, 0.030), 0.2), "EnamelBlue": ((0.030, 0.085, 0.20), 0.25), "CabPaint": ((0.42, 0.36, 0.28), 0.25)}
BUILD = {"HouseMud": lambda s: adobe(s, wall=True), "Mud": lambda s: adobe(s, seed=8, a=(0.285, 0.188, 0.113), b=(0.42, 0.30, 0.19), old=0.8), "SandHijra": lambda s: drift(s, trodden=0.75, pebbles=1.5, litter=1.0), "Sand": lambda s: drift(s, seed=22, trodden=0.35, prints=8), "Soil": soil, "Asphalt": asphalt,
         "Concrete": concrete, "ShopFloor": lambda s: concrete(s, 1024, 53, (0.17, 0.14, 0.11), (0.30, 0.25, 0.20), 0.8, 0.2), "Kerb": lambda s: concrete(s, 1024, 55, (0.24, 0.225, 0.195), (0.42, 0.395, 0.35), 0.4, 0.3), "Juss": gypsum, "StationWall": lambda s: painted_wall((0.27, 0.39, 0.345), s), "Canopy": lambda s: painted_wall((0.42, 0.39, 0.32), s, seed=75, under=(0.21, 0.13, 0.085), peel=0.35),
         "WellStoneA": lambda s: limestone((0.225, 0.165, 0.108), (0.42, 0.335, 0.24), s), "WellStoneB": lambda s: limestone((0.155, 0.108, 0.070), (0.31, 0.232, 0.160), s, seed=83), "WellStoneWet": lambda s: limestone((0.050, 0.038, 0.028), (0.105, 0.083, 0.062), s, seed=85, wet=0.8, chisel=0.3), "RahaStone": lambda s: limestone((0.115, 0.100, 0.085), (0.23, 0.205, 0.18), s, 512, 87),
         "Wood": lambda s: timber((0.048, 0.026, 0.014), (0.165, 0.098, 0.053), s), "ChestWood": lambda s: timber((0.036, 0.012, 0.007), (0.125, 0.045, 0.022), s, seed=95, checks=0.3, gloss=0.28), "Iron": iron, "Tin": lambda s: iron(s, seed=113, a=(0.042, 0.038, 0.030), b=(0.135, 0.070, 0.036)), "Clay": earthenware,
         "ThobCloth": lambda s: cloth((0.36, 0.32, 0.26), (0.54, 0.50, 0.43), s, thread=0.0016, seed=133, wrinkle=0.45, stain=0.35), "BishtWool": lambda s: cloth((0.045, 0.030, 0.021), (0.115, 0.080, 0.056), s, thread=0.0026, hairy=1.0), "Blanket": lambda s: cloth((0.075, 0.050, 0.037), (0.185, 0.128, 0.092), s, thread=0.0036, hairy=1.6, stripe=[((0.21, 0.035, 0.022), 0.15, 0.025), ((0.30, 0.25, 0.17), 0.15, 0.008)]), "Cardboard": card,
         "TunnelRock": lambda s: karst((0.090, 0.068, 0.046), (0.275, 0.222, 0.158), s), "DripRock": lambda s: karst((0.066, 0.057, 0.047), (0.225, 0.200, 0.168), s, seed=153, wet=0.75, drip=0.9), "Limestone": lambda s: karst((0.075, 0.056, 0.042), (0.245, 0.190, 0.142), s, seed=157, wet=0.45), "Flowstone": calcite, "CaveFloor": cavefloor, "Gullet": gullet}
for _i, (_k, _v) in enumerate(PAINTS.items()):
    BUILD[_k] = lambda s, v=_v, i=_i, k=_k: enamel(v[0], s, 1024 if k in ("CarPaint", "PumpRed", "Stripe", "Cream", "Drum", "CabPaint") else 512, 200 + i * 7, v[1])


UPRIGHT = {"HouseMud", "StationWall", "Canopy", "Wood", "ChestWood", "Juss", "CarPaint", "PumpRed", "Drum", "TunnelRock", "DripRock", "Limestone", "Flowstone", "Gullet"}       # pictures with an up and a down


def grit(n=512, side=0.42):
    """What the pictures are too coarse to hold: single grains. xy normal, tone, height."""
    F = Field(side, n, 7); h, _, _ = stones(F, F.noise(0.05, 2.0) * 0.0004 + F.noise(0.006, 1.2) * 0.00025, 9000, 0.0008, 0.0032, 0.4, 0.7, 2.6); m = finish(F, h, np.full((n, n, 3), 0.5, np.float32), 0.1); t = np.clip(0.5 + 0.10 * np.clip((h - F.blur(h, 0.004)) / 0.0006, -2, 2) + 0.03 * F.noise(0.02, 1.4), 0, 1); t += 0.5 - t.mean()
    nr = m["normal"]; return np.dstack([nr[..., 0], nr[..., 1], t, m["packed"][..., 1]]).astype(np.float32)


def key(name):
    """Which recipe a material uses, if any (Orn1, Orn2 … share one)."""
    k = name.split(".")[0]; return k if k in BUILD else "Orn" if k.startswith("Orn") else None


def preview(m, side, path, tiles=1.4, light=(-0.62, 0.45, 0.55), crop=None):
    from PIL import Image
    c, nn, p = m["colour"], m["normal"] * 2 - 1, m["packed"]; lin = np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); L = np.array(light) / np.linalg.norm(light)
    d = np.clip((nn * L).sum(2), 0, 1); o = lin * (d[..., None] * np.array((1.0, 0.72, 0.42)) * 2.6 + p[..., 2:3] * np.array((0.13, 0.16, 0.24)))
    o = np.clip(o, 0, 1); o = (o ** (1 / 2.2) * 255).astype(np.uint8)[::-1]; im = Image.fromarray(o)
    if crop:
        im = im.crop(crop)
    im.save(path)


def save(m, out, tag):
    """Writes the maps (bottom row first in memory, top row first in a file)."""
    import os
    from PIL import Image
    I = lambda a: Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + 0.5).astype(np.uint8)); f = os.path.join(out, tag); I(m["colour"]).save(f + "_A.jpg", quality=91); I(m["normal"]).save(f + "_N.jpg", quality=93, subsampling=0); p = m["packed"]; n = p.shape[0]
    p = p if n <= 512 else p.reshape(n // 2, 2, n // 2, 2, 4).mean((1, 3)); q = np.round(p * 63) / 63; q[..., 0] = p[..., 0]; I(q).save(f + "_S.png", optimize=True)       # 6 bits are plenty and pack far better


def repack(out, tag, side, albedo):
    """Adds height and hollows to a surface that was painted elsewhere. Returns its depth in metres."""
    import os
    from PIL import Image
    f = os.path.join(out, tag); s = np.asarray(Image.open(f + "_S.png").convert("RGBA"), np.float32) / 255; nr = np.asarray(Image.open(f + "_N.jpg").convert("RGB"), np.float32)[::-1] / 255; H, ao, d = relief(None, nr, side); k = nr.shape[0] // s.shape[0]
    if k > 1:
        H, ao = (nd.zoom(q, 1 / k, order=1) for q in (H, ao))
    s = s.copy(); s[..., 1], s[..., 2] = H[::-1], ao[::-1]; Image.fromarray((np.round(s * 63) / 63 * 255 + 0.5).astype(np.uint8)).save(f + "_S.png", optimize=True); return d


def write(names, out):
    """Common_<name>: one set of maps for every world that uses it, and Common.json with how deep each one is."""
    import json, os
    for q in names:
        if q == "Grit":
            from PIL import Image
            Image.fromarray((np.clip(grit(), 0, 1)[::-1] * 255 + 0.5).astype(np.uint8)).save(os.path.join(out, "Common_Grit.png")); continue
        m = BUILD[q](side(q)); save(m, out, "Common_" + q); json.dump(m["depth"], open(os.path.join(out, f"Common_{q}.depth"), "w")); print(q, flush=True)


BIG = {"TunnelRock": 4.0, "DripRock": 4.0, "Limestone": 5.0, "Flowstone": 1.6, "CaveFloor": 2.5, "Gullet": 3.0, "HouseMud": 4.5, "Mud": 4.0, "SandHijra": 5.0, "Sand": 5.0, "Soil": 5.0, "Asphalt": 5.0, "Concrete": 5.0, "StationWall": 4.0, "Canopy": 4.0, "Juss": 2.0, "WellStoneA": 2.0, "WellStoneB": 2.0, "WellStoneWet": 2.0, "RahaStone": 0.8,
       "EnamelBlue": 0.8, "ThermosPaint": 0.7, "Tanaka": 0.9, "TrunkPaint": 1.1, "TrunkBand": 1.1, "CratePaint": 1.2, "CoolerPaint": 1.6, "GasPaint": 1.2, "BedPaint": 1.2}
side = lambda q: SIDE.get(q, BIG.get(q, 2.5))


if __name__ == "__main__":
    import time
    out = sys.argv.pop()
    if sys.argv[1] == "write":
        write(sys.argv[2:], out); sys.exit()
    for q in sys.argv[1:]:
        t = time.time(); m = BUILD[q](side(q)); preview(m, 0, f"{out}/{q}.png"); print(q, m["colour"].shape[0], round(time.time() - t, 1), "s, depth", round(m["depth"] * 1000, 1), "mm", ((m["colour"] ** 2.2).mean((0, 1))).round(3), flush=True)
