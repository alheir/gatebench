# GateBench front silkscreen: move labels that end up hidden under bodies (plugged UPduino, connectors,
# button caps) to the nearest visible free spot. Run before silk7.py (outlines) so they see the new texts.
import math
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
MM, mm = pcbnew.FromMM, pcbnew.ToMM
FS = pcbnew.F_SilkS
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}

def box(r, g=0.0):
    return (mm(r.GetLeft()) - X0 - g, mm(r.GetTop()) - Y0 - g, mm(r.GetRight()) - X0 + g, mm(r.GetBottom()) - Y0 + g)

def hit(a, c):
    return not (a[2] <= c[0] or a[0] >= c[2] or a[3] <= c[1] or a[1] >= c[3])

def crt(ref):
    c = F[ref].GetCourtyard(pcbnew.F_CrtYd)
    return box(c.BBox() if c.OutlineCount() else F[ref].GetBoundingBox(False))

# bodies that hide whatever silk is under them once assembled
BODIES = ['J1', 'J2', 'J3', 'J5', 'J6', 'J10', 'J11', 'J12', 'U11', 'KEYBOARD1', 'SW17', 'RV1', 'U9', 'BTN1',
          'BTN_UP1', 'BTN_DOWN1', 'BTN_LEFT1', 'BTN_RIGHT1', 'BTN_CENTER1']
HIDDEN = [(c[0] + 0.5, c[1] + 0.5, c[2] - 0.5, c[3] - 0.5) for c in map(crt, BODIES)]   # courtyard = body + 0.5
HIDDEN.append((1.0, 11.0, 62.5, 31.5))       # the plugged UPduino

MOVE = {}          # text -> preferred (x, y)
def pref(s, x, y):
    MOVE[s] = (x, y)

c = crt('J4'); pref('LOGIC ANALYZER', (c[0] + c[2]) / 2, c[3] + 6.5)
c = crt('JP2'); pref('EEPROM WP', c[0] - 6.0, (c[1] + c[3]) / 2)
for r, s, side in (('BTN_UP1', 'U', 'up'), ('BTN_DOWN1', 'D', 'down'), ('BTN_LEFT1', 'L', 'left'),
                   ('BTN_RIGHT1', 'R', 'right'), ('BTN_CENTER1', 'C', 'down')):
    c = crt(r); mx, my = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    pref(s, {'up': mx, 'down': mx, 'left': c[0] - 1.2, 'right': c[2] + 1.2}[side],
         {'up': c[1] - 1.2, 'down': c[3] + 1.2, 'left': my, 'right': my}[side])

pref('-   5V EXT   +', 79.85, 12.25)        # just under J1's body, - and + over its GND and + pads
F['JP1'].Reference().SetVisible(False)     # the CLK>P1 label already names it
F['U3'].Reference().SetVisible(False)      # no room near the chip; stays on Fab
pref('UPduino v3.1', 25.0, 8.5)
c = crt('J10'); pref('AUDIO OUT', c[0] + 6.0, c[3] + 1.2)
texts = [d for d in b.GetDrawings() if d.GetLayer() == FS and d.GetClass() == 'PCB_TEXT']
# the block tab already says VGA; lone +/- marks are redundant with the '- 5V EXT +' / '- 5V +' labels
drop = [d for d in texts if d.GetText() in ('VGA', '+', '-')]
texts = [d for d in texts if d.GetText() not in ('VGA', '+', '-')]
def is_hidden(d):
    q = box(d.GetBoundingBox())
    return any(hit(q, h) for h in HIDDEN)
movers = [t for t in texts if (t.GetText() in MOVE and (t.GetText() not in 'UDLRC' or mm(t.GetTextHeight()) > 1.2))
          or (is_hidden(t) and t.GetText() not in ('ANALOG', 'USER', 'I/O', 'WS2812'))]
for t in movers:
    if id(t) in MOVE:
        continue
    if t.GetText() not in MOVE or t.GetText() in '+-':
        MOVE.setdefault(id(t), (mm(t.GetPosition().x) - X0, mm(t.GetPosition().y) - Y0))

obst = []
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
    if d.GetLayer() == FS and d not in movers and d not in drop and not (d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcbnew.SHAPE_T_SEGMENT):
        obst.append(box(d.GetBoundingBox(), 0.1))          # old outline segments are rebuilt by silk7

for t in movers:
    x, y = MOVE[id(t)] if id(t) in MOVE else MOVE[t.GetText()]
    ok = False
    home = t.GetPosition()
    for rr in range(0, 41):
        r = rr * 0.25
        for a in range(0, 360, 15 if r else 360):
            px, py = x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))
            t.SetPosition(pcbnew.VECTOR2I(MM(X0 + px), MM(Y0 + py)))
            q = box(t.GetBoundingBox())
            if q[0] < 0.8 or q[1] < 0.8 or q[2] > 169.2 or q[3] > 129.2:
                continue
            if any(hit(q, o) for o in obst + HIDDEN):
                continue
            obst.append(box(t.GetBoundingBox(), 0.15))
            ok = True
            break
        if ok:
            break
    if not ok:
        t.SetPosition(home)
    print(('moved ' if ok else 'NO ROOM ') + t.GetText(), [round(v, 1) for v in box(t.GetBoundingBox())])

# report anything else still hidden under a body
for d in texts:
    q = box(d.GetBoundingBox())
    if any(hit(q, h) for h in HIDDEN):
        print('  hidden:', repr(d.GetText()))
for d in drop:
    b.Remove(d)
b.Save(PCB)
