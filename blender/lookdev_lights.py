# scale the room's animated light strengths: G = {name prefix: factor}; SP = pool cone in degrees (None: unchanged)
from bpy_extras.anim_utils import action_get_channelbag_for_slot
for l in bpy.data.lights:
    k = next((v for p_, v in G.items() if l.name.startswith(p_)), None)
    if k is None: continue
    l.energy *= k
    ad = l.animation_data
    if ad and ad.action:
        bag = action_get_channelbag_for_slot(ad.action, ad.action_slot)
        for fc in (bag.fcurves if bag else []):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points: kp.co.y *= k; kp.handle_left.y *= k; kp.handle_right.y *= k
if SP: bpy.data.lights["pool"].spot_size = math.radians(SP)
for m_, k in GM.items():   # emissive surfaces: their animated strengths too
    m = bpy.data.materials.get(m_)
    if not m: continue
    inp = m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; inp.default_value *= k
    ad = m.node_tree.animation_data
    if ad and ad.action:
        bag = action_get_channelbag_for_slot(ad.action, ad.action_slot)
        for fc in (bag.fcurves if bag else []):
            if "Emission Strength" in fc.data_path or "inputs[28]" in fc.data_path:
                for kp in fc.keyframe_points: kp.co.y *= k; kp.handle_left.y *= k; kp.handle_right.y *= k
