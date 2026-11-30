# GateBench: WS2812 chain 10 -> 8 (drop D17/D18, link D15.DOUT -> D16.DIN, move TP43 onto the link)
import re, sys
sys.path.insert(0, 'C:/Users/Ale/.kicad-mcp/jlc')
from schedit import *

p = 'D:/dev/itba/gatebench/hardware/ws2812b.kicad_sch'
t = open(p, encoding='utf-8').read()
dead = {'D17', 'D18', 'C35', 'C36', '#PWR0209', '#PWR0210', '#PWR0211', '#PWR0212', '#PWR0213', '#PWR0214'}
t, n = remove(t, 'symbol', lambda b: ref_of(b) in dead)
print('symbols removed', n)
W = {((212.09, 55.88), (218.44, 55.88)), ((233.68, 55.88), (243.84, 55.88)), ((243.84, 55.88), (243.84, 85.09)),
     ((243.84, 85.09), (243.84, 116.84)), ((233.68, 116.84), (243.84, 116.84)), ((218.44, 116.84), (212.09, 116.84)),
     ((204.47, 30.48), (226.06, 30.48)), ((226.06, 30.48), (226.06, 48.26)), ((204.47, 101.6), (226.06, 101.6)),
     ((226.06, 101.6), (226.06, 109.22))}


def isdead(b):
    m = re.search(r'\(xy ([\d.]+) ([\d.]+)\)\s*\(xy ([\d.]+) ([\d.]+)\)', b)
    if not m:
        return False
    a = (float(m.group(1)), float(m.group(2)))
    c = (float(m.group(3)), float(m.group(4)))
    return (a, c) in W or (c, a) in W


t, n = remove(t, 'wire', isdead)
print('wires removed', n)
t, n = remove(t, 'junction', lambda b: '(at 243.84 85.09)' in b)
print('junctions removed', n)
s, e = find_symbol(t, 'TP43')
blk = t[s:e]
dx = 212.09 - 243.84
nb = re.sub(r'\(at ([\d.]+) ([\d.]+)( \d+)?\)',
            lambda m: f'(at {round(float(m.group(1)) + dx, 3)} {m.group(2)}{m.group(3) or ""})' if float(m.group(1)) > 240 else m.group(0), blk)
t = t[:s] + nb + t[e:]
t = insert_tail(t, wire(212.09, 55.88, 212.09, 116.84) + junction(212.09, 85.09))
open(p, 'w', encoding='utf-8').write(t)
print('ok')
