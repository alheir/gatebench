# Sync gatebench.kicad_pcb to the schematic netlist by symbol UUID path (like KiCad's "Update PCB").
# - strips all tracks/vias first (text), keeps zones
# - matched footprints keep position/rotation; footprint swapped if the lib id changed
# - new parts are staged to the right of the board; parts gone from the schematic are removed
# - every pad net is reassigned from the netlist
# usage: python.exe (KiCad) pcbsync.py net.xml
import re, sys, collections
import xml.etree.ElementTree as ET
import pcbnew

HW = 'D:/dev/itba/gatebench/hardware/'
PCB = HW + 'gatebench.kicad_pcb'
STD = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
PROJ = {'upduino_v3_1': HW + 'libs/upduino_v3_1/upduino_v3_1.pretty',
        'PJ-320A_Library': HW + 'libs/PJ-320A/PJ-320A_Library.pretty',
        'footprints': HW + 'libs/SM04B-SRSS-TB-LF-SN/footprints.pretty',
        'MLT-8530': HW + 'libs/MLT-8530/MLT-8530.pretty'}

# 1) strip routing (pcbnew Remove() on tracks crashes in this build); PCBSYNC_KEEP=1 keeps it
import os
t = open(PCB, encoding='utf-8').read()
out, pos, n = [], 0, 0
pat = re.compile(r'(?!x)x' if os.environ.get('PCBSYNC_KEEP') else r'\n\t\((segment|via|arc)\b')
while True:
    m = pat.search(t, pos)
    if not m:
        out.append(t[pos:])
        break
    s = m.start() + 1
    out.append(t[pos:s - 1])
    d, j = 0, s
    while True:
        c = t[j]
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                break
        j += 1
    pos = j + 1
    n += 1
open(PCB, 'w', encoding='utf-8').write(''.join(out))
print('tracks/vias stripped', n)

# 2) netlist
root = ET.parse(sys.argv[1]).getroot()
comps = []
for c in root.find('components'):
    sp = c.find('sheetpath').get('tstamps')
    ts = ' '.join(x.text for x in c.findall('tstamps')).split()
    comps.append(dict(ref=c.get('ref'), value=c.findtext('value'), fp=c.findtext('footprint'),
                      paths=[sp + x for x in ts]))
pin_net = {}
for net in root.find('nets'):
    for nd in net.findall('node'):
        pin_net[(nd.get('ref'), nd.get('pin'))] = net.get('name')

b = pcbnew.LoadBoard(PCB)
by_path = collections.defaultdict(list)
for f in b.GetFootprints():
    by_path[f.GetPath().AsString()].append(f)

def load_fp(fpid):
    lib, name = fpid.split(':')
    f = pcbnew.FootprintLoad(PROJ.get(lib, STD + lib + '.pretty'), name)
    if f is None:
        raise SystemExit(f'footprint not found: {fpid}')
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f

nets = {}
def net(name):
    if name not in nets:
        ni = b.FindNet(name)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, name)
            b.Add(ni)
        nets[name] = ni
    return nets[name]

keep = set()
stage = 0
stats = collections.Counter()
for c in comps:
    old = [f for p in c['paths'] for f in by_path.get(p, [])]
    if old:
        f = old[0]
        have = f'{f.GetFPID().GetLibNickname()}:{f.GetFPID().GetLibItemName()}'
        if have != c['fp']:
            nf = load_fp(c['fp'])
            nf.SetPosition(f.GetPosition())
            nf.SetOrientation(f.GetOrientation())
            b.Add(nf)
            f = nf
            stats['swapped'] += 1
        else:
            stats['kept'] += 1
    else:
        f = load_fp(c['fp'])
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(250 + 12 * (stage % 8)), pcbnew.FromMM(30 + 12 * (stage // 8))))
        b.Add(f)
        stage += 1
        stats['new'] += 1
        print('  new', c['ref'], c['fp'])
    f.SetReference(c['ref'])
    f.SetValue(c['value'])
    f.SetPath(pcbnew.KIID_PATH(c['paths'][0]))
    for pad in f.Pads():
        nm = pin_net.get((c['ref'], pad.GetNumber()))
        pad.SetNet(net(nm) if nm else net(''))
    keep.add(f.m_Uuid.AsString())

for f in list(b.GetFootprints()):
    if f.m_Uuid.AsString() not in keep:
        print('  removed', f.GetReference())
        b.Remove(f)
        stats['removed'] += 1

# zones keep GND/+3V3: those nets already exist, so their codes do not change

b.Save(PCB)
print(dict(stats))
