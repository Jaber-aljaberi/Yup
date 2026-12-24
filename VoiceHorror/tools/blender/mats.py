"""Procedural PBR materials (Cycles) that are later baked to textures for Unity."""
import bpy, math, os
import numpy as np


class G:
    """Tiny node-graph helper."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.b = self.t.nodes["Principled BSDF"]

    def n(self, typ, **kw):
        x = self.t.nodes.new("ShaderNode" + typ)
        for k, v in kw.items():
            if k.startswith("i_"):
                key = k[2:]
                key = int(key) if key.isdigit() else key.replace("_", " ")
                self.set(x.inputs[key], v)
            else:
                setattr(x, k, v)
        return x

    def set(self, sock, v):
        if hasattr(v, "is_output"):
            self.t.links.new(v, sock)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == "RGBA":
                v = (*v, 1)
            sock.default_value = v

    def out(self, **kw):
        for k, v in kw.items():
            self.set(self.b.inputs[k.replace("_", " ")], v)
        return self.m

    def coord(self, kind="Object", scale=(1, 1, 1), warp=0.0):
        c = self.n("TexCoord").outputs[kind]
        if warp:
            nz = self.n("TexNoise", i_Vector=c, i_Scale=2.0, i_Detail=4.0)
            c = self.n("VectorMath", operation="ADD", i_0=c, i_1=self.n("VectorMath", operation="SCALE", i_0=nz.outputs["Color"], i_Scale=warp).outputs[0]).outputs[0]
        return self.n("Mapping", i_Vector=c, i_Scale=scale).outputs[0]

    def noise(self, v, scale, detail=6.0, rough=0.55, dist=0.0):
        return self.n("TexNoise", i_Vector=v, i_Scale=scale, i_Detail=detail, i_Roughness=rough, i_Distortion=dist).outputs[0]

    def ramp(self, f, *stops):
        r = self.n("ValToRGB", i_Fac=f)
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (*c, 1) if isinstance(c, (tuple, list)) else (c, c, c, 1)
        return r.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        x = self.n("Mix", data_type="RGBA", blend_type=mode)
        self.set(x.inputs[0], f); self.set(x.inputs[6], a); self.set(x.inputs[7], b)
        return x.outputs[2]

    def math(self, op, a, b=0.0, clamp=False):
        x = self.n("Math", operation=op); x.use_clamp = clamp
        self.set(x.inputs[0], a); self.set(x.inputs[1], b)
        return x.outputs[0]

    def cracks(self, v, scale, width=0.04):
        d = self.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=v, i_Scale=scale).outputs[0]
        return self.ramp(d, (0.0, 0.0), (width, 1.0))

    def bump(self, h, strength=0.5, dist=0.01, normal=None):
        x = self.n("Bump", i_Height=h, i_Strength=strength, i_Distance=dist)
        if normal is not None:
            self.set(x.inputs["Normal"], normal)
        return x.outputs[0]

    def image(self, im, v=None, alpha=False):
        x = self.n("TexImage"); x.image = im
        if v is not None:
            self.set(x.inputs[0], v)
        return x.outputs[1 if alpha else 0]

    def z(self, kind="Object"):
        return self.n("SeparateXYZ", i_0=self.n("TexCoord").outputs[kind]).outputs[2]

    def hsv(self, c, s=1.0, v=1.0, h=0.5):
        return self.n("HueSaturation", i_Color=c, i_Saturation=s, i_Value=v, i_Hue=h).outputs[0]


def np_image(name, a, srgb=True):
    h, w = a.shape[:2]
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1))], 2)
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    im.pixels.foreach_set(a[::-1].astype(np.float32).ravel())
    im.pack()
    return im


def shemagh_image(size=2048, side=1.30, red=(0.36, 0.012, 0.018), white=(0.80, 0.78, 0.73), cell=0.0125):
    """One whole shemagh, edge to edge: small hooked checks, a woven border, plain selvage. The unused half carries thread for the fringe."""
    k = np.array([[int(c) for c in r] for r in ("11111100", "11111110", "11101111", "11000111", "10011111", "00111111", "11111011", "11110001")], np.float32)
    ss = 2; N = size * ss; y, x = (np.mgrid[0:N, 0:N].astype(np.float32) + 0.5) / N * side      # metres from two of the edges
    def tile(c):
        return k[((y / c) % 1 * 8).astype(int), ((x / c) % 1 * 8).astype(int)]
    t = tile(cell); d = np.minimum(np.minimum(x, side - x), np.minimum(y, side - y)); along = np.where(np.minimum(x, side - x) < np.minimum(y, side - y), y, x)
    band = (d > 0.030) & (d < 0.082); u = (along / 0.052) % 1; v = (d - 0.030) / 0.052; r = np.abs(u - 0.5) + np.abs(v - 0.5)
    motif = ((r < 0.13) | ((r > 0.24) & (r < 0.36)) | (r > 0.47) & (r < 0.60) & (np.sin(along / 0.052 * 6.2832 * 6) > -0.2) | (r > 0.78)).astype(np.float32)
    t = np.where(band, motif, t); t = np.where(((d > 0.016) & (d < 0.022)) | ((d > 0.0255) & (d < 0.0285)) | ((d > 0.0835) & (d < 0.0875)), 1, t); t = np.where((d <= 0.016) | ((d >= 0.022) & (d <= 0.0255)), 0, t)
    yarn = 0.90 + 0.10 * np.sin(x / side * N * math.pi / 3) * np.sin(y / side * N * math.pi / 3)
    t = t.reshape(size, ss, size, ss).mean((1, 3)); yarn = yarn.reshape(size, ss, size, ss).mean((1, 3))
    a = t[..., None] * np.array(red) + (1 - t[..., None]) * np.array(white); a = np.power(a, 1 / 2.2) * yarn[..., None]
    a[: size // 4, : size // 4] = np.power(np.array(white), 1 / 2.2) * 0.96
    return np_image("shemagh", a[::-1])       # rows run upward in UV space


# ---------------------------------------------------------------- characters

def dead_skin(tex, pallor=0.7, clay=0.5, tint=(0.42, 0.36, 0.30), dark=0.0, wet=0.0, sss=0.12):
    """Real skin photo, drained of blood, with veins and dried cracked mud on top."""
    g = G("DeadSkin")
    v = g.coord()
    c = g.image(tex)
    grey = g.hsv(c, 0.35 + 0.65 * (1 - pallor), 0.72)
    c = g.mix(pallor * 0.55, grey, g.mix(1.0, grey, tint, "MULTIPLY"))
    blot = g.ramp(g.noise(v, 7, 8, 0.65, 0.4), (0.42, 0.0), (0.68, 1.0))
    c = g.mix(g.math("MULTIPLY", blot, 0.55), c, (0.10, 0.075, 0.085))
    vein = g.ramp(g.n("TexVoronoi", feature="DISTANCE_TO_EDGE", i_Vector=g.coord(warp=0.12), i_Scale=16.0).outputs[0], (0.0, 1.0), (0.035, 0.0))
    c = g.mix(g.math("MULTIPLY", vein, 0.35), c, (0.05, 0.035, 0.06))
    mask = g.ramp(g.noise(v, 3.2, 7, 0.7), (0.62 - clay * 0.35, 0.0), (0.72 - clay * 0.35, 1.0))
    wv = g.coord(warp=0.09)
    cr = g.math("MULTIPLY", g.cracks(wv, 85.0, 0.05), g.ramp(g.cracks(wv, 190.0, 0.06), (0.0, 0.55), (1.0, 1.0)))
    mud = g.mix(g.noise(v, 30, 5), (0.20, 0.145, 0.10), (0.36, 0.285, 0.215))
    mud = g.mix(cr, (0.06, 0.042, 0.032), mud)
    c = g.mix(mask, c, mud)
    if dark:
        c = g.mix(dark, c, (0.012, 0.010, 0.012))
    fine = g.noise(v, 260, 4, 0.6)
    n = g.bump(fine, 0.25, 0.002)
    n = g.bump(g.noise(v, 45, 6, 0.7), 0.5, 0.004, n)
    n = g.bump(vein, 0.25, 0.003, n)
    n = g.bump(g.math("MULTIPLY", mask, cr), 0.9, 0.006, n)
    r = g.mix(mask, (0.55 - wet * 0.35,) * 3, (0.93 - wet * 0.5,) * 3)
    m = g.out(Base_Color=c, Roughness=r, Normal=n)
    g.b.inputs["Subsurface Weight"].default_value = sss
    g.b.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003)
    return m


def living_skin(tex, tan=0.35):
    g = G("Skin"); v = g.coord()
    c = g.mix(tan, g.image(tex), g.mix(1.0, g.image(tex), (0.62, 0.42, 0.29), "MULTIPLY"))
    n = g.bump(g.noise(v, 300, 4), 0.2, 0.0015)
    n = g.bump(g.noise(v, 70, 6, 0.7), 0.35, 0.003, n)
    m = g.out(Base_Color=c, Roughness=g.ramp(g.noise(v, 60), (0.3, 0.42), (0.7, 0.62)), Normal=n)
    g.b.inputs["Subsurface Weight"].default_value = 0.15
    g.b.inputs["Subsurface Radius"].default_value = (0.012, 0.004, 0.002)
    return m


def fabric(name, color, dirt=(0.16, 0.115, 0.075), dirty=0.5, hem=0.45, weave=900.0, image=None, uvscale=1.0, rough=0.9, blood=0.0, sheen=0.0, tailor=None, trim=None):
    """tailor="thobe" draws the placket, buttons, pocket and seams; trim=(colour, width) embroiders the front edges of a cloak."""
    g = G(name); v = g.coord()
    c = color; raised = None
    if image is not None:
        uv = g.n("Mapping", i_Vector=g.n("TexCoord").outputs["UV"], i_Scale=(uvscale,) * 3).outputs[0]
        c = g.image(image, uv)
    c = g.mix(g.noise(v, 24, 5), c, g.mix(1.0, c, (0.72, 0.68, 0.62), "MULTIPLY"))
    up = g.ramp(g.math("ADD", g.z(), g.math("MULTIPLY", g.noise(v, 6, 6), 0.35)), (hem * 0.35 + 0.1, 1.0), (hem + 0.45, 0.0))
    spots = g.ramp(g.noise(v, 4.5, 9, 0.72, 0.6), (0.5, 0.0), (0.72, 1.0))
    f = g.math("MULTIPLY", g.math("MAXIMUM", up, g.math("MULTIPLY", spots, 0.75)), dirty, True)
    c = g.mix(f, c, g.mix(g.noise(v, 40), dirt, tuple(x * 1.7 for x in dirt)))
    if blood:
        b = g.ramp(g.noise(v, 5.0, 8, 0.7, 1.2), (0.60, 0.0), (0.66, 1.0))
        c = g.mix(g.math("MULTIPLY", b, blood), c, (0.045, 0.006, 0.004))
    if tailor or trim:
        cut = lambda k: g.n("SeparateXYZ", i_0=g.n("UVMap", uv_map="Cut" + k).outputs[0]).outputs
        A, B, D = cut("A"), cut("B"), cut("C"); mul = lambda a, b: g.math("MULTIPLY", a, b); inv = lambda a: g.math("SUBTRACT", 1.0, a)
        below = lambda q, e, s=0.0012: g.math("DIVIDE", g.math("SUBTRACT", e, q), s, True)          # 1 where q < e
        line = lambda q, at, wd: below(g.math("ABSOLUTE", g.math("SUBTRACT", q, at)), wd, wd * 0.6); front = below(inv(B[0]), 0.5, 0.2); ax = g.math("ABSOLUTE", A[0]); top = lambda a, b: g.math("MAXIMUM", a, b)
    if tailor:
        long = mul(front, mul(below(A[1], 0.37), inv(below(A[1], -0.02)))); panel = mul(long, below(ax, 0.021)); seam = top(mul(long, top(line(ax, 0.0215, 0.0012), line(A[0], 0.0175, 0.0008))), mul(mul(front, below(ax, 0.0215)), line(A[1], 0.37, 0.0014)))
        px, py = g.math("ABSOLUTE", g.math("SUBTRACT", A[0], 0.105)), g.math("ABSOLUTE", g.math("SUBTRACT", A[1], 0.225)); box = mul(front, mul(below(px, 0.052), below(py, 0.062)))
        pocket = mul(box, top(top(line(px, 0.050, 0.0012), line(py, 0.060, 0.0012)), line(A[1], 0.182, 0.0010)))
        seams = top(top(seam, pocket), top(line(D[0], 0.028, 0.0014), line(B[1], 0.055, 0.0014)))
        by = g.math("SUBTRACT", g.math("PINGPONG", g.math("ADD", A[1], 0.012), 0.0375), 0.0); r = g.math("SQRT", g.math("ADD", mul(A[0], A[0]), mul(by, by))); button = mul(long, mul(below(r, 0.0062, 0.0008), inv(below(r, 0.0012, 0.0006))))
        c = g.mix(mul(seams, 0.55), c, g.mix(1.0, c, (0.34, 0.28, 0.20), "MULTIPLY")); c = g.mix(mul(line(r, 0.0074, 0.0014), mul(long, 0.6)), c, (0.05, 0.035, 0.025)); c = g.mix(button, c, (0.62, 0.58, 0.48))
        raised = g.math("ADD", g.math("SUBTRACT", mul(top(panel, box), 0.35), mul(seams, 0.45)), mul(button, 0.9))
    if trim:
        zari = mul(front, below(D[1], trim[1])); zig = g.math("PINGPONG", g.math("ADD", mul(A[1], 1.0), mul(D[1], 1.0)), 0.006); gold = mul(zari, g.ramp(g.math("DIVIDE", zig, 0.006), (0.25, 0.45), (0.55, 1.0)))
        c = g.mix(mul(gold, g.ramp(g.noise(v, 9, 6, 0.7), (0.34, 0.25), (0.55, 1.0))), c, trim[0]); raised = mul(gold, 0.7)
    w = g.n("TexWave", wave_type="BANDS", bands_direction="X", i_Vector=v, i_Scale=weave / 20).outputs[1]
    w2 = g.n("TexWave", wave_type="BANDS", bands_direction="Z", i_Vector=v, i_Scale=weave / 20).outputs[1]
    n = g.bump(g.math("ADD", w, w2), 0.18, 0.0012)
    n = g.bump(g.noise(v, 16, 6, 0.6), 0.35, 0.012, n)
    if raised is not None:
        n = g.bump(raised, 0.8, 0.003, n)
    m = g.out(Base_Color=c, Roughness=rough, Normal=n)
    if sheen:
        g.b.inputs["Sheen Weight"].default_value = sheen
    return m


def flat(name, color, rough=0.6, metal=0.0, emit=None, strength=0.0):
    g = G(name)
    m = g.out(Base_Color=color, Roughness=rough, Metallic=metal)
    if emit:
        g.b.inputs["Emission Color"].default_value = (*emit, 1)
        g.b.inputs["Emission Strength"].default_value = strength
    return m


def teeth(tex):
    g = G("Teeth")
    c = g.mix(0.75, g.image(tex), (0.30, 0.22, 0.10), "MULTIPLY")
    return g.out(Base_Color=c, Roughness=0.35)


def arabic_image(lines, font, size=(1024, 640), px=150, color=(0.03, 0.025, 0.02), worn=0.25, seed=1, gap=1.15, strokes=1):
    """Shaped Arabic text (HarfBuzz via Pillow/raqm) as an RGBA decal."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    im = Image.new("L", size, 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, px)
    y = size[1] / 2 - (len(lines) - 1) * px * gap / 2
    for l in lines:
        d.text((size[0] / 2, y), l, font=f, fill=255, anchor="mm", direction="rtl", language="ar", stroke_width=strokes); y += px * gap
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    r = np.random.default_rng(seed); n = np.kron(r.random((size[1] // 8 + 1, size[0] // 8 + 1)), np.ones((8, 8)))[: size[1], : size[0]]
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    n = (n - n.min()) / (n.max() - n.min() + 1e-6); a *= np.clip((n - worn) * 14, 0, 1) if worn else 1
    out = np.zeros((size[1], size[0], 4), np.float32); out[..., :3] = np.power(np.array(color), 1 / 2.2); out[..., 3] = a
    return np_image("Arabic", out)


def decal(name, im, rough=0.8, emit=0.0):
    g = G(name); uv = g.n("TexCoord").outputs["UV"]; c = g.image(im, uv)
    m = g.out(Base_Color=c, Alpha=g.image(im, uv, alpha=True), Roughness=rough)
    if emit:
        g.set(g.b.inputs["Emission Color"], c); g.b.inputs["Emission Strength"].default_value = emit
    return m
