# Cross GateBench BOM (KiCad xml netlist) against JLCPCB basic/preferred CSV.
# usage: python bomcross.py net.xml basic.csv
import csv, re, sys, json, collections
import xml.etree.ElementTree as ET

net, csvp = sys.argv[1], sys.argv[2]
csv.field_size_limit(10**8)
rows = list(csv.DictReader(open(csvp, encoding='utf-8')))

def pkg_of(fp):
    m = re.search(r'_(0402|0603|0805|1206|1210)_', fp or '')
    if m: return m.group(1)
    for k in ('SOT-23-6', 'SOT-23-5', 'SOT-23', 'SOT-363', 'SOD-123F', 'SOD-123W', 'SOD-323F', 'SOD-123', 'SMF', 'SOIC-16', 'SOIC-14', 'SOIC-8', 'SC-70'):
        if k in (fp or ''): return k
    return None

SI = {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'µ': 1e-6, 'm': 1e-3, '': 1, 'k': 1e3, 'K': 1e3, 'M': 1e6, 'R': 1}
def parse_val(v, unit):
    v = v.replace('Ω', '').replace('ohm', '').strip()
    m = re.match(r'^(\d+(?:[.,]\d+)?)\s*([pnuµmkKMR]?)(\d*)', v)
    if not m: return None
    num = float(m.group(1).replace(',', '.'))
    if m.group(3):  # 4k7 style
        num = float(f"{m.group(1)}.{m.group(3)}")
    return num * SI[m.group(2)]

def attr_val(r, key):
    try: a = json.loads(r['attributes'] or '{}')
    except Exception: return None
    return a.get(key)

def num_from(s):
    if not s: return None
    m = re.match(r'^\s*(\d+(?:\.\d+)?)\s*([pnuµmkKM]?)', s.replace('Ω', ''))
    return float(m.group(1)) * SI[m.group(2)] if m else None

idx = collections.defaultdict(list)
for r in rows:
    idx[r['package']].append(r)

root = ET.parse(net).getroot()
groups = collections.defaultdict(list)
for c in root.find('components'):
    ref = c.get('ref')
    if ref.startswith(('#', 'TP', 'H', 'JP')): continue
    groups[(c.findtext('value'), c.findtext('footprint'))].append(ref)

def best(cands):
    return sorted(cands, key=lambda r: (r['library_type'] != 'base', -int(r['stock'] or 0)))[:1]

out = []
for (val, fp), refs in sorted(groups.items(), key=lambda g: (-len(g[1]), g[0][0])):
    pkg = pkg_of(fp); match = []
    kind = refs[0].rstrip('0123456789_')
    if kind == 'R' and pkg:
        v = parse_val(val, 'Ω')
        cands = [r for r in idx[pkg] if r['subcategory'].startswith('Chip Resistor') and num_from(attr_val(r, 'Resistance')) == v]
        match = best(cands)
    elif kind == 'C' and pkg:
        v = parse_val(val, 'F')
        cands = [r for r in idx[pkg] if 'Capacitor' in r['subcategory'] and num_from(attr_val(r, 'Capacitance')) == v]
        match = best(cands)
    else:
        key = re.sub(r'[-_ ].*$', '', val)[:9]
        cands = [r for r in rows if key and key.lower() in (r['mfr'] or '').lower()]
        match = best(cands)
    m = match[0] if match else None
    out.append((len(refs), val, fp.split(':')[-1] if fp else '', ','.join(sorted(refs)[:6]) + ('…' if len(refs) > 6 else ''),
                (('BASIC' if m['library_type'] == 'base' else 'PREF') + f" C{m['lcsc']} {m['mfr']} ({m['package']})") if m else '— no está en basic/preferred'))
w = csv.writer(sys.stdout)
w.writerow(['qty', 'value', 'footprint', 'refs', 'jlc'])
for o in out: w.writerow(o)
