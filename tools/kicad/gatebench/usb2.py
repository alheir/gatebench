# USB D+/D- by hand, v2 (real J2 geometry). Run on a board whose DP/DM/SDA/SCL tracks and U8 fanout were stripped.
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
X0, Y0 = 72.5, 21.2
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)

def P(x, y):
    return pcbnew.VECTOR2I(MM(X0 + x), MM(Y0 + y))

def seg(n, layer, pts, w=0.25):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(MM(w)); t.SetLayer(layer)
        t.SetNet(b.FindNet(n)); t.SetLocked(True); b.Add(t)

def via(n, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y)); v.SetWidth(MM(0.45)); v.SetDrill(MM(0.3)); v.SetNet(b.FindNet(n)); v.SetLocked(True)
    b.Add(v)

def put(ref, x, y, rot=None):
    f = b.FindFootprintByReference(ref)
    if rot is not None:
        f.SetOrientationDegrees(rot)
    c = f.GetBoundingBox(False).GetCenter()
    p = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(p.x + MM(X0 + x) - c.x, p.y + MM(Y0 + y) - c.y))

for t in b.GetTracks():
    t.SetLocked(True)

# ESD under the connector, rotated so DM (pin 6) sits under J2 pin 2 and DP (pin 4) 1.9 mm to its right
put('U8', 108.57, 20.3, 90)
f = b.FindFootprintByReference('U8')
pin = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x) - X0, pcbnew.ToMM(p.GetPosition().y) - Y0) for p in f.Pads()}
print('U8 pins', {k: (round(v[0], 2), round(v[1], 2)) for k, v in pin.items()})
dm6, dp4 = pin['6'], pin['4']

# J2: GND 4 (105.12,13.76) | DP 3 (107.62,13.76) / VBUS 1 (105.12,15.76) | DM 2 (107.62,15.76)
# F.Cu stubs J2 -> ESD
seg('DM', pcbnew.F_Cu, [(107.62, 15.76), (dm6[0], 16.9), (dm6[0], dm6[1])])
seg('DP', pcbnew.F_Cu, [(107.62, 13.76), (108.9, 13.76), (dp4[0], 14.4), (dp4[0], dp4[1])])
# B.Cu pair J2 -> U3: DP through the 3-4 channel, DM straight down; 0.6 mm pitch under the connector pins
seg('DP', pcbnew.B_Cu, [(107.62, 13.76), (106.42, 14.76), (106.42, 17.1)], 0.2)  # 0.2 mm through the J2 pin channel
seg('DP', pcbnew.B_Cu, [(106.42, 17.1), (84.6, 17.1), (83.8, 16.3), (83.8, 14.4)])
seg('DM', pcbnew.B_Cu, [(107.62, 15.76), (107.62, 17.7), (83.2, 17.7), (82.6, 17.1), (82.6, 15.67)])
via('DP', 83.8, 14.4)
via('DM', 82.6, 15.67)
seg('DP', pcbnew.F_Cu, [(83.8, 14.4), (80.37, 14.4)])
seg('DM', pcbnew.F_Cu, [(82.6, 15.67), (80.37, 15.67)])
# test points left of U3, stubs from pins 1/2 down the left side
put('TP15', 77.5, 21.5)
put('TP14', 80.5, 21.5)
seg('DP', pcbnew.F_Cu, [(80.37, 14.4), (77.6, 14.4), (77.6, 21.5), (77.5, 21.5)])
seg('DM', pcbnew.F_Cu, [(80.37, 15.67), (78.6, 15.67), (78.6, 20.6), (80.5, 21.5)])
# plane hookups done by hand where the automatic fanout collides
seg('GND', pcbnew.F_Cu, [(80.37, 16.94), (81.9, 16.94), (81.9, 18.9)], 0.3)
via('GND', 81.9, 18.9)
u = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x) - X0, pcbnew.ToMM(p.GetPosition().y) - Y0) for p in f.Pads()}
seg('GND', pcbnew.F_Cu, [u['2'], (u['2'][0], u['2'][1] + 1.5)], 0.3)
via('GND', u['2'][0], u['2'][1] + 1.5)
seg('+3V3', pcbnew.F_Cu, [u['5'], (u['5'][0], u['5'][1] - 1.3)], 0.3)
via('+3V3', u['5'][0], u['5'][1] - 1.3)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print('usb v2 placed')
