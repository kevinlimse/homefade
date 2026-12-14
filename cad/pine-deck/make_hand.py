# Build a posed right forearm + hand from an MPFB2 (MakeHuman, CC0) human and save hand.blend.
# blender -b -P make_hand.py -- <hand folder> [curl_axis] [test]
import importlib
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
AXIS = args[1] if len(args) > 1 else "X"
TEST = len(args) > 2 and args[2] == "test"
hs = importlib.import_module("bl_ext.blender_org.mpfb.services.humanservice").HumanService

bpy.ops.wm.read_factory_settings(use_empty=True)
bm = hs.create_human()
rig = hs.add_builtin_rig(bm, "default")

KEEP = ("upperarm02.R", "lowerarm01.R", "lowerarm02.R", "wrist.R") + tuple(
    "finger%d-%d.R" % (f, j) for f in range(1, 6) for j in range(1, 4)) + tuple(
    "metacarpal%d.R" % i for i in range(1, 5))
gi = {g.index: g.name for g in bm.vertex_groups}
helper = {bm.vertex_groups[n].index for n in ("HelperGeometry", "JointCubes") if n in bm.vertex_groups}
drop = []
for v in bm.data.vertices:
    w_keep, is_helper = 0.0, False
    for g in v.groups:
        n = gi[g.group]
        if g.group in helper and g.weight > 0.01:
            is_helper = True
        if n in KEEP:
            w_keep += g.weight
    if is_helper or w_keep < 0.5:
        drop.append(v.index)
import bmesh
b = bmesh.new()
b.from_mesh(bm.data)
b.verts.ensure_lookup_table()
bmesh.ops.delete(b, geom=[b.verts[i] for i in drop], context="VERTS")
b.to_mesh(bm.data)
b.free()
print("kept verts", len(bm.data.vertices))
for p in bm.data.polygons:
    p.use_smooth = True
sub = bm.modifiers.new("Subdivision", "SUBSURF")
sub.levels, sub.render_levels = 1, 2

# ---- pose: index straight, other fingers loosely curled, thumb relaxed
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
pb = rig.pose.bones


def rot(name, deg, axis=AXIS):
    p = pb[name]
    p.rotation_mode = "XYZ"
    e = [0.0, 0.0, 0.0]
    e["XYZ".index(axis[-1])] = math.radians(deg) * (-1 if axis.startswith("-") else 1)
    p.rotation_euler = Euler(e, "XYZ")


CURL = {3: (55, 75, 45), 4: (65, 80, 45), 5: (70, 80, 45)}
for f, angs in CURL.items():
    for j, a in enumerate(angs, 1):
        rot("finger%d-%d.R" % (f, j), a)
rot("finger2-1.R", 6)
rot("finger2-2.R", 8)
rot("finger2-3.R", 6)
rot("finger1-1.R", 15)
rot("finger1-2.R", 25)
rot("finger1-3.R", 20)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()

# skin: principled with subsurface + subtle variation; nails get their own slightly glossier look
m = bpy.data.materials.new("HandSkin")
m.use_nodes = True
nd, lk = m.node_tree.nodes, m.node_tree.links
bs = nd["Principled BSDF"]
bs.inputs["Base Color"].default_value = (0.72, 0.50, 0.40, 1)
bs.inputs["Subsurface Weight"].default_value = 1.0
bs.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.2)
bs.inputs["Subsurface Scale"].default_value = 0.003
bs.inputs["Coat Weight"].default_value = 0.02
n1 = nd.new("ShaderNodeTexNoise")
n1.inputs["Scale"].default_value = 600.0
n1.inputs["Detail"].default_value = 8.0
mr = nd.new("ShaderNodeMapRange")
mr.inputs[3].default_value, mr.inputs[4].default_value = 0.48, 0.62
lk.new(n1.outputs["Fac"], mr.inputs[0])
lk.new(mr.outputs[0], bs.inputs["Roughness"])
bmp = nd.new("ShaderNodeBump")
bmp.inputs["Strength"].default_value = 0.15
bmp.inputs["Distance"].default_value = 0.0002
n2 = nd.new("ShaderNodeTexVoronoi")
n2.inputs["Scale"].default_value = 1500.0
lk.new(n2.outputs["Distance"], bmp.inputs["Height"])
lk.new(bmp.outputs["Normal"], bs.inputs["Normal"])
col = nd.new("ShaderNodeTexNoise")
col.inputs["Scale"].default_value = 40.0
cm = nd.new("ShaderNodeMix")
cm.data_type = "RGBA"
cm.inputs["Factor"].default_value = 0.25
cm.inputs[6].default_value = (0.72, 0.50, 0.40, 1)
cm.inputs[7].default_value = (0.78, 0.46, 0.40, 1)
lk.new(col.outputs["Fac"], cm.inputs["Factor"])
lk.new(cm.outputs[2], bs.inputs["Base Color"])
bm.data.materials.clear()
bm.data.materials.append(m)

nm = bpy.data.materials.new("Nail")
nm.use_nodes = True
nb = nm.node_tree.nodes["Principled BSDF"]
nb.inputs["Base Color"].default_value = (0.82, 0.62, 0.58, 1)
nb.inputs["Roughness"].default_value = 0.22
nb.inputs["Subsurface Weight"].default_value = 0.6
nb.inputs["Subsurface Scale"].default_value = 0.001
nb.inputs["Coat Weight"].default_value = 0.5
bm.data.materials.append(nm)
# nail faces: on the distal phalanges, back of the finger (away from the palm)
dist = {bm.vertex_groups["finger%d-3.R" % f].index: f for f in range(1, 6) if "finger%d-3.R" % f in bm.vertex_groups}
ev = bm.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
nails = 0
for f in range(1, 6):
    bone = rig.pose.bones["finger%d-3.R" % f]
    head = rig.matrix_world @ bone.head
    tail = rig.matrix_world @ bone.tail
    axis = (tail - head).normalized()
    zax = (rig.matrix_world.to_3x3() @ bone.z_axis).normalized()
    for p in bm.data.polygons:
        c = Vector()
        ws = 0
        for vi in p.vertices:
            for g in bm.data.vertices[vi].groups:
                if g.group in dist and dist[g.group] == f:
                    ws += g.weight
        if ws / len(p.vertices) < 0.6:
            continue
        cw = sum((ev.vertices[vi].co for vi in p.vertices), Vector()) / len(p.vertices)
        cw = bm.matrix_world @ cw
        t = (cw - head).dot(axis) / (tail - head).length
        nrm = (bm.matrix_world.to_3x3() @ ev.polygons[p.index].normal).normalized()
        if 0.25 < t < 1.05 and nrm.dot(zax) > 0.55:
            p.material_index = 1
            nails += 1
print("nail faces", nails)
bm.to_mesh_clear() if hasattr(bm, "to_mesh_clear") else None

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hand.blend"))

if TEST:
    sc = bpy.context.scene
    # look at the hand from 3 sides
    ev2 = bm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bb = [ev2.matrix_world @ Vector(c) for c in ev2.bound_box]
    ctr = sum(bb, Vector()) / 8
    tip = rig.matrix_world @ rig.pose.bones["finger2-3.R"].tail
    print("TIP", tuple(round(x, 4) for x in tip), "CTR", tuple(round(x, 4) for x in ctr))
    hand_c = rig.matrix_world @ rig.pose.bones["wrist.R"].tail
    tgt = bpy.data.objects.new("t", None)
    sc.collection.objects.link(tgt)
    tgt.location = (hand_c + tip) / 2
    bpy.ops.object.light_add(type="SUN", rotation=(0.6, 0.2, 0.4))
    bpy.context.object.data.energy = 3
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.color = (0.3, 0.3, 0.3)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.device = "GPU"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    for i, off in enumerate([Vector((0, -0.35, 0)), Vector((0, 0, 0.35)), Vector((-0.35, 0, 0)), Vector((0.2, -0.2, -0.2))]):
        bpy.ops.object.camera_add(location=tgt.location + off)
        cam = bpy.context.object
        c = cam.constraints.new("TRACK_TO")
        c.target = tgt
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        sc.camera = cam
        sc.render.filepath = os.path.join(OUT, "hand_test_%d.png" % i)
        bpy.ops.render.render(write_still=True)
