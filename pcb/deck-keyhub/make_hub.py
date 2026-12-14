"""homefade deck key hub: 6x Waveshare 0.85in ScreenKey (MX1.25 / PicoBlade 9-pin)
-> ESP32-S3-DevKitC-1 (2x 1x22 female sockets, rows 22.86 mm apart).
All through-hole, 2 layers, no assembly needed.  Usage: python3 make_hub.py <out.kicad_pcb>
"""
import sys, pcbnew

OUT = sys.argv[1]
FP = "/usr/share/kicad/footprints/"
mm = pcbnew.FromMM
OX, OY = 100.0, 100.0          # board origin on the KiCad sheet
W, H = 40.0, 92.0

# ESP32-S3-DevKitC-1 header pin -> net (pin 1 = end away from the USB ports)
J1 = {1: "3V3", 2: "3V3", 3: "", 4: "CS1", 5: "CS2", 6: "CS3", 7: "CS4", 8: "CS5", 9: "CS6",
      10: "KEY1", 11: "KEY2", 12: "KEY3", 13: "", 14: "", 15: "", 16: "BL", 17: "DIN", 18: "CLK",
      19: "DC", 20: "RST", 21: "5V", 22: "GND"}
J3 = {1: "GND", 4: "KEY4", 5: "KEY5", 6: "KEY6", 7: "AUX41", 8: "AUX40", 21: "GND", 22: "GND"}
# GPIO names for silkscreen / docs
GPIO = {"CS1": 4, "CS2": 5, "CS3": 6, "CS4": 7, "CS5": 15, "CS6": 16, "KEY1": 17, "KEY2": 18,
        "KEY3": 8, "KEY4": 1, "KEY5": 2, "KEY6": 42, "BL": 10, "DIN": 11, "CLK": 12, "DC": 13,
        "RST": 14, "AUX40": 40, "AUX41": 41}
# ScreenKey 9-pin order (Waveshare docs): 1 KEY 2 DC 3 CS 4 SCLK 5 DIN 6 GND 7 VCC 8 PWM 9 RST
KEYPINS = ["KEY{n}", "DC", "CS{n}", "CLK", "DIN", "GND", "3V3", "BL", "RST"]

b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_TrackMinWidth = mm(0.2)
ds.m_MinClearance = mm(0.2)
nets = {}


def net(name):
    if not name:
        return None
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        nets[name] = ni
    return nets[name]


def place(lib, name, ref, x, y, rot=0, val=""):
    f = pcbnew.FootprintLoad(FP + lib + ".pretty", name)
    f.SetReference(ref)
    f.SetValue(val or name)
    f.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    f.SetOrientationDegrees(rot)
    f.Value().SetVisible(False)
    b.Add(f)
    return f


def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    t.SetLayer(layer)
    t.SetTextAngleDegrees(rot)
    b.Add(t)


# outline
r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetStart(pcbnew.VECTOR2I(mm(OX), mm(OY)))
r.SetEnd(pcbnew.VECTOR2I(mm(OX + W), mm(OY + H)))
r.SetLayer(pcbnew.Edge_Cuts)
r.SetWidth(mm(0.1))
b.Add(r)

# dev-board sockets (pin 1 at top, 2.54 pitch downwards)
JX1, JX3, JY = 20.0 - 11.43, 20.0 + 11.43, 26.0
for ref, x, m in (("J1", JX1, J1), ("J3", JX3, J3)):
    f = place("Connector_PinSocket_2.54mm", "PinSocket_1x22_P2.54mm_Vertical", ref, x, JY,
              val="1x22 female 2.54")
    for p in f.Pads():
        n = net(m.get(int(p.GetNumber()), ""))
        if n:
            p.SetNet(n)
text("ESP32-S3-DevKitC-1", (JX1 + JX3) / 2, 56, 1.2, rot=90)
text("USB this end", (JX1 + JX3) / 2, 90.4, 1.0)
text("3V3", JX1 - 4.6, JY, 0.8)
text("GND", JX3 + 4.6, JY, 0.8)

# 6 key connectors, PicoBlade 53047-0910 vertical (pins along X)
KX0, KY, KP = 5.0, 20.0, 6.0
for i in range(6):
    n = i + 1
    x = KX0 + i * KP
    f = place("Connector_Molex", "Molex_PicoBlade_53047-0910_1x09_P1.25mm_Vertical", f"K{n}", x, KY,
              rot=90, val="MX1.25 9P vertical")
    for p in f.Pads():
        p.SetNet(net(KEYPINS[int(p.GetNumber()) - 1].format(n=n)))
    f.Reference().SetVisible(False)
    text(f"K{n}", x, KY - 12.6, 1.0)
text("pin 1 (KEY) at bottom", 20.0, 3.0, 0.8)

# power in + aux
f = place("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J4", 2.6, 72.0, rot=0,
          val="5V IN")
for p in f.Pads():
    p.SetNet(net({"1": "5V", "2": "GND"}[p.GetNumber()]))
text("5V", 2.6, 69.6, 0.8)
text("GND", 2.6, 77.6, 0.8)
f = place("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", "J5", W - 2.6, 66.0, rot=0,
          val="AUX")
for p in f.Pads():
    p.SetNet(net({"1": "GND", "2": "3V3", "3": "AUX40", "4": "AUX41"}[p.GetNumber()]))
text("AUX", W - 2.6, 63.6, 0.8)

# mounting holes M3
for i, (x, y) in enumerate(((3.2, 3.2), (W - 3.2, 3.2), (3.2, H - 3.2), (W - 3.2, H - 3.2))):
    place("MountingHole", "MountingHole_3.2mm_M3", f"H{i + 1}", x, y, val="M3")

text("homefade key hub v1.0", W / 2, 60, 1.0, layer=pcbnew.B_SilkS)

# GND pour both layers
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(net("GND"))
    o = z.Outline()
    o.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        o.Append(mm(OX + x), mm(OY + y))
    z.SetMinThickness(mm(0.25))
    z.SetLocalClearance(mm(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    b.Add(z)

b.Save(OUT)
print("nets", len(nets), "footprints", len(b.GetFootprints()))
