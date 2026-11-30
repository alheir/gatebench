# spot.py net.xml REF x y [REF x y ...]: move each REF to the nearest free spot around (x, y), board-relative mm
import math, sys
import pcbnew
PCB='D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'; X0,Y0,W,H=72.5,21.2,170.0,130.0
mm,MM=pcbnew.ToMM,pcbnew.FromMM
b=pcbnew.LoadBoard(PCB); F={f.GetReference():f for f in b.GetFootprints()}
EDGE_OK={'KEYBOARD1','U11','J10','J11','J12','J6','J5'}
def cy(f):
    c=f.GetCourtyard(pcbnew.F_CrtYd); r=c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return (mm(r.GetLeft())-X0,mm(r.GetTop())-Y0,mm(r.GetRight())-X0,mm(r.GetBottom())-Y0)
def put(ref,x,y):
    f=F[ref]; c=f.GetBoundingBox(False).GetCenter(); p=f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x+MM(X0+x)-c.x,p.y+MM(Y0+y)-c.y))
args=sys.argv[2:]
for i in range(0,len(args),3):
    ref,tx,ty=args[i],float(args[i+1]),float(args[i+2])
    put(ref,tx,ty); q=cy(F[ref]); hw,hh=(q[2]-q[0])/2,(q[3]-q[1])/2
    others=[cy(f) for r,f in F.items() if r!=ref and not (r=='U1')]
    others_u1=cy(F['U1'])
    done=False
    for rr in range(160):
        r=rr*0.25
        for a in range(0,360,10 if r else 360):
            x,y=tx+r*math.cos(math.radians(a)),ty+r*math.sin(math.radians(a))
            qq=(x-hw-.2,y-hh-.2,x+hw+.2,y+hh+.2)
            if ref not in EDGE_OK and (qq[0]<0.8 or qq[1]<0.8 or qq[2]>W-0.8 or qq[3]>H-0.8): continue
            ol=[o for o in others+[others_u1] if not(qq[2]<o[0] or qq[0]>o[2] or qq[3]<o[1] or qq[1]>o[3])]
            if not ol:
                put(ref,x,y); print(ref,'->',round(x,1),round(y,1)); done=True; break
        if done: break
    if not done: print(ref,'NO ROOM near',tx,ty)
b.Save(PCB)
