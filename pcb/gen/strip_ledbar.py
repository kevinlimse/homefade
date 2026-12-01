"""Take the routed v1.1 board and remove the position LED bar (parts, their nets'
copper, and the LED row's GND vias/stubs), keeping all other routing."""
import sys, pcbnew
sys.path.insert(0, __import__('os').path.dirname(__file__))
import design as D
pcb = sys.argv[1]; b = pcbnew.LoadBoard(pcb)
DEAD = {"VLED", "SW_LED", "FB_LED", "BST_LED", "LEDBAR_IO"} | {f"LB_D{i}" for i in range(11)}
# collect everything first: SWIG lists go stale once anything is removed
FPS = [f for f in b.GetFootprints() if f.GetReference() in D.LEDBAR_REFS]
TRACKS = list(b.GetTracks())
OX, OY = 50, 100
nt = 0
for t in TRACKS:
    net = t.GetNetname()
    p = t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()
    x, y = pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY
    # LED-row GND vias + stubs were pre-routed and locked, along the +Y edge
    led_gnd = net == "GND" and t.IsLocked() and y > 6.3 and 24 < x - 0 < 93
    if net in DEAD or led_gnd:
        b.Remove(t); nt += 1
nf = len(FPS)
for f in FPS:
    b.Remove(f)
for z in list(b.Zones()):
    if z.GetNetname() in DEAD:
        b.Remove(z)
u4 = b.FindFootprintByReference("U4")
for p in u4.Pads():
    if p.GetNetname() in DEAD:
        p.SetNetCode(0)  # GPIO17 left free
for f in b.GetFootprints():
    for t in f.GraphicalItems():
        if isinstance(t, pcbnew.PCB_TEXT) and "v1.1" in t.GetText():
            t.SetText(t.GetText().replace("v1.1", "v1.2"))
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and "v1.1" in d.GetText():
        d.SetText(d.GetText().replace("v1.1", "v1.2"))
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(pcb)
print("removed footprints", nf, "tracks/vias", nt)
