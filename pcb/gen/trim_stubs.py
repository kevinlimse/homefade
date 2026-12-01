"""Remove dangling non-GND vias and track stubs, matched by end point AND length (safe)."""
import sys, re, pcbnew
pcb = sys.argv[1]; b = pcbnew.LoadBoard(pcb); b.BuildConnectivity()
pcbnew.WriteDRCReport(b, pcb + '.tr.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
hits = [(float(x), float(y), n, float(l)) for x, y, n, l in re.findall(
    r'\[track_dangling\][^\n]*\n[^\n]*\n\s*@\(([\d.]+) mm, ([\d.]+) mm\): Track \[([^\]]+)\] on \S+, length ([\d.]+) mm', open(pcb + '.tr.rpt').read())]
T = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
rm = []
for x, y, n, l in hits:
    if n == 'GND': continue
    for t in T:
        if t.GetNetname() != n or abs(pcbnew.ToMM(t.GetLength()) - l) > 0.001: continue
        ends = [t.GetStart(), t.GetEnd()]
        if any(abs(pcbnew.ToMM(e.x) - x) < 0.002 and abs(pcbnew.ToMM(e.y) - y) < 0.002 for e in ends):
            rm.append(t); break
for x, y, n in re.findall(r'\[via_dangling\][^\n]*\n[^\n]*\n\s*@\(([\d.]+) mm, ([\d.]+) mm\): Via \[([^\]]+)\]', open(pcb + '.tr.rpt').read()):
    if n == 'GND': continue
    for v in b.GetTracks():
        if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == n and abs(pcbnew.ToMM(v.GetPosition().x) - float(x)) < 0.002 and abs(pcbnew.ToMM(v.GetPosition().y) - float(y)) < 0.002:
            rm.append(v); break
for t in rm: b.Remove(t)
print('removed', len(rm))
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(pcb)
