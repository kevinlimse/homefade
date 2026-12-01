import pcbnew, json, sys
mode = sys.argv[2]
b = pcbnew.LoadBoard(sys.argv[1])
OX, OY = 50e6, 100e6
def conv(sps):
    sps.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST)
    out = []
    for i in range(sps.OutlineCount()):
        ring = lambda c: [((c.CPoint(k).x-OX)/1e6, -(c.CPoint(k).y-OY)/1e6) for k in range(c.PointCount())]
        out.append([ring(sps.Outline(i))] + [ring(sps.Hole(i, j)) for j in range(sps.HoleCount(i))])
    return out
zones = list(b.Zones())
if mode == "traces":
    for z in zones: b.Remove(z)
res = {}
for lname in ("F.Cu", "B.Cu", "In2.Cu"):
    L = b.GetLayerID(lname)
    sps = pcbnew.SHAPE_POLY_SET()
    if mode == "traces":
        b.ConvertBrdLayerToPolygonalContours(L, sps)
    else:
        for z in zones:
            if z.IsOnLayer(L) and z.IsFilled():
                sps.BooleanAdd(z.GetFilledPolysList(L), pcbnew.SHAPE_POLY_SET.PM_FAST)
    res[lname] = conv(sps)
    print(mode, lname, len(res[lname]), sum(len(r) for p in res[lname] for r in p))
json.dump(res, open(mode + ".json", "w"))
import os; os._exit(0)
