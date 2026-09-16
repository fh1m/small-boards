# BNO085 / BNO08X-28LGA Design Notes

## Part
- **CEVA BNO08X** (BNO085 / BNO086 drop-in), 28-pin LGA, 3.8 x 5.2 mm, 0.5 mm pitch.
- Datasheet: BNO080_085-Datasheet.pdf, 1000-3927 v1.17, © 2023 CEVA, Inc.

## Clock Source Selection (CLKSEL0 / CLKSEL1 straps)

Sampled at startup. CLKSEL0 has an internal pulldown; CLKSEL1 is configured as input with pulldown after CLKSEL0 is sampled.

| Source   | CLKSEL0            | CLKSEL1                  |
|----------|--------------------|--------------------------|
| Crystal  | 0 or unconnected   | Connected to crystal     |
| External | 1                  | 1                        |
| Internal | 1                  | 0 or unconnected         |

- Crystal mode: 32.768 kHz crystal across pins 26 (XOUT32/CLKSEL1) and 27 (XIN32). CEVA recommends 50 ppm tolerance, 12.5 pF loading.
- External clock: connect to pin 27 (XIN32), 50 ppm tolerance recommended.
- **Internal clock must NOT be used with UART-SHTP or UART-RVC interfaces.**

## Pad Geometry (measured from datasheet Figure 7-2, p.54)

Vector-extracted from the PDF (scale ≈ 52.9 pt/mm). Red landing pads are stroke-only rects in the figure.

- Package outline: 3.80 x 5.21 mm (nominal 3.8 x 5.2)
- Side pads (left/right columns, 10 each): 0.675 x 0.25 mm, horizontal
- End pads (top/bottom rows, 4 each): 0.25 x 0.575 mm, vertical
- Pitch: 0.5 mm
- Corner pads are the first/last pads of the side columns (aligned with column x, not row y)

### Pad centers (mm, relative to package center)

| Side | x      | y positions (pitch 0.5)                          |
|------|--------|--------------------------------------------------|
| Left | -1.56  | -2.25, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.25 |
| Right| +1.56  | same as left                                     |

| Row  | y      | x positions (pitch 0.5) |
|------|--------|-------------------------|
| Top  | -2.315 | -0.75, -0.25, 0.25, 0.75 |
| Bottom| +2.315 | same as top             |

### Pin numbering (counterclockwise from pin 1, top-right corner)

- Right column, top→bottom: pins 1–10
- Bottom row, right→left: pins 11–14
- Left column, bottom→top: pins 15–24
- Top row, left→right: pins 25–28

## Pinout (28)

| Pin | Name            | Type        | Description                              |
|-----|-----------------|-------------|------------------------------------------|
| 1   | RESV_NC         | NC          | Reserved. No connect.                    |
| 2   | GND             | Input       | Ground                                   |
| 3   | VDD             | Input       | Supply (sensors) 2.4–3.6 V               |
| 4   | BOOTN           | Input       | Bootloader mode select                   |
| 5   | PS1             | Input       | Protocol Select pin 1                    |
| 6   | PS0/WAKE        | Input       | Protocol Select pin 0 / SPI wake         |
| 7   | RESV_NC         | Input       | Reserved. No connect.                    |
| 8   | RESV_NC         | NC          | Reserved. No connect.                    |
| 9   | CAP             | –           | External capacitor 100 nF to GND         |
| 10  | CLKSEL0         | Input       | Clock source selection (internal pulldown)|
| 11  | NRST            | Input       | Active low reset                         |
| 12  | RESV_NC         | NC          | Reserved. No connect.                    |
| 13  | RESV_NC         | NC          | Reserved. No connect.                    |
| 14  | H_INTN          | Output      | Interrupt to host                        |
| 15  | ENV_SCL         | Bidir       | Environmental sensor I2C clock           |
| 16  | ENV_SDA         | Bidir       | Environmental sensor I2C data            |
| 17  | SA0/H_MOSI      | Input       | I2C addr bit / SPI data in               |
| 18  | H_CSN           | Input       | SPI chip select, active low              |
| 19  | H_SCL/SCK/RX    | Bidir       | Host I2C clock / SPI clock / UART RX     |
| 20  | H_SDA/H_MISO/TX | Bidir       | Host I2C data / SPI data out / UART TX   |
| 21  | RESV_NC         | NC          | Reserved. No connect.                    |
| 22  | RESV_NC         | NC          | Reserved. No connect.                    |
| 23  | RESV_NC         | NC          | Reserved. No connect.                    |
| 24  | RESV_NC         | NC          | Reserved. No connect.                    |
| 25  | GND             | Input       | Ground                                   |
| 26  | XOUT32/CLKSEL1  | Output      | 32K crystal output / clock select (pulldown) |
| 27  | XIN32           | Input       | 32K crystal input / external clock       |
| 28  | VDDIO           | Input       | Supply (core + I/O) 1.65–3.6 V           |

## Power Section (T7) — `bno085-xiao.kicad_sch`

### LOCKED decisions
- **5V feed only.** USB-C VBUS becomes net `5V`; `5V` feeds the XIAO 5V pin (pin 14) directly. The XIAO's own onboard regulator produces its module-internal 3V3.
- **XIAO 3V3 pin (pin 12) is UNCONNECTED** on the carrier — never tied to the carrier `3V3` rail, never parallel two regulators / back-drive. Asserted via netlist: `U3.12` appears only as `unconnected-(U3-3V3_OUT-Pad12)`.
- **No ESD TVS, no Schottky, no load switch** (single USB-C source, no battery; the XIAO module handles its own 5V input).
- Carrier `3V3` is produced only by U1 (AP2112K-3.3) from the filtered `5V` leg; it powers only the BNO085 domain (T8).

### Topology as built
- J1 USB-C receptacle: `A4/B4` (+ stacked `A9/B9`) VBUS → `5V`; `A1/B1` (+ stacked `A12/B12`) GND; shield `SH` → `GND`; `A5` → `CC1`, `B5` → `CC2`; remaining pins (TX/RX pairs, D±, SBU) left unconnected.
- CC pulldowns R2 (CC1) and R3 (CC2) to GND.
- Parallel leg: `5V` → FB1 (ferrite) → node → U1 VIN, with C2 10 µF on the node; U1 EN tied to `5V`; U1 VOUT → `3V3` with C3 1 µF + C1 100 nF; U1 GND → `GND`.
- PWR_FLAG attached to `5V` and `GND` (the LDO VOUT is already a `power_out`).

### Netlist result (`kicad-cli sch export netlist --format kicadxml`, exit 0)
| Net | Nodes |
|-----|-------|
| `5V` | J1.A4, J1.A9, J1.B4, J1.B9, FB1.1, U1.3 (EN), U3.14 |
| `3V3` | U1.5 (VOUT), C3.1, C1.1 |
| `GND` | J1.A1, J1.A12, J1.B1, J1.B12, J1.SH, R2.2, R3.2, U1.2, C2.2, C3.2, C1.2, U3.13 |
| `/CC1` | J1.A5, R2.1 |
| `/CC2` | J1.B5, R3.1 |
| `Net-(U1-VIN)` | FB1.2, C2.1, U1.1 |

No unconnected power pins. `U1.4` (NC) and `U3.12` are the only unconnected pins on power parts.

### Deviations / substitutions (recorded)
- **CC pulldowns are 4.7 k (C105871), not 5.1 k.** T5 inventory contains no 5.1 k part; 4.7 k is the value already stocked for the I2C pull-ups. Functionally equivalent for a UFP source-pull-down.
- USB-C footprint `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` used for the SHOU HAN 2MD-class receptacle (C2765186); the SHOU-HAN-specific footprint from `libs/` was not available, the GCT 16P footprint is pad-compatible. Re-check in T10/T13.
- U1 uses `Package_TO_SOT_SMD:SOT-23-5` for the LCSC "SOT-25-5" package (same 5-pin 1.6×2.9 mm body). Confirm against the JLC land pattern in T13.
- Stub geometry rule (validated against the known-good `navpuck` schematic): pin connection point = `origin + rotate(pin.at, rot)` with the **Y component negated** `(ox+rx, oy-ry)`. All symbols are kept at `rot = 0`; the rotation transform for placed symbols has not been verified on this machine.

## Files
- `libs/BNO085.kicad_sym` — 28-pin symbol (footprint `BNO08X-28LGA`)
- `libs/BNO08X-28LGA.kicad_mod` — 28-pad LGA footprint (shared name with BNO086, drop-in)
- `bno085-xiao.kicad_sch` — schematic (T7 power section; carrier + IMU added in T8)