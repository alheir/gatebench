# Rail topology along the copper:
#  1) for each load pin on a rail: path length to the rail source and to a given cap, and whether the
#     cap sits on the way (source -> cap -> load) or hangs off a side branch;
#  2) "wide stubs": branches of power-class tracks whose only purpose is to reach a test point.
# usage: railpath.py NET SOURCE_REF CAP_REF LOAD_REF_PREFIX     (RAILPATH_NARROW=0.3 also narrows the TP stubs)
import collections, heapq, math, os, re, sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
mm = pcbnew.ToMM
NARROW = float(os.environ.get('RAILPATH_NARROW', 0))
b = pcbnew.LoadBoard(PCB)
net, src_ref, cap_ref, load_pre = sys.argv[1:5]

def key(v):
    return (round(mm(v.x), 2), round(mm(v.y), 2))

def graph(netname):
    G = collections.defaultdict(list)
    segs = []
    for t in b.GetTracks():
        if t.GetNetname() != netname or t.GetClass() != 'PCB_TRACK':
            continue
        a, c = key(t.GetStart()), key(t.GetEnd())
        G[a].append((c, mm(t.GetLength()), t)); G[c].append((a, mm(t.GetLength()), t))
        segs.append(t)
    pads = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() != netname:
                continue
            pk = ('PAD', f.GetReference(), p.GetNumber(), key(p.GetPosition()))
            for n in [n for n in G if n[0] != "PAD"]:
                if p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(n[0]), pcbnew.FromMM(n[1]))):
                    G[pk].append((n, 0.0, None)); G[n].append((pk, 0.0, None))
            pads[pk] = f
    return G, pads, segs

def dijkstra(G, start):
    d = {start: 0.0}; prev = {}
    h = [(0.0, start)]
    while h:
        du, u = heapq.heappop(h)
        if du > d[u]:
            continue
        for v, w, _ in G[u]:
            if du + w < d.get(v, 1e9):
                d[v] = du + w; prev[v] = u; heapq.heappush(h, (d[v], v))
    return d, prev

G, pads, segs = graph(net)
srcs = [k for k in pads if k[1] == src_ref]
caps = [k for k in pads if k[1] == cap_ref]
ds, prev = dijkstra(G, srcs[0])
dc, _ = dijkstra(G, caps[0])
print(f'{net}: source {src_ref}, cap {cap_ref}')
for k in sorted(pads, key=lambda k: ds.get(k, 1e9)):
    if not k[1].startswith(load_pre):
        continue
    path, u = set(), k
    while u in prev:
        path.add(u); u = prev[u]
    on_way = caps[0] in path or any(G[c] and any(v in path for v, _, _ in G[c]) for c in caps)
    print(f'  {k[1]:5} pin {k[2]}: to source {ds.get(k, float("nan")):6.1f} mm, to {cap_ref} {dc.get(k, float("nan")):6.1f} mm'
          f'{"  (cap on the way)" if on_way else ""}')

# ---- wide stubs that only feed test points, for every net routed wider than signal width
print('\nwide stubs ending at test points (only TP at the end, no other pad on the branch):')
nets = sorted({t.GetNetname() for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and mm(t.GetWidth()) > 0.3})
for n in nets:
    G, pads, _ = graph(n)
    for k in pads:
        if not k[1].startswith('TP'):
            continue
        L, w, u, seen, used = 0.0, set(), k, {k}, []
        while True:
            nxt = [(v, l, t) for v, l, t in G[u] if v not in seen]
            if len(nxt) != 1:
                break
            v, l, t = nxt[0]
            if isinstance(v, tuple) and v and v[0] == 'PAD':
                break
            if t is not None:
                L += l; w.add(round(mm(t.GetWidth()), 2)); used.append(t)
            seen.add(v); u = v
            if len(G[u]) > 2:        # junction: the stub ends here
                break
        if used and max(w) > 0.3:
            print(f'  {n:28} {k[1]:5} {L:5.1f} mm at {sorted(w)} mm')
            if NARROW:
                for t in used:
                    t.SetWidth(pcbnew.FromMM(NARROW))
if NARROW:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    print(f'stubs set to {NARROW} mm')
