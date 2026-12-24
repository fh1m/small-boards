# BNO085 I2C Bring-Up Probe (firmware/bringup)

A minimal **sanity probe** for the BNO085 on the `bno085-xiao-esp32cam-pcb`
carrier. It is a **design-time verification aid** — the board is not yet
fabricated, so this sketch cannot be hardware-tested today. The bar for this
task is: it compiles cleanly and every protocol constant is traceable to the
datasheet.

> **This is a probe, NOT application firmware.** It does no sensor fusion, no
> vision, no WiFi/BLE, no camera, no SD, no calibration, no OTA. It will not
> grow into application firmware. It lives **outside** the JLCPCB fab package.

---

## What it does

1. Brings up the **hardware I2C** peripheral on the XIAO ESP32-S3 at
   **400 kHz (Fast mode)**.
2. Probes I2C address **`0x4A`** first, then **`0x4B`**, and reports which one
   ACKs.
3. Sends an **SHTP Product ID request** (report `0xF9` on SHTP channel 2) to
   the ACKing address.
4. Reads the **Product ID response** (report `0xF8`), prints the raw packet
   bytes plus the decoded fields (reset cause, SW version, SW part number,
   SW build number, SW version patch).
5. Prints a clear **PASS / FAIL** line to USB serial.

---

## Hardware assumptions (netlist-verified)

| Signal | XIAO pin | GPIO | Net | Proof |
|---|---|---|---|---|
| I2C SDA | D4 | GPIO5 | `/H_SDA` | `{R9.2, U2.20, U3.5}` |
| I2C SCL | D5 | GPIO6 | `/H_SCL` | `{R8.2, U2.19, U3.6}` |

- BNO085 I2C address: **`0x4A`** — SA0 (pin 17) is tied to GND on this board.
- The BNO085 is powered from the carrier's own 3V3 LDO rail (AP2112K-3.3),
  **not** from the XIAO's 3V3 pin.
- The carrier has pull-ups on the host I2C lines (R8/R9).
- The environmental interface (ENV_SCL/ENV_SDA) is pulled up but has **no
  sensor attached**; the BNO08X polls it at reset regardless (datasheet
  §1.2.2 note 8). This probe does not touch the ENV interface.

## Wiring

The XIAO ESP32-S3 plugs directly into the carrier's edge connector. No
external wiring is required. Connect the XIAO to the host via USB-C for both
power and the serial console.

## Build

The `seeed:esp32` Arduino core (fqbn `seeed:esp32:seeed_xiao_esp32s3`) is
**discontinued**: its package index
`https://files.seeedstudio.com/arduino/package_seeed_index.json` returns
`403 AccessDenied`, no mirror exists, and Seeed's current wiki
([XIAO ESP32-S3 Getting Started](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/))
directs users to the Espressif core. The Espressif core ships the same board
as `esp32:esp32:XIAO_ESP32S3` (identical ESP32-S3, identical GPIO5/GPIO6
wiring), so the probe is built with that fqbn instead.

```bash
# one-time: install arduino-cli + the Espressif ESP32 core
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR=$HOME/.local/bin sh
arduino-cli config add board_manager.additional_urls https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32

# build (from the repo root)
arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32S3 firmware/bringup

# upload (when hardware exists)
arduino-cli upload -p /dev/ttyACM0 --fqbn esp32:esp32:XIAO_ESP32S3 firmware/bringup
```

Expected result: `arduino-cli compile` exits 0 and prints
`Sketch uses ...` / `Global variables use ...` with no errors.

## Expected serial output (115200 baud)

```
=== BNO085 I2C bring-up probe ===
Board: XIAO ESP32-S3 (D4=GPIO5 SDA, D5=GPIO6 SCL)
Datasheet: CEVA BNO08X 1000-3927 v1.17 (see README)
I2C clock: 400000 Hz (Fast mode)
I2C probe 0x4A: ACK
  -> attempt 1: ch=2 len=20 report=0xF8
  Product ID response (raw 20 bytes):
  14 00 02 00 F8 01 01 00 85 00 00 00 2A 00 00 00
  00 00 00 00
  Reset cause:      1
  SW version:       1.0 (patch 0)
  SW part number:   0x00000085 (133)
  SW build number:  0x0000002A (42)
  PASS: 0x4A ACK + valid SHTP Product ID response (report 0xF8)
I2C probe 0x4B: no ACK
  -> skipping SHTP (no device at 0x4B)
=== probe complete ===
```

Notes on the expected shape:

- **`0x4A` must ACK** (SA0 = GND). `0x4B` is expected to **not** ACK.
- The first read(s) may return the SHTP **advertisement packet** (channel 0)
  or the SH-2 init message (channel 2) instead of the Product ID response —
  the probe discards non-`0xF8` packets and retries (datasheet §5.2.1).
- The **SW part number** field is what identifies the part. A genuine BNO085
  should report `0x85` (133); the exact expected value is defined in the
  SH-2 Reference Manual (CEVA 1000-3625, datasheet reference [1]) — verify
  against that document at implementation time. The probe's PASS/FAIL does
  **not** depend on this value; it depends on `0x4A` ACKing and a valid
  `0xF8` response arriving.
- The raw byte dump above is illustrative; the actual SW version/build
  numbers will differ per BNO085 firmware image.

## Datasheet citations (CEVA BNO08X Datasheet, 1000-3927 v1.17)

Every protocol constant in the sketch is taken from the datasheet. Local
copy: `/tmp/opencode/BNO080_085-Datasheet.pdf` (text extraction:
`/tmp/opencode/BNO080_085.txt`).

| Constant | Value | Datasheet section / figure |
|---|---|---|
| I2C 7-bit address `0x4A` / `0x4B` | SA0 selects low bit | §1.2.2, Figure 1-12 |
| I2C Fast mode 400 kHz | `400000` | §1.2.2, §1.2.2.1, §6.5.1 (Table 6-4: SCL 400 kHz) |
| Host **must** support clock stretching | — | §1.2.2.2 ("The master device MUST support clock stretching") |
| BNO085 stretches clock when polled with no data | — | §1.2.2.2 |
| SHTP header layout (4 bytes: Length LSB, Length MSB, Channel, SeqNum) | — | §1.3.1, Figure 1-26 |
| Length field: bits 14:0 = total bytes (header + cargo), bit 15 = continuation | `0x7FFF` mask | §1.3.1 (Length description) |
| Channel 2 = sensor hub control channel | `2` | §1.3.1 (channel list) |
| Product ID Request report ID | `0xF9` | §1.3.2, Figure 1-28; Figure 1-30 command table |
| Product ID Request byte 1 = reserved | `0x00` | §1.3.2, Figure 1-28 |
| Product ID Response report ID | `0xF8` | §1.3.2, Figure 1-29; Figure 1-30 command table |
| Response: byte 1 Reset Cause, bytes 2–3 SW Version Major/Minor, bytes 4–7 SW Part Number (LSB first), bytes 8–11 SW Build Number (LSB first), bytes 12–13 SW Version Patch (LSB first), bytes 14–15 Reserved | offsets 0–15 | §1.3.2, Figure 1-29 |
| Multi-byte words little-endian | — | §1.2.2.2 |
| Initial SHTP advertisement packet after reset | — | §5.2.1 |

References used by the datasheet: [1] CEVA 1000-3625 SH-2 Reference Manual,
[2] CEVA 1000-3535 Sensor Hub Transfer Protocol, [4] NXP I2C-bus
specification (UM10204).

## Bring-up risks (recorded, not mitigated here)

- **ESP32-S3 + BNO08x I2C advisory**: there is a known advisory that BNO08x
  I2C can misbehave with the ESP32-S3. Mitigations recorded in
  `design-notes.md` are hardware I2C + short traces + clock-stretch-capable
  hardware I2C, with a documented SPI fallback (D8–D10, PS=11, mode 3,
  ≤3 MHz) that is **not** pre-wired on this board. This probe uses the
  hardware I2C peripheral and a 50 ms transaction timeout
  (`Wire.setTimeOut(50)`) so a clock-stretching BNO085 cannot hang the bus
  indefinitely.
- **Clock stretching**: the BNO08X requires the host to support clock
  stretching (§1.2.2.2). The ESP32-S3 hardware I2C supports it; the timeout
  bounds it.
- **No hardware yet**: the board is not fabricated. This sketch is a
  compile-verified design-time aid; a live run is a post-fab task.

## Scope guard

- `firmware/` is **not** part of the JLCPCB fab package (produced from the
  schematic/PCB in T14). Nothing in this directory is referenced by the fab
  tooling.
- This probe does **not** implement: fusion, UART-RVC/SPI transport,
  WiFi/BLE, camera, SD, display, calibration, or OTA.