"""The longer night: what is behind the sealed doors, the stair of the watchtower, the palm gardens and
the three-storey passages under the sinkhole. Registers its worlds in worlds.BUILD."""
import bpy, bmesh, math, os
import numpy as np
import garments as C, mats as M, scene as S, worlds as W
from mathutils import Vector, Matrix, noise
from worlds import box, cyl, marker, bound, join, wall, new, ground, lantern, MUD, WOOD, DARK, IRON, _get

R = np.random.default_rng(21)
sadu = lambda i: _get(f"wool{i}", lambda: W._sadu(((0.28, 0.025, 0.02), (0.02, 0.018, 0.018))[i], i))
clay = lambda: _get("clay", lambda: W.paint("Clay", (0.30, 0.14, 0.07), 0.25))
chalk = lambda: _get("chalk", lambda: M.flat("Chalk", (0.42, 0.38, 0.32), 1))
coal = lambda: _get("coaldust", lambda: M.flat("CharcoalLine", (0.012, 0.010, 0.009), 1))
cloth = lambda: _get("blanket", lambda: W.mud("Blanket", (0.10, 0.07, 0.055), (0.20, 0.14, 0.10), False, 3.0))
board = lambda: _get("cardboard", lambda: W.mud("Cardboard", (0.26, 0.17, 0.09), (0.36, 0.25, 0.14), False, 2.0))
brass = lambda: _get("brass", W._brass)


def floor(x0, y0, x1, y1, z=0.07):
    return ground("MajlisFloor", (x1 - x0, y1 - y0), 0.6, lambda x, y: z + noise.noise(Vector((x, y, 0))) * 0.012, MUD(), ((x0 + x1) / 2, (y0 + y1) / 2))


def lathe(name, c, prof, mat, seg=24):
    bm = bmesh.new(); L = [[bm.verts.new((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + h)) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)] for r, h in prof]
    for a, b in zip(L, L[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])
    return new(name, bm, mat, True)


def jar(c, s=1.0):
    """زير: the big clay water jar."""
    return lathe("Jar", c, [(r * s, h * s) for r, h in ((0.10, 0), (0.22, 0.10), (0.31, 0.32), (0.32, 0.50), (0.24, 0.72), (0.14, 0.82), (0.17, 0.90), (0.13, 0.90), (0.10, 0.78))], clay())


def hearth(hx, hy, w=1.1, d=1.5, lit=True, energy=80):
    box("Wijar", (hx, hy, 0.05), (w, d, 0.20), MUD(), 0.15, 0.015, 0.05); box("Ash", (hx, hy, 0.15), (w * 0.72, d * 0.76, 0.11), _get("ash", lambda: M.flat("Ash", (0.045, 0.042, 0.04), 1)), 0.08, 0.02, 0.02)
    ember = _get("ember", lambda: M.flat("Ember", (0.1, 0.02, 0.005), 1, 0, (1.0, 0.16, 0.02), 9))
    for i in range(22):
        a, r = R.uniform(0, 6.28), R.uniform(0, 0.26); cyl("Coal", (hx + r * math.cos(a), hy + r * math.sin(a), 0.23), 0.035, 0.05, ember if lit and i % 3 == 0 else DARK(), 7, 0.02, 2, 0.012, axis=tuple(R.normal(0, 1, 3)))
    if lit:
        S.light("POINT", (hx, hy, 0.6), (0, 0, 0), energy, (1.0, 0.30, 0.07), 0.15, name="Hearth")


def niche_shelf(x, y, rz, n=5):
    """كمار: shelves cut for cups and pots."""
    M4 = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, "Z"); o = [box("Kamar", (0, 0, 0.55 + k * 0.42), (1.9, 0.30, 0.05), MUD(), 0.25, 0.01, 0.02) for k in range(4)] + [box("Kamar", (s * 0.95, 0, 0.35), (0.10, 0.32, 1.7), MUD(), 0.25, 0.01, 0.03) for s in (-1, 1)]
    for k in range(3):
        for i in range(n):
            if R.random() < 0.3:
                continue
            o.append(lathe("Cup", (-0.75 + i * 0.36 + R.uniform(-0.05, 0.05), 0, 0.605 + k * 0.42), ((0.022, 0), (0.030, 0.02), (0.046, 0.07), (0.043, 0.07), (0.026, 0.02)), [brass(), clay()][int(R.integers(2))], 12))
    q = join(o, "Kamar"); q.data.transform(M4); return q


def cushions(x, y0, n, face=1):
    for i in range(n):
        box("Cushion", (x, y0 + i * 1.5, 0.08), (0.65, 1.4, 0.18), sadu(i % 2), 0.15, 0.02, 0.06); box("Markaa", (x - face * 0.2, y0 + 0.75 + i * 1.5, 0.26), (0.28, 0.42, 0.30), sadu(0), 0.1, 0.015, 0.06)


def paper(name, loc, rz=0.3, flat=True, s=1.0):
    o = box("Card", (0, 0, 0), (0.34 * s, 0.24 * s, 0.008), board(), 0, 0.0, 0.002)
    for i in range(4):
        q = box("Ink", (R.uniform(-0.02, 0.02) * s, (0.075 - i * 0.05) * s, 0.0085), (R.uniform(0.18, 0.27) * s, 0.012 * s, 0.001), coal(), 0, 0, 0); o = join([o, q], "Card")
    o.data.transform(Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, "Z") @ (Matrix.Identity(4) if flat else Matrix.Rotation(math.radians(78), 4, "X")))
    marker(name, loc, rz); return o


# ================================================================ Behind the sealed doors

def house_saud(x0, y0, x1, y1):
    """سعود: he kept the coffee fire. The brass mortar still beats."""
    floor(x0, y0, x1, y1); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hearth(x1 - 1.3, cy, energy=130); [W.dallah((x1 - 1.42, cy - 0.5 + i * 0.28, 0.255), s) for i, s in enumerate((1.6, 1.3, 1.1, 0.95))]
    cushions(x1 - 0.7, y0 + 0.9, 2, -1); cushions(x0 + 0.75, y0 + 1.0, 2); niche_shelf(cx - 0.6, y1 - 0.32, 0); niche_shelf(cx + 2.0, y0 + 0.32, math.pi)
    box("Rug", (cx, cy, 0.075), (2.8, 3.6, 0.02), sadu(0), 0.3, 0.008, 0.008)
    # النجر: the brass mortar and its pestle, alone in the middle of the rug.
    o = [lathe("Nijr", (cx, cy, 0.09), ((0.13, 0), (0.14, 0.03), (0.085, 0.07), (0.10, 0.12), (0.125, 0.24), (0.145, 0.27), (0.11, 0.27), (0.09, 0.12)), brass(), 28)]; join(o, "Nijr")
    p = cyl("Pestle", (cx, cy, 0.20), 0.022, 0.42, brass(), 14, 0.028, 4, 0, axis=(0.18, 0.05, 1)); p.name = "KEEP_NC_PESTLE"
    lantern((cx - 1.9, cy + 2.3, 0.09), 70); marker("PUZ_saud", (cx, cy, 0.3)); marker("TAPE_07", (x0 + 1.3, y0 + 0.7, 0.1)); marker("VOICE_saud", (x1 - 0.8, cy + 1.6, 1.0)); paper("EV_1", (cx + 1.5, y0 + 0.42, 1.03), 0.1)


def house_muznah(x0, y0, x1, y1):
    """مزنة: the weaver. Three threads hang from the beam, and a cradle nobody rocks."""
    floor(x0, y0, x1, y1); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    o = [cyl("Loom", (cx - 1.4, cy - 2.0 + k * 3.6, 0.16), 0.05, 2.8, WOOD(), 10, None, 4, 0.01, axis=(1, 0, 0)) for k in (0, 1)]
    for i in range(26):
        o.append(box("Warp", (cx - 1.1 + i * 0.09, cy - 0.2, 0.19), (0.014, 3.6, 0.008), sadu(i % 2), 0, 0, 0))
    o.append(box("Woven", (cx, cy - 1.2, 0.185), (2.4, 1.6, 0.02), sadu(0), 0.3, 0.004, 0.004)); join(o, "Loom")
    for i, (x, L) in enumerate(((-1.1, 1.9), (0.0, 1.6), (1.1, 1.3))):       # the three singing threads, long to short
        t = [cyl("Thread", (cx + x, y1 - 1.1, 2.55 - L), 0.012, L, sadu(0), 8), lathe("Weight", (cx + x, y1 - 1.1, 2.55 - L - 0.12), ((0.02, 0), (0.07, 0.04), (0.05, 0.10), (0.015, 0.14)), clay(), 14)]
        t = join(t, "T"); t.name = f"KEEP_NC_THREAD_{i}"; marker(f"THREAD_{i}", (cx + x, y1 - 1.1, 2.55))
    cyl("Bar", (cx - 1.7, y1 - 1.1, 2.56), 0.05, 3.4, WOOD(), 10, None, 4, 0.01, axis=(1, 0, 0))
    for s in (-1, 1):
        cyl("Bar", (cx + s * 1.65, y1 - 1.1, 0), 0.055, 2.6, WOOD(), 10, None, 4, 0.01)
    # المهد
    c = [box("Cradle", (x0 + 1.5, cy + 0.4, 0.55), (0.55, 1.0, 0.05), WOOD(), 0, 0.003, 0.01)] + [box("Cradle", (x0 + 1.5 + s * 0.28, cy + 0.4, 0.55), (0.03, 1.0, 0.26), WOOD(), 0, 0.003, 0.01) for s in (-1, 1)] + [box("Cradle", (x0 + 1.5, cy + 0.4 + s * 0.5, 0.55), (0.55, 0.03, 0.30), WOOD(), 0, 0.003, 0.01) for s in (-1, 1)] + [box("Cradle", (x0 + 1.5, cy + 0.4, 0.60), (0.46, 0.90, 0.10), cloth(), 0.1, 0.03, 0.04)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = Vector((x0 + 1.5 + sx * 0.28, cy + 0.4 + sy * 0.5, 0.8)); b = Vector((x0 + 1.5, cy + 0.4 + sy * 0.12, 2.6)); c.append(cyl("Cord", a, 0.008, (b - a).length, sadu(1), 6, axis=tuple(b - a)))
    c = join(c, "Cradle"); c.name = "KEEP_NC_CRADLE"; marker("CRADLE", (x0 + 1.5, cy + 0.4, 2.6))
    for i in range(5):
        lathe("Wool", (x1 - 0.8 - R.uniform(0, 0.8), y0 + 0.8 + i * 0.45, 0.08), ((0.05, 0), (0.16, 0.05), (0.19, 0.14), (0.13, 0.24), (0.03, 0.28)), sadu(i % 2), 14)
    niche_shelf(cx - 1.5, y0 + 0.32, math.pi); lantern((x1 - 1.0, y1 - 0.9, 0.09), 90); marker("PUZ_muznah", (cx, y1 - 1.1, 1.3)); marker("VOICE_muznah", (x0 + 1.5, cy + 0.4, 0.8)); paper("EV_2", (cx + 0.9, cy - 1.0, 0.22), 0.5)


def house_fahd(x0, y0, x1, y1):
    """فهد: seven years old in 1977. He is still hiding, and he is still counting."""
    floor(x0, y0, x1, y1); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box("Mat", (cx - 0.6, y1 - 1.3, 0.08), (2.0, 1.1, 0.06), sadu(1), 0.2, 0.01, 0.02)
    b = box("Blanket", (cx - 0.8, y1 - 1.2, 0.12), (1.0, 0.9, 0.62), cloth(), 0.09, 0.09, 0.25, 0.2, 0.45, 5); b.name = "KEEP_CO_BLANKET"
    # A camel of rags, a truck made of wire and tins.
    k = [box("Toy", (cx + 1.2, cy, 0.30), (0.34, 0.14, 0.14), cloth(), 0.05, 0.015, 0.05), box("Toy", (cx + 1.18, cy, 0.42), (0.12, 0.11, 0.10), cloth(), 0.04, 0.01, 0.04), box("Toy", (cx + 1.42, cy, 0.42), (0.07, 0.07, 0.20), cloth(), 0.04, 0.01, 0.02), box("Toy", (cx + 1.48, cy, 0.58), (0.15, 0.07, 0.07), cloth(), 0.04, 0.01, 0.02)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.append(cyl("Toy", (cx + 1.2 + sx * 0.13, cy + sy * 0.05, 0.08), 0.018, 0.25, WOOD(), 7))
    join(k, "ToyCamel"); tin = _get("tin", lambda: W.paint("Tin", (0.055, 0.075, 0.06), 0.7)); t = [box("Toy", (cx + 0.6, cy - 1.0, 0.14), (0.44, 0.18, 0.05), tin, 0, 0, 0.005), box("Toy", (cx + 0.45, cy - 1.0, 0.19), (0.13, 0.17, 0.12), tin, 0, 0, 0.005)]
    for sx in (-0.15, 0.15):
        for sy in (-0.11, 0.09):
            t.append(cyl("Toy", (cx + 0.6 + sx, cy - 1.0 + sy, 0.12), 0.045, 0.02, IRON(), 14, axis=(0, 1, 0)))
    t.append(cyl("Toy", (cx + 0.4, cy - 1.0, 0.2), 0.006, 0.85, IRON(), 6, axis=(-0.7, 0, 0.7))); join(t, "ToyTruck")
    # Charcoal drawings: a row of kneeling people, a tower, a door with a man in front of it.
    for i in range(12):
        x = x0 + 1.0 + i * 0.33; box("Mark", (x, y1 - 0.31, 0.80), (0.05, 0.006, 0.22), coal(), 0, 0, 0); cyl("Mark", (x, y1 - 0.305, 1.08), 0.045, 0.006, coal(), 12, axis=(0, -1, 0))
    for z, w in ((0.7, 0.34), (1.0, 0.28), (1.3, 0.22), (1.6, 0.17)):
        box("Mark", (x1 - 1.3, y1 - 0.31, z), (w, 0.006, 0.26), coal(), 0, 0, 0)
    for i in range(20):      # the count, in fives
        g, j = divmod(i, 5); box("Mark", (x0 + 0.31, cy - 1.6 + g * 0.55 + (j * 0.08 if j < 4 else 0.12), 1.1), (0.006, 0.02 if j < 4 else 0.36, 0.26 if j < 4 else 0.02), chalk(), 0, 0, 0)
    lantern((cx + 1.7, y1 - 0.8, 0.09), 60); marker("PUZ_fahd", (cx - 0.8, y1 - 1.2, 0.5)); marker("VOICE_fahd", (cx - 0.8, y1 - 1.2, 0.5)); marker("HIDE_fahd", (x0 + 0.8, y0 + 0.9, 0.1), math.pi); paper("EV_3", (cx + 0.2, cy + 0.6, 0.09), -0.4)


def house_emir(x0, y0, x1, y1):
    """بيت الأمير: the only door nobody sealed."""
    floor(x0, y0, x1, y1); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    box("Rug", (cx, cy, 0.075), (x1 - x0 - 2.2, y1 - y0 - 3.0, 0.02), sadu(0), 0.3, 0.008, 0.008); cushions(x1 - 0.75, y0 + 1.6, 6, -1); hearth(cx, y0 + 2.6, 1.5, 1.2, False)
    # الصندوق المبيّت: the studded chest.
    c = [box("Chest", (cx, y1 - 1.0, 0.14), (1.45, 0.62, 0.58), WOOD(), 0.2, 0.004, 0.015), box("Chest", (cx, y1 - 1.0, 0.72), (1.52, 0.68, 0.10), WOOD(), 0.2, 0.004, 0.02), box("Chest", (cx, y1 - 1.0, 0.08), (1.52, 0.66, 0.07), WOOD(), 0, 0.003, 0.01)]
    for i in range(13):
        for j in range(4):
            if (i + j) % 2 == 0:
                c.append(cyl("Stud", (cx - 0.66 + i * 0.11, y1 - 1.315, 0.24 + j * 0.13), 0.022, 0.014, brass(), 10, 0.008, axis=(0, -1, 0)))
    join(c, "Chest")
    # His seat, and the tools by the door.
    box("Mastaba", (x0 + 1.1, y1 - 1.4, 0.05), (1.5, 1.6, 0.42), MUD(), 0.2, 0.015, 0.05); box("Markaa", (x0 + 1.1, y1 - 1.2, 0.47), (1.0, 0.9, 0.12), sadu(1), 0.1, 0.02, 0.05)
    b = [cyl("MudBucket", (x0 + 0.9 + k * 0.5, y0 + 0.8, 0.07), 0.19, 0.32, IRON(), 20, 0.23, 2) for k in range(3)] + [box("Trowel", (x0 + 1.4, y0 + 1.4, 0.09), (0.36, 0.13, 0.03), WOOD(), 0, 0.002, 0.008, 0.5)]
    for i in range(14):
        b.append(box("Brick", (x0 + 2.6 + (i % 5) * 0.38, y0 + 0.7 + (i // 10) * 0.05, 0.07 + (i // 5) * 0.15), (0.34, 0.20, 0.14), MUD(), 0.1, 0.012, 0.02))
    join(b, "Tools")
    for i in range(9):       # cardboard, stacks of it
        box("Card", (x1 - 1.6 + R.uniform(-0.1, 0.1), y1 - 0.9 + R.uniform(-0.1, 0.1), 0.08 + i * 0.012), (0.5, 0.36, 0.01), board(), 0, 0.001, 0.002, R.uniform(-0.4, 0.4))
    for z in range(5):       # charcoal lines, the same sentence over and over
        for i in range(7):
            box("Mark", (x1 - 0.31, cy - 2.6 + i * 0.75 + R.uniform(-0.05, 0.05), 0.95 + z * 0.17), (0.006, R.uniform(0.3, 0.6), 0.022), coal(), 0, 0, 0)
    lantern((cx + 1.2, y1 - 1.0, 0.82), 80); marker("PUZ_emir", (cx, y1 - 1.0, 0.8)); marker("VOICE_emir", (x0 + 1.1, y1 - 1.2, 1.2)); paper("EV_4", (cx - 0.35, y1 - 1.0, 0.83), 0.15); marker("KEY_alley", (cx + 0.35, y1 - 1.1, 0.84))


def tower_stair(c, r, h, deck):
    """A mud stair wound round the outside of the marqab, and a deck to stand on beside Saad."""
    x, y = c; turns = 1.45; n = 50; a0 = math.radians(200); top = h + 0.02; o = []
    for i in range(n):
        t = i / (n - 1); a = a0 + turns * 2 * math.pi * t; z = top * (i + 1) / n; ri = r + (r * 0.68 - r) * z / h - 0.15; ro = 2.9
        # The last stretch swings out past the deck: under it there is no room for a head.
        k = min(1, max(0, (z - (h - 4.2)) / 1.7)); k = k * k * (3 - 2 * k); ro += (deck + 1.45 - ro) * k; ri += (deck - 0.02 - ri) * k
        rm = (ri + ro) / 2; o.append(box("Step", (x + rm * math.cos(a), y + rm * math.sin(a), max(0, z - 0.42)), (ro - ri, max(0.62, 0.27 * rm), min(0.42, z)), MUD(), 0.3, 0.012, 0.03, a))
        if i % 5 == 2 and z > 1:
            rw = r + (r * 0.68 - r) * z / h; q = Vector((x + (rw + 0.05) * math.cos(a), y + (rw + 0.05) * math.sin(a), z - 1.15 - 0.6 * k)); e = Vector((x + (ro - 0.1) * math.cos(a), y + (ro - 0.1) * math.sin(a), z - 0.42)); o.append(cyl("Strut", q, 0.06, (e - q).length, WOOD(), 8, axis=tuple(e - q)))
    join(o, "Stair"); a1 = a0 + turns * 2 * math.pi
    # The deck: beams and mud, open where the stair arrives.
    d = [cyl("Deck", (x, y, h - 0.22), deck, 0.24, MUD(), 40, deck, 2, 0.015)] + [cyl("Beam2", (x - deck * math.cos(b), y - deck * math.sin(b), h - 0.30), 0.07, deck * 2, WOOD(), 8, axis=(math.cos(b), math.sin(b), 0)) for b in np.linspace(0, math.pi, 7, endpoint=False)]
    N = 26; gap = 0.42
    for i in range(N):
        b0, b1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N; bm_ = (b0 + b1) / 2; df = (bm_ - a1 + math.pi) % (2 * math.pi) - math.pi
        if abs(df) < gap:
            continue
        p, q = (x + (deck - 0.12) * math.cos(b0), y + (deck - 0.12) * math.sin(b0)), (x + (deck - 0.12) * math.cos(b1), y + (deck - 0.12) * math.sin(b1)); L = math.dist(p, q)
        d.append(box("Parapet", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, h), (L + 0.04, 0.22, 0.85), MUD(), 0.3, 0.015, 0.03, math.atan2(q[1] - p[1], q[0] - p[0])))
        s = W.shurfa_row((*p, 0), (*q, 0), h + 0.84, MUD(), 0.6, 0.4)
    join(d, "Deck"); f = lambda rr, a, z: (x + rr * math.cos(a), y + rr * math.sin(a), z)
    # The mud that closes the foot of the stair until he has no other names left to call.
    s = [box("Seal", f(2.35, a0 + 0.10 + k * 0.17, j * 0.42), (1.35, 0.55, 0.46), MUD(), 0.15, 0.05, 0.08, a0 + 0.10 + k * 0.17) for j in range(5) for k in range(3)] + [box("Seal", f(3.05, a0 + 0.16, 0), (0.45, 1.6, 1.9), MUD(), 0.15, 0.05, 0.08, a0 + 0.16)]
    s = join(s, "Seal"); s.name = "KEEP_OC_SEAL_tower"
    marker("DOOR_tower", f(3.6, a0, 0.05), a0 + math.pi / 2); marker("TOWER_top", f(1.0, a1, h + 0.05), a1 + math.pi / 2 + math.pi); marker("CREATURE_munadi", f(1.25, a1 + math.pi, h + 0.03), a1 + math.pi * 1.5); marker("TAPE_08", f(1.7, a1 + 1.7, h + 0.05))
    bound(*[f(deck + 0.02, a1 + b, 0)[:2] for b in np.linspace(0.45, 2 * math.pi - 0.45, 20)], h=h + 2.6, z0=h - 0.3)


def drag_marks(dune):
    """Two furrows and a broken wall: something round was dragged out towards the palms."""
    o = []
    for k in range(26):
        t = k / 25; x, y = -7.6 * t ** 1.4, 63.5 + 5.5 * t + 0.25 * math.sin(t * 9)
        for s in (-0.22, 0.22):
            o.append(box("Drag", (x, y + s, dune(x, y + s) + 0.004), (0.36, 0.09, 0.012), DARK(), 0, 0.004, 0.004, 2.5 + 0.4 * t))
    join(o, "Drag")
    for i in range(16):
        x, y = -8.3 + R.uniform(-0.7, 0.9), 66.4 + (0 if i % 2 else 5.4) + R.uniform(-0.6, 0.6); box("Rubble", (x, y, dune(x, y) - 0.05), tuple(R.uniform(0.2, 0.6, 3)), MUD(), 0.15, 0.03, 0.05, R.uniform(0, 3))
    wall((-8.7, 61), (-8.7, 66.6), 2.6, MUD(), shurfa=False, band=False); wall((-8.7, 71.4), (-8.7, 84), 2.6, MUD(), shurfa=False, band=False)


# ================================================================ 4. النخل والقليب

def frond(bm, base, d, L, droop, r, keep=1.0):
    """One palm leaf: a drooping spine with two rows of blades, seen from both sides."""
    n = 9; p = Vector(base); d = Vector(d).normalized(); side = d.cross(Vector((0, 0, 1))).normalized(); P = [p.copy()]
    for i in range(n):
        d = (d + Vector((0, 0, -droop * (0.35 + i / n)))).normalized(); p = p + d * L / n; P.append(p.copy())
    def face(*q):
        bm.faces.new([bm.verts.new(v) for v in q]); bm.faces.new([bm.verts.new(v) for v in q[::-1]])
    for i in range(n):
        w = 0.030 * (1 - i / n) + 0.006; face(P[i] - side * w, P[i] + side * w, P[i + 1] + side * w * 0.8, P[i + 1] - side * w * 0.8)
        if i < 1:
            continue
        for k in range(2):
            for s in (-1, 1):
                if r.random() > keep:
                    continue
                q = P[i].lerp(P[i + 1], k / 2); t = (P[i + 1] - P[i]).normalized(); l = L * 0.24 * math.sin(math.pi * (0.16 + 0.80 * (i + k / 2) / n)); e = q + (side * s * 0.80 + t * 0.62 + Vector((0, 0, -0.18 - r.uniform(0, 0.25)))).normalized() * l
                face(q, q + t * 0.075, e)


def palm(seed, h, dead=False):
    r = np.random.default_rng(seed); bark = _get("bark", lambda: W.wood("PalmBark", (0.045, 0.032, 0.022), (0.17, 0.125, 0.085), "x")); leaf = _get("leaf", lambda: M.flat("PalmLeaf", (0.040, 0.050, 0.026), 0.8)); dry = _get("dryleaf", lambda: M.flat("PalmDry", (0.135, 0.095, 0.050), 0.95))
    bend = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * 0.5; ctr = lambda t: Vector((bend.x * t * t, bend.y * t * t, h * t)); bm = bmesh.new(); N, K = 10, int(h / 0.21); L = []
    for j in range(K + 1):
        t = j / K; q = (0.20 - 0.05 * t + 0.10 * max(0, 1 - t * 9)) * (1.12 if j % 2 else 0.94); c = ctr(t); L.append([bm.verts.new(c + Vector((q * math.cos(a), q * math.sin(a), 0))) for a in np.linspace(0, 2 * math.pi, N, endpoint=False) + (j % 2) * 0.3])
    for a, b in zip(L, L[1:]):
        for i in range(N):
            bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    T = new("PalmTrunk", bm, bark, False); top = ctr(1); out = [T]
    live, drybm = bmesh.new(), bmesh.new()
    if not dead:
        for i in range(17):
            a = 2.4 * i + r.uniform(-0.2, 0.2); up = 1.15 - 0.075 * i; frond(live, top, (math.cos(a), math.sin(a), up), r.uniform(2.5, 3.2), 0.17 + 0.012 * i, r)
    for i in range(12 if not dead else 7):       # the skirt of dead leaves
        a = 2.4 * i + r.uniform(-0.3, 0.3); frond(drybm, top - Vector((0, 0, 0.15 + 0.05 * i)), (math.cos(a) * 0.8, math.sin(a) * 0.8, -0.25 - 0.09 * i), r.uniform(1.5, 2.2), 0.34, r, 0.6)
    if live.verts:
        out.append(new("PalmLeaf", live, leaf))
    else:
        live.free()
    out.append(new("PalmDry", drybm, dry)); return out


def garden_wall(a, b, gaps=(), h=2.3):
    return wall(a, b, h, MUD(), 0.5, shurfa=False, holes=False, band=False, doors=[(p, w, h) for p, w in gaps])


def nakhl():
    soil = _get("soil", lambda: W.mud("Soil", (0.115, 0.078, 0.050), (0.215, 0.150, 0.098), True, 1.4)); wellc = Vector((0, 34, 0))
    ditch = lambda x, y: -0.26 * math.exp(-((x - 3.2 - 0.5 * math.sin(y * 0.25)) / 0.42) ** 2) if 4 < y < 48 else 0.0
    def h(x, y):
        beds = 0.07 * math.sin(x * 2 * math.pi / 6.0) * (1 if abs(x) < 26 else 0); near = min(1, max(0, (math.dist((x, y), (0, 34)) - 3) / 3))
        return (beds * near + ditch(x, y) * near + noise.noise(Vector((x * 0.6, y * 0.6, 5))) * 0.05 + max(0, abs(x) - 26) * 0.12)
    ground("Sand", (78, 120), 0.6, h, soil, (0, 42))
    # Outer walls, and three cross walls that turn the run into a zigzag.
    E = 25.0; garden_wall((-E, -7), (-E, 95)); garden_wall((E, 95), (E, -7)); garden_wall((-E, -7), (E, -7)); garden_wall((-E, 50), (E, 50), [(E + 18, 2.4)]); garden_wall((-E, 64), (E, 64), [(E - 17, 2.4)]); garden_wall((-E, 78), (E, 78), [(E + 10, 2.4)], 3.0)
    garden_wall((2, 78), (2, 93), (), 3.0); garden_wall((18, 78), (18, 93), (), 3.0); garden_wall((2, 93), (18, 93), [(8, 2.0)], 3.0)
    W.well((0, 34, 0.02))
    # المنحاة: the sloping walk of the draught camels, a trench running away from the well.
    m = [box("Mastaba", (s * 1.7, 27.0, 0), (0.45, 9.0, 0.75), MUD(), 0.35, 0.03, 0.06) for s in (-1, 1)] + [box("Mastaba", (0, 23.0 + i * 1.6, 0), (3.0, 1.7, 0.05 + 0.10 * i), MUD(), 0.35, 0.02, 0.04) for i in range(5)]; join(m, "Mastaba")
    trough = [box("Trough", (2.35, 34, 0), (0.95, 2.6, 0.42), MUD(), 0.25, 0.02, 0.04), box("Trough", (2.35, 34, 0.425), (0.62, 2.2, 0.012), _get("blackwater", _water), 0, 0, 0)]; join(trough, "Trough")
    # عشّة: the watchman's hut of palm ribs.
    hx, hy = -15.0, 22.0; hut = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        if abs(((a - 0.2 + math.pi) % (2 * math.pi)) - math.pi) < 0.38:
            continue
        hut.append(cyl("Rib", (hx + 2.1 * math.cos(a), hy + 2.1 * math.sin(a), 0), 0.035, 2.3, WOOD(), 6, 0.03, 4, 0.02, axis=(-math.cos(a) * 0.06, -math.sin(a) * 0.06, 1)))
    for z in (0.6, 1.3, 2.0):
        for i in range(24):
            a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
            if abs(((a - 0.13 + math.pi) % (2 * math.pi)) - math.pi) < 0.42 and z < 2:
                continue
            p = Vector((hx + 2.06 * math.cos(a), hy + 2.06 * math.sin(a), z)); q = Vector((hx + 2.06 * math.cos(b), hy + 2.06 * math.sin(b), z)); hut.append(cyl("Rib", p, 0.02, (q - p).length, WOOD(), 6, axis=tuple(q - p)))
    join(hut, "Hut"); bm = bmesh.new(); rr = np.random.default_rng(4)
    for i in range(34):
        a = 2 * math.pi * i / 34 + rr.uniform(-0.1, 0.1); frond(bm, (hx + 0.2 * math.cos(a), hy + 0.2 * math.sin(a), 3.0 + rr.uniform(-0.1, 0.1)), (math.cos(a), math.sin(a), -0.18), 2.9, 0.05, rr)
    new("PalmDry", bm, _get("dryleaf", lambda: M.flat("PalmDry", (0.135, 0.095, 0.050), 0.95))); box("Mat", (hx - 0.3, hy, 0.05), (1.7, 1.0, 0.05), sadu(1), 0.2, 0.01, 0.02); box("Stool", (hx + 0.2, hy + 1.2, 0.03), (0.5, 0.4, 0.36), WOOD(), 0, 0.01, 0.02); lantern((hx + 0.2, hy + 1.2, 0.40), 34)
    # The palms: rows of them, except on the paths.
    kinds = [palm(100 + i, hh) for i, hh in enumerate((5.4, 6.3, 7.0, 4.6))] + [palm(120, 5.0, True)]; r = np.random.default_rng(12); lane = [((0, -4), (0, 31)), ((0, 38), (18, 47)), ((18, 47), (18, 54)), ((18, 54), (-17, 60)), ((-17, 60), (-17, 68)), ((-17, 68), (10, 74)), ((10, 74), (10, 91)), ((0, 18), (-14, 22))]
    def off(p):
        d = 99
        for a, b in lane:
            a, b = Vector(a), Vector(b); t = max(0, min(1, (p - a).dot(b - a) / (b - a).length_squared)); d = min(d, (p - a.lerp(b, t)).length)
        return d
    count = 0
    for gx in range(-4, 5):
        for gy in range(0, 16):
            p = Vector((gx * 5.6 + r.uniform(-0.9, 0.9), gy * 5.8 + 1 + r.uniform(-0.9, 0.9)))
            if off(p) < 1.7 or (p - Vector((0, 34))).length < 6 or (p - Vector((hx, hy))).length < 3.6 or min(abs(p.y - q) for q in (50, 64, 78)) < 1.2 or abs(p.x) > 23 or (p.y > 77 and 0 < p.x < 20):
                continue
            k = kinds[4] if r.random() < 0.16 else kinds[int(r.integers(4))]; z = h(p.x, p.y) - 0.08; T = Matrix.Translation((p.x, p.y, z)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(r.uniform(0.9, 1.12), 4); count += 1
            for o in k:
                q = C.link(bpy.data.objects.new(o.name.split(".")[0], o.data.copy())); q.data.transform(T)
    for k in kinds:
        for o in k:
            bpy.data.objects.remove(o)
    print("palms", count, flush=True)
    # A trunk that has come down across the way you came, but only once you have the drum.
    f = palm(131, 7.5); fl = join([o for o in f if o.name.startswith("PalmTrunk")] + [o for o in f if not o.name.startswith("PalmTrunk")], "Fallen"); fl.name = "KEEP_CO_FALLEN"; fl.data.transform(Matrix.Translation((-3.6, 20.6, 0.35)) @ Matrix.Rotation(math.radians(86), 4, "Y"))
    for x, y in ((16.4, 49.2), (-15.3, 63.2), (8.4, 77.2), (1.6, 31.2), (0.9, 1.5), (8.4, 92.0)):
        lantern((x, y, h(x, y) + 0.02), 42)
    z = lambda x, y: h(x, y) + 0.06
    for n, x, y, rz in (("SPAWN_player", 0, -4, math.pi), ("EXIT_hijra", 10, 92.6, math.pi), ("PUZ_well", 0, 32.75, math.pi), ("RELIC_tar", 0.75, 32.2, 0), ("CREATURE_wadha", -4.5, 13, math.pi), ("PEN", 10, 84, math.pi), ("TRIG_nakhl", 0, 3, math.pi), ("TRIG_well", 0, 26, math.pi), ("TAPE_09", hx + 0.2, hy - 0.9, 0), ("THROW_0", -18, 40, 0), ("THROW_1", 17, 28, 0), ("THROW_2", -19, 8, 0),
                        ("PATROL_n0", -12, 10, 0), ("PATROL_n1", 12, 12, 0), ("PATROL_n2", 13, 40, 0), ("PATROL_n3", -12, 42, 0), ("DIRECTOR_0", -21, 3, 0), ("DIRECTOR_1", 21, 3, 0), ("DIRECTOR_2", 21, 45, 0), ("DIRECTOR_3", -21, 45, 0), ("HIDE_0", -8.5, 26, 0), ("HIDE_1", 9.0, 20, 0)):
        marker(n, (x, y, z(x, y)), rz)
    paper("EV_5", (hx + 0.25, hy + 1.05, 0.40), 0.4); W.night(0.05, 1.3, (0.5, 0.45, -0.62))


def _water():
    g = M.G("BlackWater"); v = g.coord(); return g.out(Base_Color=(0.004, 0.005, 0.006), Roughness=0.03, Normal=g.bump(g.noise(v, 3.5, 3), 0.05, 0.01))


# ================================================================ 5. المسارب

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
    rock = _get("tunnel", lambda: W.limestone("TunnelRock", 0.5, (0.115, 0.095, 0.075), (0.30, 0.262, 0.212))); path = []; r = np.random.default_rng(8)
    for i, e in enumerate(EDGES):
        P = curve(NODES[e[0]], NODES[e[1]], i + 1); path += [(p, 1.55 + 0.45 * noise.noise(Vector((i, k * 0.33, 9))) + 0.2) for k, p in enumerate(P)]
    for k, p in NODES.items():
        path.append((Vector(p), 2.5 if k not in "S" else 3.0))
    pts = np.array([p[:] for p, _ in path]); bm = bmesh.new()
    for p, rad in path:         # the air: overlapping lumpy balls, fused, then turned inside out
        m = Matrix.Translation(p + Vector((0, 0, rad * 0.72))) @ Matrix.Diagonal((1, 1, 1.02, 1)); g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=m)
        for v in g["verts"]:
            c = p + Vector((0, 0, rad * 0.72)); v.co = c + (v.co - c) * (1 + 0.22 * noise.noise(v.co * 0.55))
    # The hole you came down through.
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=1.3, radius2=1.1, depth=12, matrix=Matrix.Translation((0, -0.6, 8)))
    cave = new("Cave", bm, rock); C.voxel(cave, 0.24); me = cave.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    fl = np.empty(len(co))
    for i in range(0, len(co), 4000):
        q = co[i:i + 4000]; d = ((q[:, None, :2] - pts[None, :, :2]) ** 2).sum(2) + ((q[:, None, 2] - pts[None, :, 2] - 1.2) ** 2) * 1.6; w = np.exp(-d / 1.1); s = w.sum(1); near = pts[d.argmin(1), 2]; fl[i:i + 4000] = np.where(s > 1e-9, (w * pts[None, :, 2]).sum(1) / np.maximum(s, 1e-12), near)
    for i, v in enumerate(co):
        p = Vector(v); z = fl[i] + 0.09 * noise.noise(Vector((p.x * 0.7, p.y * 0.7, 1))); lum = 0.30 * noise.fractal(p * 0.75, 0.9, 2, 4) + 0.16 * abs(noise.noise(p * 2.1))
        if v[2] < z + 0.12:
            v[2] = z
        else:
            v[0] += lum * 0.8; v[1] += lum * 0.8; v[2] += lum * 0.5
    me.vertices.foreach_set("co", co.ravel()); me.flip_normals(); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    print("cave faces", len(me.polygons), flush=True)
    # Pieces of about 14 m, so that sound has several walls to cross instead of one.
    cen = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("center", cen); cen = cen.reshape(-1, 3); lvl = np.clip(np.round(-(cen[:, 2] - 1.4) / 7), 0, 2); key = (np.floor((cen[:, 0] + 40) / 14) + 10 * np.floor((cen[:, 1] + 20) / 14) + 100 * lvl).astype(int)
    for k in np.unique(key):
        b2 = bmesh.new(); b2.from_mesh(me); b2.faces.ensure_lookup_table(); bmesh.ops.delete(b2, geom=[b2.faces[i] for i in np.nonzero(key != k)[0]], context="FACES"); q = new("T", b2, rock, True); q.name = f"KEEP_OC_TUNNEL_{k}"
    bpy.data.objects.remove(cave)
    # Teeth: grouped, wet, and growing out of the rock itself (each one starts where a ray upwards meets the roof).
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); b3 = bmesh.new()
    for q in [o for o in bpy.data.objects if o.name.startswith("KEEP_OC_TUNNEL_")]:
        b3.from_mesh(q.data)
    tree = BVHTree.FromBMesh(b3); st, boulders = [], []
    for i in range(95):
        p, rad = path[int(r.integers(len(path)))]; a = r.uniform(0, 6.28); c = p + Vector((math.cos(a), math.sin(a), 0)) * rad * r.uniform(0.1, 0.6)
        for j in range(int(r.integers(2, 7))):
            q = c + Vector((r.normal(0, 0.28), r.normal(0, 0.28), 1.0)); hit = tree.ray_cast(q, Vector((0, 0, 1)), 5)[0]
            if hit is None or hit.z - p.z < 1.9:
                continue
            L = min(r.uniform(0.15, 1.0) * (1.3 if j == 0 else 0.7), hit.z - p.z - 1.75)
            st.append(cyl("Stal", hit + Vector((0, 0, 0.12)), r.uniform(0.05, 0.15), max(0.15, L) + 0.12, rock, 9, 0.006, 6, 0.035, axis=(r.uniform(-0.07, 0.07), r.uniform(-0.07, 0.07), -1)))
        if r.random() < 0.8:        # fallen blocks along the walls, never in the way
            a = r.uniform(0, 6.28); hit = tree.ray_cast(p + Vector((0, 0, 0.35)), Vector((math.cos(a), math.sin(a), 0)), 6)[0]
            if hit is not None and (hit - p).length > 1.5:
                s_ = r.uniform(0.25, 0.55); boulders.append(box("Boulder", hit - Vector((math.cos(a), math.sin(a), 0)) * 0.08 + Vector((0, 0, -0.45)), (s_ * 1.3, s_, s_ * 0.9), rock, 0.12, 0.10, 0.12, r.uniform(0, 3)))
    b3.free(); join(boulders, "Boulders")
    join(st, "Stalactites")
    # The middle storey is flooded to the ankle.
    ground("Water", (46, 52), 2.0, lambda x, y: L2 + 0.17, _water(), (-9, 14))
    W.lantern((0.9, 1.4, 0.06), 60); S.light("SPOT", (0, -0.6, 11), (0, -0.6, 0), 700, (0.50, 0.64, 1.0), 0.6, 26, name="Shaft"); cyl("Rope", (0.0, -0.6, 0.1), 0.02, 12, _get("rope3", lambda: M.flat("Rope3", (0.16, 0.11, 0.06), 0.95)), 8)
    N = lambda k: NODES[k]; mk = lambda n, k, rz=0.0, dx=0, dy=0: marker(n, (N(k)[0] + dx, N(k)[1] + dy, N(k)[2] + 0.08), rz)
    mk("SPAWN_player", "S", math.pi, 0, 0.6); mk("EXIT_dahl", "f"); mk("LEVEL_2", "P"); mk("LEVEL_3", "Z")
    for f, k, ends in (("FORK_0", "A", "BD"), ("FORK_1", "C", "F"), ("FORK_2", "E", "H"), ("FORK_3", "Q", "RU"), ("FORK_4", "T", ("Wt",)), ("FORK_5", "V", "X")):
        mk(f, k)
        for i, e in enumerate(ends):
            mk(f"{f}_END_{i}", e)
    mk("TAPE_10", "Wt", 0, 0.8, 0.5); mk("PATROL_10", "D"); mk("PATROL_11", "C"); mk("PATROL_12", "E"); mk("PATROL_20", "Q"); mk("PATROL_21", "T"); mk("PATROL_22", "V"); mk("PATROL_30", "a"); mk("PATROL_31", "c"); mk("PATROL_32", "e"); mk("DIRECTOR_0", "B"); mk("DIRECTOR_1", "H"); mk("DIRECTOR_2", "R"); mk("DIRECTOR_3", "X"); mk("DIRECTOR_4", "d")
    x = N("H"); paper("EV_6", (x[0] + 0.6, x[1] + 0.4, x[2] + 0.10), 0.7); S.world((0.003, 0.004, 0.006), 1)


W.BUILD.update(nakhl=nakhl, masarib=masarib)
