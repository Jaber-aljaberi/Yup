"""الأثاث والأغراض: what people in Najd actually had in the house, the yard and the roadside shop in the 1970s to 90s.
Everything stands at c (centre of its base), turned by rz, facing local -Y. Names tell the exporter what is solid:
Goods* can be walked through (small things), Furn* cannot.
    python household.py <out.png> [set]      renders the pieces side by side (home, yard, station)."""
import bpy, bmesh, math, os, sys, zlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, worlds as W, cave as K, najdi as N
from mathutils import Vector, Matrix, noise
from worlds import box, cyl, new, join, MUD, WOOD, DARK, IRON, _get
from najdi import cloud, step, JUSS, FRIEZE, whole

R = np.random.default_rng(99)
RED, BLACK, CREAM, SAND_, BROWN = (0.235, 0.020, 0.016), (0.017, 0.014, 0.013), (0.47, 0.41, 0.31), (0.33, 0.17, 0.045), (0.085, 0.045, 0.026)


def quiet(f):
    """Runs without moving on the random numbers the rest of the world is placed with."""
    def g(*a, **k):
        s = W.R.bit_generator.state
        try:
            return f(*a, **k)
        finally:
            W.R.bit_generator.state = s
    return g


# ---------------------------------------------------------------- Materials

def sadu(name, ground, seed, T=1.2, n=1024):
    """السدو: stripes that run the length of the cloth, with triangles (عويرجان), horse teeth (ضروس الخيل) and grains (حبوب)."""
    y, x = np.mgrid[0:n, 0:n].astype(float); r = np.random.default_rng(seed); wob = cloud(n, n, 2.0, seed) * 1.6; v = (y + wob) % n; c = np.zeros((n, n, 3)); c[:] = ground; other = BLACK if ground == RED else RED
    tri = lambda p, s=0.0: np.abs(((x / p + s) % 1) - 0.5) * 2
    at = 0
    def band(h, kind, a, b=None, p=64):
        nonlocal at
        m = (v >= at) & (v < at + h); t = (v - at) / h; c[m] = a
        if kind == "tri":        # two rows of triangles that bite into each other
            c[m & (tri(p) < t)] = b
        elif kind == "dia":      # diamonds, one inside the other
            d = tri(p) + np.abs(t - 0.5) * 2; c[m & (d < 0.92)] = b; c[m & (d < 0.55)] = a; c[m & (d < 0.25)] = CREAM
        elif kind == "teeth":
            c[m & (((x / p) % 1 < 0.5) ^ (t > 0.5))] = b
        elif kind == "grain":
            c[m & ((x / p) % 1 < 0.45) & (np.abs(t - 0.5) < 0.3)] = b
        at += h
    side = [(40, "", ground), (10, "", other), (8, "grain", CREAM, BLACK, 16), (10, "", other), (30, "", ground), (34, "tri", CREAM, other, 64), (8, "", BLACK), (34, "tri", ground, CREAM, 64), (10, "", other), (22, "teeth", BLACK, CREAM, 32), (10, "", other), (44, "", ground), (6, "", CREAM), (6, "", BLACK), (6, "", SAND_)]
    half = sum(q[0] for q in side); mid = n - 2 * half
    for q in side:
        band(*q)
    for h, *q in ((14, "", BLACK), (mid - 28, "dia", ground, BLACK, 128), (14, "", BLACK)):
        band(h, *q)
    for q in side[::-1]:
        band(*q)
    warp = np.abs(((v / 4.0) % 1) - 0.5) * 2; weft = np.abs(((x / 7.0 + 0.5 * (np.floor(v / 4) % 2)) % 1) - 0.5) * 2; c *= (0.80 + 0.32 * warp * (0.5 + 0.5 * weft))[..., None]
    c *= (1 + 0.10 * cloud(n, n, 0.7, seed + 1) + 0.13 * np.repeat(r.normal(size=(n // 4, 1)), 4, 0) * np.ones((1, n)))[..., None]; dust = step(-0.3, 1.9, cloud(n, n, 1.6, seed + 2)) * 0.55; c = c * (1 - dust[..., None]) + np.array((0.20, 0.145, 0.095)) * dust[..., None]
    c = np.clip(c, 0, 1); return K.tile(name, T, warp * 0.0011 + weft * 0.0005 + cloud(n, n, 1.6, seed + 3) * 0.0035, c, 0.04 + 0.0 * warp)


def straw(name="Khous", seed=5, T=0.9, n=1024, a=(0.20, 0.135, 0.065), b=(0.44, 0.335, 0.185)):
    """خوص: plaited palm leaf, for mats, baskets and food covers."""
    y, x = np.mgrid[0:n, 0:n].astype(float); p = 32; i, j = np.floor(x / p), np.floor(y / p); over = (np.floor((i + j) / 2) % 2) > 0; u, v = (x / p) % 1, (y / p) % 1; s = np.where(over, v, u); along = np.where(over, (x / p + j) / 2 % 1, (y / p + i) / 2 % 1)
    h = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1)) * 0.6 + np.sin(along * math.pi) * 0.4; r = np.random.default_rng(seed).random((n // p, n // p)); tone = r[(np.where(over, j, i) % (n // p)).astype(int), (np.where(over, np.floor((i + j) / 4), np.floor((i + j) / 4)) % (n // p)).astype(int)]
    g = cloud(n, n, 0.7, seed); c = K.lerp(a, b, np.clip(0.2 + 0.6 * tone + 0.10 * g, 0, 1)) * (0.35 + 0.65 * h)[..., None]; d = step(0.2, 2.0, cloud(n, n, 1.6, seed + 1)) * 0.35; c = c * (1 - 0.6 * d)[..., None]
    return K.tile(name, T, h * 0.0022 + g * 0.0001, c, 0.16 + 0.06 * tone)


def cotton(name, a, b, seed, T=1.0, n=512):
    """Plain woven cloth, washed many times and dirty at the hem."""
    y, x = np.mgrid[0:n, 0:n].astype(float); w = np.abs((x / 4) % 1 - 0.5) + np.abs((y / 4) % 1 - 0.5); c1, c2 = cloud(n, n, 1.6, seed), cloud(n, n, 0.6, seed + 1)
    return K.tile(name, T, w * 0.0004 + c1 * 0.004, K.lerp(a, b, np.clip(0.55 + 0.25 * c1 + 0.05 * c2 - 0.15 * w, 0, 1)), 0.05 + 0 * w)


def old_paint(name, color, seed, rust=0.5, T=2.5, n=1024, base=(0.16, 0.055, 0.022), gloss=0.42):
    """Enamel on steel or plaster after twenty summers: chalked by the sun, chipped, with stains running down from every chip."""
    c0 = np.array(color); c1, c2, c3 = cloud(n, n, 1.7, seed), cloud(n, n, 1.05, seed + 1), cloud(n, n, 0.6, seed + 2); chip = step(2.05 - rust * 1.1, 2.25 - rust * 1.1, c2 + 0.45 * c1); fr = 1 - step(0.0, 0.35, np.abs(c2 + 0.45 * c1 - (2.0 - rust * 1.1)))
    run = np.zeros((n, n)); s = (chip > 0.5).astype(float); acc = np.zeros(n)
    for k in range(2 * n):                   # each chip bleeds downwards (rows count from the top)
        acc = np.maximum(acc * (1 - 5.0 / n * (1 + 2 * ((np.arange(n) * 7919) % 13) / 13)), s[k % n]); run[k % n] = acc
    run = K.blur(run, 2.0) * (0.55 + 0.45 * np.clip(K.grain(n, 1.0, seed + 3, 14), -1, 1)); chalk = np.clip(0.5 + 0.28 * c1 + 0.05 * c3, 0, 1)
    c = K.lerp(c0 * 0.82, c0 * 0.72 + 0.10, chalk); c = K.lerp((0, 0, 0), (1, 1, 1), np.zeros((n, n))) + c; c = c * (1 - 0.55 * (run * 0.8)[..., None]) + np.array(base) * 0.55 * (run * 0.8)[..., None]
    rc = K.lerp(np.array(base) * 0.45, np.array(base) * 1.55, np.clip(0.5 + 0.3 * c3 + 0.2 * c2, 0, 1)); c = c * (1 - chip[..., None]) + rc * chip[..., None]; c = c * (1 - 0.35 * fr * (1 - chip))[..., None]
    dust = step(0.4, 2.0, cloud(n, n, 1.5, seed + 4)) * 0.35; c = c * (1 - dust[..., None]) + np.array((0.30, 0.205, 0.125)) * dust[..., None]
    return K.tile(name, T, -chip * 0.0012 + chip * c3 * 0.0010 + c3 * 0.00006, c, gloss * (1 - chip) * (1 - 0.5 * chalk) * (1 - dust) + 0.06)


def door_paint(n=1024, asp=1.9, seed=600):
    """نقش الباب النجدي: compass-drawn rosettes, rows of triangles and burnt dots, in madder, ochre, green and black on tamarisk boards."""
    from PIL import Image, ImageDraw
    W_, H_ = int(n * asp), n; k = 2; im = Image.new("RGBA", (W_ * k, H_ * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); q = lambda c: tuple(int(255 * v ** (1 / 2.2)) for v in c) + (255,)
    red, yel, grn, blk, wht = q((0.30, 0.030, 0.018)), q((0.46, 0.27, 0.045)), q((0.035, 0.13, 0.085)), q((0.014, 0.011, 0.010)), q((0.50, 0.44, 0.33)); w, h = W_ * k, H_ * k
    disc = lambda x, y, a, c: d.ellipse((x - a, y - a, x + a, y + a), fill=c); b = h * 0.115
    for y0, s in ((0.02 * h, 1), (0.98 * h, -1)):        # bands of triangles, top and bottom
        d.rectangle((0, min(y0, y0 + s * b * 1.5), w, max(y0, y0 + s * b * 1.5)), fill=blk); m = 14
        for i in range(m):
            x = w * i / m; e = w / m; d.polygon([(x + e * 0.06, y0 + s * b * 0.95), (x + e * 0.94, y0 + s * b * 0.95), (x + e / 2, y0 + s * b * 0.12)], fill=(red, yel)[i % 2]); disc(x + e / 2, y0 + s * b * 0.68, e * 0.09, wht)
        for i in range(m * 3):
            disc(w * (i + 0.5) / m / 3, y0 + s * b * 1.22, h * 0.0085, wht)
    for i in range(3):                                   # three rosettes
        cx, cy, R0 = w * (i + 0.5) / 3, h / 2, h * 0.285; disc(cx, cy, R0, blk); disc(cx, cy, R0 * 0.955, (grn, red, grn)[i]); disc(cx, cy, R0 * 0.80, blk)
        for j in range(24):
            a = 2 * math.pi * j / 24; disc(cx + R0 * 0.875 * math.cos(a), cy + R0 * 0.875 * math.sin(a), R0 * 0.034, wht)
        for ring, (P, r0, c) in enumerate(((8, 0.76, yel), (8, 0.62, (red, grn, red)[i]))):
            for j in range(P):                           # petals: where two arcs of the compass cross
                a = 2 * math.pi * (j + 0.5 * ring) / P; pts = [(t, math.sin(math.pi * t) * 0.17) for t in np.linspace(0, 1, 14)]; pts += [(t, -u) for t, u in pts[::-1]]; d.polygon([(cx + R0 * r0 * (t * math.cos(a) - u * math.sin(a)), cy + R0 * r0 * (t * math.sin(a) + u * math.cos(a))) for t, u in pts], fill=c)
        disc(cx, cy, R0 * 0.13, blk); disc(cx, cy, R0 * 0.075, wht)
    for i in range(1, 3):                                # diamonds between them
        cx, cy = w * i / 3, h / 2
        for sy in (-1, 0, 1):
            e = h * 0.052; y = cy + sy * h * 0.135; d.polygon([(cx - e * 0.7, y), (cx, y - e), (cx + e * 0.7, y), (cx, y + e)], fill=(yel, red, yel)[sy + 1]); disc(cx, y, e * 0.2, blk)
    im = np.asarray(im.resize((n, n), Image.LANCZOS), float) / 255; im = im[::-1]; y, x = np.mgrid[0:n, 0:n] / n
    px_ = np.floor(x * 5); u = x * 5 - px_; g1 = cloud(n, n, 1.0, seed + 1); st = r.random((5, n))[px_.astype(int), (np.arange(n)[None, :] * np.ones((n, 1), int))]; st = K.blur(np.repeat(np.repeat(r.normal(size=(n // 32, n // 2)), 32, 0), 2, 1), 1.0); st = (st - st.mean()) / st.std(); gap = np.clip(1 - np.minimum(u, 1 - u) / 0.018, 0, 1)
    base = K.lerp((0.050, 0.026, 0.013), (0.175, 0.100, 0.052), np.clip(0.45 + 0.20 * st + 0.15 * g1 + 0.12 * (r.random(5)[px_.astype(int)] - 0.5), 0, 1)); worn = 1 - step(0.55, 1.5, 0.75 * cloud(n, n, 1.3, seed + 2) + 0.55 * st * 0.6)
    a = im[..., 3] * worn * 0.94; c = base * (1 - a[..., None]) + np.power(im[..., :3], 2.2) * (0.78 + 0.10 * np.clip(st, -1, 1) + 0.08 * g1)[..., None] * a[..., None]; c *= (1 - 0.88 * gap)[..., None]; dust = step(0.6, 0.0, y) * 0.22; c = c * (1 - dust[..., None]) + np.array((0.28, 0.19, 0.115)) * dust[..., None]
    return K.tile("DoorPaint", 1.0, st * 0.0006 - gap * 0.006 + a * 0.0002, np.clip(c, 0, 1), 0.14 + 0.16 * a)


DOORPAINT = lambda: _get("doorpaint", door_paint)


def painted(w, z0, z1, y):
    """One painted field of a door leaf, facing -Y."""
    bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new((x, y, z)) for x, z in ((0.004, z0), (w - 0.004, z0), (w - 0.004, z1), (0.004, z1))])
    e = max(2, round(w / (z1 - z0) / 0.633)) / 3          # as many rosettes as stay round
    for lp, t in zip(f.loops, ((0, 0), (e, 0), (e, 1), (0, 1))):
        lp[l].uv = t
    o = new("Orn", bm, DOORPAINT()); o["own_uv"] = 1; return o


SADU = lambda i: _get(f"wool{i}", lambda: sadu(f"Sadu{i}", (RED, BLACK)[i], 310 + 10 * i))
KHOUS = lambda: _get("khous", straw)
THOB = lambda: _get("thob", lambda: cotton("ThobCloth", (0.30, 0.26, 0.20), (0.62, 0.58, 0.50), 71))
QUILT = lambda i: _get(f"quilt{i}", lambda: cotton(f"Quilt{i}", *(((0.16, 0.028, 0.022), (0.30, 0.07, 0.05)), ((0.035, 0.060, 0.075), (0.085, 0.13, 0.145)), ((0.19, 0.13, 0.05), (0.36, 0.27, 0.13)))[i], 80 + i))
BISHT = lambda: _get("bisht", lambda: cotton("BishtWool", (0.050, 0.034, 0.023), (0.115, 0.080, 0.055), 91))
SKIN = lambda: _get("qskin", lambda: K.tile("GoatSkin", 0.8, cloud(512, 512, 1.3, 95) * 0.0035, K.lerp((0.030, 0.018, 0.011), (0.13, 0.082, 0.050), np.clip(0.5 + 0.25 * cloud(512, 512, 1.3, 95), 0, 1)), 0.34 + 0.08 * cloud(512, 512, 1.2, 96)))
BRASS = lambda: _get("brass", W._brass)
CLAY = lambda: _get("clay", lambda: W.paint("Clay", (0.30, 0.14, 0.07), 0.25))
CHINA = lambda: _get("china", lambda: M.flat("China", (0.62, 0.59, 0.52), 0.22))
SOOT = lambda: _get("soot", lambda: M.flat("Soot", (0.010, 0.009, 0.008), 0.95))
FLAME = lambda: _get("flame", lambda: M.flat("Flame", (1, 0.5, 0.1), 1, 0, (1.0, 0.42, 0.10), 60))
TIN = lambda: _get("tin", lambda: W.paint("Tin", (0.055, 0.075, 0.06), 0.7))


# ---------------------------------------------------------------- Shapes

def at(o, c, rz=0.0, s=1.0):
    o.data.transform(Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(s, 4)); o.data.update(); return o


def lathe(prof, mat, seg=24, c=(0, 0, 0), sq=1.0):
    bm = bmesh.new(); L = [[bm.verts.new((c[0] + r * math.cos(a), c[1] + r * sq * math.sin(a), c[2] + h)) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)] for r, h in prof]
    for a, b in zip(L, L[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if prof[0][0] > 0.004:
        bm.faces.new(L[0][::-1])
    if prof[-1][0] > 0.004:
        bm.faces.new(L[-1])
    o = whole(new("P", bm, mat, True)); o.data.set_sharp_from_angle(angle=math.radians(48)); return o


def rod(a, b, r, mat, seg=8, r2=None):
    a, b = Vector(a), Vector(b); return whole(cyl("P", a, r, (b - a).length, mat, seg, r2, 1, 0, axis=tuple(b - a)))


def flat(prof, th, mat, bevel=0.004):
    """An outline in x,z with thickness th along y."""
    bm = bmesh.new(); F = [bm.verts.new((x, -th / 2, z)) for x, z in prof]; B = [bm.verts.new((x, th / 2, z)) for x, z in prof]; bm.faces.new(F); bm.faces.new(B[::-1])
    for i in range(len(prof)):
        j = (i + 1) % len(prof); bm.faces.new((F[i], B[i], B[j], F[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    return whole(new("P", bm, mat))


def drape(path, z0, z1, mat, fold=0.035, pitch=0.16, gather=1.0, both=True, seed=0, cell=0.045, rows=14, T=None, sag=0.0, tatter=0.0):
    """Hanging cloth along a path of (x, y). It falls in folds that open towards the hem; gather < 1 pulls the top together."""
    P = [Vector((*p, 0)) for p in path]; L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    n = max(4, round(L[-1] / cell)); r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 3); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); G = []; T = T or K.SIZE.get(mat.name, 1.0); mid = (P[0] + P[-1]) / 2
    for i in range(n + 1):
        s = L[-1] * i / n; k = max(j for j in range(len(P)) if L[j] <= s + 1e-6); k = min(k, len(P) - 2); t = (s - L[k]) / (L[k + 1] - L[k]); p = P[k].lerp(P[k + 1], t); d = (P[k + 1] - P[k]).normalized(); nrm = Vector((d.y, -d.x, 0)); col = []
        hem = r.uniform(0, tatter) if tatter else 0
        for j in range(rows + 1):
            v = j / rows; z = z1 + (z0 + hem - z1) * v; amp = fold * (0.25 + 0.75 * v ** 0.7); w = math.sin(2 * math.pi * s / pitch + ph[0] + 0.9 * math.sin(2 * math.pi * s / (pitch * 3.7) + ph[1])) + 0.35 * math.sin(2 * math.pi * s / (pitch * 0.47) + ph[2] + v * 2)
            q = p + nrm * amp * w; g = gather + (1 - gather) * v; q = mid + (q - mid) * g if gather < 1 else q; z -= sag * math.sin(math.pi * i / n) * (1 - 0.6 * v)
            col.append((bm.verts.new((q.x, q.y, z)), (z / T if rows > 1 else 0, s / T)))
        G.append(col)
    for i in range(n):
        for j in range(rows):
            q = (G[i][j], G[i][j + 1], G[i + 1][j + 1], G[i + 1][j]); f = bm.faces.new([a for a, _ in q]); f.smooth = True
            for lp, (_, t) in zip(f.loops, q):
                lp[uv].uv = t
    if both:
        g = bmesh.ops.duplicate(bm, geom=list(bm.faces) + list(bm.verts) + list(bm.edges)); fs = [f for f in g["geom"] if isinstance(f, bmesh.types.BMFace)]; bmesh.ops.reverse_faces(bm, faces=fs); bm.normal_update()
        for v in {v for f in fs for v in f.verts}:
            v.co += v.normal * 0.004
    o = whole(new("P", bm, mat)); o["own_uv"] = 1; return o


def uvs(o):
    """Box-mapped picture coordinates for a piece that will be joined to one that has its own."""
    import export_worlds as X
    X.TILE.update(K.SIZE); X.box_uv(o); o["own_uv"] = 1; return o


def group(parts, name, c=(0, 0, 0), rz=0.0, s=1.0):
    """Joins a piece at the origin, mapped before it is moved, and puts it where it belongs."""
    for p in parts:
        if not p.get("own_uv"):
            uvs(p)
    o = join(parts, name); o["own_uv"] = 1; whole(o); return at(o, c, rz, s)


# ---------------------------------------------------------------- القهوة

def mibkhara(c, rz=0.3, s=1.0):
    """مبخرة: the square Najdi incense burner, wood with brass sheet and mirrors on it."""
    w = WOOD(); o = [box("P", (0, 0, 0), (0.13, 0.13, 0.02), w, 0, 0, 0.003), box("P", (0, 0, 0.02), (0.11, 0.11, 0.09), w, 0, 0, 0.003, taper=0.42), box("P", (0, 0, 0.11), (0.065, 0.065, 0.02), BRASS(), 0, 0, 0.002)]
    bm = bmesh.new(); A = [bm.verts.new((x * 0.034, y * 0.034, 0.13)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; B = [bm.verts.new((x * 0.066, y * 0.066, 0.20)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; I = [bm.verts.new((x * 0.050, y * 0.050, 0.195)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((A[i], A[j], B[j], B[i])); bm.faces.new((B[i], B[j], I[j], I[i]))
    bm.faces.new(I); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o.append(whole(new("P", bm, BRASS())))
    o += [box("P", (x * 0.058, y * 0.058, 0.195), (0.014, 0.014, 0.035), w, 0, 0, 0.002) for x in (-1, 1) for y in (-1, 1)] + [cyl("P", (R.uniform(-0.02, 0.02), R.uniform(-0.02, 0.02), 0.194), 0.012, 0.014, SOOT(), 6) for _ in range(5)]
    return group(o, "Goods", c, rz, s)


def mihmas(c, rz=0.0):
    """محماس: the long iron pan the beans are roasted in, and its stirrer."""
    o = [lathe([(0.02, 0.035), (0.10, 0.042), (0.125, 0.075), (0.120, 0.075), (0.095, 0.050), (0.004, 0.044)], IRON(), 20), rod((0.12, 0, 0.066), (0.62, 0, 0.10), 0.007, IRON()), lathe([(0.004, 0), (0.018, 0.004), (0.004, 0.012)], IRON(), 10, (0.62, 0, 0.095)), rod((0.03, 0.05, 0.07), (0.50, 0.16, 0.03), 0.005, IRON())]
    o += [cyl("P", (R.uniform(-0.06, 0.06), R.uniform(-0.06, 0.06), 0.046), 0.006, 0.006, SOOT(), 5) for _ in range(24)]; return group(o, "Goods", c, rz)


def mubarrad(c, rz=0.0):
    """مبرد: the wooden scoop where the roasted beans cool."""
    return group([box("P", (0, 0, 0), (0.42, 0.17, 0.022), WOOD(), 0, 0.002, 0.006), box("P", (0, 0.08, 0.01), (0.40, 0.018, 0.05), WOOD(), 0, 0, 0.005), box("P", (0, -0.08, 0.01), (0.40, 0.018, 0.05), WOOD(), 0, 0, 0.005), box("P", (-0.20, 0, 0.01), (0.018, 0.17, 0.05), WOOD(), 0, 0, 0.005), box("P", (0.30, 0, 0.004), (0.20, 0.045, 0.02), WOOD(), 0, 0, 0.007)], "Goods", c, rz)


def cup(c, s=1.0):
    """فنجال."""
    return lathe([(0.012 * s, 0), (0.014 * s, 0.006 * s), (0.030 * s, 0.045 * s), (0.028 * s, 0.045 * s), (0.010 * s, 0.010 * s), (0.003, 0.010 * s)], CHINA(), 14, c)


def tray(c, rz=0.0, cups=5, dates=True):
    """صينية: a hammered tray with cups on it and what is left of the dates."""
    o = [lathe([(0.24, 0), (0.27, 0.010), (0.285, 0.032), (0.279, 0.032), (0.262, 0.014), (0.004, 0.006)], BRASS(), 36)] + [cup((0.13 * math.cos(a), 0.13 * math.sin(a), 0.008)) for a in np.linspace(0.4, 3.9, cups)]
    if cups:                 # one lies on its side
        q = cup((0, 0, 0)); q.data.transform(Matrix.Translation((0.06, -0.14, 0.036)) @ Matrix.Rotation(1.5, 4, "Y")); o.append(q)
    if dates:
        o.append(lathe([(0.05, 0.008), (0.085, 0.035), (0.080, 0.035), (0.045, 0.014), (0.003, 0.014)], CLAY(), 20, (-0.02, 0.02, 0)))
        for _ in range(9):
            q = lathe([(0.003, -0.018), (0.010, -0.008), (0.011, 0.006), (0.003, 0.018)], SKIN(), 7); q.data.transform(Matrix.Translation((-0.02 + R.uniform(-0.05, 0.05), 0.02 + R.uniform(-0.05, 0.05), 0.030)) @ Matrix.Rotation(R.uniform(0, 3), 4, "Z") @ Matrix.Rotation(1.5, 4, "X")); o.append(q)
    return group(o, "Goods", c, rz)


def bellows(c, rz=0.0):
    """منفاخ: two boards, leather between them, a brass nose."""
    pear = lambda k: [(0.115 * k * math.sin(t) * (1 - 0.34 * math.cos(t)), -0.19 * k * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    a, b, m = flat(pear(1), 0.014, WOOD()), flat(pear(1), 0.014, WOOD()), flat(pear(0.93), 0.05, SKIN(), 0.01)
    a.data.transform(Matrix.Translation((0, -0.032, 0))); b.data.transform(Matrix.Translation((0, 0.032, 0))); o = [a, b, m, rod((0, 0, 0.17), (0, 0, 0.34), 0.016, BRASS(), 10, 0.008), rod((0, -0.032, -0.18), (0, -0.032, -0.30), 0.012, WOOD()), rod((0, 0.032, -0.18), (0, 0.032, -0.30), 0.012, WOOD())]
    q = join([uvs(p) for p in o], "Goods"); q["own_uv"] = 1; q.data.transform(Matrix.Translation((0, 0, 0.05)) @ Matrix.Rotation(math.pi / 2, 4, "X")); return at(q, c, rz)


def kamar(c, rz=0.0, w=2.3, h=2.05, cols=4):
    """الكمار: the plastered coffee wall. Gypsum frame, pointed niches, stepped teeth; pots, cups and boxes in it."""
    j, d = JUSS(), 0.30; o = [box("P", (0, d / 2 - 0.03, 0), (w, 0.06, h), MUD(), 0.4, 0.004, 0), box("P", (0, 0, 0), (w + 0.10, d + 0.06, 0.42), j, 0.4, 0.010, 0.02)]; zs = (0.42, 0.90, 1.34); cw = (w - 0.10) / cols
    for z in (*zs[1:], 1.76):
        o.append(box("P", (0, 0, z - 0.055), (w, d, 0.055), j, 0.4, 0.004, 0.008))
    for i in range(cols + 1):
        o.append(box("P", (-w / 2 + 0.05 + i * cw, 0, 0.40), (0.085, d, 1.38), j, 0.4, 0.004, 0.008))
    for k, z in enumerate(zs):
        top = (0.90, 1.34, 1.76)[k] - 0.05
        for i in range(cols):        # the corners of every niche are filled so that it ends in a point
            x = -w / 2 + 0.05 + (i + 0.5) * cw; q = cw / 2 - 0.03
            for s in (-1, 1):
                p = flat([(s * q, -0.17), (s * q, 0.01), (0, 0.01), (s * q * 0.42, -0.050), (s * q * 0.46, -0.085), (s * q * 0.80, -0.115)], d * 0.55, j, 0.004); p.data.transform(Matrix.Translation((x, -d * 0.22, top))); o.append(p)
    o.append(box("P", (0, -0.01, 1.76), (w + 0.08, d + 0.04, 0.26), j, 0.4, 0.004, 0.012))
    for i in range(7):
        x = (i - 3) * w / 7; s = w / 7 * 0.46; o.append(flat([(x + a * s, 2.0 + b) for a, b in ((-1, 0), (-1, 0.05), (-0.62, 0.05), (-0.62, 0.11), (-0.26, 0.11), (0, 0.19), (0.26, 0.11), (0.62, 0.11), (0.62, 0.05), (1, 0.05), (1, 0))], 0.11, j, 0.006))
    bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); f = bm.faces.new([bm.verts.new((x, -d / 2 - 0.036, z)) for x, z in ((-w / 2, 1.79), (w / 2, 1.79), (w / 2, 1.99), (-w / 2, 1.99))])
    for lp, t in zip(f.loops, ((0, 0), (w / 1.0, 0), (w / 1.0, 1), (0, 1))):
        lp[l].uv = t
    q = new("P", bm, FRIEZE()); q["own_uv"] = 1; whole(q); group([q], "Trim", c, rz)
    T = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z"); pt = lambda x, z, y=-0.02: tuple(T @ Vector((x, y, z)))
    for k, z in enumerate(zs):
        for i in range(cols):
            x = -w / 2 + 0.05 + (i + 0.5) * cw; u = R.random()
            if k == 2 and u < 0.75:
                D = W.dallah(pt(x, z), R.uniform(0.62, 0.92)); D["whole"] = 0
            elif k == 1 and u < 0.7:
                group([cup((R.uniform(-0.01, 0.01) + (n - 1.5) * 0.085, R.uniform(-0.03, 0.03), 0)) for n in range(4)] + ([cup(((n - 1) * 0.085, 0, 0.045)) for n in range(3)] if u < 0.35 else []), "Goods", pt(x, z), rz)
            elif u < 0.35:
                mibkhara(pt(x, z), rz + 0.2, 0.95)
            elif u < 0.7:
                group([lathe([(0.05, 0), (0.085, 0.05), (0.09, 0.11), (0.05, 0.17), (0.055, 0.20), (0.045, 0.20), (0.03, 0.15)], (CLAY(), BRASS(), TIN())[int(R.integers(3))], 18)], "Goods", pt(x, z), rz)
            elif u < 0.88:
                group([box("P", (0, 0, 0), (0.20, 0.13, 0.12), WOOD(), 0, 0.002, 0.005), box("P", (0, 0, 0.12), (0.21, 0.14, 0.025), WOOD(), 0, 0.001, 0.005), box("P", (0, -0.066, 0.05), (0.03, 0.006, 0.05), BRASS(), 0, 0, 0.001)], "Goods", pt(x, z), rz)
    return group(o, "Furn", c, rz)


# ---------------------------------------------------------------- المجلس والبيت

def rug(c, w, l, rz=0.0, kind=0, fringe=True):
    """A sadu rug, l long in local x, lying the way cloth lies, with plaited ends."""
    m = SADU(kind); T = K.SIZE[m.name]; nx, ny = max(4, round(l / 0.16)), max(3, round(w / 0.16)); s = R.uniform(0, 50); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); f = lambda x, y: 0.014 + 0.012 * noise.noise(Vector((x * 1.5 + s, y * 1.5, 0))) + 0.008 * noise.noise(Vector((x * 5 + s, y * 5, 3)))
    G = [[(bm.verts.new((x, y, (0.012 if i in (0, nx) or j in (0, ny) else f(x, y) + 0.018))), (x / T, (y + w / 2) * round(max(1, w / T)) / w)) for i, x in enumerate(np.linspace(-l / 2, l / 2, nx + 1))] for j, y in enumerate(np.linspace(-w / 2, w / 2, ny + 1))]
    for j in range(ny):
        for i in range(nx):
            q = (G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]); a = bm.faces.new([v for v, _ in q]); a.smooth = True
            for lp, (_, t) in zip(a.loops, q):
                lp[uv].uv = t
    o = new("P", bm, m); o["own_uv"] = 1; parts = [o]
    if fringe:
        bm = bmesh.new()
        for e in (-1, 1):
            for y in np.arange(-w / 2 + 0.015, w / 2, 0.034):
                d, g = R.uniform(-0.02, 0.02), R.uniform(0.07, 0.12); bm.faces.new([bm.verts.new(p) for p in ((e * l / 2, y - 0.006, 0.006), (e * l / 2, y + 0.006, 0.006), (e * (l / 2 + g), y + d + 0.004, 0.004), (e * (l / 2 + g), y + d - 0.004, 0.004))][::e])
        parts.append(new("P", bm, THOB()))
    return group(parts, "Rug", c, rz)


def seat(c, l, rz=0.0, kind=0, arms=True):
    """جلسة: a cotton mattress along the wall in a sadu cover, back cushions behind it, and مراكي to lean on."""
    o = [pillow((l, 0.72, 0.15), SADU(kind), 0.10)]; n = max(1, round(l / 0.72))
    for i in range(n):
        q = pillow((l / n - 0.04, 0.15, 0.40), QUILT(0) if kind else SADU(1), 0.05); q.data.transform(Matrix.Translation((-l / 2 + (i + 0.5) * l / n, 0.27, 0.13)) @ Matrix.Rotation(-0.16 + R.uniform(-0.05, 0.05), 4, "X") @ Matrix.Rotation(R.uniform(-0.05, 0.05), 4, "Z")); o.append(q)
    if arms:
        for i in range(max(1, round(l / 1.6))):
            q = pillow((0.27, 0.46, 0.27), SADU(1 - kind), 0.05); q.data.transform(Matrix.Translation((-l / 2 + (i + 1) * l / (max(1, round(l / 1.6)) + 1), -0.02, 0.145)) @ Matrix.Rotation(R.uniform(-0.12, 0.12), 4, "Z")); o.append(q)
    return group(o, "Furn", c, rz)


def pillow(size, mat, puff):
    """Stuffed cloth: full in the middle, tight at the seams."""
    n = [max(3, min(14, round(s / 0.14))) for s in size]; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for ax in range(3):
        for i in range(1, n[ax]):
            no = [0, 0, 0]; no[ax] = 1; co = [0, 0, 0]; co[ax] = i / n[ax] * 2 - 1; bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
    s = R.uniform(0, 99)
    for v in bm.verts:
        x, y, z = v.co; k = [1 - abs(q) ** 4 for q in (x, y, z)]; thin = min(size); r = 0.34 * thin; e = Vector((x * size[0] / 2, y * size[1] / 2, z * size[2] / 2)); inner = Vector([max(-(h / 2 - r), min(h / 2 - r, q)) for h, q in zip(size, e)]); d = e - inner; d = d.normalized() * r if d.length > 1e-6 else d; p = inner + d
        ax = size.index(thin); f = 1
        for i in range(3):
            if i != ax:
                f *= k[i] ** 0.6
        p[ax] *= 1 - puff * 1.6 + puff * 3.2 * f; p += Vector((1, 1, 1)) * 0.010 * noise.noise(p * 5 + Vector((s, 0, 0))); p.z += size[2] / 2; v.co = p
    return whole(new("P", bm, mat, True))


def column(c, h, girder=0.0, rz=0.0):
    """سارية: stone drums plastered with gypsum, a stepped capital, and the tamarisk girder it carries (length, along local x)."""
    j = JUSS(); o = [lathe([(0.27, -0.05), (0.27, 0.16), (0.235, 0.20), (0.215, h * 0.5), (0.205, h - 0.52), (0.235, h - 0.50), (0.235, h - 0.45), (0.205, h - 0.43), (0.205, h - 0.36)], j, 22), box("P", (0, 0, h - 0.37), (0.50, 0.44, 0.13), j, 0.2, 0.006, 0.02), box("P", (0, 0, h - 0.25), (0.86, 0.40, 0.13), j, 0.2, 0.006, 0.02), box("P", (0, 0, h - 0.13), (1.25, 0.36, 0.13), WOOD(), 0.2, 0.004, 0.015)]
    if girder:
        o.append(whole(cyl("P", (-girder / 2, 0, h + 0.09), 0.115, girder, WOOD(), 12, 0.10, 14, 0.03, axis=(1, 0, 0))))
    return group(o, "Column", c, rz)


def chest(c, rz=0.0, s=1.0):
    """صندوق مبيّت: teak from India by way of the Gulf, brass studs in circles, drawers under it."""
    w = _get("chestwood", lambda: W.wood("ChestWood", (0.040, 0.014, 0.008), (0.125, 0.045, 0.022), "x")); b = BRASS()
    o = [box("P", (0, 0, 0.09), (1.15, 0.52, 0.50), w, 0, 0.002, 0.008), box("P", (0, -0.005, 0.60), (1.21, 0.56, 0.05), w, 0, 0.002, 0.012), box("P", (0, 0, 0), (1.21, 0.55, 0.09), w, 0, 0.002, 0.008)] + [box("P", (x, -0.262, 0.115), (0.35, 0.012, 0.13), w, 0, 0, 0.004) for x in (-0.37, 0, 0.37)]
    dot = lambda x, z, r=0.011: o.append(lathe([(r, 0), (r * 0.8, r * 0.5), (0.003, r * 0.8)], b, 7)) or o[-1].data.transform(Matrix.Translation((x, -0.262, z)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    for x in (-0.37, 0, 0.37):
        dot(x, 0.18, 0.018)
        for q, r in ((8, 0.065), (14, 0.115)):
            for i in range(q):
                a = 2 * math.pi * i / q; dot(x + r * math.cos(a), 0.425 + r * math.sin(a), 0.009)
        dot(x, 0.425, 0.020)
    for x in np.linspace(-0.54, 0.54, 25):
        dot(x, 0.275, 0.008); dot(x, 0.565, 0.008)
    o += [box("P", (0, -0.27, 0.50), (0.09, 0.012, 0.16), b, 0, 0, 0.004)] + [box("P", (sx * 0.565, -0.262, z), (0.05, 0.012, 0.07), b, 0, 0, 0.004) for sx in (-1, 1) for z in (0.10, 0.51)]; return group(o, "Furn", c, rz, s)


def qirba(c, rz=0.0):
    """قربة: a goatskin of water slung from three poles, a bowl under it."""
    o = [rod((0.62 * math.cos(a), 0.62 * math.sin(a), 0), (-0.05 * math.cos(a), -0.05 * math.sin(a), 1.55), 0.026, WOOD(), 8, 0.020) for a in (0.5, 2.6, 4.7)]; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1)
    for v in bm.verts:           # the skin of a goat, legs tied, neck for a spout
        x, y, z = v.co; k = 1 - 0.35 * max(0, x); v.co = Vector((x * 0.40 + 0.0, y * 0.17 * k, z * (0.22 if z < 0 else 0.13) * k - 0.10 * (1 - x * x))) + Vector((1, 1, 1)) * 0.016 * noise.noise(Vector((x, y, z)) * 4)
    q = whole(new("P", bm, SKIN(), True)); q.data.transform(Matrix.Translation((0, 0, 0.92)) @ Matrix.Rotation(0.16, 4, "Y")); o.append(q)
    o += [rod((sx * 0.30, sy * 0.05, 0.96), (sx * 0.02, 0, 1.48), 0.006, SADU(1), 5) for sx in (-1, 1) for sy in (-1, 1)] + [rod((0.37, 0, 0.84), (0.50, 0, 0.72), 0.040, SKIN(), 9, 0.018), rod((0.45, 0, 0.77), (0.45, 0, 0.75), 0.034, SADU(0), 9)]
    o.append(lathe([(0.06, 0), (0.13, 0.03), (0.17, 0.10), (0.163, 0.10), (0.12, 0.04), (0.003, 0.025)], BRASS(), 22, (0.50, 0, 0))); return group(o, "Furn", c, rz)


def shaddad(c, rz=0.0):
    """شداد: the riding saddle, two wooden crosses with polished horns, a sheepskin over it, tassels hanging."""
    o = []
    for x in (-0.21, 0.21):
        o += [rod((x, -0.26, 0), (x * 0.9, 0.07, 0.42), 0.024, WOOD()), rod((x, 0.26, 0), (x * 0.9, -0.07, 0.42), 0.024, WOOD()), lathe([(0.030, 0), (0.026, 0.08), (0.020, 0.17), (0.034, 0.22), (0.022, 0.255), (0.004, 0.265)], WOOD(), 12, (x * 0.9, 0, 0.36))]
    o += [rod((-0.26, y, 0.05), (0.26, y, 0.05), 0.02, WOOD()) for y in (-0.23, 0.23)]; q = pillow((0.40, 0.52, 0.09), SADU(0), 0.06); q.data.transform(Matrix.Translation((0, 0, 0.30))); o.append(q)
    for s in (-1, 1):
        for i in range(9):
            x = -0.18 + i * 0.045; o.append(rod((x, s * 0.25, 0.32), (x + R.uniform(-0.01, 0.01), s * 0.29, 0.02 + R.uniform(0, 0.05)), 0.007, (SADU(0), SADU(1), THOB())[i % 3], 5, 0.011))
    return group(o, "Furn", c, rz)


def khurj(c, rz=0.0):
    """خرج: the double saddlebag, hung on two pegs. c is on the wall, at the pegs."""
    o = [drape([(-0.36, -0.05), (0.36, -0.05)], -0.62, 0.0, SADU(0), 0.012, 0.4, rows=8)]
    for s in (-1, 1):
        q = pillow((0.33, 0.13, 0.38), SADU(1), 0.06); q.data.transform(Matrix.Translation((s * 0.18, -0.09, -0.62))); o.append(q); o.append(rod((s * 0.30, 0.02, 0.02), (s * 0.30, -0.13, 0.05), 0.016, WOOD()))
        for i in range(8):
            x = s * 0.18 + (i - 3.5) * 0.042; o.append(rod((x, -0.10, -0.61), (x + R.uniform(-0.01, 0.01), -0.10, -0.86 + R.uniform(0, 0.05)), 0.005, (SADU(0), THOB(), QUILT(2))[i % 3], 5, 0.012))
    return group(o, "Goods", c, rz)


def zabeel(c, s=1.0, rz=0.0, full=None):
    """زبيل: a palm-leaf basket with two rope ears."""
    o = [lathe([(0.17, 0), (0.24, 0.10), (0.27, 0.26), (0.285, 0.30), (0.272, 0.30), (0.25, 0.24), (0.21, 0.08), (0.003, 0.03)], KHOUS(), 24)]
    for k in (-1, 1):
        P = [(k * 0.275 * math.cos(a), 0.275 * math.sin(a) * 1.0, 0.29 + 0.13 * math.sin((a + 0.6) / 1.2 * math.pi)) for a in np.linspace(-0.6, 0.6, 7)]; o += [rod(a, b, 0.011, KHOUS(), 6) for a, b in zip(P, P[1:])]
    if full == "dates":
        o.append(lathe([(0.25, 0.23), (0.20, 0.27), (0.10, 0.30), (0.003, 0.31)], SKIN(), 20))
    elif full == "wool":
        for i in range(6):
            q = pillow((0.17, 0.17, 0.15), (THOB(), SADU(1), BISHT())[i % 3], 0.05); q.data.transform(Matrix.Translation((0.12 * math.cos(i * 1.1), 0.12 * math.sin(i * 1.1), 0.18 + 0.03 * (i % 3)))); o.append(q)
    return group(o, "Goods", c, rz, s)


def food_cover(c, rz=0.0, r=0.36, wall=True):
    """مكبّة / سفرة: plaited in rings of dyed leaf. On the wall it hangs from c (its centre)."""
    m = [KHOUS(), QUILT(0), KHOUS(), QUILT(1), KHOUS(), QUILT(0), KHOUS()]; e = np.linspace(1, 0.0, len(m) + 1) * r; o = []
    for k, (a, b) in enumerate(zip(e, e[1:])):
        h = lambda q: 0.10 * (1 - (q / r) ** 2) ** 1.0; o.append(lathe([(a, h(a) - 0.006), (a, h(a)), (b if b > 0.004 else 0.0041, h(b))], m[k], 30))
    q = join([uvs(p) for p in o], "Goods"); q["own_uv"] = 1
    if wall:
        q.data.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    return at(whole(q), c, rz)


def quern(c, rz=0.0):
    """الرحى: two stones, a peg to turn the upper one, flour that never got swept."""
    s = _get("rahastone", lambda: K.tile("RahaStone", 0.8, cloud(512, 512, 0.9, 120) * 0.0022, K.lerp((0.085, 0.075, 0.065), (0.26, 0.235, 0.20), np.clip(0.5 + 0.25 * cloud(512, 512, 1.2, 121), 0, 1)), 0.08 + 0 * cloud(512, 512, 1.2, 121)))
    o = [lathe([(0.25, 0), (0.255, 0.09), (0.24, 0.10)], s, 28), lathe([(0.235, 0.105), (0.24, 0.17), (0.21, 0.19), (0.05, 0.195), (0.04, 0.15), (0.003, 0.15)], s, 28), rod((0.17, 0, 0.18), (0.17, 0, 0.35), 0.018, WOOD()), lathe([(0.45, 0.004), (0.40, 0.010), (0.003, 0.014)], KHOUS(), 28)]
    return group(o, "Furn", c, rz)


def bedding(c, rz=0.0, n=6):
    """المطارح: the day's stack of quilts and mattresses against the wall."""
    o = []; z = 0
    for i in range(n):
        h = R.uniform(0.09, 0.14); q = pillow((1.05 + R.uniform(-0.05, 0.05), 0.58 + R.uniform(-0.04, 0.03), h), (QUILT(i % 3), SADU(1), QUILT((i + 1) % 3), THOB())[i % 4], 0.10); q.data.transform(Matrix.Translation((R.uniform(-0.03, 0.03), R.uniform(-0.02, 0.02), z)) @ Matrix.Rotation(R.uniform(-0.04, 0.04), 4, "Z")); z += h * 0.86; o.append(q)
    return group(o, "Furn", c, rz)


def mat(c, w, l, rz=0.0):
    """حصير."""
    o = box("P", (0, 0, 0), (l, w, 0.012), KHOUS(), 0.25, 0.006, 0.0); return group([o], "Rug", c, rz)


def garment(c, rz=0.0, kind="thob", h=1.35, s=1.0):
    """What a person left on a peg. From the corner of the eye it is a person."""
    size = s; m = {"thob": THOB, "bisht": BISHT, "dress": lambda: QUILT(0)}[kind](); w = 0.38 if kind == "bisht" else 0.30; pts = [(w * math.cos(a), -0.11 + 0.10 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 9)]
    o = [drape(pts, -h, 0.0, m, 0.045, 0.15, 0.42, seed=int(R.integers(99)), rows=16, tatter=0.012, cell=0.026), rod((0, 0.05, 0.0), (0, -0.14, 0.05), 0.016, WOOD())]
    for s in (-1, 1):            # sleeves
        q = drape([(s * 0.02, -0.11), (s * 0.16, -0.15), (s * 0.20, -0.09)][::s], -0.72, -0.07, m, 0.015, 0.10, 0.65, seed=3 + s, rows=9); q.data.transform(Matrix.Translation((s * 0.10, 0, 0)) @ Matrix.Rotation(-s * 0.13, 4, "Y")); o.append(q)
    return group(o, "Goods", c, rz, size)


def niche(c, rz=0.0, w=0.44, h=0.66, lamp=False):
    """روزنة: a pointed hollow in the wall with a gypsum lip. c is on the wall, at the sill."""
    pts = lambda k: [(-w / 2 * k, 0), (w / 2 * k, 0), (w / 2 * k, h * 0.62), (w * 0.26 * k, h * 0.74), (0, h * (1 + 0.12 * (k - 1) * 4)), (-w * 0.26 * k, h * 0.74), (-w / 2 * k, h * 0.62)]
    bm = bmesh.new(); A = [bm.verts.new((x, -0.045, z)) for x, z in pts(1)]; B = [bm.verts.new((x, -0.045, z)) for x, z in pts(1.28)]; O = [bm.verts.new((x, 0.02, z)) for x, z in pts(1.32)]; I = [bm.verts.new((x, 0.004, z)) for x, z in pts(0.97)]; n = len(A)
    for p, q in ((A, B), (B, O), (I, A)):
        for i in range(n):
            j = (i + 1) % n; bm.faces.new((p[i], p[j], q[j], q[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); f = bm.faces.new(I); f.material_index = 1; bm.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
    q = whole(new("P", bm, JUSS())); q.data.materials.append(_get("nichemud", lambda: M.flat("NicheMud", (0.050, 0.033, 0.021), 1))); o = [q, box("P", (0, -0.06, -0.05), (w * 1.35, 0.14, 0.05), JUSS(), 0, 0.004, 0.012)]
    if lamp:                     # سراج: oil, a wick, a tongue of soot above it
        o += [lathe([(0.03, 0), (0.05, 0.02), (0.045, 0.045), (0.02, 0.05)], CLAY(), 14, (0, -0.07, 0.0)), rod((0.03, -0.07, 0.04), (0.075, -0.075, 0.055), 0.012, CLAY(), 7)]
    return group(o, "Trim", c, rz)


# ---------------------------------------------------------------- أغراض ذاك الوقت
# The village stopped in the last weeks of 1397 (winter 1977) and never had mains power: whatever speaks or burns in it
# runs on dry batteries or kerosene. The station went on until 1418 (winter 1997).

def arabic_fonts():
    return os.path.join(W.FONTS, "lalezar.ttf"), os.path.join(W.FONTS, "aref-ruqaa.ttf")


def picture(name, page, w, h, rough=0.9, curl=0.0, n=8):
    """A printed sheet lying on its back, w by h, its picture the right way up for whoever stands at -y."""
    m = _get(name, lambda: M.decal(name, M.np_image(name, page()), rough)); bm = bmesh.new(); l = bm.loops.layers.uv.new("UVMap"); k = n if curl else 1
    z = lambda u, v: curl * (0.5 * math.sin(u * 7.1 + v * 2.3) + 0.5 * math.sin(v * 5.3 + 1.1) + 1.6 * max(0, u - 0.8) / 0.2 * v + 1.0); V = [[bm.verts.new(((i / k - 0.5) * w, (j / k - 0.5) * h, z(i / k, j / k) if curl else 0)) for i in range(k + 1)] for j in range(k + 1)]
    for j in range(k):
        for i in range(k):
            q = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for lp, (x, y) in zip(q.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[l].uv = (x / k, y / k)
    o = whole(new("P", bm, m, True)); o["own_uv"] = 1; return o


def hang(o, z=0.0):
    """Turns a sheet up against the wall behind it."""
    o.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")); return o


def sheet(w, h, tone, seed=1):
    """Old paper: yellow at the edges, a damp stain, two folds."""
    from PIL import Image, ImageDraw
    r = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h); a = np.ones((h, w, 3)) * np.array(tone) * (0.72 + 0.28 * np.clip(e * 9, 0, 1))[..., None]
    a *= (1 - 0.16 * np.exp(-((np.hypot(x - w * 0.78, y - h * 0.7) / (0.17 * w) - 1) / 0.06) ** 2))[..., None]
    for p in (0.5,):
        a *= (1 - 0.25 * np.exp(-((y - h * p) / 2.0) ** 2))[..., None]
    a *= 1 + r.normal(0, 0.025, (h, w, 1)); im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); return im, ImageDraw.Draw(im)


def words(d, x, y, t, font, px, fill, anchor="rm"):
    from PIL import ImageFont
    d.text((x, y), t, font=ImageFont.truetype(font, px), fill=fill, anchor=anchor, direction="rtl", language="ar")


def columns(d, x0, x1, y0, y1, n, font, px, fill, text, seed=0):
    """Fills n columns with running text, right to left."""
    from PIL import ImageFont
    f = ImageFont.truetype(font, px); w = (x1 - x0) / n; ws = text.split(); k = seed
    for c in range(n):
        r = x1 - c * w - 6; y = y0
        while y < y1:
            line = ws[k % len(ws)]; k += 1
            while d.textlength(line + " " + ws[k % len(ws)], font=f, direction="rtl", language="ar") < w - 14:
                line += " " + ws[k % len(ws)]; k += 1
            d.text((r, y), line, font=f, fill=fill, anchor="rm", direction="rtl", language="ar"); y += px * 1.25
        if c:
            d.line((x1 - c * w, y0 - 8, x1 - c * w, y1 - 8), fill=fill, width=1)


BODY = "وأفاد مراسلنا أن الأهالي في الهجر والقرى ينتظرون موسم المطر بعد سنتين من انحباسه وقد وصلت سيارات الماء إلى أكثر من موضع وذكر مصدر أن الطريق الجديد يصل قبل نهاية العام وأن الآبار القديمة ما زالت تسقي النخل"


def page_1397():
    """بريد البادية (an invented paper), Shawwal 1397: what really was in the news in the autumn of 1977."""
    W0, H0 = 1024, 720; im, d = sheet(W0, H0, (0.80, 0.70, 0.50), 3); big, hand = arabic_fonts(); k = (38, 33, 28)
    words(d, W0 - 40, 62, "بريد البادية", hand, 92, k); words(d, 40, 40, "شوال ١٣٩٧هـ", hand, 30, k, "lm"); words(d, 40, 82, "الثمن نصف ريال", hand, 26, k, "lm"); d.line((30, 122, W0 - 30, 122), fill=k, width=5); d.line((30, 131, W0 - 30, 131), fill=k, width=1)
    words(d, W0 - 40, 176, "أصوات أهل الأرض في طريقها إلى النجوم", big, 58, k); words(d, W0 - 40, 236, "أسطوانة عليها سلام بخمس وخمسين لغة والعربية منها", hand, 34, k)
    d.rectangle((40, 268, 380, 498), fill=(70, 62, 52)); [d.ellipse((210 - q, 383 - q, 210 + q, 383 + q), outline=(188, 168, 122) if q % 12 else (120, 104, 76), width=2) for q in range(18, 104, 5)]; d.ellipse((198, 371, 222, 395), fill=(188, 168, 122))
    columns(d, 400, W0 - 34, 282, 500, 3, hand, 19, (62, 54, 45), BODY); d.line((30, 516, W0 - 30, 516), fill=k, width=2)
    words(d, W0 - 40, 548, "الهلال بطل أول دوري ممتاز", big, 36, k); columns(d, 530, W0 - 34, 586, 706, 2, hand, 18, (62, 54, 45), BODY, 17); words(d, 490, 548, "ضاع بعير أوضح", big, 34, k); columns(d, 40, 500, 586, 706, 2, hand, 18, (62, 54, 45), BODY, 9)
    return np.asarray(im, np.float32) / 255


def page_1398():
    """A cutting from the same paper, Safar 1398: the only lines ever printed about the village."""
    W0, H0 = 640, 520; im, d = sheet(W0, H0, (0.74, 0.62, 0.42), 8); big, hand = arabic_fonts(); k = (40, 34, 28)
    words(d, W0 - 34, 40, "بريد البادية   صفر ١٣٩٨هـ", hand, 28, k); d.line((26, 66, W0 - 26, 66), fill=k, width=2); words(d, W0 / 2, 122, "هجرة لا ترد", big, 88, k, "mm"); columns(d, 26, W0 - 26, 196, 470, 2, hand, 25, (62, 54, 45), "وصل سائق سيارة الماء إلى هجرة الصمّة طرف الصمّان فوجد الأبواب مسدودة بالطين ولم يرد عليه أحد وعثر على الطريق على طفل في السابعة لا يتكلم")
    d.line((150, 168, 494, 164), fill=(150, 30, 20), width=6); return np.asarray(im, np.float32) / 255


def page_day(number, month, tone=(0.86, 0.80, 0.66), seed=5):
    W0, H0 = 300, 400; im, d = sheet(W0, H0, tone, seed); big, hand = arabic_fonts(); d.rectangle((0, 0, W0, 84), fill=(140, 26, 20)); words(d, W0 / 2, 42, month, hand, 44, (236, 224, 196), "mm"); words(d, W0 / 2, 224, number, big, 210, (40, 32, 28), "mm"); words(d, W0 / 2, 362, "كل يوم له رزقه", hand, 28, (90, 74, 60), "mm"); return np.asarray(im, np.float32) / 255


def newspaper(c, rz=0.0):
    """جريدة: folded once, read by everyone who passed."""
    o = [picture("News1397", page_1397, 0.46, 0.323, 0.95, 0.006)]; o[0].data.transform(Matrix.Translation((0, 0, 0.012))); o.append(box("P", (0, 0, 0), (0.45, 0.315, 0.010), _get("newsprint", lambda: M.flat("Newsprint", (0.34, 0.27, 0.16), 0.95)), 0, 0, 0.003)); return group(o, "Goods", c, rz)


def cutting(c, rz=0.0):
    o = [picture("News1398", page_1398, 0.24, 0.195, 0.95, 0.004)]; o[0].data.transform(Matrix.Translation((0, 0, 0.003))); return group(o, "Goods", c, rz)


def calendar(c, rz=0.0, number="٢٨", month="ذو الحجة ١٣٩٧"):
    """تقويم: one leaf for every day. Somebody tore off the last one."""
    n = f"Day{zlib.crc32((number + month).encode()) % 9973}"; o = [hang(picture(n, lambda: page_day(number, month), 0.135, 0.18, 0.9))]; o[0].data.transform(Matrix.Translation((0, -0.036, 0.0)))
    o += [box("P", (0, -0.017, -0.09), (0.132, 0.034, 0.178), _get("newsprint", lambda: M.flat("Newsprint", (0.34, 0.27, 0.16), 0.95)), 0, 0, 0.002), box("P", (0, -0.004, -0.125), (0.20, 0.008, 0.30), _get("calback", lambda: M.flat("CalendarBack", (0.055, 0.105, 0.075), 0.7)), 0, 0, 0.002), rod((0, 0.0, 0.17), (0, -0.02, 0.172), 0.004, IRON(), 6)]; return group(o, "Goods", c, rz)


def radio(c, rz=0.0, late=False):
    """راديو أبو بطارية: a transistor set in a leather case, a strap to carry it by and a rod to catch the night with.
    late: the black plastic one in the shop, twenty years younger."""
    hide = _get("radiohide", lambda: M.flat("RadioHide", (0.085, 0.036, 0.016), 0.55)) if not late else _get("radioblack", lambda: M.flat("RadioBlack", (0.014, 0.014, 0.015), 0.42)); br = IRON() if late else BRASS(); cr = _get("radiodial", lambda: M.flat("RadioDial", (0.42, 0.36, 0.22), 0.35)); dk = SOOT()
    o = [box("P", (0, 0, 0), (0.33, 0.095, 0.205), hide, 0, 0, 0.012), box("P", (-0.055, -0.048, 0.022), (0.185, 0.006, 0.115), br, 0, 0, 0.002), box("P", (0, -0.048, 0.150), (0.295, 0.006, 0.036), cr, 0, 0, 0.002), rod((0.035, -0.053, 0.150), (0.035, -0.053, 0.186), 0.0018, QUILT(0), 5)]
    o += [box("P", (-0.055, -0.0515, 0.030 + i * 0.0115), (0.172, 0.002, 0.005), dk, 0, 0, 0) for i in range(9)] + [box("P", (-0.13 + i * 0.0145, -0.0515, 0.160 + 0.006 * (i % 3 == 0)), (0.0018, 0.002, 0.012), dk, 0, 0, 0) for i in range(19)]
    for x, r in ((0.082, 0.021), (0.130, 0.021), (0.106, 0.013)):
        k = lathe([(r, 0), (r * 0.93, 0.013), (r * 0.6, 0.015), (0.003, 0.015)], br if r > 0.02 else dk, 16); k.data.transform(Matrix.Translation((x, -0.048, 0.098 if r > 0.02 else 0.046)) @ Matrix.Rotation(math.pi / 2, 4, "X")); o.append(k)
    P = [(-0.150 * math.cos(a), 0.0, 0.198 + 0.075 * math.sin(a)) for a in np.linspace(0, math.pi, 13)]; o += [rod(p, q, 0.0065, hide, 6) for p, q in zip(P, P[1:])]; A = Vector((0.145, 0.03, 0.20)); D = Vector((0.42, 0.10, 0.90)).normalized()
    o += [rod(A + D * s, A + D * e, r, br, 7) for s, e, r in ((0, 0.16, 0.0042), (0.15, 0.32, 0.0032), (0.31, 0.47, 0.0022))]; k = lathe([(0.003, 0), (0.0055, 0.004), (0.003, 0.009)], br, 8); k.data.transform(Matrix.Translation(A + D * 0.47)); o.append(k)
    if not late:                 # the dry battery had run out long before: two more lie beside it
        o += [rod((-0.235 + 0.04 * i, -0.02 - 0.015 * i, 0.017), (-0.235 + 0.04 * i, 0.040 - 0.015 * i, 0.017), 0.0165, (_get("drycell", lambda: M.flat("DryCell", (0.23, 0.035, 0.022), 0.5)), dk)[i], 12) for i in range(2)]
    return group(o, "Goods", c, rz)


def recorder(c, rz=0.0):
    """مسجّل: the flat cassette recorder with a row of keys. Manahi's tapes were made on it."""
    p = _get("radioblack", lambda: M.flat("RadioBlack", (0.014, 0.014, 0.015), 0.42)); br = IRON(); o = [box("P", (0, 0, 0), (0.150, 0.270, 0.052), p, 0, 0, 0.008), box("P", (0, 0.062, 0.052), (0.126, 0.105, 0.003), br, 0, 0, 0.001), box("P", (0, -0.032, 0.052), (0.112, 0.070, 0.004), _get("cassettewindow", lambda: M.flat("CassetteWindow", (0.030, 0.032, 0.035), 0.12)), 0, 0, 0.001)]
    o += [box("P", (-0.05 + i * 0.0125, 0.062, 0.0545), (0.004, 0.092, 0.002), SOOT(), 0, 0, 0) for i in range(9)] + [box("P", (-0.054 + i * 0.0216, -0.108, 0.050), (0.019, 0.032, 0.012), QUILT(0) if i == 0 else CHINA(), 0, 0, 0.002) for i in range(6)]
    o += [rod((x, -0.032, 0.0565), (x, -0.032, 0.0575), 0.010, CHINA(), 10) for x in (-0.021, 0.021)]; P = [(-0.066, 0.135, 0.030), (-0.066, 0.178, 0.030), (0.066, 0.178, 0.030), (0.066, 0.135, 0.030)]; o += [rod(a, b, 0.005, br, 7) for a, b in zip(P, P[1:])]; return group(o, "Goods", c, rz)


def primus(c, rz=0.0, kettle=True):
    """دافور كاز: the brass kerosene stove, and on it the blue enamel kettle."""
    b = BRASS(); ir = IRON(); o = [lathe([(0.075, 0.012), (0.092, 0.028), (0.094, 0.062), (0.080, 0.082), (0.030, 0.094), (0.016, 0.100), (0.014, 0.150), (0.030, 0.156), (0.034, 0.176), (0.020, 0.184), (0.003, 0.184)], b, 26), rod((0.085, 0, 0.055), (0.140, 0, 0.055), 0.007, b, 8), rod((0.140, 0, 0.055), (0.152, 0, 0.055), 0.012, b, 10), rod((-0.045, 0.02, 0.085), (-0.045, 0.02, 0.112), 0.011, b, 9)]
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4; q = (0.105 * math.cos(a), 0.105 * math.sin(a)); o += [rod((*q, 0), (*q, 0.205), 0.004, ir, 6), rod((*q, 0.205), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.205), 0.004, ir, 6)]
    if kettle:
        e = _get("enamelblue", lambda: old_paint("EnamelBlue", (0.030, 0.085, 0.20), 451, 0.22, 0.8, 512, (0.02, 0.016, 0.014), 0.7)); o += [lathe([(0.085, 0.210), (0.100, 0.222), (0.104, 0.270), (0.085, 0.330), (0.050, 0.352), (0.050, 0.358), (0.020, 0.372), (0.010, 0.376), (0.013, 0.392), (0.003, 0.396)], e, 26)]
        P = [(-0.090, 0, 0.262), (-0.135, 0, 0.300), (-0.158, 0, 0.352)]; o += [rod(P[0], P[1], 0.018, e, 9, 0.013), rod(P[1], P[2], 0.013, e, 9, 0.010)]; P = [(0.078 * math.cos(a), 0, 0.330 + 0.115 * math.sin(a)) for a in np.linspace(0.05, math.pi - 0.05, 11)]; o += [rod(p, q, 0.0042, ir, 6) for p, q in zip(P, P[1:])]
    return group(o, "Goods", c, rz)


def sewing(c, rz=0.0):
    """مكينة خياطة يد: black iron with a gold line, turned with the right hand."""
    k = _get("sewblack", lambda: M.flat("SewingBlack", (0.010, 0.010, 0.011), 0.22)); g = BRASS(); w = _get("chestwood", lambda: W.wood("ChestWood", (0.040, 0.014, 0.008), (0.125, 0.045, 0.022), "x"))
    o = [box("P", (0, 0, 0), (0.46, 0.22, 0.065), w, 0, 0, 0.006), box("P", (0, 0, 0.065), (0.40, 0.17, 0.014), k, 0, 0, 0.004), box("P", (0.125, 0, 0.079), (0.066, 0.078, 0.19), k, 0, 0, 0.022), rod((0.13, 0, 0.262), (-0.13, 0, 0.268), 0.034, k, 16, 0.026), box("P", (-0.135, 0, 0.150), (0.046, 0.056, 0.135), k, 0, 0, 0.012), rod((-0.135, -0.004, 0.082), (-0.135, -0.004, 0.152), 0.004, IRON(), 7), rod((-0.135, 0, 0.285), (-0.135, 0, 0.312), 0.006, IRON(), 7)]
    o += [rod((x, 0, 0.2645), (x + 0.008, 0, 0.2645), 0.0345 - 0.004 * i, g, 16) for i, x in enumerate((0.085, 0.0, -0.095))] + [box("P", (0, s * 0.078, 0.0785), (0.36, 0.003, 0.0015), g, 0, 0, 0) for s in (-1, 1)]
    for r, x0, x1, m in ((0.066, 0.172, 0.186, IRON()), (0.020, 0.150, 0.200, IRON())):
        o.append(rod((x0, 0, 0.225), (x1, 0, 0.225), r, m, 24))
    o += [rod((0.196, 0, 0.225), (0.210, -0.058, 0.250), 0.006, IRON(), 7), rod((0.207, -0.058, 0.250), (0.258, -0.058, 0.250), 0.011, w, 10), lathe([(0.013, 0), (0.013, 0.004), (0.007, 0.006), (0.007, 0.036), (0.013, 0.038), (0.013, 0.042)], QUILT(0), 12, (0.06, 0, 0.296))]
    return group(o, "Goods", c, rz)


def thermos(c, rz=0.0):
    """ترمس شاي."""
    m = _get("thermospaint", lambda: old_paint("ThermosPaint", (0.34, 0.045, 0.030), 461, 0.18, 0.7, 512, (0.12, 0.08, 0.05), 0.6)); return group([lathe([(0.052, 0), (0.056, 0.008), (0.056, 0.205), (0.046, 0.232), (0.036, 0.240)], m, 22), lathe([(0.041, 0.236), (0.041, 0.285), (0.036, 0.292), (0.003, 0.293)], CHINA(), 20), lathe([(0.0575, 0.030), (0.0575, 0.038)], BRASS(), 22), lathe([(0.0575, 0.190), (0.0575, 0.198)], BRASS(), 22)] + [rod((0.054, 0, z0), (0.088, 0, z1), 0.006, IRON(), 6) for z0, z1 in ((0.060, 0.080), (0.175, 0.155))] + [rod((0.088, 0, 0.080), (0.088, 0, 0.155), 0.006, IRON(), 6)], "Goods", c, rz)


def tanaka(c, rz=0.0, s=1.0):
    """تنكة: the square tin that carried ghee once and water ever after, a stick across it for a handle."""
    m = _get("tanaka", lambda: old_paint("Tanaka", (0.40, 0.29, 0.06), 471, 0.62, 0.9, 512, (0.13, 0.075, 0.045), 0.45)); o = [box("P", (sx * 0.112 if sx else 0, sy * 0.112 if sy else 0, 0), (0.006 if sx else 0.23, 0.006 if sy else 0.23, 0.34), m, 0, 0, 0.001) for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [box("P", (0, 0, 0.004), (0.226, 0.226, 0.006), m, 0, 0, 0), box("P", (0, 0, 0.24), (0.220, 0.220, 0.002), SOOT(), 0, 0, 0), rod((-0.125, 0, 0.325), (0.125, 0, 0.325), 0.013, WOOD(), 8)]
    return group(o, "Goods", c, rz, s)


def basins(c, rz=0.0, n=3):
    """طاسات: white enamel, blue at the lip, chipped to the iron."""
    o = []
    for i in range(n):
        r = 0.165 - 0.018 * i; z = 0.018 * i; o += [lathe([(r * 0.55, z), (r * 0.62, z + 0.004), (r * 0.95, z + 0.075), (r, z + 0.080), (r * 0.93, z + 0.076), (r * 0.58, z + 0.010), (0.003, z + 0.010)], CHINA(), 28), *[rod((r * math.cos(2 * math.pi * k / 28), r * math.sin(2 * math.pi * k / 28), z + 0.080), (r * math.cos(2 * math.pi * (k + 1) / 28), r * math.sin(2 * math.pi * (k + 1) / 28), z + 0.080), 0.0045, _get("enamelblue", lambda: old_paint("EnamelBlue", (0.030, 0.085, 0.20), 451, 0.22, 0.8, 512, (0.02, 0.016, 0.014), 0.7)), 5) for k in range(28)]]
    return group(o, "Goods", c, rz)


def trunk(c, rz=0.0, s=1.0):
    """صندوق حديد: the painted tin trunk that came with every bride and left with every traveller."""
    m = _get("trunkpaint", lambda: old_paint("TrunkPaint", (0.040, 0.20, 0.15), 481, 0.40, 1.1, 512, (0.13, 0.075, 0.045), 0.5)); g = _get("trunkband", lambda: old_paint("TrunkBand", (0.42, 0.28, 0.045), 491, 0.35, 0.8, 512, (0.13, 0.075, 0.045), 0.5)); o = [box("P", (0, 0, 0.02), (0.76, 0.42, 0.29), m, 0, 0, 0.010), box("P", (0, 0, 0.312), (0.775, 0.435, 0.075), m, 0, 0, 0.014)]
    o += [box("P", (x, 0, 0.018), (0.028, 0.430, 0.294), g, 0, 0, 0.003) for x in (-0.27, 0.27)] + [box("P", (x, 0, 0.316), (0.028, 0.444, 0.074), g, 0, 0, 0.003) for x in (-0.27, 0.27)] + [box("P", (0, -0.222, 0.255), (0.06, 0.008, 0.095), BRASS(), 0, 0, 0.003), rod((-0.012, -0.236, 0.265), (0.012, -0.236, 0.265), 0.010, IRON(), 8)]
    for x in (-1, 1):
        P = [(x * 0.384, -0.05, 0.20), (x * 0.402, -0.045, 0.165), (x * 0.402, 0.045, 0.165), (x * 0.384, 0.05, 0.20)]; o += [rod(a, b, 0.005, IRON(), 6) for a, b in zip(P, P[1:])]
    return group(o, "Furn", c, rz, s)


def sandals(c, rz=0.0):
    """نعال: left at the door, toes pointing in."""
    o = []
    for s in (-1, 1):
        q = flat([(0.045 * math.sin(t) * (1.0 + 0.22 * math.cos(t)), 0.135 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)], 0.016, SKIN(), 0.003); q.data.transform(Matrix.Translation((s * 0.062, R.uniform(-0.03, 0.03), 0.010)) @ Matrix.Rotation(s * R.uniform(0.02, 0.2), 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X")); o.append(q); m = q.data.vertices[0].co.copy()
        for k in (-1, 1):
            P = [(s * 0.062 + k * 0.047 * math.cos(a), 0.02 + 0.035 * math.sin(a) * 0, 0.018 + 0.042 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 4)]; o += [rod(a, b, 0.006, SKIN(), 5) for a, b in zip(P, P[1:])]
    return group(o, "Goods", c, rz)


def firewood(c, rz=0.0, n=22):
    """حطب الأرطى والغضا."""
    o = []
    for i in range(n):
        k = i % 7; y = (k - 3) * 0.10 + R.uniform(-0.03, 0.03); z = 0.05 + (i // 7) * 0.085; a, L = R.uniform(-0.16, 0.16), R.uniform(0.7, 1.1); o.append(whole(cyl("P", (-L / 2, y, z), R.uniform(0.022, 0.045), L, WOOD(), 6, None, 5, 0.03, axis=(1, a, R.uniform(-0.05, 0.05)))))
    return group(o, "Goods", c, rz)


# ---------------------------------------------------------------- برا البيت

def tannur(c, rz=0.0):
    """تنور: the clay oven, sooty at the mouth."""
    o = [lathe([(0.52, -0.05), (0.50, 0.25), (0.42, 0.60), (0.33, 0.78), (0.30, 0.80), (0.27, 0.76), (0.32, 0.50), (0.36, 0.15), (0.003, 0.10)], MUD(), 26), lathe([(0.305, 0.803), (0.272, 0.768), (0.30, 0.60)], SOOT(), 26)]
    a = lathe([(0.115, 0), (0.105, 0.012), (0.003, 0.013)], SOOT(), 16); a.data.transform(Matrix.Translation((0, -0.498, 0.16)) @ Matrix.Rotation(math.pi / 2 - 0.06, 4, "X")); o.append(a); return group(o, "Furn", c, rz)


def cloth_line(a, b, z=2.1, seed=1, items=("thob", "quilt", "sadu"), poles=False):
    """Washing that was never taken in."""
    a, b = Vector((*a, z)), Vector((*b, z)); d = (b - a); L = d.length; rz = math.atan2(d.y, d.x); o = [rod((-L / 2 + L * i / 8, 0, -0.10 * math.sin(math.pi * i / 8)), (-L / 2 + L * (i + 1) / 8, 0, -0.10 * math.sin(math.pi * (i + 1) / 8)), 0.006, THOB(), 5) for i in range(8)]; x = -L / 2 + 0.45
    if poles:
        o += [rod((s * L / 2, 0, -z - 0.1), (s * L / 2, 0, 0.08), 0.035, WOOD(), 8, 0.026) for s in (-1, 1)]
    drop = {"thob": 1.35, "quilt": 1.05, "sadu": 0.95, "bisht": 1.30}
    for k, it in enumerate(items):
        w = {"thob": 0.62, "quilt": 1.0, "sadu": 0.85, "bisht": 0.8}[it]
        if x + w > L / 2:
            break
        o.append(drape([(x, 0), (x + w, 0)], -drop[it], -0.08, {"thob": THOB(), "quilt": QUILT(1), "sadu": SADU(0), "bisht": BISHT()}[it], 0.035, 0.21, seed=seed + k, rows=14, tatter=0.10 if it != "sadu" else 0)); x += w + R.uniform(0.18, 0.4)
    return group(o, "Goods", tuple((a + b) / 2), rz)


def screen(c, rz=0.0, seed=0):
    """قاطع: the woven divider of a tent, tied round four poles. The front hangs in two halves; the cloth faces out only,
    so that whoever stands inside sees through it."""
    w, d, h = 0.56, 0.47, 2.02; o = [rod((sx * w, sy * d, -0.05), (sx * w * 0.97, sy * d * 0.97, h + 0.12), 0.028, WOOD(), 8, 0.020) for sx in (-1, 1) for sy in (-1, 1)]
    o += [rod((-w - 0.09, sy * d, h), (w + 0.09, sy * d, h - 0.01), 0.020, WOOD(), 7) for sy in (-1, 1)] + [rod((sx * w, -d - 0.08, h - 0.03), (sx * w, d + 0.08, h - 0.03), 0.018, WOOD(), 7) for sx in (-1, 1)]
    o.append(drape([(w, -d), (w, d), (-w, d), (-w, -d)], 0.02, h + 0.01, SADU(1), 0.030, 0.23, both=False, seed=seed, rows=18, sag=0.02))
    for s, z in ((1, 0.03), (-1, 0.05)):
        p = [(s * w, -d - 0.01), (s * 0.05, -d - 0.02)]; o.append(drape(p if s < 0 else p[::-1], z, h + 0.01, SADU(0), 0.040, 0.17, both=False, seed=seed + 5 + s, rows=18, sag=0.03))
    r = drape([(-w - 0.05, -d - 0.05), (w + 0.05, -d - 0.05)], h - 0.22, h + 0.03, SADU(1), 0.012, 0.3, both=False, seed=seed + 9, rows=3); o.append(r)      # the fall over the front
    for i in range(24):
        x = -w + i * 2 * w / 23; o.append(rod((x, -d - 0.055, h - 0.21), (x + R.uniform(-0.01, 0.01), -d - 0.06, h - 0.33 - R.uniform(0, 0.03)), 0.004, (SADU(0), THOB(), QUILT(2))[i % 3], 4, 0.010))
    bm = bmesh.new(); n = 6; G = [[bm.verts.new((x, y, h + 0.02 - 0.09 * (1 - (x / w) ** 2) * (1 - (y / d) ** 2))) for x in np.linspace(-w - 0.04, w + 0.04, n + 1)] for y in np.linspace(-d - 0.04, d + 0.04, n + 1)]
    for j in range(n):
        for i in range(n):
            bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
    o.append(whole(new("P", bm, SADU(1), True))); return group(o, "Goods", c, rz)


def manger(c, rz=0.0):
    """معلف: the mud feeding trough, a little straw still in it."""
    return group([box("P", (0, 0, 0), (1.9, 0.62, 0.22), MUD(), 0.25, 0.02, 0.05), box("P", (0, -0.25, 0.2), (1.9, 0.14, 0.30), MUD(), 0.25, 0.02, 0.05), box("P", (0, 0.25, 0.2), (1.9, 0.14, 0.42), MUD(), 0.25, 0.02, 0.05), box("P", (-0.88, 0, 0.2), (0.14, 0.6, 0.32), MUD(), 0.25, 0.02, 0.05), box("P", (0.88, 0, 0.2), (0.14, 0.6, 0.32), MUD(), 0.25, 0.02, 0.05), box("P", (0, 0, 0.2), (1.65, 0.38, 0.10), KHOUS(), 0.12, 0.04, 0.03)], "Furn", c, rz)


def palm_climb(c, rz=0.0):
    """كرّ ومخرف ومنجل: the climber's sling, the picking basket and the sickle, hung on a trunk or a wall."""
    P = [(0.28 * math.sin(t), -0.05 - 0.02 * math.sin(3 * t), -0.34 + 0.34 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 17)]; o = [rod(a, b, 0.016, KHOUS(), 6) for a, b in zip(P, P[1:])] + [box("P", (0, -0.05, -0.74), (0.30, 0.03, 0.11), SKIN(), 0, 0.004, 0.01)]
    Q = [(0.36 + 0.15 * math.sin(t), -0.04, -0.30 + 0.15 * math.cos(t)) for t in np.linspace(-0.4, 2.7, 9)]; o += [rod(a, b, 0.008, IRON(), 5, 0.006) for a, b in zip(Q, Q[1:])] + [rod(Q[0], (0.30, -0.04, 0.02), 0.014, WOOD())]; return group(o, "Goods", c, rz)


def ladder(c, L=3.0, rz=0.0, lean=0.28):
    o = [rod((s * 0.22, 0, 0), (s * 0.18, lean * L, L * math.cos(lean)), 0.032, WOOD(), 8, 0.026) for s in (-1, 1)] + [rod((-0.27, lean * L * t, L * math.cos(lean) * t), (0.27, lean * L * t, L * math.cos(lean) * t), 0.017, WOOD(), 6) for t in np.linspace(0.1, 0.94, 8)]; return group(o, "Goods", c, rz)


def furrow(path, dune, w=0.95):
    """Something round and heavy was dragged through the sand: a trough with the sand pushed up at both sides."""
    P = [Vector((*p, 0)) for p in path]; bm = bmesh.new(); G = []; prof = [(-1, -0.05), (-0.82, 0.02), (-0.62, 0.085), (-0.46, 0.06), (-0.25, 0.022), (0, 0.012), (0.25, 0.022), (0.46, 0.06), (0.62, 0.08), (0.82, 0.02), (1, -0.05)]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = Vector((d.y, -d.x, 0)); e = min(1, i / 4, (len(P) - 1 - i) / 4); row = []
        for x, z in prof:
            q = p + n * x * w / 2 * (1 + 0.10 * noise.noise(p * 1.7)); row.append(bm.verts.new((q.x, q.y, dune(q.x, q.y) + (z * e if z > 0 else z) + 0.018 * noise.noise(q * 5) * (abs(x) < 0.9))))
        G.append(row)
    for a, b in zip(G, G[1:]):
        for j in range(len(prof) - 1):
            f = bm.faces.new((a[j], a[j + 1], b[j + 1], b[j])); f.smooth = True
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    return whole(new("Drag", bm, bpy.data.materials["SandHijra"]))


# ---------------------------------------------------------------- المحطة

def tyre(c, rz=0.0, flat_=True):
    prof = [(0.19, 0.03), (0.21, 0.0), (0.30, 0.0), (0.335, 0.03), (0.34, 0.09), (0.335, 0.17), (0.30, 0.20), (0.21, 0.20), (0.19, 0.17), (0.20, 0.10), (0.19, 0.03)]; m = _get("tyre", lambda: M.flat("Tyre", (0.012, 0.011, 0.010), 0.95))
    bm = bmesh.new(); S_ = 30; L = [[bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in np.linspace(0, 2 * math.pi, S_, endpoint=False)] for r, h in prof[:-1]]
    for a, b in zip(L, L[1:] + L[:1]):
        for i in range(S_):
            bm.faces.new((a[i], a[(i + 1) % S_], b[(i + 1) % S_], b[i]))
    o = whole(new("P", bm, m, True)); o.data.set_sharp_from_angle(angle=math.radians(40))
    if not flat_:
        o.data.transform(Matrix.Translation((0, 0, 0.34)) @ Matrix.Rotation(math.pi / 2 - 0.2, 4, "X"))
    return o if c is None else group([o], "Furn", c, rz)


def tyres(c, n=4):
    o = []
    for i in range(n):
        t = tyre(None); t.data.transform(Matrix.Translation((R.uniform(-0.03, 0.03), R.uniform(-0.03, 0.03), i * 0.198)) @ Matrix.Rotation(R.uniform(0, 3), 4, "Z")); o.append(t)
    return group(o, "Furn", c)


def crates(c, rz=0.0, n=3):
    """Bottled drinks come in wooden crates; the empties go back in them."""
    m = _get("cratepaint", lambda: old_paint("CratePaint", (0.30, 0.022, 0.018), 401, 0.55, 1.2, 512, (0.12, 0.07, 0.035), 0.2)); gl = _get("bottle", lambda: M.flat("Bottle", (0.020, 0.045, 0.028), 0.08)); o = []
    for k in range(n):
        z = k * 0.248; j = R.uniform(-0.05, 0.05); q = [box("P", (0, 0, 0), (0.48, 0.32, 0.02), m, 0, 0, 0.002)] + [box("P", (0, s * 0.15, 0.02), (0.48, 0.018, 0.12), m, 0, 0, 0.003) for s in (-1, 1)] + [box("P", (s * 0.23, 0, 0.02), (0.018, 0.30, 0.15), m, 0, 0, 0.003) for s in (-1, 1)]
        for x in range(6):
            for y in range(4):
                if R.random() < (0.95 if k < n - 1 else 0.55):
                    q.append(lathe([(0.028, 0.02), (0.029, 0.13), (0.013, 0.19), (0.012, 0.235), (0.015, 0.24), (0.003, 0.242)], gl, 9, (-0.19 + x * 0.076, -0.108 + y * 0.072, 0)))
        for p in q:
            p.data.transform(Matrix.Translation((j, 0, z)) @ Matrix.Rotation(j, 4, "Z"))
        o += q
    return group(o, "Furn", c, rz)


def cooler(c, rz=0.0):
    """برّادة سبيل: the water cooler left out for whoever passes, a tin cup on a chain."""
    b = _get("coolerpaint", lambda: old_paint("CoolerPaint", (0.36, 0.42, 0.42), 411, 0.55, 1.6, 512)); st = IRON(); o = [box("P", (sx * 0.42, sy * 0.24, 0), (0.05, 0.05, 0.42), st, 0, 0, 0.004) for sx in (-1, 1) for sy in (-1, 1)] + [box("P", (0, 0, 0.42), (1.0, 0.60, 0.82), b, 0, 0, 0.03), box("P", (0, -0.36, 0.42), (0.90, 0.18, 0.05), st, 0, 0, 0.01), box("P", (0, -0.45, 0.42), (0.90, 0.02, 0.12), st, 0, 0, 0.006)]
    for x in (-0.25, 0, 0.25):
        o += [rod((x, -0.30, 0.72), (x, -0.37, 0.72), 0.014, BRASS()), rod((x, -0.365, 0.725), (x, -0.365, 0.665), 0.010, BRASS()), rod((x - 0.03, -0.355, 0.755), (x + 0.03, -0.355, 0.755), 0.006, BRASS())]
    o += [rod((0.36, -0.31, 0.86), (0.36, -0.33, 0.62), 0.003, st, 4), lathe([(0.030, 0), (0.036, 0.075), (0.034, 0.075), (0.028, 0.006), (0.003, 0.006)], BRASS(), 14, (0.36, -0.345, 0.545))]; return group(o, "Furn", c, rz)


def cylinder(c, s=1.0):
    """أسطوانة غاز."""
    m = _get("gaspaint", lambda: old_paint("GasPaint", (0.055, 0.13, 0.20), 421, 0.6, 1.2, 512)); return group([lathe([(0.13, 0), (0.15, 0.03), (0.165, 0.10), (0.165, 0.62), (0.13, 0.73), (0.05, 0.77), (0.03, 0.80), (0.03, 0.86)], m, 24), lathe([(0.10, 0.76), (0.115, 0.92), (0.108, 0.92), (0.093, 0.76)], m, 24)], "Furn", c, 0, s)


def daybed(c, rz=0.0, l=1.9):
    """كرويت: the iron bench outside every roadside shop, a mattress and a cushion on it."""
    m = _get("bedpaint", lambda: old_paint("BedPaint", (0.10, 0.24, 0.23), 431, 0.6, 1.2, 512)); o = [rod((sx * l / 2, sy * 0.36, 0), (sx * l / 2, sy * 0.36, 0.44 if sy < 0 else 0.92), 0.020, m) for sx in (-1, 0, 1) for sy in (-1, 1)]
    o += [rod((-l / 2, y, z), (l / 2, y, z), 0.018, m) for y, z in ((-0.36, 0.42), (0.36, 0.42), (0.36, 0.90), (0.36, 0.66))] + [rod((sx * l / 2, -0.36, z), (sx * l / 2, 0.36, z), 0.018, m) for sx in (-1, 1) for z in (0.42, 0.66)] + [rod((x, 0.36, 0.42), (x, 0.36, 0.90), 0.008, m, 5) for x in np.linspace(-l / 2 + 0.1, l / 2 - 0.1, 14)]
    q = pillow((l - 0.06, 0.70, 0.13), QUILT(1), 0.08); q.data.transform(Matrix.Translation((0, 0, 0.43))); o.append(q); q = pillow((0.28, 0.44, 0.24), SADU(0), 0.05); q.data.transform(Matrix.Translation((l * 0.32, 0, 0.55))); o.append(q); return group(o, "Furn", c, rz)


def shop_goods(x, y, z, w, seed):
    """One shelf: tins, sacks, tea boxes, bottles, matches. A gap here and there, dust where things stood."""
    r = np.random.default_rng(seed); o = []; u = -w / 2 + 0.05; col = [_get(f"label{i}", lambda c=c, i=i: old_paint(f"Label{i}", c, 440 + i, 0.32, 0.6, 256, (0.10, 0.05, 0.03), 0.3)) for i, c in enumerate(((0.36, 0.03, 0.02), (0.42, 0.30, 0.05), (0.03, 0.13, 0.22), (0.05, 0.20, 0.09), (0.45, 0.42, 0.34)))]
    while u < w / 2 - 0.1:
        k = int(r.integers(5)); m = col[int(r.integers(5))]
        if k == 0:
            for j in range(int(r.integers(2, 5))):
                for t in range(int(r.integers(1, 3))):
                    o.append(lathe([(0.036, 0.0), (0.037, 0.004), (0.036, 0.10), (0.034, 0.105), (0.003, 0.103)], m, 14, (u + 0.04, r.uniform(-0.03, 0.03), t * 0.106)))
                u += 0.082
        elif k == 1:
            for t in range(int(r.integers(2, 5))):
                o.append(box("P", (u + 0.07, 0, t * 0.062), (0.13, 0.15, 0.06), m, 0, 0, 0.003, r.uniform(-0.08, 0.08)))
            u += 0.17
        elif k == 2:
            q = pillow((0.20, 0.16, 0.26), THOB() if r.random() < 0.5 else KHOUS(), 0.05); q.data.transform(Matrix.Translation((u + 0.11, 0, 0))); o.append(q); u += 0.24
        elif k == 3:
            for j in range(int(r.integers(2, 6))):
                o.append(lathe([(0.030, 0), (0.031, 0.14), (0.013, 0.20), (0.013, 0.25), (0.003, 0.252)], _get("bottle", lambda: M.flat("Bottle", (0.020, 0.045, 0.028), 0.08)), 10, (u + 0.035, r.uniform(-0.04, 0.04), 0))); u += 0.072
        else:
            u += r.uniform(0.08, 0.22)
        u += r.uniform(0.01, 0.05)
    return group(o, "Goods", (x, y, z)) if o else None


def sign(lines, loc, size, px, color, font="aref-ruqaa.ttf", rz=0.0, name="SignPaint", worn=0.18, off=0.0):
    """Hand-painted lettering straight on the wall."""
    n = f"{name}{zlib.crc32("|".join(lines).encode()) % 9973}"; m = M.decal(n, M.arabic_image(lines, os.path.join(W.FONTS, font), (int(size[0] * 460), int(size[1] * 460)), px, color, worn)); return W.plane_decal("Sign3", loc, size, m, rz)


# ---------------------------------------------------------------- كل غرض في مكانه (the coordinates are the world's own)

E_, W_, S_, N_ = -math.pi / 2, math.pi / 2, math.pi, 0.0      # rz of a thing that stands against the east, west, south, north wall


@quiet
def manahi():
    """مجلس منّاحي: the house that never shut its door to a guest."""
    z = 0.045; mat((-5.75, 17.35, z - 0.01), 6.4, 8.8, W_); rug((-7.75, 17.35, z), 2.0, 7.4, W_); rug((-5.35, 17.4, z), 1.5, 3.0, W_, 1)
    seat((-9.28, 17.35, z), 8.2, W_); seat((-7.55, 21.80, z), 3.5, N_, 1); seat((-7.0, 12.92, z), 2.9, S_, 1); kamar((-4.15, 22.04, 0.0), N_)
    whole(drape([(-9.66, 13.5), (-9.66, 21.2)], 0.80, 2.32, SADU(1), 0.014, 0.62, both=False, seed=4, rows=8)).name = "Goods"
    column((-5.75, 14.9, 0), 2.51, 7.7); column((-5.75, 19.9, 0), 2.51, 7.7); tray((-7.5, 16.2, z + 0.03), 0.4); mibkhara((-5.2, 18.0, z + 0.03)); mihmas((-4.35, 16.45, z), 1.9); mubarrad((-4.15, 18.6, z), 1.4); bellows((-4.05, 17.0, z), 0.4)
    chest((-2.12, 20.3, 0.03), E_); radio((-2.12, 20.52, 0.68), E_ + 0.1); W.marker("RADIO_home", (-2.12, 20.52, 0.78), E_); recorder((-2.08, 19.98, 0.68), E_ - 0.2); calendar((-1.805, 19.3, 1.62), E_); thermos((-7.05, 16.75, z + 0.02), 0.8); trunk((-9.2, 12.95, 0.03), S_); garment((-1.80, 15.5, 1.95), E_, "bisht"); khurj((-4.6, 12.50, 1.62), S_); niche((-8.95, 12.48, 1.15), S_, lamp=True); niche((-3.3, 12.48, 1.15), S_); firewood((-2.35, 18.75, 0.03), W_, 12); sandals((-1.05, 16.2, 0.03), 1.2)


@quiet
def saud():
    """Saud's coffee house: the finest shelves in the Hijra."""
    z = 0.075; mat((5.75, 16.8, z - 0.01), 5.4, 8.6, W_); rug((5.75, 16.8, z), 2.4, 4.4, W_); kamar((5.75, 22.52, 0.04), N_, 3.3, 2.05, 6); kamar((7.3, 11.08, 0.04), S_)
    seat((9.28, 13.6, z), 3.3, E_); seat((9.28, 20.3, z), 3.2, E_); seat((2.22, 16.9, z), 3.8, W_, 1); column((5.75, 13.5, 0), 2.71, 7.7); column((5.75, 20.3, 0), 2.71, 7.7)
    tray((3.2, 17.4, z), 1.0); mihmas((7.45, 15.75, z), 2.3); mubarrad((7.35, 17.9, z), 1.2); bellows((7.5, 18.3, z), 2.4); mibkhara((4.7, 15.6, z + 0.03), 0.8); firewood((9.1, 18.35, z), W_, 14)
    garment((1.80, 18.9, 1.95), W_, "bisht"); food_cover((1.83, 11.9, 1.75), W_); niche((3.3, 10.88, 1.15), S_, lamp=True); sandals((2.3, 14.6, z), -1.3); newspaper((4.05, 16.35, z + 0.012), -0.5); W.marker("NEWS_1", (4.05, 16.35, z + 0.03)); primus((8.75, 12.1, z), 2.2); basins((9.05, 11.65, z), 0.4)


@quiet
def muznah():
    """Muznah's house: wool everywhere, and a kitchen that stopped in the middle of a day."""
    z = 0.075; mat((-5.75, 6.3, z - 0.01), 4.4, 3.6, W_); chest((-7.35, 2.66, z), S_); bedding((-9.28, 3.55, z), W_); quern((-8.85, 9.75, z), 0.6); zabeel((-3.0, 3.1, z), 1.1, 0.4, "wool"); zabeel((-2.6, 4.0, z), 0.9, 1.9, "wool"); zabeel((-7.6, 10.2, z), 0.8, 0.9)
    garment((-9.70, 8.6, 1.92), W_, "dress"); garment((-9.70, 5.35, 1.92), W_, "dress", 1.2, 0.95); food_cover((-1.83, 8.2, 1.75), E_); food_cover((-1.83, 7.35, 1.55), E_, 0.28); niche((-4.2, 2.28, 1.15), S_, lamp=True); niche((-9.0, 10.72, 1.15), N_)
    khurj((-5.2, 2.30, 1.65), S_); mibkhara((-7.35, 2.68, z + 0.65), 0.3); sandals((-2.5, 6.9, z), -1.7); seat((-2.2, 8.6, z), 1.7, E_, 1, False); sewing((-2.35, 5.65, z), E_ + 0.15); primus((-9.25, 7.75, z), 0.6); tanaka((-9.40, 7.15, z), 0.2); basins((-8.95, 7.25, z), 0.2, 4)


@quiet
def fahd():
    """فهد: a boy's things, his size."""
    z = 0.075; mat((-15.2, 40.6, z - 0.01), 3.6, 5.2, W_); bedding((-12.0, 36.0, z), S_, 5); garment((-14.4, 35.48, 1.45), S_, "thob", 1.35, 0.66); garment((-13.6, 35.48, 1.85), S_, "dress"); sandals((-14.6, 42.5, z), 0.4, ); chest((-16.0, 35.86, z), S_, 0.85); tanaka((-11.85, 42.6, z), 0.3)
    seat((-18.3, 41.6, z), 2.3, W_, 0, False); zabeel((-12.0, 43.9, z), 0.9, 0.3, "dates"); quern((-17.9, 44.0, z), 1.0); niche((-15.0, 35.48, 1.25), S_, lamp=True); firewood((-11.95, 41.4, z), W_, 9)
    group([lathe([(0.004, 0), (0.014, 0.008), (0.012, 0.020), (0.004, 0.026)], CHINA(), 7, (0.10 * math.cos(i * 2.4) * (i ** 0.5), 0.10 * math.sin(i * 2.4) * (i ** 0.5), 0)) for i in range(9)], "Goods", (-13.6, 41.3, z))      # كعابة


@quiet
def emir():
    """بيت الأمير: a rich man's room, and what guilt did to it."""
    z = 0.075; mat((15.0, 31.6, z - 0.01), 5.0, 9.4, W_); rug((15.0, 32.2, z), 2.6, 6.2, W_); seat((18.27, 30.4, z), 7.8, E_); kamar((16.55, 24.98, 0.04), S_, 2.8, 2.05, 5); column((15.0, 29.6, 0), 2.61, 7.2); column((15.0, 34.5, 0), 2.61, 7.2)
    chest((15.0, 36.9, z), N_, 1.26); shaddad((11.85, 32.2, z), W_); qirba((17.95, 36.0, z), 2.4); garment((17.4, 37.70, 2.0), N_, "bisht", 1.45, 1.08); khurj((11.30, 31.0, 1.7), W_); niche((11.29, 32.9, 1.2), W_); niche((13.4, 37.71, 1.2), N_, lamp=True); niche((16.3, 37.71, 1.2), N_)
    [W.dallah((14.72 + i * 0.27, 27.3, 0.20), s) for i, s in enumerate((1.7, 1.35, 1.1))]; tray((15.6, 31.0, z + 0.03), 0.5, 4); mibkhara((14.2, 31.3, z + 0.03), 0.5, 1.3); trunk((17.35, 27.6, z), E_); radio((17.33, 27.62, z + 0.385), E_ + 0.15); W.marker("RADIO_emir", (17.33, 27.62, z + 0.49), E_)


@quiet
def village(dune):
    """برا البيوت: what stood in the alley and round the square."""
    g = lambda x, y, dz=0.0: (x, y, dune(x, y) + dz)
    cloth_line((-1.55, 8.4), (1.60, 8.9), 3.35, 2, ("sadu", "thob")); cloth_line((-1.55, 14.0), (1.6, 13.6), 3.4, 8, ("thob", "quilt")); cloth_line((4.2, 24.9), (7.8, 26.6), 2.05, 5, ("bisht", "thob", "quilt"), True)
    tannur(g(-9.5, 31.4)); firewood(g(-9.95, 32.75), 0.25); zabeel(g(-9.9, 33.95), 1.0, 0.5); qirba(g(-8.8, 38.6), 0.7); manger(g(10.35, 25.9, -0.03), E_); shaddad(g(10.15, 36.4), E_); khurj((10.68, 35.4, 1.6), E_)
    manger(g(-5.6, 0.9, -0.03), math.pi * 0 + N_); firewood(g(5.7, 0.9), 0.1); zabeel(g(4.3, 0.8), 1.1, 0.2); quern(g(-9.8, 27.2), 0.3); sandals(g(-10.3, 39.6, 0.01), 0.7)


def screens(seen):
    """One tent divider at every place where the player can hide. seen = [(x, y, z, rz)]."""
    for i, (x, y, z, rz) in enumerate(seen):
        quiet(screen)((x, y, z), rz, i)


@quiet
def palms(h, hut):
    g = lambda x, y, dz=0.04: (x, y, h(x, y) + dz); x, y = hut
    qirba(g(x + 3.4, y + 1.6), 0.5); firewood(g(x + 2.9, y - 1.4), 0.5, 12); zabeel(g(x + 0.9, y - 1.0), 0.9, 0.3, "dates"); quiet(W.dallah)(g(x - 0.9, y + 0.8, 0.05), 1.2)
    for px, py, f in ((2.9, 12.4, "dates"), (-3.0, 6.4, None), (-4.0, 28.6, "dates"), (5.4, 38.0, None), (-20.5, 57.0, None), (15.0, 58.5, "dates")):
        zabeel(g(px, py), R.uniform(0.9, 1.15), R.uniform(0, 3), f)
    for px, py in ((14.9, 87.0), (5.0, 87.5)):
        manger(g(px, py, 0.0), E_ if px > 10 else W_)
    zabeel(g(6.0, 80.4), 1.0, 0.4); shaddad(g(3.3, 91.0), 0.5); ladder(g(-23.9, 58.6), 2.6, W_, 0.25)


@quiet
def roadside():
    """قدّام البقالة وداخلها."""
    z = 0.06; daybed((-4.05, 4.32, z), N_, 1.7); crates((2.25, 4.62, z), 0.06, 4); crates((1.72, 4.60, z), -0.1, 2); tyres((5.15, 4.30, z), 5); tyre((4.42, 4.55, z), 0.2, False); cooler((7.1, 5.5, 0.02), N_); cylinder((5.62, 4.55, z)); cylinder((5.95, 4.30, z), 0.85)
    for k, (x, w) in enumerate(((-4.2, 1.3), (3.2, 1.3), (4.6, 1.3))):
        for j, q in enumerate((0.53, 1.03, 1.53, 2.03)):
            shop_goods(x, 10.58, q, w, 7 * k + j)
    zabeel((-4.6, 9.2, 0.07), 1.1, 0.2, "dates"); crates((4.9, 7.4, 0.07), 1.5, 4); radio((-2.9, 8.45, 1.08), 0.2, True); cutting((-2.28, 8.27, 1.078), 0.18); W.marker("RADIO_shop", (-2.9, 8.45, 1.18)); W.marker("NEWS_2", (-2.28, 8.27, 1.09)); calendar((-1.3, 10.868, 1.72), N_, "١٤", "شعبان ١٤١٨"); tray((-1.6, 8.4, 1.08), 0.3, 3, False)
    for i in range(3):
        q = pillow((0.62, 0.40, 0.24), (KHOUS(), THOB())[i % 2], 0.05); group([q], "Furn", (0.9 + 0.1 * i, 10.3, 0.07 + 0.20 * i), 0.1 * i)
    # What the painter of shop walls was paid for.
    sign(["بنشر", "وكهرباء"], (4.95, 4.845, 2.0), (1.35, 0.95), 170, (0.40, 0.03, 0.02)); sign(["شاي", "قهوة", "ثلج"], (-4.35, 4.845, 2.25), (0.9, 1.2), 150, (0.03, 0.10, 0.22)); sign(["ماء بارد"], (7.1, 5.185, 1.02), (0.62, 0.2), 60, (0.03, 0.10, 0.22)); sign(["ممنوع التدخين"], (-1.2, -2.835, 1.02), (0.42, 0.10), 24, (0.42, 0.38, 0.30))
    w = SOOT()                                # the wires, from pole to pole
    for i in range(7):
        a = -48 + i * 14
        for y in (-19.0, -18.0):
            P = [(a + 14 * t, y, 6.0 - 0.75 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 8)]; q = join([rod(p, r, 0.012, w, 4) for p, r in zip(P, P[1:])], "Goods")


SETS = dict(
    door=lambda: [W.door((-1.2, 0.9, 0), 1.0, 2.1), W.door((0.6, 0.9, 0), 1.72, 2.3)],
    home=lambda: [kamar((0, 1.2, 0)), rug((0, -0.6, 0), 1.6, 2.6), seat((-2.9, 1.0, 0), 2.2), tray((0, -0.6, 0.03)), mibkhara((0.5, -0.9, 0.03)), mihmas((-0.9, -0.2, 0.03)), mubarrad((-0.9, -0.8, 0.03)), bellows((0.9, -0.3, 0.03)), chest((2.2, 1.0, 0)), radio((2.35, 1.0, 0.66)), recorder((1.9, 1.0, 0.66), 0.3), column((3.6, 0.9, 0), 2.5), bedding((-4.7, 1.0, 0)),
                  garment((-1.7, 1.55, 1.9)), garment((3.05, 1.55, 1.95), 0, "bisht"), niche((-3.9, 1.55, 1.1), lamp=True), food_cover((1.55, 1.5, 1.7)), sandals((1.6, -1.0, 0)), quern((-2.6, -0.6, 0)), zabeel((-3.6, -0.5, 0), full="wool"), khurj((4.9, 1.5, 1.7))],
    yard=lambda: [qirba((0, 0, 0)), shaddad((1.5, 0, 0)), screen((-1.7, 0.4, 0)), tannur((-3.2, 0.4, 0)), firewood((3.0, 0, 0)), manger((-3.4, -1.0, 0)), zabeel((0.9, -0.9, 0), full="dates"), palm_climb((4.0, 1.5, 1.6)), ladder((4.6, 0.6, 0)), cloth_line((0.4, 1.4), (4.0, 1.4)), mat((2.6, -1.0, 0), 0.9, 1.6)],
    era=lambda: [trunk((-2.3, 0.6, 0)), radio((-2.3, 0.6, 0.385)), recorder((-1.5, 0.0, 0.0), 0.2), newspaper((-0.75, -0.8, 0.0), 0.0), primus((-0.75, 0.4, 0)), sewing((0.1, 0.0, 0), -0.2), thermos((0.7, 0.2, 0)), tanaka((1.2, 0.5, 0)), basins((1.2, -0.4, 0)), calendar((0.4, 1.54, 1.3)), cutting((0.1, -0.9, 0.0)), radio((2.0, 0.2, 0), 0.0, True)],
    station=lambda: [tyres((0, 0, 0)), crates((1.1, 0, 0)), cooler((2.5, 0.4, 0)), cylinder((3.6, 0.2, 0)), daybed((-1.9, 0.4, 0)), tyre((-3.5, 0.4, 0), 0, False), shop_goods(-3.6, -0.6, 0.0, 1.3, 3), shop_goods(-2.0, -0.8, 0.0, 1.3, 4), shop_goods(-0.2, -1.0, 0.0, 1.3, 5)])

if __name__ == "__main__":
    sys.modules["household"] = sys.modules["__main__"]
    import human as H, scene as S
    H.reset(); S.setup(1180, 600, 10); MUD(); W.ground("Sand", (16, 12), 0.6, lambda x, y: 0, MUD()); box("W", (0, 1.8, 0), (14, 0.5, 3.0), MUD(), 0.3, 0.02, 0.02); [f() for f in [SETS[sys.argv[2] if len(sys.argv) > 2 else "home"]]]
    for m in bpy.data.materials:             # show the painted tiles, as the game will
        if K.MAPS.get(m.name):
            a, nr, g = K.MAPS[m.name]; t = m.node_tree; b = t.nodes["Principled BSDF"]; i = t.nodes.new("ShaderNodeTexImage"); i.image = M.np_image(m.name + "_v", a); q = t.nodes.new("ShaderNodeTexImage"); q.image = M.np_image(m.name + "_w", nr, False); k = t.nodes.new("ShaderNodeNormalMap"); t.links.new(q.outputs[0], k.inputs["Color"]); t.links.new(k.outputs[0], b.inputs["Normal"]); t.links.new(i.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 1 - float(g.mean())
    sc = bpy.context.scene; cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); C.link(cam); cam.data.lens = 26; sc.camera = cam; cam.location = (0, -5.6, 2.1); cam.rotation_euler = (Vector((0, 0.6, 0.85)) - cam.location).to_track_quat("-Z", "Y").to_euler(); sc.view_settings.exposure = 0.4
    if len(sys.argv) > 3:                    # look closer at x
        x = float(sys.argv[3]); cam.data.lens = 40; cam.location = (x, -2.7, 1.5); cam.rotation_euler = (Vector((x, 0.1, 0.30)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    S.light("AREA", (-3, -4, 4.5), (0, 0.5, 0.6), 420, (1.0, 0.84, 0.66), 1.2); S.light("AREA", (5, -3, 3), (1, 1, 0.6), 130, (0.75, 0.85, 1.0), 1.5); print("tris", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)); sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
