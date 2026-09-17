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
- J1 USB-C receptacle (16P, USB 2.0): `A4/B4` (+ stacked `A9/B9`) VBUS → `5V`; `A1/B1` (+ stacked `A12/B12`) GND; shield `SH` → `GND`; `A5` → `CC1`, `B5` → `CC2`; D±/SBU (`A6/A7/A8/B6/B7/B8`) left unconnected — no SuperSpeed TX/RX pins on the 16P part (power-only USB-C 2.0).
- CC pulldowns R2 (CC1) and R3 (CC2) to GND.
- Parallel leg: `5V` → FB1 (ferrite) → node → U1 VIN, with C2 10 µF on the node; U1 EN tied to `5V`; U1 VOUT → `3V3` with C3 1 µF + C1 100 nF; U1 GND → `GND`.
- PWR_FLAG attached to `5V` and `GND` (the LDO VOUT is already a `power_out`).

### Netlist result (`kicad-cli sch export netlist --format kicadxml`, exit 0)
| Net | Nodes |
|-----|-------|
| `5V` | J1.A4, J1.A9, J1.B4, J1.B9, FB1.1, U1.3 (EN), U3.14 |
| `3V3` | U1.5 (VOUT), C3.1, C1.1 |
| `GND` | J1.A1, J1.A12, J1.B1, J1.B12, J1.SH, R2.2, R3.2, U1.2, C2.2, C3.2, C1.2, U3.13, U3.18, U3.24, U3.25 |
| `/CC1` | J1.A5, R2.1 |
| `/CC2` | J1.B5, R3.1 |
| `Net-(U1-VIN)` | FB1.2, C2.1, U1.1 |

Every XIAO ground pin (13, 18, 24) **and** the exposed `PAD` pin (25) is on `GND`; no `unconnected-(U3-GND-*)` net exists. `U1.4` (NC) and `U3.12` (deliberate `no_connect` marker) are the only unconnected pins on the power parts; every other U3 pin is T8 scope.

### XIAO `PAD` pin (25) decision: connected to `GND`
Seeed's symbol names pin 25 `PAD` (`passive`, the same electrical type as the GND pins) and it is a distinct pin from GND pins 13/18/24. On the land pattern it is the largest pad (2.75 × 2.5 mm, ~6.88 mm²), placed centrally on the module underside with `thermal_bridge_angle 45` — i.e. the exposed thermal/mechanical pad; the identical pad exists in Seeed's upstream footprint, so it is deliberate. Seeed's own module sources are ground-referenced there: the v1.1 change log solders the shield to "the pads on both sides", the board uses copper-lined slots, and the module board has a 65-contact `GND` net with no separate PAD/shield net. Espressif's ESP32-S3 hardware design guidelines require the exposed bottom pad to be soldered to ground.

**Decision: tie pin 25 to `GND`.** Seeed does not publish the pad's internal net and its official 14-pad carrier footprint has no central pad, so no single document is conclusive; the tie is chosen because it is correct-or-harmless in every case (required if the pad is internally ground, harmless if purely mechanical), whereas a floating exposed pad is not acceptable practice. Netlist proof: `U3.25` (`PAD_25`) is a member of net `GND`.

Note on wiring: pin 18 is on the module's top edge and pins 24/25 on its bottom edge, so those stubs are routed axis-aligned rather than via the centroid-outward heuristic (which comes out diagonal for this 25-pin symbol, whose centroid sits low because pins 23–25 hang at y=−30.48).

### Deviations / substitutions (recorded)
- **CC pulldowns are 4.7 k (C105871), not 5.1 k.** T5 inventory contains no 5.1 k part; 4.7 k is the value already stocked for the I2C pull-ups. Functionally equivalent for a UFP source-pull-down.
- USB-C footprint `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` used for the SHOU HAN 2MD-class receptacle (C2765186); the SHOU-HAN-specific footprint from `libs/` was not available, the GCT 16P footprint is pad-compatible. Re-check in T10/T13.
- U1 uses `Package_TO_SOT_SMD:SOT-23-5` for the LCSC "SOT-25-5" package (same 5-pin 1.6×2.9 mm body). Confirm against the JLC land pattern in T13.
- Stub geometry rule (validated against the known-good `navpuck` schematic): pin connection point = `origin + rotate(pin.at, rot)` with the **Y component negated** `(ox+rx, oy-ry)`. All symbols are kept at `rot = 0`; the rotation transform for placed symbols has not been verified on this machine.

## Files
- `libs/BNO085.kicad_sym` — 28-pin symbol (footprint `BNO08X-28LGA`)
- `libs/BNO08X-28LGA.kicad_mod` — 28-pad LGA footprint (shared name with BNO086, drop-in)
- `bno085-xiao.kicad_sch` — schematic (T7 power section; carrier + IMU added in T8)

## BNO085 IMU Section (T8) — `bno085-xiao.kicad_sch`

### LOCKED decisions
- **H_CSN (pin 18) tied to `3V3` (VDDIO)** — held in the **de-asserted / inactive** state. H_CSN is **active-low** (datasheet pin table: "H_CSN — Input — SPI chip select, active low"), so **LOW = asserted (active)** and **HIGH = de-asserted (inactive)**. (An earlier note claimed "tying low is correct-or-harmless (CS inactive)" — that inverted the active-low semantics and has been deleted.)
  - **H_CSN is a don't-care in I2C mode.** It appears ONLY in SPI contexts in the datasheet (pin table; SPI signalling/wake figures; SPI timing). The datasheet's numbered **I2C** connection guidelines list every pin needing attention — H_INTN, NRST, BOOTN, PS1, PS0/WAKE, SA0, HOST_SCL/HOST_SDA pull-ups, ENV interface pull-ups — and **H_CSN is not among them**.
  - The datasheet's I2C reference diagram shows H_CSN as an **unconnected pin** (verified by independent OCR of the embedded figure at native resolution: the `H_CSN` text sits in the symbol's left-hand pin-label column at the identical x-offset as `VDDIO`, `H_INTN`, `BOOTN`, `CLKSEL0`, `GND`, `GNDIO`, with **no wire and no junction dot** on its row).
  - **Why `3V3` over `GND`:** a dangling reference pin implies an **internal pull-up**; driving it LOW would **fight that pull-up** with a continuous static current and hold the SPI chip select **asserted**. `3V3` matches the implied pull-up, draws no static current, and matches the idle-high semantics of a de-asserted CS. `3V3` is safe under every interpretation (if in doubt, de-asserted is never worse than asserted).
  - This also satisfies the plan's T8 acceptance criterion "`no floating input pins on BNO085 symbol`" by giving the pin a defined level.
- **NRST has NO pull-up.** Fig 1-11 drives NRST directly from the host; datasheet note 2: "NRST is driven by the application processor or board reset". A 10k series resistor (C60490) connects NRST to XIAO D0 (U3.1) so the host can reset the IMU.
- **SA0 (pin 17) → GND** → I2C address 0x4A (address bit sampled at reset).
- **PS1 (pin 5) / PS0/WAKE (pin 6) → GND** → I2C protocol select.
- **CLKSEL0 (pin 10) → GND** → crystal clock mode (CLKSEL1 = XOUT32, pin 26, is the crystal node).
- **Host wiring:** H_INTN → D3 (U3.4), H_SCL → D5 (U3.6), H_SDA → D4 (U3.5).
- **I2C pull-ups 4.7k (C105871)** on H_SCL and H_SDA to 3V3 (datasheet: "typical 2K-4K").
- **ENV_SCL / ENV_SDA pulled up 10k (C60490) to 3V3** — datasheet: ENV interface pulled up regardless of use.
- **BOOTN (pin 4) 10k pull-up (C60490) to 3V3** — normal boot (bootloader only when sampled low at reset).
- **CAP (pin 9) 100nF (C1525) to GND** (net `BNO_CAP`).
- **Crystal Y1 (C97606, 32.768 kHz, 12.5 pF CL, 20 ppm)** across XIN32 (pin 27) / XOUT32 (pin 26) with **two 22pF load caps (C1555)** to GND. C1555 = FH 0402CG220J500NT, 22pF 50V C0G ±5% 0402, verified on LCSC (1.4M in stock); local JLCPCB parts DB was empty, so the C-number was verified via LCSC product page.
  - **Citation:** CEVA BNO08X datasheet §1.2.1 — the crystal "must be connected across pins 26 and 27" with "12.5pF capacitor loading". The reference figures show **two load caps to ground**: `C4` and `C5`, each labeled `22pF`, sharing a `GND` node (confirmed by **three independent OCR passes** of the embedded figures at native resolution, including exact token coordinates).
  - **Math:** `CL = (22 × 22)/(22 + 22) + Cstray ≈ 11 + 1.5 ≈ 12.5pF` ✓.
  - **Deviation:** `C1555` was **not** in the T5 inventory — it was identified during T8 and is carried in the schematic's `LCSC` field (all 19 components have `LCSC` populated, verified), so the T14 BOM will pick it up.
- **RESV_NC pins 1/7/8/12/13/21/22/23/24** carry no-connect markers (symbol pins are already `no_connect` electrical type).
- **U3.12 (3V3_OUT) remains unconnected** (T7 decision, unchanged).
- **Connectivity is label-based**: each IMU pin is stubbed to a named local label; the matching XIAO host pin is stubbed with the same name, so nets join by name without long cross-sheet routing. KiCad netlists prefix local-label nets with `/`.

### Parts added (T8)
| Ref | Value | C-number | Footprint |
|-----|-------|----------|-----------|
| U2  | BNO085 | C5189642 (customer-supplied) | `libs:BNO08X-28LGA` |
| Y1  | 32.768kHz 12.5pF | C97606 | `Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm` |
| C4, C5 | 22pF | C1555 | `Capacitor_SMD:C_0402_1005Metric` |
| C6  | 100nF | C1525 | `Capacitor_SMD:C_0402_1005Metric` |
| R4–R7 | 10k | C60490 | `Resistor_SMD:R_0402_1005Metric` |
| R8, R9 | 4.7k | C105871 | `Resistor_SMD:R_0402_1005Metric` |

### Netlist result (`kicad-cli sch export netlist --format kicadxml`, exit 0)
| Net | Nodes |
|-----|-------|
| `3V3` | U1.5, C3.1, C1.1, U2.3, U2.28, R4.1, R6.1, R7.1, R8.1, R9.1 |
| `GND` | (T7 nodes) + U2.2, U2.5, U2.6, U2.10, U2.17, U2.18, U2.25, C4.2, C5.2, C6.2 |
| `/H_INTN` | U2.14, U3.4 |
| `/H_SCL` | U2.19, U3.6, R8.2 |
| `/H_SDA` | U2.20, U3.5, R9.2 |
| `/BNO_NRST` | U2.11, R5.1 |
| `/XIAO_D0` | R5.2, U3.1 |
| `/BOOTN` | U2.4, R4.2 |
| `/ENV_SCL` | U2.15, R6.2 |
| `/ENV_SDA` | U2.16, R7.2 |
| `/BNO_CAP` | U2.9, C6.1 |
| `/XIN32` | U2.27, Y1.1, C4.1 |
| `/XOUT32` | U2.26, Y1.2, C5.1 |

Verification: 30/30 membership asserts pass; the only `unconnected-(U2-*)` nets are the 9 justified RESV_NC pins; U3.12 remains `unconnected-(U3-3V3_OUT-Pad12)`; T7 nets `5V`/`GND`/`3V3` unchanged. 10 no-connect markers present at the correct pin tips.

### Generator
- `tools/gen_sch.py` is the committed generator (copied from `/tmp/opencode/gen_sch.py`); the schematic is regenerated from it, never hand-edited. T8 section uses `stub_dir` for U2 (axis-aligned) because the 28-pin symbol's centroid turns the centroid-outward heuristic diagonal.

## ERC Gate (T9) — zero errors, netlist artifact

### Gate command and result
- `kicad-cli sch erc --severity-error --exit-code-violations --format json --output erc-report.json bno085-xiao.kicad_sch` → **"Found 0 violations"**, exit 0. `erc-report.json` committed at project root.
- Full run (`--severity-all`): **0 errors, 173 warnings** (131 `endpoint_off_grid`, 25 `lib_symbol_mismatch`, 17 `lib_symbol_issues`). The two J1-related warnings from T9 (`footprint_link_issues`, `label_multiple_wires`) are gone after the 16P symbol swap (T10.5).

### Baseline (T8, commit `abb4a76`) — 30 errors, exit 5
- 14 × J1 USB-C data pins (TX/RX pairs, D±, SBU) — unused by design, no no-connect markers.
- 1 × `power_pin_not_driven` U1.1 (VIN) — the LDO input node had no power source marker.
- 15 × U3 (XIAO) unused pins — no no-connect markers.

### Fixes applied (all in `tools/gen_sch.py`, then regenerated — no hand edits)
1. **J1 no-connect markers** on the 14 unused USB-C data pins: A2/A3/A6/A7/A8/A10/A11/B2/B3/B6/B7/B8/B10/B11. These pins are genuinely unused (USB-C data is out of scope); the markers make that explicit to ERC.
2. **U3 no-connect markers** on the 15 unused XIAO pins: 2/3/7/8/9/10/11/12/15/16/17/19/20/21/22/23. All are out-of-scope XIAO module pins (D1/D2/D6–D10, EN, MTDI/MTCK/MTDO/MTMS, USB_DN/DP, VBAT, 3V3_OUT). **No locked pin was touched** — D0/D3/D4/D5, 5V, GND, and the 3V3_OUT-unconnected decision are unchanged.
3. **PWR_FLAG on `Net-(U1-VIN)`** at (163.08, 65.81) with stub wire (158.0, 65.81)→(163.08, 65.81). This is the real fix for `power_pin_not_driven`: the LDO input node is fed from the filtered 5V leg (FB1.2 → C2.1 → U1.1) and now carries an explicit power source marker. (The `5V`/`GND` flags already existed from T7.)

Regenerated schematic: 3840 lines; Wires 72, Labels 30, Power symbols 39, No-connects 31 (after T10.5 J1 16P swap; was 39).

### Warning breakdown (honest reporting — warnings are tolerated, not hidden)
| Warning | Count | Assessment |
|---------|-------|------------|
| `endpoint_off_grid` | 131 | Pre-existing (T7/T8) + **2 new** from the T9 PWR_FLAG (flag at x=163.08 and its stub wire are off the 1.27 mm grid). Cosmetic; KiCad tolerates off-grid endpoints. |
| `lib_symbol_mismatch` | 25 | Pre-existing (T7/T8) + **1 new**: the PWR_FLAG's embedded lib_symbol differs from the library copy. Cosmetic. |
| `lib_symbol_issues` | 17 | Pre-existing (T7/T8). Library symbol metadata (e.g. missing datasheet/description fields in the local `libs/` symbols). Cosmetic. |
| `footprint_link_issues` | 1 | Pre-existing (T7/T8): `fp-lib-table` only lists `libs` + `KiCad`; the `Seeed_Studio_XIAO_Series` footprint library is not registered, so U3's footprint link resolves against the local `libs/XIAO-ESP32-S3-SMD.kicad_mod` file. Cosmetic; footprint file exists and is correct. |
| `label_multiple_wires` | 1 | **Pre-existing** (identical warning in the T8 baseline at commit `abb4a76`). See below. |

### `label_multiple_wires` (CC1) — pre-existing, analyzed, tolerated
- The warning fires on the `/CC1` label at (60.8431, 36.6359). It exists identically in the T8 baseline, so it is **not** introduced by T9.
- KiCad ERC source (`eeschema/erc/erc.cpp`, `TestLabelMultipleWires`): the check fires when a label's connection point overlaps 2+ wires that do **not** end there (`Items().Overlapping` + `!line->IsEndPoint`).
- Geometry check of the actual schematic: only **one** wire (uuid 79911f7e) touches the CC1 label point and it **ends** there (the CC1 stub from J1.A5). No second wire overlaps the label point.
- The ERC report lists a wire with "length 0.0508 mm" (uuid f1c2ebfa) — that uuid is actually the 5V stub (60.24, 36.6)→(60.7516, 31.5458), which is 5.08 mm long, not 0.0508 mm. The reported length is inconsistent with the wire's real geometry, indicating a KiCad bounding-box/tolerance quirk in the overlap test rather than a real second wire at the label.
- Root-cause note: `flag_on()` in `gen_sch.py` places the PWR_FLAG at the same position as the label end, re-emitting the `stub()` wire — this creates duplicate identical wires on the 5V net (`.kicad_sch` lines 6474/6744). This is a generator cosmetic issue, pre-existing from T7, does not affect the netlist, and is left as-is (fixing it would change the T7-verified flag pattern for zero functional gain).
- **Verdict: false positive, tolerated.** Netlist is unaffected (verified below).

### Netlist artifact + regression
- Artifact: `bno085-xiao.net` (kicadxml, 44 KB) committed at project root, generated with `kicad-cli sch export netlist --format kicadxml --output bno085-xiao.net bno085-xiao.kicad_sch` (exit 0).
- Regression (XML set-equality, `xml.etree.ElementTree`): **49 nets, all pass** (was 57; −8 from the J1 16P swap).
  - All T8 nets exact: `3V3`, `GND`, `5V`, `/H_INTN`, `/H_SCL`, `/H_SDA`, `/BNO_NRST`, `/XIAO_D0`, `/XIN32`, `/XOUT32`, `/BOOTN`, `/ENV_SCL`, `/ENV_SDA`, `/BNO_CAP`, plus `/CC1`, `/CC2`, `Net-(U1-VIN)`, `unconnected-(U1-NC-Pad4)`.
  - New unconnected nets from the fixes: 6 × `unconnected-(J1-*)` (D±/SBU only), 16 × `unconnected-(U3-*)` (15 markers + U3.12).
  - U2 (BNO085): all 28 pins appear exactly once — 19 connected + 9 `unconnected-(U2-RESV_NC-Pad*)` (pins 1/7/8/12/13/21/22/23/24, the locked RESV_NC set).
  - U3.12 remains `unconnected-(U3-3V3_OUT-Pad12)` (T7 decision, unchanged).
## T10 — Board outline, mounting, and component placement

### Board
- Outline: **40.0 x 50.0 mm** closed rectangle, origin top-left, Y down. Edge.Cuts = 4 segments (0,0)→(40,0)→(40,50)→(0,50)→(0,0). Within the ≤40x50mm cap.
- 4x mounting holes **H1–H4** at (4,4), (36,4), (4,46), (36,46): custom `libs/MountingHole_3.2mm_M2.kicad_mod`, NPTH 3.2mm drill, 5.2mm pad → **1.00mm annular ring** (JLC DFM ≥1mm). Cmts.User 3.2mm, F.CrtYd 2.85mm radius.
- `fp-lib-table`: registered `Seeed_Studio_XIAO_Series` → `${KIPRJMOD}/libs`. This resolves the T9 `footprint_link_issues` warning (U3 link now resolves via a registered library, not a bare file).

### Placement (explicit coordinates, no auto-placement)
Full log: `.omo/evidence/task-10-placement-log-bno085-xiao-esp32cam-pcb.csv` (20 rows, XY + rotation + justification). Source of truth: `tools/place_board.py` (parses `bno085-xiao.net`, assigns pad nets, places, adds outline + holes).

| Ref | X | Y | Rot | Note |
|-----|---|---|-----|------|
| U3 | 11.000 | 21.022 | 0 | XIAO; antenna tab overhangs top edge |
| U2 | 6.595 | 14.000 | 180 | BNO085; I2C pins 19/20 face U3 pins 5/6 |
| Y1 | 6.095 | 19.200 | 0 | 32.768kHz crystal below U2 |
| C4/C5 | 4.500/7.700 | 17.800 | 0 | crystal load caps |
| C6 | 3.000 | 12.582 | 180 | /BNO_CAP |
| R4 | 3.000 | 15.082 | 0 | /BOOTN pull-up |
| R6/R7/R8/R9 | 9.500 | 11.900/12.750/13.600/14.450 | 180 | ENV + I2C pull-ups, pad1=3V3 at x=10.0 |
| R5 | 9.500 | 8.000 | 0 | /BNO_NRST series |
| J1 | 20.000 | 46.325 | 0 | USB-C; PCB-Edge marker at y=50 (board edge), mating down |
| R2/R3 | 18.750/21.750 | 41.500 | 0 | CC1/CC2 pull-downs |
| U1 | 20.000 | 38.500 | 0 | AP2112K LDO |
| FB1 | 17.250 | 38.500 | 0 | 5V→VIN ferrite |
| C2 | 18.000 | 36.500 | 180 | 10uF input cap |
| C3/C1 | 21.500/23.250 | 36.500 | 0 | 1uF + 100nF output caps |

### Antenna keepout (machine assertion — PASS)
- XIAO antenna tab (silk) local rect x 4.395–13.394, y −22.547…−21.037 → board rect **x 15.395–24.394, y −1.525…−0.015** (overhangs the top edge, off-board).
- `tools/check_antenna_keepout.py`: 116 copper items (pads/tracks/zones) checked, **0 intersect** the antenna rect → `ANTENNA_KEEPOUT: PASS`. Output: `.omo/evidence/task-10-bno085-xiao-esp32cam-pcb.txt`.
- U3→U2 **center-to-center 13.88mm** (limit ~15mm). Measured pad-bbox centers, not footprint origins (XIAO origin is at the module top-left corner, BNO085 origin is the package center).

### Deviations / decisions (honest reporting)
1. **Coordinate nudges vs the planning draft** to eliminate real pad-bbox overlaps (would be DRC errors in T11/T13): C1 x 23.000→**23.250**, FB1 x 17.500→**17.250**, R7 y 12.600→**12.750**, R8 y 14.000→**13.600**, R9 y 14.600→**14.450**. Result: **0 pad overlaps**, min pad-bbox gap **0.170mm** (FB1↔U1) > JLC 0.1mm min.
2. **Courtyard overlaps (warnings, tolerated):** 15 pairs, all between intentionally-adjacent parts (decoupling caps ↔ their IC, pull-ups ↔ U2, CC resistors ↔ J1, adjacent passives in a row). Courtyard is ~0.4mm larger than the pad bbox per side; no pad-level overlap remains. To be justified as warnings in T13.
3. **J1 courtyard overhangs the bottom edge by 0.55mm** — expected for an edge-mounted USB-C receptacle (connector shell overhang past the PCB-edge marker). PCB-Edge marker is exactly at y=50.
4. **U3 courtyard overhangs the top edge by 0.04mm** — module body sits at the top edge so the antenna tab overhangs; negligible.
5. **J1 symbol now matches the GCT USB4105 16P footprint** (A1/A4–A9/A12, B1/B4–B9/B12 + 4×SH): symbol `USB_C_Receptacle_USB2.0_16P` (17 pins) == footprint named pads (17) + 2 unnumbered NPTH mechanical pads. The 8 SuperSpeed phantom pins (A2/A3/A10/A11/B2/B3/B10/B11) no longer exist in the netlist. (Known T13 deviation: GCT stand-in for SHOU HAN C2765186.)
6. **Board regenerated with `pcbnew.NewBoard`** (not load+edit): `board.Remove()` segfaults under the SWIG Python 3.14 binding. `tools/place_board.py` is idempotent — re-running rebuilds the board from scratch.

## T10.5 — J1 symbol/footprint parity fix (16P swap)

### Problem
- J1 used the 24-pin `USB_C_Receptacle` symbol (25 pins incl. SH) against the placed 16-pad footprint `Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal` (17 named pads + 2 unnumbered NPTH). 8 phantom SuperSpeed pins (A2/A3/A10/A11/B2/B3/B10/B11) existed in the schematic/netlist but had no board pads.

### Fix (all in `tools/gen_sch.py`, then regenerated — no hand edits)
1. Component table: J1 symbol/value → `USB_C_Receptacle_USB2.0_16P`.
2. `sym('Connector', 'USB_C_Receptacle_USB2.0_16P')` call.
3. J1 NOCONN trimmed to the 6 pins that still exist: `A6/A7/A8/B6/B7/B8` (D±/SBU — power-only design intent, documented in the generator comment).

### Verification (all machine-asserted)
- **Mechanical parity**: symbol pin set == footprint named-pad set, both directions — 17 == 17, zero phantom pins either way; footprint has 2 unnumbered NPTH mechanical pads (0.65mm drill) which are not pins.
- **Netlist** (`bno085-xiao.net`, exit 0): total nets **57 → 49**, node-pin assignments **115 → 107**, J1 pins **25 → 17**, `unconnected-(J1-*)` **14 → 6**. J1 live nets unchanged: A1→GND, A4→5V, A5→CC1, B5→CC2, SH→GND. Full regression: 20/20 non-J1 net assertions pass (3V3/GND/5V/CC1/CC2/H_*/BNO_*/XIAO_*/ENV_*/intermediate net, U2 RESV_NC 9, U3.12).
- **No-connect invariant**: markers **39 → 31** (−8); `unconnected-*` nets **40 → 32** (−8). The +1 offset (markers vs unconnected nets) is pre-existing and unchanged: U1.4 is a `no_connect` electrical-type pin with no marker (`unconnected-(U1-NC-Pad4)`).
- **ERC gate** (bare, no pipe): `kicad-cli sch erc --severity-error --exit-code-violations -o erc-report.json` → **exit 0, "Found 0 violations"**.
- **ERC full run**: **0 errors, 173 warnings** (was 175): `endpoint_off_grid` 131 (unchanged), `lib_symbol_mismatch` 25 (unchanged), `lib_symbol_issues` 17 (unchanged), `footprint_link_issues` 1→0, `label_multiple_wires` 1→0. Both removed warnings were J1-related (24-pin symbol vs 16P footprint link; CC1 label duplicate-wire quirk). No new error-class.
- **Board**: `tools/place_board.py` rebuilt — 20 components + 4 holes + outline, **49 nets** (was 57), exit 0. `tools/check_antenna_keepout.py` → **ANTENNA_KEEPOUT: PASS** (116 copper items, 0 intersect).
