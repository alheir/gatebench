import math, sys, pcbnew
P='D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'; X0,Y0=72.5,21.2
MM,mm=pcbnew.FromMM,pcbnew.ToMM
b=pcbnew.LoadBoard(P); FS=pcbnew.F_SilkS
F={f.GetReference():f for f in b.GetFootprints()}
PREF={'ANALOG':(float(sys.argv[1]),float(sys.argv[2])),'WS2812':(float(sys.argv[3]),float(sys.argv[4]))}
tabs={d.GetText():d for d in b.GetDrawings() if d.GetClass()=='PCB_TEXT' and d.IsKnockout()}
def bx(r,g=0): return (mm(r.GetLeft())-X0-g,mm(r.GetTop())-Y0-g,mm(r.GetRight())-X0+g,mm(r.GetBottom())-Y0+g)
def hit(a,c): return not(a[2]<=c[0] or a[0]>=c[2] or a[3]<=c[1] or a[1]>=c[3])
BODIES=['J1','J2','J3','J5','J6','J10','J11','J12','U11','KEYBOARD1','SW17','RV1','U9','BTN1','BTN_UP1','BTN_DOWN1','BTN_LEFT1','BTN_RIGHT1','BTN_CENTER1']
obst=[]
for f in b.GetFootprints():
    for p in f.Pads(): obst.append(bx(p.GetBoundingBox(),0.25))
    for g in f.GraphicalItems():
        if g.GetLayer()==FS: obst.append(bx(g.GetBoundingBox(),0.15))
    for t in (f.Reference(),f.Value()):
        if t.IsVisible() and t.GetLayer()==FS: obst.append(bx(t.GetBoundingBox(),0.2))
for r in BODIES:
    c=F[r].GetCourtyard(pcbnew.F_CrtYd).BBox(); q=bx(c); obst.append((q[0]+.5,q[1]+.5,q[2]-.5,q[3]-.5))
for d in b.GetDrawings():
    if d.GetLayer()==FS and d.GetText() not in PREF if d.GetClass()=='PCB_TEXT' else d.GetLayer()==FS:
        obst.append(bx(d.GetBoundingBox(),0.2))
for name,(x,y) in PREF.items():
    t=tabs[name]; t.SetTextSize(pcbnew.VECTOR2I(MM(1.3),MM(1.3))); t.SetTextThickness(MM(0.26)); t.SetTextAngleDegrees(0)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    ok=False
    for rr in range(0,49):
        r=rr*0.25
        for a in range(0,360,15 if r else 360):
            t.SetPosition(pcbnew.VECTOR2I(MM(X0+x+r*math.cos(math.radians(a))),MM(Y0+y+r*math.sin(math.radians(a)))))
            q=bx(t.GetBoundingBox())
            if not any(hit(q,o) for o in obst): ok=True; break
        if ok: break
    print(name,'ok' if ok else 'NO ROOM',[round(v,1) for v in bx(t.GetBoundingBox())])
b.Save(P)
