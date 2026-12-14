# Blender 5.x: homefade pine deck on a living-room wall, Cycles/OptiX, 8 s animation.
# blender -b --factory-startup -P build_scene.py -- <render folder>
# Saves <render>/homefade_pine_deck_packed.blend (output //frames/frame_####.png,
# placeholders on, overwrite off, so several PCs can render the same range).
import math
import os
import sys
import bpy
from mathutils import Matrix, Vector

R = sys.argv[-1]
GLB = os.path.join(R, "homefade_pine_deck.glb")
BLEND = os.path.join(R, "homefade_pine_deck_packed.blend")
FPS, N = 30, 240
MM = 0.001
pct = {}
for line in open(os.path.join(R, "seq", "fader_pct.txt")):
    f, p, L = line.split()
    pct[int(f)] = (float(p), float(L))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
root = bpy.data.objects["homefade_with_screenkey"]


def kids(o):
    out = []
    for c in o.children:
        out.append(c)
        out += kids(c)
    return out


def delete(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


# drop what can't be seen (inside the closed box, back against the wall) + pixel screens
for n in ("homefade_copper001",):
    o = bpy.data.objects.get(n)
    if o:
        delete(kids(o) + [o])
def delete_tree(pred):
    names = [o.name for o in bpy.data.objects if pred(o)]
    for n in names:
        o = bpy.data.objects.get(n)
        if o is not None:
            delete(kids(o) + [o])


delete_tree(lambda o: o.name.startswith("homefade_PCBA") and o.type == "EMPTY")
delete_tree(lambda o: o.name.startswith("Screen_") and o.type == "EMPTY")
delete_tree(lambda o: o.name.startswith("LCD_ActiveArea"))

# ---- deck placement: FreeCAD +X (slider max) -> up, +Z (panel normal) -> -Y (room), back on wall
Rm = Matrix(((0, -1, 0), (0, 0, -1), (1, 0, 0)))  # columns: fX->Z, fY->-X, fZ->-Y
ENC_C = Vector((53.7, 19.33, -32.5)) * MM        # enclosure centre (X,Y) at its back face
DECK_AT = Vector((0.0, 0.0, 1.30))
M = Matrix.Translation(DECK_AT) @ Rm.to_4x4() @ Matrix.Translation(-ENC_C)
root.matrix_world = M
bpy.context.view_layer.update()


def f2b(x, y, z):  # FreeCAD mm -> Blender world
    return M @ Vector((x * MM, y * MM, z * MM))


N_OUT = (Rm @ Vector((0, 0, 1))).normalized()   # panel normal in world (-Y)

# ---- materials
def mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def set_mat(o, m):
    if o.type != "MESH":
        return
    if not o.data.materials:
        o.data.materials.append(m)
    for i in range(len(o.data.materials)):
        o.data.materials[i] = m
    for s in o.material_slots:
        s.link = "DATA"


# pine
pine, nd, lk, bs = mat("Pine")
tc = nd.new("ShaderNodeTexCoord")
mp = nd.new("ShaderNodeMapping")
mp.inputs["Scale"].default_value = (0.06, 1.0, 1.0)     # stretch along the slider (grain direction)
mp.inputs["Location"].default_value = (0.0, 0.031, 0.21)  # ring centre off the board -> arches
mp.inputs["Rotation"].default_value = (0.0, math.radians(2.5), math.radians(1.2))  # tilt: cathedral arches
lk.new(tc.outputs["Object"], mp.inputs["Vector"])
nz = nd.new("ShaderNodeTexNoise")
nz.inputs["Scale"].default_value = 6.0
nz.inputs["Detail"].default_value = 6.0
lk.new(mp.outputs["Vector"], nz.inputs["Vector"])
mix = nd.new("ShaderNodeMix")
mix.data_type = "VECTOR"
mix.inputs["Factor"].default_value = 0.02
lk.new(mp.outputs["Vector"], mix.inputs[4])
lk.new(nz.outputs["Color"], mix.inputs[5])
wv = nd.new("ShaderNodeTexWave")
wv.wave_type = "RINGS"
wv.rings_direction = "X"
wv.wave_profile = "SAW"
wv.inputs["Scale"].default_value = 38.0
wv.inputs["Distortion"].default_value = 2.0
wv.inputs["Detail"].default_value = 3.0
wv.inputs["Detail Roughness"].default_value = 0.6
lk.new(mix.outputs[1], wv.inputs["Vector"])
cr = nd.new("ShaderNodeValToRGB")
e = cr.color_ramp.elements
e[0].position, e[0].color = 0.0, (0.72, 0.50, 0.22, 1)
e[1].position, e[1].color = 0.66, (0.86, 0.68, 0.38, 1)
e3 = e.new(0.88)
e3.color = (0.45, 0.25, 0.07, 1)
e4 = e.new(1.0)
e4.color = (0.64, 0.43, 0.17, 1)
lk.new(wv.outputs["Fac"], cr.inputs["Fac"])
fine = nd.new("ShaderNodeTexNoise")
fine.inputs["Scale"].default_value = 900.0
lk.new(mp.outputs["Vector"], fine.inputs["Vector"])
hsv = nd.new("ShaderNodeMix")
hsv.data_type = "RGBA"
hsv.blend_type = "MULTIPLY"
hsv.inputs["Factor"].default_value = 0.10
lk.new(cr.outputs["Color"], hsv.inputs[6])
lk.new(fine.outputs["Color"], hsv.inputs[7])
lk.new(hsv.outputs[2], bs.inputs["Base Color"])
rr = nd.new("ShaderNodeMapRange")
rr.inputs[3].default_value, rr.inputs[4].default_value = 0.42, 0.60
lk.new(wv.outputs["Fac"], rr.inputs[0])
lk.new(rr.outputs[0], bs.inputs["Roughness"])
bs.inputs["Coat Weight"].default_value = 0.25
bs.inputs["Coat Roughness"].default_value = 0.25
bs.inputs["Sheen Weight"].default_value = 0.15
bm = nd.new("ShaderNodeBump")
bm.inputs["Strength"].default_value = 0.08
bm.inputs["Distance"].default_value = 0.0002
lk.new(wv.outputs["Fac"], bm.inputs["Height"])
lk.new(bm.outputs["Normal"], bs.inputs["Normal"])

abs_w, _, _, b = mat("KeycapABS")
b.inputs["Base Color"].default_value = (0.86, 0.85, 0.81, 1)
b.inputs["Roughness"].default_value = 0.38
b.inputs["Subsurface Weight"].default_value = 0.25
b.inputs["Subsurface Radius"].default_value = (1.0, 0.8, 0.6)
b.inputs["Subsurface Scale"].default_value = 0.0015
capm, _, _, b = mat("FaderCapABS")
b.inputs["Base Color"].default_value = (0.88, 0.86, 0.80, 1)
b.inputs["Roughness"].default_value = 0.45
b.inputs["Subsurface Weight"].default_value = 0.2
b.inputs["Subsurface Scale"].default_value = 0.0015
linem, _, _, b = mat("CapLine")
b.inputs["Base Color"].default_value = (0.01, 0.01, 0.01, 1)
b.inputs["Roughness"].default_value = 0.5
glass, _, _, b = mat("LensBlackGlass")
b.inputs["Base Color"].default_value = (0.004, 0.004, 0.005, 1)
b.inputs["Roughness"].default_value = 0.08
b.inputs["Coat Weight"].default_value = 1.0
b.inputs["Coat Roughness"].default_value = 0.02
steel, _, _, b = mat("Steel")
b.inputs["Base Color"].default_value = (0.62, 0.63, 0.65, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.35

for o in bpy.data.objects:
    n = o.name
    if n.startswith("Pine_Enclosure"):
        set_mat(o, pine)
    elif n.startswith("Fader_Cap_Line"):
        set_mat(o, linem)
    elif n.startswith("Fader_Cap"):
        set_mat(o, capm)
    elif n.startswith("S1-KEY-PLASTIC"):
        set_mat(o, abs_w)
    elif n.startswith("S1-KEY-LENS"):
        set_mat(o, glass)
    elif n.startswith("Alps_") or n.startswith("Lever"):
        set_mat(o, steel)
    if o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
        try:
            o.data.set_sharp_from_angle(angle=math.radians(35))
        except Exception:
            pass

# ---- screens: textured, emissive, under a clear coat (glass), content up = slider max end
KEYS = [("living", "ScreenKey_1_Living", 95.25), ("kitchen", "ScreenKey_2_Kitchen", 67.25),
        ("fan", "ScreenKey_3_Fan", 39.25), ("sonos", "ScreenKey_4_Sonos", 11.25)]
AA, AA_DY, LENS_TOP = 15.21, 1.555, 8.2
screens = {}
for name, parent, kx in KEYS:
    x0, x1 = kx - AA / 2, kx + AA / 2
    yc = 30.0 + AA_DY
    y0, y1 = yc - AA / 2, yc + AA / 2
    z = LENS_TOP + 0.02
    me = bpy.data.meshes.new("screen_" + name)
    vs = [(x0, y1, z), (x0, y0, z), (x1, y0, z), (x1, y1, z)]
    me.from_pydata([tuple(c * MM for c in v) for v in vs], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = (u, v)
    ob = bpy.data.objects.new("Screen_" + name, me)
    sc.collection.objects.link(ob)
    ob.parent = root
    m, nd, lk, b = mat("LCD_" + name)
    img = bpy.data.images.load(os.path.join(R, "seq", name, "0001.png"))
    img.source = "SEQUENCE"
    img.filepath = "//seq/%s/0001.png" % name
    tx = nd.new("ShaderNodeTexImage")
    tx.image = img
    tx.interpolation = "Closest"
    tx.image_user.frame_duration = N
    tx.image_user.frame_start = 1
    tx.image_user.frame_offset = 0
    tx.image_user.use_auto_refresh = True
    b.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1)
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.02
    lk.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.0
    me.materials.append(m)
    screens[name] = ob

# ---- animated groups: Living key press, fader lever + cap
def group(name, objs):
    e = bpy.data.objects.new(name, None)
    sc.collection.objects.link(e)
    e.parent = root
    e.matrix_parent_inverse = Matrix()
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = e
        o.matrix_world = mw
    return e


bpy.context.view_layer.update()
liv = bpy.data.objects["ScreenKey_1_Living"]
moving = [o for o in kids(liv) if o.type == "MESH" and o.name.split(".")[0] in
          ("S1-KEY-PLASTIC_1", "S1-KEY-LENS_1", "S1-LCD-085_1", "S1-MAIN-PAOMIAN_1_1",
           "S1-MAIN-PAOMIAN_1_2")]
press = group("LivingKeyPress", moving + [screens["living"]])
slider = group("FaderSlider", [o for o in bpy.data.objects
                                if o.name.startswith(("Fader_Cap", "Lever"))])


def cap_x(p):
    return 24.0 + 0.6 * p


for f in range(1, N + 1):
    p, L = pct[f]
    slider.location = Vector(((cap_x(p) - 63.0) * MM, 0, 0))
    slider.keyframe_insert("location", frame=f)
press_curve = {1: 0, 29: 0, 31: -1.4, 33: -2.8, 35: -2.8, 38: -1.0, 40: 0}
for f, dz in press_curve.items():
    press.location = Vector((0, 0, dz * MM))
    press.keyframe_insert("location", frame=f)

# ---- room: wall, floor hint, sconce, ceiling light
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0.0005, 1.3), rotation=(math.radians(90), 0, 0))
wall = bpy.context.object
wall.name = "Wall"
wm, nd, lk, b = mat("WallPaint")
b.inputs["Base Color"].default_value = (0.36, 0.42, 0.37, 1)   # soft sage paint
b.inputs["Roughness"].default_value = 0.92
wn = nd.new("ShaderNodeTexNoise")
wn.inputs["Scale"].default_value = 900.0
wn.inputs["Detail"].default_value = 8.0
wb = nd.new("ShaderNodeBump")
wb.inputs["Strength"].default_value = 0.12
wb.inputs["Distance"].default_value = 0.0003
lk.new(wn.outputs["Fac"], wb.inputs["Height"])
lk.new(wb.outputs["Normal"], b.inputs["Normal"])
wall.data.materials.append(wm)

# wall sconce, up-left of the deck: brass bracket + linen drum shade, 2700 K bulb inside
SC = Vector((-0.25, -0.10, 1.45))
bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.10, location=(SC.x, -0.05, SC.z - 0.05),
                                    rotation=(math.radians(90), 0, 0))
arm = bpy.context.object
brass, _, _, b = mat("Brass")
b.inputs["Base Color"].default_value = (0.80, 0.60, 0.33, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.28
arm.data.materials.append(brass)
bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=0.12, location=SC, vertices=64, end_fill_type="NOTHING")
shade = bpy.context.object
shade.name = "SconceShade"
sm, nd, lk, b = mat("LinenShade")
b.inputs["Base Color"].default_value = (0.92, 0.88, 0.80, 1)
b.inputs["Roughness"].default_value = 0.9
b.inputs["Transmission Weight"].default_value = 0.0
b.inputs["Subsurface Weight"].default_value = 0.0
tr = nd.new("ShaderNodeBsdfTranslucent")
tr.inputs["Color"].default_value = (1.0, 0.80, 0.55, 1)
mx = nd.new("ShaderNodeMixShader")
mx.inputs["Fac"].default_value = 0.55
outn = nd["Material Output"]
lk.new(b.outputs["BSDF"], mx.inputs[1])
lk.new(tr.outputs["BSDF"], mx.inputs[2])
lk.new(mx.outputs["Shader"], outn.inputs["Surface"])
shade.data.materials.append(sm)
sm.use_backface_culling = False
bpy.ops.object.light_add(type="POINT", location=SC)
bulb = bpy.context.object
bulb.name = "SconceBulb"
bulb.data.shadow_soft_size = 0.02
bulb.data.color = (1.0, 0.66, 0.36)
bpy.ops.object.light_add(type="AREA", location=(0.2, -1.6, 2.6))
ceil = bpy.context.object
ceil.name = "RoomCeilingLight"
ceil.data.shape = "DISK"
ceil.data.size = 0.5
ceil.data.color = (1.0, 0.70, 0.42)
ceil.rotation_euler = (math.radians(35), 0, 0)
SCONCE_W, CEIL_W = 14.0, 260.0


def lvl(L):
    return (L / 100.0) ** 1.6


for f in range(1, N + 1):
    p, L = pct[f]
    k = lvl(L)
    bulb.data.energy = SCONCE_W * k
    bulb.data.keyframe_insert("energy", frame=f)
    ceil.data.energy = CEIL_W * k
    ceil.data.keyframe_insert("energy", frame=f)
# dusk fill (window light from the right, cool, constant)
bpy.ops.object.light_add(type="AREA", location=(1.6, -1.2, 1.5))
win = bpy.context.object
win.name = "WindowFill"
win.data.size = 1.2
win.data.energy = 18.0
win.data.color = (0.62, 0.72, 1.0)
win.rotation_euler = (math.radians(90), 0, math.radians(55))
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.010, 0.012, 0.018, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

# ---- finger: stylised index finger from lower right
def finger_mesh():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0085, segments=48, ring_count=24, location=(0, 0, 0.0085))
    tip = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0085, depth=0.30, vertices=48, location=(0, 0, 0.0085 + 0.15))
    body = bpy.context.object
    bpy.ops.object.select_all(action="DESELECT")
    tip.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    o = bpy.context.object
    for v in o.data.vertices:   # taper: 8.5 mm at the tip to ~12 mm at the knuckles
        z = max(v.co.z - 0.0085, 0.0)
        k = 1.0 + min(z, 0.09) * 3.6
        v.co.x *= k
        v.co.y *= k * 0.88
    bpy.ops.object.shade_smooth()
    mod = o.modifiers.new("sub", "SUBSURF")
    mod.levels = mod.render_levels = 1
    # fingernail on the back of the finger (+Y local)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=32, ring_count=16)
    nail = bpy.context.object
    nail.scale = (0.0062, 0.0016, 0.0085)
    nail.location = (0.0, 0.0066, 0.0125)
    nail.rotation_euler = (math.radians(-8), 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    nm, _, _, nb = mat("Nail")
    nb.inputs["Base Color"].default_value = (0.86, 0.66, 0.60, 1)
    nb.inputs["Roughness"].default_value = 0.25
    nb.inputs["Subsurface Weight"].default_value = 0.5
    nb.inputs["Subsurface Scale"].default_value = 0.001
    nail.data.materials.append(nm)
    nail.parent = o
    return o


finger = finger_mesh()
finger.name = "Finger"
skin, _, _, b = mat("Skin")
b.inputs["Base Color"].default_value = (0.78, 0.55, 0.45, 1)
b.inputs["Roughness"].default_value = 0.45
b.inputs["Subsurface Weight"].default_value = 1.0
b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
b.inputs["Subsurface Scale"].default_value = 0.004
b.inputs["Coat Weight"].default_value = 0.1
finger.data.materials.append(skin)
d = Vector((-0.62, 0.62, 0.48)).normalized()          # pointing direction (into the wall, up-left)
finger.rotation_mode = "QUATERNION"
finger.rotation_quaternion = (-d).to_track_quat("Z", "Y")
liv_top = f2b(95.25, 30.0, 8.2)
FAR = liv_top + Vector((0.22, -0.12, -0.18))


def cap_top(p):
    return f2b(cap_x(p), 0.0, 13.8)


def tip_at(f):
    p, L = pct[f]
    def lerp(a, b, u):
        u = min(max(u, 0.0), 1.0)
        u = u * u * (3 - 2 * u)
        return a.lerp(b, u)
    near_key = liv_top + N_OUT * 0.006
    if f <= 12:
        return FAR
    if f <= 27:
        return lerp(FAR, near_key, (f - 12) / 15)
    if f <= 29:
        return lerp(near_key, liv_top, (f - 27) / 2)
    if f <= 38:
        dz = {29: 0, 30: -0.7, 31: -1.4, 32: -2.1, 33: -2.8, 34: -2.8, 35: -2.8, 36: -2.0, 37: -1.4, 38: -0.6}
        return liv_top + N_OUT * (dz.get(f, 0) * MM)
    up = liv_top + N_OUT * 0.012
    above_cap = cap_top(20.0) + N_OUT * 0.010
    if f <= 46:
        return lerp(liv_top, up, (f - 38) / 8)
    if f <= 74:
        return lerp(up, above_cap, (f - 46) / 28)
    if f <= 84:
        return lerp(above_cap, cap_top(20.0), (f - 74) / 10)
    if f <= 186:
        return cap_top(p)
    lift = cap_top(85.0) + N_OUT * 0.012
    if f <= 196:
        return lerp(cap_top(85.0), lift, (f - 186) / 10)
    return lerp(lift, FAR + Vector((0, 0, 0.12)), (f - 196) / 30)


for f in range(1, N + 1):
    finger.location = tip_at(f) + N_OUT * 0.0002
    finger.keyframe_insert("location", frame=f)

# ---- camera: 3/4 view from lower right, slow push-in, shallow DOF on the deck
deck_c = f2b(53.7, 19.33, 0.0)
bpy.ops.object.camera_add()
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 35
cam.data.sensor_width = 36
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 4.0
tgt = bpy.data.objects.new("CamTarget", None)
sc.collection.objects.link(tgt)
tgt.location = deck_c + Vector((-0.06, 0, 0.0))
cam.data.dof.focus_object = tgt
tc_ = cam.constraints.new("TRACK_TO")
tc_.target = tgt
tc_.track_axis = "TRACK_NEGATIVE_Z"
tc_.up_axis = "UP_Y"
cam.location = deck_c + Vector((0.12, -0.30, 0.03))
cam.keyframe_insert("location", frame=1)
cam.location = deck_c + Vector((0.09, -0.255, 0.04))
cam.keyframe_insert("location", frame=N)

# ---- render settings
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device = "GPU"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for dv in prefs.devices:
    dv.use = dv.type == "OPTIX"
cy.samples = 256
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.015
cy.use_denoising = True
cy.denoiser = "OPTIX"
cy.max_bounces = 12
cy.diffuse_bounces = 6
cy.glossy_bounces = 6
cy.transmission_bounces = 8
cy.caustics_reflective = False
cy.caustics_refractive = False
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, N
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.9
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "8"
sc.render.filepath = "//frames/frame_"
sc.render.use_overwrite = False
sc.render.use_placeholder = True
sc.render.use_persistent_data = True

bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
try:
    bpy.ops.file.pack_all()
except Exception as ex:
    print("pack_all:", ex)
for im in bpy.data.images:
    print("IMG", im.name, im.source, im.filepath, bool(im.packed_file))
bpy.ops.wm.save_as_mainfile(filepath=BLEND, relative_remap=True)
print("SAVED", BLEND)
