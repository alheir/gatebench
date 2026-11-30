# Height check of 3D models: export one part to GLB with kicad-cli and report, per mesh, its z range and
# footprint area, so you can see whether the body sits on the board (body zmin == board top) or is sunk/floating.
# usage: glbz.py REF [REF ...]
import json, math, os, struct, subprocess, sys, tempfile

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
CLI = 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'

def matmul(a, b):
    return [sum(a[r + 4 * k] * b[k + 4 * c] for k in range(4)) if False else
            sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4)) for c in range(4) for r in range(4)]

def local(n):
    if 'matrix' in n:
        return n['matrix']
    t = n.get('translation', [0, 0, 0]); s = n.get('scale', [1, 1, 1]); x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 0,
         2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 0,
         2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y), 0, 0, 0, 0, 1]
    for c in range(3):
        for k in range(3):
            r[c * 4 + k] *= s[c]
    r[12:15] = t
    return r

def apply(m, p):
    return [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
            m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]]

def meshes(path):
    data = open(path, 'rb').read()
    jl = struct.unpack('<I', data[12:16])[0]
    g = json.loads(data[20:20 + jl])
    out = []
    def walk(i, M):
        n = g['nodes'][i]
        M = matmul(M, local(n))
        if 'mesh' in n:
            for prim in g['meshes'][n['mesh']]['primitives']:
                acc = g['accessors'][prim['attributes']['POSITION']]
                lo, hi = acc['min'], acc['max']
                pts = [apply(M, [x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
                xs, ys, zs = zip(*pts)
                # glTF is y-up: KiCad z ends up in y
                out.append((n.get('name', ''), min(ys), max(ys), (max(xs) - min(xs)) * (max(zs) - min(zs))))
        for c in n.get('children', []):
            walk(c, M)
    I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    for r in g['scenes'][g.get('scene', 0)]['nodes']:
        walk(r, I)
    return out

tmp = tempfile.mkdtemp()
board = os.path.join(tmp, 'b.glb')
subprocess.run([CLI, 'pcb', 'export', 'glb', '--board-only', '-f', '-o', board, PCB], capture_output=True)
bz = max(m[2] for m in meshes(board))
print(f'board top at {bz * 1000 if bz < 1 else bz:.3f}')
for ref in sys.argv[1:]:
    f = os.path.join(tmp, ref + '.glb')
    subprocess.run([CLI, 'pcb', 'export', 'glb', '--no-board-body', '--component-filter', ref, '-f', '-o', f, PCB], capture_output=True)
    ms = sorted(meshes(f), key=lambda m: -m[3])
    k = 1000 if bz < 1 else 1        # glTF in metres
    big = ms[0]
    print(f'{ref}: largest mesh z {big[1] * k:.2f}..{big[2] * k:.2f} (board top {bz * k:.2f})  '
          f'all z {min(m[1] for m in ms) * k:.2f}..{max(m[2] for m in ms) * k:.2f}  meshes {len(ms)}')
    flat = sorted({round(m[1] * k, 2) for m in ms[:12] if abs(m[1] - m[2]) * k < 0.01})
    print('   big flat faces at z', flat)
