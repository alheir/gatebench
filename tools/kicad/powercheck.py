# Power topology check for rails routed as tracks: path length (along copper) from each power pin
# to its nearest capacitor pad and to the rail source.
import heapq, math, collections, sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
RAILS = {'VBUS': 'J2', '+5V': 'FB1', '/Power & USB/+5V_ANA': 'FB2', 'Net-(595_5-VCC)': 'R72', '+5V_UP': 'JP3'}
mm = pcbnew.ToMM
b = pcbnew.LoadBoard(PCB)

def key(v):
    return (round(mm(v.x), 2), round(mm(v.y), 2))

for net, src in RAILS.items():
    G = collections.defaultdict(list)
    widths = collections.Counter()
    for t in b.GetTracks():
        if t.GetNetname() != net or t.GetClass() != 'PCB_TRACK':
            continue
        a, c = key(t.GetStart()), key(t.GetEnd())
        L = mm(t.GetLength())
        G[a].append((c, L))
        G[c].append((a, L))
        widths[round(mm(t.GetWidth()), 2)] += 1
    nodes = list(G)
    # pads become graph nodes, linked to any track node lying inside the pad
    pads = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != net:
                continue
            k = ('pad', f.GetReference(), p.GetNumber())
            pads.append((k, f.GetReference(), p))
            for n in nodes:
                if p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(n[0]), pcbnew.FromMM(n[1]))):
                    G[k].append((n, 0))
                    G[n].append((k, 0))
    # vias join layers at the same point: same key already
    def dij(start):
        d = {start: 0}
        h = [(0, start)]
        while h:
            dd, u = heapq.heappop(h)
            if dd > d.get(u, 1e9):
                continue
            for v, w in G[u]:
                nd = dd + w
                if nd < d.get(v, 1e9):
                    d[v] = nd
                    heapq.heappush(h, (nd, v))
        return d
    srcpads = [k for k, r, p in pads if r == src]
    dsrc = dij(srcpads[0]) if srcpads else {}
    caps = [k for k, r, p in pads if r.startswith('C')]
    print(f'== {net}  (source {src})  track widths {dict(widths)}  pads {len(pads)}')
    for k, r, p in pads:
        if r.startswith('C') or r == src:
            continue
        d = dij(k)
        near = min(((d.get(c, 1e9), c[1]) for c in caps), default=(1e9, '-'))
        print(f'   {r}.{p.GetNumber():<3} to source {dsrc.get(k, float("inf")):6.1f} mm   nearest cap {near[1]:>4} at {near[0]:6.1f} mm')
