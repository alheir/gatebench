# stripnets.py NET [NET ...] [--at X,Y ...]: remove segments/vias of the given nets (text edit, pcbnew-safe).
# --at removes any segment/via of any net that starts or ends at board-relative X,Y (for stale fanout stubs).
import re, sys

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
nets, pts, mode = set(), [], 'net'
for a in sys.argv[1:]:
    if a == '--at':
        mode = 'at'
    elif mode == 'at':
        x, y = map(float, a.split(','))
        pts.append((X0 + x, Y0 + y))
    else:
        nets.add(a)
t = open(PCB, encoding='utf-8').read()
out, pos, n = [], 0, 0
pat = re.compile(r'\n\t\((segment|via)\b')
def near(blk):
    for m in re.finditer(r'\((?:start|end|at) ([\d.\-]+) ([\d.\-]+)\)', blk):
        x, y = float(m.group(1)), float(m.group(2))
        if any(abs(x - px) < 0.05 and abs(y - py) < 0.05 for px, py in pts):
            return True
    return False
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
    nm = re.search(r'\(net "([^"]*)"\)', blk)
    if (nm and nm.group(1) in nets) or (pts and near(blk)):
        out.append(t[pos:s - 1])
        n += 1
    else:
        out.append(t[pos:j + 1])
    pos = j + 1
open(PCB, 'w', encoding='utf-8').write(''.join(out))
print('removed', n)
