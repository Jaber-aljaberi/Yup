"""Render helpers shared by the character and world scripts."""
import bpy, math, os
from mathutils import Vector


def setup(w=720, h=900, samples=48, exposure=0.0):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.05
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.threads_mode = "AUTO"
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = exposure
    if not s.world:
        s.world = bpy.data.worlds.new("World")
    return s


def world(color=(0.01, 0.013, 0.02), strength=1.0):
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def light(kind, loc, target, energy, color=(1, 1, 1), size=1.0, spot=None, name="L"):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == "AREA":
        d.size = size
    elif kind in ("POINT", "SPOT"):
        d.shadow_soft_size = size
    if kind == "SPOT":
        d.spot_size = math.radians(spot or 45); d.spot_blend = 0.6
    if kind == "SUN":
        d.angle = size
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    look(o, target)
    if kind == "AREA":
        o.visible_glossy = False; o.visible_camera = False
    return o


def look(o, target):
    v = Vector(target) - Vector(o.location)
    if v.length > 1e-6:
        o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=50, dof=None, fstop=2.8):
    c = bpy.data.cameras.new("Cam")
    c.lens = lens
    if dof:
        c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    o = bpy.data.objects.new("Cam", c)
    bpy.context.collection.objects.link(o)
    o.location = loc
    look(o, target)
    bpy.context.scene.camera = o
    return o


def render(path):
    s = bpy.context.scene
    s.render.filepath = path
    s.render.image_settings.file_format = "PNG" if path.endswith("png") else "JPEG"
    bpy.ops.render.render(write_still=True)


def night_sky(low=(0.030, 0.034, 0.045), high=(0.004, 0.008, 0.020), stars=1.0, strength=1.0):
    """Desert night: dark zenith, faint dusty horizon, real stars."""
    w = bpy.context.scene.world; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); N = lambda k: t.nodes.new("ShaderNode" + k); L = t.links.new
    tc = N("TexCoord"); sep = N("SeparateXYZ"); L(tc.outputs["Generated"], sep.inputs[0])
    r = N("ValToRGB"); L(sep.outputs[2], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0.0; e[0].color = (*low, 1); e[1].position = 0.55; e[1].color = (*high, 1)
    v = N("TexVoronoi"); v.inputs["Scale"].default_value = 170; L(tc.outputs["Generated"], v.inputs["Vector"])
    s = N("ValToRGB"); L(v.outputs[0], s.inputs[0]); e = s.color_ramp.elements; e[0].position = 0.0; e[0].color = (1, 1, 1, 1); e[1].position = 0.085; e[1].color = (0, 0, 0, 1)
    n = N("TexNoise"); n.inputs["Scale"].default_value = 60; L(tc.outputs["Generated"], n.inputs["Vector"])
    p = N("Math"); p.operation = "POWER"; L(n.outputs[0], p.inputs[0]); p.inputs[1].default_value = 5
    m = N("Math"); m.operation = "MULTIPLY"; L(s.outputs[0], m.inputs[0]); L(p.outputs[0], m.inputs[1])
    k = N("Math"); k.operation = "MULTIPLY"; L(m.outputs[0], k.inputs[0]); k.inputs[1].default_value = 22 * stars
    lp = N("LightPath"); q = N("Math"); q.operation = "MULTIPLY"; L(k.outputs[0], q.inputs[0]); L(lp.outputs["Is Camera Ray"], q.inputs[1])
    a = N("Mix"); a.data_type = "RGBA"; a.blend_type = "ADD"; a.inputs[0].default_value = 1; L(r.outputs[0], a.inputs[6]); c = N("CombineColor"); [L(q.outputs[0], c.inputs[i]) for i in range(3)]; L(c.outputs[0], a.inputs[7])
    b = N("Background"); b.inputs[1].default_value = strength; L(a.outputs[2], b.inputs[0]); o = N("OutputWorld"); L(b.outputs[0], o.inputs[0])
