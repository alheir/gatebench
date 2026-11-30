# Fit a 3D model made for another footprint (e.g. EasyEDA via easyeda2kicad) onto our footprint:
# find the rotation (0/90/180/270) + translation that maps the other footprint's pads onto ours
# (pads matched by position, not number), then write that as the model offset/rotation.
# usage: align3d.py  REF[@ANG]=other_lib.pretty:FOOTPRINT=model.step  [...]     (edits the board in place)
# @ANG forces the rotation when the pad pattern is symmetric (check the 3D view: connectors must face out)
# optional 4th field  =DX,DY,DZ  is where the model sits in the OTHER footprint (mm, y down, z up);
# for EasyEDA: DX,DY = (c_origin - head) * 0.254 from the SVGNODE attrs (easyeda2kicad 1.0.1 drops them);
# their z is not consistent between models, so set DZ by measuring with glbz.py (body bottom must sit at board top)
import math, sys
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
STD = 'C:/Program Files/KiCad/10.0/share/kicad/footprints/'
PROJ = {'PJ-320A_Library': 'D:/dev/itba/gatebench/hardware/libs/PJ-320A/PJ-320A_Library.pretty'}
mm = pcbnew.ToMM

def pads(f):
    return [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads() if p.GetDrillSize().x > 0]

def fit(src, dst, only=None):
    best = None
    for k in range(4):
        if only is not None and k * 90 != only:
            continue
        a = math.radians(90 * k)
        rot = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in src]
        for d in dst:                               # anchor the first rotated pad on each of ours
            tx, ty = d[0] - rot[0][0], d[1] - rot[0][1]
            moved = [(x + tx, y + ty) for x, y in rot]
            err = [min(math.dist(m, q) for q in dst) for m in moved]
            hits = sum(e < 0.35 for e in err)
            score = (hits, -sum(sorted(err)[:hits]))
            if best is None or score > best[0]:
                best = (score, k * 90, tx, ty)
    return best

b = pcbnew.LoadBoard(PCB)
for arg in sys.argv[1:]:
    ref, other, model, *rest = arg.split('=')
    dx, dy, dz = map(float, rest[0].split(',')) if rest else (0.0, 0.0, 0.0)
    ref, _, force = ref.partition('@')
    f = b.FindFootprintByReference(ref)
    lib, name = f.GetFPID().GetLibNickname().wx_str(), f.GetFPID().GetLibItemName().wx_str()
    ours = pcbnew.FootprintLoad(PROJ.get(lib, STD + lib + '.pretty'), name)
    olib, oname = other.rsplit(':', 1)
    theirs = pcbnew.FootprintLoad(olib, oname)
    (hits, err), ang, tx, ty = fit(pads(theirs), pads(ours), int(force) if force else None)
    print(f'{ref}: {hits}/{len(pads(theirs))} pads matched (ours {len(pads(ours))}), rot {ang}, '
          f'offset {tx:.3f},{ty:.3f}, err {-err:.3f}')
    ms = f.Models()
    while len(ms):
        ms.pop()
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = model
    a = math.radians(ang)
    ox = dx * math.cos(a) - dy * math.sin(a) + tx         # model origin carried through the same fit
    oy = dx * math.sin(a) + dy * math.cos(a) + ty
    m.m_Offset = pcbnew.VECTOR3D(ox, -oy, dz)             # 3D y points up
    m.m_Rotation = pcbnew.VECTOR3D(0, 0, -ang)             # board angles are clockwise on screen
    ms.append(m)
b.Save(PCB)
