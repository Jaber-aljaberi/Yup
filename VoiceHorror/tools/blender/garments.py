"""Saudi clothing cut to fit a body and draped with Blender's cloth solver."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix


def activate(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me
    return ob


def group_weights(ob, names):
    idx = {ob.vertex_groups[n].index for n in names if n in ob.vertex_groups}
    w = np.zeros(len(ob.data.vertices))
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in idx:
                w[v.index] += g.weight
    return w


def smooth(ob, it=4, f=0.5):
    m = ob.modifiers.new("S", "SMOOTH"); m.factor = f; m.iterations = it
    return apply_mods(ob)


def voxel(ob, size):
    m = ob.modifiers.new("R", "REMESH"); m.mode = "VOXEL"; m.voxel_size = size; m.use_smooth_shade = True
    return apply_mods(ob)


def bisect(ob, co, no, keep=None):
    """Remove everything on the +no side of the plane (optionally only where keep(vertex) is true)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    geom = [f for f in bm.faces if keep is None or keep(f.calc_center_median())]
    es = {e for f in geom for e in f.edges}; vs = {v for f in geom for v in f.verts}
    bmesh.ops.bisect_plane(bm, geom=list(vs) + list(es) + geom, plane_co=co, plane_no=no)
    n = Vector(no)
    dead = [f for f in bm.faces if (keep is None or keep(f.calc_center_median())) and (f.calc_center_median() - Vector(co)).dot(n) > 1e-5]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(ob.data); bm.free(); ob.data.update()


def largest_island(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    seen, best = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        st, isl = [v], []
        seen.add(v)
        while st:
            a = st.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b); st.append(b)
        if len(isl) > len(best):
            best = isl
    keep = set(best)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def loft(name, rings, seg=48):
    """Closed elliptical loft. rings = [(cx, cy, z, rx, ry)]"""
    bm = bmesh.new(); R = []
    for cx, cy, z, rx, ry in rings:
        R.append([bm.verts.new((cx + rx * math.cos(a), cy + ry * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    for a, b in zip(R, R[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name, me))


def tube(name, a, b, r0, r1, seg=24):
    a, b = Vector(a), Vector(b)
    o = loft(name, [(0, 0, 0, r0, r0), (0, 0, (b - a).length, r1, r1)], seg)
    o.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())
    return o


def thobe(body, arm, hem=0.09, offset=0.022, sleeve=0.02, hem_r=(0.33, 0.25), cuff=0.075, voxel_size=0.016, open_front=False, name="Thobe", length_cut=None, collar=False, pleats=0.016, seed=1):
    """A loose ankle-length thobe: offset torso and sleeves fused with a flared skirt, then cut open."""
    P = lambda b, t=False: arm.matrix_world @ (arm.data.bones[b].tail_local if t else arm.data.bones[b].head_local)
    src = body.copy(); src.data = body.data.copy(); link(src); src.modifiers.clear(); src.parent = None
    w = group_weights(src, ["head", "jaw", "eye.L", "eye.R"] + [f"foot.{s}" for s in "LR"] + [f"toe1-1.{s}" for s in "LR"])
    hands = group_weights(src, [f"wrist.{s}" for s in "LR"] + [f"finger{i}-{j}.{s}" for i in range(1, 6) for j in range(1, 4) for s in "LR"])
    bm = bmesh.new(); bm.from_mesh(src.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if w[v.index] > 0.6 or hands[v.index] > 0.9], context="VERTS")
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset
    bm.to_mesh(src.data); bm.free()
    co = np.array([v.co[:] for v in src.data.vertices])
    chest_z = P("spine01").z
    waist = P("spine05").z
    c = co[(abs(co[:, 2] - chest_z) < 0.06) & (abs(co[:, 0]) < 0.24)]
    rx, ry, cy = (c[:, 0].max() - c[:, 0].min()) / 2 * 0.86, (c[:, 1].max() - c[:, 1].min()) / 2, (c[:, 1].max() + c[:, 1].min()) / 2
    hz = P("upperleg01.L").z
    skirt = loft("sk", [(0, cy, hem - 0.05, *hem_r), (0, cy, hz * 0.55, hem_r[0] * 0.86, hem_r[1] * 0.92), (0, cy, hz, max(rx, 0.21), max(ry, 0.16) + 0.015),
                        (0, cy, waist + 0.12, max(rx, 0.17), max(ry, 0.13)), (0, cy, chest_z, rx, ry)])
    parts = [src, skirt]
    for s in "LR":
        e, wr, sh = P(f"lowerarm01.{s}"), P(f"wrist.{s}"), P(f"upperarm01.{s}")
        parts.append(tube("sl", sh.lerp(e, 0.15), e, 0.075, 0.066))
        parts.append(tube("sl", e.lerp(sh, 0.05), wr.lerp(e, -0.12), 0.066, cuff))
    activate(src)
    for p in parts[1:]:
        p.select_set(True)
    bpy.ops.object.join()
    src.name = src.data.name = name
    src.vertex_groups.clear()
    voxel(src, voxel_size)
    smooth(src, 6)
    pleat(src, cy, hem, waist, pleats, seed)
    # Cut the openings.
    bisect(src, (0, 0, hem), (0, 0, -1))
    neck = P("neck01"); top = P("neck01", True); d = (top - neck).normalized()
    # The neckline, cut square to the neck: where the band collar sits, or a plain round neck.
    line = neck + d * (0.030 if collar else 0.045) if collar or open_front else neck.lerp(top, 0.62); bisect(src, line, d, lambda c, n=neck: abs(c.x) < 0.10 and c.z > n.z + 0.01)
    for s in "LR":
        wr, e = P(f"wrist.{s}"), P(f"lowerarm01.{s}")
        bisect(src, wr + (wr - e).normalized() * 0.005, (wr - e).normalized(), lambda c, m=(wr + e) / 2, sg=(1 if s == "L" else -1): c.x * sg > abs(m.x) * 0.97 and c.z < e.z + 0.1)
    if open_front:
        bm = bmesh.new(); bm.from_mesh(src.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median().x) < open_front * (0.35 + 0.65 * max(0, 1 - f.calc_center_median().z / neck.z)) and f.calc_center_median().y < cy], context="FACES")
        bm.to_mesh(src.data); bm.free(); smooth_rim(src, lambda c: c.y < cy and abs(c.x) < 0.2, 8)
    largest_island(src)
    if collar:
        band_collar(src, line, d)
    cut_lines(src, neck, cy, hem, {s: (P(f"lowerarm01.{s}"), P(f"wrist.{s}")) for s in "LR"}, open_front or 0)
    src.data.materials.clear()
    src.data.polygons.foreach_set("use_smooth", np.ones(len(src.data.polygons), bool))
    return src


def smooth_rim(ob, where, it=5, k=0.55):
    """Faces deleted from a grid leave a staircase; this pulls the open edge into curves."""
    bm = bmesh.new(); bm.from_mesh(ob.data); rim = {v: [e.other_vert(v) for e in v.link_edges if e.is_boundary] for v in bm.verts if v.is_boundary and where(v.co)}
    for _ in range(it):
        new = {v: sum((o.co for o in n), Vector()) / len(n) for v, n in rim.items() if n}
        for v, c in new.items():
            v.co = v.co.lerp(c, k)
    bm.to_mesh(ob.data); bm.free()


def pleat(ob, cy, hem, waist, amp, seed=1):
    """Fullness sewn into the skirt: soft folds that start under the waist and deepen to the hem."""
    co = np.array([v.co[:] for v in ob.data.vertices]); x, y, z = co.T; a = np.arctan2(y - cy, x); r = np.random.default_rng(seed); p = r.uniform(0, 6.28, 4); k = np.clip((waist - z) / max(1e-3, waist - hem), 0, 1) ** 0.8 * (np.abs(x) < 0.42)
    f = 0.55 * np.sin(11 * a + p[0] + 0.9 * np.sin(2 * a + p[1])) + 0.35 * np.sin(17 * a + p[2] + 0.7 * np.sin(3 * a + p[3])); f = np.sign(f) * np.abs(f) ** 0.8
    co[:, 0] += np.cos(a) * f * k * amp; co[:, 1] += np.sin(a) * f * k * amp; ob.data.vertices.foreach_set("co", co.ravel()); ob.data.update()


def band_collar(ob, at, d, h=0.040):
    """The standing collar of a Saudi thobe: a stiff band around the neck, meeting over the top button."""
    c = np.array([v.co[:] for v in ob.data.vertices]); q = c - np.array(at); s = q @ np.array(d); ring = c[(np.abs(s) < 0.02) & (np.linalg.norm(q, axis=1) < 0.16)]; m = (ring.max(0) + ring.min(0)) / 2; r = (ring.max(0) - ring.min(0)) / 2
    bm = bmesh.new(); bm.from_mesh(ob.data); rows = []; seg = 56; at, d = Vector(at), Vector(d); m = Vector((m[0], m[1], at.z)); tilt = Vector((0, 0, 1)).rotation_difference(d)
    prof = [(-0.016, 0.006), (0.0, 0.004), (0.35, 0.002), (0.8, -0.002), (1.0, -0.003), (1.0, -0.0065), (0.6, -0.006), (0.1, -0.003)]
    for u, off in prof:
        z = u * h if u >= 0 else u; row = []
        for i in range(seg + 1):
            a = -math.pi / 2 + 0.035 + (2 * math.pi - 0.07) * i / seg; drop = 0.010 * math.exp(-((a + math.pi / 2) / 0.35) ** 2) + 0.010 * math.exp(-((a - 1.5 * math.pi) / 0.35) ** 2)
            row.append(bm.verts.new(m + tilt @ Vector((math.cos(a) * (r[0] + off), math.sin(a) * (r[1] + off), z - (drop if u > 0.3 else 0)))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.to_mesh(ob.data); bm.free()


def cut_lines(ob, neck, cy, hem, arms, front=0.0):
    """Remembers where the tailor's lines run while the garment is still flat: UV maps the materials draw plackets, seams and trims from."""
    me = ob.data; n = len(me.vertices); co = np.array([v.co[:] for v in me.vertices]); x, y, z = co.T; cuff = np.full(n, 9.0)
    for s, (e, w) in arms.items():
        d = np.array(w - e); L = np.linalg.norm(d); d /= L; q = co - np.array(e); t = q @ d; far = np.linalg.norm(q - t[:, None] * d, axis=1); k = (far < 0.20) & (t > 0) & (np.abs(x) > abs(e.x) * 0.9); cuff = np.where(k, np.minimum(cuff, t.max(initial=0, where=k) - t), cuff)
    edge = np.abs(x) - front * (0.35 + 0.65 * np.maximum(0, 1 - z / neck.z)); li = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
    for name, u, v in (("CutA", x, neck.z - z), ("CutB", (y < cy).astype(float), cuff), ("CutC", z - hem, edge)):
        l = me.uv_layers.new(name=name); l.data.foreach_set("uv", np.stack([u, v], 1)[li].astype(np.float32).ravel())


def pin_group(ob, fn, name="pin"):
    g = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
    for v in ob.data.vertices:
        w = fn(ob.matrix_world @ v.co)
        if w > 0:
            g.add([v.index], min(1, w), "REPLACE")
    return g


def collider(ob, thick=0.004, friction=12):
    m = ob.modifiers.new("Collision", "COLLISION")
    ob.collision.thickness_outer = thick
    ob.collision.cloth_friction = friction
    return m


def drape(cloth, colliders, frames=45, mass=0.25, bend=0.15, tension=12, pin=None, shrink=0.0, quality=7, self_col=False, thick=0.004, start=1, damping=1.0, pressure=0, gravity=-9.81):
    sc = bpy.context.scene
    sc.gravity = (0, 0, gravity)
    for c in colliders:
        if not any(m.type == "COLLISION" for m in c.modifiers):
            collider(c, thick)
    m = cloth.modifiers.new("Cloth", "CLOTH")
    s, cs = m.settings, m.collision_settings
    s.quality = quality; s.mass = mass
    s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension * 0.5; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 5; s.shear_damping = 5; s.bending_damping = 0.5
    s.air_damping = damping
    if pin:
        s.vertex_group_mass = pin; s.pin_stiffness = 1.0
    s.shrink_min = shrink
    cs.collision_quality = 4; cs.distance_min = thick; cs.use_self_collision = self_col; cs.self_distance_min = 0.004; cs.self_friction = 5
    m.point_cache.frame_start = start; m.point_cache.frame_end = start + frames
    sc.frame_start, sc.frame_end = start, start + frames
    for f in range(start, start + frames + 1):
        sc.frame_set(f)
    apply_mods(cloth)
    cloth.data.update()
    return cloth


def shemagh(size=1.62, res=0.02, name="Shemagh"):
    """Square shemagh folded into a triangle, lying flat; long edge toward -Y (the forehead)."""
    n = int(size / res); bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap"); V = {}
    for j in range(n // 2 + 1):
        for i in range(j, n - j + 1):
            V[i, j] = bm.verts.new(((i / n - 0.5) * size, j * res, 0))
    for j in range(n // 2):
        for i in range(j, n - j):
            q = [V.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            q = [x for x in q if x]
            if len(q) >= 3:
                f = bm.faces.new(q)
                for l in f.loops:
                    l[uvl].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.y - l.vert.co.x)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return link(bpy.data.objects.new(name, me))


def cloth_disc(rx, ry, res=0.03, name="Cloth", half_front=None):
    """Elliptical flat cloth (an abaya worn over the head)."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    nx, ny = int(rx / res), int(ry / res); V = {}
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            if (i / nx) ** 2 + (j / ny) ** 2 <= 1.0 and (half_front is None or j * res >= half_front):
                V[i, j] = bm.verts.new((i * res, j * res, 0))
    for (i, j) in list(V):
        q = [V.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        q = [x for x in q if x]
        if len(q) >= 3:
            f = bm.faces.new(q)
            for l in f.loops:
                l[uvl].uv = l.vert.co.xy
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    return link(bpy.data.objects.new(name, me))


def agal(center, rx, ry, tilt, r=0.0085, name="Agal"):
    """Two black cords around the head."""
    bm = bmesh.new(); seg, ring = 72, 10
    for k in range(2):
        V = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; row = []
            for j in range(ring):
                b = 2 * math.pi * j / ring
                rr = r * (1 + 0.06 * math.sin(a * 60 + b * 2))
                row.append(bm.verts.new(((rx + rr * math.cos(b)) * math.cos(a), (ry + rr * math.cos(b)) * math.sin(a), rr * math.sin(b) + k * r * 1.75)))
            V.append(row)
        for i in range(seg):
            for j in range(ring):
                f = bm.faces.new((V[i][j], V[(i + 1) % seg][j], V[(i + 1) % seg][(j + 1) % ring], V[i][(j + 1) % ring])); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation(center) @ Matrix.Rotation(tilt, 4, "X"))
    return link(bpy.data.objects.new(name, me))


def transfer_weights(src, dst, skirt_from=None, arm=None):
    """Copy skin weights from the body; below the crotch blend both legs so the skirt never tears."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    me = src.data
    bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    names = [g.name for g in src.vertex_groups]
    vw = [{names[g.group]: g.weight for g in v.groups} for v in me.vertices]
    dst.vertex_groups.clear()
    out = []
    M = src.matrix_world.inverted() @ dst.matrix_world
    for v in dst.data.vertices:
        co, _, fi, _ = bvh.find_nearest(M @ v.co)
        vs = me.polygons[fi].vertices
        b = poly_3d_calc([me.vertices[i].co for i in vs], co)
        d = {}
        for i, k in zip(vs, b):
            for n, x in vw[i].items():
                d[n] = d.get(n, 0) + x * k
        out.append(d)
    if arm is not None:
        mid = (arm.data.bones["upperleg01.L"].head_local + arm.data.bones["upperleg01.R"].head_local) / 2; hip = arm.data.bones["upperleg01.L"].head_local.z; knee = arm.data.bones["lowerleg01.L"].head_local.z
        ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
        for v, d in zip(dst.data.vertices, out):
            if abs(v.co.x) > 0.34 and v.co.z > hip - 0.15:
                continue
            if math.hypot(v.co.x - mid.x, v.co.y - mid.y) > 0.34 and sum(x for n, x in d.items() if n.startswith(("upperarm", "lowerarm", "wrist"))) > 0.5:
                continue            # a sleeve hanging from a reaching arm, not the skirt
            k = 1 - ss(hip - 0.12, hip + 0.10, v.co.z)
            if k <= 0:
                continue
            L = ss(-0.16, 0.16, v.co.x); low = 1 - ss(knee - 0.12, knee + 0.12, v.co.z)
            s = {"upperleg01.L": L * (1 - low), "lowerleg01.L": L * low, "upperleg01.R": (1 - L) * (1 - low), "lowerleg01.R": (1 - L) * low}
            pel = 0.25 * ss(knee - 0.3, hip, v.co.z)
            s = {n: x * (1 - pel) for n, x in s.items()}; s["root"] = pel
            for n in list(d):
                d[n] *= 1 - k
            for n, x in s.items():
                d[n] = d.get(n, 0) + x * k
    for n in names:
        dst.vertex_groups.new(name=n)
    for i, d in enumerate(out):
        top = sorted(d.items(), key=lambda t: -t[1])[:4]; t = sum(x for _, x in top) or 1
        for n, x in top:
            if x / t > 0.01:
                dst.vertex_groups[n].add([i], x / t, "REPLACE")
    dst.parent = src.parent
    if src.parent:
        m = dst.modifiers.new("Armature", "ARMATURE"); m.object = src.parent


def transfer_weights_collar(src, dst, pin, arm):
    """During a posed simulation only the pinned collar is driven by the armature (before the solver)."""
    co = [v.co.copy() for v in dst.data.vertices]
    keep = {v.index for v in dst.data.vertices for g in v.groups if g.group == dst.vertex_groups[pin].index and g.weight > 0}
    transfer_weights(src, dst)
    g = dst.vertex_groups.new(name=pin); g.add(list(keep), 1, "REPLACE")
    assert dst.modifiers[0].type == "ARMATURE"
