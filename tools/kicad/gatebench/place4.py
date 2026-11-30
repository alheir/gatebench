# GateBench placement pass 4 (170x130): analog block bottom-right, d-pad centre, ordered bottom rows,
# UPduino series resistors under the module, greedy packing of the small parts near what they connect to.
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
    bb = f.GetBoundingBox(False)                        # place by body centre, not by origin
    c = bb.GetCenter()
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x + MM(X0 + x) - c.x, p.y + MM(Y0 + y) - c.y))

def cy(f):
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return [mm(r.GetLeft()) - X0, mm(r.GetTop()) - Y0, mm(r.GetRight()) - X0, mm(r.GetBottom()) - Y0]

# ---------------------------------------------------------------- explicit anchors
A = {}
# bottom rows: switches SW16..SW1 and LEDs LED16..LED1 left to right on the same x grid
xs = [21 + 8.6 * i for i in range(16)]
for i, x in enumerate(xs):
    A[f'SW{16 - i}'] = (x, 122.5, None)
    A[f'LED{16 - i}'] = (x, 100, None)
# chain row, ordered by what each chip drives
for x, ref in zip([30, 53, 76, 99, 122, 145], ['595_4', '165_1', '165_3', '165_4', '595_3', '165_2']):
    A[ref] = (x, 109, None)
# LED resistor arrays under their LEDs (RN2: LED1-4, RN3: LED5-8, RN4: LED9-12, RN5: LED13-16)
def mid(a, b_):
    return (A[f'LED{a}'][0] + A[f'LED{b_}'][0]) / 2
A['RN2'] = (mid(1, 4), 104, 90)
A['RN3'] = (mid(5, 8), 104, 90)
A['RN4'] = (mid(9, 12), 104, 90)
A['RN5'] = (mid(13, 16), 104, 90)
# d-pad cross, centre
cxp, cyp = 103, 76
A.update({'BTN_UP1': (cxp, cyp - 12, None), 'BTN_DOWN1': (cxp, cyp + 12, None), 'BTN_LEFT1': (cxp - 12.5, cyp, None),
          'BTN_RIGHT1': (cxp + 12.5, cyp, None), 'BTN_CENTER1': (cxp, cyp, None)})
# encoder, DIP and the debounced button left of the d-pad
A.update({'SW17': (80, 62, None), 'SW18': (79, 80, None), 'BTN1': (79, 90.5, None)})
# analog block, bottom right; jacks out through the right edge
A.update({'U11': (162.5, 59, None), 'J10': (162.5, 76, None), 'J9': (152, 59, 0),
          'RV1': (128, 60, None), 'R70': (128, 76, None),
          'U10': (146, 70, 0), 'U12': (146, 84, 0), '595_5': (130, 89, 0), 'U5': (121, 51, 0),
          'J7': (166, 94, None)})
# right edge above the analog block: WS2812 out and Qwiic
A.update({'J12': (161, 37, None), 'J6': (164, 49, None)})
# power: main LDO and the WS2812 bulk near the 5 V entry / start of the WS row
A.update({'U4': (66, 13, 0), 'C40': (66, 31, 0)})

for ref, (x, y, r) in A.items():
    put(ref, x, y, r)

# ---------------------------------------------------------------- UPduino series parts under the module
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads():
        pads[p.GetNetname()].append((f.GetReference(), p))
u1 = F['U1']
under = []
for p in u1.Pads():
    n = p.GetNetname()
    if not n or n in ('GND',):
        continue
    for ref, q in pads[n]:
        if ref == 'U1' or ref not in F:
            continue
        f = F[ref]
        if ref[0] in 'RC' and len(list(f.Pads())) == 2 and sheet.get(ref) == '/':
            px, py = mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0
            top = py < 20
            put(ref, px, py + (3.6 if top else -3.6), 90)
            under.append(ref)
print('under UPduino:', under)

# ---------------------------------------------------------------- greedy packing
fixed = set(A) | set(under) | {'U1', 'H1', 'H2', 'H3', 'H4'}
movable_sheets = {'/ADC/', '/DAC/'}
greedy = []
for ref, f in F.items():
    if ref in fixed:
        continue
    x, y = mm(f.GetPosition().x) - X0, mm(f.GetPosition().y) - Y0
    small = len(list(f.Pads())) <= 8
    offboard = not (0 <= x <= W and 0 <= y <= H)
    in_old_analog = 60 <= x <= 118 and 32 <= y <= 66
    dpad_side = sheet.get(ref) == '/Input Chain/' and ref[0] in 'RC' and 100 <= x <= 160 and 60 <= y <= 104
    if offboard or (small and (sheet.get(ref) in movable_sheets or in_old_analog or dpad_side)) \
            or ref.startswith(('TP2', 'TP3')) and sheet.get(ref) in movable_sheets:
        greedy.append(ref)
for ref in greedy:                         # park them off-board so they do not block
    put(ref, 300, 300)

PWR = {'GND', '+3V3', '+5V', '+3V3_ANA', ''}
def boxes(skip):
    out = []
    for r_, f in F.items():
        if r_ in skip:
            continue
        x0, y0, x1, y1 = cy(f)
        if x0 > W + 50:
            continue
        out.append((r_, x0, y0, x1, y1))
    return out

def target(ref):
    pts = []
    for p in F[ref].Pads():
        n = p.GetNetname()
        if n in PWR:
            continue
        for r_, q in pads[n]:
            if r_ == ref or r_ in greedy_left:
                continue
            pts.append((mm(q.GetPosition().x) - X0, mm(q.GetPosition().y) - Y0))
    if not pts:      # only power pins: sit next to the first IC on the same sheet
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

greedy_left = set(greedy)
order = sorted(greedy, key=lambda r_: (0 if sheet.get(r_) in movable_sheets else 1, -len(list(F[r_].Pads()))))
fails = []
for _ in range(2):
    pending = [r_ for r_ in order if r_ in greedy_left]
    for ref in pending:
        t = target(ref)
        if t is None:
            continue
        f = F[ref]
        put(ref, t[0], t[1])
        w = cy(f)
        hw, hh = (w[2] - w[0]) / 2, (w[3] - w[1]) / 2
        others = boxes({ref} | greedy_left)
        ok = None
        for rr in range(0, 300):
            r = rr * 0.25
            for a in range(0, 360, 15 if r else 360):
                x = t[0] + r * math.cos(math.radians(a))
                y = t[1] + r * math.sin(math.radians(a))
                q = (x - hw - .25, y - hh - .25, x + hw + .25, y + hh + .25)
                if q[0] < 1 or q[1] < 1 or q[2] > W - 1 or q[3] > H - 1:
                    continue
                if all(q[2] < o[1] or q[0] > o[3] or q[3] < o[2] or q[1] > o[4] or o[0] == 'U1' and ref[0] in 'RC'
                       for o in others):
                    ok = (x, y)
                    break
            if ok:
                break
        if ok:
            put(ref, ok[0], ok[1])
            greedy_left.discard(ref)
        elif _ == 1:
            fails.append(ref)
for ref in list(greedy_left):            # power-only parts: next to the nearest IC of their sheet
    ics = [r_ for r_ in F if sheet.get(r_) == sheet.get(ref) and r_[0] == 'U' and r_ not in greedy_left]
    if ics:
        f = F[ics[0]]
        put(ref, mm(f.GetPosition().x) - X0 + 6, mm(f.GetPosition().y) - Y0)
    fails.append(ref)
b.Save(PCB)
print('greedy placed', len(greedy) - len(fails), 'fallback', fails)
