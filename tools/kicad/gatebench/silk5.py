import math, re, pcbnew
PCB='D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'; X0,Y0=72.5,21.2; mm,MM=pcbnew.ToMM,pcbnew.FromMM
b=pcbnew.LoadBoard(PCB); F={f.GetReference():f for f in b.GetFootprints()}; FS=pcbnew.F_SilkS
def box(r,g=0.0): return (mm(r.GetLeft())-X0-g,mm(r.GetTop())-Y0-g,mm(r.GetRight())-X0+g,mm(r.GetBottom())-Y0+g)
def hit(a,c): return not (a[2]<=c[0] or a[0]>=c[2] or a[3]<=c[1] or a[1]>=c[3])
def crt(r):
    c=F[r].GetCourtyard(pcbnew.F_CrtYd); return box(c.BBox() if c.OutlineCount() else F[r].GetBoundingBox(False))
# 1) the external-5V test point keeps its plain name; old jack labels go away
for d in b.GetDrawings():
    if d.GetClass()=='PCB_TEXT' and d.GetLayer()==FS:
        x,y=mm(d.GetPosition().x)-X0,mm(d.GetPosition().y)-Y0
        if d.GetText().startswith('-') and 'EXT' in d.GetText() and y>15: d.SetText('5V EXT')
        if d.GetText()=='AUDIO IN': d.SetText('')
pads=[]
for f in b.GetFootprints():
    for p in f.Pads(): pads.append(box(p.GetBoundingBox(),0.25))
texts=[box(d.GetBoundingBox(),0.1) for d in b.GetDrawings() if d.GetClass()=='PCB_TEXT' and d.GetLayer()==FS and d.GetText()]
def text(s,x,y,rmax=4,avoid_text=True):
    t=pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(FS); t.SetTextSize(pcbnew.VECTOR2I(MM(1.0),MM(1.0))); t.SetTextThickness(MM(0.15))
    for rr in range(int(rmax*4)+1):
        r=rr*0.25
        for a in range(0,360,15 if r else 360):
            px,py=x+r*math.cos(math.radians(a)),y+r*math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0+px),MM(Y0+py))); q=box(t.GetBoundingBox())
            if q[0]<0.5 or q[1]<0.5 or q[2]>169.5 or q[3]>129.5: continue
            if not any(hit(q,o) for o in pads) and not (avoid_text and any(hit(q,o) for o in texts)):
                b.Add(t); texts.append(box(t.GetBoundingBox(),0.15)); return True
    print('  no room:',s); return False
# 2) jack labels right above each jack
c=crt('J10'); text('AUDIO OUT',(c[0]+c[2])/2+2,c[1]-1.0,rmax=3)
c=crt('U11'); text('AUDIO IN',(c[0]+c[2])/2+2,c[1]-1.0,rmax=3)
# 3) JP2 RO
p=[q for q in F['JP2'].Pads() if q.GetNumber()=='3'][0]; text('RO',mm(p.GetPosition().x)-X0,mm(p.GetPosition().y)-Y0+1.6,rmax=2.5)
# 4) outline titles at the gap left on each top edge (same boxes as silk2.outline)
def title(name,refs,grow=1.2):
    bs=[crt(r) for r in refs if r in F]
    x0,y0=max(min(q[0] for q in bs)-grow,0.8),max(min(q[1] for q in bs)-grow,0.8)
    text(name,x0+2+0.45*len(name),y0,rmax=1.5,avoid_text=False)
title('ANALOG',['RV1','R70','U10','U12','595_5','J9','D9','C38','C33','R74','R88','R98'])
title('VGA',[r for r in F if re.fullmatch(r'R(9[89]|10[0-9]|11[0-2])',r) and mm(F[r].GetPosition().y)-Y0<25]+['TP31','TP33'],grow=0.8)
title('WS2812',[f'D{n}' for n in range(10,18)])
b.Save(PCB); print('ok')
