"""سيارة نايف من داخل: the cab of a small Japanese pickup of about 1985, seen only at night from the driver's seat (the opening).
The car looks along -Y, the driver sits at +X. Origin: the floor, in the middle. TAPE_dad is the cassette, all the way in.
    python cab.py <out.png> [close]"""
import bpy, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mats as M, worlds as W, cave as K, household as Q
from mathutils import Vector, Matrix
from worlds import box, join, _get, IRON
from najdi import cloud, step

WHEEL_AT, WHEEL_TILT = Vector((0.37, -0.235, 0.815)), math.radians(62)
DECK = Vector((-0.02, -0.405, 0.655))         # middle of the front of the radio


def vinyl(name="DashVinyl", color=(0.050, 0.036, 0.027), seed=71, n=1024, T=0.5):
    """Padded vinyl, grained like leather, greyed by dust and polished where hands go."""
    a, b = cloud(n, n, 0.35, seed), cloud(n, n, 0.5, seed + 1); h = -np.exp(-(np.minimum(np.abs(a), np.abs(b)) / 0.16) ** 2); d = step(-0.6, 2.0, cloud(n, n, 1.5, seed + 2))
    c = np.array(color)[None, None] * (0.80 + 0.35 * (1 + h))[..., None]; c = c * (1 - 0.45 * d[..., None]) + np.array((0.15, 0.115, 0.080)) * 0.45 * d[..., None]
    return K.tile(name, T, h * 0.00035 + cloud(n, n, 1.4, seed + 3) * 0.0010, c, np.clip(0.42 - 0.26 * d + 0.05 * h, 0.05, 0.6))


def rods(points, r, mat, seg=8):
    return [Q.rod(p, q, r, mat, seg) for p, q in zip(points, points[1:])]


def cab():
    v = _get("vinyl", vinyl); lt = _get("vinyltan", lambda: vinyl("DoorVinyl", (0.105, 0.068, 0.042), 81)); blk = _get("cabblack", lambda: M.flat("CabBlack", (0.012, 0.012, 0.013), 0.38)); dark = _get("cabdark", lambda: M.flat("CabDark", (0.002, 0.002, 0.002), 0.9))
    chrome = _get("cabchrome", lambda: M.flat("CabChrome", (0.55, 0.54, 0.52), 0.24, 1.0)); amber = _get("dialglow", lambda: M.flat("DialGlow", (0.30, 0.16, 0.05), 0.5, 0, (1.0, 0.50, 0.14), 1.3)); face = _get("gaugeglow", lambda: M.flat("GaugeGlow", (0.02, 0.05, 0.04), 0.5, 0, (0.10, 0.42, 0.30), 0.10))
    tick = _get("tickglow", lambda: M.flat("TickGlow", (0.4, 0.5, 0.4), 0.5, 0, (0.50, 0.95, 0.70), 1.1)); needle = _get("needleglow", lambda: M.flat("NeedleGlow", (0.5, 0.1, 0.02), 0.5, 0, (1.0, 0.25, 0.05), 1.6)); coat = _get("cabpaint", lambda: Q.old_paint("CabPaint", (0.33, 0.30, 0.24), 77, 0.30, 2.0))
    B = lambda c, s, m, bev=0.004, rz=0.0: box("Cab", c, s, m, 0, 0, bev, rz)
    # The board: a padded top, a hood over the clocks, a flat face below.
    B((0, -0.70, 0.735), (1.44, 0.50, 0.085), v, 0.030); B((0, -0.655, 0.52), (1.42, 0.46, 0.225), v, 0.014); B((0.37, -0.475, 0.795), (0.44, 0.20, 0.085), v, 0.030); B((0, -0.62, 0.40), (1.40, 0.30, 0.13), blk, 0.01)
    B((0.37, -0.418, 0.690), (0.365, 0.012, 0.118), dark, 0.004); B((0.37, -0.385, 0.800), (0.42, 0.10, 0.016), v, 0.007)
    for sx in (-1, 1):
        B((0.37 + sx * 0.198, -0.395, 0.690), (0.024, 0.075, 0.125), v, 0.008)
    def clock(x, z, r, n, at, big=5):
        o = [Q.rod((x, -0.4105, z), (x, -0.4095, z), r, face, 40), Q.rod((x, -0.4115, z), (x, -0.4085, z), r * 1.05, chrome, 40)]
        for i in range(n):
            a = math.radians(225 - 270 * i / (n - 1)); k = i % big == 0; p = lambda q: (x - q * math.cos(a), -0.4080, z + q * math.sin(a)); o.append(Q.rod(p(r * (0.76 if k else 0.85)), p(r * 0.94), 0.0011 if k else 0.0006, tick, 4))
        a = math.radians(225 - 270 * at); o += [Q.rod((x, -0.4070, z), (x - r * 0.82 * math.cos(a), -0.4070, z + r * 0.82 * math.sin(a)), 0.0009, needle, 4), Q.rod((x, -0.409, z), (x, -0.4055, z), 0.006, blk, 14)]
        return o
    clock(0.445, 0.748, 0.050, 33, 0.52, 4); clock(0.330, 0.748, 0.050, 25, 0.38, 4); clock(0.248, 0.728, 0.022, 9, 0.30); clock(0.248, 0.778, 0.022, 9, 0.55)
    # Vents, the glove box, the ash tray, the heater.
    for x in (-0.58, -0.14, 0.10, 0.625):
        B((x, -0.424, 0.680), (0.115, 0.012, 0.055), dark, 0.003)
        for i in range(5):
            B((x, -0.418, 0.684 + i * 0.0105), (0.108, 0.010, 0.0022), blk, 0)
    B((-0.46, -0.423, 0.545), (0.40, 0.010, 0.105), v, 0.006); B((-0.46, -0.416, 0.628), (0.050, 0.008, 0.013), chrome, 0.002); B((-0.02, -0.421, 0.545), (0.20, 0.014, 0.060), blk, 0.004)
    for i in range(3):
        B((-0.02, -0.4135, 0.558 + i * 0.016), (0.165, 0.002, 0.003), dark, 0); B((-0.07 + 0.05 * i, -0.409, 0.5555 + i * 0.016), (0.012, 0.010, 0.008), chrome, 0.002)
    # The radio: a slot between two knobs, five keys and a lit band.
    x, y, z = DECK; B((x, y - 0.014, z - 0.036), (0.196, 0.024, 0.072), blk, 0.003); B((x, y - 0.003, z - 0.036), (0.202, 0.004, 0.0025), chrome, 0); B((x, y - 0.003, z + 0.034), (0.202, 0.004, 0.0025), chrome, 0)
    B((x, y - 0.0025, z + 0.0015), (0.112, 0.003, 0.0165), dark, 0); B((x, y - 0.002, z + 0.0235), (0.112, 0.003, 0.0075), amber, 0); B((x + 0.02, y - 0.0002, z + 0.0235), (0.0014, 0.002, 0.0075), needle, 0)
    for i in range(13):
        B((x - 0.050 + i * 0.0083, y - 0.0003, z + 0.0235 + 0.003 * (i % 3 != 0)), (0.0007, 0.001, 0.0075 - 0.003 * (i % 3 != 0)), dark, 0)
    for i in range(5):
        B((x - 0.0475 + i * 0.0238, y + 0.001, z - 0.026), (0.0215, 0.007, 0.0125), chrome if i == 0 else blk, 0.0015)
    for s in (-1, 1):
        k = x + s * 0.079; Q.rod((k, y - 0.004, z), (k, y + 0.017, z), 0.0155, blk, 26); Q.rod((k, y + 0.016, z), (k, y + 0.0185, z), 0.0125, chrome, 26); Q.rod((k, y - 0.004, z), (k, y + 0.003, z), 0.0195, chrome, 26)
    # His tape, all the way in. Unity pulls it out toward the driver (Blender +Y).
    shell = _get("tapeshell", lambda: M.flat("TapeShell", (0.020, 0.019, 0.018), 0.33)); lab = M.decal("TapeLabel", M.arabic_image(["إلى نايف"], os.path.join(W.FONTS, "aref-ruqaa.ttf"), (900, 330), 200, (0.025, 0.035, 0.13), 0.10))
    paper = _get("tapepaper", lambda: M.flat("TapePaper", (0.52, 0.45, 0.31), 0.85)); ty = y - 0.034; tz = z + 0.0035
    t = [box("T", (x, ty, tz), (0.1004, 0.0638, 0.0088), shell, 0, 0, 0.0012), box("T", (x, ty + 0.006, tz + 0.0088), (0.088, 0.040, 0.0003), paper, 0, 0, 0), box("T", (x, ty - 0.026, tz + 0.0088), (0.066, 0.0125, 0.0014), shell, 0, 0, 0.0004)]
    t += [Q.rod((x + s * 0.0212, ty - 0.0005, tz - 0.0002), (x + s * 0.0212, ty - 0.0005, tz + 0.00925), 0.0052, dark, 14) for s in (-1, 1)]
    t = join(t, "T"); t.name = t.data.name = "KEEP_TAPE_dad"
    d = W.plane_decal("Label", (0, 0, 0), (0.070, 0.0257), lab, 0, 0); d.data.transform(Matrix.Translation((x, ty + 0.0145, tz + 0.0093)) @ Matrix.Rotation(math.pi, 4, "Z")); d.name = "KEEP_LABEL_dad"
    # The wheel.
    P = [Vector((0.187 * math.cos(a), 0.187 * math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 57)]; w = rods(P, 0.0125, blk, 10) + [Q.lathe([(0.040, -0.035), (0.062, -0.012), (0.060, 0.004), (0.040, 0.014), (0.002, 0.016)], blk, 28)]
    for a in (math.radians(200), math.radians(-20), math.radians(270)):
        w.append(Q.rod((0.045 * math.cos(a), 0.045 * math.sin(a), -0.004), (0.183 * math.cos(a), 0.183 * math.sin(a), 0), 0.011, blk, 8, 0.009))
    w = join(w, "S"); w.data.transform(Matrix.Translation(WHEEL_AT) @ Matrix.Rotation(-WHEEL_TILT, 4, "X") @ Matrix.Rotation(math.pi, 4, "Z")); w.name = w.data.name = "KEEP_WHEEL_steer"; Q.rod(WHEEL_AT + Vector((0, -0.02, -0.02)), (0.37, -0.46, 0.665), 0.030, blk, 14)
    # The frame round the glass, the roof, the doors, and the bonnet beyond.
    for s in (-1, 1):
        rods([(s * 0.735, -0.97, 0.79), (s * 0.690, -0.62, 1.12), (s * 0.640, -0.30, 1.395)], 0.030, lt, 10); rods([(s * 0.640, -0.30, 1.395), (s * 0.660, 0.55, 1.41)], 0.034, lt, 10)
        B((s * 0.765, -0.17, 0.0), (0.06, 1.45, 0.845), lt, 0.02); B((s * 0.722, -0.05, 0.60), (0.045, 0.34, 0.045), v, 0.015); Q.rod((s * 0.735, -0.30, 0.52), (s * 0.700, -0.30, 0.52), 0.012, chrome, 10); Q.rod((s * 0.700, -0.30, 0.52), (s * 0.700, -0.23, 0.575), 0.007, chrome, 8)
        rods([(s * 0.735, -0.52, 0.86), (s * 0.722, -0.52, 1.20)], 0.009, blk, 8)
    B((0, -0.29, 1.375), (1.30, 0.085, 0.045), lt, 0.016); B((0, 0.16, 1.420), (1.34, 0.92, 0.03), lt, 0.01); rods([(-0.72, -0.985, 0.80), (0.72, -0.985, 0.80)], 0.014, blk, 8)
    for s in (-1, 1):                         # sun visors
        B((s * 0.34, -0.245, 1.357), (0.42, 0.13, 0.014), lt, 0.006)
    h = B((0, -1.60, 0.665), (1.36, 1.10, 0.05), coat, 0.03); h.data.transform(Matrix.Translation((0, -1.05, 0.70)) @ Matrix.Rotation(math.radians(5), 4, "X") @ Matrix.Translation((0, 1.05, -0.70))); B((0, -1.60, 0.10), (1.40, 1.10, 0.53), dark, 0.03)
    rods([(0.62, -1.03, 0.795), (0.10, -1.025, 0.812)], 0.0045, blk, 6); rods([(0.02, -1.03, 0.795), (-0.50, -1.025, 0.812)], 0.0045, blk, 6)
    # The mirror, and hanging from it the beads.
    B((0, -0.36, 1.285), (0.215, 0.022, 0.058), blk, 0.012); Q.rod((0, -0.345, 1.335), (0, -0.325, 1.385), 0.007, blk, 8); bead = _get("bead", lambda: M.flat("Bead", (0.26, 0.055, 0.012), 0.22)); o = []
    for i in range(33):
        a = 2 * math.pi * i / 33; q = Vector((0.026 * math.sin(a) * (1 - 0.3 * math.cos(a)), 0, -0.075 + 0.072 * math.cos(a))); o.append(Q.lathe([(0.0008, -0.0052), (0.0042, -0.003), (0.0054, 0), (0.0042, 0.003), (0.0008, 0.0052)], bead, 8)); o[-1].data.transform(Matrix.Translation(q) @ Matrix.Rotation(-a, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    o += [Q.rod((0, 0, -0.147), (0, 0, -0.172), 0.0035, bead, 8), Q.rod((0, 0, -0.172), (0, 0, -0.215), 0.0045, _get("tassel", lambda: M.flat("Tassel", (0.10, 0.008, 0.008), 0.9)), 8, 0.0075)]
    o = join(o, "Beads"); o.data.transform(Matrix.Translation((0.0, -0.350, 1.287))); o.name = o.data.name = "KEEP_THREAD_beads"
    W.marker("EYE", (0.37, 0.30, 1.16), 0); W.marker("DECK", tuple(DECK), 0); W.marker("LAMP_l", (0.52, -2.2, 0.60), 0); W.marker("LAMP_r", (-0.52, -2.2, 0.60), 0)


W.BUILD["cab"] = cab

if __name__ == "__main__":
    import human as H, scene as S, garments as C
    H.reset(); S.setup(960, 540, 12); cab(); sc = bpy.context.scene
    for m in bpy.data.materials:
        if K.MAPS.get(m.name):
            a, nr, g = K.MAPS[m.name]; t = m.node_tree; b = t.nodes["Principled BSDF"]; i = t.nodes.new("ShaderNodeTexImage"); i.image = M.np_image(m.name + "_v", a); t.links.new(i.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 1 - float(g.mean())
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); C.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
    a, b, cam.data.lens = ((0.37, 0.30, 1.16), (0.16, -1.2, 0.92), 20) if len(sys.argv) < 3 else ((0.05, -0.17, 0.80), (-0.02, -0.42, 0.655), 32)
    cam.location = a; cam.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); sc.view_settings.exposure = 0.6
    S.light("AREA", (0.0, 0.1, 1.33), (0, -0.6, 0.6), 5, (1.0, 0.8, 0.6), 0.4); S.light("AREA", (0, -6, 4), (0, -1, 0.8), 120, (0.6, 0.75, 1.0), 2.0); sc.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
