# strip all tracks/vias except the hand-made ones: USB pair (DP/DM), U3/U8 plane hookups, D9 GND neck
import re
p = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
t = open(p, encoding='utf-8').read()
X0, Y0 = 72.5, 21.2
KEEP = [(80.37, 16.94), (81.9, 16.94), (81.9, 18.9), (108.66, 21.44), (108.66, 22.94), (108.66, 19.16), (108.66, 17.86),
        (149.97, 82.87), (149.97, 82.083), (151.95, 82.083), (152.35, 81.2), (152.84, 80.62)]
KEEP = [(X0 + x, Y0 + y) for x, y in KEEP]
def keep(blk):
    nm = re.search(r'\(net "([^"]*)"\)', blk)
    if nm and nm.group(1) in ('DP', 'DM'):
        return True
    if nm and nm.group(1) in ('GND', '+3V3'):
        for m in re.finditer(r'\((?:start|end|at) ([\d.\-]+) ([\d.\-]+)\)', blk):
            if any(abs(float(m.group(1)) - a) < .05 and abs(float(m.group(2)) - b) < .05 for a, b in KEEP):
                return True
    return False
out, pos, rm, kp = [], 0, 0, 0
pat = re.compile(r'\n\t\((segment|via|arc)\b')
while True:
    m = pat.search(t, pos)
    if not m:
        out.append(t[pos:])
        break
    s = m.start() + 1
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
    blk = t[s:j + 1]
    if keep(blk):
        out.append(t[pos:j + 1]); kp += 1
    else:
        out.append(t[pos:s - 1]); rm += 1
    pos = j + 1
open(p, 'w', encoding='utf-8').write(''.join(out))
print('removed', rm, 'kept', kp)
