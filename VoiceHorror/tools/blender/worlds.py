"""The three places of "الدحل": the petrol station, the mud-brick hijra, and the sinkhole.
Gameplay markers are exported as empties (SPAWN_, TAPE_, CREATURE_, TRIGGER_, HIDE_, LIGHT_, SAFE_)."""
import bpy, bmesh, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import garments as C, mats as M, scene as S
from mathutils import Vector, Matrix, noise

R = np.random.default_rng(7)


# ---------------------------------------------------------------- materials

def mud(name="Mud", a=(0.30, 0.195, 0.115), b=(0.44, 0.315, 0.20), straw=True, big=1.0):
    g = M.G(name); v = g.coord()
    n1 = g.noise(v, 0.9 * big, 9, 0.62); n2 = g.noise(v, 14, 8, 0.65)
    c = g.mix(n1, a, b)
    c = g.mix(g.math("MULTIPLY", g.ramp(n2, (0.35, 1.0), (0.55, 0.0)), 0.45), c, tuple(x * 0.55 for x in a))
    streak = g.noise(g.coord(scale=(5, 5, 0.35)), 2.2, 7, 0.6)
    c = g.mix(g.math("MULTIPLY", g.ramp(streak, (0.5, 0.0), (0.75, 1.0)), 0.4), c, tuple(x * 0.6 for x in a))
    cr = g.cracks(g.coord(warp=0.25), 2.6, 0.022); crm = g.ramp(g.noise(v, 0.7, 4), (0.45, 0.0), (0.62, 1.0))
    crk = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, cr), crm)
    c = g.mix(crk, c, (0.05, 0.03, 0.018))
    h = g.math("ADD", g.math("MULTIPLY", n2, 0.5), g.math("MULTIPLY", g.noise(v, 70, 5, 0.7), 0.18))
    h = g.math("SUBTRACT", h, g.math("MULTIPLY", crk, 0.9))
    if straw:
        st = g.ramp(g.n("TexWave", i_Vector=g.coord(scale=(9, 9, 34), warp=0.8), i_Scale=1.6, i_Distortion=9.0, i_Detail=4.0).outputs[1], (0.93, 0.0), (0.97, 1.0))
        c = g.mix(g.math("MULTIPLY", st, 0.5), c, (0.55, 0.43, 0.25)); h = g.math("ADD", h, g.math("MULTIPLY", st, 0.12))
    return g.out(Base_Color=c, Roughness=0.96, Normal=g.bump(h, 0.85, 0.035))


def sand(name="Sand"):
    g = M.G(name); v = g.coord()
    rip = g.n("TexWave", i_Vector=g.coord(scale=(1, 0.35, 1), warp=0.7), i_Scale=1.9, i_Distortion=5.0, i_Detail=3.0, i_Detail_Scale=1.2).outputs[1]
    c = g.mix(g.noise(v, 0.6, 8), (0.36, 0.215, 0.12), (0.50, 0.33, 0.195))
    peb = g.ramp(g.n("TexVoronoi", i_Vector=v, i_Scale=26.0).outputs[0], (0.10, 1.0), (0.17, 0.0)); pm = g.ramp(g.noise(v, 2.0, 5), (0.55, 0.0), (0.7, 1.0))
    p = g.math("MULTIPLY", peb, pm); c = g.mix(p, c, (0.20, 0.155, 0.12))
    h = g.math("ADD", g.math("ADD", g.math("MULTIPLY", rip, 0.30), g.math("MULTIPLY", g.noise(v, 120, 3, 0.8), 0.10)), g.math("MULTIPLY", p, 0.5))
    return g.out(Base_Color=c, Roughness=0.98, Normal=g.bump(h, 0.6, 0.03))


def wood(name="Wood", a=(0.050, 0.028, 0.016), b=(0.15, 0.088, 0.048), axis="z"):
    g = M.G(name); sc = {"z": (7, 7, 0.5), "x": (0.5, 7, 7), "y": (7, 0.5, 7)}[axis]
    v = g.coord(scale=sc, warp=0.05); n = g.noise(v, 5, 9, 0.7, 0.3)
    c = g.mix(n, a, b); ck = g.ramp(g.noise(g.coord(scale=sc), 9, 3), (0.30, 1.0), (0.36, 0.0)); c = g.mix(ck, c, (0.008, 0.005, 0.003))
    return g.out(Base_Color=c, Roughness=0.85, Normal=g.bump(g.math("SUBTRACT", n, ck), 0.6, 0.012))


def limestone(name="Limestone", wet=0.55, a=(0.13, 0.105, 0.080), b=(0.33, 0.285, 0.225)):
    g = M.G(name); v = g.coord()
    n1 = g.noise(v, 0.5, 10, 0.66, 0.4); n2 = g.noise(v, 5, 9, 0.7)
    c = g.mix(n1, a, b); flow = g.noise(g.coord(scale=(3, 3, 0.25), warp=0.4), 1.6, 8, 0.6)
    c = g.mix(g.math("MULTIPLY", g.ramp(flow, (0.52, 0.0), (0.72, 1.0)), 0.65), c, (0.055, 0.040, 0.032))
    w = g.ramp(g.math("ADD", g.math("MULTIPLY", flow, 0.7), g.math("MULTIPLY", n1, 0.3)), (0.44, 1 - wet), (0.60, 0.14))
    h = g.math("ADD", g.math("MULTIPLY", n2, 0.6), g.math("MULTIPLY", g.noise(v, 28, 6, 0.7), 0.25))
    return g.out(Base_Color=c, Roughness=w, Normal=g.bump(h, 0.8, 0.05))


def asphalt():
    g = M.G("Asphalt"); v = g.coord()
    c = g.mix(g.noise(v, 90, 3), (0.022, 0.021, 0.020), (0.065, 0.06, 0.055))
    cr = g.math("SUBTRACT", 1.0, g.cracks(g.coord(warp=0.5), 0.9, 0.02))
    dust = g.ramp(g.noise(v, 0.45, 9, 0.7), (0.42, 0.0), (0.62, 1.0)); c = g.mix(cr, c, (0.004,) * 3)
    c = g.mix(g.math("MULTIPLY", dust, 0.8), c, (0.34, 0.215, 0.125))
    return g.out(Base_Color=c, Roughness=0.92, Normal=g.bump(g.math("SUBTRACT", g.noise(v, 160, 2), g.math("MULTIPLY", cr, 1.5)), 0.6, 0.01))


def paint(name, color, rust=0.5, metal=False):
    g = M.G(name); v = g.coord()
    k = g.ramp(g.noise(v, 3.2, 10, 0.72, 0.5), (0.60 - rust * 0.22, 0.0), (0.64 - rust * 0.22, 1.0))
    ru = g.mix(g.noise(v, 22, 6), (0.075, 0.026, 0.011), (0.22, 0.085, 0.034))
    c = g.mix(g.noise(v, 9, 6), color, tuple(x * 0.6 for x in color)); c = g.mix(k, c, ru)
    return g.out(Base_Color=c, Roughness=g.mix(k, (0.45,) * 3, (0.95,) * 3), Normal=g.bump(g.math("MULTIPLY", k, g.noise(v, 40, 5)), 0.5, 0.008))


def plaster(name, color):
    g = M.G(name); v = g.coord()
    k = g.ramp(g.noise(v, 1.1, 10, 0.7, 0.3), (0.56, 0.0), (0.58, 1.0)); br = g.mix(g.noise(v, 12), (0.17, 0.155, 0.14), (0.27, 0.25, 0.23))
    low = g.ramp(g.math("ADD", g.z(), g.math("MULTIPLY", g.noise(v, 2.5, 6), 0.8)), (0.5, 1.0), (1.4, 0.0))
    c = g.mix(g.math("MULTIPLY", low, 0.75), g.mix(g.noise(v, 6, 7), color, tuple(x * 0.7 for x in color)), (0.24, 0.155, 0.095))
    c = g.mix(k, c, br)
    return g.out(Base_Color=c, Roughness=0.93, Normal=g.bump(g.math("ADD", g.math("MULTIPLY", k, -0.8), g.math("MULTIPLY", g.noise(v, 35, 6), 0.3)), 0.6, 0.015))


# ---------------------------------------------------------------- geometry helpers

def new(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    o = C.link(bpy.data.objects.new(name, me))
    if mat:
        me.materials.append(mat)
    return o


def rough(o, amp=0.03, freq=1.3, seed=0, fine=0.0):
    """Hand-made surfaces are never flat."""
    s = Vector((seed * 7.1, seed * 3.3, 0))
    o.data.update()
    nrm = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, nrm):
        p = o.matrix_world @ v.co + s
        v.co += n * (noise.fractal(p * freq, 0.9, 2.1, 4) * amp + (noise.noise(p * 9) * fine if fine else 0))
    o.data.update()
    return o


def box(name, c, size, mat, seg=0.22, amp=0.025, bevel=0.03, rz=0.0, taper=0.0, seed=None, smooth=True):
    """A subdivided, bevelled, hand-wobbled block. c = centre of the base."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = 1 - taper * (v.co.z + 0.5)
        v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, (v.co.z + 0.5) * size[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.3), segments=2, affect="EDGES")
    if seg:
        for ax in range(3):
            n = int(size[ax] / seg)
            for i in range(1, n):
                no = [0, 0, 0]; no[ax] = 1; co = [0, 0, 0]; co[ax] = (i / n - (0 if ax == 2 else 0.5)) * size[ax]
                bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(rz, 3, "Z"))
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    o = new(name, bm, mat, smooth)
    if amp:
        rough(o, amp, 1.1, seed if seed is not None else R.integers(1000), amp * 0.25)
    return o


def cyl(name, c, r, h, mat, seg=24, r2=None, rings=1, amp=0.0, axis=None, smooth=True):
    bm = bmesh.new(); r2 = r if r2 is None else r2; L = []
    for j in range(rings + 1):
        t = j / rings; q = r + (r2 - r) * t
        L.append([bm.verts.new((q * math.cos(a), q * math.sin(a), h * t)) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    for a, b in zip(L, L[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])
    if axis is not None:
        bmesh.ops.transform(bm, matrix=Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    o = new(name, bm, mat, smooth)
    if smooth:
        o.data.set_sharp_from_angle(angle=math.radians(50))
    return rough(o, amp, 2.0, R.integers(1000)) if amp else o


def ground(name, size, res, height, mat, center=(0, 0)):
    nx, ny = int(size[0] / res), int(size[1] / res); bm = bmesh.new()
    V = [[bm.verts.new((center[0] + (i / nx - 0.5) * size[0], center[1] + (j / ny - 0.5) * size[1], 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for row in V:
        for v in row:
            v.co.z = height(v.co.x, v.co.y)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    return new(name, bm, mat, True)


def marker(name, loc, rz=0.0, size=0.4):
    o = bpy.data.objects.new(name, None); o.empty_display_size = size
    o.location = loc; o.rotation_euler = (0, 0, rz)
    return C.link(o)


def bound(*pts, h=4.0, z0=-1.0):
    """Invisible collider ribbon along a path; the exporter tags it BD_."""
    bm = bmesh.new()
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        f = [bm.verts.new(p) for p in ((ax, ay, z0), (bx, by, z0), (bx, by, h), (ax, ay, h))]; bm.faces.new(f)
        f = [bm.verts.new(p) for p in ((ax, ay, h), (bx, by, h), (bx, by, z0), (ax, ay, z0))]; bm.faces.new(f)
    o = new("Bound", bm, DARK()); o.hide_render = True; return o


def join(obs, name):
    obs = [o for o in obs if o]
    C.activate(obs[0])
    for o in obs:
        o.select_set(True)
    bpy.ops.object.join(); o = bpy.context.object; o.name = name
    return o


def text(body, loc, size, mat, rz=0, font=None, extrude=0.01, rx=90):
    cu = bpy.data.curves.new("T", "FONT"); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    if font:
        cu.font = font
    o = C.link(bpy.data.objects.new("Text", cu)); o.location = loc; o.rotation_euler = (math.radians(rx), 0, rz); cu.materials.append(mat)
    return o


# ---------------------------------------------------------------- Najdi kit

def shurfa_row(a, b, z, mat, step=0.62, h=0.42):
    """The stepped triangular crenellations (شُرَف) that crown Najdi walls."""
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; n = max(1, int(L / step)); obs = []
    bm = bmesh.new(); t = 0.13
    for i in range(n):
        if R.random() < 0.10:
            continue        # broken ones
        c = a + d * (i + 0.5) * L / n; hh = h * R.uniform(0.82, 1.08); w = step * 0.42; nn = Vector((-d.y, d.x, 0))
        prof = [(-w, 0), (-w, hh * 0.30), (-w * 0.62, hh * 0.34), (-w * 0.58, hh * 0.62), (-w * 0.24, hh * 0.66), (0, hh), (w * 0.24, hh * 0.66), (w * 0.58, hh * 0.62), (w * 0.62, hh * 0.34), (w, hh * 0.30), (w, 0)]
        F = [bm.verts.new(c + d * x + nn * t + Vector((0, 0, z + y - 0.02))) for x, y in prof]; B = [bm.verts.new(c + d * x - nn * t + Vector((0, 0, z + y - 0.02))) for x, y in prof]
        f1 = bm.faces.new(F); f2 = bm.faces.new(B[::-1])
        for k in range(len(prof)):
            bm.faces.new((F[k], B[k], B[(k + 1) % len(prof)], F[(k + 1) % len(prof)]))
    if not bm.verts:
        bm.free(); return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.018, segments=1, affect="EDGES")
    return rough(new("Shurfa", bm, mat, True), 0.02, 3, R.integers(1000))


def wall(a, b, h, mat, thick=0.55, shurfa=True, holes=True, band=True, doors=(), base=0.0):
    """Battered mud wall between two points; doors = [(distance along, width, height)]."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; d = (b - a) / L; rz = math.atan2(d.y, d.x); obs = []
    cuts = sorted(doors); x = 0.0
    def seg(x0, x1, z0, z1):
        if x1 - x0 < 0.03:
            return
        c = a + d * (x0 + x1) / 2
        obs.append(box("W", (c.x, c.y, base + z0), (x1 - x0 + 0.02, thick, z1 - z0), mat, 0.28, 0.035, 0.05, rz, 0.0))
    for (p, w, dh) in cuts:
        seg(x, p - w / 2, 0, h); seg(p - w / 2 - 0.02, p + w / 2 + 0.02, dh, h); x = p + w / 2
    seg(x, L, 0, h)
    nn = Vector((-d.y, d.x, 0))
    if holes:            # triangular vents, a Najdi signature
        bm = bmesh.new()
        for i in range(int(L / 0.9)):
            c = a + d * (0.45 + i * 0.9)
            if any(abs((c - a).length - p) < w / 2 + 0.3 for p, w, _ in cuts):
                continue
            for s in (1, -1):
                q = c + nn * s * (thick / 2 + 0.028); s0 = 0.10
                bm.faces.new([bm.verts.new(q + d * x0 + Vector((0, 0, base + h - 0.62 + z0))) for x0, z0 in ((-s0, 0), (s0, 0), (0, s0 * 1.7))])
        if bm.verts:
            obs.append(new("Vents", bm, DARK()))
        else:
            bm.free()
    if band:
        for z in (h - 0.80, h - 0.30):
            c = a + d * L / 2; obs.append(box("Band", (c.x, c.y, base + z), (L, thick + 0.07, 0.07), mat, 0.3, 0.012, 0.02, rz))
    if shurfa:
        obs.append(shurfa_row(a, b, base + h, mat))
    return obs


_c = {}


def DARK():
    return _get("dark", lambda: M.flat("DarkHole", (0.004, 0.003, 0.002), 1.0))


def _get(k, f):
    try:
        _c[k].name
    except (KeyError, ReferenceError):
        _c[k] = f()
    return _c[k]


def MUD():
    return _get("mud", mud)


def WOOD():
    return _get("wood", wood)


def door(c, w, h, rz=0.0, open_=0.0, sealed=False):
    """Najdi plank door with burnt geometric ornament and iron studs; sealed ones are walled up with mud."""
    obs = []; t = 0.06; n = 5
    M4 = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z")
    leaf = []
    for i in range(n):
        pw = w / n; leaf.append(box("Plank", ((i + 0.5) * pw, 0, 0.02), (pw - 0.008, t, h - 0.04), WOOD(), 0, 0.004, 0.008))
    for z in (0.18, 0.5, 0.82):
        leaf.append(box("Rail", (w / 2, -t * 0.75, h * z - 0.07), (w - 0.02, 0.05, 0.14), WOOD(), 0, 0.003, 0.01))
        for i in range(n * 2):
            leaf.append(cyl("Stud", ((i + 0.5) * w / n / 2, -t * 0.75 - 0.025, h * z), 0.016, 0.016, IRON(), 8, 0.006, axis=(0, -1, 0)))
    cols = [ORN((0.42, 0.06, 0.03), "r"), ORN((0.55, 0.42, 0.10), "y"), ORN((0.05, 0.16, 0.12), "g")]
    bm = bmesh.new()
    for k, (z0, z1) in enumerate(((0.24, 0.42), (0.58, 0.76))):
        zc = h * (z0 + z1) / 2; rr = h * (z1 - z0) / 2 * 0.86
        for ix in (0.27, 0.73):
            for q, (rad, m) in enumerate(((rr, 0), (rr * 0.66, 1), (rr * 0.36, 2))):
                bm2 = bmesh.new(); N = 16; pts = []
                for i in range(N):
                    a = 2 * math.pi * i / N; r = rad * (1 if i % 2 else 0.68)
                    pts.append(bm2.verts.new((w * ix + r * math.cos(a), -t / 2 - 0.004 - q * 0.003, zc + r * math.sin(a))))
                bm2.faces.new(pts); leaf.append(new("Orn", bm2, cols[m]))
    bm.free()
    L = join(leaf, "DoorLeaf"); L.data.transform(Matrix.Rotation(open_, 4, "Z")); L.data.transform(Matrix.Translation((-w / 2, 0, 0))); L.data.transform(M4); obs.append(L)
    fr = [box("F", (s * (w / 2 + 0.07), 0, 0), (0.14, 0.2, h + 0.1), WOOD(), 0, 0.006, 0.012) for s in (-1, 1)] + [box("F", (0, 0, h), (w + 0.4, 0.22, 0.16), WOOD(), 0, 0.006, 0.012)]
    F = join(fr, "DoorFrame"); F.data.transform(M4); obs.append(F)
    if sealed:
        s = []
        for i in range(9):
            for j in range(int(w / 0.34)):
                if R.random() < 0.10 and i > 5:
                    continue
                s.append(box("Seal", ((j + 0.5 + (0.25 if i % 2 else -0.05)) * 0.34 - w / 2, -0.16 + R.uniform(-0.02, 0.02), i * h * 0.095), (0.34, 0.17, h * 0.10), MUD(), 0.15, 0.02, 0.03))
        s = join(s, "Seal"); s.data.transform(M4); obs.append(s)
    return obs


def IRON():
    return _get("iron", lambda: paint("Iron", (0.03, 0.028, 0.027), 0.9))


def ORN(c, k):
    return _get("orn" + k, lambda: paint("Orn" + k, c, 0.55))


def name_door(q, who, c, w, rz):
    q[0].name = f"KEEP_CO_LEAF_{who}"
    if len(q) > 2:
        q[2].name = f"KEEP_OC_SEAL_{who}"
    marker(f"DOOR_{who}", (c[0], c[1], 0.05), rz); marker(f"HINGE_{who}", (c[0] - math.cos(rz) * w / 2, c[1] - math.sin(rz) * w / 2, 0), rz)


def house(x0, y0, x1, y1, h, doors=(), roof=True, shurfa=True):
    """doors: {side: [(pos, w, h, kind)]}, side in s,n,w,e; kind open|closed|sealed|gap"""
    obs = []; D = dict(doors)
    for side, a, b, rz in (("s", (x0, y0), (x1, y0), 0), ("n", (x1, y1), (x0, y1), math.pi), ("w", (x0, y1), (x0, y0), -math.pi / 2), ("e", (x1, y0), (x1, y1), math.pi / 2)):
        ds = D.get(side, [])
        obs += wall(a, b, h, MUD(), doors=[(p, w, dh) for p, w, dh, _ in ds], shurfa=shurfa)
        A, B = Vector(a), Vector(b); d = (B - A).normalized()
        for p, w, dh, k in ds:
            if k == "gap":
                continue
            c = A + d * p; k, _, who = k.partition(":")
            q = door((c.x, c.y, 0), w, dh, rz, {"open": 1.9, "ajar": 0.45}.get(k, 0.0), k == "sealed"); obs += q
            if who:              # a door the game can open: kept as its own objects, with its hinge
                name_door(q, who, c, w, rz)
    if roof:
        obs.append(box("Roof", ((x0 + x1) / 2, (y0 + y1) / 2, h - 1.0), (x1 - x0 - 0.3, y1 - y0 - 0.3, 0.22), MUD(), 0.4, 0.03, 0.02))
        n = int((x1 - x0) / 0.55)
        obs.append(join([cyl("Beam", (x0 + 0.4 + i * 0.55, y0 + 0.1, h - 1.09), 0.065, y1 - y0 - 0.2, WOOD(), 8, 0.05, 6, 0.02, axis=(0, 1, 0)) for i in range(max(1, n))], "Beams"))
        for i in range(int((x1 - x0) / 2.6)):      # wooden rain spouts
            obs.append(cyl("Spout", (x0 + 1.4 + i * 2.6, y0 - 0.2, h - 0.9), 0.06, 0.65, WOOD(), 8, 0.05, axis=(0, -1, -0.12)))
    return obs


def tower(c, r, h, mat=None, crown=True):
    """Marqab: the tapering watch tower."""
    mat = mat or MUD(); obs = [cyl("Tower", c, r, h, mat, 40, r * 0.68, 24, 0.05)]
    for z in (0.32, 0.6, 0.86):
        rr = r + (r * 0.68 - r) * z; bm = bmesh.new()
        for i in range(12):
            a = 2 * math.pi * i / 12; d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0)); q = Vector(c) + d * (rr + 0.035) + Vector((0, 0, h * z))
            bm.faces.new([bm.verts.new(q + t * x0 + Vector((0, 0, z0))) for x0, z0 in ((-0.12, 0), (0.12, 0), (0, 0.24))])
        obs.append(new("Vents", bm, DARK()))
    if not crown:
        return obs
    rt = r * 0.68; obs.append(cyl("Rim", (c[0], c[1], c[2] + h), rt + 0.10, 0.18, mat, 40, rt + 0.13, 2, 0.02)); n = 14
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        s = shurfa_row((c[0] + rt * math.cos(a0), c[1] + rt * math.sin(a0), 0), (c[0] + rt * math.cos(a1), c[1] + rt * math.sin(a1), 0), c[2] + h + 0.18, mat, 0.62, 0.55)
        obs.append(s)
    return obs


def athel(c, h=4.5, seed=0, dead=True):
    """A dead tamarisk (أثل)."""
    r = np.random.default_rng(seed); cu = bpy.data.curves.new("Athel", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1; cu.bevel_resolution = 2; cu.resolution_u = 4
    def branch(p, d, L, rad, lvl):
        n = 5; s = cu.splines.new("POLY"); s.points.add(n)
        q = Vector(p)
        for i in range(n + 1):
            s.points[i].co = (*q, 1); s.points[i].radius = rad * (1 - 0.72 * i / n) + 0.003
            if lvl < 4 and i >= 1 and r.random() < (0.95 if lvl < 2 else 0.75):
                dd = (d + Vector(r.normal(0, 0.62, 3))).normalized(); branch(q, dd, L * r.uniform(0.45, 0.72), rad * (1 - 0.72 * i / n) * 0.6, lvl + 1)
            d = (d + Vector(r.normal(0, 0.20, 3)) + Vector((0, 0, 0.05))).normalized(); q = q + d * L / n
    for _ in range(3):
        branch(c, Vector((r.uniform(-0.45, 0.45), r.uniform(-0.45, 0.45), 1)).normalized(), h * r.uniform(0.5, 0.75), 0.12, 0)
    o = C.link(bpy.data.objects.new("Athel", cu)); cu.materials.append(WOOD()); C.activate(o); bpy.ops.object.convert(target="MESH")
    return bpy.context.object


def lantern(loc, energy=25, lit=True):
    """Kerosene lantern (فانوس)."""
    m = _get("tin", lambda: paint("Tin", (0.055, 0.075, 0.06), 0.7)); x, y, z = loc
    o = [cyl("b", (x, y, z), 0.075, 0.055, m, 20, 0.07), cyl("n", (x, y, z + 0.055), 0.05, 0.03, m, 16, 0.035), cyl("t", (x, y, z + 0.215), 0.045, 0.06, m, 16, 0.03), cyl("t2", (x, y, z + 0.275), 0.03, 0.03, m, 12)]
    for s in (-1, 1):
        o.append(cyl("w", (x + s * 0.078, y, z + 0.04), 0.005, 0.24, m, 8))
    o.append(cyl("w", (x - 0.08, y, z + 0.28), 0.005, 0.16, m, 8, axis=(1, 0, 0)))
    L = [join(o, "Lantern")]
    g = _get("glass", lambda: _glass()); L.append(cyl("LanternGlass", (x, y, z + 0.085), 0.036, 0.13, g, 20, 0.034, 6))
    if lit:
        L.append(cyl("Flame", (x, y, z + 0.09), 0.009, 0.045, _get("flame", lambda: M.flat("Flame", (1, 0.5, 0.1), 1, 0, (1.0, 0.42, 0.10), 60)), 10, 0.001, 4))
        l = S.light("POINT", (x, y, z + 0.14), (x, y, 0), energy, (1.0, 0.50, 0.18), 0.03, name="LanternLight"); L.append(l)
    for q in L:
        if q.type == "MESH":
            q.visible_shadow = False      # a wick inside solid glass would otherwise light nothing
    marker("LIGHT_lantern", (x, y, z + 0.14))
    return L


def _glass():
    g = M.G("Glass"); m = g.out(Base_Color=(0.9, 0.85, 0.75), Roughness=0.08); g.b.inputs["Transmission Weight"].default_value = 1; g.b.inputs["IOR"].default_value = 1.1
    return m


def night(strength=0.10, moon=0.35, moon_dir=(-0.5, 0.6, -0.62), color=(0.016, 0.026, 0.052)):
    S.night_sky(strength=strength * 14)
    l = S.light("SUN", (0, 0, 10), (0, 0, 0), moon, (0.52, 0.66, 1.0), math.radians(0.9), name="Moon")
    l.rotation_euler = Vector(moon_dir).to_track_quat("-Z", "Y").to_euler()
    return l


def haze(c, size, density=0.02, color=(0.6, 0.55, 0.5)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = size; o.name = "Haze"
    m = bpy.data.materials.new("Haze"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    v = t.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = density; v.inputs["Color"].default_value = (*color, 1); v.inputs["Anisotropy"].default_value = 0.35
    out = t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(v.outputs[0], out.inputs["Volume"]); o.data.materials.append(m); o.visible_shadow = False
    return o


def append_char(blend, name, loc, rz=0.0, scale=1.0):
    """Bring a finished, posed character in as plain meshes."""
    with bpy.data.libraries.load(blend) as (src, dst):
        dst.objects = [n for n in src.objects if n not in ("Plane", "Cam") and not n.startswith("L")]
    obs = [o for o in dst.objects if o and o.type == "MESH" or (o and o.type == "ARMATURE")]
    for o in obs:
        C.link(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in [o for o in obs if o.type == "MESH"]:
        if o.name.startswith("Plane"):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); out.append(me)
    for o in obs:
        bpy.data.objects.remove(o)
    T = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(scale, 4)
    r = []
    for me in out:
        q = C.link(bpy.data.objects.new(name, me)); q.matrix_world = T; r.append(q)
    return r


def instance(obs, loc, rz=0.0, scale=1.0, name=None):
    T = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(scale, 4); r = []
    for o in obs:
        q = C.link(bpy.data.objects.new(name or o.name, o.data)); q.matrix_world = T; r.append(q)
    return r


FONTS = os.environ.get("FONTS", "")


def plane_decal(name, loc, size, mat, rz=0.0, rx=90):
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.name = name
    o.scale = (*size, 1); o.rotation_euler = (math.radians(rx), 0, rz); o.location = loc
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat)
    return o


# ================================================================ 1. المحطة

def pickup(c, rz=0.0):
    """A dead 1980s pickup (ونيت), modelled from the side profile."""
    body = _get("carpaint", lambda: paint("CarPaint", (0.42, 0.38, 0.30), 0.62)); blk = _get("tyre", lambda: M.flat("Tyre", (0.012, 0.011, 0.010), 0.95)); gl = _get("carglass", lambda: M.flat("CarGlass", (0.010, 0.012, 0.014), 0.12)); obs = []
    def prism(prof, w, mat, inset=0.0, bev=0.035):
        bm = bmesh.new(); L = [bm.verts.new((x, -w / 2 + (inset if z > 1.05 else 0), z)) for x, z in prof]; Q = [bm.verts.new((x, w / 2 - (inset if z > 1.05 else 0), z)) for x, z in prof]
        bm.faces.new(L); bm.faces.new(Q[::-1])
        for i in range(len(prof)):
            bm.faces.new((L[i], Q[i], Q[(i + 1) % len(prof)], L[(i + 1) % len(prof)]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=3, affect="EDGES")
        o = new("Car", bm, mat, True); o.data.set_sharp_from_angle(angle=math.radians(35)); return o
    obs.append(prism([(-2.35, 0.48), (-2.38, 0.80), (-2.28, 0.98), (-1.05, 1.05), (-0.55, 1.62), (0.42, 1.65), (0.62, 1.06), (0.62, 0.42), (-2.2, 0.40)], 1.66, body, 0.12))
    obs.append(prism([(0.62, 0.50), (0.62, 0.66), (2.45, 0.66), (2.45, 0.50)], 1.66, body))
    for y in (-0.80, 0.80):
        obs.append(prism([(0.62, 0.62), (0.62, 1.04), (2.45, 1.04), (2.45, 0.62)], 0.06, body, 0, 0.015)); obs[-1].data.transform(Matrix.Translation((0, y, 0)))
    obs.append(prism([(2.40, 0.50), (2.40, 1.04), (2.46, 1.04), (2.46, 0.50)], 1.62, body, 0, 0.01))
    for y in (-1, 1):
        obs.append(prism([(-0.95, 1.10), (-0.52, 1.55), (0.38, 1.57), (0.50, 1.10)], 0.02, gl, 0, 0.004)); obs[-1].data.transform(Matrix.Translation((0, y * 0.765, 0)))
    ws = prism([(-1.065, 1.10), (-0.60, 1.57), (-0.585, 1.57), (-1.045, 1.10)], 1.36, gl, 0, 0.002); obs.append(ws)
    for x in (-1.62, 1.62):
        for y in (-0.80, 0.80):
            flat_ = 0.05 if (x > 0) else 0.0
            obs.append(cyl("Tyre", (x, y - 0.11, 0.34 - flat_), 0.34, 0.22, blk, 32, axis=(0, 1, 0))); obs.append(cyl("Rim", (x, y - (0.125 if y < 0 else -0.10), 0.34 - flat_), 0.19, 0.025, body, 20, axis=(0, 1, 0)))
    for y in (-0.60, 0.60):
        obs.append(cyl("Lamp", (-2.375, y, 0.74), 0.095, 0.03, gl, 20, axis=(-1, 0, 0)))
    obs.append(box("Bumper", (-2.42, 0, 0.44), (0.10, 1.60, 0.14), IRON(), 0, 0, 0.03)); obs.append(box("Grille", (-2.385, 0, 0.62), (0.03, 0.92, 0.20), blk, 0, 0, 0.01))
    o = join(obs, "Pickup"); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z"); return o


def pump(c, rz=0.0):
    red = _get("pump", lambda: paint("PumpRed", (0.38, 0.035, 0.025), 0.5)); cream = _get("cream", lambda: paint("Cream", (0.50, 0.45, 0.33), 0.45))
    o = [box("P", (0, 0, 0), (0.62, 0.44, 1.05), red, 0, 0, 0.03), box("P", (0, 0, 1.05), (0.60, 0.42, 0.42), cream, 0, 0, 0.04), box("P", (0, 0, 1.47), (0.66, 0.48, 0.10), red, 0, 0, 0.03),
         box("P", (0, -0.215, 1.13), (0.44, 0.015, 0.25), M.flat("Dial", (0.012, 0.012, 0.012), 0.2), 0, 0, 0.004), box("P", (0, 0, -0.12), (0.9, 0.8, 0.14), plaster("Kerb", (0.42, 0.40, 0.36)), 0.2, 0.01, 0.03)]
    cu = bpy.data.curves.new("Hose", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.014; s = cu.splines.new("BEZIER"); s.bezier_points.add(3)
    for b, p in zip(s.bezier_points, ((0.31, 0, 1.0), (0.52, -0.08, 0.35), (0.42, -0.12, 0.10), (0.34, -0.10, 0.72))):
        b.co = p; b.handle_left_type = b.handle_right_type = "AUTO"
    h = C.link(bpy.data.objects.new("Hose", cu)); cu.materials.append(M.flat("Rubber", (0.01, 0.01, 0.01), 0.7)); C.activate(h); bpy.ops.object.convert(target="MESH"); o.append(bpy.context.object)
    o.append(box("Nozzle", (0.345, -0.10, 0.70), (0.045, 0.045, 0.22), IRON(), 0, 0, 0.01))
    o = join(o, "Pump"); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z"); return o


def station():
    h = lambda x, y: noise.fractal(Vector((x * 0.06, y * 0.06, 1)), 0.9, 2, 5) * (0.9 * min(1, max(0, abs(y + 13) - 6) / 14)) + noise.noise(Vector((x * 0.9, y * 0.9, 4))) * 0.035 - 0.03
    g = ground("Desert", (110, 90), 0.55, lambda x, y: h(x, y) if not (-8 < x < 13 and -6 < y < 13) else h(x, y) * 0.12, sand(), (0, 5))
    r = ground("Road", (110, 7.2), 0.6, lambda x, y: 0.035 - 0.012 * ((y + 13) / 3.6) ** 2 + noise.noise(Vector((x * 0.7, y * 0.7, 0))) * 0.012, asphalt(), (0, -13))
    apron = ground("Apron", (17, 11), 0.5, lambda x, y: 0.05 + noise.noise(Vector((x, y, 0))) * 0.012, plaster("Concrete", (0.36, 0.34, 0.31)), (1, -2.4))
    lin = _get("line", lambda: paint("RoadLine", (0.42, 0.40, 0.34), 0.75))
    for i in range(12):
        plane_decal("Line", (-50 + i * 9, -13, 0.052), (3, 0.12), lin, 0, 0)
    # Shop (بقالة).
    wall_ = plaster("StationWall", (0.38, 0.52, 0.47)); obs = []
    for c, s in (((-5.2 + 1.3, 5, 0), (2.6, 0.25, 3.4)), ((1.3, 5, 0), (3.4, 0.25, 3.4)), ((5.0, 5, 0), (1.6, 0.25, 3.4)), ((-1.5, 5, 2.35), (2.2, 0.25, 1.05)), ((3.6, 5, 2.35), (1.2, 0.25, 1.05)), ((3.6, 5, 0), (1.2, 0.25, 1.0)),
                 ((-5.2, 8, 0), (0.25, 6.2, 3.4)), ((5.8, 8, 0), (0.25, 6.2, 3.4)), ((0.3, 11, 0), (11.2, 0.25, 3.4)), ((0.3, 8, 3.4), (11.6, 6.8, 0.22)), ((0.3, 4.9, 3.6), (11.6, 0.2, 0.55))):
        obs.append(box("Shop", c, s, wall_, 0.5, 0.004, 0.01))
    join(obs, "Shop")
    ground("ShopFloor", (11, 6), 1.0, lambda x, y: 0.07, plaster("ShopFloor", (0.30, 0.27, 0.23)), (0.3, 8))
    # Canopy.
    can = plaster("Canopy", (0.50, 0.47, 0.40)); box("Canopy", (0.5, -2.6, 4.2), (12.5, 6.6, 0.38), can, 0.6, 0.006, 0.03); st = _get("strip", lambda: paint("Stripe", (0.40, 0.04, 0.03), 0.6)); box("CanopyStripe", (0.5, -2.6, 4.20), (12.56, 6.66, 0.36), st, 0.8, 0.002, 0.01)
    for x in (-3.6, 4.6):
        cyl("Post", (x, -2.6, 0), 0.15, 4.2, st, 20, None, 4)
    pump((-1.2, -2.6, 0.19), 0.06); pump((2.4, -2.6, 0.19), -0.04)
    # Neon tubes: one still alive.
    tube = M.flat("NeonOn", (1, 1, 1), 0.5, 0, (0.72, 0.95, 0.88), 26); off = M.flat("NeonOff", (0.3, 0.3, 0.3), 0.4)
    for x, on in ((-1.2, True), (2.4, False)):
        cyl("NeonTube", (x - 0.6, -2.6, 4.12), 0.02, 1.2, tube if on else off, 10, axis=(1, 0, 0)); box("Fix", (x, -2.6, 4.15), (1.35, 0.12, 0.05), can, 0, 0, 0.008)
    S.light("AREA", (-1.2, -2.6, 4.08), (-1.2, -2.6, 0), 130, (0.70, 0.96, 0.88), 0.9, name="Neon"); marker("LIGHT_neon", (-1.2, -2.6, 4.0))
    S.light("POINT", (-1.4, 7.4, 2.5), (0, 0, 0), 60, (1.0, 0.56, 0.24), 0.08, name="ShopBulb"); marker("LIGHT_bulb", (-1.4, 7.4, 2.5))
    # Signs.
    f = os.path.join(FONTS, "lalezar.ttf")
    plane_decal("Sign", (0.5, -5.99, 4.375), (3.6, 0.72), M.decal("SignText", M.arabic_image(["محطة الصمّان"], f, (1400, 290), 230, (0.80, 0.74, 0.60), 0.12)))
    plane_decal("Sign2", (0.3, 4.77, 3.88), (2.5, 0.5), M.decal("SignText2", M.arabic_image(["بقالة جار الله"], f, (1200, 240), 180, (0.42, 0.03, 0.02), 0.12)))
    # Shelves with tins inside.
    for x in (-4.2, 3.2, 4.6):
        for z in (0.5, 1.0, 1.5, 2.0):
            box("Shelf", (x, 10.6, z), (1.3, 0.45, 0.03), WOOD(), 0, 0.002, 0.005)
            for i in range(R.integers(2, 7)):
                cyl("Tin", (x - 0.55 + i * 0.17, 10.5 + R.uniform(-0.05, 0.05), z + 0.03), 0.05, 0.13, [st, _get("cream", lambda: None), _get("tin", lambda: paint("Tin", (0.055, 0.075, 0.06), 0.7))][R.integers(3)], 14)
    box("Counter", (-2.2, 8.4, 0.07), (2.4, 0.6, 1.0), WOOD(), 0.4, 0.004, 0.01)
    pickup((8.2, -0.4, 0.02), 2.3)
    for (x, y, l) in ((-6.4, 3.6, False), (-7.0, 3.1, False), (-6.5, 2.7, True)):
        dr = _get("drum", lambda: paint("Drum", (0.05, 0.12, 0.17), 0.75))
        if l:
            cyl("Drum", (x, y, 0.31), 0.29, 0.88, dr, 28, axis=(0.8, 0.6, 0))
        else:
            cyl("Drum", (x, y, 0.02), 0.29, 0.88, dr, 28)
    # Chair where Jar Allah waits.
    for dx in (-0.2, 0.2):
        for dy in (-0.2, 0.2):
            cyl("Leg", (0.95 + dx, 4.3 + dy, 0.06), 0.017, 0.44 if dy < 0 else 0.9, IRON(), 8)
    box("Seat", (0.95, 4.3, 0.48), (0.46, 0.46, 0.04), WOOD(), 0, 0.002, 0.01); box("Back", (0.95, 4.5, 0.74), (0.46, 0.03, 0.22), WOOD(), 0, 0.002, 0.01)
    for i in range(8):        # telephone poles walking off into the dark
        x = -48 + i * 14; cyl("Pole", (x, -18.5, 0), 0.10, 6.4, WOOD(), 10, 0.07); box("Arm", (x, -18.5, 5.9), (0.09, 1.3, 0.09), WOOD(), 0, 0, 0.01)
    athel((-10, 9, 0), 4.6, 3); athel((13, 10, 0), 4.0, 8)
    marker("SPAWN_player", (0, -9.5, 0.1), math.pi); marker("CREATURE_jarallah", (-1.4, 4.0, 0.06), 0); marker("TAPE_01", (0.95, 4.3, 0.55)); marker("EXIT_hijra", (-19, -13, 0)); marker("ECHO_pickup", (9.5, 1.5, 1)); marker("TRIG_shop", (-1.5, 3.2, 0)); bound((-22, -17), (14.5, -17), (14.5, 12.8), (-9, 12.8), (-9, -8), (-22, -8), (-22, -17))
    night(0.055, 0.6)


# ================================================================ 2. الهجرة

def samri_rows():
    """Marker positions for the two kneeling rows."""
    P = []
    for i in range(9):
        P.append(((-1.75, 30.5 + i * 1.18, 0), math.pi / 2)); P.append(((1.75, 30.5 + i * 1.18, 0), -math.pi / 2))
    return P


def well(c):
    """القليب: stone ring, crossed trunks and the wooden pulley (المحّالة)."""
    st = _get("stone", lambda: limestone("DryStone", 0.0, (0.22, 0.17, 0.12), (0.42, 0.34, 0.25))); x, y, z = c; o = []
    for lay in range(4):
        for i in range(16):
            a = 2 * math.pi * (i + 0.5 * (lay % 2)) / 16; o.append(box("St", (x + 1.15 * math.cos(a), y + 1.15 * math.sin(a), z + lay * 0.22 - 0.05), (0.38 * R.uniform(0.85, 1.1), 0.46, 0.23), st, 0.14, 0.035, 0.05, a + math.pi / 2))
    join(o, "WellRing"); cyl("WellVoid", (x, y, z + 0.02), 0.98, 0.02, DARK(), 32)
    for s in (-1, 1):
        cyl("Trunk", (x + s * 1.45, y, z), 0.13, 2.9, WOOD(), 12, 0.09, 10, 0.03, axis=(-s * 0.16, 0, 1))
    cyl("Bar", (x - 1.35, y, z + 2.55), 0.075, 2.7, WOOD(), 12, None, 6, 0.015, axis=(1, 0, 0))
    w = [cyl("Hub", (x - 0.09, y, z + 2.25), 0.07, 0.18, WOOD(), 16, axis=(1, 0, 0))]
    for i in range(10):
        a = 2 * math.pi * i / 10; w.append(cyl("Spoke", (x, y, z + 2.25), 0.018, 0.27, WOOD(), 6, axis=(0, math.cos(a), math.sin(a))))
        for s in (-0.045, 0.045):
            b = a + math.pi / 10; w.append(box("Rimp", (x + s, y + 0.265 * math.cos(b), z + 2.25 + 0.265 * math.sin(b) - 0.02), (0.03, 0.15, 0.045), WOOD(), 0, 0, 0.006))
    join(w, "Mahhala"); cyl("Rope", (x, y - 0.27, z - 1), 0.014, 3.25, M.flat("Rope", (0.16, 0.11, 0.06), 0.95), 8)
    cyl("Bucket", (x + 0.75, y - 1.75, z), 0.17, 0.30, M.flat("Leather", (0.055, 0.030, 0.018), 0.7), 18, 0.21, 3, 0.01)


def drum_tar(loc, rx=0.0, rz=0.0):
    """الطار: frame drum with a goat-skin head."""
    skin = _get("drumskin", lambda: _hide()); o = [cyl("F", (0, 0, 0), 0.25, 0.085, WOOD(), 48, 0.25, 1), cyl("H", (0, 0, 0.082), 0.248, 0.006, skin, 48)]
    for i in range(18):
        a = 2 * math.pi * i / 18; o.append(cyl("Tack", (0.251 * math.cos(a), 0.251 * math.sin(a), 0.055), 0.006, 0.006, IRON(), 6, axis=(math.cos(a), math.sin(a), 0)))
    o = join(o, "Tar"); o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X"); return o


def _hide():
    g = M.G("Hide"); v = g.coord()
    return g.out(Base_Color=g.mix(g.noise(v, 7, 6), (0.42, 0.30, 0.18), (0.62, 0.50, 0.34)), Roughness=0.6, Normal=g.bump(g.noise(v, 40, 4), 0.2, 0.003))


def dallah(loc, s=1.0):
    """Najdi coffee pot."""
    br = _get("brass", lambda: _brass()); x, y, z = loc
    prof = [(0.075, 0), (0.088, 0.02), (0.092, 0.06), (0.070, 0.115), (0.036, 0.155), (0.034, 0.175), (0.058, 0.225), (0.060, 0.235), (0.045, 0.255), (0.018, 0.285), (0.008, 0.31), (0.010, 0.33), (0.002, 0.345)]
    bm = bmesh.new(); L = [[bm.verts.new((x + r * s * math.cos(a), y + r * s * math.sin(a), z + h * s)) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)] for r, h in prof]
    for a, b in zip(L, L[1:]):
        for i in range(28):
            bm.faces.new((a[i], a[(i + 1) % 28], b[(i + 1) % 28], b[i]))
    bm.faces.new(L[0][::-1]); o = [new("Dallah", bm, br, True)]
    bm = bmesh.new(); V = [bm.verts.new(p) for p in ((x + 0.045 * s, y - 0.02 * s, z + 0.19 * s), (x + 0.045 * s, y + 0.02 * s, z + 0.19 * s), (x + 0.175 * s, y, z + 0.215 * s), (x + 0.05 * s, y - 0.022 * s, z + 0.235 * s), (x + 0.05 * s, y + 0.022 * s, z + 0.235 * s))]
    for f in ((0, 1, 2), (3, 0, 2), (1, 4, 2)):
        bm.faces.new([V[i] for i in f])
    o.append(new("Spout", bm, br)); cu = bpy.data.curves.new("H", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.007 * s; q = cu.splines.new("BEZIER"); q.bezier_points.add(2)
    for b, p in zip(q.bezier_points, ((-0.055, 0.225), (-0.15, 0.17), (-0.088, 0.07))):
        b.co = (x + p[0] * s, y, z + p[1] * s); b.handle_left_type = b.handle_right_type = "AUTO"
    h = C.link(bpy.data.objects.new("H", cu)); cu.materials.append(br); C.activate(h); bpy.ops.object.convert(target="MESH"); o.append(bpy.context.object)
    return join(o, "Dallah")


def _brass():
    g = M.G("Brass"); v = g.coord(); k = g.noise(v, 18, 7, 0.65)
    return g.out(Base_Color=g.mix(k, (0.50, 0.33, 0.11), (0.13, 0.085, 0.04)), Metallic=1.0, Roughness=g.mix(k, (0.28,) * 3, (0.62,) * 3))


def majlis(x0, y0, x1, y1):
    """Inside Manahi's house: wool-lined walls, hearth, coffee pots, the marks of a growing child."""
    wool = [_get(f"wool{i}", lambda c=c, i=i: _sadu(c, i)) for i, c in enumerate(((0.28, 0.025, 0.02), (0.02, 0.018, 0.018)))]
    ground("MajlisFloor", (x1 - x0, y1 - y0), 0.5, lambda x, y: 0.03 + noise.noise(Vector((x, y, 0))) * 0.01, MUD(), ((x0 + x1) / 2, (y0 + y1) / 2))
    for sx, a, b in ((0, y0 + 0.4, y1 - 0.4),):
        box("Rug", ((x0 + x1) / 2, (a + b) / 2, 0.035), (x1 - x0 - 1.6, b - a - 0.4, 0.02), wool[0], 0.3, 0.008, 0.008)
    for i in range(4):
        box("Cushion", (x0 + 0.62, y0 + 1.1 + i * 1.55, 0.04), (0.65, 1.45, 0.18), wool[i % 2], 0.15, 0.02, 0.06); box("Markaa", (x0 + 0.42, y0 + 1.85 + i * 1.55, 0.22), (0.28, 0.42, 0.30), wool[0], 0.1, 0.015, 0.06)
    w = box("WoolWall", (x0 + 0.32, (y0 + y1) / 2, 0.6), (0.03, y1 - y0 - 0.9, 1.9), wool[1], 0.2, 0.03, 0.0)
    hx, hy = x1 - 1.5, (y0 + y1) / 2; box("Wijar", (hx, hy, 0.02), (1.1, 1.5, 0.20), MUD(), 0.15, 0.015, 0.05); box("Ash", (hx, hy, 0.12), (0.8, 1.15, 0.11), M.flat("Ash", (0.045, 0.042, 0.04), 1), 0.08, 0.02, 0.02)
    ember = M.flat("Ember", (0.1, 0.02, 0.005), 1, 0, (1.0, 0.16, 0.02), 9)
    for i in range(26):
        a, r = R.uniform(0, 6.28), R.uniform(0, 0.28); cyl("Coal", (hx + r * math.cos(a), hy + r * math.sin(a), 0.20), 0.035, 0.05, ember if i % 3 == 0 else DARK(), 7, 0.02, 2, 0.012, axis=tuple(R.normal(0, 1, 3)))
    S.light("POINT", (hx, hy, 0.55), (0, 0, 0), 95, (1.0, 0.30, 0.07), 0.15, name="Hearth"); marker("LIGHT_hearth", (hx, hy, 0.4))
    for i, s in enumerate((1.5, 1.25, 1.05, 0.9)):
        dallah((hx - 0.12, hy - 0.52 + i * 0.30, 0.225), s)
    marks = M.flat("Chalk", (0.42, 0.38, 0.32), 1)
    for i, z in enumerate((0.78, 0.86, 0.95, 1.03, 1.10, 1.17, 1.24, 1.36, 1.47, 1.58, 1.66, 1.71, 1.74, 1.755)):
        box("Mark", (x1 - 0.60, y1 - 0.305, z), (0.16 + R.uniform(0, 0.05), 0.006, 0.007), marks, 0, 0, 0)
    lantern((x0 + 1.55, y0 + 1.0, 0.05), 60)
    marker("TAPE_03", (hx - 0.9, hy + 1.6, 0.1)); marker("RELIC_mishaab", (x1 - 0.6, y0 + 0.5, 0.3)); marker("SAFE_house", ((x0 + x1) / 2, (y0 + y1) / 2, 1.5), 0, (x1 - x0) / 2)


def _sadu(c, i):
    """Sadu weave: bands of small triangles."""
    n = 256; a = np.zeros((n, n, 3)); a[:] = c; y, x = np.mgrid[0:n, 0:n]
    for k, (y0, h, col) in enumerate(((20, 10, (0.45, 0.40, 0.30)), (48, 26, (0.02, 0.018, 0.018)), (92, 8, (0.42, 0.22, 0.03)), (118, 34, (0.45, 0.40, 0.30)), (172, 26, (0.28, 0.025, 0.02)), (214, 12, (0.02, 0.018, 0.018)))):
        m = (y >= y0) & (y < y0 + h); a[m] = np.array(col); t = m & (np.abs((x % 32) - 16) < (y - y0) * 16 / h); a[t] = (0.28, 0.025, 0.02) if k % 2 else c
    g = M.G(f"Sadu{i}"); v = g.coord(scale=(0.9, 0.9, 0.9)); im = M.np_image(f"sadu{i}", np.power(a, 1 / 2.2)); t = g.n("TexImage"); t.image = im; t.projection = "BOX"; t.projection_blend = 0.2; g.set(t.inputs[0], v)
    q = g.mix(g.math("MULTIPLY", g.noise(g.coord(), 6, 7), 0.8), t.outputs[0], (0.13, 0.095, 0.065))
    return g.out(Base_Color=q, Roughness=1.0, Normal=g.bump(g.noise(g.coord(), 130, 3), 0.5, 0.004))


def hijra(rows=None):
    import places as P
    def flat(x, y):          # the two big houses on the square stand on level ground
        d = min(max(abs(x + 15) - 4.6, abs(y - 35.5) - 10), max(abs(x - 15) - 4.6, abs(y - 31.2) - 7.4)); return min(1, max(0, d / 2.5))
    dune = lambda x, y: flat(x, y) * (max(0, abs(x) - 15) * 0.06 + noise.fractal(Vector((x * 0.05, y * 0.05, 3)), 0.9, 2, 5) * 1.4 * min(1, max(0, max(abs(x) - 13, -y - 2, y - 62)) / 10)) + noise.noise(Vector((x * 0.8, y * 0.8, 2))) * 0.05 + noise.noise(Vector((x * 0.25, y * 0.25, 9))) * 0.05
    pit = lambda x, y: math.hypot(x, y - 76)
    ground("Sand", (90, 110), 0.5, lambda x, y: dune(x, y) * min(1, max(0, pit(x, y) - 4.2) / 4) - (9 if pit(x, y) < 3.0 else 0), sand("SandHijra"), (0, 38))
    H_ = 3.7
    # Alley.
    house(-10, 2, -1.5, 11, H_, {"e": [(4.0, 1.15, 2.05, "sealed:muznah")], "s": [(6.4, 1.1, 2.0, "sealed")]})
    house(1.5, 2, 9.5, 9.5, H_ - 0.3, {"w": [(3.2, 1.15, 2.05, "sealed")], "s": [(1.9, 1.1, 2.0, "closed")]})
    house(1.5, 10.6, 10, 23, H_ + 0.4, {"w": [(3.0, 1.15, 2.05, "sealed:saud"), (9.4, 1.15, 2.05, "ajar")]})
    # Manahi's house.
    house(-10, 12.2, -1.5, 22.5, H_ + 0.2, {"e": [(5.0, 1.2, 2.1, "open")]}); majlis(-9.7, 12.5, -1.8, 22.2)
    # Square.
    house(-19, 26, -11, 45, H_, {"e": [(4, 1.2, 2.1, "sealed"), (13, 1.2, 2.1, "sealed:fahd")]}); wall((-18.8, 35.2), (-11.2, 35.2), H_ - 0.9, MUD(), shurfa=False, band=False)
    house(11, 24.5, 19, 38, H_ + 0.3, {"w": [(5, 1.2, 2.1, "closed:emir"), (10, 1.2, 2.1, "closed")]})
    P.house_muznah(-9.7, 2.3, -1.8, 10.7); P.house_saud(1.8, 10.9, 9.7, 22.7); P.house_fahd(-18.7, 35.5, -11.3, 44.7); P.house_emir(11.3, 24.8, 18.7, 37.7)
    house(-11, 23.6, -8.4, 26, H_ - 0.4); 
    for a, b in (((-11, 47), (-1.0, 47)), ((1.0, 47), (12, 47)), ((10, 23), (12, 24.5))):
        wall(a, b, H_ - 0.5, MUD())
    tower((8.0, 42.5, 0), 1.9, 9.5, crown=False); P.tower_stair((8.0, 42.5), 1.9, 9.5, 2.7)
    name_door(door((0, 47, 0), 1.75, 2.3, 0.0), "alley", (0, 47), 1.75, 0.0); box("W", (0, 47, 2.45), (2.2, 0.5, H_ - 2.95), MUD(), 0.28, 0.03, 0.04)
    well((-6.8, 41.5, 0))
    # The narrow alley to the sinkhole.
    wall((-1.0, 47), (-1.0, 63), H_ + 0.6, MUD()); wall((1.0, 63), (1.0, 47), H_ + 0.3, MUD())
    house(-10, 48, -1.6, 61, H_); house(1.6, 48.5, 9, 60, H_ + 0.2)
    # Beams spanning the alley (ساباط).
    join([cyl("Sabat", (-1.7, 16.6 + i * 0.42, H_ - 0.55), 0.07, 3.4, WOOD(), 10, None, 6, 0.02, axis=(1, 0, 0)) for i in range(6)], "Sabat"); box("SabatRoof", (0, 17.6, H_ - 0.46), (3.2, 2.6, 0.18), MUD(), 0.3, 0.03, 0.02)
    # Sinkhole mouth, rope and tripod.
    rock = limestone("PitRock", 0.05, (0.20, 0.15, 0.105), (0.42, 0.33, 0.235)); bm = bmesh.new(); N = 64; prof = [(6.0, 0.02), (4.6, 0.10), (3.9, 0.02), (3.35, -0.55), (3.1, -1.8), (3.25, -4), (3.0, -7), (3.3, -12)]
    L = [[bm.verts.new((r * (1 + 0.10 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 0.4)))) * math.cos(a), 76 + r * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, N, endpoint=False)] for r, z in prof]
    for a, b in zip(L, L[1:]):
        for i in range(N):
            bm.faces.new((a[(i + 1) % N], a[i], b[i], b[(i + 1) % N]))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True); rough(new("PitMouth", bm, rock, True), 0.28, 0.8, 5, 0.05); cyl("PitVoid", (0, 76, -11.9), 3.6, 0.05, DARK(), 32)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.5; b = Vector((4.4 * math.cos(a), 76 + 4.4 * math.sin(a), 0)); t = Vector((0, 76, 4.2)); cyl("Tripod", b, 0.10, (t - b).length + 0.3, WOOD(), 12, 0.07, 8, 0.02, axis=tuple(t - b))
    cyl("PitRope", (0, 76, -11), 0.022, 15.0, M.flat("Rope2", (0.16, 0.11, 0.06), 0.95), 8)
    for p, s in (((-12.5, 0, 0), 1), ((11.5, 13, 0), 2), ((-9.4, 29.5, 0), 5), ((12.5, 52, 0), 6), ((-7.5, 70, 0), 9), ((8, 72, 0), 11)):
        athel(p, 4.8, s)
    # Drums on the sand between the rows.
    for i, (x, y) in enumerate(((-0.55, 32.0), (0.35, 34.6), (-0.25, 37.6), (0.6, 39.8))):
        drum_tar((x, y, 0.03 + dune(x, y)), 0.0 if i != 1 else 0.35, i)
    lantern((-1.12, 12.0, dune(-1.1, 12)), 38); lantern((0.0, 29.6, dune(0, 29.6)), 45); lantern((0.1, 41.2, dune(0, 41.2)), 30); lantern((3.7, 74.2, 0.15), 30)
    for i, ((x, y, z), rz) in enumerate(samri_rows()):
        marker(f"CREATURE_radeed_{i:02d}", (x, y, dune(x, y)), rz)
    marker("SPAWN_player", (0, -6, 0.1), math.pi); marker("TAPE_02", (0.9, 8.2, 0.1)); marker("CREATURE_siluwa", (0, 58, 0.1)); marker("EXIT_dahl", (0, 76, 0))
    for n, x, y in (("PATROL_a0", 0, 4), ("PATROL_a1", 0, 22), ("PATROL_b0", -7, 28), ("PATROL_b1", 8.5, 28), ("PATROL_b2", 5, 45.5), ("PATROL_b3", -8, 45), ("PATROL_c0", 0, 49), ("PATROL_c1", 0, 62), ("DIRECTOR_0", 0, 21.5), ("DIRECTOR_1", -9.5, 36), ("DIRECTOR_2", 9.5, 30), ("DIRECTOR_3", 0, 5), ("DIRECTOR_4", -5, 66), ("DIRECTOR_5", 5, 66),
                    ("TRIG_gate", 0, 1.0), ("TRIG_house", -0.6, 17.2), ("TRIG_square", 0, 26), ("TRIG_mid", 0, 35.4), ("TRIG_alley", 0, 48.5), ("TRIG_pit", 0, 64), ("KNOCK_door", -1.5, 17.2), ("EXIT_nakhl", -7.0, 69), ("SPAWN_pit", -5.2, 69.5), ("TAPE_04", 9.5, 36.5), ("TAPE_05", 3.2, 66)):
        marker(n, (x, y, dune(x, y) + 0.05), math.pi)
    bound((-3.5, 2), (-3.5, -9), (3.5, -9), (3.5, 2)); bound((-9.8, 10.9), (-9.8, 12.3)); bound((9.4, 9.4), (9.4, 10.7)); bound((-10.9, 22.4), (-10.9, 23.7)); bound((-11, 44.9), (-11, 47.1)); bound((12, 37.9), (12, 47.1)); bound((-9, 60.9), (-9, 85), (9, 85), (9, 59.9)); P.drag_marks(dune)
    for i, p in enumerate(((-1.0, 24.5), (9.5, 26), (-10.2, 44), (0.6, 62))):
        marker(f"HIDE_{i}", (*p, 0))
    night(0.06, 1.7, (-0.55, 0.5, -0.62)); return dune


# ================================================================ 3. الدحل

def face_mesh(kind, seed, deg, drop):
    """A screaming villager's head, neck and shoulders for the wall of mouths."""
    import human as Hm, characters as K
    r = np.random.default_rng(seed); g = "male" if kind else "female"
    h = Hm.Human(g, "old" if r.random() < 0.7 else "young", "min", "min", mods={"cheek/lr-cheek-volume-decr": 0.8, "expr/mouth-open": 0.9 if deg > 5 else 0.0, "head/head-fat-decr": r.uniform(0, 1), "nose/nose-hump-incr": r.uniform(0, 1), "expr/eye-left-closure": 1, "expr/eye-right-closure": 1})
    if deg > 5:
        K.jaw_break(h, deg, drop)
    fl = Hm.floor_of(h); d = h.body(); W = d["W"]; top = [Hm.KEEP.index(k) for k in ("head", "jaw", "neck01")]
    f = h.a["faceVerts"].reshape(-1, 4); keep = Hm.visible_body_faces(h) & (W[:, top].sum(1)[f].mean(1) > 0.35)
    o, _ = Hm.mesh_object("Face", d, fl, keep); o.vertex_groups.clear(); c = Hm.to_blender(h.joint("head____head")); o.data.transform(Matrix.Translation((-c[0], -c[1], -(c[2] - fl) - 0.06)))
    return o


def hand_mesh(seed):
    import human as Hm
    h = Hm.Human("male", "old", "min", "min"); fl = Hm.floor_of(h); d = h.body(); idx = [i for i, k in enumerate(Hm.KEEP) if (k.startswith(("wrist", "finger")) or k == "lowerarm01.L") and k.endswith(".L")]
    f = h.a["faceVerts"].reshape(-1, 4); keep = Hm.visible_body_faces(h) & (d["W"][:, idx].sum(1)[f].mean(1) > 0.5); o, _ = Hm.mesh_object("Hand", d, fl, keep); o.vertex_groups.clear()
    a = Vector(Hm.to_blender(h.joint("lowerarm01.L____head"))) - Vector((0, 0, fl)); b = Vector(Hm.to_blender(h.joint("wrist.L____head"))) - Vector((0, 0, fl)); q = (b - a).rotation_difference(Vector((0, -1, 0.15)))
    o.data.transform(q.to_matrix().to_4x4() @ Matrix.Translation(-a.lerp(b, 0.55))); return o


def mouth_wall(vox=0.015, wide=9.0, high=6.4):
    """فم الدحل: villagers fused into wet limestone around one enormous breathing mouth."""
    faces = [face_mesh(i % 3 != 0, i, [26, 34, 18, 0, 38, 30][i % 6], [0.35, 0.6, 0.2, 0, 0.7, 0.5][i % 6]) for i in range(6)]; hands = [hand_mesh(0)]
    parts = []; r = np.random.default_rng(11); placed = []
    bend = lambda x, z: max(0, abs(x) - wide / 2 + 1.3, z - high + 1.3) ** 2 * 1.1
    surf = lambda x, z: -bend(x, z) + 0.55 * noise.fractal(Vector((x * 0.45, z * 0.45, 7)), 0.9, 2, 5) + 0.10 * (x * x) * 0.22
    def gape(x, z):
        """1 on the lips: a lopsided, sagging, torn mouth instead of a neat oval."""
        a = math.atan2(z - 2.55, x); k = 1 + 0.16 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, 5))) + 0.05 * noise.noise(Vector((math.cos(a) * 6, math.sin(a) * 6, 8)))
        return math.hypot((x + 0.16 * (z - 2.55)) / 1.12, (z - 2.55) / 1.95) / k
    bm = bmesh.new(); nx, nz = int(wide / 0.07), int(high / 0.07); V = []
    for j in range(nz + 1):
        V.append([])
        for i in range(nx + 1):
            x, z = (i / nx - 0.5) * wide, j / nz * high; e = gape(x, z); y = -surf(x, z)
            y += -0.46 * math.exp(-((e - 1.10) / 0.17) ** 2) * (1 + 0.55 * noise.noise(Vector((math.atan2(z - 2.55, x) * 7, e * 1.5, 3)))) + (2.6 * (1 - min(1, e / 0.97)) ** 0.45 if e < 0.97 else 0)
            V[-1].append(bm.verts.new((x, y, z)))
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    ed = [e for e in bm.edges if e.is_boundary]; ex = bmesh.ops.extrude_edge_only(bm, edges=ed)
    for v in [g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.y = 3.4
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); base = new("FamAlDahl", bm); parts.append(base)
    # Stalactite teeth.
    for i in range(26):
        a = 2 * math.pi * i / 26 + r.uniform(-0.05, 0.05); x, z = 1.25 * 0.98 * math.cos(a), 2.55 + 1.75 * 0.98 * math.sin(a); up = math.sin(a) > 0; L = r.uniform(0.18, 0.95) * (1 if up else 0.7) * (0.35 + 0.65 * abs(math.sin(a)))
        if r.random() < 0.18:
            continue
        q_ = gape(x, z); x /= q_; z = 2.55 + (z - 2.55) / q_
        parts.append(cyl("Tooth", (x, -0.18 - surf(x, z) * 0.5 + r.uniform(-0.05, 0.15), z + (0.12 if up else -0.12)), 0.095, L + 0.12, None, 12, 0.012, 8, 0.02, axis=(-math.cos(a) * 0.35, -0.12, -1 if up else 1)))
    tries = 0
    while len(placed) < 58 and tries < 4000:
        tries += 1; x, z = r.uniform(-wide / 2 + 0.7, wide / 2 - 0.7), r.uniform(0.3, high - 0.7); e = gape(x, z)
        if e < 1.38 or any((x - a) ** 2 + (z - b) ** 2 < 0.50 ** 2 for a, b in placed):
            continue
        placed.append((x, z)); f = faces[r.integers(len(faces))]; q = C.link(bpy.data.objects.new("F", f.data.copy())); s = r.uniform(1.35, 2.1) * (1.15 if e < 1.9 else 1); q.data.transform(Matrix.Translation((x, -surf(x, z) - 0.055 * s + r.uniform(-0.03, 0.03), z)) @ Matrix.Rotation(r.uniform(-0.75, 0.75), 4, "Y") @ Matrix.Rotation(r.uniform(-0.45, 0.45), 4, "Z") @ Matrix.Rotation(r.uniform(-0.45, 0.25), 4, "X") @ Matrix.Scale(s, 4)); parts.append(q)
    hp = []
    while len(hp) < 26:
        x, z = r.uniform(-wide / 2 + 0.3, wide / 2 - 0.3), r.uniform(0.2, high - 0.5); e = gape(x, z)
        if e < 1.2 or any((x - a) ** 2 + (z - b) ** 2 < 0.22 ** 2 for a, b in placed):
            continue
        hp.append((x, z)); q = C.link(bpy.data.objects.new("Hd", hands[0].data.copy())); mir = Matrix.Scale(-1, 4, (1, 0, 0)) if r.random() < 0.5 else Matrix.Identity(4); q.data.transform(Matrix.Translation((x, -surf(x, z) - 0.02, z)) @ Matrix.Rotation(r.uniform(-1.3, 1.3), 4, "Y") @ Matrix.Rotation(r.uniform(-0.5, 0.3), 4, "X") @ mir @ Matrix.Scale(1.7, 4)); parts.append(q)
    for o in faces + hands:
        bpy.data.objects.remove(o)
    # Close every part so the voxel remesher can fuse them.
    for q in parts[1:]:
        bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(q.data); bm.free(); q.data.materials.clear()
    w = join(parts, "FamAlDahl"); C.voxel(w, vox); C.smooth(w, 1, 0.5); w.data.materials.clear(); w.data.polygons.foreach_set("use_smooth", np.ones(len(w.data.polygons), bool)); return w


def dahl(vox=0.015):
    rock = limestone("Limestone", 0.6); flesh = limestone("MouthRock", 0.75, (0.15, 0.095, 0.075), (0.36, 0.27, 0.215))
    w = mouth_wall(vox); w.data.materials.append(flesh); w.location = (0, 13, 0)
    # The chamber: a long lumpy tunnel ending at the wall.
    bm = bmesh.new(); N, K = 72, 66; L = []
    for j in range(K + 1):
        y = -9 + j / K * 26.4; f = max(0, min(1, (y - 10.6) / 2.6)); f = f * f * (3 - 2 * f); r = 3.3 + 2.0 * max(0, min(1, (y + 1) / 9)) + 0.5 * math.sin(y * 0.8); row = []
        for i in range(N):
            a = 2 * math.pi * i / N; k = 1 + 0.30 * noise.fractal(Vector((math.cos(a) * 1.4, y * 0.28, math.sin(a) * 1.4)), 0.9, 2, 5); x, z = r * k * math.cos(a), 2.1 + r * 0.86 * k * math.sin(a)
            # The rock closes in on the wall of faces, so it reads as part of the cave and not as a slab standing in it.
            sq = lambda v: math.copysign(abs(v) ** 0.62, v); m = 1 + 0.35 * (k - 1); x += (3.75 * m * sq(math.cos(a)) - x) * f; z += (2.7 + 2.85 * m * sq(math.sin(a)) - z) * f
            row.append(bm.verts.new((x, y, max(z, -0.05 + 0.10 * noise.noise(Vector((x * 0.7, y * 0.7, 1))) + 0.03 * abs(x)))))
        L.append(row)
    for a, b in zip(L, L[1:]):
        for i in range(N):
            bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    bm.faces.new(L[-1]); bm.faces.new(L[0][::-1])
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and all(len(f.verts) == 4 for f in e.link_faces)], cuts=1, use_grid_fill=True); c = new("Cave", bm, rock, True); rough(c, 0.10, 1.6, 3, 0.02)
    r = np.random.default_rng(5); st = []
    for i in range(70):
        x, y = r.uniform(-4, 4), r.uniform(-7, 11); top = 2.1 + 3.6 + 0.6 * r.random() if y > 4 else 2.1 + 2.7; Ln = r.uniform(0.3, 1.9) * (1 if abs(x) > 1 else 0.6)
        st.append(cyl("Stal", (x, y, top + 0.3), r.uniform(0.05, 0.19), Ln + 0.5, rock, 12, 0.008, 12, 0.03, axis=(r.uniform(-0.04, 0.04), r.uniform(-0.04, 0.04), -1)))
        if abs(x) > 1.5 and r.random() < 0.45:
            st.append(cyl("Mite", (x, y, -0.1), r.uniform(0.10, 0.26), r.uniform(0.2, 0.9), rock, 12, 0.03, 8, 0.03))
    join(st, "Stalactites")
    g = M.G("BlackWater"); v = g.coord(); wat = g.out(Base_Color=(0.004, 0.005, 0.006), Roughness=0.03, Normal=g.bump(g.noise(v, 3.5, 3), 0.05, 0.01)); ground("Water", (9, 14), 1.0, lambda x, y: 0.035, wat, (0, 6))
    lantern((2.1, 9.6, 0.10), 230); lantern((-2.4, 9.9, 0.12), 190); S.light("SPOT", (0, -6.5, 12), (0, -6.5, 0), 900, (0.50, 0.64, 1.0), 0.6, 26, name="Shaft"); marker("LIGHT_shaft", (0, -6.5, 5)); S.light("AREA", (0, 14.6, 2.4), (0, 10, 2.4), 30, (0.85, 0.10, 0.05), 0.8, name="Throat"); marker("LIGHT_throat", (0, 13.8, 2.4))
    cyl("Rope", (0.0, -6.5, 0.1), 0.02, 9, M.flat("Rope3", (0.16, 0.11, 0.06), 0.95), 8); marker("SPAWN_player", (0, -6, 0.1), math.pi); marker("CREATURE_fam", (0, 11.6, 0.1)); marker("DIRECTOR_0", (-2.6, -1, 0.1)); marker("DIRECTOR_1", (2.6, -1, 0.1)); marker("DIRECTOR_2", (0, -6.5, 0.1)); marker("TRIG_wall", (0, 5.5, 0.1)); marker("TAPE_06", (1.6, 1.2, 0.1)); S.world((0.004, 0.005, 0.007), 1)


BUILD = {"station": station, "hijra": hijra, "dahl": dahl}
