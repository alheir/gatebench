<p align="center"><img src="hardware/branding/gatebench-logo.svg" alt="GateBench logo" width="128"></p>

# GateBench

Educational FPGA lab board for the UPduino v3.1 (iCE40UP5K), built for ITBA's 25.17 Electrónica II.
The slow I/O sits behind shift-register scan chains, so 32 FPGA pins are enough for everything
below. Comes with a Verilog BSP and worked examples.

<p align="center">
  <img src="docs/assets/gatebench-3d-top.jpg" alt="GateBench rev A, top side render" width="49%">
  <img src="docs/assets/gatebench-3d-bottom.jpg" alt="GateBench rev A, bottom side render with the silkscreen cheat sheet" width="49%">
</p>

The bottom silkscreen doubles as a cheat sheet: scan-chain bit maps, Boolean algebra identities,
a D flip-flop in Verilog with its timing diagram, and the power tree.

## Features

- **Inputs** (4× 74HC165): 16 slide switches, 5-button d-pad, rotary encoder with push, 2-bit
  DIP, 2 external inputs, 4×4 membrane keypad connector
- **Outputs** (4× 74HC595): 16 LEDs, 4-digit 7-segment display, keypad column drive
- **VGA** 3-3-3 (512 colors) on a DB15
- **8× WS2812B** with a chainable JST output
- **Analog**: 8-bit R-2R DAC (74HC595 on SPI, 0.1% resistors, MCP6002 buffer) with line-out jack; 12-bit MCP3204
  ADC with potentiometer, LDR, audio-in jack and a DAC loopback channel for measuring INL/DNL
- **Connectivity**: USB-UART (CH340N, USB-B), Qwiic/I²C + EEPROM, Pmod (SPI), 2×16 logic-analyzer
  header, scan-chain extension header, passive buzzer
- **Power**: USB-B or external 5 V, PTC + TVS, AMS1117 for 3V3 and a ferrite-fed AP2112K for the
  analog rail
- 170×130 mm, 4 layers (signal / GND / 3V3 / signal), SMD assembled at JLCPCB, through-hole parts
  hand-soldered; the UPduino goes in sockets

## Architecture

The UPduino only exposes 32 usable GPIOs. Anything with real-time needs (VGA, WS2812, UART, SPI)
gets a direct pin; everything slow goes through two scan chains that cost 6 pins total.

```mermaid
flowchart LR
    USB[USB-B / 5 V ext] --> PWR[PTC + TVS<br/>AMS1117 3V3<br/>AP2112K 3V3A]
    FPGA[UPduino v3.1<br/>iCE40UP5K]

    subgraph IN [Input chain: 4× 74HC165]
        SW[16 switches] ~~~ BTN[d-pad, encoder, DIP] ~~~ KR[keypad rows, ext in]
    end
    subgraph OUT [Output chain: 4× 74HC595]
        LED[16 LEDs] ~~~ SEG[7-seg ×4] ~~~ KC[keypad cols]
    end

    IN -- "SH/LD, CLK, DOUT" --> FPGA
    FPGA -- "DIN, CLK, LATCH" --> OUT
    FPGA -- "RGB 3-3-3, HS, VS" --> VGA[VGA DB15]
    FPGA -- SPI --> ADC[MCP3204 ADC<br/>pot, LDR, audio in, DAC loopback]
    FPGA -- SPI --> DAC[595 + R-2R DAC<br/>line out]
    FPGA -- SPI --> PMOD[Pmod]
    FPGA --> WS[8× WS2812B → JST out]
    FPGA <--> UART[CH340N USB-UART]
    FPGA <--> I2C[Qwiic + EEPROM]
    FPGA --> LA[Logic analyzer header]
```

A printable one-page version is in [`docs/gatebench-bloques.pdf`](docs/gatebench-bloques.pdf). The
bit order of each chain is printed on the bottom silkscreen and handled by the BSP, so student
designs see plain parallel ports.

## Repository

| Path | Contents |
|---|---|
| `hardware/` | KiCad 10 project (schematic, PCB, libraries, branding) |
| `hardware/fab/` | JLCPCB gerbers, BOM and CPL, plus the hand-solder list and LCSC order |
| `gateware/bsp/` | `gb_board_io`: both scan chains as parallel ports |
| `gateware/examples/` | Examples with `.pcf` and a board file for the [Floe](https://alheir.github.io/floe/) simulator |
| `gateware/sim/` | Testbenches (Icarus Verilog) |
| `docs/` | Board definition and design decisions, block diagram, manual |

Design rationale and the decision log are in [`docs/gatebench-board-definition.md`](docs/gatebench-board-definition.md).

## Status

Rev A: schematic and PCB closed, ERC clean, DRC with no electrical errors, fab outputs generated. Next up: first
boards, bring-up, and more BSP examples (only `blink` so far).

## License

[CERN-OHL-P-2.0](LICENSE).
