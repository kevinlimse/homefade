"""Add the VU-board data pads (J3, back side) + R18 to the routed v1.2 board and hand-route them."""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import design as D
pcb = sys.argv[1]; proj = os.path.dirname(os.path.abspath(pcb))
b = pcbnew.LoadBoard(pcb)
STD = '/usr/share/kicad/footprints'
mm = pcbnew.FromMM
P = lambda x, y: pcbnew.VECTOR2I(mm(x + 50), mm(y + 100))
def net(n):
    ni = b.FindNet(n)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni)
    return ni
for ref in ('R18', 'J3'):
    c = next(c for c in D.C if c['ref'] == ref)
    lib, name = c['fp'].split(':')
    path = os.path.join(proj, 'homefade.pretty') if lib == D.LIB else f'{STD}/{lib}.pretty'
    f = pcbnew.FootprintLoad(path, name); f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref); f.SetValue(c['value']); x, y, r = c['pos']
    f.SetPosition(P(x, y)); f.SetOrientationDegrees(r)
    if c['dnp']:
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    b.Add(f)
    for p in f.Pads():
        p.SetNet(net(c['pins'][p.GetNumber()]))
    if ref == 'R18':
        f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.7), mm(0.7))); f.Reference().SetTextThickness(mm(0.12))
u4 = b.FindFootprintByReference('U4')
p21 = next(p for p in u4.Pads() if p.GetNumber() == '21'); p21.SetNet(net('VU_DATA_IO'))
r18 = {p.GetNumber(): p for p in b.FindFootprintByReference('R18').Pads()}
def xy(p): return pcbnew.ToMM(p.GetPosition().x) - 50, pcbnew.ToMM(p.GetPosition().y) - 100
def track(pts, n, w=0.2):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(net(n)); t.SetLocked(True); b.Add(t)
def via(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetNet(net(n)); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetLocked(True); b.Add(v)
a = xy(p21); r1 = xy(r18['1']); r2 = xy(r18['2'])
print('U4.21', a, 'R18', r1, r2)
track([a, (a[0] - 0.6, a[1]), (r1[0] + 0.4, r1[1]), r1], 'VU_DATA_IO')
track([r2, (90.2, r2[1]), (90.2, 2.4)], 'VU_DATA')
via(90.2, 2.4, 'VU_DATA')
via(88.4, 2.4, 'GND')
for d in b.GetDrawings():
    pass
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(pcb)
