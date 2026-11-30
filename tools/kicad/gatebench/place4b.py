# placement fixes after pass 4: explicit moves, decaps next to their IC power pin, overlap report
import math, collections, sys
import xml.etree.ElementTree as ET
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0, W, H = 72.5, 21.2, 170.0, 130.0
mm, MM = pcbnew.ToMM, pcbnew.FromMM
root = ET.parse(sys.argv[1]).getroot()
sheet = {c.get('ref'): c.find('sheetpath').get('names') for c in root.find('components')}
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}

def put(ref, x, y, rot=None):
    f = F[ref]
    if rot is not None:
        f.SetOrientationDegrees(rot)
    c = f.GetBoundingBox(False).GetCenter()
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x + MM(X0 + x) - c.x, p.y + MM(Y0 + y) - c.y))

def cy(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return [mm(r.GetLeft()) - X0, mm(r.GetTop()) - Y0, mm(r.GetRight()) - X0, mm(r.GetBottom()) - Y0]

UNDER = {r for r in F if sheet.get(r) == '/' and r[0] in 'RC' and 13 <= mm(F[r].GetPosition().y) - Y0 <= 27
         and 0 <= mm(F[r].GetPosition().x) - X0 <= 64}

def collide(ref, q, skip=()):
    for r_, f in F.items():
        if r_ == ref or r_ in skip:
            continue
        if r_ == 'U1' and ref in UNDER:
            continue
        o = cy(f)
        if not (q[2] < o[0] or q[0] > o[2] or q[3] < o[1] or q[1] > o[3]):
            return r_
    return None

def freespot(ref, tx, ty, rmax=20):
    f = F[ref]
    put(ref, tx, ty)
    w = cy(f)
    hw, hh = (w[2] - w[0]) / 2, (w[3] - w[1]) / 2
    for rr in range(int(rmax * 4)):
        r = rr * 0.25
        for a in range(0, 360, 15 if r else 360):
            x, y = tx + r * math.cos(math.radians(a)), ty + r * math.sin(math.radians(a))
            q = (x - hw - .2, y - hh - .2, x + hw + .2, y + hh + .2)
            if q[0] < 0.8 or q[1] < 0.8 or q[2] > W - 0.8 or q[3] > H - 0.8:
                continue
            if not collide(ref, q):
                put(ref, x, y)
                return True
    return False

# explicit fixes
cxp, cyp = 107, 76
moves = {'BTN_UP1': (cxp, cyp - 12), 'BTN_DOWN1': (cxp, cyp + 12), 'BTN_LEFT1': (cxp - 12.5, cyp),
         'BTN_RIGHT1': (cxp + 12.5, cyp), 'BTN_CENTER1': (cxp, cyp),
         'SW18': (83, 77), 'BTN1': (84, 91), 'R70': (131, 77),
         'U11': (162.5, 63), 'J10': (162.5, 79), 'J9': (152, 64),
         'J12': (161, 41), 'J6': (164.5, 53)}
for r_, (x, y) in moves.items():
    put(r_, x, y)
strip = ['TP13', 'TP9', 'TP10', 'TP8', 'TP18', 'TP19', 'TP16', 'TP17']   # power test-point strip, as before
for i, r_ in enumerate(strip):
    put(r_, 109 + 5.2 * i, 36)
# main LDO and WS bulk: let them find room near the 5 V entry / WS row start
freespot('U4', 70, 14)
freespot('C40', 68, 33)

# decaps and other power-only parts: next to an IC power pin on the same sheet
PWR = {'+3V3', '+5V', '+3V3_ANA', 'Net-(595_5-VCC)'}
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        pads[p.GetNetname()].append((f.GetReference(), p))
fall = ['C16', 'R26', 'C14', 'R98', 'C12', 'C37', 'R25', 'D6', 'D8', 'TP20', 'C30', 'C10', 'C34', 'C25', 'C13',
        'TP27', 'C15', 'R99']
used = collections.Counter()
for r_ in fall:
    if r_ not in F:
        continue
    nets = {p.GetNetname() for p in F[r_].Pads()} & PWR
    best = None
    for n in nets:
        for ic, p in pads[n]:
            if ic == r_ or not (ic[0] == 'U' or ic[:3] in ('595', '165')):
                continue
            if sheet.get(ic) != sheet.get(r_) and sheet.get(r_) not in ('/Power & USB/',):
                continue
            score = used[ic]
            if best is None or score < best[0]:
                best = (score, ic, p)
    if best:
        used[best[1]] += 1
        p = best[2]
        ok = freespot(r_, mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0, 12)
        print(f'  {r_} -> near {best[1]} {"ok" if ok else "NO ROOM"}')
    else:
        print(f'  {r_}: no IC on its rail in sheet {sheet.get(r_)}')
b.Save(PCB)

# overlap report
refs = list(F)
ov = []
for i, a in enumerate(refs):
    qa = cy(F[a])
    for c in refs[i + 1:]:
        if {a, c} & {'U1'} and ({a, c} & UNDER):
            continue
        qc = cy(F[c])
        if not (qa[2] < qc[0] or qa[0] > qc[2] or qa[3] < qc[1] or qa[1] > qc[3]):
            ov.append((a, c))
edge = [r_ for r_ in refs if (lambda q: q[0] < 0 or q[1] < 0 or q[2] > W or q[3] > H)(cy(F[r_]))]
print('overlaps', ov)
print('beyond edge', edge)
