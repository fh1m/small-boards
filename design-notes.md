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

## Files
- `libs/BNO085.kicad_sym` — 28-pin symbol (footprint `BNO08X-28LGA`)
- `libs/BNO08X-28LGA.kicad_mod` — 28-pad LGA footprint (shared name with BNO086, drop-in)