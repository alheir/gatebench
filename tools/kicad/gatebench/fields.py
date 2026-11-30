# GateBench: unify values, LED 0805 + resistor retune, and real JLCPCB part numbers.
# Edits only symbol properties (Value / Footprint / JLCPCB) in every sheet, keyed by Reference.
import csv, glob, json, re, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, 'C:/Users/Ale/.kicad-mcp/jlc')
from schedit import blocks, ref_of, set_prop, add_prop

HW = 'D:/dev/itba/gatebench/hardware/'
NET = sys.argv[1]
csv.field_size_limit(10**8)
basic = list(csv.DictReader(open('C:/Users/Ale/.kicad-mcp/jlc/basic.csv', encoding='utf-8')))
SI = {'': 1, 'k': 1e3, 'M': 1e6}


def rval(v):
    m = re.match(r'^(\d+)(?:([kM])(\d*))?$', v)
    if not m:
        return None
    return float(f"{m.group(1)}.{m.group(3) or 0}") * SI[m.group(2) or '']


def num(s):
    m = re.match(r'^\s*(\d+(?:\.\d+)?)\s*([kM]?)', (s or '').replace('Ω', ''))
    return round(float(m.group(1)) * SI[m.group(2)], 3) if m else None


R0603 = {}
for r in basic:
    if r['package'] == '0603' and r['subcategory'].startswith('Chip Resistor') and r['library_type'] == 'base':
        try:
            v = num(json.loads(r['attributes']).get('Resistance'))
        except Exception:
            continue
        if v is not None and (v not in R0603 or int(r['stock']) > int(R0603[v]['stock'])):
            R0603[v] = r

root = ET.parse(NET).getroot()
comp = {c.get('ref'): (c.findtext('value'), c.findtext('footprint')) for c in root.find('components')}

GREEN = {f'R{n}' for n in range(60, 68)}
YELLOW = {f'R{n}' for n in range(68, 76)}
SEG = {f'R{n}' for n in range(48, 56)}
plan = {}
for ref, (val, fp) in comp.items():
    new = {}
    if ref in GREEN: val = '2k2'
    elif ref in YELLOW or ref in ('R24', 'R25'): val = '1k'
    elif ref in SEG: val = '100'
    if ref.startswith('R') and fp and fp.endswith('R_0603_1608Metric'):
        v = re.sub(r'(-?1%)$', '', val)        # 10k1% -> 10k, 510-1% -> 510 (JLC basic 0603 are 1%)
        new['Value'] = v
        rv = rval(v)
        if rv in R0603:
            new['JLCPCB'] = 'C' + R0603[rv]['lcsc']
        else:
            print('no basic resistor for', ref, v)
    elif ref.startswith('C') and fp and fp.endswith('C_0603_1608Metric'):
        caps = {'0.1u': 'C14663', '10u': 'C19702', '1u': 'C15849', '10n': 'C57112', '22n': 'C21122', '33n': 'C21117', '47p': 'C1671'}
        if val in caps:
            new['JLCPCB'] = caps[val]
        elif val == '0805':
            new['Value'] = 'DNP'
            new['JLCPCB'] = ''
    elif val in ('GREEN', 'YELLOW', 'RED'):
        new['Footprint'] = 'LED_SMD:LED_0805_2012Metric'
        new['JLCPCB'] = {'GREEN': 'C2297', 'YELLOW': 'C2296', 'RED': 'C84256'}[val]
    else:
        other = {'74HC595': 'C5947', '74HC165': 'C5613', 'MMBT3906': 'C7420354', 'SRV05-4': 'C85364',
                 'WS2812B': 'C2843785', 'AP2112K-3.3': 'C51118'}
        if val in other:
            new['JLCPCB'] = other[val]
        if val == '24LC02':
            new['Value'] = 'M24C02'
            new['JLCPCB'] = 'C7562'
    if new:
        plan[ref] = new

changed = 0
for p in glob.glob(HW + '*.kicad_sch'):
    t = open(p, encoding='utf-8').read()
    out = []
    last = 0
    for s, e in blocks(t, 'symbol'):
        b = t[s:e]
        ref = ref_of(b)
        if ref in plan:
            nb = b
            for k, v in plan[ref].items():
                if k == 'JLCPCB':
                    nb = add_prop(nb, 'JLCPCB', v, '0 0 0')
                else:
                    nb = set_prop(nb, k, v)
            if ref == 'C20' and '(dnp yes)' not in nb:
                nb = nb.replace('(dnp no)', '(dnp yes)', 1)
            if nb != b:
                changed += 1
            out.append(t[last:s]); out.append(nb); last = e
    out.append(t[last:])
    nt = ''.join(out)
    if nt != t:
        open(p, 'w', encoding='utf-8').write(nt)
print('symbols changed', changed, 'of planned', len(plan))
