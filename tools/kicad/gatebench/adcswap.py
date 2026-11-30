# GateBench: fix the crossed ADC CS/CLK on the copper (U10 pin 8 = CS, pin 11 = CLK), and move the CS pull-up
# R63 off the SCK trunk onto the CS trunk. Pad nets must already be synced (pcbsync PCBSYNC_KEEP=1).
# Removals are done on the text (pcbnew Remove() + iterating crashes this build); additions with pcbnew.
import re
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
SCK, CS = 'PMOD_9', 'SPI_CS_ADC'
DROP_SEG = [(SCK, (151.58, 72.09), (149.78, 73.89)), (SCK, (149.78, 73.89), (148.47, 73.89)),
            (SCK, (145.03, 73.81), (148.39, 73.81)), (SCK, (148.39, 73.81), (148.47, 73.89)),
            (CS, (148.47, 70.08), (148.29, 69.89)), (CS, (148.29, 69.89), (145.08, 69.89)),
            (CS, (145.08, 69.89), (145.08, 46.16)),                 # split later at the R63 via
            ('+3V3', (108.99, 48.18), (108.99, 47.1))]
DROP_VIA = [('+3V3', (108.99, 47.1))]

t = open(PCB, encoding='utf-8').read()
def blocks(kind):
    for m in re.finditer(r'\n\t\(' + kind + r'\n', t):
        s = m.start() + 1; d = 0
        for k in range(s, len(t)):
            if t[k] == '(': d += 1
            elif t[k] == ')':
                d -= 1
                if d == 0:
                    yield s, k + 1; break
def close(a, b, tol=0.02):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol
cut = []
for s, e in blocks('segment'):
    blk = t[s:e]
    st = tuple(map(float, re.search(r'\(start ([\d.\-]+) ([\d.\-]+)\)', blk).groups()))
    en = tuple(map(float, re.search(r'\(end ([\d.\-]+) ([\d.\-]+)\)', blk).groups()))
    net = re.search(r'\(net "([^"]*)"\)', blk).group(1)
    st, en = (st[0] - X0, st[1] - Y0), (en[0] - X0, en[1] - Y0)
    for n, a, c in DROP_SEG:
        if n == net and ((close(st, a) and close(en, c)) or (close(st, c) and close(en, a))):
            cut.append((s, e)); break
for s, e in blocks('via'):
    blk = t[s:e]
    at = tuple(map(float, re.search(r'\(at ([\d.\-]+) ([\d.\-]+)\)', blk).groups()))
    net = re.search(r'\(net "([^"]*)"\)', blk).group(1)
    for n, a in DROP_VIA:
        if n == net and close((at[0] - X0, at[1] - Y0), a):
            cut.append((s, e))
assert len(cut) == len(DROP_SEG) + len(DROP_VIA), f'matched {len(cut)} of {len(DROP_SEG) + len(DROP_VIA)}'
for s, e in sorted(cut, reverse=True):
    t = t[:s - 1] + t[e:]
open(PCB, 'w', encoding='utf-8').write(t)
print('removed', len(cut))

MM, mm = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(PCB)
P = lambda x, y: pcbnew.VECTOR2I(MM(X0 + x), MM(Y0 + y))
NET = lambda n: b.FindNet(n)

def seg(net, pts, layer=pcbnew.F_Cu, w=0.2):
    for a, c in zip(pts, pts[1:]):
        tr = pcbnew.PCB_TRACK(b)
        tr.SetStart(P(*a)); tr.SetEnd(P(*c)); tr.SetWidth(MM(w)); tr.SetLayer(layer); tr.SetNet(NET(net))
        b.Add(tr)

def via(net, x, y, d=0.45, drill=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(drill)); v.SetNet(NET(net))
    b.Add(v)

# SCK: tap to pad 11 (CLK) past the MISO via, and the trunk around the bottom of pad 8
seg(SCK, [(151.58, 72.09), (151.01, 72.09), (150.5, 71.58), (150.5, 70.08), (148.47, 70.08)])
seg(SCK, [(151.58, 72.09), (150.0, 73.67), (150.0, 74.55), (145.4, 74.55), (145.03, 73.81)])
# CS: from the under-body via down on B.Cu, new via, then to pad 8 (~CS)
seg(CS, [(145.08, 69.89), (146.2, 73.0)], pcbnew.B_Cu)
via(CS, 146.2, 73.0)
seg(CS, [(146.2, 73.0), (148.47, 73.89)])

# ---- R63 (CS pull-up): off the SCK trunk, onto the CS B.Cu trunk at x = 145.08
r = b.FindFootprintByReference('R63')
r.SetOrientationDegrees(0)
r.SetPosition(P(146.68, 53.0))
pads = {p.GetNumber(): p for p in r.Pads()}
if mm(pads['1'].GetPosition().x) > mm(pads['2'].GetPosition().x):
    r.SetOrientationDegrees(180)
p1 = (mm(pads['1'].GetPosition().x) - X0, mm(pads['1'].GetPosition().y) - Y0)
p2 = (mm(pads['2'].GetPosition().x) - X0, mm(pads['2'].GetPosition().y) - Y0)
seg(CS, [(145.08, 46.16), (145.08, 53.0), (145.08, 69.89)], pcbnew.B_Cu)
via(CS, 145.08, 53.0)
seg(CS, [(145.08, 53.0), p1])
seg('+3V3', [p2, (p2[0] + 1.1, 53.0)], w=0.3)
via('+3V3', p2[0] + 1.1, 53.0, 0.6, 0.3)
print('R63 pads', [round(v, 2) for v in p1 + p2])

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print('done')
