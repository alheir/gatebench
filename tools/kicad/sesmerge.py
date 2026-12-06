# Partial reroute helper, so Freerouting only touches the nets you freed.
#   sesmerge.py lock             -> locks every track/via (remembers which were locked in lock.txt)
#   sesmerge.py merge FILE.ses   -> imports the SES in memory, copies only the tracks/vias of nets that
#                                   had no copper before (or of the nets in $ROUTE_ONLY, same file as
#                                   route.sh, skipping copper already there), then restores the lock state
# Run route.sh between the two steps. Always on the board at its real path (see pcb-workflow.md).
import os, sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
STATE = os.path.join(os.path.dirname(PCB), 'sesmerge-lock.txt')

def key(t):
    s, e = t.GetStart(), t.GetEnd()
    return f'{t.GetClass()} {t.GetNetname()} {s.x} {s.y} {e.x} {e.y}'

cmd = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
if cmd == 'lock':
    with open(STATE, 'w', encoding='utf-8') as fh:
        for t in b.GetTracks():
            if t.IsLocked():
                fh.write(key(t) + '\n')
            t.SetLocked(True)
    b.Save(PCB)
    print('locked', len(b.GetTracks()))
elif cmd == 'merge':
    had = {t.GetNetname() for t in b.GetTracks()}
    old = {key(t) for t in b.GetTracks()}
    only = set(open(os.environ['ROUTE_ONLY'], encoding='utf-8').read().split('\n')) - {''} \
        if os.environ.get('ROUTE_ONLY') else None
    imp = pcbnew.LoadBoard(PCB)
    assert pcbnew.ImportSpecctraSES(imp, sys.argv[2])
    new = [t for t in imp.GetTracks() if (t.GetNetname() in only if only else t.GetNetname() not in had)
           and key(t) not in old]
    added = 0
    for t in new:
        net = b.FindNet(t.GetNetname())
        if t.GetClass() == 'PCB_VIA':
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(t.GetPosition())
            v.SetWidth(pcbnew.F_Cu, t.GetWidth(pcbnew.F_Cu))
            v.SetDrill(t.GetDrill())
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetNet(net)
            b.Add(v)
        else:
            s = pcbnew.PCB_TRACK(b)
            s.SetStart(t.GetStart()); s.SetEnd(t.GetEnd())
            s.SetWidth(t.GetWidth()); s.SetLayer(t.GetLayer())
            s.SetNet(net)
            b.Add(s)
        added += 1
    keep = set(open(STATE, encoding='utf-8').read().split('\n'))
    for t in b.GetTracks():
        t.SetLocked(key(t) in keep)
    b.Save(PCB)
    os.remove(STATE)
    print('added', added, 'nets', len({t.GetNetname() for t in new}))
