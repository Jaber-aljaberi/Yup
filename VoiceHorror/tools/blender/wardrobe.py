"""Head cloths cut like the real ones: a square shemagh folded to a triangle, worn over a cap, gathered under the agal."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
import garments as C


def head_frame(arm, body, group_weights=C.group_weights):
    """The posed head seen from its own axes: crown, agal ring, and the matrix back to the world."""
    dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); pb = arm.pose.bones["head"]
    R = arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted(); inv = R.inverted()
    w = group_weights(body, ["head"]) > 0.8; co = np.array([(inv @ (e.matrix_world @ v.co))[:] for v in e.data.vertices])[w]
    top = co[:, 2].max(); band = co[(co[:, 2] < top - 0.045) & (co[:, 2] > top - 0.085)]
    lo, hi = band.min(0), band.max(0)
    return {"M": R, "top": top, "c": ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2), "r": ((hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2)}


class Cap:
    """The skull under a taqiyah, as a dome that ends at the agal line."""

    def __init__(self, f, puff=0.010, line=0.062, tilt=0.16):
        self.cx, self.cy = f["c"]; self.rx, self.ry = f["r"][0] + puff, f["r"][1] + puff; self.top = f["top"] + puff + 0.004; self.z = f["top"] - line; self.tilt = tilt; self.M = f["M"]

    def ring(self, a, out=0.0, up=0.0):
        x, y = math.cos(a) * (self.rx + out), math.sin(a) * (self.ry + out)
        return Vector((self.cx + x, self.cy + y, self.z - self.tilt * y + up))

    def meridian(self, a, n=24):
        """Points from the crown to the agal line, and their running length."""
        A = self.ring(a); P = []
        for i in range(n + 1):
            t = i / n * math.pi / 2; r = math.sin(t) ** 0.88
            P.append(Vector((self.cx + (A.x - self.cx) * r, self.cy + (A.y - self.cy) * r, A.z + (self.top - A.z) * math.cos(t) ** 0.92)))
        L = np.concatenate([[0], np.cumsum([(q - p).length for p, q in zip(P, P[1:])])]); return P, L


def lay(cap, flat, folds, flare, to_front, seed, wave=0.016, flare_back=None):
    """Where each point of a flat cloth (metres from the crown) starts: smooth over the cap, then a pleated cone that is about to fall."""
    ph = np.random.default_rng(seed).uniform(0, 6.28, 3); mer = [cap.meridian(2 * math.pi * k / 72) for k in range(72)]; R3 = cap.M.to_3x3(); fb = flare if flare_back is None else flare_back; out, pin = [], []
    for X, Y in flat:
        rho, phi = math.hypot(X, Y), math.atan2(Y, X); k = (phi % (2 * math.pi)) / (2 * math.pi) * 72; k0 = int(k) % 72; f = k - int(k)
        def at(kk):
            P, L = mer[kk]
            if rho >= L[-1]:
                return P[-1], rho - L[-1]
            m = np.searchsorted(L, rho, side="right") - 1; return P[m].lerp(P[m + 1], (rho - L[m]) / (L[m + 1] - L[m])), 0
        (p0, d0), (p1, d1) = at(k0), at((k0 + 1) % 72); p = p0.lerp(p1, f); d = d0 * (1 - f) + d1 * f; p = cap.M @ p
        if d > 0:
            b = (phi - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi          # 0 behind, +-180 over the brow
            u = min(1, d / 0.28); u = u * u * (3 - 2 * u); b2 = math.copysign(max(abs(b), min(math.radians(153), abs(b) * (1 + to_front * u))), b); a = b2 + math.pi / 2
            al = math.radians(flare + (fb - flare) * (max(0, math.cos(b)) ** 0.7)); q = R3 @ Vector((math.cos(a), math.sin(a), 0)); q.z = 0; q.normalize()
            w = math.sin(folds * phi + ph[0] + 0.8 * math.sin(3 * phi + ph[1])) * 0.5 + 0.35 * math.sin(folds * 0.55 * phi + ph[2])
            p = p + q * (d * math.sin(al)) - Vector((0, 0, d * math.cos(al))) + q * w * wave * min(1, d / 0.10)
        out.append(p); pin.append(d < 0.004)
    return out, pin


def armless(ob, arm, reach=0.045):
    """A still copy of a collider without its arms, so the head cloth hangs down the chest and back instead of tenting over the elbows."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg); me.transform(ob.matrix_world); o = C.link(bpy.data.objects.new("Stand", me)); bm = bmesh.new(); bm.from_mesh(me); dead = set()
    for s in "LR":
        pb = arm.pose.bones[f"upperarm01.{s}"]; a = arm.matrix_world @ pb.head; sg = 1 if a.x > 0 else -1; chain = [arm.matrix_world @ arm.pose.bones[f"{b}.{s}"].head for b in ("upperarm01", "lowerarm01", "wrist")]
        for v in bm.verts:
            if (v.co.x - a.x) * sg > reach or any((v.co - (p + (q - p) * min(1, max(0, (v.co - p).dot(q - p) / (q - p).length_squared)))).length < 0.13 and (v.co - a).length > 0.17 for p, q in zip(chain, chain[1:])):
                dead.add(v)
    bmesh.ops.delete(bm, geom=list(dead), context="VERTS"); bm.to_mesh(me); bm.free(); return o


def face_guard(cap, w=0.074):
    """An unseen block in front of the face: the two falls of the cloth hang beside it, as when a man has just set them with his hands."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=1); o = bpy.context.object; o.name = "Guard"; o.hide_render = True
    o.data.transform(cap.M @ Matrix.Translation((cap.cx, cap.cy - cap.ry * 0.95, cap.top - 0.185)) @ Matrix.Diagonal((w, 0.11, 0.098, 1))); return o


def ease(o, flat, pin, it=400):
    """Takes the stretch out of the starting pose (never the slack), otherwise the solver fires the cloth off like a spring."""
    me = o.data; co = np.array([v.co[:] for v in me.vertices]); f2 = np.array([(x, y) for x, y in flat]); E = {tuple(sorted(x.vertices[:])) for x in me.edges}
    for p in me.polygons:
        v = p.vertices
        if len(v) == 4:
            E |= {tuple(sorted((v[0], v[2]))), tuple(sorted((v[1], v[3])))}
    e = np.array(list(E)); L = np.linalg.norm(f2[e[:, 0]] - f2[e[:, 1]], axis=1); w = np.where(pin, 0.0, 1.0); deg = np.maximum(np.bincount(e.ravel(), minlength=len(co)), 1)[:, None]
    # reach first: nothing can be further from the crown than its own length of cloth
    for k in range(it):
        d = co[e[:, 1]] - co[e[:, 0]]; l = np.linalg.norm(d, axis=1) + 1e-9; s = np.maximum(0, l - L) / l; W = w[e[:, 0]] + w[e[:, 1]]; W[W == 0] = 1; m = d * (s / W)[:, None]
        S = np.zeros_like(co); np.add.at(S, e[:, 0], m); np.add.at(S, e[:, 1], -m); co += S * w[:, None] / deg * 2.6
    me.vertices.foreach_set("co", co.ravel()); me.update(); return float((l / L).max())


def settle(o, flat, pin, colliders, frames, mass, bend, start, thick=0.005, tension=25, quality=8, self_col=True, air=1.5):
    """Cloth solver with the flat cut as rest shape, so the cloth keeps its real size and the excess has to fold."""
    sc = bpy.context.scene; print("stretch left", round(ease(o, flat, pin), 2), flush=True)
    o.shape_key_add(name="Basis"); rk = o.shape_key_add(name="Rest"); rk.data.foreach_set("co", np.array([(x, y, 0) for x, y in flat], float).ravel()); rk.value = 0
    g = o.vertex_groups.new(name="pin"); g.add([i for i, w in enumerate(pin) if w], 1, "REPLACE")
    only = bpy.data.collections.new("Colliders")
    for c in colliders:
        only.objects.link(c)
        if not any(m.type == "COLLISION" for m in c.modifiers):
            C.collider(c, thick, 8)
    m = o.modifiers.new("Cloth", "CLOTH"); s, cs = m.settings, m.collision_settings
    s.quality = quality; s.mass = mass; s.tension_stiffness = tension; s.compression_stiffness = tension * 0.2; s.shear_stiffness = tension / 3; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = s.shear_damping = 5; s.bending_damping = 0.8; s.air_damping = air
    s.vertex_group_mass = "pin"; s.pin_stiffness = 1; s.rest_shape_key = rk
    cs.collection = only; cs.collision_quality = 4; cs.distance_min = thick; cs.use_self_collision = self_col; cs.self_distance_min = 0.004; cs.self_friction = 3
    m.point_cache.frame_start = start; m.point_cache.frame_end = start + frames; sc.gravity = (0, 0, -9.81); sc.frame_start, sc.frame_end = start, start + frames
    for f in range(start, start + frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); co = np.array([v.co[:] for v in o.evaluated_get(dg).data.vertices]); o.modifiers.clear(); o.shape_key_clear()
    o.data.vertices.foreach_set("co", co.ravel()); o.data.update(); o.vertex_groups.clear(); bpy.data.collections.remove(only)


def head_cloth(arm, body, colliders, side=1.30, res=0.016, over=0.048, frames=75, folds=17, seed=1, slip=0.0, name="Shemagh", pinch=0.017, bend=0.35, mass=0.22, tassel=0.024, start=200, agal=True, flare=48, line=0.062, to_front=0.16, guard=True):
    """Square of `side` metres. a, b run along its two edges; the fold a+b=1 lies over the brow, the corner a=b=1 hangs down the back."""
    bpy.context.scene.frame_set(start); bpy.context.view_layer.update()
    cap = Cap(head_frame(arm, body), line=line); n = int(round(side / res)); s2 = side / math.sqrt(2); yc = cap.meridian(-math.pi / 2)[1][-1] + over       # crown centre, measured from the fold
    K = [(i, j) for i in range(n + 1) for j in range(n - i, n + 1)]; flat = [((i - j) / n * s2 + slip, ((i + j) / n - 1) * s2 - yc) for i, j in K]; P, pin = lay(cap, flat, folds, flare, to_front, seed)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = {k: bm.verts.new(p) for k, p in zip(K, P)}; ij = dict(enumerate(K))
    for (i, j) in K:
        q = [V.get(t) for t in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        if all(q):
            bm.faces.new(q)
        if i + j == n and i < n and j > 0:
            bm.faces.new((V[i, j], V[i + 1, j - 1], V[i + 1, j]))
    bm.verts.index_update()
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            i, j = ij[l.vert.index]; l[uvl].uv = (i / n, j / n)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = C.link(bpy.data.objects.new(name, me))
    stand = [armless(c, arm) for c in colliders] + ([face_guard(cap)] if guard else []); settle(o, flat, pin, stand, frames, mass, bend, start, air=1.0)
    for c in stand:
        bpy.data.objects.remove(c)
    finish(o, ij, n, cap, s2, yc, pinch, tassel, seed, slip)
    return o, twist_agal(cap) if agal else None


def cloak(arm, body, colliders, radius=1.62, res=0.026, over=0.03, frames=90, folds=15, seed=4, name="Abaya", bend=0.12, mass=0.25, start=200, flare=38, flare_back=88, line=0.07, to_front=0.32, torn=0.16, thick=0.007, crown=None):
    """A half circle worn from the crown of the head (or from `crown`, a Cap-like support such as the shoulders): the straight edge frames the face, the round one is the hem."""
    from mathutils import noise
    bpy.context.scene.frame_set(start); bpy.context.view_layer.update()
    cap = crown or Cap(head_frame(arm, body), line=line, puff=0.012); yc = cap.meridian(-math.pi / 2)[1][-1] + over; m = int(radius / res) + 1; pt = {}
    def hem(a):         # worn and torn: long bites between longer tongues; cut longer behind, for a bent back
        return radius * (1 + 0.17 * max(0, math.sin(a)) ** 3) - torn * max(0, noise.fractal(Vector((math.cos(a) * 2.3, math.sin(a) * 2.3, seed)), 0.7, 2.1, 5) * 0.9 + 0.35)
    for i in range(-m, m + 1):
        for j in range(0, 2 * m + 1):
            x, y = i * res, j * res - yc; r = math.hypot(x, y); R = hem(math.atan2(y, x))
            if r <= R + res * 0.72:
                if r > R - res * 0.28:          # the rim lands exactly on the hem line
                    x, y = x * R / r, (y * R / r if j else y)
                pt[i, j] = (x, y)
    K = list(pt); flat = [pt[k] for k in K]; P, pin = lay(cap, flat, folds, flare, to_front, seed, 0.02, flare_back)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = {k: bm.verts.new(p) for k, p in zip(K, P)}
    for (i, j) in K:
        q = [V.get(t) for t in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; q = [v for v in q if v]
        if len(q) >= 3:
            bm.faces.new(q)
    bm.verts.index_update()
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            x, y = flat[l.vert.index]; l[uvl].uv = (x / (2 * radius) + 0.5, (y + yc) / (2 * radius))
    lone = [i for i, v in enumerate(bm.verts) if not v.link_faces]; keep = [i for i in range(len(flat)) if i not in set(lone)]; bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = C.link(bpy.data.objects.new(name, me)); flat = [flat[i] for i in keep]; pin = [pin[i] for i in keep]
    settle(o, flat, pin, colliders, frames, mass, bend, start, thick=thick, tension=20, quality=7)
    relax(o, 2, [not p for p in pin]); return o


def iron(o, arm, body_it, arm_it):
    """Takes the crumbs out of a simulated garment, more so on the sleeves where the bent arm packs the cloth."""
    relax(o, body_it); B = lambda n: np.array((arm.matrix_world @ arm.pose.bones[n].head)[:]); co = np.array([v.co[:] for v in o.data.vertices]); near = np.full(len(co), 9.0)
    for s in "LR":
        c = [B(f"{b}.{s}") for b in ("upperarm01", "lowerarm01", "wrist")]
        for a, b in zip(c, c[1:]):
            d = b - a; t = np.clip((co - a) @ d / (d @ d), 0, 1); near = np.minimum(near, np.linalg.norm(co - a - t[:, None] * d, axis=1))
    for k in range(4):          # the effect fades out around the arm instead of stopping at a line
        relax(o, (arm_it + 3) // 4, near < 0.17 - 0.025 * k)


def clear_of(outer, inner, gap=0.008, it=3):
    """Lifts an outer garment off the one below wherever they cross."""
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons([v.co for v in inner.data.vertices], [p.vertices[:] for p in inner.data.polygons])
    for k in range(it):
        if k:
            relax(outer, 1, k=0.3)
        for v in outer.data.vertices:
            co, no, _, dist = b.find_nearest(v.co, 0.08)
            if co is not None and (v.co - co).dot(no) < gap:
                v.co += no * (gap - (v.co - co).dot(no))
        outer.data.update()


def relax(o, it=2, free=None, k=0.45):
    me = o.data; co = np.array([v.co[:] for v in me.vertices]); e = np.array([x.vertices[:] for x in me.edges]); deg = np.maximum(np.bincount(e.ravel(), minlength=len(co)), 1)[:, None]
    f = np.ones((len(co), 1), bool) if free is None else np.array(free)[:, None]
    for _ in range(it):
        S = np.zeros_like(co); np.add.at(S, e[:, 0], co[e[:, 1]]); np.add.at(S, e[:, 1], co[e[:, 0]]); co = np.where(f, co * (1 - k) + k * S / deg, co)
    me.vertices.foreach_set("co", co.ravel()); me.update()


def finish(o, ij, n, cap, s2, yc, pinch, tassel, seed, slip):
    """Crease over the brow (the marzam), a light smoothing, and the knotted fringe along the two free edges."""
    me = o.data; co = np.array([v.co[:] for v in me.vertices]); e = np.array([x.vertices[:] for x in me.edges]); N = len(co); r = np.random.default_rng(seed)
    A = np.array([ij[i] for i in range(N)]) / n; x = (A[:, 0] - A[:, 1]) * s2 + slip; y = (A.sum(1) - 1) * s2
    deg = np.bincount(e.ravel(), minlength=N)[:, None]; free = (np.hypot(x, y - yc) > yc * 0.75)[:, None]
    for _ in range(2):
        S = np.zeros_like(co); np.add.at(S, e[:, 0], co[e[:, 1]]); np.add.at(S, e[:, 1], co[e[:, 0]]); co = np.where(free, co * 0.55 + 0.45 * S / deg, co)
    if pinch:
        fwd = np.array((cap.M.to_3x3() @ Vector((0, -1, 0.35)))[:]); k = np.exp(-(x / 0.013) ** 2) * np.clip(1 - y / 0.075, 0, 1) ** 1.2 - 0.25 * np.exp(-(np.abs(x) - 0.034) ** 2 / 0.013 ** 2) * np.clip(1 - y / 0.05, 0, 1); co += k[:, None] * fwd * pinch
    me.vertices.foreach_set("co", co.ravel()); me.update()
    if not tassel:
        return
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active; at = {k: i for i, k in ij.items()}; bm.normal_update(); vs = list(bm.verts)
    for edge in (0, 1):
        for t in range(n):
            for h in (0.0, 0.5):
                k0, k1 = ((n, t), (n, t + 1)) if edge == 0 else ((t, n), (t + 1, n)); inn = (n - 1, t) if edge == 0 else (t, n - 1)
                if k0 not in at or k1 not in at or inn not in at:
                    continue
                p, q = vs[at[k0]], vs[at[k1]]; a, b = p.co.lerp(q.co, h + 0.06), p.co.lerp(q.co, h + 0.34); no = p.normal
                d = (p.co - vs[at[inn]].co).normalized() * 0.55 + Vector((0, 0, -0.45)) + Vector(r.normal(0, 0.10, 3)); d = d.normalized() * tassel * r.uniform(0.75, 1.15); row = None; off = no * 0.0012
                for i, (u, wd) in enumerate(((0, 1.0), (0.28, 0.45), (0.45, 0.95), (1, 0.55))):
                    m = (a + b) / 2 + d * u + Vector((0, 0, -0.004 * u * u)) + off * u; hw = (b - a) * 0.5 * wd; cur = (bm.verts.new(m - hw), bm.verts.new(m + hw))
                    if row:
                        f = bm.faces.new((row[0], row[1], cur[1], cur[0])); f.smooth = True
                        for l, (uu, vv) in zip(f.loops, ((0, pu), (1, pu), (1, u), (0, u))):
                            l[uvl].uv = (0.06 + 0.02 * uu, 0.06 + 0.10 * vv)       # the empty half of the square carries plain thread
                    row = cur; pu = u
    bm.to_mesh(me); bm.free()


def twist_agal(cap, r=0.0088, name="Agal"):
    """Two turns of black cord pressed on the cloth, the upper one sitting a little askew, with the knot behind."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); seg, ring = 96, 12
    def cord(P, rr, loop=True):
        m = len(P); V = []
        for i, p in enumerate(P):
            t = (P[(i + 1) % m] - P[i - 1]).normalized() if loop else (P[min(m - 1, i + 1)] - P[max(0, i - 1)]).normalized(); s = t.cross(Vector((0, 0, 1))).normalized(); u = s.cross(t)
            V.append([bm.verts.new(p + (s * math.cos(b) * 0.92 + u * math.sin(b)) * rr) for b in np.linspace(0, 2 * math.pi, ring, endpoint=False)])
        for i in range(m if loop else m - 1):
            for j in range(ring):
                f = bm.faces.new((V[i][j], V[(i + 1) % m][j], V[(i + 1) % m][(j + 1) % ring], V[i][(j + 1) % ring])); f.smooth = True
                for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    l[uvl].uv = (a / m, b / ring)
    A = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    cord([cap.ring(a, 0.0075, 0.002) for a in A], r)
    cord([cap.ring(a, 0.0055 - 0.001 * math.sin(a), 0.002 + r * 1.72 + 0.0022 * math.sin(a + 0.6)) for a in A], r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.transform(cap.M); return C.link(bpy.data.objects.new(name, me))
