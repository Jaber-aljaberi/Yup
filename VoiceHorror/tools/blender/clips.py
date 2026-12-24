"""Every movement of the characters, written as clips on their skeletons.
   python clips.py <game_Name.blend> <Name> <outdir>     re-exports a finished character with new clips, meshes untouched

Rules that keep it smooth: one key per frame, every curve has a continuous speed (also over the loop's seam), the foot
is locked to the ground from heel to toe, and nothing starts at the same time: hips, chest, shoulder, elbow, wrist and
fingers follow each other by a few hundredths of a cycle. A clip's ground speed is stride / (duty * seconds)."""
import bpy, math, os, sys
from mathutils import Vector, Matrix, Quaternion

FPS = 30
TAU = 2 * math.pi
S_ = lambda t, k=1, p=0.0: math.sin(TAU * (k * t + p))
C_ = lambda t, k=1, p=0.0: math.cos(TAU * (k * t + p))
E_ = lambda t: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(min(1.0, max(0.0, t)))       # no jump in speed or acceleration
lerp = lambda a, b, t: a + (b - a) * t


def P_(t, *ks):
    """Curve through (time, value) keys that flows through them; it only comes to rest at the first and last."""
    n = len(ks)
    if t <= ks[0][0]:
        return ks[0][1]
    for i in range(n - 1):
        (a, x), (b, y) = ks[i], ks[i + 1]
        if t <= b:
            def slope(j):
                if j == 0 or j == n - 1:
                    return 0.0
                d0 = (ks[j][1] - ks[j - 1][1]) / (ks[j][0] - ks[j - 1][0]); d1 = (ks[j + 1][1] - ks[j][1]) / (ks[j + 1][0] - ks[j][0])
                return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)          # never overshoots a key
            return herm(x, y, slope(i) * (b - a), slope(i + 1) * (b - a), (t - a) / (b - a))
    return ks[-1][1]


def herm(p0, p1, m0, m1, q):
    q2 = q * q; q3 = q2 * q
    return (2 * q3 - 3 * q2 + 1) * p0 + (q3 - 2 * q2 + q) * m0 + (-2 * q3 + 3 * q2) * p1 + (q3 - q2) * m1


def ring(t, start, freq, damp, seconds):
    """What a blow leaves behind: swings out at `start` and rings down (peak about 1)."""
    x = (t - start) * seconds
    return 0.0 if x <= 0 else math.exp(-damp * x) * math.sin(TAU * freq * x) * (1 - E_((t - 0.8) / 0.2))


class Rig:
    """The skeleton in plain matrices (armature space), so a pose costs nothing until it is keyed."""

    def __init__(self, arm):
        self.arm = arm; B = arm.data.bones; self.names = [b.name for b in B]
        self.par = {b.name: b.parent.name if b.parent else None for b in B}; self.rest = {b.name: b.matrix_local.copy() for b in B}
        self.loc = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy() for b in B}
        self.len = {b.name: b.length for b in B}; self.clear()

    def clear(self):
        self.basis = {n: Matrix.Identity(4) for n in self.names}; self._m = {}

    def m(self, b):
        r = self._m.get(b)
        if r is None:
            p = self.par[b]; r = (self.m(p) @ self.loc[b] if p else self.loc[b]) @ self.basis[b]; self._m[b] = r
        return r

    def set(self, b, M):
        p = self.par[b]; self.basis[b] = (self.m(p) @ self.loc[b] if p else self.loc[b]).inverted() @ M; self._m = {}

    def head(self, b): return self.m(b).translation.copy()
    def tail(self, b): return self.m(b) @ Vector((0, self.len[b], 0))

    def turn(self, b, R):
        M = self.m(b); h = Matrix.Translation(M.translation); self.set(b, h @ R.to_4x4() @ h.inverted() @ M)

    def r(self, b, x=0.0, y=0.0, z=0.0):
        """Degrees about the bone's head in the character's own axes. +x leans forward, +z turns to its left."""
        from mathutils import Euler
        self.turn(b, Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ").to_matrix())

    def move(self, dx=0.0, dy=0.0, dz=0.0):
        self.set("root", Matrix.Translation((dx, dy, dz)) @ self.m("root"))

    def aim(self, b, d):
        self.turn(b, (self.tail(b) - self.head(b)).rotation_difference(Vector(d)).to_matrix())

    def reach(self, s, target, pole, chain=("upperarm01", "lowerarm01")):
        a, b = (f"{c}.{s}" for c in chain); A = self.head(a); l1 = (self.head(b) - A).length; l2 = self.len[b]; L = l1 + l2
        v = Vector(target) - A; d = v.length; u = v.normalized()
        if d > 0.96 * L:                                             # a straightening limb slows down instead of snapping
            d = L * (0.96 + 0.038 * (1 - math.exp(-(d / L - 0.96) / 0.038)))
        p = Vector(pole) - u * Vector(pole).dot(u); p.normalize()
        ca = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))); el = A + u * l1 * ca + p * l1 * math.sqrt(1 - ca * ca)
        self.aim(a, el - A); self.aim(b, (A + u * d) - el)

    def curl(self, s, k, thumb=0.0):
        """Closes (+) or opens (-) the fingers from their resting curl; k is one number or index..little."""
        for i in range(1, 6):
            a = thumb if i == 1 else (k[i - 2] if isinstance(k, (list, tuple)) else k)
            if abs(a) < 1e-4:
                continue
            for j in range(1, 4):
                b = f"finger{i}-{j}.{s}"; w, i2, i5 = (self.head(n) for n in (f"wrist.{s}", f"finger2-1.{s}", f"finger5-1.{s}"))
                f = (self.tail(b) - self.head(b)).normalized(); ax = (i5 - i2).normalized()
                if i == 1:
                    ax = (ax + f.cross(ax)).normalized()
                palm = (i2 - w).cross(i5 - w).normalized() * (1 if s == "L" else -1)
                sg = 1 if (Matrix.Rotation(0.2, 3, ax) @ f).dot(palm) < f.dot(palm) else -1
                self.turn(b, Matrix.Rotation(sg * a * 1.2, 3, ax))


class Clips:
    def __init__(self, arm):
        self.arm = arm; g = self.g = Rig(arm); arm.animation_data_create(); self.speeds = {}; self.poses = {}
        for a in list(bpy.data.actions):
            bpy.data.actions.remove(a)
        self.ank = {s: g.head(f"foot.{s}") for s in "LR"}; self.wri = {s: g.head(f"wrist.{s}") for s in "LR"}
        self.wrd = {s: g.tail(f"wrist.{s}") - g.head(f"wrist.{s}") for s in "LR"}
        self.foot_v = {s: g.tail(f"foot.{s}") - g.head(f"foot.{s}") for s in "LR"}; self.toe_v = {s: g.tail(f"toe1-1.{s}") - g.head(f"toe1-1.{s}") for s in "LR"}
        self.legL = g.len["upperleg01.L"] + g.len["lowerleg01.L"]; self.hangs = [n for n in g.names if n.startswith("hang.")]
        self.shut = g.basis.copy()

    def clip(self, name, frames, fn, loop=True, speed=0.0):
        g = self.g; N = frames; seq = []
        for f in range(N + 1):
            g.clear(); fn((f % N) / N if loop else f / N); seq.append({b: M.copy() for b, M in g.basis.items()})
        if self.hangs:
            self.hang(seq, loop, speed)
        a = bpy.data.actions.new(name); a.use_fake_user = True; self.arm.animation_data.action = a; pbs = self.arm.pose.bones
        for pb in pbs:
            pb.rotation_mode = "QUATERNION"; last = None
            for f, pose in enumerate(seq):
                loc, q, _ = pose[pb.name].decompose()
                if last is not None and q.dot(last) < 0:
                    q.negate()
                last = q; pb.location = loc; pb.rotation_quaternion = q; pb.scale = (1, 1, 1)
                pb.keyframe_insert("location", frame=f); pb.keyframe_insert("rotation_quaternion", frame=f)
                if f in (0, N):
                    pb.keyframe_insert("scale", frame=f)
        self.arm.animation_data.action = None; self.poses[name] = seq; self.speeds[name] = speed
        for pb in pbs:
            pb.matrix_basis = Matrix.Identity(4)

    def hang(self, seq, loop, speed):
        """Wide sleeves hang straight down and trail behind the arm: its own movement, and the air it runs through."""
        g = self.g; N = len(seq) - 1; at = {b: [] for b in self.hangs}
        for p in seq:
            g.basis = p; g._m = {}
            for b in self.hangs:
                at[b].append(g.head(b))
        for b in self.hangs:
            P = at[b]; v = [(P[(i + 1) % N if loop else min(N, i + 1)] - P[(i - 1) % N if loop else max(0, i - 1)]) * FPS / 2 for i in range(N + 1)]
            slow = Vector((0, 0, 0)); k = 1 - math.exp(-9 / FPS)
            for lap in range(3 if loop else 1):
                out = []
                for i in range(N + 1):
                    if i < N or not loop:
                        slow = slow.lerp(v[i], k)
                    out.append(slow.copy())
            if loop:
                out[N] = out[0].copy()
            for i, p in enumerate(seq):
                g.basis = p; g._m = {}; M = g.m(b); q = g.rest[b].to_quaternion().slerp(M.to_quaternion(), 0.12)
                w = Vector((0, 0, -1)) - out[i] * 0.16 + Vector((0, 0.07 * speed, 0)); w.z = min(w.z, -0.5)
                g.set(b, Matrix.Translation(M.translation) @ (Vector((0, 0, -1)).rotation_difference(w) @ q).to_matrix().to_4x4())

    # ---------------------------------------------------------------- feet

    def foot(self, s, y, z, pitch, toe=0.0, x=0.0):
        """Ankle offset from rest, foot pitch in degrees (+ heel up), and how far the toes stay flat (1) or follow the foot (0)."""
        g = self.g; g.reach(s, self.ank[s] + Vector((x, y, z)), (0, -1, 0.05), ("upperleg01", "lowerleg01"))
        R = Matrix.Rotation(math.radians(pitch), 3, "X"); g.aim(f"foot.{s}", R @ self.foot_v[s])
        g.aim(f"toe1-1.{s}", Matrix.Rotation(math.radians(pitch * (1 - toe)), 3, "X") @ self.toe_v[s])

    def plant(self):
        for s in "LR":
            self.foot(s, 0, 0, 0, 1)

    def step(self, p, w, y0=0.0):
        """One foot over a cycle, p = 0 where the heel lands. Returns (y, z, pitch, toe)."""
        S, D, hs, to = w["stride"], w["duty"], w["heel"], w["push"]; a = self.ank["L"].z; ball = Vector((0, self.foot_v["L"].y, self.foot_v["L"].z)); heel = Vector((0, 0.05, -a))

        def ground(p):
            u = p / D; th = -hs * (1 - E_(u / 0.24)) + to * max(0.0, (u - w["rise"]) / (1 - w["rise"])) ** 1.8
            piv = heel if th < 0 else ball; q = piv - (Matrix.Rotation(math.radians(th), 3, "X") @ piv)
            return -S / 2 + S * u + q.y + w.get("back", 0.0), q.z, th
        if p < D:
            y, z, th = ground(p); return y + y0, z, th, 1.0
        e = 1e-3; q = (p - D) / (1 - D); k = (1 - D) / e; A, A0, B, B1 = ground(D), ground(D - e), ground(0.0), ground(e)
        y, z, th = (herm(A[i], B[i], (A[i] - A0[i]) * k * w.get("ease", (1, 1, 1))[i], (B1[i] - B[i]) * k * w.get("ease", (1, 1, 1))[i], q) for i in range(3))
        z += w["lift"] * (q * (1 - q)) ** 2 * 16
        return y + y0, max(z, 0.004), th, 1 - E_(q / 0.35) + E_((q - 0.8) / 0.2)

    def gait(self, t, w):
        """Pelvis over the feet. Left heel lands at t = 0, the right one half a cycle later."""
        g = self.g; D = w["duty"]; mid = D / 2; run = D < 0.5; hop = -1 if run else 1
        g.move(w["sway"] * C_(t - mid - 0.02), w.get("fwd", 0.0), -w["drop"] + hop * w["bob"] * C_(t - mid, 2))
        g.r("root", x=w.get("lean", 0) * 0.35 + w.get("nod", 1.0) * S_(t - mid, 2), y=-w["roll"] * C_(t - mid - 0.04), z=-w["yaw"] * C_(t - 0.02))

    def legs(self, t, w):
        for s, ph in (("L", 0.0), ("R", 0.5)):
            y, z, th, toe = self.step((t + ph) % 1.0, w, (self.ank["L"].y + self.ank["R"].y) / 2 - self.ank[s].y); self.foot(s, y, z + self.ank["L"].z - self.ank[s].z, th, toe, w.get("narrow", 0.0) * (-1 if s == "L" else 1))

    def fit(self, w):
        """Lowers the hips just enough that no leg is pulled straight before it pushes off."""
        g = self.g
        for i in range(60):
            worst = 0
            for f in range(24):
                g.clear(); self.gait(f / 24, w)
                for s, ph in (("L", 0.0), ("R", 0.5)):
                    if w["duty"] * 0.75 < (f / 24 + ph) % 1.0 < 0.9:
                        continue
                    y, z, th, toe = self.step((f / 24 + ph) % 1.0, w, (self.ank["L"].y + self.ank["R"].y) / 2 - self.ank[s].y); worst = max(worst, (self.ank[s] + Vector((0, y, z)) - g.head(f"upperleg01.{s}")).length / self.legL)
            if worst < w.get("reach", 0.985):
                break
            w["drop"] += 0.005
        print("  hips", round(w["drop"], 3), "reach", round(worst, 3)); return w

    def speed(self, w, frames): return w["stride"] / (w["duty"] * frames / FPS)

    def spine(self, x=0, y=0, z=0, lag=None):
        """The same bend shared over the three spine bones."""
        for b, k in (("spine05", 0.3), ("spine03", 0.35), ("spine01", 0.35)):
            self.g.r(b, x * k, y * k, z * k)


SIDES = (("L", 1), ("R", -1))


def stand_clips(arm, who):
    c = Clips(arm); g = c.g; si, mu, ja = who == "Siluwa", who == "Munadi", who == "Jarallah"; big = c.legL / 0.84

    def breathe(t, k, amp=1.0):
        """Chest first, then the shoulders, and the head gives way."""
        g.r("spine03", x=-1.1 * amp * S_(t, k)); g.r("spine01", x=-1.3 * amp * S_(t, k, -0.04)); g.r("neck01", x=1.0 * amp * S_(t, k, -0.08)); g.r("head", x=0.9 * amp * S_(t, k, -0.12))
        if not mu and not ja:
            for s, sg in SIDES:
                g.r(f"clavicle.{s}", y=-1.8 * amp * sg * S_(t, k, -0.06))

    def loose(k=1.0):
        """Lets the arms hang from the pose the cloth was fitted in. First thing in every clip, so they all share it."""
        if who == "Radeed":
            for s, sg in SIDES:
                g.r(f"upperarm01.{s}", x=5 * k, y=17 * sg * k); g.r(f"lowerarm01.{s}", x=19 * k)

    def idle(t):
        # Eight seconds: the weight goes to one leg, stays, and comes back; everything above follows late.
        w = lambda p: math.tanh(1.8 * S_(t, 1, p)) / math.tanh(1.8)
        loose(); g.move((0.026 if not ja else 0.010) * big * w(0), 0.006 * S_(t, 2, .1), -0.012 * big - 0.004 * w(0) ** 2); g.r("root", y=-2.0 * w(0), z=1.6 * w(-.02))
        g.r("spine05", y=2.6 * w(-.03), z=-1.0 * w(-.04)); g.r("spine03", y=1.6 * w(-.05)); g.r("spine01", y=-1.4 * w(-.07), z=-1.4 * w(-.06)); breathe(t, 2 if si else 3)
        g.r("neck01", y=-1.6 * w(-.09)); loll = math.exp(-((t - .60) / .055) ** 2) if not ja else 0
        g.r("head", y=2.6 * S_(t, 1, .2) + 11 * loll, z=3.0 * S_(t, 1, .5) + 1.2 * S_(t, 3) - 7 * loll, x=1.0 * S_(t, 2, .3)); g.r("jaw", x=1.2 + 1.2 * S_(t, 3 if not si else 2, -.1))
        if not ja and not mu:
            for s, sg in SIDES:
                p = 0 if sg > 0 else .35; g.r(f"upperarm01.{s}", x=2.2 * S_(t, 1, p - .10) + 0.8 * S_(t, 3, p), y=1.6 * w(-.10)); g.r(f"lowerarm01.{s}", x=-1.5 + 2.2 * S_(t, 1, p - .15)); g.r(f"wrist.{s}", x=3.0 * S_(t, 1, p - .20) + 1.0 * S_(t, 3, p - .1))
                g.curl(s, [0.10 * S_(t, 2, p - .05 * i) + 0.05 * S_(t, 3, p + .1 * i) for i in range(4)], 0.05 * S_(t, 2, p))
        if who == "Radeed":        # his right hand still keeps the beat it died with
            on = E_((t - .05) / .08) * (1 - E_((t - .42) / .10)); beat = lambda i: max(0.0, S_(t, 12, -.05 * i)) ** 2 * on; g.curl("R", [0.30 * beat(i) for i in range(4)], 0.0); g.r("wrist.R", x=-5 * beat(1))
        c.plant()
    c.clip("Idle", 240, idle)

    if ja:
        def nod(t):
            k = P_(t, (0, 0), (.22, 1), (.42, .12), (.60, .85), (1, 0)); l = P_(max(0, t - .05), (0, 0), (.22, 1), (.42, .12), (.60, .85), (.95, 0)); g.r("spine03", x=2.2 * l); g.r("spine01", x=2.0 * l); g.r("neck01", x=3.5 * k); g.r("head", x=8 * k); c.plant()
        c.clip("Nod", 60, nod, False)

        def refuse(t):
            f = lambda t: P_(t, (0, 0), (.18, 1), (.42, -1), (.64, .7), (.94, 0)); g.r("spine01", z=3 * f(max(0, t - .06))); g.r("neck01", z=7 * f(max(0, t - .02))); g.r("head", z=15 * f(t), x=4 * math.sin(math.pi * t) ** 2, y=2.5 * f(max(0, t - .05))); c.plant()
        c.clip("Refuse", 66, refuse, False); return c

    def listen(t):
        # Turns to one side, holds its breath, turns to the other; the ear arrives first, the shoulders last.
        h = lambda p: math.tanh(2.6 * S_(t, 1, p)) / math.tanh(2.6); go = abs(C_(t, 1)) ** 2
        loose(); g.move(0.014 * big * h(-.06), 0, -0.010 * big); g.r("root", z=2.5 * h(-.08)); g.r("spine05", z=2.5 * h(-.07)); g.r("spine03", z=3.5 * h(-.05), x=-2.5); g.r("spine01", z=3.5 * h(-.04), x=-1.5); g.r("neck01", z=9 * h(-.015)); g.r("head", z=13 * h(0), y=11 + 7 * h(.01) + 2.5 * go, x=-3 + 1.0 * S_(t, 3)); g.r("jaw", x=3 + 1.5 * S_(t, 2))
        if not mu:
            for s, sg in SIDES:
                g.r(f"upperarm01.{s}", x=-3 + 2.5 * h(-.10) * sg); g.r(f"lowerarm01.{s}", x=-7 + 3 * h(-.13) * sg); g.r(f"wrist.{s}", x=-6 + 3 * h(-.16) * sg); g.curl(s, [-0.12 + 0.08 * S_(t, 2, -.06 * i) for i in range(4)], -0.08)
        c.plant()
    c.clip("Listen", 150, listen)

    def arms(t, amp, bend, lag, adduct, lift=0.0, base=0.0, hand=1.0, relax=0.0):
        """Shoulder, elbow, wrist, fingers: each one a little later than the last, opposite the leg on its side."""
        for s, sg in SIDES:
            f = lambda d: sg * C_(t - lag - d); g.r(f"clavicle.{s}", z=-0.10 * amp * f(0) * 1.0, y=-sg * lift)
            g.r(f"upperarm01.{s}", x=base + amp * f(0) - 0.12 * amp * C_(t - lag, 2), y=adduct * sg, z=0); g.r(f"lowerarm01.{s}", x=relax - bend * (0.55 - 0.45 * f(.07)))
            g.r(f"wrist.{s}", x=hand * 11 * f(.15), y=hand * 4 * f(.18) * sg); g.curl(s, [0.16 * f(.18 + .025 * i) for i in range(4)], 0.08 * f(.2))

    W = {"Radeed": dict(stride=.66, duty=.63, lift=.045, heel=15, push=36, rise=.52, sway=.032, roll=4.0, yaw=6, bob=.016, drop=.0, reach=.992),
         "Siluwa": dict(stride=1.10, duty=.63, lift=.075, heel=12, push=40, rise=.50, sway=.045, roll=4.5, yaw=8, bob=.026, drop=.0, nod=1.6, reach=.992),
         "Munadi": dict(stride=.98, duty=.64, lift=.060, heel=13, push=34, rise=.54, sway=.050, roll=3.5, yaw=5, bob=.022, drop=.0, reach=.992)}[who]
    TW = {"Radeed": 36, "Siluwa": 40, "Munadi": 42}[who]; c.fit(W)

    def walk(t):
        m = W["duty"] / 2; c.gait(t, W); y = W["yaw"]; o = W["roll"]
        g.r("spine05", z=0.7 * y * C_(t - .04), y=0.75 * o * C_(t - m - .06), x=2); g.r("spine03", z=0.75 * y * C_(t - .06), y=0.6 * o * C_(t - m - .09), x=1.5 + 0.8 * S_(t - m - .05, 2)); g.r("spine01", z=0.75 * y * C_(t - .08), y=0.3 * o * C_(t - m - .12), x=0.8 * S_(t - m - .09, 2))
        # The head is carried, not fixed: it keeps to the way ahead and rocks to a slow measure of its own.
        g.r("neck01", z=-0.5 * y * C_(t - .09), x=-1.5 - 0.7 * S_(t - m - .12, 2)); g.r("head", z=-0.5 * y * C_(t - .11), y=(5.5 if not mu else 3) * C_(t - m - .17), x=-1.2 * S_(t - m - .16, 2)); g.r("jaw", x=1.5 + 1.2 * S_(t - .1, 2))
        if not mu:
            loose(); arms(t, 17 if not si else 12, 22 if not si else 12, .03, 0 if not si else 3, base=1, relax=11 if not si else 8)
        c.legs(t, W)
    c.clip("Walk", TW, walk, speed=c.speed(W, TW))

    if si:
        # Hunting, she drops to all fours: diagonal hand and foot, the chest dipping as each hand lands, the back opening and closing between them.
        R = dict(stride=1.28, duty=.46, lift=.17, heel=4, push=44, rise=.35, sway=.030, roll=5, yaw=7, bob=.035, drop=.36, fwd=.18, nod=3.0); TR = 20; H = .32; reach_y = 1.28 * H / .46       # the hands touch for less time than the feet, at the same ground speed

        def hand(p):
            if p < H:
                u = p / H; return -.50 + reach_y * u, .055 + .05 * max(0, (u - .7) / .3) ** 2
            e = 1e-3; k = (1 - H) / e; f = lambda p: (-.50 + reach_y * p / H, .055 + .05 * max(0, (p / H - .7) / .3) ** 2); A, A0, B, B1 = f(H), f(H - e), f(0), f(e); q = (p - H) / (1 - H)
            return herm(A[0], B[0], (A[0] - A0[0]) * k * .3, (B1[0] - B[0]) * k * .3, q), herm(A[1], B[1], (A[1] - A0[1]) * k, 0, q) + .24 * (q * (1 - q)) ** 2 * 16

        def run(t):
            c.gait(t, R); a = S_(t, 2, .48); g.r("root", x=31 + 3.5 * a); g.r("spine05", x=15 + 4 * S_(t, 2, .44), z=5 * C_(t - .03)); g.r("spine03", x=15 + 4 * S_(t, 2, .40), z=4 * C_(t - .06), y=-4 * C_(t - .02)); g.r("spine01", x=9 + 3 * S_(t, 2, .36), z=4 * C_(t - .09))
            g.r("neck01", x=-34 - 4 * S_(t, 2, .36), z=-4 * C_(t - .09)); g.r("head", x=-42 - 4 * S_(t, 2, .32), y=7 * C_(t - .2), z=-4 * C_(t - .12)); g.r("jaw", x=11 + 5 * S_(t, 2, -.1))
            for s, sg in SIDES:
                p = (t + (.5 if s == "L" else 0) + .06) % 1.0; y, z = hand(p); sh = g.head(f"upperarm01.{s}"); g.reach(s, Vector((sg * 0.28, sh.y + y, z)), (0.7 * sg, 0.8, 0.5))
                fl = 0 if p < H else math.sin(math.pi * (p - H) / (1 - H)) ** 2; push = E_((p / H - .6) / .4) if p < H else 1 - E_((p - H) / (1 - H) / .5)
                g.aim(f"wrist.{s}", (0.05 * sg, -1 + .45 * push + .3 * fl, -0.28 - .75 * push - .55 * fl)); g.curl(s, .10 * push + .30 * fl, .1 * fl)
            c.legs(t, R)
        c.clip("Run", TR, run, speed=c.speed(R, TR))
    else:
        R = dict(stride=.80, duty=.31, back=.09, lift=.20, heel=6, push=46, rise=.42, sway=.018, roll=4.5, yaw=9, bob=.030, drop=.03, lean=14, nod=1.5, reach=.99) if not mu else dict(stride=1.15, duty=.32, back=.12, lift=.30, heel=6, push=44, rise=.42, sway=.03, roll=4, yaw=8, bob=.05, drop=.05, lean=12, nod=1.5, reach=.99)
        TR = 22 if not mu else 26; c.fit(R)

        def run(t):
            m = R["duty"] / 2; c.gait(t, R); y = R["yaw"]; a = lambda d: S_(t - m - d, 2)
            g.r("spine05", x=5, z=0.8 * y * C_(t - .04), y=2.5 * C_(t - m - .06)); g.r("spine03", x=5 + 1.8 * a(.04), z=0.8 * y * C_(t - .06), y=1.5 * C_(t - m - .09)); g.r("spine01", x=3 + 1.6 * a(.08), z=0.6 * y * C_(t - .08)); g.r("neck01", x=-10 - 1.5 * a(.12), z=-0.5 * y * C_(t - .1)); g.r("head", x=-9 - 2 * a(.16), y=6 * C_(t - m - .2), z=-0.5 * y * C_(t - .12)); g.r("jaw", x=10 + 3 * a(.14))
            if not mu:
                # The arms are held out for you and give with every stride: shoulders first, hands last.
                for s, sg in SIDES:
                    f = lambda d: sg * C_(t - .04 - d); b = lambda d: S_(t - m - d, 2)
                    g.r(f"clavicle.{s}", z=-sg * 6 - 3 * f(0), x=-4); g.r(f"upperarm01.{s}", x=-58 + 9 * f(0) + 4 * b(.06), y=6 * sg, z=-6 * sg); g.r(f"lowerarm01.{s}", x=-12 + 8 * f(.07) + 5 * b(.13)); g.r(f"wrist.{s}", x=-16 + 9 * f(.13) + 8 * b(.20), y=5 * f(.16) * sg)
                    g.curl(s, [-0.10 + 0.14 * S_(t - m - .24 - .03 * i, 2) + .05 * i for i in range(4)], -.05 + .06 * b(.25))
            c.legs(t, R)
        c.clip("Run", TR, run, speed=c.speed(R, TR))

    def attack(t):
        # The blow lands 0.2 s in, when the player feels it; the rest is weight carried through and drawn back.
        w = lambda d=0.0: P_(t - d, (0, 0), (.09, -.55), (.21, 1.12), (.34, .92), (.62, .35), (.90, 0)); up = lambda d=0.0: P_(t - d, (0, 0), (.10, 1), (.23, .10), (.50, .05), (.8, 0)); go = lambda d=0.0: P_(t - d, (0, 0), (.08, .1), (.22, 1), (.45, .8), (.92, 0))
        loose(); g.move(0, -0.20 * big * go() + .04 * big * up(), -0.055 * big * go(.02)); g.r("root", x=7 * w(), z=6 * w()); g.r("spine05", x=5 * w(.01)); g.r("spine03", x=9 * w(.02), z=9 * w(.02)); g.r("spine01", x=8 * w(.035), z=6 * w(.03)); g.r("neck01", x=-5 * w(.05)); g.r("head", x=-11 * w(.06), y=5 * w(.08)); g.r("jaw", x=20 * go(.0))
        if not mu:
            g.r("clavicle.R", x=-8 * go(), y=9 * up()); g.r("upperarm01.R", x=-128 * up() - 62 * go(.01), z=10 * go(.02)); g.r("lowerarm01.R", x=-38 * up(.02) + 10 * go(.03)); g.r("wrist.R", x=22 * up(.03) - 24 * go(.05)); g.curl("R", [-.25 * up(.02) + .45 * go(.06 + .01 * i) for i in range(4)], .3 * go(.07))
            g.r("clavicle.L", x=-6 * go(.03)); g.r("upperarm01.L", x=-16 * up() - 66 * go(.04), z=-8 * go(.04)); g.r("lowerarm01.L", x=-22 * go(.07)); g.r("wrist.L", x=-16 * go(.10)); g.curl("L", [-.2 * up(.04) + .40 * go(.10 + .01 * i) for i in range(4)], .25 * go(.11))
        else:
            for s, sg in SIDES:
                g.r(f"upperarm01.{s}", x=-22 * go(.02) + 8 * up(), z=10 * sg * go(.03)); g.r(f"lowerarm01.{s}", x=20 * go(.04)); g.curl(s, -.3 * go(.06), 0)
        c.plant()
    c.clip("Attack", 30, attack, False)

    def stagger(t):
        # Struck in the chest: the blow runs up the spine and out through the arms, then swings to rest.
        k = lambda d=0.0: P_(t - d, (0, 0), (.13, 1), (.34, .62), (.62, .22), (.92, 0)); q = lambda d=0.0: ring(t, d, 2.4, 3.6, 1.2)
        loose(); g.move(.012 * big * q(.05), 0.15 * big * k(), -0.055 * big * k(.03)); g.r("root", x=-5 * k(), z=4 * q()); g.r("spine05", x=-7 * k(.01) + 2 * q(.05)); g.r("spine03", x=-12 * k(.03) + 3 * q(.08), z=5 * q(.03)); g.r("spine01", x=-10 * k(.05) + 4 * q(.12), z=5 * q(.06)); g.r("neck01", x=10 * k(0) - 16 * k(.08) + 5 * q(.15)); g.r("head", x=14 * k(0) - 30 * k(.09) + 7 * q(.18), y=11 * q(.1)); g.r("jaw", x=16 * k(.05))
        if not mu:
            for s, sg in SIDES:
                g.r(f"clavicle.{s}", y=-6 * k(.03) * sg); g.r(f"upperarm01.{s}", x=-24 * k(.05) + 10 * q(.10), y=-30 * k(.05) * sg + 6 * q(.14)); g.r(f"lowerarm01.{s}", x=-26 * k(.09) + 12 * q(.16)); g.r(f"wrist.{s}", x=18 * k(.08) - 22 * q(.2)); g.curl(s, [-.32 * k(.06 + .01 * i) + .2 * q(.22) for i in range(4)], -.15 * k(.07))
        c.plant()
    c.clip("Stagger", 36, stagger, False)

    def buckle(a, settle=0.0):
        hip = g.rest["upperleg01.L"].translation.z; loose(); g.move(0, -0.12 * big * a, -(hip - 0.52 * big) * a + .018 * settle * big)
        g.r("root", x=6 * a, y=-3 * a); g.r("spine05", x=8 * a + 2 * settle, y=-4 * a); g.r("spine03", x=11 * a + 3 * settle, y=-4 * a); g.r("spine01", x=8 * a + 3 * settle); g.r("neck01", x=12 * a + 5 * settle); g.r("head", x=20 * a + 6 * settle, y=-6 * a); g.r("jaw", x=12 * a)
        for s, sg in SIDES:
            g.aim(f"upperleg01.{s}", (0.12 * sg, -0.05 - 0.72 * a, -1 + 0.35 * a)); g.aim(f"lowerleg01.{s}", Vector((0, 0.1, -1)).lerp(Vector((0.05 * sg, 1, -0.12)), a)); g.aim(f"foot.{s}", c.foot_v[s].normalized().lerp(Vector((0, 0.8, -0.5)), a)); g.aim(f"toe1-1.{s}", c.toe_v[s].normalized().lerp(Vector((0, 0.9, -0.3)), a))
            if not mu:           # dead arms: they hang from the shoulders and swing in when he stops on his knees
                k = E_(a * 1.1); g.aim(f"upperarm01.{s}", (g.tail(f"upperarm01.{s}") - g.head(f"upperarm01.{s}")).normalized().lerp(Vector((0.20 * sg, -0.10 - .10 * settle, -1)), k)); g.aim(f"lowerarm01.{s}", (g.tail(f"lowerarm01.{s}") - g.head(f"lowerarm01.{s}")).normalized().lerp(Vector((0.04 * sg, -0.24 - .22 * settle, -1)), k)); g.r(f"wrist.{s}", x=10 * a + 8 * settle)

    def lay(b, d, z):
        """Points a limb along the ground so that its far end comes to rest at height z."""
        l = (g.tail(b) - g.head(b)).length; dz = max(-.95, min(.95, (z * big - g.head(b).z) / l)); h = Vector((d[0], d[1])).normalized() * math.sqrt(1 - dz * dz); g.aim(b, (h.x, h.y, dz))

    SOLID = [(b, r) for b, r in (("root", .10), ("spine05", .11), ("spine03", .12), ("spine01", .12), ("clavicle.L", .05), ("clavicle.R", .05), ("upperarm01.L", .055), ("upperarm01.R", .055), ("upperleg01.L", .085), ("upperleg01.R", .085), ("lowerleg01.L", .06), ("lowerleg01.R", .06), ("neck01", .07)) if b in g.rest]
    low = lambda: min(min(g.head(b).z - r * big for b, r in SOLID), g.head("head").z - .085 * big, g.tail("head").z - .10 * big, *(g.tail(f"lowerleg01.{s}").z - .045 * big for s in "LR"))

    def heap():
        """How he ends up: on his right shoulder and hip, knees fallen to one side, one arm out past his head."""
        loose(); R0 = Matrix.Rotation(math.radians(14), 3, "Z") @ Matrix.Rotation(math.radians(-42), 3, "Y") @ Matrix.Rotation(math.radians(84), 3, "X")
        g.turn("root", R0); own = lambda b, x=0.0, y=0.0, z=0.0: g.turn(b, R0 @ Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(y), 3, "Y") @ Matrix.Rotation(math.radians(x), 3, "X") @ R0.transposed())
        own("spine05", x=-7, z=-5); own("spine03", x=-5, z=-7); own("spine01", x=-3, z=-6); own("neck01", y=-7); own("head", x=-4, y=-13, z=-14); g.r("jaw", x=12)
        v = g.head("neck01") - g.head("root"); g.turn("root", v.rotation_difference(Vector((v.x, v.y, .075 * big))).to_matrix()); hips = g.head("root")
        g.move(-.10 * big - hips.x, -.62 * big - hips.y, 0)
        g.move(0, 0, -min(g.head("root").z - .10 * big, g.head("spine01").z - .12 * big, g.head("upperarm01.R").z - .055 * big, g.head("upperleg01.R").z - .085 * big, g.head("head").z - .085 * big, g.tail("head").z - .10 * big))
        lay("upperleg01.R", (.34, .94), .07); lay("lowerleg01.R", (-.42, .90), .05); lay("upperleg01.L", (.86, .50), .10); lay("lowerleg01.L", (-.46, .89), .06)
        for s, d in (("L", (-.25, .95, -.18)), ("R", (-.10, .97, -.12))):
            g.aim(f"foot.{s}", d); g.aim(f"toe1-1.{s}", d)
        if not mu:
            lay("upperarm01.R", (-.42, -.90), .05); lay("lowerarm01.R", (.52, -.85), .035); lay("wrist.R", (.25, -.97), .025); lay("upperarm01.L", (.80, -.60), .10); lay("lowerarm01.L", (-.15, -.99), .035); lay("wrist.L", (-.35, -.94), .025); g.curl("R", -.10, 0); g.curl("L", .10, 0)
    g.clear(); buckle(1.0); KN = {b: M.copy() for b, M in g.basis.items()}; g.clear(); heap(); HP = {b: M.copy() for b, M in g.basis.items()}; kR, hR = KN["root"].to_quaternion(), HP["root"].to_quaternion(); kL, hL = KN["root"].translation.copy(), HP["root"].translation.copy()

    def late(b):             # the trunk leads; whatever is far from it arrives after it
        return .07 if b.startswith(("lowerarm", "upperarm")) else .10 if b.startswith(("wrist", "finger", "metacarpal")) else .035 if b.startswith(("neck", "head")) else .05 if b.startswith(("lowerleg", "foot", "toe")) else 0.0

    def death(t):
        # The knees go, he stays on them for a breath, tips over his right shoulder and lies as he fell.
        fall = lambda x: x * x * (1.6 - .6 * x) if x < 1 else 1.0
        a = fall(max(0, t) / .24); settle = ring(t, .24, 2.6, 6, 2.0); b = lambda d=0.0: min(1.0, fall(max(0, (t - .37 - d) / .27))); bump = ring(t, .63, 2.6, 7, 2.0)
        buckle(min(1, a), settle); g.move(0, 0, -low() * E_((a - .4) / .6))
        if t <= .37:
            return
        now = {n: M.copy() for n, M in g.basis.items()}; u = b(); g.clear()
        for n in g.names:
            k = b(late(n)); p = now[n]; q = HP[n]; g.basis[n] = Matrix.Translation(p.translation.lerp(q.translation, k)) @ p.to_quaternion().slerp(q.to_quaternion(), k).to_matrix().to_4x4()
        g._m = {}; g.r("spine01", x=2.5 * bump); g.r("head", x=-5 * bump, z=4 * bump); g.move(0, 0, -low())             # something always carries him
        for s in () if mu else "LR":                 # hands and elbows stop at the ground
            for n, h in ((f"upperarm01.{s}", .05), (f"lowerarm01.{s}", .035), (f"wrist.{s}", .02)):
                if g.tail(n).z < h * big:
                    d = g.tail(n) - g.head(n); lay(n, (d.x + 1e-4, d.y), h)
    c.clip("Death", 60, death, False)

    def wail(t):
        sh = lambda d=0.0: S_(t, 11, d) * (.6 + .4 * S_(t, 2)); br = lambda d=0.0: .5 + .5 * S_(t, 1, d)
        loose(); g.move(0, .015 * big * br(), -.012 * big); g.r("root", x=-2 - 1.5 * br()); g.r("spine05", x=-3 - 2 * br(-.02)); g.r("spine03", x=-6 - 4 * br(-.04) + .5 * sh(), z=2 * S_(t)); g.r("spine01", x=-6 - 4 * br(-.07) + .7 * sh(.1), z=4 * S_(t, 1, -.04)); g.r("neck01", x=-7 - 3 * br(-.09), z=6 * S_(t, 1, -.07)); g.r("head", x=-12 - 6 * br(-.12) + 1.1 * sh(.2), z=11 * S_(t, 1, -.10), y=4 * S_(t, 2, -.1)); g.r("jaw", x=13 + 7 * br(-.03) + 1.0 * sh(.3))
        if not mu:
            for s, sg in SIDES:
                g.r(f"clavicle.{s}", y=-5 * br(-.05) * sg); g.r(f"upperarm01.{s}", x=8 + 5 * br(-.08), y=-(9 + 9 * br(-.08)) * sg); g.r(f"lowerarm01.{s}", x=6 * br(-.12) + .8 * sh(.2)); g.r(f"wrist.{s}", x=-12 - 8 * br(-.16) + 1.5 * sh(.4)); g.curl(s, [-.18 - .14 * br(-.18 - .02 * i) for i in range(4)], -.2)
        c.plant()
    c.clip("Wail", 90, wail)
    return c


def rise_clip(c, src):
    """From the kneeling model's exact pose, as he has just heard you, to his feet: the two models swap without a jump."""
    with bpy.data.libraries.load(src) as (have, get):
        get.armatures = [n for n in have.armatures][:1]
    d = get.armatures[0]; g = c.g; K = {b.name: b.matrix_local.copy() for b in d.bones}; g.clear()
    for b in g.names:
        if b in K:
            g.set(b, K[b])
    for b, x, y in (("spine05", -3, 0), ("spine03", -9, 0), ("spine01", -8, 0), ("neck01", -10, 0), ("head", -14, 9)):      # the end of stop() in kneel_clips
        g.r(b, x=x, y=y)
    A = {b: M.copy() for b, M in g.basis.items()}; hipA = g.m("root").copy(); ankA = {s: g.head(f"foot.{s}") for s in "LR"}; footA = {s: g.tail(f"foot.{s}") - g.head(f"foot.{s}") for s in "LR"}; g.clear()
    for s, sg in SIDES:                                            # the end is the arms' rest in stand_clips.loose()
        g.r(f"upperarm01.{s}", x=5, y=17 * sg); g.r(f"lowerarm01.{s}", x=19)
    B = {b: M.copy() for b, M in g.basis.items()}; hipB = g.m("root").copy()
    legs = ("upperleg", "lowerleg", "foot", "toe"); when = {"spine05": (.30, .92), "spine03": (.34, .95), "spine01": (.38, .97), "neck01": (.30, .98), "head": (.25, 1.0), "clavicle": (.30, .90), "upperarm01": (.34, .92), "lowerarm01": (.40, .96), "wrist": (.44, 1.0), "finger": (.36, .95)}
    ang = {s: math.degrees(math.atan2(footA[s].y, -footA[s].z) - math.atan2(c.foot_v[s].y, -c.foot_v[s].z)) for s in "LR"}

    def rise(t):
        up = P_(t, (0, 0), (.16, .02), (.40, .30), (.66, .80), (.90, 1.012), (1, 1)); lean = math.sin(math.pi * E_((t - .04) / .92)) ** 2
        g.set("root", Matrix.Translation(hipA.translation.lerp(hipB.translation, up) + Vector((0, -.13 * lean, 0))) @ hipA.to_quaternion().slerp(hipB.to_quaternion(), E_((t - .2) / .7)).to_matrix().to_4x4()); g.r("root", x=26 * lean)
        for b in g.names:
            if b == "root" or b.startswith(legs):
                continue
            a, e = next((v for k, v in when.items() if b.startswith(k)), (.3, .95)); k = E_((t - a) / (e - a)); g.basis[b] = Matrix.LocRotScale(A[b].translation.lerp(B[b].translation, k), A[b].to_quaternion().slerp(B[b].to_quaternion(), k), None)
        g._m = {}; g.r("spine03", x=10 * lean); g.r("spine01", x=6 * lean); g.r("neck01", x=-12 * lean); g.r("head", x=-16 * lean, y=5 * lean)
        for s, sg in SIDES:
            d = .05 if s == "R" else 0; th = ang[s] * (1 - E_((t - .03 - d) / .36)) * .55 + ang[s] * .45 * (1 - E_((t - .20 - d) / .58)); f = Matrix.Rotation(math.radians(th), 3, "X") @ c.foot_v[s]; k = E_((t - d) / .55)
            p = ankA[s].lerp(c.ank[s], k); p.z = (c.ank[s].z + c.foot_v[s].z - f.z) + (ankA[s].z - (c.ank[s].z + c.foot_v[s].z - footA[s].z)) * (1 - k) + .02 * math.sin(math.pi * k)
            g.reach(s, p, Vector((.16 * sg, -1, -.12)).lerp(Vector((0, -1, .05)), E_(t / .8)), ("upperleg01", "lowerleg01")); g.aim(f"foot.{s}", footA[s].lerp(f, E_(t / .12))); g.aim(f"toe1-1.{s}", Matrix.Rotation(math.radians(max(0, th - 75)), 3, "X") @ c.toe_v[s])
    c.clip("Rise", 38, rise, False)


def kneel_clips(arm):
    """The row of the samri. The lengths are the beat of its sounds (SamriChorus): do not change them."""
    c = Clips(arm); g = c.g; sp = g.rest["spine01"].translation.copy()

    def rest_hands(slide=0.0):
        for s, sg in SIDES:
            g.reach(s, c.wri[s] + Vector((0, -slide * (1 if s == "L" else -1), 0)), (0.9 * sg, 0.45, -0.1)); g.aim(f"wrist.{s}", c.wrd[s])

    def sway(t):
        # The wave starts in the hips and leaves through the head.
        g.r("spine05", y=6.5 * S_(t), x=1.2 * S_(t, 2)); g.r("spine03", y=4.2 * S_(t, 1, -.035), z=1.5 * S_(t, 1, -.05)); g.r("spine01", y=2.4 * S_(t, 1, -.07), x=1.0 * S_(t, 2, -.08)); g.r("neck01", y=-3.2 * S_(t, 1, -.10), x=.8 * S_(t, 2, -.12)); g.r("head", y=-2.6 * S_(t, 1, -.16) + 2.0 * S_(t, 1, -.25), x=2.0 * S_(t, 2, -.17), z=2.0 * S_(t, 1, -.2)); g.r("jaw", x=1.5 + 1.2 * S_(t, 2, -.1)); rest_hands(.008 * S_(t, 1, -.1))
        for s, sg in SIDES:
            g.curl(s, [.05 * S_(t, 2, -.05 * i) for i in range(4)], 0)
    c.clip("Idle", 96, sway)

    def stop(t):
        k = lambda d=0.0: P_(t - d, (0, 0), (.09, .0), (.17, 1.06), (.26, .98), (1, 1)); g.r("spine05", x=-3 * k(-.01)); g.r("spine03", x=-9 * k()); g.r("spine01", x=-8 * k(.012)); g.r("neck01", x=-10 * k(.022)); g.r("head", x=-14 * k(.032), y=9 * k(.05)); g.r("jaw", x=P_(t, (0, 0), (.42, 0), (.8, 18), (1, 16))); rest_hands()
        for s in "LR":
            g.curl(s, [-.14 * k(.04 + .008 * i) for i in range(4)], -.1 * k(.05))
    c.clip("Listen", 60, stop, False)

    def clap(t):
        # The palms meet half-way: thrown together, a small rebound, and drawn apart slowly.
        o = lambda d=0.0: P_((t - d) % 1.0, (0, .10), (.0001, .10), (.10, .42), (.24, .95), (.31, 1), (.40, .72), (.5, 0), (.56, .10), (.68, .06), (.84, .03), (1, .10))
        def o(d=0.0):
            u = (t - d - .5) % 1.0          # time since the palms met
            return P_(u, (0, 0), (.055, .13), (.13, .10), (.30, .22), (.62, .92), (.76, 1.0), (.89, .72), (1.0, .0)) if u < .89 else .72 * (1 - ((u - .89) / .11) ** 1.6)
        g.r("spine05", x=3 + 2.5 * o(.03)); g.r("spine03", x=1.5 * o(.05)); g.r("neck01", x=-3 + 2 * o(.06)); g.r("head", x=-9 + 4 * o(.09), y=6 - 2 * o(.1))
        for s, sg in SIDES:
            g.r(f"clavicle.{s}", z=2.5 * sg * o(.02)); g.reach(s, Vector((sg * (0.055 + 0.19 * o()), sp.y - 0.30 + .03 * o(), sp.z - 0.04 + .035 * o(.03) * (1 if s == "R" else -.4))), (0.9 * sg, 0.3, -0.5)); g.aim(f"wrist.{s}", (-0.15 * sg + .45 * sg * o(.03), -0.9, 0.35 + .1 * o(.05))); g.curl(s, [-.17 - .06 * o(.05 + .01 * i) for i in range(4)], 0)
    c.clip("Clap", 24, clap)

    def hit(t):
        k = lambda d=0.0: P_(t - d, (0, 0), (.12, 1), (.36, .55), (.65, .15), (.92, 0)); q = lambda d=0.0: ring(t, d, 2.6, 4, 1.2)
        g.r("spine05", x=-8 * k()); g.r("spine03", x=-14 * k(.02) + 3 * q(.1), z=6 * q()); g.r("spine01", x=-6 * k(.04), z=4 * q(.05)); g.r("neck01", x=8 * k() - 12 * k(.07)); g.r("head", x=10 * k() - 30 * k(.08) + 6 * q(.16), y=9 * q(.1)); g.r("jaw", x=13 * k(.04)); rest_hands()
    c.clip("Stagger", 36, hit, False)

    def death(t):
        k = lambda d=0.0: (lambda x: x * x * (1 if x < 1 else 0) + (1 if x >= 1 else 0))(max(0, (t - d) / .52)); q = ring(t, .54, 2.8, 6, 1.6)
        g.r("spine05", x=34 * k() - 2 * q, y=26 * k()); g.r("spine03", x=24 * k(.03) - 3 * q, y=16 * k(.03)); g.r("spine01", x=16 * k(.06)); g.r("neck01", x=14 * k(.09) - 4 * q); g.r("head", x=22 * k(.12) - 6 * q, y=24 * k(.12))
        for s in "LR":
            g.r(f"upperarm01.{s}", x=-30 * k(.06)); g.r(f"lowerarm01.{s}", x=-8 * k(.10)); g.curl(s, -.12 * k(.14), 0)
    c.clip("Death", 48, death, False)
    return c


CLOTH = {"Thobe": 10, "Dress": 14, "Farwa": 8, "Abaya": 60, "Bisht": 14, "Shemagh": 12}


def soften(names=CLOTH):
    """Blends the skin weights of the clothes into their neighbours. Two threads side by side that follow different bones
    (a thigh and a sleeve) tear a spike out of the cloth as soon as the limbs move apart."""
    import numpy as np
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.split("_")[-1] in names]:
        me = o.data; n = len(me.vertices); G = len(o.vertex_groups); W = np.zeros((n, G)); co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        for v in me.vertices:
            for g in v.groups:
                W[v.index, g.group] = g.weight
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
        _, at = np.unique(np.round(co.reshape(-1, 3) * 2000).astype(int), axis=0, return_inverse=True); at = at.ravel(); m = at.max() + 1   # both sides of the cloth, and seams, move as one
        cnt = np.bincount(at, minlength=m)[:, None]; A = np.zeros((m, G)); np.add.at(A, at, W); A /= cnt
        e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = np.unique(np.sort(at[e.reshape(-1, 2)], axis=1), axis=0); e = e[e[:, 0] != e[:, 1]]; deg = np.bincount(e.ravel(), minlength=m)[:, None]
        for _ in range(names[o.name.split("_")[-1]]):
            N = np.zeros_like(A); np.add.at(N, e[:, 0], A[e[:, 1]]); np.add.at(N, e[:, 1], A[e[:, 0]]); A = np.where(deg > 0, 0.5 * A + 0.5 * N / np.maximum(deg, 1), A)
        k = np.sort(A, axis=1)[:, -4][:, None]; A = np.where(A >= k, A, 0); A /= A.sum(1, keepdims=True); W = A[at]      # Unity keeps four bones a vertex
        W = ride(np.stack([co.reshape(-1, 3)[:, 0], co.reshape(-1, 3)[:, 1], co.reshape(-1, 3)[:, 2]], 1), at, e, W)
        for g in o.vertex_groups:
            g.remove(range(n)); c = W[:, g.index]
            for i in np.nonzero(c > 1e-3)[0]:
                g.add([int(i)], float(c[i]), "REPLACE")


def ride(co, at, e, W, small=40):
    """Loose bits (the fringe of a shemagh) move exactly like the cloth they hang from."""
    import numpy as np
    from mathutils.kdtree import KDTree
    lab = np.arange(at.max() + 1)
    while len(e):
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all():
            break
        lab = new
    c = lab[at]; size = np.bincount(c, minlength=len(lab)); loose = size[c] <= small
    if not loose.any() or loose.all():
        return W
    big = np.nonzero(~loose)[0]; t = KDTree(len(big))
    for k, i in enumerate(big):
        t.insert(co[i], k)
    t.balance(); W = W.copy()
    for l in np.unique(c[loose]):
        idx = np.nonzero(c == l)[0]; d = [(t.find(co[i]), i) for i in idx]; W[idx] = W[big[min(d, key=lambda q: q[0][2])[0][1]]]
    return W


def make(arm, name):
    c = kneel_clips(arm) if "Kneel" in name else stand_clips(arm, name); sat = os.path.join(os.path.dirname(bpy.data.filepath), f"game_{name}Kneel.blend")
    if os.path.exists(sat):
        rise_clip(c, sat)
    print("clips", name, {n: f"{v:.2f} m/s" for n, v in c.speeds.items() if v}, flush=True); return c


def export(path):
    import bmesh
    for o in bpy.data.objects:
        if o.type == "MESH":          # Unity drops a four-sided face that a decimation has folded over itself
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(o.data); bm.free()
        for m in o.modifiers:
            m.show_viewport = True
    bpy.context.scene.render.fps = FPS; bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.export_scene.fbx(filepath=path, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True,
                             bake_anim_simplify_factor=0.0, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", path_mode="STRIP", mesh_smooth_type="FACE", use_armature_deform_only=False)


if __name__ == "__main__":
    src, name, out = sys.argv[1:4]
    bpy.ops.wm.open_mainfile(filepath=src); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    arm.name = name; soften(); make(arm, name); export(os.path.join(out, name + ".fbx")); print("ok", name, os.path.getsize(os.path.join(out, name + ".fbx")) // 1024, "KB")
