# Legalize placement: big parts are fixed in size order and reported if they overlap; small parts that
# overlap anything are moved to the nearest free spot. Parts under the UPduino may overlap U1 only.
import math, sys
import xml.etree.ElementTree as ET
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0, W, H = 72.5, 21.2, 170.0, 130.0
mm, MM = pcbnew.ToMM, pcbnew.FromMM
root = ET.parse(sys.argv[1]).getroot()
sheet = {c.get('ref'): c.find('sheetpath').get('names') for c in root.find('components')}
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}
EDGE_OK = {'KEYBOARD1', 'U11', 'J10', 'J11', 'J12', 'J6', 'J5'}   # connectors that hang over the edge on purpose
MARGIN = 0.2
PINNED = set(sys.argv[2:])   # never moved, placed first

def cy(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return (mm(r.GetLeft()) - X0, mm(r.GetTop()) - Y0, mm(r.GetRight()) - X0, mm(r.GetBottom()) - Y0)

def area(f):
    q = cy(f)
    return (q[2] - q[0]) * (q[3] - q[1])

def under(ref):
    q = cy(F[ref])
    return sheet.get(ref) == '/' and ref[0] in 'RC' and q[1] > 12 and q[3] < 28 and q[2] < 64

def hit(a, qa, placed):
    for c, qc in placed:
        if (a == 'U1' and under(c)) or (c == 'U1' and under(a)):
            continue
        if not (qa[2] + MARGIN < qc[0] or qa[0] - MARGIN > qc[2] or qa[3] + MARGIN < qc[1] or qa[1] - MARGIN > qc[3]):
            return c
    return None

def shift(f, dx, dy):
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x + MM(dx), p.y + MM(dy)))

placed, big_conf, moved, stuck = [], [], [], []
for ref in sorted(F, key=lambda r: (r not in PINNED, -area(F[r]))):
    f = F[ref]
    q = cy(f)
    c = hit(ref, q, placed)
    small = len(list(f.Pads())) <= 8 and area(f) < 40 and ref not in PINNED
    if c and small:
        ok = False
        for rr in range(1, 120):
            r = rr * 0.25
            for a in range(0, 360, 10):
                dx, dy = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
                qq = (q[0] + dx, q[1] + dy, q[2] + dx, q[3] + dy)
                if qq[0] < 0.8 or qq[1] < 0.8 or qq[2] > W - 0.8 or qq[3] > H - 0.8:
                    continue
                if not hit(ref, qq, placed):
                    shift(f, dx, dy)
                    q = qq
                    ok = True
                    break
            if ok:
                break
        (moved if ok else stuck).append(ref)
    elif c:
        big_conf.append((ref, c))
    placed.append((ref, q))
b.Save(PCB)
edge = [r for r, q in placed if (q[0] < 0 or q[1] < 0 or q[2] > W or q[3] > H) and r not in EDGE_OK]
print('moved', len(moved), 'stuck', stuck)
print('big conflicts', big_conf)
print('beyond edge (unexpected)', edge)
