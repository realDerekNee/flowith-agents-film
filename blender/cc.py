# Blender plates for the Claude Code / Codex film (cc-film/SCRIPT.md). One world: the canvas (cards in the XZ plane at y = 0)
# hangs inside the rotunda of cloud Macs, whose middle (the Mac this run gets) is at y = 9.5. Once that Mac wakes, rings spread from it across the floor, one a bar.
#   blender -b -P cc.py -- <shot> <outdir> [test f1,f2,...]      shots: hook cards dive site light plug out pond room
#   env: SAMPLES (32), RES (1920x1080), FRAMES (a-b: part of a shot), MB (1: motion blur), DEVICE (GPU|CPU). Metal on a Mac, OptiX elsewhere
import bpy, math, os, sys, random, bmesh
from types import SimpleNamespace
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOT = argv[0] if argv else "light"; OUT = argv[1] if len(argv) > 1 else "/tmp/cc-" + SHOT
TEST = argv[3] if len(argv) > 3 and argv[2] == "test" else None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TEX = f"{ROOT}/cc-film/tex"
if os.environ.get("FRAMES") and all(os.path.exists(f"{OUT}/{f:04d}.png") for f in range(int(os.environ["FRAMES"].split("-")[0]), int(os.environ["FRAMES"].split("-")[1]) + 1)): sys.exit(0)   # another worker has already rendered this part of the shot

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
KIND = "METAL" if sys.platform == "darwin" else "OPTIX"
prefs.compute_device_type = KIND; prefs.get_devices()
for d in prefs.devices: d.use = d.type == KIND
sc.cycles.device = os.environ.get("DEVICE", "GPU")
sc.cycles.samples = int(os.environ.get("SAMPLES", "32")); sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"   # the same denoiser on every machine
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 6; sc.cycles.glossy_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 12
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03 if sc.cycles.samples < 96 else 0.008   # a final render takes the denoiser only what little noise is left
sc.cycles.sample_clamp_indirect = 8.0; sc.cycles.denoising_prefilter = "ACCURATE"
FPS = int(os.environ.get("FPS", "60"))   # the film runs at 60: every plate is drawn twice as often as it is animated (a frame on each half of a scene frame), so nothing steps
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = map(int, os.environ.get("RES", "1920x1080").split("x"))
sc.render.use_motion_blur = os.environ.get("MB", "1") == "1"; sc.render.motion_blur_shutter = 0.48; sc.render.motion_blur_position = "START"; sc.render.fps = 30   # a half-open shutter: every move and every ring is smeared a little, which is what makes them feel smooth
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = os.environ.get("LOOK", "AgX - Medium High Contrast")
except Exception: pass
sc.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0

CORAL, TEAL = (1.0, 0.42, 0.26), (0.2, 0.84, 1.0)
COOL, STEEL = (0.9, 0.94, 1.0), (0.78, 0.84, 0.96)   # the rotunda is lit in one family of cool greys; coral is kept for what is running
lerp = lambda a, b, u: a + (b - a) * u
cl = lambda u: max(0.0, min(1.0, u))
sm = lambda u: cl(u) ** 2 * (3 - 2 * cl(u))
def sm5(u): u = cl(u); return u * u * u * (u * (u * 6 - 15) + 10)
expo = lambda u: 1 - 2 ** (-10 * cl(u)) if u < 1 else 1.0
pr = lambda f, a, b: cl((f - a) / (b - a))

# ───────── materials ─────────
def plain(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        if k in b.inputs: b.inputs[k].default_value = v
    return m
def screen(name, image, emis=1.0):   # an emissive UI surface under a glossy coat; alpha from the image
    m = plain(name, **{"Base Color": (0.012, 0.012, 0.014, 1), "Roughness": 0.2, "Coat Weight": 0.4, "Coat Roughness": 0.06, "Emission Strength": emis})
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = image; tx.extension = "CLIP"
    nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    return m
IMAGES = {}
def img(name):
    if name not in IMAGES: IMAGES[name] = bpy.data.images.load(name if name.startswith("/") else f"{TEX}/{name}")
    return IMAGES[name]
BACK = plain("back", **{"Base Color": (0.01, 0.01, 0.012, 1), "Roughness": 0.16, "Coat Weight": 0.5})
FRAME = plain("frame", **{"Base Color": (0.03, 0.03, 0.034, 1), "Roughness": 0.22, "Metallic": 1.0})   # anodised edge around every card
FLOOR = plain("floor", **{"Base Color": (0.34, 0.36, 0.4, 1), "Roughness": 0.3, "Specular IOR Level": 0.6})   # pale satin, a breath of lavender
def worn(m, scale, rough, tint=0.0):   # a real floor is never even: large soft patches where it is a little glossier or duller (rough = the range), and its colour drifts by tint
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 3.0; nz.inputs["Roughness"].default_value = 0.55; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7; mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rough
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    if tint and not b.inputs["Base Color"].is_linked:
        c = b.inputs["Base Color"].default_value; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(nz.outputs["Fac"], mx.inputs[0])
        mx.inputs[6].default_value = tuple(v * (1 - tint) for v in c[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, v * (1 + tint)) for v in c[:3]) + (1,); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m
worn(FLOOR, 0.35, (0.24, 0.36), 0.02)
GLASS = plain("cover", **{"Base Color": (0.97, 0.985, 1.0, 1), "Roughness": 0.02, "Transmission Weight": 1.0, "IOR": 1.5, "Coat Weight": 0.8, "Coat Roughness": 0.01})
FIBRE = plain("fibre", **{"Base Color": (0.2, 0.6, 0.6, 1), "Emission Color": (0.25, 0.78, 0.74, 1), "Emission Strength": 0.5})
PULSE = plain("pulse", **{"Emission Color": (0.8, 1.0, 0.95, 1), "Emission Strength": 8.0})

def link(o, parent=None):
    sc.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; return link(o, parent)
def plane(name, w_, h_, loc, material, uv=(0, 0, 1, 1), parent=None):   # in the XZ plane, facing -Y; uv = (u0, v0, u1, v1)
    me = bpy.data.meshes.new(name); bm = bmesh.new(); u0, v0, u1, v1 = uv
    vs = [bm.verts.new(p) for p in ((-w_ / 2, 0, -h_ / 2), (w_ / 2, 0, -h_ / 2), (w_ / 2, 0, h_ / 2), (-w_ / 2, 0, h_ / 2))]
    f = bm.faces.new(vs); lay = bm.loops.layers.uv.new()
    for lp, c in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[lay].uv = c
    bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); o.location = loc; return link(o, parent)
def box(name, size, loc, material, bevel=0.0, parent=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); o.location = loc; link(o, parent)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 5
        for p in me.polygons: p.use_smooth = True
    return o
def rbox(name, w_, h_, d, r, loc, material, parent=None, bevel=0.0):   # a rounded-rectangle slab in the XZ plane, depth d along Y
    me = bpy.data.meshes.new(name); bm = bmesh.new(); pts = []; n = 12; r = min(r, w_ / 2 - 1e-4, h_ / 2 - 1e-4)
    for cx, cz, a0 in ((w_ / 2 - r, h_ / 2 - r, 0), (-(w_ / 2 - r), h_ / 2 - r, 90), (-(w_ / 2 - r), -(h_ / 2 - r), 180), (w_ / 2 - r, -(h_ / 2 - r), 270)):
        for k in range(n + 1): a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    fr = [bm.verts.new((x, -d / 2, z)) for x, z in pts]; bk = [bm.verts.new((x, d / 2, z)) for x, z in pts]; N = len(pts)
    bm.faces.new(fr[::-1]); bm.faces.new(bk)
    for i in range(N): bm.faces.new((fr[i], fr[(i + 1) % N], bk[(i + 1) % N], bk[i])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); o.location = loc; link(o, parent)
    if bevel: md = o.modifiers.new("bevel", "BEVEL"); md.width = bevel; md.segments = 4; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50)
    return o
def cyl(name, r0, r1, h, loc, material, segs=32, parent=None, cap=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=cap, segments=segs, radius1=r0, radius2=r1, depth=h)
    bm.to_mesh(me); bm.free(); me.materials.append(material)
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    o = bpy.data.objects.new(name, me); o.location = loc; return link(o, parent)
def area(name, loc, size, energy, rot, color=(1, 1, 1), visible=False):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot; o.visible_camera = visible; o.visible_volume_scatter = False; return link(o)   # only the beams light the haze

def glass(name, front=0.05, frost=0.15, rim=0.008, uneven=0.05, absorb=0.8):   # real glass, as frosted glass is made: the front face glossy, so the room is reflected in it, softly, and the reflections slide over the
    m = plain(name, **{"Base Color": (0.97, 0.98, 1.0, 1), "Transmission Weight": 1.0, "IOR": 1.5})   # card as the camera moves; the back face frosted, so what lies behind shows through soft; the bevel polished, breaking into sharp light and
    # dark instead of a drawn outline; the frost a touch uneven; a cyan-green in the body that only the long paths through the edge pick up
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N, L = nt.nodes.new, nt.links.new
    def op(o, a, c=0.0):
        n = N("ShaderNodeMath"); n.operation = o
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sp.inputs[0])
    nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    fr = N("ShaderNodeMix"); fr.data_type = "FLOAT"; L(op("LESS_THAN", sp.outputs["Y"], -0.9), fr.inputs["Factor"]); fr.inputs["A"].default_value = rim; fr.inputs["B"].default_value = front   # the front face (toward the camera, -Y) or the bevel
    bk = N("ShaderNodeMix"); bk.data_type = "FLOAT"; L(op("GREATER_THAN", sp.outputs["Y"], 0.9), bk.inputs["Factor"]); L(fr.outputs["Result"], bk.inputs["A"])   # the back face, frosted
    L(op("MULTIPLY", op("ADD", op("MULTIPLY", op("SUBTRACT", nz.outputs["Fac"], 0.5), 2 * uneven), 1.0), frost), bk.inputs["B"]); L(bk.outputs["Result"], b.inputs["Roughness"])
    va = N("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.78, 0.93, 0.9, 1); va.inputs["Density"].default_value = absorb; L(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m
LIQUID = glass("liquid")
def face(name, image, emis):   # what sits on the glass: it gives light and takes none — no gloss of its own, so the glass stays the only surface
    m = plain(name, **{"Base Color": (0, 0, 0, 1), "Roughness": 1.0, "Specular IOR Level": 0.0, "Emission Strength": emis})
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = image; tx.extension = "CLIP"; tx.interpolation = "Cubic"
    nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); fwd = nt.nodes.new("ShaderNodeMath"); fwd.operation = "SUBTRACT"; fwd.inputs[0].default_value = 1.0; nt.links.new(geo.outputs["Backfacing"], fwd.inputs[1])
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY"; nt.links.new(tx.outputs["Alpha"], a.inputs[0]); nt.links.new(fwd.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], b.inputs["Alpha"])   # seen from the front only: from behind (as the glass reflects it) it is clear, so the type has no ghost in the glass
    dim = nt.nodes.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"; dim.inputs[0].default_value = 1.0; dim.inputs[7].default_value = (0.2, 0.2, 0.2, 1)   # the picture in the albedo too, dimly: the denoiser sees the type and keeps it sharp
    nt.links.new(tx.outputs["Color"], dim.inputs[6]); nt.links.new(dim.outputs[2], b.inputs["Base Color"]); return m
CARDS = []   # every card surface made, for light meant for the cards alone
def silver(energy):   # a band of light high on the far wall that only the Macs' reflections see: in a dimmed room their lids and edges still read as silver aluminium
    o = area("sheen", (0, AY + 17, 6.5), (36, 5), energy, (math.radians(-80), 0, 0), COOL); o.visible_diffuse = o.visible_transmission = False
    return lit_only(o, [m for m in bpy.data.objects if m.parent and m.parent.name == "macs"])   # on the Macs alone: the cabinets never show it
def unlit(light_obj, objs):   # light linking the other way: this light reaches everything but these (a sweep over the Macs that leaves no hard bar in the glass)
    c = bpy.data.collections.new(light_obj.name + "-not")
    for o in objs: c.objects.link(o)
    light_obj.light_linking.receiver_collection = c
    for co in c.collection_objects: co.light_linking.link_state = "EXCLUDE"
    return light_obj
def lit_only(light_obj, objs):   # light linking: this light reaches these objects and nothing else (a rim on the subject that never whitens the room behind)
    c = bpy.data.collections.new(light_obj.name + "-only")
    for o in objs: c.objects.link(o)
    light_obj.light_linking.receiver_collection = c; return light_obj
class Card:
    """A canvas card in Liquid Glass: a thick slab of glass with softly rounded edges, and on its face what sits on the glass (the texture); `root` moves all of it."""
    def __init__(s, name, tex, x, z, w_, y=0.0, emis=1.3, r=44 / 760):   # r = corner radius / width, as in the texture
        im = img(tex); s.w, s.h = w_, w_ * im.size[1] / im.size[0]; s.x, s.y, s.z = x, y, z; R = r * w_; T = 0.14 * w_ / 3
        s.root = empty("c-" + name, (x, y, z))
        plane(name, s.w, s.h, (0, -T / 2 - 0.002, 0), face(name, im, emis), parent=s.root)
        g = rbox(name + "-g", s.w, s.h, T, R, (0, 0, 0), LIQUID, s.root); CARDS.append(g); md = g.modifiers.new("edge", "BEVEL"); md.width = T * 0.45; md.segments = 8; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50); md.profile = 0.5
    def p(s, u=0.0, v=0.0, d=0.0): return Vector((s.x + u * s.w, s.y + d, s.z + v * s.h))

def fibre(p0, p1, grow=None, phase=0):   # a teal bezier between two cards; grow = (f0, f1) draws it in
    cu = bpy.data.curves.new("e", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.008; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(1); q0, q1 = sp.bezier_points; k = max(0.5, (p1.x - p0.x) * 0.5)
    q0.co, q1.co = p0, p1
    for q in (q0, q1): q.handle_left_type = q.handle_right_type = "FREE"
    q0.handle_left, q0.handle_right, q1.handle_left, q1.handle_right = p0 - Vector((k, 0, 0)), p0 + Vector((k, 0, 0)), p1 - Vector((k, 0, 0)), p1 + Vector((k, 0, 0))
    ob = link(bpy.data.objects.new("e", cu)); cu.materials.append(FIBRE)
    me = bpy.data.meshes.new("pu"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.028); bm.to_mesh(me); bm.free(); me.materials.append(PULSE)
    pu = link(bpy.data.objects.new("pu", me)); con = pu.constraints.new("FOLLOW_PATH"); con.target = ob; con.use_fixed_location = True
    f0 = grow[1] if grow else 1
    for k_ in range(14):   # the pulse loops along the fibre
        for f, v in ((f0 + phase + k_ * 36, 0.0), (f0 + phase + k_ * 36 + 35, 1.0)): con.offset_factor = v; con.keyframe_insert("offset_factor", frame=f)
    if grow:
        for f, v in ((grow[0], 0.0), (grow[1], 1.0)): cu.bevel_factor_end = v; cu.keyframe_insert("bevel_factor_end", frame=f)
        for f, v in ((grow[1] - 1, 0.0), (grow[1], 1.0)): pu.scale = (v,) * 3; pu.keyframe_insert("scale", frame=f)
    return ob

# ───────── the rotunda of cloud Macs: a round field of Mac minis on a pale satin floor, a ring of GPU cabinets round it, one soft pool of light from the raft overhead ─────────
ALU = plain("alu", **{"Base Color": (0.66, 0.68, 0.71, 1), "Metallic": 1.0, "Roughness": 0.3})   # Mac mini silver: bright bead-blasted aluminium, a breath of blue
def blasted(m, scale=4200.0, bump=0.07):   # the bead-blast: a fine grain in the surface, there only where the lens is near enough to resolve it (so it never shimmers far off)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = 2.0; nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    cam_ = nt.nodes.new("ShaderNodeCameraData"); near = nt.nodes.new("ShaderNodeMapRange"); near.interpolation_type = "SMOOTHSTEP"
    for k, v in (("From Min", 2.0), ("From Max", 9.0), ("To Min", bump), ("To Max", 0.0)): near.inputs[k].default_value = v
    nt.links.new(cam_.outputs["View Distance"], near.inputs["Value"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(near.outputs["Result"], bp.inputs["Strength"]); nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return m
blasted(ALU)   # silver-blue anodised aluminium, satin, never quite even
PORT = plain("port", **{"Base Color": (0.006, 0.006, 0.007, 1), "Roughness": 0.4})
LED = plain("led", **{"Base Color": (0, 0, 0, 1), "Emission Color": (0.9, 0.95, 1.0, 1), "Emission Strength": 6.0})
M_LIVE = plain("live", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.24, 0.07, 1), "Emission Strength": 6.0})
def logo_mat():   # the mark on the lid: polished to a mirror, inlaid in the blasted aluminium
    m = plain("logo", **{"Base Color": (0.05, 0.05, 0.055, 1), "Metallic": 1.0, "Roughness": 0.03}); nt = m.node_tree   # a dark mirror against the bright blasted lid, as the real one reads — even with the raft overhead in it
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img("apple.png"); tx.extension = "CLIP"; tx.interpolation = "Cubic"
    nt.links.new(tx.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"]); return m
AX, AY = 0.0, 9.5      # the Mac this run gets: the middle of the rotunda
MAC_D, DISC = 1.9, 9   # the Macs' spacing, and how many stand out from the running one every way
BAR = 30 * 240 / 144.56   # a bar of the song, in frames: on every downbeat a ring leaves the running Mac
RING = 5 * MAC_D          # the distance from one ring to the next: a long, slow swell
first = lambda bar: 1 + (5 - bar) * BAR   # the frame the first ring leaves, in a plate that starts on that bar of the film: the Mac wakes on bar 5
def bake(o):   # apply modifiers once, so every copy is a plain instance
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o
def skin(name, hx, hy, R, prof, material, n=28):   # one continuous shell: rounded-rectangle rings (inset d at height z, for d, z in prof), capped
    def ring(bm, d, z):
        r = R - d; out = []
        for cx, cy, a0 in ((hx - d - r, hy - d - r, 0), (-(hx - d - r), hy - d - r, 90), (-(hx - d - r), -(hy - d - r), 180), (hx - d - r, -(hy - d - r), 270)):
            for k in range(n + 1): a = math.radians(a0 + 90 * k / n); out.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
        return out
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = [ring(bm, d, z) for d, z in prof]; M = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(M): bm.faces.new((a[k], a[(k + 1) % M], b[(k + 1) % M], b[k]))
    bm.faces.new(rings[-1]); bm.faces.new(rings[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(material)
    return link(bpy.data.objects.new(name, me))
def prism(pts, lo, hi, axis="Z"):   # a cutter: the outline pts extruded from lo to hi along an axis
    me = bpy.data.meshes.new("cut"); bm = bmesh.new(); P = {"Z": lambda u, v, w: (u, v, w), "Y": lambda u, v, w: (u, w, v), "X": lambda u, v, w: (w, u, v)}[axis]
    a = [bm.verts.new(P(u, v, lo)) for u, v in pts]; b = [bm.verts.new(P(u, v, hi)) for u, v in pts]; n = len(pts)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return link(bpy.data.objects.new("cut", me))
def carve(body, cutters, mats, pick):   # boolean the cutters out, then: smooth everywhere, crisp where surfaces break, pick(face) -> material index
    for c in cutters: md = body.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"; md.object = c
    bpy.context.view_layer.update(); bake(body)
    for c in cutters: bpy.data.objects.remove(c, do_unlink=True)
    body.data.materials.clear()   # the boolean leaves an empty slot behind; indices are assigned after the slots exist
    for m in mats: body.data.materials.append(m)
    bm = bmesh.new(); bm.from_mesh(body.data)
    for f in bm.faces: f.smooth = True; f.material_index = pick(f.calc_center_median(), f.normal)
    for e in bm.edges: e.smooth = len(e.link_faces) != 2 or e.calc_face_angle(0) < math.radians(35)
    bm.to_mesh(body.data); bm.free(); return body
circle = lambda cx, cy, r, n=96: [(cx + r * math.cos(k / n * math.tau), cy + r * math.sin(k / n * math.tau)) for k in range(n)]
def stadium(cx, cy, w_, h_, n=12):
    r = h_ / 2; return [(cx + sx * (w_ / 2 - r) + r * math.cos(math.radians(a0 + 180 * k / n)), cy + r * math.sin(math.radians(a0 + 180 * k / n))) for sx, a0 in ((1, -90), (-1, 90)) for k in range(n + 1)]
def mini(root):   # a Mac mini as the children of root, 8× life size so it holds the frame: 1.0 × 1.0 × 0.36 on a 0.03 foot, corner radius 0.2
    H0, H1, RB, RT = 0.03, 0.39, 0.012, 0.026
    # a small radius under the body, straight sides, a soft radius into the lid
    prof = [(RB * (1 - math.sin(a)), H0 + RB * (1 - math.cos(a))) for a in (math.radians(90 * k / 5) for k in range(6))]
    prof += [(RT * (1 - math.cos(a)), H1 - RT + RT * math.sin(a)) for a in (math.radians(90 * k / 10) for k in range(11))]
    body = skin("body", 0.5, 0.5, 0.2, prof, ALU)
    # the ports are cut into the front face (all on its flat, |x| < 0.3): two USB-C slots and the headphone jack; their walls are dark
    carve(body, [prism(stadium(x, 0.2, w_, h_), -0.56, -0.47, "Y") for x, w_, h_ in ((-0.2, 0.068, 0.022), (-0.09, 0.068, 0.022), (0.015, 0.03, 0.03))], [ALU, PORT],
          lambda c, n: int(c.y > -0.4995 and abs(c.z - 0.2) < 0.02 and abs(c.x + 0.09) < 0.16)).parent = root
    cyl("foot", 0.41, 0.41, 0.03, (0, 0, 0.015), PORT, 64, root)
    lg = plane("logo", 0.3, 0.3, (0, 0, 0.3906), logo_mat(), parent=root); lg.rotation_euler = (math.radians(-90), 0, 0); lg.visible_shadow = False
    l = cyl("led", 0.0055, 0.0055, 0.001, (0.25, -0.5003, 0.2), LED, 16, root); l.rotation_euler = (math.radians(90), 0, 0)   # a pin-prick of light, flush with the face
def sway(x, y, still=()):   # how much a point of the floor rides the rings: not at all under the running Mac, at the cabinets' feet, or inside a `still` circle (x, y, radius)
    r = math.hypot(x - AX, y - AY); w = sm((r - 0.8) / 3.2) * (1 - sm((r - 18.6) / 2.6))
    for cx, cy, rr in still: w *= sm((math.hypot(x - cx, y - cy) - rr) / 1.6)
    return w
SWELL = lambda bar: sm((bar - 20) / 4) * (1 - sm((bar - 31) / 3))   # how high the rings run at a bar of the film: still until the build before the chorus, full through it, still again after
def ripple(o, start, height=0.5, bar=None, n=600):   # rings spreading from the running Mac like a pond's, one leaving it every bar (the first at frame `start`); bar = the film's bar this shot starts on: their height follows SWELL
    md = o.modifiers.new("ripple", "WAVE"); md.use_x = md.use_y = md.use_cyclic = True; md.start_position_x, md.start_position_y = AX, AY; md.vertex_group = "sway"
    md.width = RING / 2; md.narrowness = 1.66 / md.width; md.speed = RING / BAR; md.time_offset = start; md.height = height
    if bar is not None:
        for f in range(1, n + 1, 4): md.height = height * SWELL(bar + (f - 1) / BAR); md.keyframe_insert("height", frame=f)
def field(still=()):   # the Macs: one square of an unseen mesh under each, and a Mac standing on every square — so when the mesh rides a ring, each Mac lifts and tilts with the floor beneath it
    me = bpy.data.meshes.new("macs"); bm = bmesh.new(); dv = bm.verts.layers.deform.verify()
    for j in range(-DISC, DISC + 1):
        for i in range(-DISC, DISC + 1):
            x, y = AX + i * MAC_D, AY + j * MAC_D
            if math.hypot(i, j) > DISC + 0.6 or any(math.hypot(x - cx, y - cy) < rr + 0.6 for cx, cy, rr in still): continue
            vs = [bm.verts.new((x + dx, y + dy, 0)) for dx, dy in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
            for v in vs: v[dv][0] = sway(v.co.x, v.co.y, still)
            bm.faces.new(vs)
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new("macs", me)); o.vertex_groups.new(name="sway")
    o.instance_type = "FACES"; o.show_instancer_for_render = o.show_instancer_for_viewport = False; mini(o); return o
def floor(still=()):   # the floor: a disc fine enough along its radius to carry the rings
    me = bpy.data.meshes.new("floor"); bm = bmesh.new(); dv = bm.verts.layers.deform.verify(); N = 256
    radii = [0.14 * k for k in range(1, 161)] + [24.5]; hub = bm.verts.new((AX, AY, 0)); hub[dv][0] = 0.0; loops = []
    for r in radii:
        loops.append([bm.verts.new((AX + r * math.cos(j * math.tau / N), AY + r * math.sin(j * math.tau / N), 0)) for j in range(N)])
        for v in loops[-1]: v[dv][0] = sway(v.co.x, v.co.y, still)
    for j in range(N): bm.faces.new((hub, loops[0][j - 1], loops[0][j])).smooth = True
    for a, b in zip(loops, loops[1:]):
        for j in range(N): bm.faces.new((a[j - 1], b[j - 1], b[j], a[j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(FLOOR)
    o = link(bpy.data.objects.new("floor", me)); o.vertex_groups.new(name="sway"); return o

# ───────── the GPU: RTX PRO 6000, after NVIDIA's product shot — an X of dark metal between two fields of fins. Built in millimetres, scaled like the Macs (8× life) ─────────
MM = 1 / 127
GL, GH, GT = 304.0, 137.0, 40.0   # length, height, thickness
def metal(name, color, rough, **kw): return plain(name, **{"Base Color": (*color, 1), "Metallic": 1.0, "Roughness": rough, **kw})
def fillet(pts, radii, n=8):   # a polygon with each corner rounded
    out = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        P, A, B = Vector(p), Vector(pts[i - 1]), Vector(pts[(i + 1) % len(pts)]); v1, v2 = (A - P).normalized(), (B - P).normalized(); half = v1.angle(v2) / 2
        c = P + (v1 + v2).normalized() * (r / math.sin(half)); t1, t2 = P + v1 * (r / math.tan(half)), P + v2 * (r / math.tan(half))
        a1, a2 = math.atan2(t1.y - c.y, t1.x - c.x), math.atan2(t2.y - c.y, t2.x - c.x); d = (a2 - a1 + math.pi) % math.tau - math.pi
        out += [(c.x + r * math.cos(a1 + d * k / n), c.y + r * math.sin(a1 + d * k / n)) for k in range(n + 1)]
    return out
def decal(name, tex, width, loc, normal, up, parent, color=(0.8, 0.82, 0.85), emis=0.0):   # an image-shaped metal inlay facing `normal`: alpha from the texture
    im = img(tex); m = metal(name, color, 0.28, **{"Emission Color": (*color, 1), "Emission Strength": emis}); nt = m.node_tree
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = im; tx.extension = "CLIP"; tx.interpolation = "Cubic"; nt.links.new(tx.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
    o = plane(name, width, width * im.size[1] / im.size[0], loc, m, parent=parent); o.visible_shadow = False
    Y, Z = -Vector(normal), Vector(up); o.rotation_euler = Matrix((Y.cross(Z), Y, Z)).transposed().to_euler(); return o
def slabs(name, mat, boxes, bevel=0.0):   # many boxes ((size), (centre)) as one mesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for (sx_, sy_, sz_), (cx, cy, cz) in boxes:
        for v in bmesh.ops.create_cube(bm, size=1)["verts"]: v.co = Vector((cx + v.co.x * sx_, cy + v.co.y * sy_, cz + v.co.z * sz_))
    bm.to_mesh(me); bm.free(); me.materials.append(mat); o = link(bpy.data.objects.new(name, me))
    if bevel: md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3; md.limit_method = "ANGLE"
    return o
def gpu():   # both faces (±Z): the X between two fields of fins, split by a hairline seam; +Y edge: a recessed panel with the name, vents and socket, and the NVIDIA mark; −Y edge: the connector
    SHELL = metal("gpu-shell", (0.11, 0.114, 0.122), 0.34); FIN = metal("gpu-fin", (0.014, 0.014, 0.016), 0.45); STEEL_ = metal("gpu-steel", (0.5, 0.51, 0.53), 0.3)
    DARK = plain("gpu-dark", **{"Base Color": (0.004, 0.004, 0.005, 1), "Roughness": 0.4}); INSET = metal("gpu-inset", (0.07, 0.072, 0.078), 0.42)
    CHAMP = (0.78, 0.66, 0.47)   # the champagne of the marks
    root = empty("gpu"); root.scale = (MM, MM, MM); kid = lambda o: (setattr(o, "parent", root), o)[1]
    X0, Y0, XA, TIP, RO = GL / 2 - 6.5, GH / 2 - 6.5, 50.0, 6.0, 13.5   # the fin fields: out to X0, Y0 with the shell's own corner; the X's arms reach ±XA on the long edges and close to ±TIP at the centre
    well = lambda sx, g=0.0: fillet([(sx * x, y) for x, y in ((X0 + g, -Y0 - g), (XA - 1.4 * g, -Y0 - g), (TIP - 1.2 * g, 0), (XA - 1.4 * g, Y0 + g), (X0 + g, Y0 + g))][::sx], (RO + g, 7, 5, 7, RO + g)[::sx])
    # the shell: one soft-edged casting with generous corners; everything else is cut out of it
    RF = 3.5; prof = [(RF * (1 - math.sin(a)), -GT / 2 + RF * (1 - math.cos(a))) for a in (math.radians(90 * k / 8) for k in range(9))]
    prof += [(RF * (1 - math.cos(a)), GT / 2 - RF + RF * math.sin(a)) for a in (math.radians(90 * k / 8) for k in range(9))]
    body = skin("gpu-body", GL / 2, GH / 2, RO + 6.5, prof, SHELL, n=24)   # cut in world millimetres, parented after
    rect = lambda a0, a1, b0, b1: [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    side = lambda outline, depth: prism(outline, GH / 2 - depth, GH / 2 + 5, "Y")
    cuts = [prism(well(sx), -30, 30) for sx in (-1, 1)] + [prism(well(sx, 1.7), z0, z1) for sx in (-1, 1) for z0, z1 in ((GT / 2 - 0.9, 30), (-30, -GT / 2 + 0.9))]            # fields, with a stepped rim
    cuts += [prism(rect(-0.25, 0.25, -GH / 2 - 2, GH / 2 + 2), z0, z1) for z0, z1 in ((GT / 2 - 0.3, 30), (-30, -GT / 2 + 0.3))]                                                  # the seam across each face…
    cuts += [side(rect(-0.25, 0.25, -GT / 2 - 2, GT / 2 + 2), 0.3), prism(rect(-0.25, 0.25, -GT / 2 - 2, GT / 2 + 2), -GH / 2 - 5, -GH / 2 + 0.3, "Y")]                              # …and round both edges
    cuts += [side(fillet([(-96, -14.5), (38, -14.5), (46, 14.5), (-88, 14.5)], (2.5,) * 4), 0.8), side(rect(8, 30, -9, 1), 9), side(rect(-84, -18, -4.6, -2.8), 3.6), side(rect(-84, -18, -9.2, -7.4), 3.6)]   # panel, socket, vents
    carve(body, cuts, [SHELL, INSET, DARK], lambda c, n: (2 if c.y < GH / 2 - 1.2 else 1) if (64.0 < c.y < GH / 2 - 0.05 and -97 < c.x < 47 and abs(c.z) < 15) or (59.3 < c.y < 64.1 and 7.9 < c.x < 30.1 and -9.1 < c.z < 1.1) else 0)
    kid(body)
    # the fins: real blades across the card, a hair below the rim, with a dark plate between the two faces
    blades = [((2 * X0, 2 * Y0, 2), (0, 0, 0))]; k = 0
    while (x := TIP + 0.9 + k * 1.5) < X0 - 0.6:
        k += 1; e = X0 - x; yl = Y0 * min(1, (x - TIP) / (XA - TIP)) - 0.5
        if e < RO: yl = min(yl, Y0 - RO + math.sqrt(max(RO ** 2 - (RO - e) ** 2, 0)) - 0.4)
        if yl > 0.6: blades += [((0.5, 2 * yl, GT - 2.6), (sx * x, 0, 0)) for sx in (-1, 1)]
    kid(slabs("gpu-fins", FIN, blades))
    # the marks, in champagne
    decal("gpu-name", "gpu-pro6000.png", 56, (-50, GH / 2 - 0.74, 6.2), (0, 1, 0), (0, 0, 1), root, CHAMP); decal("gpu-nvidia", "gpu-nvidia.png", 42, (98, GH / 2 + 0.06, 0), (0, 1, 0), (0, 0, 1), root, CHAMP)
    # the bracket, and the edge connector that makes it a card you plug in
    kid(slabs("gpu-bracket", STEEL_, [((1.2, 124, 38.5), (-GL / 2 - 0.6, -2, 0)), ((11, 1.2, 38.5), (-GL / 2 - 5.5, 59.4, 0))]))
    kid(slabs("gpu-ports", DARK, [((0.5, w_, 5.2), (-GL / 2 - 1.3, y, -6)) for y, w_ in ((-36, 16.5), (-14, 16.5), (8, 16.5), (30, 15.2))]))
    GOLD = plain("gpu-gold", **{"Roughness": 0.3}); nt = GOLD.node_tree; b = nt.nodes["Principled BSDF"]   # contacts: gold fingers on dark board
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    def op(kind, a, v):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = kind; nt.links.new(a, n.inputs[0])
        if isinstance(v, (int, float)): n.inputs[1].default_value = v
        else: nt.links.new(v, n.inputs[1])
        return n.outputs[0]
    pin = op("MULTIPLY", op("LESS_THAN", op("FRACT", sp.outputs["X"], 0), 0.62), op("LESS_THAN", sp.outputs["Y"], 2.2))
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.01, 0.012, 0.012, 1); mx.inputs[7].default_value = (0.95, 0.66, 0.24, 1)
    nt.links.new(pin, mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); nt.links.new(pin, b.inputs["Metallic"])
    kid(box("gpu-pcie", (89, 9, 1.6), (-GL / 2 + 36 + 44.5, -GH / 2 - 4.5, -7), GOLD, 0))
    return root
def as_lib(root, name):   # keep one object tree in a collection of its own; every copy in the scene is an instance of it
    c = bpy.data.collections.new(name)
    for o in [root] + list(root.children_recursive): sc.collection.objects.unlink(o); c.objects.link(o)
    return c
def place(lib, loc, M=Matrix.Identity(3), scale=1.0):
    e = empty("inst", loc); e.instance_type = "COLLECTION"; e.instance_collection = lib; e.rotation_euler = M.to_euler(); e.scale = (scale,) * 3; return e
# ───────── the ring of GPU cabinets, and the room. Every card lies on its own sled, name edge to the room, and slides out like a drawer ─────────
RACK = metal("rack", (0.06, 0.063, 0.07), 0.4); RACK_BACK = metal("rack-back", (0.03, 0.031, 0.035), 0.55)
STATUS = plain("status", **{"Base Color": (0, 0, 0, 1), "Emission Color": (0.8, 0.88, 1.0, 1), "Emission Strength": 5.0})
GS = 0.82   # the cabinets are drawn at the cards' true size, then set a little smaller than life against the Macs
CABW, PITCH, TIERS, Z0, DEPTH = 2.9 * GS, 0.56 * GS, 24, 0.95 * GS, 1.5 * GS   # cabinet width along the wall, sled pitch, sleds per cabinet, height of the first, cabinet depth
WALL_H = Z0 + TIERS * PITCH + 0.5 * GS
def sled_lib():   # the card on a slim tray with a front lip and a status light
    r = gpu(); kid = lambda o: (setattr(o, "parent", r), o)[1]
    kid(slabs("sled", RACK, [((GL + 8, GH + 9, 2.5), (0, -0.5, -GT / 2 - 4)), ((GL + 8, 3.2, 8), (0, GH / 2 + 5.4, -GT / 2 - 1.5))], 0.6))
    kid(slabs("sled-led", STATUS, [((9, 0.5, 1.2), (GL / 2 - 12, GH / 2 + 7.05, -GT / 2 - 1.5))]))
    return as_lib(r, "lib-sled")
def ring(name, mat, items, bevel=0.0):   # many boxes as one mesh: (size, centre, angle) — each box, and its centre, turned about Z by its angle; centre = (out from the axis, along the face, up)
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for (sx_, sy_, sz_), (cx, cy, cz), a in items:
        c, s_ = math.cos(a), math.sin(a)
        for v in bmesh.ops.create_cube(bm, size=1)["verts"]: x, y = cx + v.co.x * sx_, cy + v.co.y * sy_; v.co = Vector((x * c - y * s_, x * s_ + y * c, cz + v.co.z * sz_))
    bm.to_mesh(me); bm.free(); me.materials.append(mat); o = link(bpy.data.objects.new(name, me))
    if bevel: md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"
    return o
def lathe(name, mat, outlines, segs=256, arc=None):   # closed outlines [(radius, height), …] turned about Z (or only through arc = (from, to)), as one mesh: round, and crisp where an outline turns a corner
    a0, a1 = arc or (0, math.tau); n = segs + 1 if arc else segs
    me = bpy.data.meshes.new(name); bm = bmesh.new(); cs = [(math.cos(a0 + (a1 - a0) * j / segs), math.sin(a0 + (a1 - a0) * j / segs)) for j in range(n)]
    for pts in outlines:
        loops = [[bm.verts.new((r * c, r * s_, z)) for c, s_ in cs] for r, z in pts]
        for a, b in zip(loops, loops[1:] + loops[:1]):
            for j in range(1 if arc else 0, n): bm.faces.new((a[j], a[j - 1], b[j - 1], b[j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges: e.smooth = e.calc_face_angle(0) < math.radians(35)
    bm.to_mesh(me); bm.free(); me.materials.append(mat); return link(bpy.data.objects.new(name, me))
band = lambda r0, r1, z0, z1: [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]   # an outline for lathe: a ring of rectangular section
def gpu_ring(lib, n, centre, drawn=None, door=()):   # n cabinets in a circle, facing in; drawn = {(bay, tier): how far that sled is out}; door = bays left out
    drawn = drawn or {}; R = CABW / (2 * math.tan(math.pi / n)); H = WALL_H; root = empty("ring", centre); kid = lambda o: (setattr(o, "parent", root), o)[1]; ang = lambda b: (b + 0.5) * math.tau / n
    arc = ((max(door) + 1) * math.tau / n, (min(door) + n) * math.tau / n) if door else None
    kid(lathe("ring-frame", RACK, [band(R + 0.12 * GS, R + 0.12 * GS + DEPTH, 0, 0.7 * GS), band(R - 0.1 * GS, R + DEPTH, H - 0.45 * GS, H)], arc=arc))   # a recessed plinth and a header, both truly round
    kid(lathe("ring-back", RACK_BACK, [band(R + DEPTH, R + DEPTH + 0.05, 0, H)], arc=arc))
    posts = [b * math.tau / n for b in range(n) if not (b in door and (b - 1) % n in door)]                                                # a pilaster between every two cabinets,
    kid(ring("ring-posts", RACK, [((DEPTH, 0.4 * GS, H), (R + DEPTH / 2, 0, H / 2), a) for a in posts], 0.01))
    kid(ring("ring-hair", STATUS, [((0.008 * GS, 0.012 * GS, H - 1.4 * GS), (R - 0.004 * GS, 0, H / 2 + 0.1 * GS), a) for a in posts[::2]]))  # with a hairline of light down every other one,
    kid(lathe("ring-lines", STATUS, [band(R + 0.095 * GS, R + 0.105 * GS, 0.71 * GS, 0.73 * GS), band(R - 0.11 * GS, R - 0.1 * GS, H - 0.44 * GS, H - 0.42 * GS)], arc=arc))   # and one along the plinth and under the header
    def seat(b, t, d=None):   # where a sled sits, from the ring's middle; d = how far it is drawn
        r = R + (0.62 - (drawn.get((b, t), 0) if d is None else d)) * GS; return Vector((r * math.cos(ang(b)), r * math.sin(ang(b)), Z0 + t * PITCH + (GT / 2 + 5.3) * MM * GS))
    sleds = {(b, t): kid(place(lib, seat(b, t), Matrix.Rotation(ang(b) + math.pi / 2, 3, "Z"), GS)) for b in range(n) if b not in door for t in range(TIERS)}
    lit = {}
    for k in drawn:   # a sled in use: its light turns to the running colour
        lit[k] = slabs("sled-live", M_LIVE, [((9.6 * MM, 0.5 * MM, 1.6 * MM), ((GL / 2 - 12) * MM, (GH / 2 + 7.4) * MM, (-GT / 2 - 1.5) * MM))]); lit[k].parent = sleds[k]
    return SimpleNamespace(R=R, seat=seat, at=lambda b, t, d=None: Vector(centre) + seat(b, t, d), sled=sleds, lit=lit)
def rotunda(bar=None, wave=None, wake=None, live=True, still=(), door=(), drawn=None, n=58):
    """The room. bar = the film's bar this shot starts on: the floor rides the rings as far as SWELL says, and is left calm if it says nothing for the whole shot;
    wave = instead, the frame the first ring leaves the running Mac, at full height throughout (the loop under the 2D passages); wake = (a, b), the frames over which that Mac comes on;
    still = circles (x, y, radius) of floor kept flat and clear of Macs; door = cabinets left out; drawn = sleds that are out. Returns the ring, plus dim(*(frame, level)) to key every light in the room."""
    rides = bar is not None and max(SWELL(bar + k / 10) for k in range(200)) > 0
    if rides: wave = first(bar)
    for o in (field(still), floor(still)):
        if wave is not None: ripple(o, wave, bar=bar if rides else None)
    halo = rbox("halo", 0.93, 0.93, 0.03, 0.165, (AX, AY, 0.015), M_LIVE); halo.rotation_euler = (math.radians(90), 0, 0)   # the running Mac glows from underneath: a strip of light in the gap between body and floor
    lamp = cyl("live-led", 0.0056, 0.0056, 0.0012, (AX + 0.25, AY - 0.5004, 0.2), M_LIVE, 16); lamp.rotation_euler = (math.radians(90), 0, 0)
    if wake:
        for f, s_ in ((1, 0), (wake[0], 0), (sum(wake) // 2, 0.8), (wake[1], 1)): key(halo, f, scale=(s_, 1, s_)); key(lamp, f, scale=(max(s_, 0.001),) * 3)
    elif not live: halo.scale = lamp.scale = (0, 0, 0)
    if wave is not None:   # and its glow swells as each ring leaves it
        e = M_LIVE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; k0 = int((1 - wave) // BAR)
        for k in range(max(k0, 0), k0 + 12):
            g = SWELL(bar + (wave + k * BAR - 1) / BAR) if rides else 1.0
            for f, v in ((wave + k * BAR - 4, 6.0), (wave + k * BAR + 1, 6.0 + 8.0 * g), (wave + k * BAR + 20, 6.0)): e.default_value = v; e.keyframe_insert("default_value", frame=f)
        e.default_value = 6.0
    S = gpu_ring(sled_lib(), n, (AX, AY, 0), drawn, door); R, ZC, RR, C = S.R, WALL_H + 2.0, 8.4, (AX, AY, 0); here = lambda o: (setattr(o, "location", C), o)[1]
    # the ceiling: a dark soffit, in its middle a round raft of light cut by deep concentric louvres, and a ring of light over the cabinets
    GLOW = plain("raft", **{"Base Color": (0, 0, 0, 1), "Emission Color": (*COOL, 1), "Emission Strength": 2.6}); SLAT = plain("slat", **{"Base Color": (0.2, 0.205, 0.22, 1), "Roughness": 0.6})
    COVE = plain("cove", **{"Base Color": (0, 0, 0, 1), "Emission Color": (*COOL, 1), "Emission Strength": 1.3})
    slabs("soffit", plain("soffit", **{"Base Color": (0.07, 0.072, 0.08, 1), "Roughness": 0.7}), [((2 * R + 8, 2 * R + 8, 0.1), (AX, AY, ZC))])
    glows = [cyl("raft", RR, RR, 0.02, (AX, AY, ZC - 0.1), GLOW, 256), here(lathe("cove", COVE, [band(R - 1.77, R - 1.43, ZC - 0.08, ZC - 0.06)]))]
    here(lathe("slats", SLAT, [band(k * 0.62 - 0.025, k * 0.62 + 0.025, ZC - 0.73, ZC - 0.11) for k in range(1, int(RR / 0.62) + 1)] + [band(RR + 0.11, RR + 0.19, ZC - 0.78, ZC - 0.06)]))
    # the light: one soft cone from under the raft — a pool on the middle of the floor that falls away toward the cabinets — over a faint even fill, and a wash down the cards
    l = bpy.data.lights.new("pool", "SPOT"); l.energy, l.color, l.spot_size, l.spot_blend, l.shadow_soft_size = 24000, COOL, math.radians(80), 1.0, 2.2
    glows.append(link(bpy.data.objects.new("pool", l))); glows[-1].location = (AX, AY, WALL_H + 1.0)
    glows[-1].visible_glossy = False   # it lights, it is never seen: no lid or mirror logo carries it as a hot spot — their reflections are the raft and the room
    lights = [l, area("fill", (AX, AY, WALL_H + 1.0), (22, 22), 170, (0, 0, 0), COOL).data]; lights[-1].shape = "DISK"
    for m in range(32):
        a = (m + 0.5) * math.tau / 32; rw = R - 3.4; chord = 2 * rw * math.tan(math.pi / 32)
        lights.append(area("wash", (AX + rw * math.cos(a), AY + rw * math.sin(a), ZC - 0.8), (1.0, chord), 75 * chord, (0, math.radians(-58), a), COOL).data); lights[-1].spread = math.radians(110)   # kept off the soffit
    for o in glows: o.visible_volume_scatter = False   # a shot's haze is lit by that shot's own beams only
    levels = [(d, "energy", d.energy) for d in lights] + [(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value) for m in (GLOW, COVE)]
    def dim(*keys):   # every light in the room at once: (frame, level) …
        for f, v in keys:
            for d, k, base in levels: setattr(d, k, base * v); d.keyframe_insert(k, frame=f)
    S.dim = dim; return S
def post(bloom=0.18, streak=0.0, air=0.5, haze=(9.0, 55.0)):   # the lens, in scene-linear light before the view transform: air (far things fade into the room's haze), a soft bloom, a horizontal streak on the hottest pixels, the corners falling off
    t = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = t; sc.render.use_compositing = True
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); rl = t.nodes.new("CompositorNodeRLayers"); rl.scene = sc; cur = rl.outputs["Image"]
    if air:   # 3 · aerial perspective: past a few Macs the room softens toward a cool dark grey, so near reads near and far reads far
        bpy.context.view_layer.use_pass_mist = True; ms = sc.world.mist_settings; ms.start, ms.depth, ms.falloff = *haze, "QUADRATIC"
        mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (0.085, 0.092, 0.11, 1)
        k = t.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = air; t.links.new(rl.outputs["Mist"], k.inputs[0]); t.links.new(k.outputs[0], mx.inputs[0])
        t.links.new(cur, mx.inputs[6]); cur = mx.outputs[2]
    for kind, strength, kw in (("Bloom", bloom, {"Threshold": 1.0, "Size": 0.55}), ("Streaks", streak, {"Threshold": 6.0, "Streaks": 2, "Fade": 0.94, "Iterations": 4, "Streaks Angle": 0.0, "Color Modulation": 0.1})):
        if strength:
            n = t.nodes.new("CompositorNodeGlare"); n.inputs["Type"].default_value = kind; n.inputs["Strength"].default_value = strength
            for k, v in kw.items(): n.inputs[k].default_value = v
            t.links.new(cur, n.inputs["Image"]); cur = n.outputs["Image"]
    el = t.nodes.new("CompositorNodeEllipseMask"); el.inputs["Size"].default_value = (1.15, 1.15); bl = t.nodes.new("CompositorNodeBlur"); bl.inputs["Size"].default_value = (300, 300)
    t.links.new(el.outputs["Mask"], bl.inputs["Image"])
    fall = t.nodes.new("ShaderNodeMix"); fall.data_type = "RGBA"; fall.inputs[6].default_value = (0.84, 0.84, 0.85, 1); fall.inputs[7].default_value = (1, 1, 1, 1); t.links.new(bl.outputs["Image"], fall.inputs[0])
    vg = t.nodes.new("ShaderNodeMix"); vg.data_type = "RGBA"; vg.blend_type = "MULTIPLY"; vg.inputs[0].default_value = 1.0; t.links.new(cur, vg.inputs[6]); t.links.new(fall.outputs[2], vg.inputs[7]); cur = vg.outputs[2]
    t.links.new(cur, t.nodes.new("NodeGroupOutput").inputs[0])

cd = bpy.data.cameras.new("cam"); cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 800
cam = link(bpy.data.objects.new("cam", cd)); sc.camera = cam
def shoot(nf, fn, fstop=None):   # fn(f) -> (pos, target, lens); baked every half frame (the film runs at 60); fstop turns on depth of field, focused on the target
    cd.dof.use_dof = fstop is not None; cd.dof.aperture_fstop = fstop or 2.8
    for f in [k / 2 for k in range(2, 2 * nf + 1)]:
        pos, tgt, lens = fn(f)[:3]; roll = (fn(f)[3:] or (0,))[0]; pos, tgt = Vector(pos), Vector(tgt)
        cd.dof.focus_distance = (tgt - pos).length; cd.dof.keyframe_insert("focus_distance", frame=f)
        e = (tgt - pos).normalized().to_track_quat("-Z", "Y").to_euler(); e.rotate_axis("Z", roll); e.make_compatible(cam.rotation_euler)   # continuous from frame to frame: the motion blur never sweeps the long way round
        cam.rotation_euler = e; cam.location = pos; cd.lens = lens
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f); cd.keyframe_insert("lens", frame=f)
    return nf
def glide(K, f, rest=(True, True)):   # K = [(frame, pos, target, lens)]: a smooth path through the keys, reaching each on its frame without stopping there; rest = whether it starts / ends at rest
    i = max(k for k in range(len(K) - 1) if K[k][0] <= f) if f > K[0][0] else 0; f = min(max(f, K[0][0]), K[-1][0])
    val = lambda j, c: Vector(K[j][c]) if c else Vector((K[j][3], 0, 0))   # positions and targets are vectors; the lens rides along as one
    rate = lambda a, b, c: (val(b, c) - val(a, c)) / (K[b][0] - K[a][0])
    def tan(j, c):   # velocity at key j, per frame: Catmull-Rom between the neighbours, held to twice the slower side's pace so it never overshoots; at either end, at rest or carrying on
        if 0 < j < len(K) - 1:
            m, cap = rate(j - 1, j + 1, c), 2 * min(rate(j - 1, j, c).length, rate(j, j + 1, c).length)
            return m * min(1, cap / m.length) if m.length > 1e-9 else m
        return Vector((0, 0, 0)) if rest[0 if j == 0 else 1] else rate(*((0, 1) if j == 0 else (len(K) - 2, len(K) - 1)), c)
    h = K[i + 1][0] - K[i][0]; u = (f - K[i][0]) / h
    h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    at = lambda c: h00 * val(i, c) + h10 * h * tan(i, c) + h01 * val(i + 1, c) + h11 * h * tan(i + 1, c)
    return at(1), at(2), at(0).x
def tele(fn, subject, lens_to, w):   # fn's camera, with its lens drawn out toward lens_to by w(f) (0…1) and the camera backed off along its line of sight to keep `subject` the same size; it looks and focuses at the subject's depth
    def g(f):
        r = fn(f); pos, tgt, lens = Vector(r[0]), Vector(r[1]), r[2]; k = w(f)
        if k <= 0: return r
        d = (tgt - pos).normalized(); s_ = (Vector(subject) - pos).dot(d); L = lerp(lens, lens_to, k); q = pos - d * s_ * (L / lens - 1)
        return (q, q + d * s_ * L / lens, L) + tuple(r[3:])
    return g
def key(o, f, **kw):
    for k, v in kw.items(): setattr(o, k, v); o.keyframe_insert(k, frame=f)

# ───────── shots ─────────
D0 = 3.0 / (1300 / 1920) * 35 / 36   # how far back a 35 mm lens stands for a 3-wide card to fill 1300 px of the frame: where the 2D film hands over to its 3D twin
def s_room():   # stills of the rotunda. 1 = across it, 2 = a sled drawn from the wall, 3 = the blades up close, 4 = from the running Mac to its GPU, 5 = from high up
    ba, ta = 28, 8; S = rotunda(drawn={(ba, ta): 0.95}); (sx, ys, sz), (tx, ty, tz) = S.at(ba, ta), S.at(ba - 1, 4)   # the sled this run is using: in the cabinet level with the gap behind the running Mac
    slabs("link", STATUS, [((S.R + 0.05, 0.02, 0.008), (AX - (S.R + 0.05) / 2, AY + 0.95, 0.005)), ((0.02, 0.45, 0.008), (AX, AY + 0.73, 0.005))])   # a hairline of light from that cabinet's foot across the floor to the Mac
    area("sled", (sx + 0.4, ys, sz + 1.3), (1.4, 2.4), 70, (0, math.radians(-14), 0), COOL)   # the drawn card catches its own light
    area("face", (AX - 2, AY - 6, 3.0), (7, 2.5), 190, (math.radians(70), 0, math.radians(-14)), COOL); area("kick", (AX, AY + 9, 1.4), (16, 0.7), 420, (math.radians(-104), 0, 0), COOL)
    V = [((AX - 1.0, AY - 20.2, 1.7), (AX + 0.2, AY + 6, 7.75), 18), ((sx + 4.8, ys - 4.0, sz + 2.2), (sx + 0.2, ys, sz - 0.1), 45),
         ((tx + 2.51, ty - 1.7, tz - 0.06), (tx + 0.51, ty + 0.55, tz - 0.1), 70), ((AX + 3.6, AY - 3.4, 2.2), (AX - 3.6, AY + 1.3, 1.1), 28), ((AX + 8, AY - 16, 10.5), (AX - 2.5, AY + 1.5, 0.3), 24)]
    return shoot(5, lambda f: V[f - 1], fstop=8)

SHEEN, AISLE = float(os.environ.get("SHEEN", "3500")), float(os.environ.get("AISLE", "800"))   # look-dev
HOOK_LOW = os.environ.get("HOOK_LOW", "1") == "1"   # look-dev: 0 keeps the opening's old, higher ending (for comparison)
def s_hook():   # the first seven seconds: straight down on one lid as a band of light crosses its mark; then up, back and away, until the whole rotunda stands in front of the lens
    S = rotunda(live=False); S.dim((1, 0.3), (60, 0.3), (175, 1.0))   # the room comes up as the camera lifts
    st = area("strip", (0, AY - 4, 3.2), (12, 5.0), 260, (0, 0, 0), COOL)   # the opening sweep: a broad soft light that crosses the first lid as a wide gradient, then runs on over the field
    for x_, a_ in ((-3.2, -90), (3.2, 90)): area("edge", (AX + x_, AY + 0.6, 0.62), (0.25, 3.0), 60, (math.radians(90), 0, math.radians(a_)), COOL)   # low on either side: the lid's rounded edges catch a fine bright line
    for f in range(1, 216): key(st, f, location=(0, AY + lerp(-3.2, 2.6, sm(pr(f, 1, 62))) + 14 * pr(f, 62, 190) ** 1.6, 3.2 + 4 * sm(pr(f, 40, 130))))
    for f, e in ((1, 420), (60, 420), (120, 560), (190, 0)): st.data.energy = e; st.data.keyframe_insert("energy", frame=f)   # as bright over its larger face as the old strip, so the lid keeps its fall-off and the mark reads
    def fn(f):
        rise = sm5(pr(f, 34, 130)); go = pr(f, 30, 215) ** 2.2; tilt = sm5(pr(f, 96, 215)); down = sm5(pr(f, 120, 215))
        x, y, z = -0.95 * sm(go), AY - 19.8 * go, lerp(1.71, 6.4, rise) - (5.45 if HOOK_LOW else 4.6) * down   # it settles low, just over the nearest row
        p, head = math.radians(lerp(-89.9, 12.9, tilt)), math.radians(2.4)   # the lens swings up about one fixed heading: from the lid at its feet to the far side of the room, with nothing to spin it on the way
        d = Vector((math.sin(head) * math.cos(p), math.cos(head) * math.cos(p), math.sin(p))) * lerp(z - 0.39, 27, tilt)   # and its focus travels out with it
        return (x, y, z), Vector((x, y, z)) + d, lerp(28, 18, sm(pr(f, 110, 215))), math.radians(-22 * (1 - sm(pr(f, 8, 140))))   # a slow roll while it looks straight down, level by the time the room comes up
    # as the room comes up: a band of light high on the far wall that only reflections see (the lids nearest the lens catch it as silver along their tops and edges, soft as they are),
    # and a soft light down the aisle the camera stands in, leading the eye to the far side
    sheen = silver(0)
    aisle = area("aisle", (-0.95, AY, 3.2), (0.9, 34), 0, (0, 0, 0), COOL); aisle.data.spread = math.radians(40); aisle.visible_glossy = False   # it lights the floor, it is never seen in the cabinets
    for o_, e_ in ((sheen, SHEEN), (aisle, AISLE)):
        for f, v in ((1, 0), (150, 0), (200, e_)): o_.data.energy = v; o_.data.keyframe_insert("energy", frame=f)
    nf = shoot(215, tele(fn, (AX, AY, 0.39), 75, lambda f: 1 - sm5(pr(f, 26, 120))), fstop=5.6)   # the lid at a long lens; the lens shortens as the camera lifts away
    for f in range(1, nf + 1): cd.dof.aperture_fstop = lerp(5.6, 0.35 if HOOK_LOW else 1.6, sm(pr(f, 130, 200))); cd.dof.keyframe_insert("aperture_fstop", frame=f)   # wide open by the end: the near rows fall soft, the room holds the focus
    return nf

def s_cards():   # the Hyperstation's three Agents, side by side: the room behind them is dimmed and soft
    for k, a in enumerate(("cc", "codex", "antigravity")): Card(a, f"hero-{a}.png", (k - 1) * 2.72, 2.9, 2.5, emis=2.4)
    rotunda(live=False).dim((1, 0.14)); silver(float(os.environ.get("SV_CARDS", "650")))
    # hair-thin highlights on the card edges flicker from frame to frame: a satin edge, a wider pixel filter and a tighter noise threshold keep them steady
    sc.cycles.filter_width = 1.9; sc.cycles.adaptive_threshold = 0.008
    st = unlit(area("strip", (-9, -3, 4.6), (0.3, 9), 110, (math.radians(58), 0, math.radians(90))), CARDS)
    key(st, 1, location=(-12, -3, 4.6)); key(st, 110, location=(12, -3, 4.6))
    area("soft", (0, -8, 7.5), (14, 3), 90, (math.radians(52), 0, 0), (0.92, 0.96, 1.0))
    area("rimL", (-5.0, 1.6, 3.2), (1.2, 3), 300, (math.radians(90), 0, math.radians(-60)), COOL); area("rimR", (5.0, 1.6, 3.2), (1.2, 3), 300, (math.radians(90), 0, math.radians(60)), STEEL)
    lit_only(area("cardrim", (0, 3.2, 6.0), (12, 1.2), 900, (math.radians(-125), 0, 0), COOL), CARDS)   # a rim from behind and above on the cards alone
    return shoot(110, lambda f: ((lerp(-0.8, 0.5, sm(f / 110)), lerp(-10.6, -9.5, sm(f / 110)), 2.7), (0, 0, 2.8), 38), fstop=0.3)   # the world is built 8× life size: it takes an aperture this wide to throw the room out of focus

def s_dive():   # frame 1 = the running card exactly as the 2D film shows it (1300 px wide); then through its glass, down to the Mac this run gets. The room comes up as the camera crosses the glass; the Mac wakes, and the first ring leaves it
    c = Card("run", "dive-card.png", 0, 2.9, 3.0)
    rotunda(wake=(48, 70)).dim((1, 0), (22, 0), (62, 1))
    def fn(f):   # one ease from the card to the Mac, settling as the first ring leaves it
        u = sm5(pr(f, 6, 100)); y = lerp(-D0, 6.95, u); d = sm(pr(f, 30, 96)); z = lerp(2.9, 1.4, d)
        return (0, y, z), (0, y + 10, z - 4.3 * d), 35
    cf = tele(fn, (AX, AY, 0.25), 85, lambda f: sm5(pr(f, 40, 100))); nf = shoot(100, cf, fstop=2.8)
    for f in range(1, nf + 1): cd.dof.aperture_fstop = lerp(32, 2.4, sm(pr(f, 40, 95))); cd.dof.keyframe_insert("aperture_fstop", frame=f)   # all sharp through the glass; at the Mac, the rows behind it fall soft
    half = [k / 2 for k in range(2, 2 * nf + 1)]; at = lambda y: next(f for f in half if cf(f)[0][1] > c.y + y)
    for o in c.root.children:   # from when the near clip reaches the glass until the lens is through it (three frames at 60) the card is gone: inside, it would bend the room into a wider, curved picture for an instant
        for f, h in ((half[0], False), (at(-0.075 - cd.clip_start), True), (at(0.075), False)): o.hide_render = h; o.keyframe_insert("hide_render", frame=f)
    return nf

def s_site():   # the page assembles itself tile by tile, desktop then phone, and gets checked
    rotunda(); random.seed(7)
    area("key", (-3, 2.5, 5), (4, 4), 220, (math.radians(55), 0, math.radians(-25)), (0.9, 0.95, 1.0))
    def tiles(tex, cx, cy, cz, W, H, rects, t0, dt):
        m = screen(tex, img(tex), 1.15); bk = rbox(tex + "-b", W + 0.07, H + 0.07, 0.05, 0.06, (cx, cy + 0.04, cz), FRAME, None, 0.008)
        for f, s_ in ((1, 0.0), (t0 - 8, 0.0), (t0 + 4, 1.0)): key(bk, f, scale=(s_, 1, s_))
        for i, (u0, v0, u1, v1) in enumerate(rects):
            rest = Vector((cx + ((u0 + u1) / 2 - 0.5) * W, cy, cz + ((v0 + v1) / 2 - 0.5) * H)); a = t0 + i * dt
            o = plane(f"{tex}{i}", (u1 - u0) * W - 0.012, (v1 - v0) * H - 0.012, rest, m, (u0, v0, u1, v1))
            far = rest + Vector((random.uniform(-4, 4), random.uniform(-4, 5), random.uniform(-1.6, 2.6))); rot = (random.uniform(-1, 1), random.uniform(-0.8, 0.8), random.uniform(-1, 1))
            for f in range(1, 151):
                u = expo(pr(f, a - 20, a)); o.location = far.lerp(rest, u); o.rotation_euler = tuple(r * (1 - u) for r in rot); s_ = lerp(0.5, 1, u) if f > a - 21 else 0
                o.scale = (s_,) * 3
                for k in ("location", "rotation_euler", "scale"): o.keyframe_insert(k, frame=f)
    tiles("page-desk.png", -0.55, 6.6, 1.98, 3.3, 3.3 * 800 / 1280, [(0, .92, 1, 1), (0, .40, .5, .92), (.5, .40, 1, .92), (0, .27, 1, .40), (0, 0, .333, .27), (.333, 0, .667, .27), (.667, 0, 1, .27)], 20, 8)
    tiles("page-phone.png", 1.95, 6.3, 1.88, 0.72, 0.72 * 844 / 390, [(0, .55, 1, 1), (0, .36, 1, .55), (0, .18, 1, .36), (0, 0, 1, .18)], 84, 7)
    for i, (x, y, z, a) in enumerate(((0.95, 6.5, 0.86, 118), (2.22, 6.2, 1.02, 128))):
        o = Card(f"ok{i}", "check.png", x, z, 0.3, y=y - 0.06, emis=4.5, r=0.5).root   # a disc of frosted glass, its fine check lit inside it
        for f in range(1, 151): s_ = 0 if f < a else 1 + 0.5 * math.exp(-(f - a) * 0.45) * math.cos((f - a) * 0.9); key(o, f, scale=(max(s_, 0.0001),) * 3)
    return shoot(150, lambda f: ((lerp(-3.4, 0.9, sm(f / 150)), lerp(0.4, 1.2, sm(f / 150)), lerp(1.3, 2.0, sm(f / 150))), (0.35, 6.6, 1.9), 38), fstop=0.7)

def s_light():   # Claude Code drives Blender: a fine wire drawing, swept to clay, swept to the finished model; the lamp comes on and its beam crosses the lens
    from mathutils import noise
    C = Vector((0, 2.6, 0)); rotunda(still=[(C.x + 0.15, C.y, 4.7)]).dim((1, 0.35)); silver(float(os.environ.get("SV_LIGHT", "2000"))); post(bloom=0.55, streak=0.3)   # the model stands on a round clearing of still floor, in a dimmed room
    E = [empty(f"sweep{i}", (0, 0, -0.2)) for i in range(3)]   # the three sweep heights
    SW = ((2, 56), (64, 100), (112, 150))
    for e, (a, b) in zip(E, SW): key(e, a, location=(0, 0, -0.2)); key(e, b, location=(0, 0, 3.75))
    def rel(nt, e):   # this point's height above sweep e
        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = e; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0]); return sp.outputs["Z"]
    def math_(nt, op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    cmp = lambda nt, sock, op, v=0.0: math_(nt, op, sock, v)
    mul = lambda nt, a, b: math_(nt, "MULTIPLY", a, b)
    def staged(m, below, above=None, edge=None, extra=None):   # visible below sweep `below` and above sweep `above`; a hot line rides the sweep
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; zb = rel(nt, E[below]); a = cmp(nt, zb, "LESS_THAN")
        if above is not None: a = mul(nt, a, cmp(nt, rel(nt, E[above]), "GREATER_THAN"))
        if extra: a = mul(nt, a, extra(nt))
        nt.links.new(a, b.inputs["Alpha"])
        if edge:
            hot = cmp(nt, zb, "GREATER_THAN", -0.03); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
            src = b.inputs["Emission Color"]; mx.inputs[6].default_value = src.default_value; mx.inputs[7].default_value = (*edge, 1); nt.links.new(hot, mx.inputs[0])
            if src.is_linked: nt.links.new(src.links[0].from_socket, mx.inputs[6])
            nt.links.new(mx.outputs[2], src)
            nt.links.new(math_(nt, "MULTIPLY_ADD", hot, 40.0), b.inputs["Emission Strength"]); nt.nodes[-1].inputs[2].default_value = b.inputs["Emission Strength"].default_value
        return m

    # ── one set of profiles (radius, height) for the drawing, the clay and the finished model
    seg = lambda a, b, n: [a + (b - a) * k / n for k in range(n + 1)]
    taper = lambda z: 0.25 + 0.15 * (1 - (z - 0.56) / 1.84) ** 1.6
    TOWER = [(0.47, 0.40), (0.47, 0.52), (0.41, 0.56)] + [(taper(z), z) for z in seg(0.56, 2.40, 11)][1:] + [(0.27, 2.42), (0.35, 2.49), (0.38, 2.51), (0.38, 2.56), (0.21, 2.56), (0.21, 2.66)]
    GLASSP = [(0.19, 2.66), (0.19, 2.98)]
    ROOF = [(0.21, 2.98), (0.27, 2.985), (0.27, 3.0)] + [(0.25 * math.cos(a), 3.0 + 0.2 * math.sin(a)) for a in seg(0, math.radians(80), 7)] + [(0.014, 3.2), (0.014, 3.36)]
    RAIL_R, HX, HY, HZ, HW, HD, HH = 0.365, 0.76, -0.02, 0.43, 0.56, 0.42, 0.28   # railing radius; the keeper's house
    WIN = [(-110, 1.12), (-66, 1.56), (-96, 2.08)]   # tower windows: azimuth°, height
    NR, RS = 28, 96
    def rock_ring(k):   # ring k of the rock, waterline → plateau
        t = k / NR; r = max(math.cos(t * math.pi / 2), 0) ** 0.6; z = 0.5 * math.sin(t * math.pi / 2) ** 0.8 - 0.03; out = []
        for s_ in range(RS):
            a = s_ / RS * math.tau; p = Vector((r * math.cos(a) * 1.9, r * math.sin(a) * 1.5, z)); d = noise.fractal(p * 1.5 + Vector((7, 3, 1)), 1.0, 2.0, 4)
            out.append(Vector((p.x * (1 + 0.2 * d) + 0.15, p.y * (1 + 0.2 * d), min(p.z * (1 + 0.55 * d), 0.44 + 0.012 * d))))
        return out
    def lathe(name, prof, segs, material, parent, cap=True):
        me = bpy.data.meshes.new(name); bm = bmesh.new()
        R = [[bm.verts.new((r * math.cos(k / segs * math.tau), r * math.sin(k / segs * math.tau), z)) for k in range(segs)] for r, z in prof]
        for k in range(len(prof) - 1):
            for j in range(segs): bm.faces.new((R[k][j], R[k][(j + 1) % segs], R[k + 1][(j + 1) % segs], R[k + 1][j])).smooth = True
        for k in range(1, len(prof) - 1):   # keep the profile's corners crisp
            v1 = Vector((prof[k][0] - prof[k - 1][0], prof[k][1] - prof[k - 1][1])); v2 = Vector((prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]))
            if v1.length > 1e-6 and v2.length > 1e-6 and v1.angle(v2) > 0.5:
                for j in range(segs): bm.edges.get((R[k][j], R[k][(j + 1) % segs])).smooth = False
        if cap: bm.faces.new(R[-1]); bm.faces.new(R[0][::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(material)
        return link(bpy.data.objects.new(name, me), parent)
    ring_prof = lambda R_, z, r: [(R_ + r * math.cos(a), z + r * math.sin(a)) for a in seg(0, math.tau, 8)]
    def build(M):   # the model, in the materials M
        root = empty("lh", C)
        me = bpy.data.meshes.new("rock"); bm = bmesh.new(); R = [[bm.verts.new(p_) for p_ in rock_ring(k)] for k in range(NR)]
        for k in range(NR - 1):
            for j in range(RS): bm.faces.new((R[k][j], R[k][(j + 1) % RS], R[k + 1][(j + 1) % RS], R[k + 1][j])).smooth = True
        bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(M["rock"]); link(bpy.data.objects.new("rock", me), root)
        lathe("tower", TOWER, 72, M["paint"], root); lathe("glass", GLASSP, 40, M["glass"], root, cap=False); lathe("roof", ROOF, 56, M["roof"], root)
        cyl("finial", 0.03, 0.03, 0.06, (0, 0, 3.39), M["roof"], 16, root); cyl("lampbase", 0.1, 0.1, 0.05, (0, 0, 2.685), M["iron"], 24, root); cyl("lamp", 0.065, 0.065, 0.2, (0, 0, 2.81), M["lamp"], 24, root)
        for k in range(8):
            a = k / 8 * math.tau; o = box("mullion", (0.012, 0.012, 0.32), (0.192 * math.cos(a), 0.192 * math.sin(a), 2.82), M["iron"], 0, root); o.rotation_euler = (0, 0, a)
        for z in (2.64, 2.73): lathe("rail", ring_prof(RAIL_R, z, 0.007), 64, M["iron"], root, cap=False)
        for k in range(16):
            a = k / 16 * math.tau; cyl("post", 0.006, 0.006, 0.17, (RAIL_R * math.cos(a), RAIL_R * math.sin(a), 2.645), M["iron"], 8, root)
        for az, z in WIN + [(-90, 0.71)]:   # windows, and the door
            a = math.radians(az); r = taper(max(z, 0.56)) + (0.012 if z > 0.8 else 0.0); door = z < 0.8; w_, h_ = (0.15, 0.3) if door else (0.075, 0.15)
            for nm, sz, dr, mt in (("frame", (w_ + 0.03, 0.03, h_ + 0.03), -0.012, M["iron"]), ("pane", (w_, 0.03, h_), 0.0, M["iron" if door else "win"])):
                o = box(nm, sz, ((r + dr) * math.cos(a), (r + dr) * math.sin(a), z), mt, 0.004, root); o.rotation_euler = (0, 0, a + math.pi / 2)
        box("house", (HW, HD, HH), (HX, HY, HZ + HH / 2), M["wall"], 0.006, root)
        me = bpy.data.meshes.new("gable"); bm = bmesh.new(); ov = 0.045; z0 = HZ + HH
        e = [bm.verts.new((HX + sx * (HW / 2 + ov), HY + sy * (HD / 2 + ov), z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; rdg = [bm.verts.new((HX + sx * (HW / 2 + ov), HY, z0 + 0.2)) for sx in (-1, 1)]
        for f in ((e[0], e[1], rdg[1], rdg[0]), (e[2], e[3], rdg[0], rdg[1]), (e[1], e[2], rdg[1]), (e[3], e[0], rdg[0]), (e[3], e[2], e[1], e[0])): bm.faces.new(f)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(M["slate"]); link(bpy.data.objects.new("gable", me), root)
        box("chimney", (0.07, 0.07, 0.22), (HX + 0.14, HY + 0.06, z0 + 0.17), M["wall"], 0.004, root)
        for dx in (-0.14, 0.12): box("hwin", (0.09, 0.02, 0.1), (HX + dx, HY - HD / 2, HZ + 0.16), M["win"], 0.003, root)
        return root
    def drawing(material):   # the same model as a line drawing: rings and meridians, contour lines on the rock
        root = empty("lh-wire", C); cu = bpy.data.curves.new("wire", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0042; cu.bevel_resolution = 2; cu.materials.append(material)
        def line(pts, cyclic=False):
            sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
            for p_, q in zip(sp.points, pts): p_.co = (q[0], q[1], q[2], 1)
        def rev(prof, meridians, n=96):
            for r, z in prof: line([(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau), z) for k in range(n)], True)
            for m_ in range(meridians): a = m_ / meridians * math.tau; line([(r * math.cos(a), r * math.sin(a), z) for r, z in prof])
        for k in range(0, NR, 2): line(rock_ring(k), True)
        rev(TOWER, 16); rev(GLASSP, 8); rev(ROOF, 8); rev([(RAIL_R, 2.56), (RAIL_R, 2.64), (RAIL_R, 2.73)], 16)
        for az, z in WIN + [(-90, 0.71)]:
            a = math.radians(az); r = taper(max(z, 0.56)) + 0.004; w_, h_ = (0.15, 0.3) if z < 0.8 else (0.075, 0.15); t = Vector((-math.sin(a), math.cos(a), 0)); c = Vector((r * math.cos(a), r * math.sin(a), z))
            line([c + t * (sx * w_ / 2) + Vector((0, 0, sz * h_ / 2)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], True)
        x0, x1, y0, y1, z0, z1 = HX - HW / 2, HX + HW / 2, HY - HD / 2, HY + HD / 2, HZ, HZ + HH
        for z in (z0, z1): line([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], True)
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): line([(x, y, z0), (x, y, z1)])
        line([(x0, HY, z1 + 0.2), (x1, HY, z1 + 0.2)])
        for x in (x0, x1): line([(x, y0, z1), (x, HY, z1 + 0.2), (x, y1, z1)])
        return link(bpy.data.objects.new("wire", cu), root)

    # ── stage 1: the drawing. Hair-thin lines that glow, a measured floor under them, a ring of light that rises as it draws
    drawing(staged(plain("wire", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.36, 0.12, 1), "Emission Strength": 9.0}), 0, 1, edge=(1.0, 0.9, 0.75)))
    cad = bpy.data.curves.new("cad", "CURVE"); cad.dimensions = "3D"; cad.bevel_depth = 0.003; cad.bevel_resolution = 1
    def cline(pts, cyclic=False):
        sp = cad.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
        for p_, q in zip(sp.points, pts): p_.co = (q[0], q[1], 0.008, 1)
    for r in (2.75, 3.1, 4.2): cline([(0.15 + r * math.cos(k / 180 * math.tau), r * math.sin(k / 180 * math.tau)) for k in range(180)], True)
    for k in range(72): a = k / 72 * math.tau; r1 = 3.1 + (0.22 if k % 6 == 0 else 0.09); cline([(0.15 + 3.1 * math.cos(a), 3.1 * math.sin(a)), (0.15 + r1 * math.cos(a), r1 * math.sin(a))])
    for k in range(4): a = k / 4 * math.tau + math.pi / 4; cline([(0.15 + 2.2 * math.cos(a), 2.2 * math.sin(a)), (0.15 + 4.2 * math.cos(a), 4.2 * math.sin(a))])
    CAD = plain("cad", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.5, 0.3, 1), "Emission Strength": 0.0}); cad.materials.append(CAD); co = link(bpy.data.objects.new("cad", cad)); co.location = C
    es = CAD.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for f, v in ((1, 0.0), (16, 2.2), (108, 2.2), (132, 0.0)): es.default_value = v; es.keyframe_insert("default_value", frame=f)
    SCAN = plain("scan", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.8, 0.6, 1), "Emission Strength": 14.0})
    for e, (a, b), col in zip(E, SW, ((1.0, 0.6, 0.35), (1.0, 0.85, 0.7), (0.6, 0.9, 1.0))):   # the ring that rides each sweep
        m = SCAN.copy(); m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (*col, 1)
        o = lathe("scan", ring_prof(2.3, 0, 0.005), 128, m, e, cap=False); o.location = (C.x + 0.15, C.y, 0)
        for f, s_ in ((1, 0), (a - 1, 0), (a + 4, 1), (b - 12, 0.9), (b, 0.02), (b + 1, 0)): key(o, f, scale=(s_, s_, 1))

    # ── stage 2: clay
    from collections import defaultdict
    CLAY = staged(plain("clay", **{"Base Color": (0.5, 0.5, 0.52, 1), "Roughness": 0.62, "Emission Color": (0, 0, 0, 1), "Emission Strength": 0.0}), 1, 2, edge=(1.0, 0.8, 0.6))
    build(defaultdict(lambda: CLAY)).scale = (0.997, 0.997, 0.997)   # a hair inside the finished model: two identical surfaces in one place hide each other

    # ── stage 3: the finished model
    fin = lambda n, extra=None, **kw: staged(plain(n, **{"Emission Color": (0, 0, 0, 1), "Emission Strength": 0.0, **kw}), 2, edge=(0.65, 0.95, 1.0), extra=extra)
    def bump(m, scale, strength, detail=4.0):
        nt = m.node_tree; n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = 0.02; nrm = nt.nodes["Principled BSDF"].inputs["Normal"]
        if nrm.is_linked: nt.links.new(nrm.links[0].from_socket, bp.inputs["Normal"])   # a second bump rides on the first
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], nrm); return n.outputs["Fac"]
    PAINT = plain("paint", **{"Base Color": (0.86, 0.86, 0.84, 1), "Roughness": 0.46, "Coat Weight": 0.25, "Coat Roughness": 0.2, "Emission Color": (0, 0, 0, 1), "Emission Strength": 0.0})
    nt = PAINT.node_tree; fac = bump(PAINT, 46, 0.12); tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0]); z = sp.outputs["Z"]
    band = math_(nt, "ADD", mul(nt, cmp(nt, z, "GREATER_THAN", 0.98), cmp(nt, z, "LESS_THAN", 1.3)), mul(nt, cmp(nt, z, "GREATER_THAN", 1.72), cmp(nt, z, "LESS_THAN", 2.02)))
    wear = nt.nodes.new("ShaderNodeMix"); wear.data_type = "RGBA"; wear.inputs[6].default_value = (0.7, 0.71, 0.7, 1); wear.inputs[7].default_value = (0.9, 0.9, 0.88, 1); nt.links.new(fac, wear.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (0.018, 0.02, 0.026, 1); nt.links.new(band, mx.inputs[0]); nt.links.new(wear.outputs[2], mx.inputs[6])
    nt.links.new(mx.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"]); staged(PAINT, 2, edge=(0.65, 0.95, 1.0))
    ROCK = fin("basalt", **{"Base Color": (0.035, 0.036, 0.04, 1), "Roughness": 0.78}); bump(ROCK, 5.5, 1.6, 10.0); bump(ROCK, 38.0, 0.6, 6.0)   # weathered basalt: rough, pitted, no lacquer
    M = {"paint": PAINT, "rock": ROCK, "iron": fin("iron", **{"Base Color": (0.02, 0.022, 0.026, 1), "Metallic": 0.9, "Roughness": 0.38}),
         "roof": fin("copper", **{"Base Color": (0.3, 0.06, 0.035, 1), "Metallic": 0.6, "Roughness": 0.3, "Coat Weight": 0.6}),
         "glass": fin("glass", **{"Base Color": (0.95, 0.98, 1.0, 1), "Roughness": 0.0, "Transmission Weight": 1.0, "IOR": 1.45}),
         "lamp": fin("lamp", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.72, 0.42, 1), "Emission Strength": 22.0}),
         "win": fin("win", **{"Base Color": (0.01, 0.01, 0.012, 1), "Roughness": 0.1, "Emission Color": (1.0, 0.62, 0.3, 1), "Emission Strength": 5.0}),
         "wall": fin("wall", **{"Base Color": (0.8, 0.8, 0.78, 1), "Roughness": 0.55}), "slate": fin("slate", **{"Base Color": (0.03, 0.034, 0.042, 1), "Roughness": 0.4})}
    build(M)
    # the sea spreads out from the rock: glossy, rippled, dissolving at its edge
    def spread(nt):
        tc = nt.nodes.new("ShaderNodeTexCoord"); ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(tc.outputs["Object"], ln.inputs[0]); d = ln.outputs["Value"]
        v = nt.nodes.new("ShaderNodeValue"); v.label = "radius"
        for f, r in ((1, 0.0), (112, 0.0), (165, 6.0)): v.outputs[0].default_value = r; v.outputs[0].keyframe_insert("default_value", frame=f)
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs["From Min"].default_value = 3.0; mr.inputs["From Max"].default_value = 4.4; mr.inputs["To Min"].default_value = 1; mr.inputs["To Max"].default_value = 0
        nt.links.new(d, mr.inputs["Value"]); return mul(nt, math_(nt, "LESS_THAN", d, v.outputs[0]), mr.outputs["Result"])
    SEA = fin("sea", extra=spread, **{"Base Color": (0.0, 0.016, 0.026, 1), "Roughness": 0.06}); bump(SEA, 2.4, 0.55, 3.0); bump(SEA, 11.0, 0.35, 4.0)   # ripples on ripples: the cabinets' lines break into glints instead of standing in it as streaks
    cyl("sea", 4.5, 4.5, 0.02, C + Vector((0.15, 0, 0.02)), SEA, 128)

    # ── the lamp: two beams turning in a thin haze; the haze only exists once the lamp is lit (it is the slow part of the render)
    hz = box("haze", (18, 18, 7), C + Vector((0, 0, 3.4)), bpy.data.materials.new("haze")); hm = hz.data.materials[0]; hm.use_nodes = True; nt = hm.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.016; vol.inputs["Color"].default_value = (0.8, 0.9, 1.0, 1)
    nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    for f, h in ((1, True), (139, True), (140, False)): hz.hide_render = h; hz.keyframe_insert("hide_render", frame=f)
    spin = empty("spin", C + Vector((0, 0, 2.81)))
    cam_az = lambda f: lerp(-128, -42, sm(f / 200))
    for f in range(1, 201): key(spin, f, rotation_euler=(0, 0, math.radians(cam_az(178) + 2.2 * (f - 178))))   # beam 1 looks straight down the lens at frame 178
    for sgn in (1, -1):
        sl = bpy.data.lights.new("beam", "SPOT"); sl.spot_size = math.radians(13); sl.spot_blend = 0.5; sl.color = (1.0, 0.8, 0.55); sl.shadow_soft_size = 0.02
        so = link(bpy.data.objects.new("beam", sl), spin); so.location = (sgn * 0.2, 0, 0); so.rotation_euler = (0, math.radians(-90 * sgn), 0)
        for f, v in ((1, 0), (146, 0), (158, 17000)): sl.energy = v; sl.keyframe_insert("energy", frame=f)
    lamp = bpy.data.lights.new("lamp", "POINT"); lamp.color = (1.0, 0.75, 0.5); lamp.shadow_soft_size = 0.05; lo = link(bpy.data.objects.new("lamp", lamp)); lo.location = C + Vector((0, 0, 2.81))
    for f, v in ((1, 0), (140, 0), (156, 220)): lamp.energy = v; lamp.keyframe_insert("energy", frame=f)
    area("key", C + Vector((-4, -4, 6)), (3, 3), 1300, (math.radians(48), 0, math.radians(-42)), (0.72, 0.84, 1.0))
    area("rim", C + Vector((4, 5, 3)), (3, 3), 520, (math.radians(-70), 0, math.radians(215)), (1.0, 0.55, 0.4))
    def fn(f):
        k = sm(f / 200); a = math.radians(cam_az(f)); r = lerp(9.6, 8.0, k)
        return C + Vector((math.cos(a) * r, math.sin(a) * r, lerp(2.6, 2.15, k))), C + Vector((0, 0, 1.8)), 42
    return shoot(200, fn, fstop=2.8)

def s_plug():   # more power, mid-run: a GPU sled slides out of the wall and its light turns coral; a current leaves the cabinets' foot and races down the gap between two rows of Macs —
    # the camera riding just behind it — to the Mac that asked for it, steps in at its back and plugs in with a flash
    ba, ta = 28, 8; S = rotunda(drawn={(ba, ta): 0.0}); sled, led = S.sled[ba, ta], S.lit[ba, ta]; sx, ys, sz = S.at(ba, ta, 0.95)
    for f in range(1, 151): key(sled, f, location=S.seat(ba, ta, 0.95 * sm5(pr(f, 5, 30))))
    for f, v in ((1, 0), (27, 0), (30, 1)): key(led, f, scale=(v,) * 3)
    area("sled", (sx + 0.4, ys, sz + 1.3), (1.4, 2.4), 160, (0, math.radians(-14), 0), COOL)   # the drawn card catches its own light,
    area("cards", (sx + 6, ys - 2.5, sz + 0.5), (5, 5), 420, (math.radians(90), 0, math.radians(-67)), COOL)   # and the wall round it a soft frontal one, so the names read
    LY, X0, X1, GO, IN, PLUG = AY + 0.95, -S.R + 0.4, AX, 34, 100, 106   # the gap it runs along, from the cabinets' foot to behind the Mac; when it leaves, reaches the Mac, plugs in
    head = lambda f: lerp(X0, X1, sm5(pr(f, GO, IN)))
    # the current is drawn in the floor's own shader: a hot head with a fading trail, then one short step in to the Mac's back
    nt = FLOOR.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    hx, hy = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    for f in range(1, 151):
        hx.outputs[0].default_value = head(f); hx.outputs[0].keyframe_insert("default_value", frame=f)
        hy.outputs[0].default_value = lerp(LY, AY + 0.5, sm(pr(f, IN, PLUG))); hy.outputs[0].keyframe_insert("default_value", frame=f)
    def m(op, a, b_=None, c=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b_, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    X, Y, H, H2 = sp.outputs["X"], sp.outputs["Y"], hx.outputs[0], hy.outputs[0]
    run = m("MULTIPLY", m("COMPARE", Y, LY, 0.024), m("MULTIPLY", m("LESS_THAN", X, m("ADD", H, 0.001)), m("GREATER_THAN", X, X0)))
    step = m("MULTIPLY", m("COMPARE", X, AX, 0.024), m("MULTIPLY", m("LESS_THAN", Y, LY + 0.024), m("GREATER_THAN", Y, H2)))
    trail = m("POWER", 0.5, m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", H, X), 0.0), 2.2))   # 1 at the head, halving every 0.45 along the trail
    b.inputs["Emission Color"].default_value = (1.0, 0.32, 0.1, 1)
    nt.links.new(m("ADD", m("MULTIPLY", run, m("MULTIPLY_ADD", trail, 70.0, 5.0)), m("MULTIPLY", step, 30.0)), b.inputs["Emission Strength"])
    spark = cyl("spark", 0.05, 0.05, 0.02, (X0, LY, 0.012), plain("spark", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.72, 0.5, 1), "Emission Strength": 120.0}), 24)   # the head itself: a white-hot point the bloom turns into a spark
    for f in range(1, 151): key(spark, f, location=(head(f) if f < IN else AX, LY if f < IN else lerp(LY, AY + 0.5, sm(pr(f, IN, PLUG))), 0.012), scale=((1.0 if GO - 2 <= f <= PLUG else 0.0),) * 3)
    e = M_LIVE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]   # the plug-in: the Mac's glow flares, then settles brighter than before
    for f, v in ((1, 6.0), (PLUG - 1, 6.0), (PLUG + 2, 46.0), (PLUG + 22, 20.0), (150, 18.0)): e.default_value = v; e.keyframe_insert("default_value", frame=f)
    pool = plain("live-pool", **{"Base Color": (0, 0, 0, 1), "Roughness": 1.0, "Specular IOR Level": 0.0, "Emission Color": (1.0, 0.36, 0.14, 1)})   # the glow it throws on the floor: a soft round falloff round its foot
    nt = pool.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], gr.inputs["Vector"]); pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.6; nt.links.new(gr.outputs["Fac"], pw.inputs[0])
    st_ = nt.nodes.new("ShaderNodeMath"); st_.operation = "MULTIPLY"; nt.links.new(pw.outputs[0], st_.inputs[0]); nt.links.new(st_.outputs[0], b.inputs["Emission Strength"]); nt.links.new(pw.outputs[0], b.inputs["Alpha"])
    for f, v in ((1, 0.0), (PLUG - 1, 0.0), (PLUG + 2, 18.0), (PLUG + 22, 9.0), (150, 8.0)): st_.inputs[1].default_value = v; st_.inputs[1].keyframe_insert("default_value", frame=f)
    gl = cyl("live-pool", 1.0, 1.0, 0.001, (AX, AY, 0.0015), pool, 96); gl.scale = (2.2, 2.2, 1); gl.visible_shadow = False   # 2.2 across its fall-off, from under the Mac out onto the floor
    post(bloom=0.5, air=1.0, haze=(5.0, 30.0))
    CUT = 30   # two shots in one plate, cut on the beat: the sled, close; then the chase
    A = [(1, (sx + 5.4, ys - 3.6, sz + 1.6), (sx + 0.2, ys, sz - 0.1), 45), (CUT, (sx + 6.1, ys - 3.9, sz + 1.4), (sx + 0.2, ys - 0.1, sz - 0.3), 45)]
    ride = lambda f: (f, (max(head(f) - 2.6, X0 + 0.7), LY, 0.62), (max(head(f) - 2.6, X0 + 0.7) + 6.0, LY - 0.06, 0.1), 24)   # low in the gap behind the head, the rows of Macs streaming past on both sides; it waits at the wall until the current has passed under it
    C = [ride(f) for f in range(CUT + 1, IN + 1, 7)] + [(118, (AX - 1.6, LY + 0.3, 1.05), (AX + 0.2, AY + 0.15, 0.3), 26), (150, (AX - 2.6, AY - 2.3, 1.25), (AX + 0.2, AY + 0.2, 0.75), 32)]   # then round to the Mac's front as it glows, just high enough to see all of it over its neighbours, the room standing behind it
    nf = shoot(150, tele(lambda f: glide(A, f, rest=(False, False)) if f <= CUT else glide(C, f, rest=(False, True)), (AX, AY, 0.25), 90, lambda f: sm5(pr(f, 108, 150))), fstop=8)
    for k in range(2, 2 * nf + 1):   # the lens: stopped down on the sled; open in the chase, so the wall falls soft behind the current; wide open at the end, on the Mac that lit
        f = k / 2; cd.dof.aperture_fstop = 5.6 if f <= CUT else lerp(0.9, 1.2, sm(pr(f, 100, 140))); cd.dof.keyframe_insert("aperture_fstop", frame=f)   # at the end the lit Mac is sharp corner to corner, its neighbours already soft
    for act in {cam.animation_data.action, cd.animation_data.action}:   # hold the cut: nothing about the camera — where it is, its lens, its focus — is interpolated across it; the next half frame is the next shot
        for fc in (fc for ly in act.layers for st in ly.strips for bag in st.channelbags for fc in bag.fcurves):
            for kp in fc.keyframe_points:
                if kp.co.x == CUT: kp.interpolation = "CONSTANT"
    return nf

def s_out():   # back out through the glass and on through a doorway in the ring: the card is done, results land beside it, the whole launch runs on one canvas in front of the rippling room
    rotunda(bar=22, door=range(42, 47)).dim((1, 1), (40, 1), (130, 0.5)); silver(float(os.environ.get("SV_OUT", "750"))); DZ = 1.5   # the canvas hangs this much higher than the card the camera dived through, well clear of the Macs   # the room steps back as the canvas takes the frame
    hero = Card("a1", "done-card.png", 0, 2.9 + DZ, 3.0)
    S = [Card("s1", "src-film.png", -4.6, 4.7 + DZ, 1.5, r=34 / 420), Card("s2", "src-stills.png", -4.6, 2.9 + DZ, 1.5, r=34 / 420), Card("s3", "src-cast.png", -4.6, 1.1 + DZ, 1.5, r=34 / 420)]
    A = {"a1": hero, "a2": Card("a2", "a-trailer.png", 0, 0.55 + DZ, 3.0), "a3": Card("a3", "a-light.png", 0, 5.25 + DZ, 3.0), "a4": Card("a4", "a-kit.png", 7.3, 4.3 + DZ, 3.0), "a5": Card("a5", "a-v2.png", 7.3, 1.5 + DZ, 3.0)}
    R = {"r1": Card("r1", "r-site.png", 3.55, 2.9 + DZ, 2.1, r=34 / 560), "r2": Card("r2", "r-trailer.png", 3.55, 0.55 + DZ, 2.1, r=34 / 560), "r3": Card("r3", "r-turn.png", 3.55, 5.25 + DZ, 2.1, r=34 / 560), "r4": Card("r4", "r-kit.png", 10.6, 4.3 + DZ, 1.7, r=34 / 460), "r5": Card("r5", "r-v2.png", 11.0, 1.5 + DZ, 2.6, r=34 / 700)}
    LAND = {"r1": 50, "r3": 87, "r2": 112, "r4": 187, "r5": 262}
    for k, c in R.items():   # results drop in toward the canvas and settle with a small overshoot
        a = LAND[k]
        for f in range(1, 301):
            u = f - a; s_ = 0 if u < 0 else 1 - math.exp(-u * 0.32) * math.cos(u * 0.55)
            key(c.root, f, scale=(s_,) * 3, location=(c.x, -1.6 * math.exp(-max(u, 0) * 0.3) if u >= 0 else -1.6, c.z))
    for i, s_ in enumerate(S):
        for k in ("a1", "a2", "a3"): fibre(s_.p(0.5), A[k].p(-0.5, 0.12 * (i - 1)), phase=i * 9)
    for k, r, a in (("a1", "r1", 50), ("a3", "r3", 87), ("a2", "r2", 112), ("a4", "r4", 187), ("a5", "r5", 262)): fibre(A[k].p(0.5), R[r].p(-0.5), grow=(a - 14, a - 2))
    for r, k, v, g in (("r1", "a4", 0.1, (120, 150)), ("r2", "a4", -0.1, (128, 158)), ("r3", "a5", 0.15, (150, 180)), ("r2", "a5", -0.15, (158, 188)), ("r1", "a5", 0.0, (154, 184))):
        fibre(R[r].p(0.5), A[k].p(-0.5, v), grow=g)
    st = unlit(area("strip", (-12, -3, 5 + DZ), (0.3, 9), 160, (math.radians(58), 0, math.radians(90))), CARDS); key(st, 1, location=(-12, -3, 5 + DZ)); key(st, 300, location=(18, -3, 5 + DZ))
    area("soft", (4, -9, 7 + DZ), (20, 5), 220, (math.radians(62), 0, 0), (0.92, 0.96, 1.0))
    lit_only(area("cardrim", (3.5, 3.5, 7.5 + DZ), (20, 1.5), 1600, (math.radians(-125), 0, 0), COOL), CARDS)   # a rim from behind and above on the canvas alone
    K = [(1, (0, 6.95, 1.4), (0, 16.95, -2.9), 35), (44, (0, -D0, 2.9 + DZ), (0, 5.7, 2.9 + DZ), 35), (120, (1.7, -8.6, 2.95 + DZ), (1.7, 0, 2.95 + DZ), 35), (230, (3.5, -17.6, 3.3 + DZ), (3.5, 0, 3.1 + DZ), 35), (300, (3.75, -18.3, 3.5 + DZ), (3.6, 0, 3.1 + DZ), 35)]
    fn = tele(lambda f: glide(K, f), (AX, AY, 0.25), 85, lambda f: 1 - sm5(pr(f, 1, 40)))   # one unbroken move: up from the Mac (at a long lens, shortening as it lifts), back through the glass, and on out through the doorway
    nf = shoot(300, fn, fstop=0.22)   # the canvas sharp, the room behind it soft: the focus leaves the Mac for the canvas as the camera backs through the glass
    for f in [k / 2 for k in range(2, 2 * nf + 1)]:   # every half frame, as shoot() keyed it: a whole-frame key alone would leave shoot's focus on the half frames, and the picture would flick in and out of focus at 60
        p = Vector(fn(f)[0]); u = sm((3 - p.y) / 4.5); cd.dof.focus_distance = lerp((Vector((AX, AY, 0.2)) - p).length, max(-p.y, 0.5), u); cd.dof.keyframe_insert("focus_distance", frame=f)
        cd.dof.aperture_fstop = lerp(1.2, 0.22, sm(pr(f, 30, 120))); cd.dof.keyframe_insert("aperture_fstop", frame=f)
    return nf

def s_pond():   # the rings from high up, what plays under the film's 2D passages: a still camera and ten bars of rings that have long filled the room, so it loops without a seam
    rotunda(wave=-300); a = math.radians(-57)
    return shoot(round(10 * BAR), lambda f: ((AX + 17.7 * math.cos(a), AY + 17.7 * math.sin(a), 10.3), (AX - 1.5, AY + 1.0, 0.2), 24), fstop=8)

def s_calm():   # the same view with the floor at rest: one frame, under the 2D passages away from the chorus
    rotunda(); a = math.radians(-57)
    return shoot(1, lambda f: ((AX + 17.7 * math.cos(a), AY + 17.7 * math.sin(a), 10.3), (AX - 1.5, AY + 1.0, 0.2), 24), fstop=8)

nf = {"room": s_room, "hook": s_hook, "cards": s_cards, "dive": s_dive, "site": s_site, "light": s_light, "plug": s_plug, "out": s_out, "pond": s_pond, "calm": s_calm}[SHOT]()
sc.frame_start, sc.frame_end = 1, nf
for a in bpy.data.actions:   # constant-speed pulses
    for layer in getattr(a, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if "offset_factor" in fc.data_path:
                        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
os.makedirs(OUT, exist_ok=True)
if os.environ.get("TWEAK"): exec(os.environ["TWEAK"])   # look-dev: a line of Python run on the finished scene
if sc.compositing_node_group is None: post()
STEP = FPS // 30; sc.render.fps = FPS
def frame(o):   # output frame o (1-based, at FPS) → its scene frame and subframe; written once — a render that dies part way is resumed by running it again
    path = f"{OUT}/{o:04d}.png"
    if os.path.exists(path): return
    t_ = 1 + (o - 1) / STEP; sc.frame_set(int(t_), subframe=t_ - int(t_)); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
if TEST:
    for f in [int(x) for x in TEST.split(",")]: frame(f)
else:
    a, b = (map(int, os.environ["FRAMES"].split("-")) if os.environ.get("FRAMES") else (1, nf * STEP))
    for o in range(a, min(b, nf * STEP) + 1): frame(o)
