# GateBench front silkscreen: block outlines v2.
# Each block is a polygon hugging its parts AND their labels (union of courtyards + texts, then a
# morphological close with 45-degree chamfers), so the line never cuts a member's label. It is only
# broken where it would cross a pad or a foreign text. Block names are knockout tabs sitting on the line.
import math
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0, W, H = 72.5, 21.2, 170.0, 130.0
MM, mm = pcbnew.FromMM, pcbnew.ToMM
FS = pcbnew.F_SilkS
CH = pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}

# ---- remove the old outlines (board-level 0.15 mm silk lines) and their titles
old = [d for d in b.GetDrawings() if d.GetLayer() == FS and (
    (d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcbnew.SHAPE_T_SEGMENT)
    or (d.GetClass() == 'PCB_TEXT' and d.GetText() in ('ANALOG', 'USER', 'I/O', 'WS2812')
        or (d.GetClass() == 'PCB_TEXT' and d.GetText() == 'VGA' and mm(d.GetPosition().x) - X0 < 125)))]
for d in old:
    b.Remove(d)
print('removed', len(old))

def rel(f):
    return mm(f.GetPosition().x) - X0, mm(f.GetPosition().y) - Y0

def rect_poly(r, g):
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    for x, y in ((r.GetLeft() - g, r.GetTop() - g), (r.GetRight() + g, r.GetTop() - g),
                 (r.GetRight() + g, r.GetBottom() + g), (r.GetLeft() - g, r.GetBottom() + g)):
        ps.Append(int(x), int(y))
    return ps

def crt(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    return c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)

def ftexts(f):
    return [t for t in (f.Reference(), f.Value()) if t.IsVisible() and t.GetLayer() == FS]

board_texts = [d for d in b.GetDrawings() if d.GetLayer() == FS and d.GetClass() == 'PCB_TEXT']

BLOCKS = {
    'ANALOG': [r for r, f in F.items() if f.GetSheetname() in ('/ADC/', '/DAC/') and r not in ('R63', 'R73', 'R99')]
              + ['U12', 'C12', 'U5', 'C10', 'R26'] + [f'C{n}' for n in range(27, 39)],
    'VGA': ['J11'] + [f'R{n}' for n in range(101, 113)] + [f'TP{n}' for n in range(31, 36)],
    'WS2812': [f'D{n}' for n in range(10, 18)] + ['C40', 'R113'],
    'USER': ['BTN_UP1', 'BTN_DOWN1', 'BTN_LEFT1', 'BTN_RIGHT1', 'BTN_CENTER1', 'BTN1', 'SW17', 'SW18', 'R19', 'RN1']
            + [r for r, f in F.items() if f.GetSheetname() == '/Input Chain/' and r.startswith('R')
               and rel(f)[1] < 96 and rel(f)[0] < 120],
    'I/O': [r for r, f in F.items() if rel(f)[1] >= 97 and not r.startswith('H')],
}
# WS2812 decoupling caps: caps whose nearest LED/IC is one of the WS2812
leds = [F[f'D{n}'] for n in range(10, 18)]
for r, f in F.items():
    if r.startswith('C') and r not in BLOCKS['WS2812']:
        d = min(math.dist(rel(f), rel(l)) for l in leds)
        others = [math.dist(rel(f), rel(g)) for q, g in F.items() if q[0] == 'U' or q.startswith('595') or q.startswith('165')]
        if d < 6 and d < min(others):
            BLOCKS['WS2812'].append(r)
owner = {r: k for k, v in BLOCKS.items() for r in v}

# ---- obstacles for cutting lines / placing tabs
def pad_boxes():
    return [p.GetBoundingBox() for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.F_Mask)]
PADS = pad_boxes()
SHAPES = [g for f in b.GetFootprints() for g in f.GraphicalItems() if g.GetLayer() == FS and g.GetClass() == 'PCB_SHAPE']
BODIES = ['J1', 'J2', 'J3', 'J5', 'J6', 'J10', 'J11', 'J12', 'U11', 'KEYBOARD1', 'SW17', 'RV1', 'U9', 'BTN1',
          'BTN_UP1', 'BTN_DOWN1', 'BTN_LEFT1', 'BTN_RIGHT1', 'BTN_CENTER1']
HID = []
for r in BODIES:
    q = crt(F[r]); q.Inflate(-MM(0.5)); HID.append(q)
HID.append(pcbnew.BOX2I(pcbnew.VECTOR2I(MM(X0 + 1.0), MM(Y0 + 11.0)), pcbnew.VECTOR2L(MM(61.5), MM(20.5))))   # plugged UPduino
def shape_hit_box(bb):
    return any(overlaps(bb, g.GetBoundingBox(), MM(0.2)) and g.HitTest(bb, False, MM(0.2)) for g in SHAPES)

def inside(pt, box, g=0):
    return box.GetLeft() - g <= pt[0] <= box.GetRight() + g and box.GetTop() - g <= pt[1] <= box.GetBottom() + g

def overlaps(a, c, g=0):
    return not (a.GetRight() + g < c.GetLeft() or a.GetLeft() - g > c.GetRight() or a.GetBottom() + g < c.GetTop() or a.GetTop() - g > c.GetBottom())

tabs = []
done_polys = []
DRAW_LINES = False      # outlines looked busy on this board: tabs only (lines still used to place them)
RCLOSE = {'WS2812': 4.0}
TAB_NEAR = {'ANALOG': (140.0, 52.0)}       # preferred tab spot (board mm); default: topmost edge
TAB_INSIDE = {'ANALOG'}                     # off-line tabs must sit inside the block
board_clip = pcbnew.SHAPE_POLY_SET()
board_clip.NewOutline()
for x, y in ((0.7, 0.7), (W - 0.7, 0.7), (W - 0.7, H - 0.7), (0.7, H - 0.7)):
    board_clip.Append(MM(X0 + x), MM(Y0 + y))

for name, refs in BLOCKS.items():
    refs = [r for r in refs if r in F]
    mem = pcbnew.SHAPE_POLY_SET()
    for r in refs:
        mem.BooleanAdd(rect_poly(crt(F[r]), MM(0.8)))
        for t in ftexts(F[r]):
            mem.BooleanAdd(rect_poly(t.GetBoundingBox(), MM(0.6)))
    # board texts sitting among the members belong to the block too
    near = mem.CloneDropTriangulation() if hasattr(mem, 'CloneDropTriangulation') else pcbnew.SHAPE_POLY_SET(mem)
    near.Inflate(MM(1.5), CH, MM(0.01))
    owned = [t for t in board_texts if near.Contains(t.GetBoundingBox().GetCenter())]
    for t in owned:
        mem.BooleanAdd(rect_poly(t.GetBoundingBox(), MM(0.6)))
    # morphological close: fill gaps between parts, chamfered corners
    R = MM(RCLOSE.get(name, 6.0))
    mem.Inflate(R, CH, MM(0.01))
    mem.Deflate(R, CH, MM(0.01))
    mem.BooleanIntersection(board_clip)
    prevs = list(done_polys)
    for prev in prevs:
        mem.BooleanSubtract(prev)
    mem.Simplify()
    done_polys.append(pcbnew.SHAPE_POLY_SET(mem))
    mem.Simplify()
    own_ids = {id(t) for t in owned}
    foreign = [t.GetBoundingBox() for t in board_texts if t not in owned] + \
              [t.GetBoundingBox() for r, f in F.items() if r not in refs for t in ftexts(f)]
    # tab: knockout title on the topmost horizontal edge (else any horizontal edge), first clear spot
    t = pcbnew.PCB_TEXT(b)
    t.SetText(name); t.SetLayer(FS); t.SetIsKnockout(True)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.3), MM(1.3))); t.SetTextThickness(MM(0.26))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    edges = []
    for i in range(mem.OutlineCount()):
        o = mem.Outline(i)
        n = o.PointCount()
        for k in range(n):
            a, c = o.CPoint(k), o.CPoint((k + 1) % n)
            edges.append((a, c))
    def cands():
        pts = []
        for a, c in edges:
            L = math.hypot(c.x - a.x, c.y - a.y)
            vert = abs(c.x - a.x) < 10
            for k in range(int(L / MM(0.5)) + 1):
                f_ = k * MM(0.5) / L if L else 0
                p_ = pcbnew.VECTOR2I(int(a.x + (c.x - a.x) * f_), int(a.y + (c.y - a.y) * f_))
                pts.append((1 if vert else 0, p_.y if not vert else p_.x, p_))
        # on the line first; then nudged off it by up to 1.6 mm; then a smaller tab.
        # With a preferred spot, distance to it ranks first and every variant is tried at each point.
        passes = ((1.3, (0,)), (1.3, (0.8, -0.8, 1.6, -1.6)), (1.0, (0, 0.8, -0.8, 1.6, -1.6)))
        pr = TAB_NEAR.get(name)
        def variants(vert, p_, size, offs):
            for o_ in offs:
                d_ = pcbnew.VECTOR2I(MM(o_), 0) if vert else pcbnew.VECTOR2I(0, MM(o_))
                if o_ and name in TAB_INSIDE and not mem.Contains(p_ + d_):
                    continue            # a tab off the line must sit inside its own block
                yield size, (90 if vert else 0), p_ + d_, (0, 0, 'any')
        if pr:
            for vert, _, p_ in sorted(pts, key=lambda q: math.dist((mm(q[2].x) - X0, mm(q[2].y) - Y0), pr)):
                for size, offs in passes:
                    yield from variants(vert, p_, size, offs)
        else:
            for size, offs in passes:
                for vert, _, p_ in sorted(pts, key=lambda q: (q[0], q[1])):
                    yield from variants(vert, p_, size, offs)
    import collections; why = collections.Counter()
    placed = None
    mbs = [t2.GetBoundingBox() for r in refs for t2 in ftexts(F[r])] + [q.GetBoundingBox() for q in owned]
    for size, ang, pos, (lo, hi, kind) in cands():
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(0.2 * size))
        t.SetTextAngleDegrees(ang)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(pos)
        bb = t.GetBoundingBox()
        if kind == 'h' and bb.GetRight() > hi - MM(1):
            continue
        if kind == 'v' and bb.GetTop() < lo + MM(1):
            continue
        if bb.GetTop() < MM(Y0 + 0.9) or bb.GetLeft() < MM(X0 + 0.9) or bb.GetRight() > MM(X0 + W - 0.9) or bb.GetBottom() > MM(Y0 + H - 0.9):
            why['edge'] += 1; continue
        if any(overlaps(bb, h) for h in HID):
            why['hidden'] += 1; continue
        if shape_hit_box(bb):
            why['silk'] += 1; continue
        if any(overlaps(bb, p, MM(0.25)) for p in PADS):
            why['pad'] += 1; continue
        if any(overlaps(bb, q, MM(0.15)) for q in foreign):
            why['foreign'] += 1; continue
        if any(overlaps(bb, q, MM(0.15)) for q in mbs + tabs):
            why['member'] += 1; continue
        placed = bb
        break
    if placed:
        b.Add(t)
        tabs.append(placed)
    else:
        print('  no room for tab', name, dict(why))
    # draw the outline, broken around pads, foreign texts and the tab
    blockers = [p for p in PADS] + foreign + ([placed] if placed else [])
    nseg = 0
    for a, c in (edges if DRAW_LINES else []):
        eb = pcbnew.BOX2I(pcbnew.VECTOR2I(min(a.x, c.x), min(a.y, c.y)), pcbnew.VECTOR2L(abs(c.x - a.x) + 1, abs(c.y - a.y) + 1))
        near_sh = [g for g in SHAPES if overlaps(eb, g.GetBoundingBox(), MM(0.6))]
        L = math.hypot(c.x - a.x, c.y - a.y)
        steps = max(1, int(L / MM(0.2)))
        run = None
        for k in range(steps + 1):
            px, py = a.x + (c.x - a.x) * k / steps, a.y + (c.y - a.y) * k / steps
            free = not any(inside((px, py), q, MM(0.3)) for q in blockers) and not any(pp.Collide(pcbnew.VECTOR2I(int(px), int(py)), MM(0.3)) for pp in prevs) and not any(g.HitTest(pcbnew.VECTOR2I(int(px), int(py)), MM(0.3)) for g in near_sh)
            if free and run is None:
                run = (px, py)
            if (not free or k == steps) and run is not None:
                ex, ey = (px, py) if free else (a.x + (c.x - a.x) * (k - 1) / steps, a.y + (c.y - a.y) * (k - 1) / steps)
                if math.hypot(ex - run[0], ey - run[1]) > MM(0.5):
                    sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetLayer(FS); sh.SetWidth(MM(0.15))
                    sh.SetStart(pcbnew.VECTOR2I(int(run[0]), int(run[1]))); sh.SetEnd(pcbnew.VECTOR2I(int(ex), int(ey)))
                    b.Add(sh); nseg += 1
                run = None
    print(f'  {name}: {len(refs)} parts, {len(owned)} texts, {mem.OutlineCount()} outline(s), {nseg} segments')

b.Save(PCB)
