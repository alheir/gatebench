# GateBench: renumber references sequentially (no gaps), sheet by sheet, top-left to bottom-right.
# Keeps meaningful refs: LED1..16, SW1..16 (bit-mapped), 595_*, 165_*, BTN_*, KEYBOARD*, power/flag symbols.
# usage: python reannotate.py [--apply]   (dry run prints the map)
import re, sys, json
sys.path.insert(0, 'C:/Users/Ale/.kicad-mcp/jlc')
from schedit import blocks, ref_of

HW = 'D:/dev/itba/gatebench/hardware/'
ORDER = ['gatebench.kicad_sch', 'powernusb.kicad_sch', 'expansion.kicad_sch', 'inputchain.kicad_sch',
         'outputchain.kicad_sch', 'adc.kicad_sch', 'dac.kicad_sch', 'vga.kicad_sch', 'ws2812b.kicad_sch']
KEEP = re.compile(r'^(#|LED([1-9]|1[0-6])$|SW([1-9]|1[0-6])$|595_|165_|BTN_|KEYBOARD)')

texts = {f: open(HW + f, encoding='utf-8', newline='').read() for f in ORDER}
seen = []          # (prefix, oldref) in order of first appearance
fixed = set()
for f in ORDER:
    items = []
    for s, e in blocks(texts[f], 'symbol'):
        b = texts[f][s:e]
        if '(lib_id' not in b[:200]:
            continue
        r = ref_of(b)
        m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)', b)
        x, y = float(m.group(1)), float(m.group(2))
        if KEEP.match(r):
            fixed.add(r)
            continue
        items.append((round(y / 12.7), x, r))   # 12.7 mm bands, then left to right
    for _, _, r in sorted(items):
        if r not in [o for _, o in seen]:
            seen.append((re.match(r'^[A-Za-z_]+', r).group(0), r))

count = {}
mapping = {}
for pre, old in seen:
    n = count.get(pre, 0) + 1
    while f'{pre}{n}' in fixed:       # never collide with a kept ref (e.g. SW17 after SW1..16)
        n += 1
    count[pre] = n
    mapping[old] = f'{pre}{n}'

changed = {o: n for o, n in mapping.items() if o != n}
print(json.dumps({p: c for p, c in count.items()}), f'{len(changed)} refs change')
if '--apply' not in sys.argv:
    for o, n in list(changed.items())[:40]:
        print(f'  {o} -> {n}')
    sys.exit()

for f in ORDER:
    t = texts[f]
    out = []
    last = 0
    for s, e in blocks(t, 'symbol'):
        b = t[s:e]
        r = ref_of(b)
        if r in changed:
            nr = changed[r]
            b = b.replace(f'(property "Reference" "{r}"', f'(property "Reference" "{nr}"', 1)
            b = b.replace(f'(reference "{r}")', f'(reference "{nr}")')
            out += [t[last:s], b]
            last = e
    out.append(t[last:])
    nt = ''.join(out)
    if nt != t:
        open(HW + f, 'w', encoding='utf-8', newline='').write(nt)
json.dump(mapping, open('C:/Users/Ale/.kicad-mcp/gatebench-backups/reannotate_map.json', 'w'), indent=1)
print('applied; map saved to gatebench-backups/reannotate_map.json')
