# Placement polish: R-2R ladder as a tidy grid; test points >= 5 mm from anything you press.
import math, collections, sys
import xml.etree.ElementTree as ET
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0, W, H = 72.5, 21.2, 170.0, 130.0
mm, MM = pcbnew.ToMM, pcbnew.FromMM
root = ET.parse(sys.argv[1]).getroot()
p2n, n2 = {}, collections.defaultdict(list)
for n in root.find('nets'):
    for x in n.findall('node'):
        p2n[(x.get('ref'), x.get('pin'))] = n.get('name')
        n2[n.get('name')].append((x.get('ref'), x.get('pin')))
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
    return (mm(r.GetLeft()) - X0, mm(r.GetTop()) - Y0, mm(r.GetRight()) - X0, mm(r.GetBottom()) - Y0)

# ---- R-2R ladder topology
def other(ref, pin):
    return p2n[(ref, '2' if pin == '1' else '1')]
cols = []
for qp in ['15', '1', '2', '3', '4', '5', '6', '7']:            # QA..QH
    ra = [x for x in n2[p2n[('595_5', qp)]] if x[0] != '595_5'][0]
    rb = [x for x in n2[other(*ra)] if x[0] != ra[0]][0]
    cols.append((ra[0], rb[0], other(*rb)))
series = {}
for i in range(7):
    common = {x[0] for x in n2[cols[i][2]]} & {x[0] for x in n2[cols[i + 1][2]]}
    series[i] = [r for r in common if r.startswith('R')][0]
tail = [x[0] for x in n2[cols[7][2]] if x[0].startswith('R') and x[0] not in (cols[7][1], series[6])]

# grid: QA column on the right (next to the op-amp), QH on the left
PITCH, XL = 3.4, 122.0
ROW_S, ROW_B, ROW_A = 81.3, 84.8, 88.3
for c in range(8):                       # c=0 is QA
    x = XL + PITCH * (7 - c)
    put(cols[c][0], x, ROW_A, 90)
    put(cols[c][1], x, ROW_B, 90)
for i in range(7):                       # series R between columns i and i+1
    x = XL + PITCH * (7 - i) - PITCH / 2
    put(series[i], x, ROW_S, 0)
for k, r in enumerate(tail):             # termination at the QH end
    put(r, XL - PITCH * (k + 0.5), ROW_S if k == 0 else ROW_B, 0 if k == 0 else 90)
put('595_5', XL + PITCH * 3.5, 94.2, 90)
put('U12', 152.0, 86.5, 0)
print('ladder columns QA..QH:', cols, 'series:', series, 'tail:', tail)

# ---- test points away from what fingers press
PRESS = [r for r in F if r.startswith(('BTN', 'SW')) or r in ('RV1',)]
TPS = [r for r in F if r.startswith('TP')]
def dist(a, q):
    dx = max(q[0] - a[2], a[0] - q[2], 0)
    dy = max(q[1] - a[3], a[1] - q[3], 0)
    return math.hypot(dx, dy)
def bad_tp(ref, q):
    return any(dist(q, cy(F[p])) < 5.0 for p in PRESS)
def blocked(ref, q):
    for r_, f in F.items():
        if r_ == ref:
            continue
        o = cy(f)
        if not (q[2] + .25 < o[0] or q[0] - .25 > o[2] or q[3] + .25 < o[1] or q[1] - .25 > o[3]):
            if r_ == 'U1':
                continue
            return True
    return False
moved = []
for ref in TPS:
    q = cy(F[ref])
    if not bad_tp(ref, q):
        continue
    ok = False
    for rr in range(1, 200):
        r = rr * 0.5
        for a in range(0, 360, 10):
            dx, dy = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
            qq = (q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy)
            if qq[0] < 1 or qq[1] < 1 or qq[2] > W - 1 or qq[3] > H - 1:
                continue
            if not bad_tp(ref, qq) and not blocked(ref, qq):
                p = F[ref].GetPosition()
                F[ref].SetPosition(pcbnew.VECTOR2I(p.x + MM(dx), p.y + MM(dy)))
                moved.append((ref, round(r, 1)))
                ok = True
                break
        if ok:
            break
    if not ok:
        print('no spot for', ref)
print('test points moved (ref, mm):', moved)
b.Save(PCB)
