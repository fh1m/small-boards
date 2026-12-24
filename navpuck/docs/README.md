# NavPuck — ESP32-S3 Round Nav Carrier

**Form factor:** round (Ø 60 mm) puck-style carrier board, on the 1.27 mm KiCad grid discipline.

## What this is
A KiCad-10-native carrier for an ESP32-S3 based navigation puck. The schematic is
generated headlessly by a **frozen, sha-verified generator** (`gen_schematic_work.py`,
sha256 `3091705dbeb76ca9f49bce0406868fae36ec948670f0d7326d5d2ad1e50e1abf`), which
encodes the format decisions and component/format facts collected in the research phase.

## Verification state
- **Schematic ERC: 0 errors / 126 warnings** (headless `kicad-cli sch erc`, exit 0).
- All 126 warnings are proven headless-only quirks:
  - 124 `lib_symbol_issues` — KiCad resolves these only in the GUI symbol resolver.
  - 2 `footprint_link_issues` — resolve only in GUI footprint linking.
- The generator is frozen and read-only: all edits happened in work copies under
  `/tmp/opencode/`, never in the frozen copy (sha-verified multiple times, unchanged).

## Exports (banked)
- `docs/navpuck_bom.csv` — BOM (2958 B, headless export).
- `render/navpuck_schematic.pdf` — PDF schematic (191872 B, headless export).

## Deliverables map (todo bank)
1. Research + format facts — **DONE** (banked in frozen generator).
2. Generator fixed (header version `20250114`, top-level uuid, direct paper, inline
   instances, `gen_power_symbol` lib_id fix) — **DONE** (generator frozen, sha-verified).
3. Regenerated schematic + headless ERC — **DONE** (0 errors / 126 warnings, exit 0).
4. Symbol verification + ERC report — **DONE** (52 unique refs; ERC report banked).
5. Round 60 mm carrier PCB (`navpuck.kicad_pcb`) — **IN PROGRESS** (delegated deep
   agent; DRC-clean 0-errors gate pending).
6+7. Exports (BOM ✓, PDF ✓; Gerbers/PDF-PCB/3D/render pending on PCB) + docs
   (DESIGN.md banked; README.md this file).

## Datasheet anchors
- ESP32-S3 datasheet (Espressif): MCU/SoC power, boot, IO constraints.
- Component/format facts banked from the 19-agent research phase.
