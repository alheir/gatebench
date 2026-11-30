# GateBench silkscreen pass 2: fix labels, polarity marks, jumper notes, d-pad letters, DIP table,
# block outlines (cut where they would cross a pad) and a reference card + inventory box on the back.
import math, re
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}
FS, BS = pcbnew.F_SilkS, pcbnew.B_SilkS

def box(r, g=0.0):
    return (mm(r.GetLeft()) - X0 - g, mm(r.GetTop()) - Y0 - g, mm(r.GetRight()) - X0 + g, mm(r.GetBottom()) - Y0 + g)

def hit(a, c):
    return not (a[2] <= c[0] or a[0] >= c[2] or a[3] <= c[1] or a[1] >= c[3])

def crt(ref):
    c = F[ref].GetCourtyard(pcbnew.F_CrtYd)
    return box(c.BBox() if c.OutlineCount() else F[ref].GetBoundingBox(False))

def mid(c):
    return (c[0] + c[2]) / 2, (c[1] + c[3]) / 2

# ---- remove board texts we are replacing, and the front inventory box
DROP = {'JP2 P1=CLK', 'AUDIO OUT', 'AUDIO IN', 'AUDIO_IN', 'PLACA #'}
for d in list(b.GetDrawings()):
    if d.GetClass() == 'PCB_TEXT' and d.GetText() in DROP:
        d.SetText('')                       # emptied text is dropped below (no Remove() crash)
    if d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcbnew.SHAPE_T_RECT and d.GetLayer() == FS:
        q = box(d.GetBoundingBox())
        if q[0] < 3 and 89 < q[1] < 91:
            d.SetLayer(pcbnew.Dwgs_User)

obst = []
def rebuild():
    obst.clear()
    for f in b.GetFootprints():
        for p in f.Pads():
            obst.append(box(p.GetBoundingBox(), 0.2))
        for g in f.GraphicalItems():
            if g.GetLayer() == FS:
                obst.append(box(g.GetBoundingBox(), 0.1))
        for t in (f.Reference(), f.Value()):
            if t.IsVisible() and t.GetLayer() == FS:
                obst.append(box(t.GetBoundingBox(), 0.1))
    for d in b.GetDrawings():
        if d.GetLayer() == FS and not (d.GetClass() == 'PCB_TEXT' and not d.GetText()):
            obst.append(box(d.GetBoundingBox(), 0.1))

def text(s, x, y, h=1.0, ang=0, rmax=6.0, layer=FS, check=True):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
    t.SetTextThickness(MM(0.15 if h <= 1.2 else 0.22))
    t.SetTextAngleDegrees(ang)
    if layer == BS:
        t.SetMirrored(True)
    for rr in range(int(rmax * 4) + 1):
        r = rr * 0.25
        for a in range(0, 360, 20 if r else 360):
            px, py = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0 + px), MM(Y0 + py)))
            q = box(t.GetBoundingBox())
            if q[0] < 0.5 or q[1] < 0.5 or q[2] > 169.5 or q[3] > 129.5:
                continue
            if not check or not any(hit(q, o) for o in obst):
                b.Add(t)
                if layer == FS:
                    obst.append(box(t.GetBoundingBox(), 0.15))
                return True
    print('  no room for', repr(s))
    return False

def pad(ref, num):
    p = [q for q in F[ref].Pads() if q.GetNumber() == num][0]
    return mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0

# references replaced by friendlier labels
for r in ('BTN_UP1', 'BTN_DOWN1', 'BTN_LEFT1', 'BTN_RIGHT1', 'BTN_CENTER1', 'SW17', 'SW18'):
    F[r].Reference().SetVisible(False)
rebuild()

# ---- jumpers, polarity, inputs
c = crt('JP1'); text('PMOD1=CLK', mid(c)[0], c[3] + 1.0, rmax=8)
c = crt('JP2'); text('EEPROM WP', mid(c)[0], c[3] + 1.0, rmax=8)
x, y = pad('JP2', '1'); text('RW', x, y - 1.6, rmax=1.5)
x, y = pad('JP2', '3'); text('RO', x, y - 1.6, rmax=1.5)
c = crt('JP3'); text('5V>UP', mid(c)[0], c[3] + 1.0, rmax=8)
for ref, plus, minus in (('J1', '1', '2'), ('J3', '2', '1')):
    x, y = pad(ref, plus); text('+', x, y + 2.6, h=1.5, rmax=2)
    x, y = pad(ref, minus); text('-', x, y + 2.6, h=1.5, rmax=2)
c = crt('J7'); text('EXT IN', mid(c)[0], c[1] - 1.2, rmax=6)
for n, s in (('1', '0'), ('2', '1')):
    x, y = pad('J7', n); text(s, x - 2.0, y, rmax=1.5)

# ---- d-pad, encoder, DIP table
for r, s in (('BTN_UP1', 'U'), ('BTN_DOWN1', 'D'), ('BTN_LEFT1', 'L'), ('BTN_RIGHT1', 'R'), ('BTN_CENTER1', 'C')):
    c = crt(r); text(s, mid(c)[0], mid(c)[1], h=1.5, rmax=3)
c = crt('SW17'); text('ENC', mid(c)[0], c[1] - 1.2, rmax=6)
c = crt('SW18')
text('CLK SEL', mid(c)[0], c[1] - 1.2, rmax=6)
text('00 BTN  01 1Hz\n10 10Hz 11 12M', mid(c)[0], c[3] + 2.2, rmax=8)

# ---- audio jacks
y = mm(F['J10'].GetPosition().y) - Y0
text('AUDIO OUT', 147.5, y, rmax=8)
y = mm(F['U11'].GetPosition().y) - Y0
text('AUDIO IN', 147.5, y, rmax=8)
for f in b.GetFootprints():      # the audio-in test point label becomes A_IN
    if f.GetReference().startswith('TP') and [p.GetNetname() for p in f.Pads()][0].endswith('AUDIO_IN'):
        c = crt(f.GetReference()); text('A_IN', mid(c)[0], c[3] + 0.8, rmax=5)

# ---- block outlines, cut around pads and labels
def outline(name, refs, grow=1.2):
    bs = [crt(r) for r in refs if r in F]
    x0, y0 = min(q[0] for q in bs) - grow, min(q[1] for q in bs) - grow
    x1, y1 = max(q[2] for q in bs) + grow, max(q[3] for q in bs) + grow
    x0, y0, x1, y1 = max(x0, 0.8), max(y0, 0.8), min(x1, 169.2), min(y1, 129.2)
    edges = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    # title on the top edge
    t = pcbnew.PCB_TEXT(b); t.SetText(name); t.SetLayer(FS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); t.SetTextThickness(MM(0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetPosition(pcbnew.VECTOR2I(MM(X0 + x0 + 2), MM(Y0 + y0)))
    tb = box(t.GetBoundingBox(), 0.4)
    blockers = obst + [tb]
    if not any(hit(box(t.GetBoundingBox()), o) for o in obst):
        b.Add(t)
    n = 0
    for (ax, ay), (bx, by) in edges:
        L = math.hypot(bx - ax, by - ay)
        steps = int(L / 0.25)
        run = None
        for k in range(steps + 1):
            px, py = ax + (bx - ax) * k / steps, ay + (by - ay) * k / steps
            free = not any(o[0] - 0.1 <= px <= o[2] + 0.1 and o[1] - 0.1 <= py <= o[3] + 0.1 for o in blockers)
            if free and run is None:
                run = (px, py)
            if (not free or k == steps) and run is not None:
                ex, ey = (px, py)
                if math.hypot(ex - run[0], ey - run[1]) > 0.6:
                    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(FS); s.SetWidth(MM(0.15))
                    s.SetStart(pcbnew.VECTOR2I(MM(X0 + run[0]), MM(Y0 + run[1])))
                    s.SetEnd(pcbnew.VECTOR2I(MM(X0 + ex), MM(Y0 + ey)))
                    b.Add(s); n += 1
                run = None
    print(f'  outline {name}: {n} segments')

def refs_where(pred):
    return [r for r in F if pred(r)]
sheet_of = {}
for f in b.GetFootprints():
    sheet_of[f.GetReference()] = f.GetSheetname() if hasattr(f, 'GetSheetname') else ''
outline('ANALOG', ['RV1', 'R70', 'U10', 'U12', '595_5', 'J9', 'D9', 'C38', 'C33', 'R74', 'R88', 'R98'])
outline('VGA', [r for r in F if re.fullmatch(r'R(9[89]|10[0-9]|11[0-2])', r) and mm(F[r].GetPosition().y) - Y0 < 25] + ['TP31', 'TP33'], grow=0.8)
outline('WS2812', [f'D{n}' for n in range(10, 18)])
outline('USER', ['BTN_UP1', 'BTN_DOWN1', 'BTN_LEFT1', 'BTN_RIGHT1', 'SW17', 'SW18', 'BTN1'])
outline('I/O', [f'LED{n}' for n in range(1, 17)] + [f'SW{n}' for n in range(1, 17)] + ['595_3', '595_4', '165_1', '165_2', '165_3', '165_4'], grow=0.8)

# ---- back: reference card and inventory box
card = ('OUT chain (MSB first): 31-16 LED15..0 | 15-8 SEG A..G,DP | 7-4 DIGIT 4..1 | 3-0 KEY COL 4..1\n'
        'IN chain (bit 31 first): 31 DIP1 | 30-26 U D L R C | 25-24 EXT1..0 | 23 DIP0 | 22 ENC SW | 21-20 ENC B,A | 19-16 KEY ROW 4..1 | 15-0 SW15..0\n'
        'POWER: USB-B / 5V EXT -> PTC 750 mA -> 5V | AMS1117 -> 3V3 | ferrite + AP2112K -> 3V3A (ADC, DAC)')
text(card, 100.0, 104.0, h=1.1, layer=BS, check=False, rmax=0)
bx0, by0 = 15.0, 97.5
r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(BS); r.SetWidth(MM(0.2))
r.SetStart(pcbnew.VECTOR2I(MM(X0 + bx0), MM(Y0 + by0))); r.SetEnd(pcbnew.VECTOR2I(MM(X0 + bx0 + 27), MM(Y0 + by0 + 11)))
b.Add(r)
text('PLACA #', bx0 + 21.5, by0 + 2.5, h=1.2, layer=BS, check=False, rmax=0)
text('GRUPO', bx0 + 22.0, by0 + 7.5, h=1.2, layer=BS, check=False, rmax=0)
b.Save(PCB)
print('silk pass 2 done')
