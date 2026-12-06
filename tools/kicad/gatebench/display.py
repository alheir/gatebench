# Display cluster tidy-up: PNPs + base resistors in a grid under 595_1, segment resistors in a row under
# 595_2, keypad column resistors stacked next to KEYBOARD1, chain-extension series resistors next to J8.
# Prints the nets to strip and the GND/+3V3 pad points (absolute mm) of the moved parts.
# display.py --refs: after routing, places the references of those parts (one side per row).
import sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}

# ref: (x, y, angle, net that must end up on the given side)  side: 'L' left, 'T' top, 'B' bottom
PLACE = {}
for i, (q, r) in enumerate([('Q1', 'R58'), ('Q3', 'R60'), ('Q2', 'R59'), ('Q4', 'R61')]):
    x = 110.0 + 4.0 * i
    PLACE[q] = (x, 87.6, 270, None)
    PLACE[r] = (x, 84.3, 0, ('preSEG', 'L'))
for i, r in enumerate(['R51', 'R52', 'R53', 'R54', 'R55', 'R56', 'R57', 'R50']):
    PLACE[r] = (126.0 + 2.0 * i, 86.0, 90, ('595_2', 'T'))
for i, r in enumerate(['R45', 'R44', 'R43', 'R42']):
    PLACE[r] = (96.9, 70.6 + 2.0 * i, 0, ('KB_COL', 'L'))
for i, r in enumerate(['R46', 'R47', 'R48', 'R49']):   # above the KB_ROW1/KB_ROW4 tracks at y 98.9/99.4
    PLACE[r] = (91.0, 91.6 + 2.0 * i, 0, ('EXT_', 'L'))

def side_ok(f, key, side):
    p = [pd for pd in f.Pads() if key in pd.GetNetname()][0].GetPosition()
    c = f.GetPosition()
    return {'L': p.x < c.x, 'T': p.y < c.y, 'B': p.y > c.y}[side]

def place():
    nets, pts = set(), []
    for ref, (x, y, ang, want) in PLACE.items():
        f = fps[ref]
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        f.SetOrientationDegrees(ang)
        if want and not side_ok(f, *want):
            f.SetOrientationDegrees(ang + 180)
        assert not want or side_ok(f, *want), ref
        for pd in f.Pads():
            n = pd.GetNetname()
            if n in ('GND', '+3V3'):
                pts.append((ref, pd.GetNumber()))
            elif n:
                nets.add(n)
    b.Save(PCB)
    print('NETS', ' '.join(sorted(nets)))
    print('PLANEPADS', ' '.join(f'{r}.{p}' for r, p in pts))

# --- references (run with --refs after routing): one consistent side per row
def refs():
    b = pcbnew.LoadBoard(PCB)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    def put(ref, x, y, vis=True):
        t = fps[ref].Reference()
        t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); t.SetTextThickness(MM(0.15))
        t.SetTextAngleDegrees(0); t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); t.SetVisible(vis)
    for i, r in enumerate(['R51', 'R52', 'R53', 'R54', 'R55', 'R56', 'R57', 'R50']):
        put(r, 126.0 + 2.0 * i, 83.35 if i % 2 == 0 else 88.75)
    for i, r in enumerate(['R58', 'R60', 'R59', 'R61']):
        put(r, 110.0 + 4.0 * i, 82.95)
    for q in ('Q1', 'Q2', 'Q3', 'Q4'):
        put(q, fps[q].GetPosition().x / 1e6, fps[q].GetPosition().y / 1e6, False)
    for i, r in enumerate(['R45', 'R44', 'R43', 'R42']):
        put(r, 94.0, 70.6 + 2.0 * i)
    for i, r in enumerate(['R46', 'R47', 'R48', 'R49']):
        put(r, 94.0, 91.6 + 2.0 * i)
    put('U9', 95.6, 103.5)
    b.Save(PCB)
    print('refs placed')

refs() if '--refs' in sys.argv else place()
