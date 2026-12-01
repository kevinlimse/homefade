import json, sys, cadquery as cq
tr = json.load(open("traces.json")); po = json.load(open("pour.json"))
def ring(pts):
    q = []
    for p in pts:
        if not q or abs(p[0]-q[-1][0]) + abs(p[1]-q[-1][1]) > 1e-4: q.append(p)
    if len(q) > 1 and abs(q[0][0]-q[-1][0]) + abs(q[0][1]-q[-1][1]) < 1e-4: q.pop()
    if len(q) < 3: return None
    return cq.Wire.makePolygon([cq.Vector(x, y, 0) for x, y in q], close=True)
def solid(polys, z0, h):
    sol, bad = [], 0
    for p in polys:
        o = ring(p[0])
        if o is None: bad += 1; continue
        hs = [w for w in (ring(r) for r in p[1:]) if w is not None]
        try:
            f = cq.Face.makeFromWires(o, hs)
            sol.append(f.translate(cq.Vector(0, 0, z0 + (h if z0 >= 0 else 0))))
        except Exception as e:
            bad += 1
    print("solids", len(sol), "bad", bad)
    return cq.Compound.makeCompound(sol)
T = 1.6
COP = cq.Color(0.85, 0.50, 0.25); POUR = cq.Color(0.10, 0.55, 0.25)
asm = cq.Assembly(name="homefade_copper")
asm.add(solid(tr["F.Cu"], T, 0.040), name="Top_traces", color=COP)
asm.add(solid(po["F.Cu"], T, 0.030), name="Top_GND_pour", color=POUR)
asm.add(solid(tr["B.Cu"], -0.040, 0.040), name="Bottom_traces", color=COP)
asm.add(solid(po["B.Cu"], -0.030, 0.030), name="Bottom_GND_pour", color=POUR)
asm.add(solid(tr["In2.Cu"], 1.6*2/3 - 0.0175, 0.035), name="Inner2_traces", color=COP)
asm.save(sys.argv[1])
print("saved")
