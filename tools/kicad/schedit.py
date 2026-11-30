# tiny KiCad schematic text editor helpers
import re, uuid

BS = chr(92)


def blocks(t, head):
    """yield (start, end) of top-level newline+tab+(head s-expr blocks"""
    pat = re.compile(r'\n(?:\t|  )\(' + head + r'\b')  # KiCad writes tabs; the MCP writes 2 spaces
    pos = 0
    while True:
        m = pat.search(t, pos)
        if not m:
            return
        s = m.start() + 1
        d = 0
        j = s
        while True:
            c = t[j]
            if c == '(':
                d += 1
            elif c == ')':
                d -= 1
                if d == 0:
                    break
            elif c == '"':
                j += 1
                while t[j] != '"':
                    if t[j] == BS:
                        j += 1
                    j += 1
            j += 1
        yield s, j + 1
        pos = j + 1


def remove(t, head, pred):
    out = []
    last = 0
    n = 0
    for s, e in list(blocks(t, head)):
        if pred(t[s:e]):
            out.append(t[last:s - 1])
            last = e
            n += 1
    out.append(t[last:])
    return ''.join(out), n


def ref_of(b):
    m = re.search(r'\(property "Reference" "([^"]+)"', b)
    return m.group(1) if m else None


def find_symbol(t, ref):
    for s, e in blocks(t, 'symbol'):
        if ref_of(t[s:e]) == ref:
            return s, e
    return None


def wire(x1, y1, x2, y2):
    return (f'\n\t(wire\n\t\t(pts\n\t\t\t(xy {x1} {y1}) (xy {x2} {y2})\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n'
            f'\t\t\t(type default)\n\t\t)\n\t\t(uuid "{uuid.uuid4()}")\n\t)')


def junction(x, y):
    return f'\n\t(junction\n\t\t(at {x} {y})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{uuid.uuid4()}")\n\t)'


def insert_tail(t, s):
    i = t.rfind('\n\t(sheet_instances')
    if i < 0:
        i = t.rfind('\n\t(embedded_fonts')
    if i < 0:
        i = t.rstrip().rfind(')')  # before the file's closing paren
    return t[:i] + s + t[i:]


def set_prop(block, name, value):
    return re.sub(r'(\(property "' + re.escape(name) + r'" )"[^"]*"', lambda m: m.group(1) + '"' + value + '"', block, count=1)


def add_prop(block, name, value, at):
    """set a property, adding it hidden if missing"""
    if f'(property "{name}"' in block:
        return set_prop(block, name, value)
    i = block.find('\n\t\t(property "Description"')
    if i < 0:
        i = block.find('\n\t\t(pin ')
    prop = (f'\n\t\t(property "{name}" "{value}"\n\t\t\t(at {at})\n\t\t\t(hide yes)\n\t\t\t(effects\n\t\t\t\t(font\n'
            f'\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)\n\t\t)')
    return block[:i] + prop + block[i:]
