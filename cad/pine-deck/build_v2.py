# v2 of the pine-deck animation: replace the stick finger with the MPFB2 (MakeHuman, CC0) hand.
# blender -b homefade_pine_deck_packed.blend -P build_v2.py -- <render folder>
# Saves homefade_pine_deck_v2_packed.blend (output //frames_v2/frame_####.png).
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

R = sys.argv[sys.argv.index("--") + 1]
OUT = os.path.join(R, "homefade_pine_deck_v2_packed.blend")
MM = 0.001
N = 240
pct = {}
for line in open(os.path.join(R, "seq", "fader_pct.txt")):
    f, p, L = line.split()
    pct[int(f)] = (float(p), float(L))
sc = bpy.context.scene

# ---- remove the old finger
for o in list(bpy.data.objects):
    if o.name == "Finger" or (o.parent and o.parent.name == "Finger"):
        bpy.data.objects.remove(o, do_unlink=True)

root = bpy.data.objects["homefade_with_screenkey"]
M = root.matrix_world.copy()


def f2b(x, y, z):
    return M @ Vector((x * MM, y * MM, z * MM))


N_OUT = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
W_IN = -N_OUT
UP = (M.to_3x3() @ Vector((1, 0, 0))).normalized()   # slider max end = world up

# ---- append the hand
with bpy.data.libraries.load(os.path.join(R, "hand", "hand.blend")) as (src, dst):
    dst.objects = [n for n in src.objects]
for o in dst.objects:
    sc.collection.objects.link(o)
rig = next(o for o in dst.objects if o.type == "ARMATURE")
body = next(o for o in dst.objects if o.type == "MESH")
bpy.context.view_layer.update()
W0 = rig.matrix_world.copy()
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
me = ev.to_mesh()
mw = ev.matrix_world.copy()
pts = [mw @ v.co for v in me.vertices]
# distal index vertices (by weight on the source mesh; the modifier stack keeps vertex order for
# the original vertices, subdivision adds more, so use nearest-to-bone instead)
pb = rig.pose.bones["finger2-3.R"]
T0 = W0 @ pb.tail
H0 = W0 @ pb.head
B0 = W0 @ rig.pose.bones["finger2-1.R"].head
fdir0 = (T0 - B0).normalized()
nail0 = (W0.to_3x3() @ pb.z_axis).normalized()
seg = T0 - H0


def near_distal(p):
    t = (p - H0).dot(seg) / seg.length_squared
    if t < 0.0 or t > 1.4:
        return False
    q = H0 + seg * min(t, 1.0)
    return (p - q).length < 0.012


tipv = [p for p in pts if near_distal(p)]
print("distal verts", len(tipv), "of", len(pts))


def frame(a, b):
    a = a.normalized()
    b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


# finger direction: from lower right, into the wall and up; nail toward the room/camera side
D = (W_IN * 0.62 + UP * 0.22 + Vector((-0.70, 0.0, 0.0))).normalized()   # forward into the wall, a little up/left
NT = -UP * 1.0 + W_IN * 0.30   # bone z axis is the palm side on this rig: palm faces down                      # nail up: palm faces down
Rm = frame(D, NT) @ frame(fdir0, nail0).transposed()


def place(target, depth=0.0, extra=Vector()):
    """rig world matrix so the most-inward pad vertex touches target (pressed depth along W_IN)."""
    best = max(tipv, key=lambda p: (Rm @ p).dot(W_IN))
    t = target + W_IN * depth - Rm @ best + extra
    return Matrix.Translation(t) @ Rm.to_4x4() @ W0


# collision report: all hand vertices vs the panel face and the keycaps
panel_y = f2b(0, 0, 2.0).y
key_front_y = f2b(0, 0, 8.2).y


def check(mat, label):
    worst = 0.0
    for p in pts:
        q = mat @ (W0.inverted() @ p)
        pen = q.dot(W_IN) - panel_y * W_IN.y  # >0 means behind the panel face
        worst = max(worst, pen)
    print("COLLIDE %-10s max penetration past panel face %.2f mm" % (label, worst * 1000))


liv_top = f2b(95.25, 30.0, 8.2)


def cap_x(p):
    return 24.0 + 0.6 * p


def cap_top(p):
    return f2b(cap_x(p), 0.0, 13.8)


check(place(liv_top, 0.0028), "key")
check(place(cap_top(50)), "cap")

AWAY = -D * 0.30 - UP * 0.05 + Vector((0.16, 0, 0))   # back into the room and down, out of frame


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a.lerp(b, smooth(u))


press = {29: 0, 30: 0.7, 31: 1.4, 32: 2.1, 33: 2.8, 34: 2.8, 35: 2.8, 36: 2.0, 37: 1.4, 38: 0.6}


def pose_at(f):
    """(target point, press depth m, offset) for frame f"""
    p, L = pct[f]
    hover_key = N_OUT * 0.010
    if f <= 8:
        return liv_top, 0.0, AWAY
    if f <= 24:   # approach with a slight overshoot-free ease
        return liv_top, 0.0, lerp(AWAY, hover_key, (f - 8) / 16)
    if f <= 29:
        return liv_top, 0.0, lerp(hover_key, Vector(), (f - 24) / 5)
    if f <= 38:
        return liv_top, press.get(f, 0) * MM, Vector()
    lift = N_OUT * 0.014
    if f <= 46:
        return liv_top, 0.0, lerp(Vector(), lift, (f - 38) / 8)
    c20 = cap_top(20.0)
    over_cap = (c20 - liv_top) + N_OUT * 0.012
    if f <= 72:
        return liv_top, 0.0, lerp(lift, over_cap, (f - 46) / 26)
    if f <= 82:
        return c20, 0.0, lerp(N_OUT * 0.012, Vector(), (f - 72) / 10)
    if f <= 186:
        return cap_top(p), 0.0003, Vector()   # pad resting on the cap, pushing it
    c85 = cap_top(85.0)
    if f <= 196:
        return c85, 0.0, lerp(Vector(), N_OUT * 0.015, (f - 186) / 10)
    return c85, 0.0, lerp(N_OUT * 0.015, AWAY + (liv_top - c85), (f - 196) / 26)


rig.rotation_mode = "QUATERNION"
for f in range(1, N + 1):
    tgt, depth, off = pose_at(f)
    rig.matrix_world = place(tgt, depth, off)
    rig.keyframe_insert("location", frame=f)
    rig.keyframe_insert("rotation_quaternion", frame=f)
    rig.keyframe_insert("scale", frame=f)

# camera further back so hand and deck share the frame (a real hand is bigger than the deck)
cam = sc.camera
cam.animation_data_clear()
deck_c = f2b(53.7, 19.33, 0.0)
cam.data.lens = 50
cam.data.dof.aperture_fstop = 5.6
tgt = bpy.data.objects["CamTarget"]
tgt.location = deck_c + Vector((0.03, 0, 0.0))
for n in ("Cylinder", "SconceShade", "SconceBulb"):   # wall lamp to the upper right, in frame
    o = bpy.data.objects.get(n)
    if o:
        o.location.x += 0.47
        o.location.z += 0.0
cam.location = deck_c + Vector((-0.13, -0.50, 0.06))
cam.keyframe_insert("location", frame=1)
cam.location = deck_c + Vector((-0.11, -0.44, 0.07))
cam.keyframe_insert("location", frame=N)
sc.render.filepath = "//frames_v2/frame_"
sc.render.use_overwrite = False
sc.render.use_placeholder = True
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
print("SAVED", OUT)
