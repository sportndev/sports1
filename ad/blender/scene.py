"""Procedural Blender scene for the breakfast-bowl ad.

Usage: python3 scene.py OUT_DIR [frames...]   (no frames = render all)
Env: RES_PCT (default 100), SAMPLES (default 48)
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, Euler, noise

OUT = sys.argv[1]
FRAMES = [int(f) for f in sys.argv[2:]]
FPS, DUR = 24, 10.0
NF = int(FPS * DUR)
random.seed(11)
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- materials
def mat(name, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    for k, v in kw.items():
        p.inputs[k].default_value = v
    return m, nt, p

def add_noise_color(nt, p, c1, c2, scale, detail=6):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = c1 + (1,)
    r.color_ramp.elements[1].color = c2 + (1,)
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], p.inputs["Base Color"])
    return n

def add_bump(nt, p, scale, strength, detail=8, dist=0.0005):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], p.inputs["Normal"])

# linen: deep crimson with woven micro bump + sheen
M_LINEN, nt, p = mat("linen", **{"Roughness": 0.85, "Sheen Weight": 0.6, "Sheen Roughness": 0.4})
p.inputs["Sheen Tint"].default_value = (1.0, 0.55, 0.6, 1)
add_noise_color(nt, p, (0.16, 0.004, 0.016), (0.26, 0.010, 0.030), 40)
tc = nt.nodes.new("ShaderNodeTexCoord")
w1 = nt.nodes.new("ShaderNodeTexWave"); w1.inputs["Scale"].default_value = 900
w1.inputs["Distortion"].default_value = 2
bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value = 0.25
bmp.inputs["Distance"].default_value = 0.0003
nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])
nt.links.new(w1.outputs["Fac"], bmp.inputs["Height"])
nt.links.new(bmp.outputs["Normal"], p.inputs["Normal"])

M_KRAFT, nt, p = mat("kraft", **{"Roughness": 0.78})
add_noise_color(nt, p, (0.50, 0.33, 0.18), (0.64, 0.46, 0.28), 300, 10)
add_bump(nt, p, 600, 0.15)

M_YOG, nt, p = mat("yogurt", **{"Base Color": (0.92, 0.90, 0.86, 1), "Roughness": 0.32,
                                "Subsurface Weight": 0.6, "Subsurface Scale": 0.004})
add_bump(nt, p, 60, 0.2, 4, 0.001)

M_ARIL, nt, p = mat("aril", **{"Base Color": (0.50, 0.008, 0.03, 1), "Roughness": 0.06,
                               "Transmission Weight": 0.55, "IOR": 1.38,
                               "Subsurface Weight": 0.3, "Subsurface Scale": 0.002,
                               "Coat Weight": 0.6, "Coat Roughness": 0.03})
p.inputs["Subsurface Radius"].default_value = (1.0, 0.1, 0.1)

M_SKIN, nt, p = mat("apple_skin", **{"Roughness": 0.25, "Coat Weight": 0.4})
add_noise_color(nt, p, (0.30, 0.008, 0.012), (0.58, 0.06, 0.03), 180, 4)
M_FLESH, nt, p = mat("apple_flesh", **{"Base Color": (0.72, 0.58, 0.34, 1), "Roughness": 0.35,
                                       "Subsurface Weight": 0.5, "Subsurface Scale": 0.003})
add_bump(nt, p, 400, 0.12)

M_GRAN, nt, p = mat("granola", **{"Roughness": 0.8})
add_noise_color(nt, p, (0.20, 0.10, 0.03), (0.48, 0.29, 0.09), 700, 8)
add_bump(nt, p, 900, 0.5)
M_CHOC, nt, p = mat("choc", **{"Roughness": 0.55})
add_noise_color(nt, p, (0.035, 0.018, 0.012), (0.10, 0.055, 0.035), 800)
add_bump(nt, p, 1200, 0.6)
M_SEED, nt, p = mat("pumpkin", **{"Roughness": 0.5})
add_noise_color(nt, p, (0.14, 0.22, 0.06), (0.36, 0.44, 0.18), 400)

# ---------------------------------------------------------------- set
def link(ob):
    sc.collection.objects.link(ob)
    return ob

bpy.ops.mesh.primitive_plane_add(size=1.4)
linen = bpy.context.active_object
linen.data.materials.append(M_LINEN)
md = linen.modifiers.new("sub", "SUBSURF"); md.subdivision_type = "SIMPLE"
md.levels = md.render_levels = 8
tex = bpy.data.textures.new("folds", "CLOUDS"); tex.noise_scale = 0.05; tex.noise_depth = 4
md = linen.modifiers.new("disp", "DISPLACE"); md.texture = tex; md.strength = 0.016
md.texture_coords = "GLOBAL"
bpy.ops.object.shade_smooth()

# bowl (tapered, open top, rolled rim)
BOT_R, TOP_R, BH = 0.066, 0.088, 0.068
bpy.ops.mesh.primitive_cone_add(vertices=128, radius1=BOT_R, radius2=TOP_R, depth=BH,
                                location=(0, 0, BH / 2 + 0.006))
bowl = bpy.context.active_object
bm = bmesh.new(); bm.from_mesh(bowl.data)
top = max(bm.faces, key=lambda f: f.calc_center_median().z)
bmesh.ops.delete(bm, geom=[top], context="FACES_ONLY")
bm.to_mesh(bowl.data); bm.free()
md = bowl.modifiers.new("sol", "SOLIDIFY"); md.thickness = 0.0022
md = bowl.modifiers.new("bev", "BEVEL"); md.width = 0.0008; md.segments = 2
bpy.ops.object.shade_smooth()
bowl.data.materials.append(M_KRAFT)
bpy.ops.mesh.primitive_torus_add(major_radius=TOP_R, minor_radius=0.0022,
                                 major_segments=128, minor_segments=12,
                                 location=(0, 0, BH + 0.006))
bpy.ops.object.shade_smooth()
bpy.context.active_object.data.materials.append(M_KRAFT)

YZ = 0.054  # yogurt surface height
r_at = BOT_R + (TOP_R - BOT_R) * (YZ - 0.006) / BH - 0.0025
bpy.ops.mesh.primitive_circle_add(vertices=128, radius=r_at, fill_type="NGON", location=(0, 0, YZ))
yog = bpy.context.active_object
md = yog.modifiers.new("sub", "SUBSURF"); md.subdivision_type = "SIMPLE"; md.levels = md.render_levels = 6
t2 = bpy.data.textures.new("yog", "CLOUDS"); t2.noise_scale = 0.02
md = yog.modifiers.new("disp", "DISPLACE"); md.texture = t2; md.strength = 0.0015; md.direction = "Z"
md.texture_coords = "GLOBAL"
bpy.ops.object.shade_smooth()
yog.data.materials.append(M_YOG)

# ---------------------------------------------------------------- ingredient meshes
def jitter(ob, amt, scale):
    for v in ob.data.vertices:
        n = noise.noise(v.co * scale + Vector((random.random() * 50,) * 3))
        v.co += v.normal * n * amt

def proto(kind, i):
    if kind == "aril":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.0042)
        ob = bpy.context.active_object
        ob.scale = (0.85, 0.8 + random.random() * 0.1, 1.2)
        bpy.ops.object.transform_apply(scale=True)
        jitter(ob, 0.0009, 300)
        ob.data.materials.append(M_ARIL)
    elif kind == "apple":
        bm = bmesh.new()
        a = math.radians(14 + random.random() * 6)
        ro, ri, th = 0.030, 0.016, 0.010 + random.random() * 0.004
        pts = [(ri * math.cos(-a * 0.6), ri * math.sin(-a * 0.6))]
        for k in range(13):
            ang = -a + 2 * a * k / 12
            pts.append((ro * math.cos(ang), ro * math.sin(ang)))
        pts.append((ri * math.cos(a * 0.6), ri * math.sin(a * 0.6)))
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
        f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, verts=[e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)],
                            vec=(0, 0, th))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("apple"); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("apple", me); link(ob)
        me.materials.append(M_FLESH); me.materials.append(M_SKIN)
        for poly in me.polygons:
            c = poly.center
            if abs(poly.normal.z) < 0.5 and math.hypot(c.x, c.y) > ro * 0.9:
                poly.material_index = 1
        md = ob.modifiers.new("bev", "BEVEL"); md.width = 0.0012; md.segments = 3
        md.limit_method = "ANGLE"
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = md.render_levels = 1
        ob.data.shade_smooth()
        return ob
    elif kind == "gran":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.0045 + random.random() * 0.003)
        ob = bpy.context.active_object
        ob.scale = (1, 0.7 + random.random() * 0.5, 0.6 + random.random() * 0.3)
        bpy.ops.object.transform_apply(scale=True)
        jitter(ob, 0.0028, 280)
        ob.data.materials.append(M_GRAN)
    elif kind == "oat":
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.0035, depth=0.0008)
        ob = bpy.context.active_object
        ob.scale = (1, 0.7, 1); bpy.ops.object.transform_apply(scale=True)
        jitter(ob, 0.0005, 500)
        ob.data.materials.append(M_GRAN)
    elif kind == "choc":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.0032 + random.random() * 0.0016)
        ob = bpy.context.active_object
        jitter(ob, 0.0012, 500)
        ob.data.materials.append(M_CHOC)
    elif kind == "seed":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0065)
        ob = bpy.context.active_object
        ob.scale = (1, 0.55, 0.22); bpy.ops.object.transform_apply(scale=True)
        ob.data.materials.append(M_SEED)
    bpy.ops.object.shade_smooth()
    return ob

protos = {k: [proto(k, i) for i in range(n)] for k, n in
          dict(aril=8, apple=6, gran=8, oat=4, choc=6, seed=3).items()}
for lst in protos.values():
    for ob in lst:
        ob.hide_render = True; ob.location = (0, 0, -5)

# ---------------------------------------------------------------- layout
D = Vector((-0.87, -0.48)).normalized()      # stripe direction
N = Vector((D.y, -D.x))                      # points to apple side (upper-left)
RIN = r_at - 0.004

def sample(vmin, vmax, rmax=RIN):
    while True:
        p = Vector((random.uniform(-rmax, rmax), random.uniform(-rmax, rmax)))
        if p.length < rmax and vmin <= p.dot(N) < vmax:
            return p

items = []
def add(kind, xy, z, rot, t0, fall=0.55):
    src = random.choice(protos[kind])
    ob = src.copy(); link(ob)
    ob.hide_render = False
    start = Vector((xy.x + random.uniform(-0.02, 0.02), xy.y + random.uniform(-0.02, 0.02),
                    z + 0.22 + random.random() * 0.1))
    spin = Euler([random.uniform(-6, 6) for _ in range(3)])
    items.append(dict(ob=ob, rest=Vector((xy.x, xy.y, z)), rot=Euler(rot), start=start,
                      spin=spin, t0=t0, fall=fall))

def rnd_rot(): return [random.uniform(0, 6.28) for _ in range(3)]

# pomegranate (lower right) — piled
for i in range(300):
    p = sample(-1, -0.006)
    items_z = YZ + 0.004 + random.random() * 0.009
    add("aril", p, items_z, rnd_rot(), 0.2 + 2.2 * i / 300 + random.random() * 0.2)
# apples fanned along the top/left rim, flesh up, skin facing outward
k = 0
for row, (rr, n, a0, a1) in enumerate([(0.044, 10, 40, 215), (0.030, 6, 75, 185)]):
    for j in range(n):
        ang = math.radians(a0 + (a1 - a0) * (j + random.random() * 0.3) / n)
        p = Vector((rr * math.cos(ang), rr * math.sin(ang)))
        tilt = random.uniform(0.45, 0.7)
        add("apple", p, YZ + 0.006 + row * 0.004 + random.random() * 0.002,
            (random.uniform(-0.3, 0.3), -tilt, ang), 2.3 + 1.5 * k / 15 + random.random() * 0.1, 0.6)
        k += 1
# granola stripe
for i in range(120):
    p = sample(0.014, 0.042)
    add("gran", p, YZ + 0.004 + random.random() * 0.006, rnd_rot(), 3.5 + 1.7 * i / 120)
for i in range(40):
    p = sample(0.008, 0.045)
    add("oat", p, YZ + 0.007 + random.random() * 0.006, (random.uniform(-0.5, 0.5),
        random.uniform(-0.5, 0.5), random.uniform(0, 6.3)), 3.7 + 1.7 * i / 40)
for i in range(14):
    p = sample(-0.004, 0.04)
    add("seed", p, YZ + 0.01 + random.random() * 0.004, (random.uniform(-0.4, 0.4),
        random.uniform(-0.4, 0.4), random.uniform(0, 6.3)), 3.8 + 1.8 * i / 14)
# chocolate crisp stripe
for i in range(220):
    p = sample(-0.008, 0.016)
    add("choc", p, YZ + 0.003 + random.random() * 0.006, rnd_rot(), 4.1 + 1.8 * i / 220)

def smooth(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)

def place(t):
    for it in items:
        ob, u = it["ob"], (t - it["t0"]) / it["fall"]
        if u < 0:
            ob.hide_render = True; continue
        ob.hide_render = False
        if u < 1:
            g = u * u                                   # gravity
            pos = it["start"].lerp(it["rest"], g)
            pos.z = it["start"].z + (it["rest"].z - it["start"].z) * g
            pos.xy = it["start"].xy.lerp(it["rest"].xy, smooth(u))
            ob.location = pos
            r = it["rot"]; s = it["spin"]
            ob.rotation_euler = Euler([r[i] + s[i] * (1 - u) for i in range(3)])
        else:
            tb = (u - 1) * it["fall"]
            bounce = 0.003 * abs(math.sin(tb * 18)) * math.exp(-tb * 12)
            ob.location = it["rest"] + Vector((0, 0, bounce))
            ob.rotation_euler = it["rot"]

# ---------------------------------------------------------------- camera
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 50
cam_d.sensor_fit = "VERTICAL"; cam_d.sensor_height = 24
cam_d.dof.use_dof = True
cam = bpy.data.objects.new("cam", cam_d); link(cam); sc.camera = cam
# keys: t, target(x,y,z), dist, elevation, azimuth, f-stop
KEYS = [
    (0.0, (0.030, -0.030, 0.06), 0.17, 22, -40, 2.8),
    (2.6, (0.020, -0.018, 0.06), 0.30, 34, -55, 4.0),
    (6.0, (0.004, -0.002, 0.055), 0.50, 66, -80, 8.0),
    (10.0, (0.0, 0.0, 0.05), 0.74, 89.5, -90, 11.0),
]
def cam_at(t):
    for a, b in zip(KEYS, KEYS[1:]):
        if t <= b[0]: break
    u = smooth((t - a[0]) / (b[0] - a[0]))
    lerp = lambda x, y: x + (y - x) * u
    tgt = Vector([lerp(a[1][i], b[1][i]) for i in range(3)])
    d, el, az, fs = (lerp(a[i], b[i]) for i in range(2, 6))
    el, az = math.radians(el), math.radians(az)
    pos = tgt + d * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    # subtle handheld breathing
    pos += Vector((0.0012 * math.sin(t * 1.3), 0.001 * math.sin(t * 1.7 + 1), 0.0008 * math.sin(t * 2.1)))
    cam.location = pos
    fwd = (tgt - pos).normalized()
    up = Vector((0, 0, 1)) if el < math.radians(89) else Vector((0, 1, 0))
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    cam_d.dof.focus_distance = (tgt - pos).length
    cam_d.dof.aperture_fstop = fs

# ---------------------------------------------------------------- light & world
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); link(sun)
sun.data.energy = 3.2; sun.data.angle = math.radians(6); sun.data.color = (1.0, 0.86, 0.70)
sun.rotation_euler = Euler((math.radians(48), math.radians(-28), math.radians(-30)))
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA")); link(fill)
fill.data.size = 0.6; fill.data.energy = 18; fill.data.color = (0.9, 0.93, 1.0)
fill.location = (0.45, 0.35, 0.5)
fill.rotation_euler = (Vector((0, 0, 0.05)) - fill.location).to_track_quat("-Z", "Y").to_euler()
rim = bpy.data.objects.new("rim", bpy.data.lights.new("rim", "AREA")); link(rim)
rim.data.size = 0.3; rim.data.energy = 10; rim.data.color = (1.0, 0.8, 0.65)
rim.location = (-0.1, 0.5, 0.25)
rim.rotation_euler = (Vector((0, 0, 0.05)) - rim.location).to_track_quat("-Z", "Y").to_euler()
world = bpy.data.worlds.new("w"); sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.42, 0.36, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

# ---------------------------------------------------------------- render settings
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = int(os.environ.get("SAMPLES", 48))
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 1.0
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.resolution_percentage = int(os.environ.get("RES_PCT", 100))
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.2
sc.render.image_settings.file_format = "PNG"

for f in (FRAMES or range(NF)):
    path = os.path.join(OUT, f"f{f:04d}.png")
    if not FRAMES and os.path.exists(path):
        continue
    t = f / FPS
    place(t); cam_at(t)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("frame", f, flush=True)
