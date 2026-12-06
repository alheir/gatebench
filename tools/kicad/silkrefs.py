# Silkscreen reference cleanup: 1.0 mm text, values off silk, each reference moved to the first free side
# of its footprint (top, bottom, left, right); hidden (kept on Fab) when nothing fits.
# usage: silkrefs.py [REF ...]  -> only those references move; every other silk reference stays put as an obstacle
import pcbnew, sys
ONLY = set(sys.argv[1:])

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
H, T, GAP = 1.0, 0.15, 0.25
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
edge = b.GetBoardEdgesBoundingBox()
EB = (mm(edge.GetLeft()) + 0.3, mm(edge.GetTop()) + 0.3, mm(edge.GetRight()) - 0.3, mm(edge.GetBottom()) - 0.3)

def box(r, grow=0.0):
    return (mm(r.GetLeft()) - grow, mm(r.GetTop()) - grow, mm(r.GetRight()) + grow, mm(r.GetBottom()) + grow)

def hit(a, c):
    return not (a[2] <= c[0] or a[0] >= c[2] or a[3] <= c[1] or a[1] >= c[3])

# obstacles: every pad (with mask margin) and every footprint silk graphic
obst = []
for f in b.GetFootprints():
    for p in f.Pads():
        obst.append(box(p.GetBoundingBox(), 0.15))
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() != 'PCB_TEXT':
            obst.append(box(g.GetBoundingBox(), 0.1))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.F_SilkS:
        obst.append(box(d.GetBoundingBox(), 0.1))

def prio(f):
    r = f.GetReference()
    return (0 if r[0] in 'UJ' or r.startswith(('595', '165', 'SW', 'BTN', 'LED', 'RN', 'KEY')) else 1, r)

placed, hidden, moved = [], [], 0
if ONLY:
    for f in b.GetFootprints():
        r_ = f.Reference()
        if f.GetReference() not in ONLY and r_.IsVisible() and r_.GetLayer() == pcbnew.F_SilkS:
            obst.append(box(r_.GetBoundingBox(), 0.1))
for f in sorted(b.GetFootprints(), key=prio):
    if ONLY and f.GetReference() not in ONLY:
        continue
    v = f.Value()
    if v.GetLayer() == pcbnew.F_SilkS:
        v.SetLayer(pcbnew.F_Fab)
    ref = f.Reference()
    if not ref.IsVisible() or ref.GetLayer() != pcbnew.F_SilkS:
        continue
    ref.SetTextSize(pcbnew.VECTOR2I(MM(H), MM(H)))
    ref.SetTextThickness(MM(T))
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    cb = box(c.BBox() if c.OutlineCount() else f.GetBoundingBox(False))
    cx, cyy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
    ok = False
    for ang in (0, 90):
        ref.SetTextAngleDegrees(ang)
        ref.SetPosition(pcbnew.VECTOR2I(MM(cx), MM(cyy)))
        tb = box(ref.GetBoundingBox())
        w, h = tb[2] - tb[0], tb[3] - tb[1]
        cands = [(cx, cb[1] - GAP - h / 2), (cx, cb[3] + GAP + h / 2),
                 (cb[0] - GAP - w / 2, cyy), (cb[2] + GAP + w / 2, cyy)]
        for x, y in cands:
            q = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            if q[0] < EB[0] or q[1] < EB[1] or q[2] > EB[2] or q[3] > EB[3]:
                continue
            if any(hit(q, o) for o in obst) or any(hit(q, o) for o in placed):
                continue
            ref.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
            placed.append(q)
            ok = moved = moved + 1
            break
        if ok:
            break
    if not ok:
        ref.SetVisible(False)
        hidden.append(f.GetReference())
b.Save(PCB)
print('placed', len(placed), 'hidden', len(hidden))
print('hidden:', ' '.join(sorted(hidden)))
