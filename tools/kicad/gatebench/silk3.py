# relaxed placement for the remaining critical labels: avoid pads and other texts only
import math, pcbnew
PCB='D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'; X0,Y0=72.5,21.2; mm,MM=pcbnew.ToMM,pcbnew.FromMM
b=pcbnew.LoadBoard(PCB); F={f.GetReference():f for f in b.GetFootprints()}; FS=pcbnew.F_SilkS
def box(r,g=0.0): return (mm(r.GetLeft())-X0-g,mm(r.GetTop())-Y0-g,mm(r.GetRight())-X0+g,mm(r.GetBottom())-Y0+g)
def hit(a,c): return not (a[2]<=c[0] or a[0]>=c[2] or a[3]<=c[1] or a[1]>=c[3])
obst=[]
for f in b.GetFootprints():
    for p in f.Pads(): obst.append(box(p.GetBoundingBox(),0.25))
    for t in (f.Reference(),f.Value()):
        if t.IsVisible() and t.GetLayer()==FS: obst.append(box(t.GetBoundingBox(),0.1))
for d in b.GetDrawings():
    if d.GetLayer()==FS and d.GetClass()=='PCB_TEXT': obst.append(box(d.GetBoundingBox(),0.1))
def crt(r):
    c=F[r].GetCourtyard(pcbnew.F_CrtYd); return box(c.BBox() if c.OutlineCount() else F[r].GetBoundingBox(False))
def mid(c): return (c[0]+c[2])/2,(c[1]+c[3])/2
def pad(r,n):
    p=[q for q in F[r].Pads() if q.GetNumber()==n][0]; return mm(p.GetPosition().x)-X0,mm(p.GetPosition().y)-Y0
def text(s,x,y,h=1.0,rmax=6):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(FS); t.SetTextSize(pcbnew.VECTOR2I(MM(h),MM(h))); t.SetTextThickness(MM(0.15 if h<=1.2 else 0.22))
    for rr in range(int(rmax*4)+1):
        r=rr*0.25
        for a in range(0,360,15 if r else 360):
            px,py=x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0+px),MM(Y0+py))); q=box(t.GetBoundingBox())
            if q[0]<0.5 or q[1]<0.5 or q[2]>169.5 or q[3]>129.5: continue
            if not any(hit(q,o) for o in obst):
                b.Add(t); obst.append(box(t.GetBoundingBox(),0.15)); return True
    print('  still no room:',repr(s)); return False
for ref,plus,minus in (('J1','1','2'),('J3','2','1')):
    x,y=pad(ref,plus); text('+',x,y+2.4,h=1.5,rmax=3)
    x,y=pad(ref,minus); text('-',x,y+2.4,h=1.5,rmax=3)
c=crt('JP1'); text('PMOD1=CLK',mid(c)[0],c[3]+1.0,rmax=8)
c=crt('JP2'); text('EEPROM WP',mid(c)[0],c[1]-1.0,rmax=8)
x,y=pad('JP2','1'); text('RW',x,y+1.6,rmax=2)
x,y=pad('JP2','3'); text('RO',x,y+1.6,rmax=2)
c=crt('JP3'); text('5V>UP',mid(c)[0],c[3]+1.0,rmax=8)
c=crt('SW18'); text('00 BTN  01 1Hz\n10 10Hz 11 12M',mid(c)[0],c[3]+2.2,rmax=10)
y=mm(F['J10'].GetPosition().y)-Y0; text('AUDIO OUT',150.0,y-4.5,rmax=10)
y=mm(F['U11'].GetPosition().y)-Y0; text('AUDIO IN',150.0,y-4.5,rmax=10)
b.Save(PCB); print('ok')
