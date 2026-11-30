#!/usr/bin/env bash
# GateBench routing recipe: DSN export -> strip plane nets -> Freerouting 2.4.1 (In2 off) -> SES
# usage: route.sh WORKDIR
set -e
W="$1"; mkdir -p "$W"; cd "$W"
KPY="/c/Program Files/KiCad/10.0/bin/python.exe"
F=~/.kicad-mcp/fr24
WIN=$(cygpath -m "$W")
"$KPY" -c "
import pcbnew
b=pcbnew.LoadBoard('D:/dev/itba/gatebench/hardware/gatebench.kicad_pcb')
print('dsn', pcbnew.ExportSpecctraDSN(b, '$WIN/raw.dsn'))" 2>&1 | grep -v "Warn\|leak"
python - <<'EOF'
import re
t = open('raw.dsn').read()
for n in ('GND', '+3V3'):
    t, k = re.subn(r'\(net ' + re.escape(n) + r'\s*\n\s*\(pins[^)]*\)\s*\)', '(net ' + n + ')', t, flags=re.S)
    print('stripped', n, k)
open('gatebench.dsn', 'w').write(t)
open('gatebench.rules', 'w').write('''(rules PCB gatebench
  (autoroute_settings
    (fanout off) (autoroute on) (postroute on) (vias on) (via_costs 50) (plane_via_costs 5)
    (start_ripup_costs 100) (start_pass_no 1)
    (layer_rule F.Cu (active on) (preferred_direction horizontal) (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.0))
    (layer_rule In1.Cu (active off) (preferred_direction vertical) (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.0))
    (layer_rule In2.Cu (active off) (preferred_direction horizontal) (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.0))
    (layer_rule B.Cu (active on) (preferred_direction vertical) (preferred_direction_trace_costs 1.0) (against_preferred_direction_trace_costs 2.0))
  )
)
''')
EOF
timeout 2700 "$F/jdk-25.0.5+8/bin/java.exe" -Xmx4g -jar "$F/freerouting-2.4.1.jar" -de gatebench.dsn -dr gatebench.rules \
  -do gatebench.ses -oit 5 --gui.enabled=false > fr.log 2>&1 || echo "freerouting exit $?"
ls -la gatebench.ses 2>/dev/null || echo "no ses"
grep -E "stage completed" fr.log | cut -c1-200
grep -oE "Net '[^']+' \([0-9]+ unrouted" fr.log | sort -u
