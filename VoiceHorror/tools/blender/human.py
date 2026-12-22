"""Builds rigged, textured humans in Blender from the CC0 MakeHuman data in the npm package
`ara3d-data` (see fetch_assets.sh). Only the data files are read; no third-party code runs."""
import bpy, gzip, json, math, os, struct
import numpy as np
from mathutils import Vector, Matrix

DATA = os.environ.get("MHDATA", "")
_DT = {"Uint32Array": "<u4", "Uint16Array": "<u2", "Uint8Array": "u1", "Float32Array": "<f4", "Int16Array": "<i2"}
_cache = {}


def pack(rel):
    if rel in _cache:
        return _cache[rel]
    d = gzip.open(os.path.join(DATA, rel)).read()
    n = struct.unpack_from("<I", d, 4)[0]
    head = json.loads(d[8:8 + n])
    arr = {a["name"]: np.frombuffer(d, _DT[a["type"]], a["length"], 8 + n + a["offset"]) for a in head["arrays"]}
    _cache[rel] = (head["meta"], arr)
    return _cache[rel]


def target(name):
    meta, a = pack("targets.pack")
    if name not in meta["targets"]:
        raise KeyError(name)
    s, n, scale = meta["targets"][name]
    sl = slice(s, s + n)
    out = []
    for c in "xyz":
        raw = (a[c + "lo"][sl].astype(np.int64) | (a[c + "hi"][sl].astype(np.int64) << 8))
        v = np.cumsum(raw) & 0xFFFF
        out.append(np.where(v > 32767, v - 65536, v))
    return np.cumsum(a["idx"][sl].astype(np.int64)), np.stack(out, 1) * scale  # indices are stored as gaps


def target_names():
    return list(pack("targets.pack")[0]["targets"])


# Bones that are kept; everything else is folded into its nearest kept ancestor.
KEEP = ["root", "spine05", "spine03", "spine01", "neck01", "head", "jaw", "eye.L", "eye.R"]
for s in ("L", "R"):
    KEEP += [f"clavicle.{s}", f"upperarm01.{s}", f"lowerarm01.{s}", f"wrist.{s}",
             f"upperleg01.{s}", f"lowerleg01.{s}", f"foot.{s}", f"toe1-1.{s}"]
    KEEP += [f"finger{i}-{j}.{s}" for i in range(1, 6) for j in range(1, 4)]
# Where a folded chain ends (bone tail).
TAIL = {"spine05": "spine03", "spine03": "spine01", "spine01": "neck01", "neck01": "head"}
for s in ("L", "R"):
    TAIL.update({f"upperarm01.{s}": f"lowerarm01.{s}", f"lowerarm01.{s}": f"wrist.{s}",
                 f"upperleg01.{s}": f"lowerleg01.{s}", f"lowerleg01.{s}": f"foot.{s}", f"foot.{s}": f"toe1-1.{s}",
                 f"clavicle.{s}": f"upperarm01.{s}"})


class Human:
    """Positions are kept in MakeHuman space (dm, Y up, facing +Z) until build()."""

    def __init__(self, gender="male", age="old", muscle="average", weight="average", race="caucasian", mods=None, height=0.0):
        self.meta, self.a = pack("base.pack")
        self.p = self.a["positions"].reshape(-1, 3).astype(np.float64).copy()
        self.add(f"macrodetails/{race}-{gender}-{age}")
        self.add(f"macrodetails/universal-{gender}-{age}-{muscle}muscle-{weight}weight")
        if height:
            self.add(f"macrodetails/height/{gender}-{age}-{muscle}muscle-{weight}weight-{'max' if height > 0 else 'min'}height", abs(height))
        for k, w in (mods or {}).items():
            self.add(k, w)
        self.race, self.gender = race, gender

    def add(self, name, w=1.0):
        if name.startswith("expr/"):
            name = f"expression/units/{getattr(self, 'race', 'caucasian')}/" + name[5:]
        if "/lr-" in name:
            self.add(name.replace("/lr-", "/l-"), w)
            name = name.replace("/lr-", "/r-")
        i, d = target(name)
        self.p[i] += d * w

    def joint(self, key):
        return self.p[self.meta["joints"][key]].mean(0)

    def bone_head(self, b):
        return self.joint(b + "____head")

    _W = None

    def weights(self):
        """(vertex count) x (kept bones) matrix."""
        if self._W is not None:
            return self._W
        bones = self.meta["bones"]
        parent = {b["name"]: b["parent"] for b in bones}
        col = []
        for b in bones:
            n = b["name"]
            while n and n not in KEEP:
                n = parent.get(n)
            col.append(KEEP.index(n) if n else 0)
        col = np.array(col)
        off, wb, wv = self.a["wOff"], self.a["wBone"], self.a["wVal"]
        W = np.zeros((len(self.p), len(KEEP)))
        v = np.repeat(np.arange(len(self.p)), np.diff(off.astype(np.int64)))
        np.add.at(W, (v, col[wb]), wv)
        s = W.sum(1)
        bad = np.nonzero(s == 0)[0]
        if len(bad):                       # helper points without weights follow the nearest skin
            from mathutils.kdtree import KDTree
            ok = np.nonzero((s > 0) & (self.a["regions"] != 255))[0]
            base = self.a["positions"].reshape(-1, 3)
            kd = KDTree(len(ok))
            for i in ok:
                kd.insert(base[i], int(i))
            kd.balance()
            for i in bad:
                W[i] = W[kd.find(base[i])[1]]
        self._W = W / W.sum(1, keepdims=True)
        return self._W

    def stretch(self, bone, end, factor, thin=1.0):
        """Lengthen one limb segment; everything below it is carried along."""
        W = self.weights()
        parent = {b["name"]: b["parent"] for b in self.meta["bones"]}

        def under(n):
            while n:
                if n == bone:
                    return True
                n = parent.get(n)
            return False
        A, B = self.joint(bone + "____head"), self.joint(end)
        L = np.linalg.norm(B - A); u = (B - A) / L
        own = W[:, KEEP.index(bone)]
        below = W[:, [j for j, b in enumerate(KEEP) if b != bone and under(b)]].sum(1)
        t = np.clip((self.p - A) @ u / L, 0, 1)
        if thin != 1.0:
            ax = self.p - A; r = ax - (ax @ u)[:, None] * u
            k = own * np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** 0.5
            self.p += r * (thin - 1) * k[:, None]
        self.p += ((own * t + below) * (factor - 1) * L)[:, None] * u

    def proxy(self, rel):
        """Fit a proxy mesh (eyes, teeth, hair...) to the morphed body."""
        meta, a = pack(rel)
        refs = a["refs"].reshape(-1, 3)
        w = a["weights"].reshape(-1, 3)
        s = np.array([abs(self.p[m, k] - self.p[n, k]) / d for k, (m, n, d) in enumerate(meta["scale"])])
        pos = (self.p[refs] * w[..., None]).sum(1) + a["offsets"].reshape(-1, 3) * s
        W = (self.weights()[refs] * w[..., None]).sum(1)
        W = np.clip(W, 0, None)
        W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
        return dict(pos=pos, W=W, sizes=a["faceSizes"], fv=a["faceVerts"], fu=a["faceUVs"], uvs=a["uvs"].reshape(-1, 2), meta=meta, delete=a["deleteVerts"])

    def body(self):
        a = self.a
        fv = a["faceVerts"]
        return dict(pos=self.p, W=self.weights(), sizes=np.full(len(fv) // 4, 4), fv=fv, fu=a["faceUVs"], uvs=a["uvs"].reshape(-1, 2))


def to_blender(p):
    """MakeHuman (dm, Y up, faces +Z) -> Blender (m, Z up, faces -Y)."""
    p = np.asarray(p)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * 0.1


def mesh_object(name, d, floor=0.0, keep_faces=None):
    pos = to_blender(d["pos"])
    pos[:, 2] -= floor
    sizes = d["sizes"].astype(np.int64)
    starts = np.concatenate([[0], np.cumsum(sizes)])
    faces, uvidx = [], []
    for i in range(len(sizes)):
        if keep_faces is not None and not keep_faces[i]:
            continue
        s = slice(starts[i], starts[i + 1])
        f = d["fv"][s].tolist()
        u = d["fu"][s].tolist()
        if len(set(f)) < len(f):          # triangles are stored as degenerate quads
            seen, ff, uu = set(), [], []
            for x, y in zip(f, u):
                if x not in seen:
                    seen.add(x); ff.append(x); uu.append(y)
            f, u = ff, uu
            if len(f) < 3:
                continue
        faces.append(f); uvidx.extend(u)
    used = np.unique(np.concatenate([np.array(f) for f in faces]))
    remap = -np.ones(len(pos), np.int64); remap[used] = np.arange(len(used))
    faces = [[int(remap[x]) for x in f] for f in faces]
    me = bpy.data.meshes.new(name)
    me.from_pydata(pos[used].tolist(), [], faces)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", d["uvs"][np.array(uvidx)].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    W = d["W"][used]
    for j, b in enumerate(KEEP):
        nz = np.nonzero(W[:, j] > 0.004)[0]
        if len(nz):
            g = ob.vertex_groups.new(name=b)
            for i in nz:
                g.add([int(i)], float(W[i, j]), "REPLACE")
    ob["src"] = used.tolist() if len(used) < 200 else 0
    return ob, used


def armature(h, name, floor=0.0):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    parent = {b["name"]: b["parent"] for b in h.meta["bones"]}
    ends = {b["name"]: b["tail"] for b in h.meta["bones"]}

    def P(key):
        v = to_blender(h.joint(key)); v[2] -= floor
        return Vector(v)
    for b in KEEP:
        e = arm.edit_bones.new(b)
        e.head = P(b + "____head")
        t = TAIL.get(b)
        e.tail = P(t + "____head") if t else P(ends[b])
        if (e.tail - e.head).length < 0.005:
            e.tail = e.head + Vector((0, 0, 0.02))
    for b in KEEP:
        p = parent.get(b)
        while p and p not in KEEP:
            p = parent.get(p)
        if p:
            arm.edit_bones[b].parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def bind(ob, arm):
    ob.parent = arm
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = arm


def visible_body_faces(h, extra_delete=()):
    """Body faces (helper geometry is region 255)."""
    reg = h.a["regions"]
    f = h.a["faceVerts"].reshape(-1, 4)
    ok = (reg[f] != 255).all(1)
    if len(extra_delete):
        dead = np.zeros(len(reg), bool); dead[np.asarray(extra_delete, np.int64)] = True
        ok &= ~dead[f].any(1)
    return ok


def floor_of(h):
    reg = h.a["regions"]
    return float(to_blender(h.p[reg != 255])[:, 2].min())


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def img(rel, colorspace="sRGB"):
    im = bpy.data.images.load(os.path.join(DATA, "textures", rel), check_existing=True)
    im.colorspace_settings.name = colorspace
    return im
