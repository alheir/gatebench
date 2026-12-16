<p align="center"><img src="hardware/branding/gatebench-logo.svg" alt="GateBench logo" width="128"></p>

# GateBench

Educational FPGA lab board for the UPduino v3.1 (iCE40UP5K), built for ITBA's 25.17 Electrónica II.
The slow I/O sits behind shift-register scan chains, so 32 FPGA pins are enough for everything
below. Comes with a Verilog BSP and worked examples.

## Features

- **Inputs** (4× 74HC165): 16 slide switches, 5-button d-pad, rotary encoder with push, 2-bit
  clock-select DIP, 4×4 membrane keypad connector
- **Outputs** (4× 74HC595): 16 LEDs, 4-digit 7-segment display
- **VGA** 3-3-3 (512 colors) on a DB15
- **8× WS2812B** with a chainable JST output
- **Analog**: 8-bit R-2R DAC (74HC595 + MCP6002) with line-out jack; 12-bit MCP3204 ADC with
  potentiometer, LDR, audio-in jack and a DAC loopback channel for measuring INL/DNL
- **Connectivity**: USB-UART (CH340N, USB-B), Qwiic/I²C + EEPROM, Pmod (SPI), 2×16 logic-analyzer
  header, scan-chain extension header
- **Power**: USB-B or external 5 V, PTC + TVS, AMS1117 main rail and a separate low-noise LDO for
  the analog rail
- 4-layer PCB, SMD assembled at JLCPCB; the UPduino goes in sockets

## Repository

| Path | Contents |
|---|---|
| `hardware/` | KiCad 10 project (schematic, PCB, libraries, branding) |
| `gateware/bsp/` | `gb_board_io`: both scan chains as parallel ports |
| `gateware/examples/` | Examples with `.pcf` and a board file for the [Floe](https://alheir.github.io/floe/) simulator |
| `gateware/sim/` | Testbenches (Icarus Verilog) |
| `docs/` | Board definition and design decisions, pinout, manual |

Design rationale and the decision log are in [`docs/gatebench-board-definition.md`](docs/gatebench-board-definition.md).

**Status:** schematic closed, PCB layout in progress.

## License

[CERN-OHL-P-2.0](LICENSE).
