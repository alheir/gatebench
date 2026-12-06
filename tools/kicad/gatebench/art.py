# Bottom silk art: D flip-flop timing diagram (CLK, D, Q; the D pulse between two edges is ignored),
# a Boole cheat sheet and the Verilog of the same flip-flop. Everything goes in group "art" (rerun = replace).
# Bottom side is viewed mirrored: viewer x u maps to board x XC - u.
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
MM = pcbnew.FromMM
XC, YC = 153.2, 63.4               # free area found by scanning pads/silk (tented vias ignored)
P, S, D, LW = 4.75, 0.3, 0.5, 0.2  # clock period, edge slant, clk->Q delay, line width
T0, TW = -16.0, 38.0               # trace start (viewer u) and length

b = pcbnew.LoadBoard(PCB)
for g in list(b.Groups()):
    if g.GetName() == 'art':
        for it in list(g.GetItems()):
            b.Remove(it)
        b.Remove(g)
grp = pcbnew.PCB_GROUP(b); grp.SetName('art'); b.Add(grp)

def seg(u1, y1, u2, y2, w=LW):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.B_SilkS); s.SetWidth(MM(w))
    s.SetStart(pcbnew.VECTOR2I(MM(XC - u1), MM(y1))); s.SetEnd(pcbnew.VECTOR2I(MM(XC - u2), MM(y2)))
    b.Add(s); grp.AddItem(s)

def text(t, u, y, h=1.0):
    x = pcbnew.PCB_TEXT(b); x.SetText(t); x.SetLayer(pcbnew.B_SilkS); x.SetMirrored(True)
    x.SetTextSize(pcbnew.VECTOR2I(MM(h), MM(h))); x.SetTextThickness(MM(0.15))
    x.SetPosition(pcbnew.VECTOR2I(MM(XC - u), MM(y))); b.Add(x); grp.AddItem(x)

def wave(edges, start, yc, h=2.4):
    """edges: sorted toggle times (mm from trace start); start: initial level 0/1."""
    lvl, t = start, 0.0
    y = lambda l: yc - h / 2 if l else yc + h / 2
    for e in edges + [TW]:
        if e > t:
            seg(T0 + t, y(lvl), T0 + min(e, TW), y(lvl))
        if e < TW:
            seg(T0 + e, y(lvl), T0 + e + S, y(1 - lvl)); lvl, t = 1 - lvl, e + S

rise = [P / 2 + k * P for k in range(8)]
clk = sorted(rise + [r + P / 2 for r in rise if r + P / 2 < TW])
d_edges = [4.0, 12.8, 15.2, 24.5, 32.5]            # 12.8..15.2 is a pulse with no rising edge inside
def level(edges, t): return sum(e <= t for e in edges) % 2
q, prev = [], 0
for r in rise:
    v = level(d_edges, r)
    if v != prev:
        q.append(r + D); prev = v

rows = {'CLK': YC - 4.6, 'D': YC, 'Q': YC + 4.6}
wave(clk, 0, rows['CLK']); wave(d_edges, 0, rows['D']); wave(q, 0, rows['Q'])
for name, yc in rows.items():
    text(name, T0 - 2.6, yc)
for r in rise:                                      # arrow on each rising edge + dashed sampling guide
    um = T0 + r + S / 2
    seg(um - 0.4, rows['CLK'] + 0.45, um, rows['CLK']); seg(um, rows['CLK'], um + 0.4, rows['CLK'] + 0.45)
    y = rows['CLK'] + 1.6
    while y < rows['Q'] + 1.2:
        seg(um, y, um, min(y + 0.4, rows['Q'] + 1.2), 0.15); y += 1.0

assert q == [rise[1] + D, rise[5] + D, rise[7] + D], q   # Q follows D only at rising edges

# --- text blocks in the style of the existing ones (POWER, chain maps): mirrored, left/top justified,
# 1.3 mm header with a 0.15 underline, 1.0 mm body. x is the board x where the text starts (as read).
def block(x, y, header, width, cols, h=1.0, ls=1.0):
    def put(t, xx, yy, hh, th, sp=1.0):
        o = pcbnew.PCB_TEXT(b); o.SetText(t); o.SetLayer(pcbnew.B_SilkS); o.SetMirrored(True)
        o.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); o.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)
        o.SetTextSize(pcbnew.VECTOR2I(MM(hh), MM(hh))); o.SetTextThickness(MM(th))
        o.SetLineSpacing(sp); o.SetPosition(pcbnew.VECTOR2I(MM(xx), MM(yy))); b.Add(o); grp.AddItem(o)
    if header:
        put(header, x, y, 1.3, 0.25)
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.B_SilkS); s.SetWidth(MM(0.15))
        s.SetStart(pcbnew.VECTOR2I(MM(x), MM(y + 1.65))); s.SetEnd(pcbnew.VECTOR2I(MM(x - width), MM(y + 1.65)))
        b.Add(s); grp.AddItem(s)
        y += 2.7
    for dx, lines in cols:
        put('\n'.join(lines), x - dx, y, h, 0.15, ls)

# Boolean algebra cheat sheet between POWER and the board number box (free area x 159.5-200.5, y 113.2-137.7)
rows = [('identity', 'A+0 = A', 'A·1 = A'),
        ('null', 'A+1 = 1', 'A·0 = 0'),
        ('idempot.', 'A+A = A', 'A·A = A'),
        ('complem.', 'A+~{A} = 1', 'A·~{A} = 0'),
        ('absorption', 'A+AB = A', 'A(A+B) = A'),
        ('', 'A+~{A}B = A+B', 'A(~{A}+B) = AB'),
        ('distrib.', 'A+BC = (A+B)(A+C)', 'A(B+C) = AB+AC'),
        ('De Morgan', '~{A+B} = ~{A}·~{B}', '~{A·B} = ~{A}+~{B}'),
        ('consensus', 'AB+~{A}C+BC = AB+~{A}C', '')]
block(200.0, 113.4, 'BOOLEAN ALGEBRA', 36.0,
      [(0, [r[0] for r in rows] + ['dual:']),
       (9.5, [r[1] for r in rows] + ['swap + and ·, 0 and 1']),
       (26.5, [r[2] for r in rows])], ls=1.3)   # 1.3: room for the overbars

# Verilog of the same flip-flop, untitled, as plain code between the UPduino header rows
# (free area x 75.5-138.5, y 35-50)
block(128.0, 38.2, None, 0,
      [(0, ['// q samples d on every rising clk edge',
            'module dff (input clk, d, output reg q);',
            '  always @(posedge clk)',
            '    q <= d;',
            'endmodule'])], h=1.1)
b.Save(PCB)
print('art placed, Q edges', q)
