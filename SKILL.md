---
name: lm-pressure-svg-circuit
description: Generate 1:1 real-millimeter single-layer flexible electronic circuit SVGs composed of closed solid-filled rectangles for liquid-metal mechanical pressure-activation and dispensing platforms. Use whenever the user asks to design, route, or generate an SVG circuit, sensor patch, pad layout, or chip breakout for pressure-activated liquid metal (EGaIn/GaInSn), electrospun TPU membranes, hatch-fill dispensing machines, or single-layer zero-crossing flexible circuits (such as QFN, LGA, OESIP, SOP, 0603 passives, or FPC interfaces).
---

# Liquid-Metal Pressure-Activation SVG Circuit Generator

Design and verify 1:1 physical-millimeter, single-layer, zero-crossing flexible circuit SVGs built exclusively from closed solid-filled `<rect>` primitives so dispensing and mechanical pressure-activation control software can automatically generate hatch-fill scan paths.

## When to Use

- Designing single-layer flexible circuits on liquid-metal/polymer (e.g. LM-TPU) substrates using mechanical pressure activation or localized spring-probe scanning.
- Converting chip pinouts (QFN-24, LGA-14, OESIP-14, SOP-8) and 0603 passives into 1:1 real-scale SVG layouts for dispensing/activation software import.
- Generating orthogonal Manhattan-style circuits with thin signal traces (200 um) and wide power rails (450-600 um) that pass automated connectivity and clearance DRC.

## Core Rule: Always Use the Builder Script

Never hand-write raw `<rect>` coordinates from scratch. Always write a short Python script that imports `scripts/circuit_builder.py` to place footprints, route orthogonal traces, run mandatory DRC verification, and export the 1:1 SVG. Refer to `examples/mpu6050_reference.py` for the canonical layout style.

## Process Parameters & Design Defaults

Mechanical pressure activation requires closed solid-filled areas (`fill="#000000" stroke="none"`) rather than single-line stroked paths, because control software fills each closed shape with reciprocating hatch lines.

### 1. Trace Width & Clearance Defaults

Derived from a typical `50 um` single-pass probe width at `25 um` stepover (50% overlap, ~7 passes for `200 um` width):

- **Fine-pitch signal traces & pads (0.50 mm pitch QFN/LGA)**: Width `0.20 mm` (200 um), preserving `0.30 mm` (300 um) clearance to prevent lateral liquid-metal squeeze-out bridging.
- **Standard-pitch signal traces (0.80 mm+ pitch)**: Width `0.25-0.30 mm`, minimum clearance `>= 0.30 mm`.
- **Power & pulse-current trunks (3V3, GND, VLED+, PGND)**: Width `0.45-0.60 mm` (1.5x to 3x signal width) to minimize trace resistance and transient voltage drop under stretching or LED pulses.
- **Topology**: Strictly single-layer and zero-crossing. Orthogonal (horizontal/vertical) Manhattan routing only. Routing a single fine trace through the center belly of a chip is allowed only when the package has no conflicting exposed thermal pad.

### 2. Standard Component Footprints (Built into `scripts/circuit_builder.py`)

- `add_qfn24()`: 4.0 x 4.0 mm QFN-24 (0.50 mm pitch, `0.20 x 0.55 mm` pads, `3.80 mm` opposite-row center span).
- `add_lga14()`: 2.5 x 3.0 mm LGA-14 (0.50 mm pitch, 4 pins on left/right, 3 pins on top/bottom).
- `add_oesip14()`: 5.6 x 3.3 mm OESIP-14 (MAX30102, 0.80 mm pitch, `1.20 x 0.44 mm` pads).
- `add_sop8()`: Standard SOIC-8 / SOP-8 (1.27 mm pitch, `1.40 x 0.60 mm` pads).
- `add_0603()`: 0603 passive (`0.80 x 0.80 mm` pads, `0.80 mm` inner gap).
- `add_clip_pads()`: External clip / 2.54 mm header pads (`2.50 x 1.50 mm`, `2.54 mm` pitch).
- `add_fpc_connector()`: 1.00 mm pitch FPC fingers (`0.50 x 3.00 mm`).
- **Unused / N.C. pins**: Keep as isolated mechanical anchor pads (`net=None`) to resist peeling under finger pressure or bending.

## Workflow Steps

1. **Confirm Inputs**: Identify the target IC package, pinout (top view), required passives, external interface (clip pads or FPC), and any custom probe width or trace width overrides.
2. **Draft Layout Script**: Import `CircuitBoard` from `scripts/circuit_builder.py` (modeled on `examples/mpu6050_reference.py`). Place external interface pads, IC footprint, and nearby 0603 passives, then connect nets using `route_ortho()`.
3. **Run Mandatory DRC Gate**: Call `board.export_svg(path, min_clearance=0.25)` (or `0.28` / `0.30`). The script automatically enforces:

   - **BFS Connectivity Check**: Every active net must form a single connected component (touching distance `<= 1e-6 mm`).
   - **Pairwise Clearance Check**: Every pair of rectangles on different nets (including isolated N.C. pads) must satisfy `distance >= min_clearance`. If DRC fails, adjust waypoints and re-run until zero violations remain.
   - **Exact Active Bounding Box**: Prints `W x H` in mm for 1:1 import verification.

4. **Deliver SVG & Process Guidance**: Provide the verified 1:1 SVG, a concise summary table (footprint dimensions, trace widths, DRC minimum clearance, exact active bounding box), and two hatch-fill reminders:

   - **Corner overlap handling**: If the activation software double-scans overlapping `<rect>` corners and double pressing is undesirable, open in Inkscape, select all (`Ctrl+A`), and run `Path -> Union` (`Ctrl++`) to merge touching rectangles into seamless polygons; otherwise keep corner overlap to reinforce bend-prone joints.
   - **Hatch stepover & direction**: Recommend stepover based on single-pass width (e.g. `50 um` probe -> `25 um` stepover at 50% overlap for ~7 passes across `200 um`) and scan parallel to the long axis of traces rather than oscillating perpendicularly across narrow lines.

## Assembly preview for hand placement

Deliver a net-coloured component-side preview alongside each fabrication SVG. For every capacitor, take the reference and capacitance with units from the design BOM or the selected datasheet circuit. Pass both when placing the footprint, for example `add_0603(..., prefix="C1", value="100 nF")`. Use resistance units for resistors. Show an unresolved value as 待确认 until the design value is known. For other two-pad footprints, call `board.label_part(ref, pad1_center, pad2_center, value, package)` with actual board coordinates.

After DRC passes, call `board.export_assembly_preview("design_assembly.svg")` on the board that holds placement metadata. If fabrication rectangles were merged or tiled into a new board, use the original placement board for this preview. Match each visible reference and value to its pad pair and the BOM. Give the user both files and identify the monochrome SVG as the DB100 input.

## Gotchas

- **Never output stroked lines**: Stroked paths fail to generate hatch-fill scan areas in pressure-activation software. All conductive elements must be `<rect>` with `fill="#000000" stroke="none"`.
- **SVG Y-axis points downward**: Always document top-view orientation and Pin 1 coordinates in SVG comments so chips are never mounted mirrored.
- **Porous membrane squeeze-out**: Never push clearance below `0.25 mm` on electrospun fibrous substrates unless the user explicitly overrides it for a higher-precision probe.
