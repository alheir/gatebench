# Replace 90-degree track corners by 45-degree chamfers. Corners listed in a skip file are left alone.
# usage: chamfer.py SRC.kicad_pcb DST.kicad_pcb [skip.txt]   -> prints how many corners were chamfered
import math, sys
import pcbnew

src, dst = sys.argv[1], sys.argv[2]
skip = set()
if len(sys.argv) > 3:
    for line in open(sys.argv[3]):
        if line.strip():
            x, y = map(int, line.split())
            skip.add((x, y))
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(src)
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = {(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA'}
pads = [p for f in b.GetFootprints() for p in f.Pads()]

ends = {}
for t in tracks:
    for e in ('S', 'E'):
        q = t.GetStart() if e == 'S' else t.GetEnd()
        ends.setdefault((t.GetLayer(), q.x, q.y), []).append((t, e))

def on_pad(x, y, layer):
    v = pcbnew.VECTOR2I(x, y)
    return any(p.IsOnLayer(layer) and p.HitTest(v) for p in pads)

done = 0
for (layer, x, y), lst in ends.items():
    if len(lst) != 2 or (x, y) in vias or (x, y) in skip:
        continue
    (t1, e1), (t2, e2) = lst
    if t1.GetNetCode() != t2.GetNetCode() or t1.GetWidth() != t2.GetWidth():
        continue
    o1 = t1.GetEnd() if e1 == 'S' else t1.GetStart()
    o2 = t2.GetEnd() if e2 == 'S' else t2.GetStart()
    v1 = (o1.x - x, o1.y - y); v2 = (o2.x - x, o2.y - y)
    l1, l2 = math.hypot(*v1), math.hypot(*v2)
    if l1 == 0 or l2 == 0:
        continue
    cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
    if abs(cosang) > 0.05:                      # only right angles
        continue
    if on_pad(x, y, layer):
        continue
    c = min(MM(1.0), 0.4 * l1, 0.4 * l2)
    if c < MM(0.25):
        continue
    a = pcbnew.VECTOR2I(int(x + v1[0] / l1 * c), int(y + v1[1] / l1 * c))
    bb = pcbnew.VECTOR2I(int(x + v2[0] / l2 * c), int(y + v2[1] / l2 * c))
    (t1.SetStart if e1 == 'S' else t1.SetEnd)(a)
    (t2.SetStart if e2 == 'S' else t2.SetEnd)(bb)
    d = pcbnew.PCB_TRACK(b)
    d.SetStart(a); d.SetEnd(bb); d.SetWidth(t1.GetWidth()); d.SetLayer(layer); d.SetNet(t1.GetNet())
    d.SetLocked(t1.IsLocked())
    b.Add(d)
    done += 1
    print(f'C {x} {y}')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(dst)
print('chamfered', done, file=sys.stderr)
