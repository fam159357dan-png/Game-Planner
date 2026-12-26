# blender -b --python planner_models.py -- <glass|coins|mountain> <outdir> [frames e.g. 0,12,24 | all]
# Renders the planner art. glass: 25 frames (8 glasses x 3 steps + empty). coins: 37 (12 coins x 3 + empty).
import bpy, sys, math, random
from mathutils import Vector, noise
what, out, *rest = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; R = S.render
R.engine = "CYCLES"; C = S.cycles
C.device = "CPU"; C.use_denoising = True; C.samples = 48; C.max_bounces = 10; C.transmission_bounces = 10
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
R.image_settings.file_format = "PNG"; R.use_persistent_data = True

def link(o): S.collection.objects.link(o); return o
def nodes(idb):
    idb.use_nodes = True; return idb.node_tree.nodes, idb.node_tree.links
def pbr(name, color, metal=0, rough=.4, trans=0, ior=1.45, coat=0):
    m = bpy.data.materials.new(name); n, _ = nodes(m); b = n["Principled BSDF"].inputs
    b["Base Color"].default_value = (*color, 1); b["Metallic"].default_value = metal; b["Roughness"].default_value = rough
    b["Transmission Weight"].default_value = trans; b["IOR"].default_value = ior; b["Coat Weight"].default_value = coat
    return m
def mesh(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(m); me.update()
    o = link(bpy.data.objects.new(name, me))
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(35))
    return o
def lathe(name, prof, m, seg=128, reed=0):
    """Spin (r,z) profile; first and last points sit on the axis."""
    v, f = [], []
    for i, (r, z) in enumerate(prof):
        for s in range(seg):
            a = 2 * math.pi * s / seg; k = r - (reed if s % 2 and r > .985 else 0)
            v.append((k * math.cos(a), k * math.sin(a), z))
    for i in range(len(prof) - 1):
        for s in range(seg):
            a, b = i * seg + s, i * seg + (s + 1) % seg
            f.append((a, b, b + seg, a + seg))
    return mesh(name, v, f, m)
def look(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()
def camera(loc, at, lens):
    c = bpy.data.cameras.new("Cam"); c.lens = lens; o = link(bpy.data.objects.new("Cam", c)); o.location = loc; look(o, at); S.camera = o; return o
def area(loc, at, size, power, color):
    l = bpy.data.lights.new("Area", "AREA"); l.size = size; l.energy = power; l.color = color
    o = link(bpy.data.objects.new("Area", l)); o.location = loc; look(o, at)
def sky(stops, strength=1.0):
    """Vertical dusk gradient; stops = [(0..1 elevation, rgb)]"""
    w = bpy.data.worlds.new("Dusk"); S.world = w; n, l = nodes(w)
    bg = next(x for x in n if x.type == "BACKGROUND")
    tc, sp, mp, rp = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeValToRGB"))
    mp.inputs["From Min"].default_value = -.15; mp.inputs["From Max"].default_value = .75
    e = rp.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1)
    l.new(tc.outputs["Generated"], sp.inputs[0]); l.new(sp.outputs["Z"], mp.inputs["Value"]); l.new(mp.outputs[0], rp.inputs[0]); l.new(rp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
def render(i):
    R.filepath = f"{out}/{what}_{i:02d}.png"; bpy.ops.render.render(write_still=True)
def studio():
    R.film_transparent = True; R.resolution_x, R.resolution_y = 360, 450
    sky([(0, (.02, .02, .06)), (.2, (.55, .2, .1)), (.38, (.16, .1, .3)), (1, (.02, .04, .16))], .9)
    area((4, -2.5, 4.5), (0, 0, 1), 2.2, 420, (1, .62, .32)); area((-4.5, -1, 3), (0, 0, 1), 3, 220, (.4, .58, 1)); area((0, 4.5, 3.5), (0, 0, 1.2), 3, 260 if what == "glass" else 45, (1, .72, .45))
    lathe("Plinth", [(0, -.2), (1.22, -.2), (1.3, -.16), (1.3, -.05), (1.24, 0), (0, 0)], pbr("Stone", (.035, .04, .075), rough=.25, coat=.6))
frames = lambda n: range(n) if not rest or rest[0] == "all" else [int(x) for x in rest[0].split(",")]

if what == "glass":
    studio(); camera((0, -8.2, 3.1), (0, 0, 1.12), 74)
    H, T, r0, r1 = 2.45, .055, .74, .93; rad = lambda z: r0 + (r1 - r0) * z / H
    lathe("Glass", [(0, .005), (r0 - .05, .005), (rad(.05), .05), (rad(H - .03), H - .03), (rad(H) - T / 2, H), (rad(H - .03) - T, H - .03), (rad(.24) - T, .24), (rad(.17) - T - .08, .17), (0, .17)], pbr("Glass", (1, 1, 1), rough=0, trans=1))
    wm = pbr("Water", (.25, .7, 1), rough=0, trans=1, ior=1.33); wb = wm.node_tree.nodes["Principled BSDF"].inputs
    wb["Emission Color"].default_value = (.03, .3, 1, 1); wb["Emission Strength"].default_value = .2
    for i in frames(25):
        if (o := bpy.data.objects.get("Water")): bpy.data.objects.remove(o)
        if i:
            z = .2 + (H - .5) * i / 24; r = lambda q: rad(q) - T + .004
            lathe("Water", [(0, .166), (r(.17) - .08, .166), (r(.24), .24), (r(z), z + .02), (r(z) - .05, z), (0, z)], wm)
        render(i)
elif what == "coins":
    studio(); camera((0, -8.6, 4.3), (0, 0, 1.08), 72); random.seed(11)
    gold = pbr("Gold", (1, .56, .1), metal=1, rough=.27); h = .185
    prof = [(0, .02), (.8, .02), (.84, 0), (.96, 0), (1, .03), (1, h - .03), (.96, h), (.84, h), (.8, h - .035), (0, h - .035)]
    star = [((.52 if k % 2 == 0 else .22) * math.sin(k * math.pi / 5), (.52 if k % 2 == 0 else .22) * math.cos(k * math.pi / 5)) for k in range(10)]
    coins = []
    for i in range(12):
        c = lathe(f"Coin{i}", prof, gold, 200, .018)
        sv = [(x, y, h - .04) for x, y in star] + [(x * .86, y * .86, h - .004) for x, y in star] + [(0, 0, h + .012)]
        s = mesh(f"Star{i}", sv, [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)] + [(10 + k, 10 + (k + 1) % 10, 20) for k in range(10)], gold, False)
        s.parent = c; c.rotation_euler.z = random.uniform(-.5, .5)
        coins.append((c, s, random.uniform(-.06, .06), random.uniform(-.06, .06)))
    for i in frames(37):
        for k, (c, s, x, y) in enumerate(coins):
            step = i - k * 3                       # 1,2 = falling, 3+ = landed
            c.hide_render = s.hide_render = step <= 0
            c.location = (x, y, k * h + {1: .55, 2: .16}.get(step, 0)); c.rotation_euler.x = {1: .22, 2: .07}.get(step, 0)
        render(i)
elif what == "mountain":
    R.resolution_x, R.resolution_y = 1920, 1080; C.samples = 40
    sky([(0, (.9, .32, .1)), (.17, (1, .42, .16)), (.26, (.72, .27, .27)), (.4, (.25, .14, .36)), (.65, (.07, .07, .24)), (1, (.02, .03, .12))], .62)
    NX, NY, W, D = 900, 620, 90, 62; peaks = [(4, 26, 13.5, 15), (-15, 31, 9.5, 14), (20, 33, 9, 13), (-31, 38, 9, 15), (34, 40, 8.5, 14), (-6, 40, 9, 12)]
    v = []
    for j in range(NY):
        for i in range(NX):
            x = (i / (NX - 1) - .5) * W; y = j / (NY - 1) * D
            p = Vector((x * .11, y * .11, 3.7)); wx = noise.noise(p * 2) * 1.6; wy = noise.noise(p * 2 + Vector((9, 4, 0))) * 1.6
            env = max(h * max(0, 1 - math.hypot(x + wx - a, (y + wy - b) * 1.15) / r) ** 1.25 for a, b, h, r in peaks)
            rid = noise.ridged_multi_fractal(p * 1.5, .95, 2.1, 9, 1, 2)
            v.append((x, y, env * (.62 + .3 * rid) + .55 * rid * min(1, y / 14) - 1.6))
    f = [(j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i) for j in range(NY - 1) for i in range(NX - 1)]
    m = bpy.data.materials.new("Alpine"); n, l = nodes(m); b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = .75
    geo, sep, nz, add, rmp, cam, mr, em, mix = (n.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeMixShader"))
    nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 9; add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = .35
    e = rmp.color_ramp.elements; e[0].position, e[0].color = .84, (.04, .04, .065, 1); e[1].position, e[1].color = .9, (.82, .86, .95, 1)
    l.new(geo.outputs["Normal"], sep.inputs[0]); l.new(nz.outputs[0], add.inputs[0]); l.new(sep.outputs["Z"], add.inputs[2]); l.new(add.outputs[0], rmp.inputs[0]); l.new(rmp.outputs[0], b.inputs["Base Color"])
    tc, bn, bp = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    bn.inputs["Scale"].default_value = 5; bn.inputs["Detail"].default_value = 12; bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .25
    l.new(tc.outputs["Object"], bn.inputs["Vector"]); l.new(tc.outputs["Object"], nz.inputs["Vector"]); l.new(bn.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], b.inputs["Normal"])
    mr.inputs["From Min"].default_value = 14; mr.inputs["From Max"].default_value = 75; mr.inputs["To Max"].default_value = .8
    em.inputs[0].default_value = (.36, .2, .36, 1); mat_out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    l.new(cam.outputs["View Distance"], mr.inputs["Value"]); l.new(mr.outputs[0], mix.inputs[0]); l.new(b.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], mat_out.inputs[0])
    mesh("Range", v, f, m, False).data.polygons.foreach_set("use_smooth", [True] * len(f))
    s = bpy.data.lights.new("Sun", "SUN"); s.energy = 4.6; s.color = (1, .5, .25); s.angle = .02; so = link(bpy.data.objects.new("Sun", s)); so.location = (34, 6, 5.5); look(so, (0, 28, 2))
    camera((0, -9, 3.2), (0, 26, 5.2), 34); render(0)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{what}.blend")
