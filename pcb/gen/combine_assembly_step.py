# Combine fader STEP + PCBA STEP into one coloured assembly STEP (pip install cadquery-ocp).
# Usage: python combine_assembly_step.py <fader.step> <pcba.step> <out.step>
import sys
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.collections import Sequence_TDF_Label as Seq
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.Interface import Interface_Static
fader, pcba, out = sys.argv[1:4]
doc=TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
from OCP.XCAFApp import XCAFApp_Application
XCAFApp_Application.GetApplication_s().InitDocument(doc)
st=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def load(p):
    before=Seq(); st.GetFreeShapes(before); n0=before.Length()
    r=STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True); r.SetLayerMode(True)
    assert r.ReadFile(p)==1; r.Transfer(doc)
    s=Seq(); st.GetFreeShapes(s); return [s.Value(i) for i in range(n0+1,s.Length()+1)]
def name(l):
    n=TDataStd_Name(); return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(),n) else ""
F=load(fader); P=load(pcba)
print("fader roots",[name(l) for l in F],"pcba roots",[name(l) for l in P])
# fader palette from homefade_assembly.FCMacro
pal={"Frame":(0.80,0.81,0.83),"RailHousing":(0.10,0.10,0.11),"PotTerminalBlock":(0.10,0.10,0.11),
     "MotorBracket":(0.60,0.61,0.63),"Motor":(0.74,0.75,0.77),"PulleyHousing":(0.10,0.10,0.11),
     "Lever":(0.80,0.81,0.83),"Pins":(0.88,0.88,0.86)}
def col(rgb): return Quantity_Color(*rgb, Quantity_TypeOfColor.Quantity_TOC_sRGB)
for root in F:
    ch=Seq(); st.GetComponents_s(root,ch)
    for i in range(1,ch.Length()+1):
        c=ch.Value(i); ref=c
        from OCP.TDF import TDF_Label
        r2=TDF_Label()
        if st.GetReferredShape_s(c,r2): ref=r2
        for lab in (c,ref):
            nm=name(lab)
            if nm in pal:
                ct.SetColor(ref,col(pal[nm]),XCAFDoc_ColorType.XCAFDoc_ColorSurf); break
top=st.NewShape(); TDataStd_Name.Set_s(top,TCollection_ExtendedString("homefade_fader_v1.2-vu_assembly"))
ident=TopLoc_Location()
for l in F: st.AddComponent(top,l,ident)
t=gp_Trsf(); t.SetTranslation(gp_Vec(0,0,-26.0-1.6))   # PCB top on fader seat plane (26 below mount surface)
for l in P: st.AddComponent(top,l,TopLoc_Location(t))
st.UpdateAssemblies()
Interface_Static.SetCVal_s("write.step.schema","AP214IS")
w=STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True)
w.Transfer(doc,STEPControl_StepModelType.STEPControl_AsIs)
print("write",w.Write(out))
