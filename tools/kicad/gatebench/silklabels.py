# GateBench silkscreen labels: LA / chain pin names, connector names, bit numbers, test-point net names,
# UPduino tag, JP2 note, inventory box. Each label goes to the nearest spot that clears pads and silk.
# Never moves footprints (the board is already routed).
import math, re
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}

NICE = {'+3V3': '3V3', '+5V': '5V', 'GND': 'GND', '+3V3_ANA': '3V3A', 'VBUS': 'VBUS', '+5V_UP': '5V_UP',
        'preVBUS': '5V EXT', '_VGA_HS': 'HS', '_VGA_VS': 'VS', 'CLK_12M_EXT': 'CLK'}

def tp_name(net):
    n = net.split('/')[-1]
    if n.startswith('Net-('):
        return None
    return NICE.get(n, n)[:9]

# references replaced by labels: LEDs and switches get bit numbers, test points with real nets get the net
for ref, f in F.items():
    if re.fullmatch(r'(LED|SW)([1-9]|1[0-6])', ref):
        f.Reference().SetVisible(False)
    if ref.startswith('TP') and tp_name([p.GetNetname() for p in f.Pads()][0]):
        f.Reference().SetVisible(False)

def box(r, g=0.0):
    return (mm(r.GetLeft()) - X0 - g, mm(r.GetTop()) - Y0 - g, mm(r.GetRight()) - X0 + g, mm(r.GetBottom()) - Y0 + g)

def hit(a, c):
    return not (a[2] <= c[0] or a[0] >= c[2] or a[3] <= c[1] or a[1] >= c[3])

obst = []
for f in b.GetFootprints():
    for p in f.Pads():
        obst.append(box(p.GetBoundingBox(), 0.2))
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            obst.append(box(g.GetBoundingBox(), 0.1))
    for t in (f.Reference(), f.Value()):
        if t.IsVisible() and t.GetLayer() == pcbnew.F_SilkS:
            obst.append(box(t.GetBoundingBox(), 0.1))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.F_SilkS:
        obst.append(box(d.GetBoundingBox(), 0.1))

def text(s, x, y, h=1.0, ang=0, rmax=6.0, quiet=False):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
    t.SetTextThickness(MM(0.15 if h <= 1.2 else 0.25))
    t.SetTextAngleDegrees(ang)
    for rr in range(int(rmax * 4) + 1):
        r = rr * 0.25
        for a in range(0, 360, 20 if r else 360):
            px, py = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0 + px), MM(Y0 + py)))
            q = box(t.GetBoundingBox())
            if q[0] < 0.5 or q[1] < 0.5 or q[2] > 169.5 or q[3] > 129.5:
                continue
            if not any(hit(q, o) for o in obst):
                b.Add(t)
                obst.append(box(t.GetBoundingBox(), 0.15))
                return True
    if not quiet:
        print('  no room for', repr(s), 'near', round(x, 1), round(y, 1))
    return False

def pad(ref, num):
    p = [q for q in F[ref].Pads() if q.GetNumber() == num][0]
    return mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0

def crt(ref):
    c = F[ref].GetCourtyard(pcbnew.F_CrtYd)
    return box(c.BBox() if c.OutlineCount() else F[ref].GetBoundingBox(False))

def mid(c):
    return (c[0] + c[2]) / 2, (c[1] + c[3]) / 2

# --- logic analyzer: names under the signal row, else above the GND row
LA = ['SO_D', 'SO_C', 'SO_L', 'SI_L', 'SI_C', 'SI_D', 'P9', 'P8', 'P7', 'CSD', 'CSA', 'TX', 'RX', 'P2', 'P3', 'P4']
for i, s in enumerate(LA):
    x, y = pad('J4', str(2 * i + 1))
    _, yg = pad('J4', str(2 * i + 2))
    if not text(s, x, y + 2.4 + 0.4 * len(s), ang=90, rmax=0.75, quiet=True):
        text(s, x, yg - 2.4 - 0.4 * len(s), ang=90, rmax=1.5)
x, y = pad('J4', '2')
text('GND', x - 3.6, y, rmax=6)
c = crt('J4')
text('LOGIC ANALYZER', mid(c)[0], c[1] - 1.0, rmax=10)

# --- chain extension header
for n, s in zip('123456', ['SO', 'CK', 'LT', 'SR', '3V3', 'GND']):
    x, y = pad('J8', n)
    text(s, x + 3.0, y, rmax=1.5)
text('CHAIN EXT', 4.5, crt('J8')[1] - 1.2, ang=0, rmax=10)

# --- connector names
c = crt('J2'); text('USB', c[0] - 3, mid(c)[1], rmax=8)
c = crt('J11'); text('VGA', mid(c)[0], c[3] + 1.2, rmax=8)
c = crt('J5'); text('PMOD', c[0] - 3, mid(c)[1], rmax=8)
c = crt('J6'); text('QWIIC', c[0] - 3.5, mid(c)[1], rmax=8)
c = crt('J12'); text('WS OUT', c[0] - 4, mid(c)[1], rmax=8)
c = crt('KEYBOARD1'); text('KEYPAD', mid(c)[0], c[1] - 1.2, rmax=8)
c = crt('J1'); text('5V EXT', mid(c)[0], c[3] + 1.2, rmax=8)
c = crt('J3'); text('5V', mid(c)[0], c[3] + 1.2, rmax=8)
c = crt('J9'); text('IN SEL', c[0] - 3.5, mid(c)[1], rmax=8)
for ref, s in [('U11', 'AUDIO IN'), ('J10', 'AUDIO OUT')]:
    y = mm(F[ref].GetPosition().y) - Y0
    text(s, 148.0, y - 4.0, rmax=10, quiet=True) or text(s, 150.0, y + 5.0, rmax=12)

# --- bit numbers
for k in range(16):
    c = crt(f'LED{k + 1}')
    text(str(k), mid(c)[0], c[1] - 0.9, rmax=2.5, quiet=True) or text(str(k), mid(c)[0], c[3] + 0.9, rmax=3)
    c = crt(f'SW{k + 1}')
    text(str(k), mid(c)[0], c[1] - 0.9, rmax=2.5, quiet=True) or text(str(k), c[0] - 1.2, mid(c)[1], rmax=3)
c = crt('LED16'); text('LED', c[0] - 3.5, mid(c)[1], rmax=6)
c = crt('SW16'); text('SW', c[0] - 3.0, mid(c)[1], rmax=6)

# --- test points with meaningful nets
for ref, f in sorted(F.items()):
    if not ref.startswith('TP'):
        continue
    s = tp_name([p.GetNetname() for p in f.Pads()][0])
    if s:
        c = crt(ref)
        if not (text(s, mid(c)[0], c[3] + 0.8, rmax=7, quiet=True) or text(s, c[2] + 1.0, mid(c)[1], ang=90, rmax=7, quiet=True)):
            f.Reference().SetVisible(True)          # fall back to the reference
            print('  TP kept as ref:', ref, s)

# --- UPduino, JP2 note, inventory box
text('UPduino v3.1', 32, 20.0, h=1.2, rmax=6)
c = crt('JP2'); text('JP2 P1=CLK', mid(c)[0], c[3] + 1.0, rmax=14)
bx, by = 2.0, 90.0
r = pcbnew.PCB_SHAPE(b)
r.SetShape(pcbnew.SHAPE_T_RECT)
r.SetStart(pcbnew.VECTOR2I(MM(X0 + bx), MM(Y0 + by)))
r.SetEnd(pcbnew.VECTOR2I(MM(X0 + bx + 15), MM(Y0 + by + 6)))
r.SetLayer(pcbnew.F_SilkS)
r.SetWidth(MM(0.15))
b.Add(r)
t = pcbnew.PCB_TEXT(b); t.SetText('PLACA #'); t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); t.SetTextThickness(MM(0.15))
t.SetPosition(pcbnew.VECTOR2I(MM(X0 + bx + 3.5), MM(Y0 + by + 1.5))); b.Add(t)
b.Save(PCB)
print('labels done')
