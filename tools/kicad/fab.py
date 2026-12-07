# JLC fabrication + assembly outputs from the KiCad board:
#   fab/gerbers/*  (gerbers + Excellon drill, Protel names, no X2) and fab/<name>-gerbers.zip
#   fab/<name>-bom.csv  JLC BOM: Comment, Designator, Footprint, LCSC  (grouped by value+footprint+LCSC)
#   fab/<name>-cpl.csv  JLC CPL: Designator, Mid X, Mid Y, Layer, Rotation
#   fab/<name>-hand.csv parts marked Assembly=hand (soldered at the lab), with LCSC as purchase reference
#   fab/<name>-lcsc.csv the same hand parts grouped by LCSC number, ready for the LCSC BOM tool: quantity per
#                       board times FAB_BOARDS (default 10). A symbol field Qty multiplies (2 header strips for U1)
#                       Male PinHeader_NxM footprints become 40-column breakaway strips (count = first-fit packing)
# Parts that are DNP or excluded from the BOM go nowhere; parts in the BOM without an LCSC number are reported.
# usage: [FAB_BOARDS=5] python.exe (KiCad) fab.py
import collections, csv, os, re, subprocess, zipfile
import pcbnew

HW = 'D:/dev/itba/gatebench/hardware'
PCB = f'{HW}/gatebench.kicad_pcb'
OUT = f'{HW}/fab'
NAME = 'gatebench'
CLI = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
LAYERS = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'

g = f'{OUT}/gerbers'
os.makedirs(g, exist_ok=True)
for f in os.listdir(g):
    os.remove(os.path.join(g, f))
run = lambda *a: subprocess.run([CLI, *a], check=True, capture_output=True, text=True)
run('pcb', 'export', 'gerbers', '--layers', LAYERS, '--no-x2', '--no-netlist', '--subtract-soldermask', '-o', g + '/', PCB)
run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-zeros-format', 'decimal',
    '--generate-map', '--map-format', 'gerberx2', '-o', g + '/', PCB)
with zipfile.ZipFile(f'{OUT}/{NAME}-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        if 'drl_map' not in f:            # the drill map is documentation; keep it out of the order zip
            z.write(os.path.join(g, f), f)

b = pcbnew.LoadBoard(PCB)
mm = pcbnew.ToMM
rows, groups, missing, hand = [], collections.defaultdict(list), [], []
for f in b.GetFootprints():
    ref = f.GetReference()
    if f.IsDNP() or f.IsExcludedFromBOM():
        continue
    fields = {x.GetName(): x.GetText() for x in f.GetFields()}
    lcsc = fields.get('JLCPCB', '').strip()
    fp = str(f.GetFPID().GetLibItemName())
    if fields.get('Assembly', '').strip().lower() == 'hand':
        hand.append((ref, f.GetValue(), fp, lcsc, fields.get('Note', ''), int(fields.get('Qty', '') or 1)))
        continue
    if not lcsc:
        missing.append((ref, f.GetValue(), fp))
    groups[(f.GetValue(), fp, lcsc)].append(ref)
    p = f.GetPosition()
    rows.append((ref, mm(p.x), -mm(p.y), 'Top' if f.GetLayer() == pcbnew.F_Cu else 'Bottom', f.GetOrientationDegrees() % 360))

def natkey(r):
    m = re.match(r'([A-Za-z_]+)(\d*)', r)
    return (m.group(1), int(m.group(2) or 0)) if m else (r, 0)

with open(f'{OUT}/{NAME}-bom.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC'])
    for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: natkey(sorted(kv[1], key=natkey)[0])):
        w.writerow([val, ','.join(sorted(refs, key=natkey)), fp, lcsc])
with open(f'{OUT}/{NAME}-cpl.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref, x, y, layer, rot in sorted(rows, key=lambda r: natkey(r[0])):
        w.writerow([ref, f'{x:.4f}mm', f'{y:.4f}mm', layer, f'{rot:.1f}'])

BOARDS = int(os.environ.get('FAB_BOARDS', 10))
# Male 2.54 mm headers are bought as 40-column breakaway strips and cut by hand (no per-size MOQ)
STRIPS = {('1', 'Vertical'): 'C2337', ('1', 'Horizontal'): 'C74252',
          ('2', 'Vertical'): 'C2333', ('2', 'Horizontal'): 'C3410'}
def strips_needed(lengths, cols=40):          # first-fit decreasing: whole pieces, a cut piece never spans strips
    bins = []
    for n in sorted(lengths, reverse=True):
        i = next((k for k, used in enumerate(bins) if used + n <= cols), None)
        bins.append(n) if i is None else bins.__setitem__(i, bins[i] + n)
    return len(bins)
assert strips_needed([16] * 5) == 3 and strips_needed([1] * 40) == 1 and strips_needed([8] * 6) == 2
pieces = collections.defaultdict(lambda: [[], []])
order = collections.defaultdict(lambda: [0, [], ''])
def strip_of(fp):
    m = re.fullmatch(r'PinHeader_(\d)x\d+_P2\.54mm_(Vertical|Horizontal)', fp)
    return m and STRIPS[(m[1], m[2])]
for ref, val, fp, lcsc, note, qty in hand:
    if strip_of(fp):
        cols = int(re.search(r'x(\d+)_', fp)[1])
        p = pieces[strip_of(fp)]; p[0] += [cols] * qty * BOARDS; p[1].append(ref)
    elif lcsc:
        o = order[lcsc]; o[0] += qty; o[1].append(ref); o[2] = o[2] or val
with open(f'{OUT}/{NAME}-hand.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Designator', 'Value', 'Footprint', 'LCSC (reference)', 'Note'])
    for ref, val, fp, lcsc, note, qty in sorted(hand, key=lambda r: natkey(r[0])):
        s = strip_of(fp)
        w.writerow([ref, val, fp, s or lcsc, f'cut from {s} strip' if s else note])
with open(f'{OUT}/{NAME}-lcsc.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['LCSC Part Number', 'Quantity', 'Qty per board', 'Comment', 'Designator'])
    for lcsc, (n, refs, val) in sorted(order.items(), key=lambda kv: natkey(sorted(kv[1][1], key=natkey)[0])):
        w.writerow([lcsc, n * BOARDS, n, val, ','.join(sorted(refs, key=natkey))])
    for lcsc, (lengths, refs) in pieces.items():
        w.writerow([lcsc, strips_needed(lengths) + (BOARDS > 1), '', 'header strip 40 col, cut by hand' + (' (+1 spare)' if BOARDS > 1 else ''), ','.join(sorted(refs, key=natkey))])
        order[lcsc] = None

print('gerber files:', len(os.listdir(g)))
print('BOM lines:', len(groups), ' placed parts:', len(rows))
print('hand-soldered:', [h[0] for h in sorted(hand, key=lambda r: natkey(r[0]))])
print('without LCSC number:', missing if missing else 'none')
print(f'LCSC order ({BOARDS} boards): {len(order)} lines; hand parts without LCSC:', [h[0] for h in hand if not h[3]] or 'none')
