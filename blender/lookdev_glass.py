# (look-dev) a better glass for the cards, run on the finished scene through TWEAK="exec(open('lookdev_glass.py').read())"; every knob is an env var so variants differ by env alone.
#  GF  frost: roughness of the two broad faces (the backdrop softens behind them)          GR  rim: roughness of the bevelled edge (polished, so it breaks into sharp light and dark)
#  GN  unevenness of the frost (0…1, a slow noise)                                          GA  absorption in the glass body (a cyan-green that only the long paths through the edge pick up)
#  GTF thin-film coating thickness in nm (0 = none): the faint colour of coated optical glass in its reflections
#  GK  energy of the reflection key: a soft band only the glass sees, above and in front of the cards, so highlights slide across them as the camera moves; GKZ its height over the cards' top, GKY its distance in front
import os
E = lambda k, d: float(os.environ.get(k, d))
m = bpy.data.materials["liquid"]; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; N = nt.nodes.new; L = nt.links.new
def op(o, a, c=None):
    n = N("ShaderNodeMath"); n.operation = o
    for i, v in enumerate((a, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L(v, n.inputs[i])
    return n.outputs[0]
tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sp.inputs[0])
flat = op("POWER", op("ABSOLUTE", sp.outputs["Y"]), 24.0)   # 1 on the broad faces (normal along the slab's depth), 0 round the bevel
nz = N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], nz.inputs["Vector"])
frost = op("MULTIPLY", op("ADD", op("MULTIPLY", op("SUBTRACT", nz.outputs["Fac"], 0.5), 2 * E("GN", 0.25)), 1.0), E("GF", 0.2))
mix = N("ShaderNodeMix"); mix.data_type = "FLOAT"; L(flat, mix.inputs["Factor"]); mix.inputs["A"].default_value = E("GR", 0.015); L(frost, mix.inputs["B"])
L(mix.outputs["Result"], b.inputs["Roughness"])
print("GLASS inputs", [i.name for i in b.inputs])
if E("GTF", 0) > 0 and "Thin Film Thickness" in b.inputs: b.inputs["Thin Film Thickness"].default_value = E("GTF", 0); b.inputs["Thin Film IOR"].default_value = 1.38
if E("GA", 0) > 0:
    va = N("ShaderNodeVolumeAbsorption"); va.inputs["Color"].default_value = (0.78, 0.93, 0.9, 1); va.inputs["Density"].default_value = E("GA", 0)
    L(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    try: m.cycles.homogeneous_volume = True
    except Exception: pass
if E("GK", 0) > 0:
    xs = [v for g in CARDS for v in ((g.matrix_world @ Vector(c)).x for c in g.bound_box)]; zs = [(g.matrix_world @ Vector(c)).z for g in CARDS for c in g.bound_box]; ys = [(g.matrix_world @ Vector(c)).y for g in CARDS for c in g.bound_box]
    W = max(xs) - min(xs); key_ = area("glass-key", ((max(xs) + min(xs)) / 2, min(ys) - E("GKY", 4.0), max(zs) + E("GKZ", 0.6)), (W * 1.3 + 4, E("GKH", 2.2)), E("GK", 0), (math.radians(E("GKA", 62)), 0, 0), (0.94, 0.97, 1.0))
    key_.visible_diffuse = key_.visible_transmission = False; key_.data.spread = math.radians(E("GKS", 120)); lit_only(key_, CARDS)
print("GLASS", {k: os.environ.get(k) for k in ("GF", "GR", "GN", "GA", "GTF", "GK", "GKZ", "GKY", "GD")})
if E("GT", 1) != 1:   # GT: thickness of the slab, as a fraction of today's; the picture on its face moves with the front surface
    for g in CARDS:
        T0 = max(v.co.y for v in g.data.vertices) - min(v.co.y for v in g.data.vertices); g.scale.y *= E("GT", 1)
        for c in g.parent.children:
            if c is not g and c.type == "MESH": c.location.y = -T0 * E("GT", 1) / 2 - 0.002
