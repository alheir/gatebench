import math, pcbnew
PCB='D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'; X0,Y0=72.5,21.2; mm,MM=pcbnew.ToMM,pcbnew.FromMM
b=pcbnew.LoadBoard(PCB); F={f.GetReference():f for f in b.GetFootprints()}; FS=pcbnew.F_SilkS
for d in b.GetDrawings():
    if d.GetClass()=='PCB_TEXT' and d.GetLayer()==FS:
        if d.GetText()=='5V EXT': d.SetText('-   5V EXT   +')
        elif d.GetText()=='5V' and mm(d.GetPosition().y)-Y0<12 and 86<mm(d.GetPosition().x)-X0<96: d.SetText('-  5V  +')
def box(r,g=0.0): return (mm(r.GetLeft())-X0-g,mm(r.GetTop())-Y0-g,mm(r.GetRight())-X0+g,mm(r.GetBottom())-Y0+g)
def hit(a,c): return not (a[2]<=c[0] or a[0]>=c[2] or a[3]<=c[1] or a[1]>=c[3])
obst=[]
for f in b.GetFootprints():
    for p in f.Pads(): obst.append(box(p.GetBoundingBox(),0.25))
    for t in (f.Reference(),f.Value()):
        if t.IsVisible() and t.GetLayer()==FS: obst.append(box(t.GetBoundingBox(),0.1))
for d in b.GetDrawings():
    if d.GetLayer()==FS and d.GetClass()=='PCB_TEXT': obst.append(box(d.GetBoundingBox(),0.1))
def text(s,x,y,ang=0,rmax=6):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(FS); t.SetTextSize(pcbnew.VECTOR2I(MM(1.0),MM(1.0))); t.SetTextThickness(MM(0.15)); t.SetTextAngleDegrees(ang)
    for rr in range(int(rmax*4)+1):
        r=rr*0.25
        for a in range(0,360,15 if r else 360):
            px,py=x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0+px),MM(Y0+py))); q=box(t.GetBoundingBox())
            if q[0]<0.5 or q[1]<0.5 or q[2]>169.5 or q[3]>129.5: continue
            if not any(hit(q,o) for o in obst):
                b.Add(t); obst.append(box(t.GetBoundingBox(),0.15)); return True
    print('  still no room:',repr(s)); return False
for s,x,y in (('CLK>P1',73.3,16.6),('5V>UP',10.2,35.2)):
    text(s,x,y,ang=90,rmax=6) or text(s,x,y,rmax=8)
text('AUDIO OUT',162.0,74.2,rmax=4)
b.Save(PCB); print('ok')
