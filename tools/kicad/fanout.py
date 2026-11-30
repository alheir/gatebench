# fanout: via + locked F.Cu stub next to each SMD pad on plane nets (GND -> In1, +3V3 -> In2)
import pcbnew, math, sys
ONLY = set(sys.argv[1:])   # optional: only these footprints

B = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
NETS = {'GND', '+3V3'}
import os
VD, VDR, TW, CL = float(os.environ.get('FANOUT_VD', 0.6)), 0.3, 0.3, float(os.environ.get('FANOUT_CL', 0.32))
b = pcbnew.LoadBoard(B)
mm, MM = pcbnew.ToMM, pcbnew.FromMM
edge = b.GetBoardEdgesBoundingBox()
EL, ET, ER, EB = mm(edge.GetLeft()) + 1, mm(edge.GetTop()) + 1, mm(edge.GetRight()) - 1, mm(edge.GetBottom()) - 1
obst = []
for f in b.GetFootprints():
    for p in f.Pads():
        r = p.GetBoundingBox()
        obst.append((p.GetNetname(), mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom())))
for h in [x for x in b.GetFootprints() if x.GetReference().startswith('H')]:
    r = h.GetBoundingBox(False)
    obst.append(('#hole', mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom())))
vias = []
segobst = []   # other-net tracks/vias already on the board, as (net, x1, y1, x2, y2, halfwidth)
for t_ in b.GetTracks():
    s_, e_ = t_.GetStart(), t_.GetEnd()
    hw_ = mm(t_.GetWidth(pcbnew.F_Cu) if t_.GetClass() == 'PCB_VIA' else t_.GetWidth()) / 2   # vias: per-layer width in KiCad 10
    segobst.append((t_.GetNetname(), mm(s_.x), mm(s_.y), mm(e_.x), mm(e_.y), hw_))

def dist_seg(px, py, s):
    x1, y1, x2, y2 = s[1], s[2], s[3], s[4]
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - u * dx, py - y1 - u * dy) - s[5]

def dist_rect(px, py, o):
    dx = max(o[1] - px, 0, px - o[3])
    dy = max(o[2] - py, 0, py - o[4])
    return math.hypot(dx, dy)

def ok(net, x, y, sx, sy, me):
    if not (EL < x < ER and ET < y < EB):
        return False
    for o in obst:
        if o is me:
            continue
        if o[0] == net and o[0] != '#hole':
            if dist_rect(x, y, o) < VD / 2 + 0.05:
                return False
            continue
        if dist_rect(x, y, o) < VD / 2 + CL:
            return False
        for t in (0.25, 0.5, 0.75):
            if dist_rect(sx + (x - sx) * t, sy + (y - sy) * t, o) < TW / 2 + CL:
                return False
    for s in segobst:
        if s[0] == net:
            continue
        if dist_seg(x, y, s) < VD / 2 + CL:
            return False
        for t in (0.25, 0.5, 0.75):
            if dist_seg(sx + (x - sx) * t, sy + (y - sy) * t, s) < TW / 2 + CL:
                return False
    for (vx, vy) in vias:
        if math.hypot(vx - x, vy - y) < VD + CL:
            return False
    return True

starts = {(t_.GetStart().x, t_.GetStart().y) for t_ in b.GetTracks()} | {(t_.GetEnd().x, t_.GetEnd().y) for t_ in b.GetTracks()}
def has_stub(p):
    q = p.GetPosition()
    if os.environ.get('FANOUT_FORCE'):
        return False
    return any(abs(q.x - a) < 50000 and abs(q.y - c) < 50000 for a, c in starts)   # 0.05 mm

added, fail = 0, []
for f in b.GetFootprints():
    if ONLY and f.GetReference() not in ONLY:
        continue
    fc = f.GetBoundingBox(False).GetCenter()
    fx, fy = mm(fc.x), mm(fc.y)
    for p in f.Pads():
        if p.GetNetname() not in NETS or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or has_stub(p):
            continue
        pp = p.GetPosition()
        px, py = mm(pp.x), mm(pp.y)
        r = p.GetBoundingBox()
        me = next((o for o in obst if o[0] == p.GetNetname() and abs(o[1] - mm(r.GetLeft())) < 1e-6
                   and abs(o[2] - mm(r.GetTop())) < 1e-6), None)
        base = math.atan2(py - fy, px - fx) if (px, py) != (fx, fy) else 0
        hw = max(mm(r.GetWidth()), mm(r.GetHeight())) / 2
        done = False
        for d in [hw + 0.6 + i * 0.25 for i in range(10)]:
            for da in (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180):
                a = base + math.radians(da)
                x, y = px + d * math.cos(a), py + d * math.sin(a)
                if ok(p.GetNetname(), x, y, px, py, me):
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                    v.SetWidth(MM(VD))
                    v.SetDrill(MM(VDR))
                    v.SetNet(p.GetNet())
                    v.SetLocked(True)
                    b.Add(v)
                    t = pcbnew.PCB_TRACK(b)
                    t.SetStart(pp)
                    t.SetEnd(v.GetPosition())
                    t.SetWidth(MM(TW))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(p.GetNet())
                    t.SetLocked(True)
                    b.Add(t)
                    vias.append((x, y))
                    added += 1
                    done = True
                    break
            if done:
                break
        if not done:
            fail.append(f"{f.GetReference()}.{p.GetNumber()}")
b.Save(B)
print("fanout vias", added, "failed", len(fail), fail)
