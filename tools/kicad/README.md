# tools/kicad

Scripts para automatizar esquemático y PCB en KiCad 10 desde Python. Salieron de rutear GateBench con
asistencia de IA; el porqué de cada uno está en [`docs/pcb-workflow.md`](../../docs/pcb-workflow.md).

Las rutas (`D:/dev/itba/gatebench/...`), el origen de la placa (`X0, Y0 = 72.5, 21.2`) y el tamaño
(170×130) están fijos en cada script. Para otro proyecto, cambiarlos arriba de cada archivo.

## Cómo se corren

- Los que importan `pcbnew` van con el Python de KiCad: `"C:/Program Files/KiCad/10.0/bin/python.exe" script.py`.
- Los de texto (`schedit.py`, `stripnets.py`, `reannotate.py`, `bomcross.py`) van con cualquier Python 3.
- En Git Bash, `MSYS_NO_PATHCONV=1` para pasar nombres de net que empiezan con `/`, y rutas de script
  en formato `C:/...`.
- KiCad no tiene que tener abierto el PCB mientras corren: escriben el archivo.

## Genéricos

| Script | Qué hace |
|---|---|
| `schedit.py` | Helpers para editar `.kicad_sch` como texto: bloques, propiedades, cables, junctions. Entiende el formato con tabs de KiCad y el de 2 espacios de la MCP |
| `reannotate.py` | Renumera referencias sin huecos, hoja por hoja y de arriba a la izquierda hacia abajo a la derecha. Respeta una lista de referencias fijas. Primero simula; `--apply` aplica |
| `bomcross.py` | Cruza la BOM (netlist XML) con la lista basic/preferred de JLCPCB |
| `pcbsync.py` | "Update PCB from Schematic" por script: empareja por UUID, cambia footprints, agrega y borra piezas, reasigna nets. `PCBSYNC_KEEP=1` conserva el ruteo |
| `pcbfields.py` | Copia campos (JLCPCB, Description, Datasheet) y atributos BOM/DNP del esquemático a los footprints |
| `spot.py` | Mueve cada pieza al lugar libre (por courtyard) más cercano a un punto |
| `legalize.py` | Elimina solapes: fija las piezas grandes y corre las chicas al lugar libre más cercano. Las referencias que se pasan como argumento quedan fijas |
| `fanout.py` | Via + pista corta junto a cada pad SMD de los nets de plano (GND, +3V3). Esquiva pads, pistas y vias de otros nets. Variables: `FANOUT_VD`, `FANOUT_CL`, `FANOUT_FORCE`; argumentos: sólo esas referencias |
| `stripnets.py` | Borra pistas y vias de ciertos nets, o las que tocan ciertos puntos (`--at X,Y`), editando el texto |
| `route.sh` | Receta de ruteo: exporta DSN, saca los nets de plano, prohíbe In1/In2 y corre Freerouting 2.4.1. `ROUTE_ONLY=archivo` rutea solo esos nets |
| `sesmerge.py` | Reruteo parcial: `lock` bloquea todo el cobre; `merge FILE.ses` trae solo los nets nuevos (o los de `ROUTE_ONLY`) y restaura los bloqueos |
| `powercheck.py` | Mide por el cobre la distancia de cada pin de alimentación a la fuente y a su capacitor más cercano |
| `railpath.py` | Topología de un riel por el cobre: distancia de cada carga a la fuente y a un capacitor, y si el capacitor queda en el camino. Lista los tramos anchos que solo llegan a un test point; `RAILPATH_NARROW=0.3` los angosta |
| `silkrefs.py` | Referencias a 1,0 mm, valores fuera de la serigrafía, cada referencia al primer lado libre de su pieza; oculta (queda en Fab) si no entra. Con referencias como argumento mueve solo esas |
| `svglogo.py` | Importa un logo SVG a serigrafía conservando huecos (resta booleana) y con espejado opcional para la cara de abajo |
| `chamfer.py` | Reemplaza esquinas de 90° de pistas por un tramo a 45° (hasta 1 mm por lado), salvo sobre pads o vias. Cargar y guardar en la ruta real del proyecto |
| `align3d.py` | Monta un modelo 3D hecho para otro footprint (p. ej. EasyEDA vía `easyeda2kicad --3d --footprint --lcsc_id C…`) sobre el nuestro: busca la rotación y traslación que superpone los pads. `REF@ANG` fuerza la rotación si el patrón es simétrico. Siempre revisar en 3D que el conector mire hacia afuera |
| `glbz.py` | Mide la altura de los modelos 3D (exporta cada pieza a GLB y lista sus caras horizontales): el cuerpo tiene que apoyar en la cara superior de la placa (z = 1,59 mm con 1,6 mm de espesor) |
| `fab.py` | Archivos para JLC en `hardware/fab/`: gerbers + drill (zip sin el mapa), BOM y CPL en su formato, y una lista aparte con lo marcado `Assembly=hand` (con el LCSC como referencia de compra). Avisa si algo de la BOM no tiene número LCSC |

## Específicos de GateBench (`gatebench/`)

Quedan como ejemplo de uso; tienen referencias y coordenadas de esta placa.

| Script | Qué hizo |
|---|---|
| `place4.py`, `place4b.py` | Placement por bloques: anclas explícitas más empaquetado de piezas chicas cerca de lo que conectan |
| `aesthetic.py` | Escalera R-2R en grilla y test points a 5 mm o más de botones y switches |
| `usb2.py` | Par USB D+/D− a mano, con el ESD junto al conector |
| `stripkeep.py` | Borra el ruteo salvo lo hecho a mano |
| `rpack.py` | Reemplaza grupos de 4 resistencias por arrays `R_Pack04_Split` |
| `fields.py` | Unificación de valores y números de parte JLCPCB |
| `ws8.py` | Cadena de WS2812 de 10 a 8 |
| `silklabels.py` | Rótulos: pinout del LA y de la cadena, conectores, números de bit, nets de test points, UPduino, JP2, recuadro de inventario |
| `silk2.py`–`silk5.py` | Segunda pasada: rótulos de jacks y jumpers, polaridades, D-pad, tabla del DIP, contornos de bloques |
| `silk6.py` | Cara de abajo: tablas de las cadenas, árbol de alimentación, parche blanco para el N° de placa y QR al repo (`PCB_BARCODE`, armado en F y espejado con `Flip`) |
| `silk8.py` | Mueve los rótulos que quedan tapados por cuerpos (UPduino montada, conectores, botones) al lugar visible libre más cercano |
| `silk7.py` | Nombres de bloque en pestaña knockout (`DRAW_LINES=True` dibuja además el recuadro poligonal: unión de courtyards y rótulos, cierre morfológico con chaflanes, borde compartido una vez, cortes en pads y textos ajenos). En GateBench se descartaron las líneas |
| `silktabs.py` | Reubica pestañas de bloque al lugar libre más cercano a un punto (`ANALOG_X ANALOG_Y WS_X WS_Y`) |
| `display.py` | Reordena el bloque del display: PNP y resistencias de base en grilla bajo 595_1, resistencias de segmento en fila bajo 595_2, las de teclado junto al conector y las serie de la cadena junto a J8. `--refs` ubica sus referencias |
| `art.py` | Arte en el silk bottom: diagrama de tiempos de un flip-flop D (CLK, D, Q), su Verilog (sin título) bajo la UPduino y una tabla de álgebra de Boole, todo en inglés. Todo en el grupo `art`; correrlo de nuevo lo reemplaza |
| `adcswap.py` | Corrige en el cobre el CS/CLK cruzados del ADC: intercambia las llegadas a U10 y mueve el pull-up R63 al tramo de CS. Borra por texto y agrega con `pcbnew` |
