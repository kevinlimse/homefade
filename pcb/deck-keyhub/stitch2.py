"""2-layer GND stitching: drop a via on a 2.5 mm grid wherever it clears all non-GND copper, refill."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM

gnd = b.GetNetsByName()["GND"]
bb = b.GetBoardEdgesBoundingBox(); bb.Inflate(-mm(1.5))
items = [t for t in b.GetTracks() if t.GetNetCode() != gnd.GetNetCode()] + list(b.GetPads())
holes = [f.GetPosition() for f in b.GetFootprints() if f.GetReference().startswith("H")]
n = 0
x = bb.GetLeft()
while x < bb.GetRight():
    y = bb.GetTop()
    while y < bb.GetBottom():
        p = pcbnew.VECTOR2I(int(x), int(y))
        if all((p - h).EuclideanNorm() > mm(4.2) for h in holes):
            v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(mm(0.7)); v.SetDrill(mm(0.35)); v.SetNet(gnd)
            s = v.GetEffectiveShape(pcbnew.F_Cu)
            if not any(s.Collide(it.GetEffectiveShape(L), mm(0.35)) for it in items for L in (pcbnew.F_Cu, pcbnew.B_Cu) if it.IsOnLayer(L)):
                b.Add(v); n += 1
        y += mm(2.5)
    x += mm(2.5)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1]); print("vias", n)
