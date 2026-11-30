# Import a simple SVG logo (paths with M/L/H/V/A/Z, polygons) onto a silk layer, keeping holes
# (a loop inside another loop is a hole). Usage:
#   svglogo.py file.svg LAYER X Y WIDTH [mirror]      (X, Y = top-left in board mm; mirror for B.SilkS)
import math, re, sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
svg, layer, X, Y, WID = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
MIRROR = len(sys.argv) > 6 and sys.argv[6] == 'mirror'
src = open(svg, encoding='utf-8').read()

def arc_pts(x1, y1, rx, ry, phi, fa, fs, x2, y2, n=24):
    # SVG elliptical arc -> points (endpoint parameterization, rx == ry assumed fine here)
    phi = math.radians(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p = math.cos(phi) * dx + math.sin(phi) * dy
    y1p = -math.sin(phi) * dx + math.cos(phi) * dy
    lam = (x1p ** 2) / rx ** 2 + (y1p ** 2) / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0, num / den)) * (-1 if fa == fs else 1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = math.cos(phi) * cxp - math.sin(phi) * cyp + (x1 + x2) / 2
    cy = math.sin(phi) * cxp + math.cos(phi) * cyp + (y1 + y2) / 2
    a1 = math.atan2((y1p - cyp) / ry, (x1p - cxp) / rx)
    a2 = math.atan2((-y1p - cyp) / ry, (-x1p - cxp) / rx)
    da = a2 - a1
    if fs and da < 0:
        da += 2 * math.pi
    if not fs and da > 0:
        da -= 2 * math.pi
    return [(cx + rx * math.cos(a1 + da * k / n), cy + ry * math.sin(a1 + da * k / n)) for k in range(1, n + 1)]

loops = []
for d in re.findall(r'<path[^>]*\sd="([^"]+)"', src):
    tok = re.findall(r'[MLHVAZmlhvaz]|-?\d*\.?\d+(?:e-?\d+)?', d)
    i, cur, x, y, cmd = 0, [], 0.0, 0.0, None
    def num():
        global i
        i += 1
        return float(tok[i - 1])
    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]; i += 1
            if cmd in 'Zz':
                if cur: loops.append(cur); cur = []
                continue
        if cmd == 'M':
            if cur: loops.append(cur)
            x, y = num(), num(); cur = [(x, y)]; cmd = 'L'
        elif cmd == 'L':
            x, y = num(), num(); cur.append((x, y))
        elif cmd == 'H':
            x = num(); cur.append((x, y))
        elif cmd == 'V':
            y = num(); cur.append((x, y))
        elif cmd == 'A':
            rx, ry, phi, fa, fs, x2, y2 = num(), num(), num(), num(), num(), num(), num()
            cur += arc_pts(x, y, rx, ry, phi, int(fa), int(fs), x2, y2); x, y = x2, y2
        else:
            i += 1
    if cur: loops.append(cur)
for pts in re.findall(r'<polygon[^>]*points="([^"]+)"', src):
    v = list(map(float, re.findall(r'-?\d*\.?\d+', pts)))
    loops.append(list(zip(v[0::2], v[1::2])))

xs = [p[0] for l in loops for p in l]; ys = [p[1] for l in loops for p in l]
minx, maxx, miny = min(xs), max(xs), min(ys)
s = WID / (maxx - minx)
def tr(p):
    px = (p[0] - minx) * s
    if MIRROR:
        px = WID - px
    return pcbnew.VECTOR2I(pcbnew.FromMM(X + px), pcbnew.FromMM(Y + (p[1] - miny) * s))

def inside(pt, poly):
    x, y, c = pt[0], pt[1], False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c

b = pcbnew.LoadBoard(PCB)
L = b.GetLayerID(layer)
outers = [l for l in loops if not any(inside(l[0], o) for o in loops if o is not l)]
n = 0
for o in outers:
    ps = pcbnew.SHAPE_POLY_SET()
    ps.NewOutline()
    for p in o:
        ps.Append(tr(p))
    holes = pcbnew.SHAPE_POLY_SET()       # holes as outlines, unioned, then subtracted (they may touch)
    for h in loops:
        if h is not o and inside(h[0], o):
            holes.NewOutline()
            for p in h:
                holes.Append(tr(p))
    if holes.OutlineCount():
        holes.Simplify()
        ps.BooleanSubtract(holes)
    ps.Fracture()
    sh = pcbnew.PCB_SHAPE(b)
    sh.SetShape(pcbnew.SHAPE_T_POLY)
    sh.SetPolyShape(ps)
    sh.SetFilled(True)
    sh.SetWidth(0)
    sh.SetLayer(L)
    b.Add(sh)
    n += 1
b.Save(PCB)
print(f'{svg}: {len(loops)} loops, {n} filled shapes with holes on {layer}, {WID} x {(max(ys) - miny) * s:.2f} mm')
