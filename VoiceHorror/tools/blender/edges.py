"""حدود الأماكن: what stops the player is something he can see. A camel fence and a drift along the highway, limestone
ledges and old mud walls round the Hijra. The invisible ribbons (worlds.bound) stay behind them as a safety net."""
import math
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector, noise
import worlds as W, cave as K, household as Q, najdi as N
from worlds import box, cyl, new, join, WOOD, _get


def _along(pts, step):
    """Points every `step` metres along a path, with the outward normal (the inside of the place is on the left)."""
    P = [Vector((*p, 0)) for p in pts]; out = []; s = 0.0
    for i, (a, b) in enumerate(zip(P, P[1:])):
        d = b - a; L = d.length; d /= L; n = max(1, round(L / step))
        for k in range(n + (i == len(P) - 2)):
            out.append([a + d * (L * k / n), Vector((d.y, -d.x, 0)), s + L * k / n])
        s += L
    for i in range(len(out)):                    # corners are turned, not folded
        w = [out[j][1] for j in range(max(0, i - 5), min(len(out), i + 6))]; m = sum(w, Vector()); out[i].append(m.normalized() if m.length > 1e-3 else out[i][1])
    return [(p, n2, s) for p, n1, s, n2 in out]


@Q.quiet
def ledge(pts, ground, h=3.4, seed=1, rubble=14, low=0.55, ends=True):
    """جال: a broken shelf of the same limestone the sinkhole is in. Every bed stands a little back from the one under it."""
    rock = _get("pit", lambda: K.bedded("PitRock", 81, (0.20, 0.145, 0.095), (0.46, 0.355, 0.245), 0.1, 10)); T = K.SIZE.get("PitRock", 4.0); r = np.random.default_rng(seed); A = _along(pts, 0.22); S_ = A[-1][2]
    lev = np.concatenate([np.linspace(-0.12, 1.0, 34), [1.0, 1.0, 1.0, 1.0]]); back = [0] * 34 + [0.5, 1.4, 3.2, 6.0]; V, UV = [], []
    for p, n, s in A:
        H = h * (0.78 + 0.34 * noise.noise(Vector((s * 0.16, seed, 1))) + 0.16 * noise.noise(Vector((s * 0.7, seed, 2)))); H = max(H, h * low)
        if ends:
            H *= min(1.0, 0.35 + 0.65 * min(s, S_ - s) / 2.2)
        bay = 0.55 + 0.55 * noise.noise(Vector((s * 0.33, seed, 5))) + 0.22 * noise.noise(Vector((s * 1.3, seed, 6))); c = 0.0; last = None; g0 = ground(p.x, p.y)
        for j, (t, b) in enumerate(zip(lev, back)):
            z = t * H; q = z + 0.16 * noise.noise(Vector((s * 0.25, seed, 3))); d = max(0.02, bay + 0.10 * z + 0.95 * float(K.bed(q / 0.62, seed)) + 0.12 * noise.fractal(Vector((s * 1.6, z * 1.9, seed)), 0.9, 2, 4)) + b
            if b:
                z += 0.10 * noise.noise(Vector((s * 0.6, b, seed))) - 0.05 * b
            v = p + n * d; v.z = g0 + z if b < 6 else ground(v.x, v.y) - 0.4; c += (v - last).length if last else 0; last = v; V.append(v[:]); UV.append((s / T, c / T))
    n, m = len(lev), len(A); I = np.arange(n * m).reshape(m, n); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], 2).reshape(-1, 4); me = bpy.data.meshes.new("Ledge"); me.from_pydata(V, [], F.tolist())
    me.materials.append(rock); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); l = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); l.data.foreach_set("uv", np.array(UV)[idx].ravel()); me.set_sharp_from_angle(angle=math.radians(50))
    o = W.C.link(bpy.data.objects.new("Ledge", me)); o["own_uv"] = 1; N.whole(o)
    for _ in range(rubble):                      # what has come down from it
        p, nn, s = A[int(r.integers(4, len(A) - 4))]; k = r.uniform(0.16, 0.55); q = p + nn * r.uniform(0.05, 0.55); box("Boulder", (q.x, q.y, ground(q.x, q.y) - 0.35 * k), (k * 1.5, k * 1.15, k * 0.85), rock, 0.12, 0.05, 0.06, r.uniform(0, 3))
    return o


@Q.quiet
def camel_fence(pts, ground, h=1.55, seed=1, name="TrimFence"):
    """شبك الإبل: what every Saudi highway has on both sides. Steel posts, wire, and what the wind has left in it."""
    r = np.random.default_rng(seed); iron = _get("fencepost", lambda: W.paint("FencePost", (0.30, 0.30, 0.27), 0.62)); wire = _get("fencewire", lambda: W.M.flat("FenceWire", (0.115, 0.105, 0.095), 0.55, 0.6)); A = _along(pts, 0.32); posts, W_ = [], bmesh.new(); tops = []

    def strand(a, b, t):
        d = (b - a).normalized(); u = d.orthogonal().normalized() * t; w = d.cross(u); R_ = [[W_.verts.new(e + (u * math.cos(q) + w * math.sin(q))) for q in (0, 2.1, 4.2)] for e in (a, b)]
        for i in range(3):
            W_.faces.new((R_[0][i], R_[0][(i + 1) % 3], R_[1][(i + 1) % 3], R_[1][i]))
    sag = lambda s: 0.045 * math.sin(math.pi * ((s / 2.88) % 1)) + 0.05 * noise.noise(Vector((s * 0.12, seed, 0)))
    last = None
    for i, (p, n, s) in enumerate(A):
        g = ground(p.x, p.y); lean = 0.06 * noise.noise(Vector((s * 0.09, seed, 7))); P = lambda z: Vector((p.x + n.x * lean * z, p.y + n.y * lean * z, g + z))
        if i % 9 == 0 or i == len(A) - 1:
            a, b = P(-0.2), P(h + 0.10 + r.uniform(-0.04, 0.05)); posts.append(cyl("Post", a, 0.030, (b - a).length, iron, 7, 0.028, 2, 0.003, axis=tuple(b - a + Vector((r.normal(0, 0.02), r.normal(0, 0.02), 0)))))
        row = [P(z - sag(s) * (z / h)) for z in (0.12, 0.34, 0.56, 0.80, 1.06, 1.30, h)]
        if last:
            [strand(a, b, 0.0055) for a, b in zip(last, row)]
        strand(row[0], row[-2], 0.0040); last = row
        if r.random() < 0.05:                    # a scrap of sacking caught on the wire
            q = Q.whole(new("P", _rag(r), Q.THOB())); q.data.transform(Matrix.Translation(row[int(r.integers(1, 4))] - n * 0.02) @ Matrix.Rotation(math.atan2(n.x, -n.y) + math.pi, 4, "Z")); posts.append(q)
    W_.normal_update(); o = new(name, W_, wire, True); return N.whole(join([o] + posts, name))


def _rag(r):
    bm = bmesh.new(); w, d = r.uniform(0.10, 0.22), r.uniform(0.18, 0.42); G = [[bm.verts.new((w * (i / 3 - 0.5) * (1 - 0.35 * j / 4 * r.random()), -0.02 * math.sin(i * 2 + j), -d * j / 4 - (0.05 * r.random() if j == 4 else 0))) for i in range(4)] for j in range(5)]
    for j in range(4):
        for i in range(3):
            q = (G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]); bm.faces.new(q)
    g = bmesh.ops.duplicate(bm, geom=list(bm.faces)); bmesh.ops.reverse_faces(bm, faces=[f for f in g["geom"] if isinstance(f, bmesh.types.BMFace)]); return bm


@Q.quiet
def drift(x0, y, ground, sand, width=17.0, h=2.3):
    """طعس زاحف: the dune that has walked over the road. Steep on the side the wind drops it."""
    def z(x, yy):
        u = (x - x0 - 0.9 * noise.noise(Vector((yy * 0.35, 3, 1))) - ((yy - y) / 6.5) ** 2 * 1.1); a = max(0.0, 1 - ((yy - y) / (width / 2)) ** 2) ** 0.8
        f = min(1.0, max(0.0, u / 3.7)); f = f * f * (3 - 2 * f) if u < 3.7 else max(0.0, 1 - (u - 3.7) / 17.0) ** 1.5
        return ground(x, yy) - 0.10 + a * f * (h + 0.35 * noise.noise(Vector((x * 0.2, yy * 0.2, 9)))) + (0.02 * noise.noise(Vector((x * 1.1, yy * 1.1, 2))) if a * f > 0.02 else 0)
    o = W.ground("Sand", (24.0, width + 1.0), 0.33, z, sand, (x0 + 11.0, y)); o.name = "Drift"; return o


@Q.quiet
def road_block(x, y0, y1, ground):
    """The road department's drums and planks, from the winter the sand came."""
    red = _get("strip", None); white = _get("cream", None); dr = _get("drum", None); r = np.random.default_rng(12); n = 5; ys = np.linspace(y0 + 0.45, y1 - 0.45, n)
    for i, y in enumerate(ys):
        cyl("Drum", (x + r.uniform(-0.12, 0.12), y, ground(x, y) - 0.03), 0.29, 0.88, dr, 24)
    for a, b in zip(ys, ys[1:]):
        L = b - a; k = max(3, round(L / 0.42))
        for z in (0.88,):
            t = r.uniform(-0.03, 0.03)
            for i in range(k):
                box("Plank", (x + t, a + (i + 0.5) * L / k, ground(x, a) + z), (0.035, L / k, 0.17), (red, white)[i % 2], 0, 0, 0.002)
    m = (ys[1] + ys[2]) / 2; g = ground(x, m); [cyl("Post", (x + 0.12, m + s * 0.62, g), 0.028, 2.05, _get("fencepost", lambda: W.paint("FencePost", (0.30, 0.30, 0.27), 0.62)), 8) for s in (-1, 1)]
    box("Plank", (x + 0.07, m, g + 1.22), (0.03, 1.5, 0.80), white, 0, 0.002, 0.004); Q.sign(["الطريق مقفول", "رمال زاحفة"], (x + 0.05, m, g + 1.62), (1.42, 0.72), 150, (0.33, 0.03, 0.02), "lalezar.ttf", -math.pi / 2, worn=0.2)


# ---------------------------------------------------------------- Where they stand

@Q.quiet
def station(ground):
    g = lambda x, y: ground(x, y) * (0.12 if -8 < x < 13 and -6 < y < 13 else 1.0); road = lambda x, y: max(0.02, g(x, y)); sand = bpy.data.objects["Desert"].data.materials[0]
    camel_fence([(-50, -17.05), (13.6, -17.05)], g, seed=1); camel_fence([(14.55, -8.9), (14.55, 12.85), (-9.05, 12.85), (-9.05, -8.0), (-50, -8.0)], g, seed=2)
    drift(14.6, -13.0, g, sand); road_block(13.7, -16.9, -8.9, road)
    r = np.random.default_rng(5)                 # sand banked against the foot of the wire
    for (ax, ay), (bx, by) in (((-9.3, 12.6), (2, 12.95)), ((14.4, 2), (14.7, 12.6))):
        L = math.dist((ax, ay), (bx, by)); o = W.ground("Sand", (L, 1.7), 0.28, lambda x, y: 0.0, sand); a = math.atan2(by - ay, bx - ax)
        for v in o.data.vertices:
            e = max(0, 1 - (v.co.y / 0.85) ** 2) * max(0, 1 - (2 * v.co.x / L) ** 2) ** 0.5; q = Matrix.Rotation(a, 3, "Z") @ v.co + Vector(((ax + bx) / 2, (ay + by) / 2, 0)); v.co = (q.x, q.y, g(q.x, q.y) - 0.06 + 0.42 * e * (0.7 + 0.5 * noise.noise(Vector((q.x * 0.5, q.y * 0.5, 4)))))
        o.name = "Bank"


@Q.quiet
def hijra(dune):
    # Round the sinkhole: the shelf it broke through.
    ledge([(9.05, 59.7), (9.05, 85.0), (-9.3, 85.0)], dune, 3.6, 3, 26, ends=False)
    # Where he came down: the shelf behind, two field walls that lead in to the first houses.
    ledge([(-7.2, -9.05), (7.2, -9.05)], dune, 2.9, 5, 20, ends=False)
    N.fence((-3.8, 1.9), (-3.8, -10.3), 2.05, 0.05, worn=3, crowned=False); N.fence((3.8, -10.3), (3.8, 1.9), 2.05, 0.05, worn=3, crowned=False)
    # The ways out between the houses were walled up too.
    for a, b, h in (((-9.95, 10.8), (-9.95, 12.4), 2.7), ((9.55, 9.3), (9.55, 10.8), 2.7), ((-11.05, 22.3), (-11.05, 23.8), 2.7), ((-11.15, 44.9), (-11.15, 47.1), 2.9), ((12.15, 37.9), (12.15, 47.1), 2.9)):
        N.fence(a, b, h, 0.05, worn=1, crowned=False)


@Q.quiet
def items():
    """What the families left in each other's houses: the baby's quilt and the marks the small things lie on."""
    z = 0.105; o = [Q.pillow((0.60, 0.34, 0.11), Q.QUILT(0), 0.05), Q.pillow((0.30, 0.345, 0.075), Q.THOB(), 0.03)]; o[1].data.transform(Matrix.Translation((0.10, 0, 0.07)))
    s = Q.group(o, "Swaddle", (-8.2, 6.9, 0.69), math.pi / 2); s.name = "KEEP_NC_SWADDLE"
    W.marker("ITEM_pestle", (-14.75, 39.62, z), 0.5); W.marker("ITEM_camel", (-3.35, 4.75, z), 0.9); W.marker("ITEM_swaddle", (-7.0, 12.95, 0.235), 0.2)


