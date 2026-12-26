# blender -b --python planner_models.py -- <glass|coins|mountain|trail|climber|spheres> <outdir> [frames e.g. 0,12,24 | all]
# Renders the planner art. glass: 25 frames (8 glasses x 3 steps + empty). coins: 37 (12 coins x 3 + empty). spheres: 8 life-area icons.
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
def alpine(near=14, far=75, path=False):
    """Rock and snow by slope, dusk haze by distance; path=True paints the 'trail' vertex attribute as trodden earth."""
    m = bpy.data.materials.new("Alpine"); n, l = nodes(m); b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = .75
    geo, sep, nz, add, rmp, cam, mr, em, mix = (n.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeValToRGB", "ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeMixShader"))
    nz.inputs["Scale"].default_value = 3.2; nz.inputs["Detail"].default_value = 9; add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = .35
    e = rmp.color_ramp.elements; e[0].position, e[0].color = .84, (.04, .04, .065, 1); e[1].position, e[1].color = .9, (.82, .86, .95, 1)
    l.new(geo.outputs["Normal"], sep.inputs[0]); l.new(nz.outputs[0], add.inputs[0]); l.new(sep.outputs["Z"], add.inputs[2]); l.new(add.outputs[0], rmp.inputs[0]); l.new(rmp.outputs[0], b.inputs["Base Color"])
    tc, bn, bp = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
    bn.inputs["Scale"].default_value = 5; bn.inputs["Detail"].default_value = 12; bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .25
    l.new(tc.outputs["Object"], bn.inputs["Vector"]); l.new(tc.outputs["Object"], nz.inputs["Vector"]); l.new(bn.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], b.inputs["Normal"])
    mr.inputs["From Min"].default_value = near; mr.inputs["From Max"].default_value = far; mr.inputs["To Max"].default_value = .8
    em.inputs[0].default_value = (.36, .2, .36, 1); mat_out = next(x for x in n if x.type == "OUTPUT_MATERIAL")
    l.new(cam.outputs["View Distance"], mr.inputs["Value"]); l.new(mr.outputs[0], mix.inputs[0]); l.new(b.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], mat_out.inputs[0])
    if path:
        at, mx = n.new("ShaderNodeAttribute"), n.new("ShaderNodeMix"); at.attribute_name = "trail"; mx.data_type = "RGBA"
        mx.inputs[7].default_value = (.36, .2, .11, 1); l.new(at.outputs["Fac"], mx.inputs[0]); l.new(rmp.outputs[0], mx.inputs[6]); l.new(mx.outputs[2], b.inputs["Base Color"])
    return m
def coin(name, gold, h=.185):
    prof = [(0, .02), (.8, .02), (.84, 0), (.96, 0), (1, .03), (1, h - .03), (.96, h), (.84, h), (.8, h - .035), (0, h - .035)]
    star = [((.52 if k % 2 == 0 else .22) * math.sin(k * math.pi / 5), (.52 if k % 2 == 0 else .22) * math.cos(k * math.pi / 5)) for k in range(10)]
    c = lathe(name, prof, gold, 200, .018); sv = [(x, y, h - .04) for x, y in star] + [(x * .86, y * .86, h - .004) for x, y in star] + [(0, 0, h + .012)]
    s = mesh(name + "Star", sv, [(k, (k + 1) % 10, 10 + (k + 1) % 10, 10 + k) for k in range(10)] + [(10 + k, 10 + (k + 1) % 10, 20) for k in range(10)], gold, False)
    s.parent = c; return c, s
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
    coins = []
    for i in range(12):
        c, s = coin(f"Coin{i}", gold)
        c.rotation_euler.z = random.uniform(-.5, .5)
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
    m = alpine()
    mesh("Range", v, f, m, False).data.polygons.foreach_set("use_smooth", [True] * len(f))
    s = bpy.data.lights.new("Sun", "SUN"); s.energy = 4.6; s.color = (1, .5, .25); s.angle = .02; so = link(bpy.data.objects.new("Sun", s)); so.location = (34, 6, 5.5); look(so, (0, 28, 2))
    camera((0, -9, 3.2), (0, 26, 5.2), 34); render(0)
elif what == "trail":
    # Mountain with a switchback path. Also writes trail.js: TRAIL[score] = [x, y, size] in 960x1280 picture units.
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view as project
    R.resolution_x, R.resolution_y = 960, 1280; C.samples = 40; random.seed(4)
    if rest and rest[0] == "draft": R.resolution_percentage = 50; C.samples = 12
    sky([(0, (.9, .32, .1)), (.09, (1, .42, .16)), (.13, (.74, .27, .25)), (.17, (.34, .17, .37)), (.24, (.12, .1, .3)), (1, (.02, .03, .12))], .66)
    NX, NY = 720, 800; xs = np.linspace(-21, 21, NX); ys = np.linspace(-3, 46, NY); X, Y = np.meshgrid(xs, ys)
    env = np.zeros_like(X)
    for a, b, h, r in [(0, 20, 12, 13.5), (-15, 35, 8.5, 12), (15, 37, 9.5, 13), (-4, 45, 7, 11)]:
        env = np.maximum(env, h * np.clip(1 - np.hypot(X - a, Y - b) / r, 0, 1) ** 1.12)
    rid = np.array([noise.ridged_multi_fractal(Vector((x * .17, y * .17, 5.3)), .95, 2.1, 8, 1, 2) for y in ys for x in xs]).reshape(NY, NX)
    rid = np.clip(rid / 2.2, 0, 1.3); Z = env * (.76 + .3 * rid) + .5 * rid
    u = np.linspace(0, 1, 1200); s_ = (u * 7) % 2; tri = np.where(s_ < 1, 2 * s_ - 1, 3 - 2 * s_)
    rho = 12 * (1 - u) ** .92; th = tri * np.radians(23 + 34 * u); tx, ty = rho * np.sin(th), 20 - rho * np.cos(th)
    k = np.hanning(61); k /= k.sum(); soft = lambda a: np.convolve(np.pad(a, 30, mode="edge"), k, "valid")
    tx, ty = soft(tx), soft(ty)
    tz = Z[np.clip(((ty + 3) / 49 * (NY - 1)).round().astype(int), 0, NY - 1), np.clip(((tx + 21) / 42 * (NX - 1)).round().astype(int), 0, NX - 1)]
    tz = np.maximum.accumulate(soft(soft(tz)))
    D = np.full(X.size, 9.); bed = np.zeros(X.size); px, py = X.ravel(), Y.ravel(); near = np.where((np.abs(px) < 9) & (py > 5) & (py < 22))[0]
    for c in np.array_split(near, 40):
        d = np.hypot(px[c, None] - tx[None, ::3], py[c, None] - ty[None, ::3]); D[c] = d.min(1); wt = np.exp((D[c, None] ** 2 - d ** 2) / .05); bed[c] = wt @ tz[::3] / wt.sum(1)
    step = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((b - D) / (b - a), 0, 1))
    z = Z.ravel(); z = z + (bed - z) * step(.2, .85) * .72
    f = [(j * NX + i, j * NX + i + 1, (j + 1) * NX + i + 1, (j + 1) * NX + i) for j in range(NY - 1) for i in range(NX - 1)]
    o = mesh("Peak", np.stack([px, py, z], 1).tolist(), f, alpine(24, 78, True), False); me = o.data
    me.polygons.foreach_set("use_smooth", [True] * len(f)); me.attributes.new("trail", "FLOAT", "POINT").data.foreach_set("value", (step(.17, .3) * .9).tolist())
    ground = lambda x, y: float(z[int(round((y + 3) / 49 * (NY - 1))) * NX + int(round((x + 21) / 42 * (NX - 1)))])
    # pines at the foot
    pine, snow = pbr("Pine", (.018, .05, .045), rough=.8), pbr("Snow", (.8, .84, .95), rough=.6)
    pv = [(0, 0), (.09, 0), (.09, .25), (.5, .25), (.2, .8), (.4, .75), (.15, 1.25), (.3, 1.2), (0, 1.9)]
    t0 = lathe("Pine", pv, pine, 9); c0 = lathe("PineCap", [(0, 1.93), (.13, 1.62), (.2, 1.42), (0, 1.5)], snow, 9)
    spots = 0
    while spots < 70:
        x, y = random.uniform(-9, 9), random.uniform(2.5, 14); d = np.hypot(tx - x, ty - y).min(); h = ground(x, y)
        if d < 1.5 or h > 1.7 or (abs(x + 1.2) < 1.6 and y < 8.5): continue
        g = random.uniform(.55, 1.05); spots += 1
        for src in (t0, c0):
            n_ = link(bpy.data.objects.new("P", src.data)); n_.location = (x, y, h - .06); n_.scale = (g, g, g * random.uniform(.95, 1.2)); n_.rotation_euler.z = x * 9
    t0.hide_render = c0.hide_render = True
    # camp: glowing tent beside the start
    sx, sy = tx[0] - 1.15, ty[0] - .1; h = ground(sx, sy) - .05; W2, L2, H2 = .62, .8, .95
    tent = pbr("Tent", (1, .3, .05), rough=.6); tb = tent.node_tree.nodes["Principled BSDF"].inputs; tb["Emission Color"].default_value = (1, .33, .06, 1); tb["Emission Strength"].default_value = .55
    te = mesh("Tent", [(-W2, -L2, 0), (W2, -L2, 0), (0, -L2, H2), (-W2, L2, 0), (W2, L2, 0), (0, L2, H2)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], tent, False); te.location = (sx, sy, h); te.rotation_euler.z = -.35
    # flag on the summit
    top = Vector((tx[-1], ty[-1], tz[-1])); fx = top + Vector((.45, .15, -.1))
    pole = lathe("Pole", [(0, 0), (.035, 0), (.035, 2.3), (0, 2.32)], pbr("Pole", (.75, .75, .8), metal=1, rough=.3), 16); pole.location = fx
    cloth = pbr("Cloth", (1, .2, .015), rough=.7); cb = cloth.node_tree.nodes["Principled BSDF"].inputs; cb["Emission Color"].default_value = (1, .3, .04, 1); cb["Emission Strength"].default_value = .12
    G = 24; fl = mesh("Flag", [(1.25 * i / G, .13 * math.sin(i / G * 7) * i / G, 1.5 + .75 * j / 8 - .1 * i / G) for j in range(9) for i in range(G + 1)], [(j * (G + 1) + i, j * (G + 1) + i + 1, (j + 1) * (G + 1) + i + 1, (j + 1) * (G + 1) + i) for j in range(8) for i in range(G)], cloth); fl.location = fx
    sun = bpy.data.lights.new("Sun", "SUN"); sun.energy = 4.6; sun.color = (1, .52, .27); sun.angle = .02; so = link(bpy.data.objects.new("Sun", sun)); so.location = (26, -4, 13); look(so, (0, 17, 4))
    cam = camera((-1.2, -17, 13.5), (-1.2, 17, 5.7), 62); bpy.context.view_layer.update()
    # sample by distance along the path, report anything the mountain hides
    pts = [Vector(p) for p in np.stack([tx, ty, tz], 1)]; run = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(pts, pts[1:])])])
    out_, hidden, dg = [], [], bpy.context.evaluated_depsgraph_get()
    for i in range(101):
        q = int(np.searchsorted(run, run[-1] * i / 100)); q = min(q, len(pts) - 1); p = Vector((tx[q], ty[q], ground(tx[q], ty[q]))); c = project(S, cam, p)
        out_.append([round(c.x * 960, 1), round((1 - c.y) * 1280, 1), round(34 / c.z, 3)])
        aim = p + Vector((0, 0, .3)); hit, loc, *_ = S.ray_cast(dg, cam.location, (aim - cam.location).normalized(), distance=(aim - cam.location).length - .15)
        if hit: hidden.append(i)
    open(f"{out}/trail.js", "w", encoding="utf8").write("// Создано blender-scenes/planner_models.py: место на тропе для каждого балла от 0 до 100 — [x, y, размер]\nconst TRAIL = " + str(out_).replace(" ", "") + ";\nif (typeof module !== 'undefined') module.exports = TRAIL;\n")
    print("TRAIL", out_[0], out_[50], out_[100], "HIDDEN", hidden); render(0)
elif what == "climber":
    # 240x300 frames: 0-11 walk cycle to the right, 12 rest, 13 summit
    from bpy_extras.object_utils import world_to_camera_view as project
    R.film_transparent = True; R.resolution_x, R.resolution_y = 240, 300; C.samples = 64
    sky([(0, (.05, .04, .1)), (.25, (.6, .27, .2)), (.45, (.22, .16, .4)), (1, (.05, .07, .22))], 1.1)
    area((4, -3, 4), (0, 0, 1), 1.6, 330, (1, .68, .42)); area((-4, -2.5, 3), (0, 0, 1), 3, 130, (.5, .62, 1)); area((-1, 4, 4), (0, 0, 1.2), 2, 200, (1, .75, .5))
    M = {k: pbr(k, c, rough=r) for k, c, r in [("Jacket", (1, .25, .025), .55), ("Trousers", (.05, .075, .17), .8), ("Boots", (.16, .07, .03), .5), ("Skin", (.82, .46, .3), .5), ("Hat", (.85, .87, .95), .9), ("Pack", (.05, .22, .36), .65), ("Mat", (.9, .62, .2), .8), ("Dark", (.02, .02, .03), .3), ("Pole", (.75, .75, .8), .3)]}
    root = link(bpy.data.objects.new("Climber", None)); root.rotation_euler.z = math.radians(16); V = Vector
    def caps(name, parts, voxel=.016):
        """Tapered capsules (a, b, ra, rb) fused into one soft piece."""
        v, f = [], []; ROW, SEG = 13, 20
        for a, b, ra, rb in parts:
            a, b = V(a), V(b); q = (b - a).to_track_quat("Z", "Y") if (b - a).length > 1e-4 else V((0, 0, 1)).to_track_quat("Z", "Y"); base = len(v)
            for i in range(ROW + 1):
                la = -math.pi / 2 + math.pi * i / ROW
                for s in range(SEG):
                    n_ = q @ V((math.cos(la) * math.cos(s * 2 * math.pi / SEG), math.cos(la) * math.sin(s * 2 * math.pi / SEG), math.sin(la))); v.append(b + n_ * rb if la > 0 else a + n_ * ra)
            f += [(base + i * SEG + s, base + i * SEG + (s + 1) % SEG, base + (i + 1) * SEG + (s + 1) % SEG, base + (i + 1) * SEG + s) for i in range(ROW) for s in range(SEG)]
        o = mesh(name, v, f, M[name]); o.parent = root
        if voxel: r = o.modifiers.new("Fuse", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.use_smooth_shade = True; sm = o.modifiers.new("Soft", "SMOOTH"); sm.iterations = 5
        return o
    def joint(a, c, l1, l2, bend):
        """Middle joint of a two-bone limb; bend = side it points to"""
        a, c = V(a), V(c); d = c - a; L = min(d.length, l1 + l2 - .002); d.normalize(); c = a + d * L; k = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
        side = V(bend) - d * V(bend).dot(d); return a + d * k + side.normalized() * math.sqrt(max(0, l1 * l1 - k * k)), c
    cam = camera((0, -10, 3.4), (0, 0, .98), 50); cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.42; bpy.context.view_layer.update()
    c = project(S, cam, V((0, 0, 0))); print("FOOT", round(c.x * 240, 1), round((1 - c.y) * 300, 1))
    for i in frames(14):
        for o in [o for o in S.objects if o.parent == root]: bpy.data.objects.remove(o)
        walk, win = i < 12, i == 13; ph = i / 12; slope = .2 if walk else 0
        bob = .025 * math.cos(ph * 4 * math.pi) if walk else 0; lean = .17 if walk else (0 if win else .05); hip = V((0, 0, (.875 if walk else .915) + bob)); up = lambda h, x=0, y=0: hip + V((x + h * lean, y, h))
        legs, boots = [], []
        for sd, off in ((-1, 0), (1, .5)):
            t = (ph + off) % 1
            if walk: fx, lift = (.31 - 1.24 * t, 0) if t < .5 else (-.31 + 1.24 * (t - .5), .17 * math.sin((t - .5) * 2 * math.pi))
            else: fx, lift = sd * .06, 0
            ank = V((fx, sd * .1, .1 + slope * fx + lift)); h0 = hip + V((0, sd * .095, 0)); kn, ank = joint(h0, ank, .42, .41, (1, 0, .1))
            legs += [(h0, kn, .115, .088), (kn, ank, .088, .07)]; pitch = -.5 * math.sin((t - .5) * 2 * math.pi) if walk and t > .5 else slope
            boots += [(ank + V((-.03, 0, -.03)), ank + V((.13, 0, -.035 + .13 * pitch)), .078, .066)]
        caps("Trousers", legs + [(hip + V((0, -.06, 0)), hip + V((0, .06, 0)), .135, .135)]); caps("Boots", boots)
        arms, hands = [], []
        for sd, off in ((-1, .5), (1, 0)):
            sh = up(.5, 0, sd * .19); sw = math.cos((ph + off) * 2 * math.pi) if walk else 0
            tgt = sh + (V((.02, sd * .3, .43)) if win else V((.2 + .17 * sw, sd * .07, -.32 + .05 * sw)) if walk else V((.1, sd * .08, -.42)))
            el, ha = joint(sh, tgt, .26, .25, (-1, sd * .3, -.4)); arms += [(sh, el, .088, .072), (el, ha, .072, .06)]; hands.append(ha)
            if sd < 0 and not win: tip = V((ha.x + (.12 * sw if walk else .1), ha.y - .06, slope * ha.x + .01)); caps("Pole", [(ha + (ha - tip).normalized() * .1, tip, .014, .01)], 0)
        caps("Jacket", [(up(.03), up(.28), .168, .175), (up(.28), up(.47), .175, .15), (up(.47, 0, -.12), up(.47, 0, .12), .1, .1), (up(.56), up(.6), .095, .085)] + arms)
        caps("Dark", [(h, h, .068, .068) for h in hands], 0)
        head = up(.77, .03); caps("Skin", [(head, head, .165, .165), (head + V((.16, 0, -.015)), head + V((.17, 0, -.015)), .034, .03)])
        caps("Hat", [(head + V((-.045, 0, .085)), head + V((-.05, 0, .1)), .152, .14), (head + V((-.075, 0, .255)), head + V((-.075, 0, .255)), .055, .055)])
        for sd in (-1, 1): e = head + V((.145, sd * .068, .012)); caps("Dark", [(e, e, .02, .02)], 0)
        caps("Pack", [(up(.12, -.27, -.08), up(.44, -.27, -.08), .11, .1), (up(.12, -.27, .08), up(.44, -.27, .08), .11, .1), (up(.16, -.37), up(.27, -.37), .075, .075)] )
        caps("Mat", [(up(.6, -.27, -.2), up(.6, -.27, .2), .075, .075)], 0)
        render(i)
elif what == "spheres":
    # 8 icons, 320x320 each, in the order of SPHERES in logic.js: home body mind money work love family rest
    studio(); bpy.data.objects.remove(bpy.data.objects["Plinth"]); R.resolution_x = R.resolution_y = 320; C.samples = 96
    camera((0, -8.4, 3.5), (0, 0, 1), 112); rad = math.radians
    area((1.5, -6, 3), (0, 0, 1), 3, 110, (1, .85, .75))
    def glow(m, c, k): b = m.node_tree.nodes["Principled BSDF"].inputs; b["Emission Color"].default_value = (*c, 1); b["Emission Strength"].default_value = k; return m
    orange, cream, dark, navy = pbr("Orange", (1, .24, .025), rough=.38, coat=.5), pbr("Cream", (.86, .74, .6), rough=.6), pbr("Dark", (.045, .045, .085), rough=.35, coat=.4), pbr("Navy", (.05, .16, .42), rough=.4, coat=.4)
    gold, steel, brown = pbr("Gold", (1, .56, .1), metal=1, rough=.27), pbr("Steel", (.8, .8, .86), metal=1, rough=.22), pbr("Brown", (.3, .1, .035), rough=.45, coat=.3)
    skin, red, sand, white = pbr("Skin", (.86, .5, .33), rough=.5), pbr("Red", (.95, .03, .06), rough=.2, coat=1), pbr("Sand", (.9, .6, .3), rough=.9), pbr("White", (.9, .88, .86), rough=.45, coat=.3)
    lamp = glow(pbr("Lamp", (1, .7, .3), rough=.3), (1, .5, .12), 3)
    def soft(o, bev):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); b = o.modifiers.new("Bevel", "BEVEL"); b.width = bev; b.segments = 5; b.harden_normals = True; return o
    def prism(outline, y0, y1, m, bev=.03):
        """Extrude an (x, z) outline along y"""
        n = len(outline); return soft(mesh("Prism", [(x, y, z) for y in (y0, y1) for x, z in outline], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)], m, False), bev)
    def box(w, d, h, at, m, bev=.03, ry=0):
        o = prism([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], -d / 2, d / 2, m, bev); o.location = at; o.rotation_euler.y = ry; return o
    def tube(pts, r, m):
        c = bpy.data.curves.new("Tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True; c.materials.append(m)
        sp = c.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        sp.use_smooth = True; return link(bpy.data.objects.new("Tube", c))
    ball = lambda r, at, m, sq=1: (lambda o: (setattr(o, "location", at), o)[1])(lathe("Ball", [(r * math.sin(a * math.pi / 32), -r * sq * math.cos(a * math.pi / 32)) for a in range(33)], m, 64))
    def stripes(o, second, n, seg):
        o.data.materials.append(second); o.data.polygons.foreach_set("material_index", [(i % seg) * n // seg % 2 for i in range(len(o.data.polygons))]); return o

    def home():
        prism([(-.62, 0), (.62, 0), (.62, .74), (0, 1.3), (-.62, .74)], -.52, .52, cream); t = math.atan2(.56, .62)
        for sd in (-1, 1): box(1.06, 1.3, .11, (sd * (.46 * math.cos(t) + .055 * math.sin(t)), 0, 1.3 - .46 * math.sin(t) + .055 * math.cos(t)), orange, .035, sd * t)
        box(.2, .2, .55, (.36, .2, 1.28), brown, .02); box(.27, .27, .08, (.36, .2, 1.57), dark, .02)
        box(.3, .06, .5, (-.24, -.53, .25), brown, .02); ball(.025, (-.15, -.575, .25), gold)
        for x, y, w, d in ((.27, -.525, .3, .04), (.625, -.02, .04, .38)): box(w + (.09 if d < .1 else 0), d, .39, (x, y, .43), white, .015); box(w if d < .1 else .06, d + .02 if d < .1 else .3, .3, (x, y, .43), lamp, .01)
        return 1.66, -28, 0
    def body():
        disc = lambda r, w: [(0, -w), (r - .06, -w), (r - .018, -w + .018), (r, -w + .06), (r, w - .06), (r - .018, w - .018), (r - .06, w), (0, w)]
        for x, r, w, m in ((-.86, .4, .1, dark), (-.62, .6, .13, orange), (.62, .6, .13, orange), (.86, .4, .1, dark), (-1, .13, .06, steel), (1, .13, .06, steel)): o = lathe("Disc", disc(r, w), m); o.location.x = x; o.rotation_euler.y = math.pi / 2
        o = lathe("Bar", [(0, -.6), (.085, -.6), (.085, -.3), (.105, 0), (.085, .3), (.085, .6), (0, .6)], steel); o.rotation_euler.y = math.pi / 2
        return 0, 32, -24
    def mind():
        bulb = glow(pbr("Bulb", (1, .72, .3), rough=.12, trans=.55, coat=1), (1, .46, .08), .75)
        lathe("Bulb", [(0, .5), (.25, .5), (.27, .62), (.34, .78), (.5, 1), (.6, 1.2), (.635, 1.4), (.6, 1.62), (.49, 1.81), (.34, 1.94), (.17, 2.01), (0, 2.03)], bulb).modifiers.new("S", "SUBSURF").render_levels = 2
        lathe("Screw", [(0, .02), (.1, .02), (.15, .1), (.25, .13)] + [(.27 + .022 * math.cos(a * math.pi / 4), .14 + .4 * a / 40) for a in range(41)] + [(.24, .56), (0, .56)], steel)
        tube([(-.1, 0, .6), (-.17, 0, 1.15), (-.1, 0, 1.36), (-.05, 0, 1.18), (0, 0, 1.38), (.05, 0, 1.18), (.1, 0, 1.36), (.17, 0, 1.15), (.1, 0, .6)], .022, glow(pbr("Wire", (1, .8, .5)), (1, .75, .4), 14))
        return 2.05, 0, 14
    def money():
        for k, (x, y, z) in enumerate([(-.3, .3, 0), (-.27, .28, .125), (-.33, .32, .25), (-.29, .29, .375), (-.31, .31, .5)]): c, _ = coin(f"C{k}", gold); c.scale = (.66,) * 3; c.location = (x, y, z); c.rotation_euler.z = k * 1.3
        c, _ = coin("Lean", gold); c.scale = (.7,) * 3; c.location = (.34, -.52, .69); c.rotation_euler = (rad(74), 0, rad(16))
        return 1.4, 0, 0
    def work():
        box(1.7, .5, 1.12, (0, 0, .56), brown, .1); box(1.72, .53, .5, (0, 0, .9), orange, .1); box(1.73, .54, .05, (0, 0, .64), dark, .012)
        tube([(-.32, 0, 1.12), (-.32, 0, 1.26), (-.29, 0, 1.34), (-.21, 0, 1.38), (.21, 0, 1.38), (.29, 0, 1.34), (.32, 0, 1.26), (.32, 0, 1.12)], .055, dark)
        for x in (-.45, .45): box(.2, .06, .26, (x, -.27, .66), gold, .025); box(.1, .05, .08, (x, -.3, .6), dark, .012)
        return 1.42, -26, 0
    def love():
        P = [(16 * math.sin(t) ** 3 / 17, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t) + 2.5) / 17) for t in (k * math.pi / 60 for k in range(120))]; v, f = [], []
        for j in range(33):
            a = -math.pi / 2 + math.pi * j / 32; q = max(.002, math.cos(a)) ** .8; v += [(x * q, .5 * math.sin(a), z * q) for x, z in P]
        o = mesh("Heart", v, [(j * 120 + k, j * 120 + (k + 1) % 120, (j + 1) * 120 + (k + 1) % 120, (j + 1) * 120 + k) for j in range(32) for k in range(120)] + [tuple(range(119, -1, -1)), tuple(range(32 * 120, 33 * 120))], red); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        m = o.modifiers.new("Fuse", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .025; m.use_smooth_shade = True; o.modifiers.new("Soft", "SMOOTH").iterations = 45; return 0, -22, 0
    def family():
        for x, y, g, coat, hair in ((-.42, .15, 1, navy, dark), (.42, .15, .93, orange, brown), (.02, -.4, .6, pbr("Mint", (.1, .55, .42), rough=.4, coat=.4), brown)):
            parts = [lathe("Torso", [(0, 0), (.3, 0), (.345, .03), (.355, .1), (.33, .4), (.27, .72), (.19, .9), (.1, .98), (0, 1)], coat), ball(.27, (0, 0, 1.2), skin), ball(.285, (0, .045, 1.245), hair)]
            parts += [ball(.03, (sd * .095, -.255, 1.2), dark) for sd in (-1, 1)]
            for o in parts: o.location = [g * q for q in o.location]; o.location.x += x; o.location.y += y; o.scale = (g,) * 3
        return 1.5, 0, 0
    def chill():
        lathe("Sand", [(0, 0), (.98, 0), (1, .03), (.86, .1), (.5, .2), (0, .25)], sand); d = Vector((-.25, 0, 1)).normalized(); foot = Vector((.12, .1, .1))
        tube([tuple(foot), tuple(foot + d * 1.75)], .035, white); seg = 128
        o = stripes(lathe("Shade", [(0, .52)] + [(.98 * math.sin(a * math.pi / 40), .5 * math.cos(a * math.pi / 40)) for a in range(1, 19)] + [(.95 * math.sin(a * math.pi / 40), .47 * math.cos(a * math.pi / 40)) for a in range(18, 0, -1)] + [(0, .47)], orange, seg), white, 10, seg)
        o.location = foot + d * 1.22; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); ball(.05, foot + d * 1.77, gold)
        b = stripes(ball(.2, (.52, -.42, .3), navy), white, 8, 64); b.rotation_euler = (.5, .4, 0); return 1.56, 0, 0
    for i in frames(8):
        for o in [o for o in S.objects if o.type in ("MESH", "CURVE", "EMPTY")]: bpy.data.objects.remove(o)
        h, rz, ry = [home, body, mind, money, work, love, family, chill][i]()
        root = link(bpy.data.objects.new("Icon", None))
        for o in S.objects:
            if o.type in ("MESH", "CURVE") and not o.parent: o.parent = root; o.location.z -= h / 2
        root.location.z = 1; root.rotation_euler = (0, rad(ry), rad(rz)); render(i)
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{what}.blend")
