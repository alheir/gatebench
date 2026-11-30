# Copy symbol fields (JLCPCB, Description, ...) and BOM/DNP attributes from the netlist to PCB footprints.
import sys
import xml.etree.ElementTree as ET
import pcbnew

PCB = 'D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb'
root = ET.parse(sys.argv[1]).getroot()
info = {}
for c in root.find('components'):
    fields = {f.get('name'): (f.text or '') for f in c.find('fields')} if c.find('fields') is not None else {}
    props = {p.get('name') for p in c.findall('property')}
    info[c.get('ref')] = (fields, 'exclude_from_bom' in props, 'dnp' in props)

b = pcbnew.LoadBoard(PCB)
n = 0
for f in b.GetFootprints():
    if f.GetReference() not in info:
        continue
    fields, nobom, dnp = info[f.GetReference()]
    for k, v in fields.items():
        if k in ('Footprint', 'Value', 'Reference') or k.startswith(('Sim.', 'KiLib')):
            continue
        isnew = not f.HasField(k)
        f.SetField(k, v)
        if isnew:
            fld = f.GetField(k)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab)
    f.SetExcludedFromBOM(nobom)
    f.SetDNP(dnp)
    n += 1
b.Save(PCB)
print('footprints updated', n)
