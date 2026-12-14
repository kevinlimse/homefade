"""Pre-route the ScreenKey connector column (locked) so the 1.25 mm pin field is clean:
bus pins run straight down the column (DC/CLK on B.Cu, DIN/GND/3V3/BL/RST on F.Cu);
KEYn (pin 1) and CSn (pin 3) escape down on F.Cu."""
import sys, pcbnew
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
pads = {}
for f in b.GetFootprints():
    if f.GetReference().startswith("K"):
        for p in f.Pads():
            pads[(int(f.GetReference()[1:]), int(p.GetNumber()))] = p
def seg(a, c, layer, net, w=0.3):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(c[0]), mm(c[1])))
    t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net); t.SetLocked(True); b.Add(t)
P = lambda p: (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))
for k in range(1, 6):
    for pin in (2, 4, 5, 6, 7, 8, 9):
        a, c = pads[(k, pin)], pads[(k + 1, pin)]
        seg(P(a), P(c), pcbnew.B_Cu if pin in (2, 4) else pcbnew.F_Cu, a.GetNet())
# tie the GND bus into the pours at both ends
for k, dx in ((1, -3.2), (6, 3.2)):
    x, y = P(pads[(k, 6)])
    seg((x, y), (x + dx, y), pcbnew.F_Cu, pads[(k, 6)].GetNet(), 0.5)
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x + dx), mm(y))); v.SetWidth(mm(0.7)); v.SetDrill(mm(0.35))
    v.SetNet(pads[(k, 6)].GetNet()); v.SetLocked(True); b.Add(v)
b.Save(sys.argv[1])
