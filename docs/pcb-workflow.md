# Flujo de PCB asistido por IA: lo que aprendimos con GateBench

Notas para reusar en otras placas. Cubre herramientas, el flujo que funcionó, decisiones de diseño,
problemas comunes y trucos. Los scripts están en [`tools/kicad/`](../tools/kicad/README.md).

GateBench: 4 capas, 170×130 mm, ~320 piezas, todo de un lado, ensamblado en JLCPCB.

## 1. Herramientas

| Herramienta | Para qué | Comentario |
|---|---|---|
| `kicad-cli` (KiCad 10.0.4) | ERC, DRC, netlist XML, exports | Determinístico y rápido. Siempre la verificación final |
| Python de KiCad + `pcbnew` (SWIG) | Placement, sync, fanout, importar SES | Hace el trabajo pesado. Editar con KiCad cerrado |
| MCP de KiCad | Agregar símbolos al esquemático, ver regiones, pin locations | Útil para el esquemático. Lenta, y Freerouting la colgó una vez |
| IPC API (`kipy` 0.8.0) | Leer la placa abierta en vivo | Leer anda; `begin_commit()` cierra KiCad 10.0.4. No la usamos para editar |
| Freerouting 2.4.1 en JDK 25 | Autoruteo | La 2.1 nunca termina en modo headless. La 2.4.1 termina sola y lista lo que no ruteó |
| Base de partes de JLC (CDFER) | Elegir basic/preferred, stock | `basic-preferred.csv` (~3 MB) y la SQLite completa en stock (~500 MB) |
| Inkscape / script propio | Vectorizar logos para serigrafía | El trace de Inkscape por CLI no funcionó; un script de contornos con numpy sí |

## 2. Flujo que funcionó

1. **Revisar el esquemático contra el documento de definición.** Encontró desvíos reales: footprint de
   5 pines para un chip de 6 (el ESD SRV05-4, que dejaba D− sin protección), LEDs mal mapeados a sus
   bits y la BSP leyendo las entradas cruzadas.
2. **Cerrar el esquemático antes de tocar la placa:** valores unificados, números de parte JLC reales,
   referencias renumeradas sin huecos, ERC limpio.
3. **Sincronizar el PCB por UUID** (`pcbsync.py` + `pcbfields.py`) hasta paridad 0.
4. **Placement por bloques:** primero las anclas (conectores en el borde mirando hacia afuera,
   agujeros, módulos, filas de LEDs y switches), después las piezas chicas cerca de lo que conectan, y
   al final el legalizador.
5. **Fanout de los planos** (`fanout.py`): via + pista corta en cada pad SMD de GND y +3V3.
6. **Ruteo** (`route.sh`): DSN sin los nets de plano y con las capas internas prohibidas. Freerouting
   rutea en ~6–10 min.
7. **Importar, rellenar zonas y correr DRC.** Lo que falte (1–4 conexiones) se cierra a mano.
8. **Medir la potencia** (`powercheck.py`) y corregir placement o topología.
9. **Serigrafía al final**, cuando nada más se mueve.

Regla de orden: **lo que invalida trabajo va primero.** Placement antes que potencia, potencia antes
que serigrafía.

## 3. Decisiones de diseño

- **Stackup:** F.Cu señal / In1 GND sólido / In2 +3V3 sólido / B.Cu señal. Dejar que el autorouter
  use In2 partió el plano de +3V3 en hasta 34 islas. Con In2 prohibida igual ruteó el 100%.
- **Planos en vez de pistas para GND y +3V3.** Con planos, lo que importa es tener el desacople cerca
  del pin y vias cortas, no que "la pista pase por el capacitor".
- **Rieles por pista con topología controlada desde el esquemático.** El autorouter arma cadenas
  arbitrarias. Para que el LDO analógico no colgara del final de la tira de WS2812, se agregó una
  ferrite que crea un net propio (`+5V_ANA`) desde la entrada. Así queda una estrella forzada por la
  netlist.
- **Protección de entrada junto al conector:** PTC → TVS → ferrite, a pocos milímetros del USB.
- **LDO principal AMS1117 (basic, 1 A, SOT-223) y un LDO aparte de bajo ruido para lo analógico.**
- **Mixed-signal:** un solo GND continuo, partición física en lugar de cortes en el plano, bloque
  analógico en una esquina con sus jacks hacia el borde, lejos de los WS2812 y del VGA.
- **Clases de net:** Power 0,5 mm, Power_High 0,8 mm, Analog con 0,3 mm de clearance. La lista de
  Analog se genera desde el netlist, porque contiene nombres automáticos que cambian al renumerar.
- **JLCPCB:** priorizar basic y preferred; cada parte extended suma un cargo fijo, así que se repiten
  partes cuando se puede (los dos jacks son el mismo). Arrays de resistencias donde no importa la
  tolerancia (LEDs, pull-downs), discretas al 1% en la escalera R-2R.
- **LEDs a 3,3 V:** elegir la resistencia por la Vf. El verde esmeralda (Vf ~2,8 V) encandila con
  470 Ω y varía mucho entre lotes; con 4,7k queda parejo con los demás.
- **Placa educativa:** conectores mirando hacia afuera, test points a 5 mm o más de lo que se presiona,
  cosas a la vista (nada debajo de módulos, salvo resistencias serie y desacoples).

## 4. Cómo se trabajó

- **Revisión humana en cada etapa.** La revisión automática no detecta cosas como el USB-B apuntando
  para cualquier lado, un jack mirando hacia adentro, test points pegados a botones o el riesgo de una
  pista fina. Mirar la placa renderizada después de cada pasada.
- **Segunda opinión dirigida para temas de criterio** (mixed-signal, alimentación): rinde mucho más
  con un prompt concreto que lista las partes reales, el stackup y preguntas puntuales, y pidiendo
  fuentes.
- **Automatizar lo repetitivo y medir lo dudoso:** scripts para sync, placement, fanout y ruteo;
  DRC/ERC y mediciones propias como verificación, nunca "debería andar".

## 5. Referencias

**Diseño mixed-signal, masa y desacople**

- Henry W. Ott, *Partitioning and Layout of a Mixed-Signal PCB*, Printed Circuit Design, junio 2001.
- Henry W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009 (cap. 16, mixed-signal).
- Analog Devices, MT-031, *Grounding Data Converters and Solving the Mystery of "AGND" and "DGND"*.
- Analog Devices, MT-101, *Decoupling Techniques*.
- Analog Devices, AN-1368, *Ferrite Bead Demystified* (resonancia LC y amortiguamiento).
- Microchip, AN688 (Bonnie C. Baker), *Layout Tips for 12-Bit A/D Converter Applications*.
- Eric Bogatin, *Signal and Power Integrity — Simplified*, Prentice Hall (caminos de retorno, planos).

**Componentes**

- Microchip, MCP3204/3208, hoja de datos DS21298.
- Diodes Inc., AP2112; Advanced Monolithic Systems, AMS1117.
- Murata, BLM18 (ferrites); Worldsemi, WS2812B; WCH, CH340.
- Nexperia/TI, 74HC595 y 74HC165.

**Estándares y fabricación**

- USB-IF, *Universal Serial Bus Specification Revision 2.0* (full speed, límite de capacidad en VBUS).
- JLCPCB, *PCB Capabilities* (ancho y separación mínimos, stackups de 4 capas):
  <https://jlcpcb.com/capabilities/pcb-capabilities>
- Digilent, *Basys 3 Reference Manual* y esquemático (referencia de placa educativa).

**Herramientas**

- KiCad, documentación (formatos de archivo, scripting en Python, IPC API): <https://docs.kicad.org>
- Freerouting: <https://github.com/freerouting/freerouting>
- Base de partes de JLCPCB: <https://github.com/yaqwsx/jlcparts> y
  <https://github.com/CDFER/jlcpcb-parts-database>

## 6. Problemas comunes

| Problema | Solución |
|---|---|
| Freerouting 2.1 nunca termina en modo headless | Usar 2.4.1 (requiere JDK 25, se puede usar portable) |
| Freerouting 2.4.1 ignora `--max-passes` | Para solo cuando deja de mejorar; usar `-oit 5` y un `timeout` holgado |
| Autorouter clavado en ~130 sin rutear | Eran los nets de plano: sacarles los pines en el DSN |
| Ruteo incremental clavado (121 sin rutear con pocas nets libres) | Freerouting no acepta el cobre editado después del ruteo (chaflanes, stubs finos, arreglos a mano) y se pasa las pasadas "reparándolo". Bloquear todo (`sesmerge.py lock`), rutear con `ROUTE_ONLY=lista` (los demás nets quedan como obstáculo, sin pines) y traer solo esos nets con `sesmerge.py merge`. Si un net largo no pasa, restaurar del backup su tramo que no cambió y dejar que el router cierre lo que falta |
| DRC con cientos de `via_diameter`/`annular_width` y netclasses perdidas después de un script | `pcbnew` guardó una placa cargada desde fuera de la carpeta del proyecto y reescribió el `.kicad_pro` con valores por defecto. Siempre cargar y guardar la placa en su ruta real; si pasa, `git checkout` del `.kicad_pro` |
| Footprint de la librería de KiCad sin modelo 3D (el archivo no existe ni en el repo oficial) | `easyeda2kicad --3d --footprint --lcsc_id C…` baja el STEP de EasyEDA; copiarlo a `hardware/3dmodels/` y alinearlo con `align3d.py`. El STEP de EasyEDA puede no coincidir con su propio footprint (pasó con el USB-B: quedó al revés); verificar en el render 3D. easyeda2kicad 1.0.1 además pierde la posición del modelo: el corrimiento XY sale de `c_origin - head` del SVGNODE y la altura se mide con `glbz.py` (la z de EasyEDA no es coherente entre modelos) |
| `pcbnew` crashea al iterar pistas o zonas después de `Remove()` | Borrar pistas editando el texto del `.kicad_pcb` |
| Aviso `PCB_VIA::GetWidth called without a layer` | En KiCad 10 las vias tienen ancho por capa: `GetWidth(pcbnew.F_Cu)` |
| `kipy` `begin_commit()` cierra KiCad | No editar por IPC; editar archivos con KiCad cerrado |
| La MCP no encuentra símbolos de bibliotecas legacy (`.lib`) | Copiar la definición desde otra hoja que ya lo use |
| La MCP escribe bloques con 2 espacios y a veces pegados a un `)` | Parsear ambos formatos; separar con salto de línea |
| Una regex no-greedy borró la mitad de una propiedad y desbalanceó el archivo | Verificar el balance de paréntesis después de cada edición |
| Git Bash convierte `/net` en una ruta de Windows | `MSYS_NO_PATHCONV=1` y rutas de script `C:/...` |
| Git Bash se come las barras invertidas de los heredocs | Escribir los scripts a archivo con un editor, no por heredoc |
| El sync no cambia footprints ni borra piezas eliminadas (MCP) | `pcbsync.py` por UUID |
| Al girar un footprint, el conector quedó mirando hacia adentro | Verificar la orientación con los pads, no con la rotación |
| El scratchpad de la sesión se borra | Scripts y backups en carpetas persistentes, o en el repo |
| Freerouting se come la RAM | `-Xmx4g` |
| La MCP importa SVG sin huecos (logo macizo) | `svglogo.py`: contorno menos la unión de los huecos |
| Campos de simulación (`Sim.Pins`, `Sim.Device`) aparecen en la serigrafía | No copiarlos al PCB; ocultar todo campo que no sea referencia o valor |
| Mover piezas después de rutear rompe sus conexiones | Serigrafía sin mover footprints; si hay que mover, volver a rutear |
| Una pieza movida quedó encima de una pista de otro net (corto) | El chequeo de courtyards no ve el cobre: antes de mover, listar las pistas de la zona en esa capa |

## 7. Tips & tricks

- **Medir antes de suponer.** El mapa de congestión, la ocupación por courtyards, `powercheck.py` y
  la paridad del DRC cambiaron decisiones más de una vez.
- **Backups con nombre en cada paso grande** (`pcb_routed_v5`, `pcb_pre_power`...). Volver atrás es más
  barato que desarmar un intento fallido.
- **Lo hecho a mano, bloqueado.** Las pistas bloqueadas pasan al DSN como `fix` y Freerouting las respeta.
- **El legalizador acepta piezas fijas:** sin eso, una grilla prolija se desarma por un capacitor que
  estaba en el medio.
- **Fanout con via de 0,45 mm y clearance de 0,22** como segunda pasada para los pads apretados.
- **Si no entra una via, ir por superficie** hasta el GND más cercano (D9: pista de 0,13 mm entre filas
  de pines, con mínimo de placa bajado a 0,127 mm, que JLC fabrica).
- **Para forzar topología, usar el esquemático** (un net nuevo con una ferrite o una resistencia de
  0 Ω), no pelearse con el autorouter.
- **Ubicar por el centro del cuerpo, no por el origen del footprint:** en THT el origen suele ser el
  pin 1.
- **Logos y títulos en la cara de abajo** cuando no hay componentes de ese lado: hay lugar de sobra. Espejarlos.
- **USB de full speed (12 Mbps):** no exige impedancia controlada. Rutear el par paralelo y corto, con
  el ESD junto al conector y sin ramales largos.

## 8. Checklist para la próxima placa

- [ ] Documento de definición y esquemático revisados juntos (footprints con la cantidad de pines
      correcta, mapeo de bits, nets de alimentación).
- [ ] Números de parte JLC reales en cada símbolo, con basic y preferred primero.
- [ ] Clases de net y patrones definidos, y la lista de Analog generada desde el netlist.
- [ ] Conectores mirando hacia afuera, verificado con los pads.
- [ ] Desacoples a menos de ~3 mm de su pin, medido.
- [ ] Bulk en el camino de la corriente (fuente → capacitor → carga), no en una rama al final.
      Si lleva resistencia en serie es un amortiguador y su posición importa poco (`railpath.py`).
- [ ] Tramos de alimentación que solo llegan a test points: angostos (`railpath.py`).
- [ ] Modelos 3D apoyados en la placa y conectores mirando hacia afuera en el render (`glbz.py`).
- [ ] Protección de entrada junto al conector.
- [ ] Planos sin islas después del ruteo.
- [ ] ERC en cero, sin excluir avisos: limpiarlos hizo aparecer un CS y un CLK cruzados en el ADC.
- [ ] En el netlist, cada pin con función (CS, CLK, MOSI…) contra el nombre de su red: el ERC no lo detecta.
- [ ] DRC: 0 sin conectar, 0 eléctricos, paridad 0.
- [ ] Serigrafía al final.
- [ ] Archivos de fabricación con `fab.py`: ninguna pieza de la BOM sin LCSC, lo que no monta JLC marcado `Assembly=hand`, y la vista previa de JLC revisada (rotaciones).
