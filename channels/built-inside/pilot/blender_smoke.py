"""Built Inside look pilot: Blender smoke test (12 Dec 2026). Procedural gear train, brushed metal, three-point light,
150-frame 1920x1080 orbit. Run: blender -b --python blender_smoke.py -- --engine eevee|cycles --out DIR [--probe]
Logs JSON lines to OUT/smoke-<engine>.log.jsonl (seconds per frame, renderer string, device)."""
import sys, os, math, time, json
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
ENGINE = arg("--engine", "eevee")
OUT = arg("--out", "/tmp/smoke")
PROBE = "--probe" in argv
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"smoke-{ENGINE}.log.jsonl"), "a")
def log(**k):
    k["t"] = round(time.time(), 2)
    LOG.write(json.dumps(k) + "\n"); LOG.flush()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
M = 0.1            # module: pitch radius = M*N/2
PRESS = math.radians(20)
THICK = 0.25

def inv(a): return math.tan(a) - a

def gear_outline(N, m=M):
    r = m * N / 2; rb = r * math.cos(PRESS); ra = r + m; rr = max(r - 1.25 * m, 0.02)
    half_p = math.pi / (2 * N) - 0.012            # a little backlash
    pts = []
    for k in range(N):
        c = 2 * math.pi * k / N
        rs = max(rb, rr)
        rhos = [rs + (ra - rs) * i / 6 for i in range(7)]
        def theta(rho):
            phi = math.acos(min(1.0, rb / rho))
            return half_p - (inv(phi) - inv(math.acos(rb / r)))
        right = [(rho, c - theta(rho)) for rho in rhos]
        left = [(rho, c + theta(rho)) for rho in reversed(rhos)]
        flank = right + left
        # root arc to the next tooth
        nxt = 2 * math.pi * (k + 1) / N - theta(rs)
        a0 = flank[-1][1]
        steps = 3
        root = [(rr if rr < rs else rs, a0 + (nxt - a0) * (i / steps)) for i in range(1, steps)]
        pts += flank + root
    return [Vector((rho * math.cos(a), rho * math.sin(a), 0)) for rho, a in pts]

def make_gear(name, N, mat, thick=THICK, hub=True):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in gear_outline(N)]
    f = bm.faces.new(vs)
    if f.normal.z < 0: f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    vv = [e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, thick), verts=vv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = 0.008; bv.segments = 2; bv.limit_method = "ANGLE"
    for p in ob.data.polygons: p.use_smooth = False
    return ob

def cyl(name, r, h, loc, mat, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=(loc[0], loc[1], loc[2] + h / 2))
    ob = bpy.context.active_object; ob.name = name; ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = 0.006; bv.segments = 2
    return ob

def metal(name, color, rough, aniso=0.5, brush=300.0, bump=0.15):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    try: bsdf.inputs["Anisotropic"].default_value = aniso
    except Exception: pass
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (brush, brush * 0.02, brush)      # long streaks along local y
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = max(0.05, rough - 0.12); ramp.inputs["To Max"].default_value = rough + 0.12
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"]); nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m

steel = metal("steel", (0.78, 0.80, 0.83), 0.32)
brass = metal("brass", (0.90, 0.68, 0.30), 0.30)
dark = metal("darksteel", (0.30, 0.32, 0.35), 0.38, bump=0.1)
plate_m = metal("plate", (0.55, 0.57, 0.60), 0.45, brush=120, bump=0.25)

# base plate and axles
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.0, 0, -0.1)); plate = bpy.context.active_object
plate.scale = (6.6, 3.4, 0.2); plate.name = "plate"; plate.data.materials.append(plate_m)
bv = plate.modifiers.new("bevel", "BEVEL"); bv.width = 0.03; bv.segments = 3
Z2 = 0.30
gA = make_gear("gearA", 24, steel); gA.location = (0, 0, 0)
gB = make_gear("gearB", 16, brass); gB.location = (2.0, 0, 0)
gP = make_gear("pinion", 8, steel, thick=THICK); gP.location = (2.0, 0, Z2)
gC = make_gear("gearC", 32, brass); gC.location = (4.0, 0, Z2)
cyl("axleA", 0.07, 0.75, (0, 0, 0), dark); cyl("axleB", 0.07, 0.95, (2.0, 0, 0), dark); cyl("axleC", 0.07, 0.75, (4.0, 0, 0), dark)
cyl("hubA", 0.2, 0.32, (0, 0, 0), dark); cyl("hubB", 0.18, 0.32, (2.0, 0, 0), dark); cyl("hubC", 0.22, 0.62, (4.0, 0, 0), dark)
cyl("collarB", 0.12, 0.05, (2.0, 0, Z2 + THICK), dark); cyl("capA", 0.1, 0.05, (0, 0, 0.55), steel); cyl("capB", 0.1, 0.05, (2.0, 0, 0.75), steel)
cyl("capC", 0.1, 0.05, (4.0, 0, 0.55), steel)

# kinematics: phases so a tooth meets a gap on the centre line
phB = math.pi + math.pi / 16
phC = math.pi + math.pi / 32
NF = 1 if PROBE else 150
scene.frame_start, scene.frame_end = 1, 150
TH = math.radians(180)       # gear A turns half a turn over the clip
def spin(ob, ph, a1):
    ob.rotation_euler[2] = ph; ob.keyframe_insert("rotation_euler", index=2, frame=1)
    ob.rotation_euler[2] = ph + a1; ob.keyframe_insert("rotation_euler", index=2, frame=150)
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
spin(gA, 0, TH)
spin(gB, phB, -TH * 24 / 16)
spin(gP, 0, -TH * 24 / 16)
spin(gC, phC, TH * 24 / 16 * 8 / 32)
scene.frame_set(1); bpy.context.view_layer.update()
for ob in bpy.data.objects:
    if ob.name.startswith(("hubA", "axleA", "capA")): ob.parent = gA; ob.matrix_parent_inverse = gA.matrix_world.inverted()
for ob in bpy.data.objects:
    if ob.name.startswith(("hubB", "axleB", "capB", "collarB")): ob.parent = gB; ob.matrix_parent_inverse = gB.matrix_world.inverted()
    if ob.name.startswith(("hubC", "axleC", "capC")): ob.parent = gC; ob.matrix_parent_inverse = gC.matrix_world.inverted()

# world: dark gradient so metal has something to reflect, plus softbox cards
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeMapRange")
cr = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Z"], cr.inputs["Fac"])
cr.color_ramp.elements[0].color = (0.01, 0.012, 0.018, 1); cr.color_ramp.elements[1].color = (0.18, 0.2, 0.24, 1)
nt.links.new(cr.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.9

def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    ob = bpy.data.objects.new(name, l); scene.collection.objects.link(ob); ob.location = loc
    d = Vector((2.0, 0, 0.2)) - Vector(loc); ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob
area("key", (-2.5, -5.0, 5.5), 4.0, 900, (1.0, 0.95, 0.88))
area("fill", (8.0, -4.0, 3.0), 5.0, 280, (0.8, 0.88, 1.0))
area("rim", (2.0, 6.0, 4.0), 3.0, 700, (1.0, 1.0, 1.0))

def card(name, loc, scale, strength):      # emissive softbox visible only in reflections
    bpy.ops.mesh.primitive_plane_add(location=loc); ob = bpy.context.active_object; ob.name = name; ob.scale = scale
    d = Vector((2.0, 0, 0.2)) - Vector(loc); ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new(name); m.use_nodes = True; e = m.node_tree.nodes["Principled BSDF"]
    e.inputs["Emission Color"].default_value = (1, 1, 1, 1); e.inputs["Emission Strength"].default_value = strength
    e.inputs["Base Color"].default_value = (0, 0, 0, 1)
    ob.data.materials.append(m); ob.visible_camera = False; ob.visible_shadow = False
card("softbox1", (-5, 4, 4), (2.5, 1.0, 1), 6.0); card("softbox2", (9, 3, 2.5), (2.5, 0.8, 1), 4.0); card("softbox3", (2, -7, 6), (3.0, 0.8, 1), 5.0)

# camera orbit around the train
bpy.ops.object.empty_add(location=(2.0, 0, 0.25)); piv = bpy.context.active_object; piv.name = "pivot"
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 50; cam = bpy.data.objects.new("cam", cam_d); scene.collection.objects.link(cam)
cam.location = (2.0 + 0, -7.6, 3.9); cam.parent = piv
tt = cam.constraints.new("TRACK_TO"); tt.target = piv; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"
scene.camera = cam
piv.rotation_euler[2] = math.radians(-35); piv.keyframe_insert("rotation_euler", index=2, frame=1)
piv.rotation_euler[2] = math.radians(-35 + 110); piv.keyframe_insert("rotation_euler", index=2, frame=150)
for fc in piv.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = "BEZIER"

# render settings
r = scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, 100, 30
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
import gpu
renderer = ""
try: renderer = gpu.platform.renderer_get()
except Exception: pass
if ENGINE == "eevee":
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    ee = scene.eevee; ee.taa_render_samples = 64
    for k, v in (("use_raytracing", True), ("use_shadows", True)):
        try: setattr(ee, k, v)
        except Exception: pass
    device = "eevee/" + renderer
else:
    scene.render.engine = "CYCLES"; cy = scene.cycles
    cy.samples = 64; cy.use_denoising = True; cy.denoiser = "OPTIX"; cy.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    names = []
    for d in prefs.devices:
        d.use = d.type in ("OPTIX",) or d.type == "CUDA" and False
        if d.use: names.append(d.name)
    device = "cycles-optix/" + ",".join(names)
log(event="setup", engine=scene.render.engine, device=device, renderer=renderer, blender=bpy.app.version_string, probe=PROBE)

# stills first when probing; else animation with per-frame timing
stamps = {}
def pre(sc, *a): stamps["t"] = time.time()
def post(sc, *a): log(event="frame", frame=sc.frame_current, s=round(time.time() - stamps["t"], 3))
bpy.app.handlers.render_pre.append(pre); bpy.app.handlers.render_post.append(post)
t0 = time.time()
if PROBE:
    scene.frame_set(1); r.image_settings.file_format = "PNG"; r.filepath = os.path.join(OUT, f"probe-{ENGINE}.png")
    bpy.ops.render.render(write_still=True)
else:
    r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.ffmpeg_preset = "GOOD"
    r.filepath = os.path.join(OUT, f"gear-train-{ENGINE}.mp4")
    bpy.ops.render.render(animation=True)
    bpy.app.handlers.render_pre.remove(pre); bpy.app.handlers.render_post.remove(post)
    r.image_settings.file_format = "PNG"
    for f in (1, 75, 150):
        scene.frame_set(f); r.filepath = os.path.join(OUT, f"frame-{ENGINE}-{f:03d}.png")
        bpy.ops.render.render(write_still=True)
log(event="done", total_s=round(time.time() - t0, 1))
