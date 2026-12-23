"""What Nayef carries, and the bucket he sings up from the well: his lantern, his father's camel stick (المشعاب) and the samri drum (الطار).
Lengths are life size; +Z here is +Y in Unity and -Y here is +Z there.
   python props.py preview <outdir>
   python props.py export <Assets/_Project/Art/Characters> [Lantern] [Stick] [Drum] [Bucket]"""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import human as H, garments as C, mats as M, scene as S
from mathutils import Vector, Matrix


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


def outward(o, away):
    """Unity draws one side of a face: turn the mesh so its normals follow away(centre)."""
    if sum(p.normal.dot(away(p.center)) * p.area for p in o.data.polygons) < 0:
        o.data.flip_normals()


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


def curve(pts, r, res=5):
    cu = bpy.data.curves.new("w", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.resolution_u = res; s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts):
        b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    o = C.link(bpy.data.objects.new("w", cu)); C.activate(o); bpy.ops.object.convert(target="MESH"); bpy.ops.object.shade_smooth(); return bpy.context.object


# ---------------------------------------------------------------- المشعاب

STICK_UP, STICK_DOWN, HOOK_R = 0.325, 0.47, 0.034


def swept(name, path, radius, seg=20, strip=0.12):
    """A tube along a path in the YZ plane. radius(i, angle, distance) in metres; angle 0 looks at +Y, the player's side.
    The UVs are in metres, cut into short strips so a long thin thing packs well."""
    path = [Vector(p) for p in path]; s = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(path, path[1:])])]); ang = np.linspace(-np.pi, np.pi, seg + 1)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); R = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); x = Vector((1, 0, 0)); y = t.cross(x)
        R.append([bm.verts.new(p + (y * math.cos(a) + x * math.sin(a)) * radius(i, a, s[i])) for a in ang[:-1]])
    for i in range(len(R) - 1):
        k = int(s[i] / strip)
        for j in range(seg):
            f = bm.faces.new((R[i][j], R[i][(j + 1) % seg], R[i + 1][(j + 1) % seg], R[i + 1][j])); f.smooth = True
            for l, (a, b) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                l[uv].uv = (k * 0.2 + a / seg * 0.085, s[b] - k * strip)
    for ring in (R[0], R[-1]):
        f = bm.faces.new(ring); f.smooth = True
        for l, a in zip(f.loops, ang):
            l[uv].uv = (-0.1 + 0.01 * math.cos(a), (0 if ring is R[0] else 0.05) + 0.01 * math.sin(a))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return C.link(bpy.data.objects.new(name, me))


def stick_wood():
    """Sidr wood rubbed dark and shiny by a life in one man's hand."""
    g = M.G("StickWood"); v = g.coord(scale=(9, 9, 0.8), warp=0.02); n = g.noise(v, 14, 8, 0.65, 0.4); fine = g.noise(g.coord(scale=(6, 6, 0.35)), 95, 4)
    c = g.mix(n, (0.085, 0.036, 0.016), (0.27, 0.135, 0.062)); c = g.mix(g.math("MULTIPLY", fine, 0.5), c, (0.055, 0.024, 0.012))
    ck = g.ramp(g.noise(g.coord(scale=(5, 5, 0.22)), 26, 3), (0.32, 1.0), (0.37, 0.0)); c = g.mix(g.math("MULTIPLY", ck, 0.85), c, (0.014, 0.008, 0.005))
    dark = g.n("Attribute", attribute_name="Dark").outputs["Fac"]; c = g.mix(dark, c, (0.020, 0.010, 0.006))
    b = g.bump(g.math("SUBTRACT", n, ck), 0.45, 0.0020); b = g.bump(fine, 0.25, 0.0008, b)
    return g.out(Base_Color=c, Roughness=g.mix(n, (0.36,) * 3, (0.56,) * 3), Normal=b)


def leather(color=(0.115, 0.045, 0.020)):
    g = M.G("Leather"); v = g.coord(); e = g.n("Attribute", attribute_name="Dark").outputs["Fac"]
    c = g.mix(g.noise(v, 60, 6), color, tuple(x * 0.45 for x in color)); c = g.mix(e, c, (0.018, 0.009, 0.006)); w = g.ramp(g.noise(v, 130, 5, 0.7), (0.52, 0.0), (0.70, 1.0)); c = g.mix(g.math("MULTIPLY", w, 0.35), c, (0.32, 0.17, 0.085))
    cell = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=v, i_Scale=520.0).outputs[0], (0.0, 0.0), (0.12, 1.0))
    return g.out(Base_Color=c, Roughness=0.58, Normal=g.bump(cell, 0.35, 0.0010))


def mishaab():
    """A herder's stick with the hooked head it is named for. The origin is the middle of its leather grip."""
    side = math.radians(58)      # the hook opens to the player's left, where its outline shows; the notches still face the eye
    rng = np.random.default_rng(11); zs = np.arange(-STICK_DOWN, STICK_UP, 0.006); path = [(0.004 * math.sin(z * 9), 0.005 * math.sin(z * 7 + 1), z) for z in zs]
    keep = lambda z: min(1, abs(z) / 0.10); path = [(x * keep(z), y * keep(z), z) for x, y, z in path]; ox, oy, oz = path[-1]
    turn = np.linspace(0, math.radians(205), 34)[1:]; path += [(ox, oy - HOOK_R * (1 - math.cos(a)), oz + HOOK_R * math.sin(a)) for a in turn]
    n = len(path); ns = len(zs); knots = [(-0.31, 1.0, 0.0022), (-0.17, -2.0, 0.0017), (0.13, 2.4, 0.0020), (0.285, -0.9, 0.0026)]; notch = [0.175 + 0.0085 * k for k in range(7)]      # one cut for every year of the boy on his shoulders

    def z_of(i):
        return zs[i] if i < ns else None

    def r(i, a, s):
        q = i / (n - 1); base = 0.0100 + 0.0032 * q + 0.0004 * math.sin(3 * a + s * 23) + 0.0003 * math.sin(2 * a - s * 51); z = z_of(i)
        if z is None:
            h = (i - ns) / (n - ns - 1); return base * (1 + 0.16 * math.sin(math.pi * min(1, h * 1.05))) * (1 if h < 0.93 else math.sqrt(max(0.05, 1 - ((h - 0.93) / 0.075) ** 2)))
        for kz, ka, kh in knots:
            d = math.atan2(math.sin(a - ka), math.cos(a - ka)); base += kh * math.exp(-((z - kz) / 0.011) ** 2 - (d / 0.75) ** 2)
        for nz in notch:
            base -= 0.0034 * math.exp(-((z - nz) / 0.0019) ** 2) * max(0, math.cos(a - side)) ** 2
        return base
    # Finer rings where the notches are cut.
    zs2 = np.unique(np.concatenate([zs, np.arange(0.168, 0.234, 0.0011)])); path = [p for p in path[ns:]]; body = []
    for z in zs2:
        body.append((0.004 * math.sin(z * 9) * keep(z), 0.005 * math.sin(z * 7 + 1) * keep(z), z))
    path = body + path; zs = zs2; ns = len(zs); n = len(path)
    o = swept("shaft", path, r, 24); co = [v.co.copy() for v in o.data.vertices]
    attr(o, "Dark", lambda i: max([math.exp(-((co[i].z - nz) / 0.0017) ** 2) * max(0, math.cos(-math.pi + 2 * math.pi * (i % 24) / 24 - side)) ** 2 for nz in notch]) if co[i].z < 0.24 and co[i].z > 0.16 else 0)
    o.data.materials.append(stick_wood())
    # The grip: one long thong wound tight, bound off with brass wire.
    zg = np.arange(-0.078, 0.0785, 0.0011); pitch = 0.0125; saw = lambda z, a: ((z / pitch + a / (2 * math.pi)) % 1.0); lap = lambda f: min(1, f / 0.10) * (1 - 0.35 * f)
    w = swept("wrap", [(0, 0, z) for z in zg], lambda i, a, s: 0.0140 + 0.0019 * lap(saw(zg[i], a)) * min(1, (0.079 - abs(zg[i])) / 0.004) + 0.0002 * math.sin(5 * a + s * 90), 28)
    attr(w, "Dark", lambda i: 0.8 * math.exp(-(min(saw(zg[min(i // 28, len(zg) - 1)], -math.pi + 2 * math.pi * (i % 28) / 28), 1 - saw(zg[min(i // 28, len(zg) - 1)], -math.pi + 2 * math.pi * (i % 28) / 28)) / 0.07) ** 2)); w.data.materials.append(leather())
    brass = M.G("Brass"); v = brass.coord(); k = brass.ramp(brass.noise(v, 70, 6, 0.7), (0.42, 0.0), (0.66, 1.0)); brass.out(Base_Color=brass.mix(k, (0.46, 0.27, 0.085), (0.10, 0.065, 0.030)), Metallic=0.85, Roughness=brass.mix(k, (0.30,) * 3, (0.65,) * 3)); parts = [o, w]
    for z0, turns in ((-0.080, 6), (0.076, 6), (0.243, 4)):
        th = np.linspace(0, 2 * math.pi * turns, 16 * turns + 1); rad = 0.0146 if abs(z0) < 0.1 else 0.0131; q = curve([(rad * math.cos(a) + (0.0033 if z0 > 0.2 else 0), rad * math.sin(a) + (0.0019 if z0 > 0.2 else 0), z0 + 0.0017 * a / (2 * math.pi)) for a in th], 0.00095, 1); q.data.materials.clear(); q.data.materials.append(brass.m); parts.append(q)
    # An iron shoe worn by the road, and two thongs left hanging from the binding.
    e = path[0]; iron = M.flat("Shoe", (0.075, 0.068, 0.062), 0.55, 0.8); f = swept("shoe", [(e[0], e[1], e[2] + d) for d in (-0.012, -0.010, -0.004, 0.012, 0.030, 0.0305)], lambda i, a, s: (0.004, 0.0095, 0.0118, 0.0122, 0.0120, 0.0100)[i], 24); f.data.materials.append(iron); parts.append(f)
    for q in parts:
        q.data.transform(Matrix.Rotation(side, 4, "Z"))
    for sx, ln in ((1, 0.085), (-0.3, 0.060)):
        q = curve([(0.0125, 0.007 * sx, 0.247), (0.0200, 0.012 * sx, 0.254), (0.0240, 0.014 * sx, 0.240), (0.0215, 0.013 * sx, 0.240 - ln * 0.6), (0.0235, 0.015 * sx, 0.240 - ln)], 0.0016, 6); q.data.materials.clear(); q.data.materials.append(leather((0.075, 0.030, 0.014))); parts.append(q)
    for q in parts:
        for a in ("Dark",):
            if a not in q.data.attributes:
                attr(q, a, lambda i: 0)
    return join("Stick", parts)


# ---------------------------------------------------------------- الطار

DR, DH = 0.200, 0.030        # radius, half depth


def frieze(w=2048, h=256, n=28):
    """Hand-painted band for the rim: triangles and dots, as on the doors of the village. RGB + how much paint is there."""
    y, x = np.mgrid[0:h, 0:w]; u = x / w * n; v = 1 - y / h; rng = np.random.default_rng(5); wob = np.interp(x[0], np.linspace(0, w, 80), rng.normal(0, 0.012, 80))[None]; v = v + wob; f = np.abs((u + 0.05 * wob * 8) % 1 - 0.5) * 2; red, blk, cream = (np.array(c) for c in ((0.40, 0.055, 0.030), (0.035, 0.028, 0.026), (0.66, 0.55, 0.36)))
    im = np.zeros((h, w, 4)); put = lambda m, c: im.__setitem__(m, (*c, 1)); put((v > 0.10) & (v < 0.90), red); up = (v > 0.20) & (v < 0.55) & (f < 1 - (v - 0.20) / 0.35); dn = (v > 0.48) & (v < 0.80) & (1 - f < (v - 0.48) / 0.32 * 0.9); put(dn, blk); put(up, cream); put(((((u % 1) - 0.5) / n * w) ** 2 + ((v - 0.32) * h) ** 2) < 81, blk)
    for a in (0.135, 0.865):
        put(np.abs(v - a) < 0.022, cream)
    return im


def headring(size=1024):
    """The faded henna drawing on the skin."""
    y, x = np.mgrid[0:size, 0:size]; x = (x + 0.5) / size * 2 - 1; y = 1 - (y + 0.5) / size * 2; r = np.hypot(x, y); a = np.arctan2(y, x) / (2 * np.pi); rng = np.random.default_rng(9)
    n = 24; f = np.abs((a * n) % 1 - 0.5) * 2; m = np.zeros((size, size)); r = r + 0.006 * np.sin(a * 2 * np.pi * 5 + 1) + 0.004 * np.sin(a * 2 * np.pi * 13)
    m[(r > 0.72) & (r < 0.85) & (f < 1 - (r - 0.72) / 0.13)] = 1; m[np.abs(r - 0.70) < 0.008] = 1; m[np.abs(r - 0.875) < 0.010] = 1; m[(np.hypot((((a * n + 0.5) % 1) - 0.5) / n * 2 * np.pi * 0.80, r - 0.815) < 0.017)] = 1
    b = 8; k = np.cos(((a * b) % 1 - 0.5) * 2 * np.pi / b); star = r * np.where(np.abs((a * b) % 1 - 0.5) < 0.5, 1, 1); g = np.abs((a * b) % 1 - 0.5) * 2; m[(star > 0.17) & (star < 0.17 + 0.17 * g ** 1.6)] = 1; m[np.abs(r - 0.155) < 0.007] = 1
    return np.repeat(m[..., None], 3, 2)


def tar():
    """The samri drum: goat skin nailed over a painted rim. No jingles; that is another drum. The skin faces +Z."""
    rng = np.random.default_rng(3); seg = 128; ang = np.linspace(0, 2 * np.pi, seg, endpoint=False); wall = 0.011
    ring = lambda r, z: [((r[i] if hasattr(r, "__len__") else r) * math.cos(a), (r[i] if hasattr(r, "__len__") else r) * math.sin(a), z[i] if hasattr(z, "__len__") else z) for i, a in enumerate(ang)]
    warp = 0.0012 * np.sin(2 * ang + 0.6) + 0.0006 * np.sin(5 * ang)
    # The rim.
    prof = [(DR - 0.001, -DH), (DR, -DH + 0.0015), (DR, 0.0), (DR, DH - 0.001), (DR - 0.002, DH), (DR - wall + 0.002, DH), (DR - wall, DH - 0.002), (DR - wall, 0.0), (DR - wall, -DH + 0.0015), (DR - wall + 0.001, -DH), (DR - 0.001, -DH)]
    rim = tube_mesh("rim", [ring(r + warp, z) for r, z in prof]); g = M.G("Rim"); v = g.coord(); im = M.np_image("Frieze", frieze()); al = M.np_image("FriezeMask", np.repeat(frieze()[..., 3:], 3, 2), False)
    # Planar around the rim: angle and height, straight from the vertices so the paint stays put.
    uv = rim.data.uv_layers[0]; me = rim.data
    for p in me.polygons:
        th = [math.atan2(me.vertices[me.loops[l].vertex_index].co.y, me.vertices[me.loops[l].vertex_index].co.x) / (2 * math.pi) % 1 for l in p.loop_indices]; hi = max(th)
        for l, a in zip(p.loop_indices, th):
            uv.data[l].uv = (a + (1 if hi - a > 0.5 else 0), (me.vertices[me.loops[l].vertex_index].co.z + DH) / (2 * DH))
    outer = np.array([1.0 if (i // seg) in (1, 2, 3) else 0.0 for i in range(len(me.vertices))]); attr(rim, "Outer", lambda i: outer[i]); wv = g.coord(scale=(1.2, 1.2, 14)); n = g.noise(wv, 16, 7, 0.65, 0.3); c = g.mix(n, (0.10, 0.052, 0.026), (0.26, 0.155, 0.082))
    worn = g.ramp(g.noise(v, 34, 9, 0.75), (0.40, 1.0), (0.56, 0.0)); paint = g.math("MULTIPLY", g.math("MULTIPLY", g.image(al), g.n("Attribute", attribute_name="Outer").outputs["Fac"]), g.math("SUBTRACT", 1.0, g.math("MULTIPLY", worn, 0.9)))
    c = g.mix(paint, c, g.mix(g.math("MULTIPLY", g.noise(v, 50, 4), 0.5), g.image(im), (0.10, 0.07, 0.05))); g.out(Base_Color=c, Roughness=g.mix(paint, (0.82,) * 3, (0.60,) * 3), Normal=g.bump(g.math("ADD", g.math("MULTIPLY", n, 0.6), g.math("MULTIPLY", paint, 0.35)), 0.5, 0.0022)); rim.data.materials.append(g.m)
    # The skin: stretched flat, folded over the edge, its hem uneven.
    hem = DH - 0.017 + 0.0032 * np.sin(3 * ang + 1) + 0.0022 * np.sin(7 * ang) + rng.normal(0, 0.0008, seg); pull = 0.0007 * np.abs(np.sin(ang * 15)); top = DH + 0.0012
    rows = [ring(DR * k, top - 0.0016 * (1 - k ** 6)) for k in (0.004, 0.06, 0.14, 0.24, 0.34, 0.44, 0.54, 0.64, 0.73, 0.81, 0.88, 0.94)] + [ring(DR - 0.004, top + 0.0002), ring(DR + 0.0002 + warp, top - 0.0006), ring(DR + 0.0016 + warp, top - 0.0028), ring(DR + 0.0018 + warp + pull, (top - 0.0028) * 0.5 + hem * 0.5), ring(DR + 0.0017 + warp + pull * 1.6, hem), ring(DR + 0.0002 + warp, hem - 0.0002)]
    hide = tube_mesh("hide", rows); under = tube_mesh("under", [ring(DR * k - (0.0 if k < 0.9 else wall), DH - 0.0010 - 0.0016 * (1 - k ** 6)) for k in (1.0, 0.8, 0.5, 0.25, 0.004)]); L = hide.data
    for o in (hide, under):
        me = o.data
        for l in me.loops:
            q = me.vertices[l.vertex_index].co; rr = math.hypot(q.x, q.y); e = 1 + max(0, (top - 0.0004 - q.z)) * 12 if o is hide and rr > DR * 0.97 else 1; me.uv_layers[0].data[l.index].uv = (0.5 + q.x / DR * 0.5 * e, 0.5 + q.y / DR * 0.5 * e)
    outward(rim, lambda c: c - Vector((c.x, c.y, 0)).normalized() * (DR - wall / 2)); outward(hide, lambda c: c); outward(under, lambda c: Vector((0, 0, -1)))
    parts = [rim]
    for o, inside in ((hide, 0), (under, 1)):
        g = M.G("Hide" + str(inside)); v = g.coord(); mask = g.image(M.np_image("Henna", headring(), False))
        R_ = g.n("VectorMath", operation="LENGTH", i_0=g.n("VectorMath", operation="MULTIPLY", i_0=g.n("TexCoord").outputs["Object"], i_1=(1, 1, 0)).outputs[0]).outputs[1]
        c = g.mix(g.noise(v, 11, 8, 0.6, 0.4), (0.56, 0.415, 0.245), (0.34, 0.215, 0.115)); blot = g.ramp(g.noise(v, 6.5, 6, 0.6, 0.8), (0.44, 0.0), (0.64, 1.0)); c = g.mix(g.math("MULTIPLY", blot, 0.60), c, (0.23, 0.130, 0.066))
        vein = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=g.coord(warp=0.16), i_Scale=13.0).outputs[0], (0.0, 1.0), (0.045, 0.0)); vein = g.math("MULTIPLY", vein, g.ramp(g.noise(v, 8, 3), (0.48, 0.0), (0.62, 1.0))); c = g.mix(g.math("MULTIPLY", vein, 0.26), c, (0.25, 0.12, 0.065))
        # Years of palms darkened it off centre, and the well left a tide mark.
        d = g.n("VectorMath", operation="DISTANCE", i_0=g.n("TexCoord").outputs["Object"], i_1=(-0.045, -0.055, DH)).outputs[1]; c = g.mix(g.math("MULTIPLY", g.ramp(g.math("ADD", d, g.math("MULTIPLY", g.noise(v, 30, 5), 0.030)), (0.035, 1.0), (0.105, 0.0)), 0.62), c, (0.145, 0.075, 0.037))
        tide = g.ramp(g.math("ADD", g.n("SeparateXYZ", i_0=g.n("TexCoord").outputs["Object"]).outputs[1], g.math("MULTIPLY", g.noise(v, 9, 6), 0.09)), (0.148, 0.0), (0.158, 1.0), (0.164, 0.25), (0.20, 0.35)); c = g.mix(g.math("MULTIPLY", tide, 0.55), c, (0.16, 0.090, 0.050))
        c = g.mix(g.ramp(R_, (0.176, 0.0), (0.203, 0.55)), c, (0.17, 0.095, 0.050)); fade = g.ramp(g.noise(v, 26, 8, 0.72), (0.36, 0.15), (0.58, 0.85))
        if not inside:
            c = g.mix(g.math("MULTIPLY", g.math("MULTIPLY", mask, g.ramp(R_, (0.186, 1.0), (0.188, 0.0))), fade), c, (0.155, 0.032, 0.016))
        b = g.bump(vein, 0.35, 0.0012); b = g.bump(g.noise(v, 110, 5, 0.6), 0.30, 0.0010, b); g.out(Base_Color=c, Roughness=g.mix(blot, (0.46,) * 3, (0.64,) * 3), Normal=b); o.data.materials.append(g.m); parts.append(o)
    # Nails through the hem, and a twisted cord over them.
    nail = M.flat("Nail", (0.21, 0.125, 0.055), 0.42, 0.85); bm = bmesh.new(); un = bm.loops.layers.uv.new("UVMap")
    for i in range(30):
        a = 2 * math.pi * (i + rng.uniform(-0.12, 0.12)) / 30; rr = DR + 0.0020 + np.interp(a % (2 * math.pi), ang, warp); m = Matrix.Translation((rr * math.cos(a), rr * math.sin(a), DH - 0.0095 + rng.uniform(-0.0008, 0.0008))) @ Vector((math.cos(a), math.sin(a), 0)).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, 0.55, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0036, matrix=m)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new("nails"); bm.to_mesh(me); bm.free(); q = C.link(bpy.data.objects.new("nails", me)); q.data.materials.append(nail); parts.append(q)
    for o in parts:
        if "Outer" not in o.data.attributes:
            attr(o, "Outer", lambda i: 0)
    return join("Drum", parts)


# ---------------------------------------------------------------- baking and export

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


def bake(objs, out, sizes, smart=()):
    """Bake the materials into Nayef_<object> textures and check that nothing came out blank."""
    import export_chars as X
    for o in objs:
        bake_layer(o, o.name in smart)
    X.SIZE.update(sizes); tex = os.path.join(out, "Textures"); X.bake(objs, "Nayef", tex, 2048)
    for o in objs:
        a = np.empty(4 * 65536, np.float32); im = bpy.data.images.load(os.path.join(tex, f"Nayef_{o.name}_A.jpg")); im.scale(256, 256); im.pixels.foreach_get(a)
        if a.reshape(-1, 4)[:, :3].std() < 0.004:
            raise RuntimeError("blank bake: " + o.name)


def dalu():
    """The well's bucket (well.py). The origin is the knot the rope is tied to."""
    import well as Q
    o = join("Bucket", Q.bucket(True, 1)); o.data.transform(Matrix.Translation((0, 0, -0.36))); return o


def export(out, which):
    for name in which or ("Lantern", "Stick", "Drum", "Bucket"):
        H.reset(); S.setup(800, 450, 16)
        if name == "Lantern":
            objs = lantern(); flame = objs[2]; wick = Vector((0, 0, min(v.co.z for v in flame.data.vertices))); flame.data.transform(Matrix.Translation(-wick)); flame.location = wick     # it grows from the wick
            bake(objs[:1], out, {"Tin": 0.25}, ("Tin",))
        else:
            objs = [{"Stick": mishaab, "Drum": tar, "Bucket": dalu}[name]()]; bake(objs, out, {name: 1.0 if name == "Drum" else 0.5}, ("Drum", "Bucket"))
        print(name, [len(o.data.polygons) for o in objs]); fbx(os.path.join(out, f"Nayef{name}.fbx"), objs, False)


def preview(out):
    H.reset(); S.setup(800, 550, 12); s = mishaab(); d = tar(); S.world((0.10, 0.11, 0.13), 1.0); S.light("AREA", (0.5, 0.9, 1.1), (0, 0, 0.1), 22, (1.0, 0.80, 0.58), 0.5); S.light("AREA", (-0.9, 0.4, 0.4), (0, 0, 0.1), 7, (0.6, 0.75, 1.0), 0.5); cam = S.camera((0, 0, 0), (0, 1, 0)); print({o.name: len(o.data.polygons) for o in (s, d)})
    for n, at, to, lens, show in (("stick", (0.10, 1.75, 0.10), (0, 0, 0.0), 60, s), ("stick_grip", (0.10, 0.42, 0.15), (0, 0, 0.09), 50, s), ("stick_hook", (0.30, 0.42, 0.42), (0, -0.03, 0.36), 60, s), ("drum", (0.10, 0.55, 0.62), (0, 0, 0), 50, d), ("drum_edge", (0.0, 0.62, 0.10), (0, 0.15, 0.0), 60, d), ("drum_back", (0.1, 0.55, -0.55), (0, 0, 0), 50, d)):
        s.hide_render = show is not s; d.hide_render = show is not d; cam.location = at; S.look(cam, to); cam.data.lens = lens; S.render(os.path.join(out, n + ".png"))


if __name__ == "__main__":
    preview(sys.argv[2]) if sys.argv[1] == "preview" else export(sys.argv[2], sys.argv[3:])
