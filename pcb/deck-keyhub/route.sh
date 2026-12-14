set -e
python3 make_hub.py hub.kicad_pcb >/dev/null
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('hub.kicad_pcb')
nc=b.GetDesignSettings().m_NetSettings.m_DefaultNetClass
nc.SetTrackWidth(pcbnew.FromMM(0.3)); nc.SetClearance(pcbnew.FromMM(0.2)); nc.SetViaDiameter(pcbnew.FromMM(0.7)); nc.SetViaDrill(pcbnew.FromMM(0.35))
b.Save('hub.kicad_pcb')"
python3 preroute.py hub.kicad_pcb
python3 -c "import pcbnew;b=pcbnew.LoadBoard('hub.kicad_pcb');pcbnew.ExportSpecctraDSN(b,'hub.dsn')"
timeout 400 java -jar /opt/fr/fr.jar -de hub.dsn -do hub.ses -mp ${MP:-25} > fr.log 2>&1 || true
grep -oE "score of [^)]*\)" fr.log | tail -1
python3 /mnt/project-files/fader-pcb/gen/import_ses.py hub.kicad_pcb hub.ses hub.kicad_pcb
python3 stitch2.py hub.kicad_pcb
for i in 1 2 3; do python3 /mnt/project-files/fader-pcb/gen/cleanup.py hub.kicad_pcb; done
python3 -c "
import pcbnew
b=pcbnew.LoadBoard('hub.kicad_pcb')
pcbnew.WriteDRCReport(b,'drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)"
grep -E "^\[" drc.rpt | sort | uniq -c
