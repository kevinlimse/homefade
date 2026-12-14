"""homefade deck render: 1 Alps 60 mm motor fader + 6 Waveshare 0.85in ScreenKeys (3 rows x 2 cols).

Run with Blender 4.2+ (or the bpy module):
  blender -b -P render_deck.py -- <out_dir> [samples] [res_percent] [cams]
  cams = comma list of: hero, front, side   (default hero,front)
Screen images are read from ./tex next to this script.
Top/bottom key rows are centred on the knob's two end positions (travel 60 mm -> row pitch 30 mm).
"""
import bpy, bmesh, math, os, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
here = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(argv[0]) if argv else os.path.join(here, "out")
SAMPLES = int(argv[1]) if len(argv) > 1 else 128
RES = int(argv[2]) if len(argv) > 2 else 100
CAMS = (argv[3] if len(argv) > 3 else "hero,front").split(",")
os.makedirs(OUT, exist_ok=True)
MM = 0.001

# ------------------------------------------------------------------ layout (mm)
TRAVEL = 60.0
KNOB_POS = 0.65                      # 65 % -> matches "Living 65%" on the active key
COLS_X = [30.0, 54.0]                # key column centres (fader slot at x = 0)
ROWS_Y = [TRAVEL / 2, 0.0, -TRAVEL / 2]
KEY = 18.0
BOX_X0, BOX_X1 = -17.0, 71.0
BOX_Y = 116.0
DEPTH = 26.0
PLATE = 2.0
TOP = DEPTH + PLATE

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, color, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if coat:
        p.inputs["Coat Weight"].default_value = coat
    return m


def box(name, cx, cy, z0, sx, sy, sz, m, bevel=0.0, segs=6):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx * MM, cy * MM, (z0 + sz / 2) * MM))
    o = bpy.context.object
    o.name = name
    o.scale = (sx * MM, sy * MM, sz * MM)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel * MM
        b.segments = segs
        b.limit_method = "ANGLE"
    o.data.materials.append(m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def tapered(name, cx, cy, z0, s0, s1, h, m, bevel=1.2):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = []
    for z, s in ((z0, s0), (z0 + h, s1)):
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(bm.verts.new(((cx + dx * s / 2) * MM, (cy + dy * s / 2) * MM, z * MM)))
    bm.faces.new(vs[0:4][::-1]); bm.faces.new(vs[4:8])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vs[i], vs[j], vs[4 + j], vs[4 + i]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel * MM; b.segments = 6
    o.data.materials.append(m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def screen_mat(img):
    m = bpy.data.materials.new("screen_" + os.path.basename(img))
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(img)
    p.inputs["Base Color"].default_value = (0.005, 0.005, 0.005, 1)
    p.inputs["Roughness"].default_value = 0.35
    p.inputs["Specular IOR Level"].default_value = 0.08
    nt.links.new(t.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 3.0
    return m


# ------------------------------------------------------------------ materials
m_wall = mat("wall", (0.85, 0.83, 0.79), 0.9)
m_body = mat("body", (0.035, 0.036, 0.04), 0.55)
m_plate = mat("plate", (0.30, 0.31, 0.33), 0.5, metal=1.0)       # anodised space grey
m_black = mat("void", (0.002, 0.002, 0.002), 0.9)
m_tick = mat("tick", (0.85, 0.85, 0.85), 0.6)
m_knob = mat("knob", (0.02, 0.02, 0.022), 0.6)
m_line = mat("knobline", (0.95, 0.55, 0.12), 0.4)
m_cap = mat("keycap", (0.86, 0.86, 0.84), 0.35, coat=0.3)
m_sw = mat("switch", (0.05, 0.05, 0.05), 0.5)

# ------------------------------------------------------------------ geometry
bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0))
bpy.context.object.data.materials.append(m_wall)

cx = (BOX_X0 + BOX_X1) / 2
W = BOX_X1 - BOX_X0
box("body", cx, 0, 0, W, BOX_Y, DEPTH, m_body, bevel=4)
plate = box("plate", cx, 0, DEPTH - 0.2, W - 2.2, BOX_Y - 2.2, PLATE + 0.2, m_plate, bevel=1.0, segs=4)
# fader slot
cut = box("slotcut", 0, 0, DEPTH - 3, 3.2, TRAVEL + 3.2, 10, m_black)
bmod = plate.modifiers.new("slot", "BOOLEAN"); bmod.object = cut; bmod.operation = "DIFFERENCE"
plate.modifiers.move(1, 0)
cut.hide_render = True; cut.hide_viewport = True
box("slotfloor", 0, 0, DEPTH - 6, 6, TRAVEL + 8, 1, m_black)
# scale ticks left of the slot
for i in range(11):
    y = -TRAVEL / 2 + i * TRAVEL / 10
    ln = 5.0 if i in (0, 5, 10) else 3.0
    box(f"tick{i}", -11.5 + (5 - ln) / 2, y, TOP, ln, 0.45, 0.04, m_tick)
# fader knob (cap across the slot) + stem
ky = -TRAVEL / 2 + KNOB_POS * TRAVEL
box("stem", 0, ky, DEPTH - 4, 2.0, 1.2, 8.5, m_sw)
box("knob", 0, ky, TOP + 0.6, 15.0, 11.0, 11.0, m_knob, bevel=2.0)
box("knobline", 0, ky, TOP + 11.6, 13.0, 1.2, 0.05, m_line)
# ScreenKeys: switch housing, tapered white cap, LCD
n = 0
for y in ROWS_Y:
    for x in COLS_X:
        n += 1
        box(f"sw{n}", x, y, TOP, 14.5, 14.5, 3.5, m_sw, bevel=0.6)
        tapered(f"cap{n}", x, y, TOP + 3.5, KEY, KEY - 1.6, 7.0, m_cap)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x * MM, y * MM, (TOP + 10.52) * MM))
        s = bpy.context.object
        s.name = f"lcd{n}"
        s.scale = (13.6 * MM, 13.6 * MM, 1)
        s.data.materials.append(screen_mat(os.path.join(here, "tex", f"k{n}.png")))

# ------------------------------------------------------------------ lights / world
def area(name, loc, size, energy, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.name = name
    l.data.size = size
    l.data.energy = energy
    l.data.color = color
    return l

target = bpy.data.objects.new("target", None)
sc.collection.objects.link(target)
target.location = (cx * MM, 0, TOP * 0.6 * MM)
for l in (area("key", (-0.25, 0.30, 0.45), 0.35, 6, (1, 0.96, 0.9)),
          area("fill", (0.35, -0.25, 0.30), 0.5, 2, (0.85, 0.9, 1.0)),
          area("rim", (0.10, 0.45, 0.12), 0.2, 2)):
    c = l.constraints.new("TRACK_TO"); c.target = target
w = bpy.data.worlds.new("w"); sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.025, 1)

# ------------------------------------------------------------------ cameras
CAMS_DEF = {
    "hero":  ((0.17, -0.17, 0.33), 60),
    "front": ((cx * MM, -0.02, 0.42), 70),
    "side":  ((-0.26, -0.10, 0.12), 70),
}
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                sc.cycles.device = "GPU"
                print("render device:", dev)
                break
        except TypeError:
            continue
except Exception as e:
    print("GPU setup skipped:", e)
sc.render.resolution_x, sc.render.resolution_y = 2400, 1600
sc.render.resolution_percentage = RES
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"

for name in CAMS:
    loc, lens = CAMS_DEF[name]
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cd.dof.use_dof = name == "hero"
    cd.dof.focus_object = target; cd.dof.aperture_fstop = 5.6
    co = bpy.data.objects.new("cam_" + name, cd); sc.collection.objects.link(co)
    co.location = loc
    c = co.constraints.new("TRACK_TO"); c.target = target
    if name == "front":
        sc.render.resolution_x, sc.render.resolution_y = 1600, 2000
    else:
        sc.render.resolution_x, sc.render.resolution_y = 2400, 1600
    sc.camera = co
    sc.render.filepath = os.path.join(OUT, f"homefade-deck-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "homefade-deck.blend"))
