# Replace groups of 4 Device:R by units A..D of Device:R_Pack04_Split (same pin geometry, renumbered pins).
import re, sys
sys.path.insert(0, 'C:/Users/Ale/.kicad-mcp/jlc')
from schedit import find_symbol, set_prop, add_prop

HW = 'D:/dev/itba/gatebench/hardware/'
LIB = 'C:/Program Files/KiCad/10.0/share/kicad/symbols/Device.kicad_sym'
FP = 'Resistor_SMD:R_Array_Convex_4x0603'
GROUPS = {   # sheet -> [(new ref, value, jlc, [R refs in unit order A..D])]
    'outputchain.kicad_sch': [('RN1', '4k7', 'C1980', ['R50', 'R51', 'R52', 'R53']),
                              ('RN2', '4k7', 'C1980', ['R54', 'R55', 'R56', 'R57']),
                              ('RN3', '1k', 'C20197', ['R67', 'R68', 'R69', 'R70']),
                              ('RN4', '1k', 'C20197', ['R71', 'R72', 'R76', 'R77'])],
    'inputchain.kicad_sch': [('RN5', '10k', 'C29718', ['R40', 'R41', 'R42', 'R43'])],
}
PINS = {1: ('8', '1'), 2: ('7', '2'), 3: ('6', '3'), 4: ('5', '4')}   # unit: (R pin1 -> top, R pin2 -> bottom)

lib = open(LIB, encoding='utf-8').read()
i = lib.find('\t(symbol "R_Pack04_Split"')
d = 0
j = i + 1
while True:
    c = lib[j]
    if c == '(':
        d += 1
    elif c == ')':
        d -= 1
        if d == 0:
            break
    j += 1
libdef = lib[i + 1:j + 1].replace('(symbol "R_Pack04_Split"', '(symbol "Device:R_Pack04_Split"', 1)

for sheet, groups in GROUPS.items():
    p = HW + sheet
    t = open(p, encoding='utf-8', newline='').read()
    if '(symbol "Device:R_Pack04_Split"' not in t:
        k = t.find('(lib_symbols') + len('(lib_symbols')
        t = t[:k] + '\n\t\t' + libdef.replace('\n', '\n\t') + t[k:]
    for rn, val, jlc, refs in groups:
        for unit, ref in enumerate(refs, 1):
            s, e = find_symbol(t, ref)
            b = t[s:e]
            b = b.replace('(lib_id "Device:R")', '(lib_id "Device:R_Pack04_Split")', 1)
            b = re.sub(r'\(unit 1\)', f'(unit {unit})', b)
            b = b.replace(f'(property "Reference" "{ref}"', f'(property "Reference" "{rn}"', 1)
            b = b.replace(f'(reference "{ref}")', f'(reference "{rn}")')
            top, bot = PINS[unit]
            b = re.sub(r'\(pin "1"', f'(pin "@{top}"', b)
            b = re.sub(r'\(pin "2"', f'(pin "@{bot}"', b)
            b = b.replace('(pin "@', '(pin "')
            b = set_prop(b, 'Value', val)
            b = set_prop(b, 'Footprint', FP)
            b = add_prop(b, 'JLCPCB', jlc, '0 0 0')
            t = t[:s] + b + t[e:]
    open(p, 'w', encoding='utf-8', newline='').write(t)
    print('done', sheet)
