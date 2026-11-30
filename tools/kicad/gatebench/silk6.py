# GateBench back silkscreen v2: reference tables in clear blocks, power tree, bigger inventory box, repo QR.
# Replaces the one-line reference card and the small PLACA #/GRUPO box from silk2.py. Reports overlaps with pads.
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
URL = 'https://github.com/alheir/gatebench'
mm, MM = pcbnew.ToMM, pcbnew.FromMM
BS = pcbnew.B_SilkS
b = pcbnew.LoadBoard(PCB)

# ---- drop the old card, inventory box and its texts
old = [d for d in b.GetDrawings() if d.GetLayer() == BS and (
    (d.GetClass() == 'PCB_TEXT' and (d.GetText() in ('PLACA #', 'GRUPO') or d.GetText().startswith('OUT chain')))
    or (d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcbnew.SHAPE_T_RECT))]
for d in old:
    b.Remove(d)

def box(r, g=0.0):
    return (mm(r.GetLeft()) - X0 - g, mm(r.GetTop()) - Y0 - g, mm(r.GetRight()) - X0 + g, mm(r.GetBottom()) - Y0 + g)

pads = [box(p.GetBoundingBox(), 0.3) for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcbnew.B_Cu)]
def check(item, what):
    q = box(item.GetBoundingBox())
    if any(not (q[2] <= o[0] or q[0] >= o[2] or q[3] <= o[1] or q[1] >= o[3]) for o in pads):
        print('  overlaps a pad:', what)
    if q[0] < 1 or q[1] < 1 or q[2] > 169 or q[3] > 129:
        print('  off board:', what)
    return q

def text(s, x, y, h=1.0, bold=False):
    """x, y = left/top of the text as seen from the back (board x grows to the left there)."""
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetLayer(BS); t.SetMirrored(True)
    t.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h)))
    t.SetTextThickness(MM(0.25 if bold else 0.15))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
    t.SetPosition(pcbnew.VECTOR2I(MM(X0 + x), MM(Y0 + y)))
    q = box(t.GetBoundingBox())                       # shift so the visual left edge (max board x) sits at x
    t.Move(pcbnew.VECTOR2I(MM(x - q[2]), MM(y - q[1])))
    b.Add(t)
    return check(t, s.split('\n')[0])

def line(x0, y0, x1, y1, w=0.2):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(BS); s.SetWidth(MM(w))
    s.SetStart(pcbnew.VECTOR2I(MM(X0 + x0), MM(Y0 + y0))); s.SetEnd(pcbnew.VECTOR2I(MM(X0 + x1), MM(Y0 + y1)))
    b.Add(s)

def rect(x0, y0, x1, y1, w=0.2):
    r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(BS); r.SetWidth(MM(w))
    r.SetStart(pcbnew.VECTOR2I(MM(X0 + x0), MM(Y0 + y0))); r.SetEnd(pcbnew.VECTOR2I(MM(X0 + x1), MM(Y0 + y1)))
    b.Add(r)
    check(r, 'rect')

def table(title, rows, x, y, col=9.5, h=1.1):
    """title + two columns (bits | meaning), underline below the title. x = visual left edge."""
    text(title, x, y, h=1.3, bold=True)
    line(x, y + 2.0, x - 34, y + 2.0, 0.15)
    text('\n'.join(r[0] for r in rows), x, y + 2.8, h=h)
    text('\n'.join(r[1] for r in rows), x - col, y + 2.8, h=h)

# ---- top free band (between the UPduino/LA headers and the hole row): the two shift chains
table('OUT CHAIN  (595, MSB first)', [('31-16', 'LED 15..0'), ('15-8', 'SEG A..G, DP'),
      ('7-4', 'DIGIT 4..1'), ('3-0', 'KEY COL 4..1')], 101.0, 17.5)
table('IN CHAIN  (165, bit 31 first)', [('31', 'DIP 1'), ('30-26', 'BTN U D L R C'), ('25-24', 'EXT IN 1..0'),
      ('23', 'DIP 0'), ('22', 'ENC SW'), ('21-20', 'ENC B, A'), ('19-16', 'KEY ROW 4..1'),
      ('15-0', 'SW 15..0')], 146.0, 17.0)

# ---- bottom band: power tree, inventory box, QR
text('POWER', 80.0, 97.0, h=1.3, bold=True)
line(80.0, 99.0, 40.0, 99.0, 0.15)
text('USB-B / 5V EXT  ->  PTC 750 mA  ->  5V\n'
     '5V  ->  AMS1117  ->  3V3\n'
     '5V  ->  ferrite  ->  AP2112K  ->  3V3A  (ADC, DAC)\n'
     'max 500 mA from USB', 80.0, 99.8, h=1.1)

# board number: solid silk patch to write on with a marker, title above it
bx0, by0, bx1, by1 = 151.0, 99.0, 129.0, 115.8          # visual left .. right, 22 x 16.8 mm
text('N° PLACA', bx0, by0 - 2.6, h=1.5, bold=True)
patch = pcbnew.PCB_SHAPE(b); patch.SetShape(pcbnew.SHAPE_T_RECT); patch.SetLayer(BS)
patch.SetFilled(True); patch.SetWidth(MM(0.2))
patch.SetStart(pcbnew.VECTOR2I(MM(X0 + bx1), MM(Y0 + by0))); patch.SetEnd(pcbnew.VECTOR2I(MM(X0 + bx0), MM(Y0 + by1)))
b.Add(patch); check(patch, 'board number patch')

q = pcbnew.PCB_BARCODE(b)
q.SetKind(pcbnew.BARCODE_T_QR_CODE)
q.SetText(URL)
q.SetLayer(pcbnew.F_SilkS)                       # built on the front, flipped below so it reads from the back
q.SetErrorCorrection(pcbnew.BARCODE_ECC_T_M)
q.SetWidth(MM(13)); q.SetHeight(MM(13))
q.SetShowText(False)
q.SetPosition(pcbnew.VECTOR2I(MM(X0 + 67.5), MM(Y0 + 80.0)))
if hasattr(q, 'AssembleBarcode'):
    q.AssembleBarcode()
q.Flip(q.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
b.Add(q)
print('  QR box', [round(v, 1) for v in check(q, 'QR')])
text('github.com/alheir/gatebench', 80.2, 70.7, h=1.0)

b.Save(PCB)
print('back silk v2 done, removed', len(old))
