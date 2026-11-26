"""
Reference Example: MPU-6050 (QFN-24) Single-Layer Pressure-Activation SVG
Demonstrates the canonical layout style:
  - Left column: 4 external clip/header pads (2.5 x 1.5 mm, 2.54 mm pitch)
  - Right side: QFN-24 (0.20 x 0.55 mm pads, 0.50 mm pitch) + 3x 0603 capacitors
  - Orthogonal Manhattan routing: 0.20 mm signal traces, 0.60 mm power trunks
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from circuit_builder import CircuitBoard


def build_mpu6050_patch(output_svg: str = "mpu6050_pressure_rect_1to1.svg"):
    board = CircuitBoard(
        width_mm=28.0,
        height_mm=14.0,
        title="1:1 MPU-6050 QFN-24 Single-Layer Pressure-Activated LM-TPU Circuit",
    )

    # 1. Left external clip pads (top to bottom: SCL, SDA, 3V3, GND)
    j1 = board.add_clip_pads(
        x_center=2.50,
        y_first=2.20,
        pin_nets=["SCL", "SDA", "3V3", "GND"],
        pitch=2.54,
        pad_w=2.50,
        pad_h=1.50,
        prefix="J1",
    )

    # 2. MPU-6050 QFN-24 (Top view, centered at x=19.50, y=6.50)
    # Active pins:
    #   Pin 23 (top): SCL    | Pin 24 (top): SDA
    #   Pin 13 (right): VDD  | Pin 8 (bottom): VLOGIC (tied to 3V3)
    #   Pin 18 (right): GND  | Pin 9 (bottom): AD0 (tied to GND) | Pin 11 (bottom): FSYNC (GND)
    #   Pin 20 (top): CPOUT  | Pin 10 (bottom): REGOUT
    u1_nets = {
        8: "3V3",
        9: "GND",
        10: "REGOUT",
        11: "GND",
        13: "3V3",
        18: "GND",
        20: "CPOUT",
        23: "SCL",
        24: "SDA",
    }
    u1 = board.add_qfn24(cx=19.50, cy=6.50, pin_nets=u1_nets, prefix="U1")

    # 3. Three 0603 capacitors around the chip
    # C_CP (2.2nF): top-right between CPOUT (left) and GND (right)
    c_cp = board.add_0603(cx=24.40, cy=2.40, net1="CPOUT", net2="GND", orientation="H", prefix="C_CP", value="2.2 nF")
    # C_VDD (0.1uF): right side, vertical, between GND (top) and 3V3 (bottom)
    c_vdd = board.add_0603(cx=24.00, cy=6.80, net1="GND", net2="3V3", orientation="V", prefix="C_VDD", value="100 nF")
    # C_REG (0.1uF): bottom below chip between REGOUT (left) and GND (right)
    c_reg = board.add_0603(cx=21.20, cy=10.60, net1="REGOUT", net2="GND", orientation="H", prefix="C_REG", value="100 nF")

    # 4. Orthogonal Routing
    W_SIG = 0.20  # 200 um signal trace
    W_PWR = 0.60  # 600 um power trunk

    # SCL: J1_P1 -> U1 Pin 23
    board.route_ortho("SCL", [j1[1], (u1[23][0], j1[1][1]), u1[23]], W_SIG, prefix="SCL")

    # SDA: J1_P2 -> jog up -> U1 Pin 24
    board.route_ortho(
        "SDA",
        [j1[2], (16.80, j1[2][1]), (16.80, 3.60), (u1[24][0], 3.60), u1[24]],
        W_SIG,
        prefix="SDA",
    )

    # CPOUT: U1 Pin 20 -> C_CP p1
    board.route_ortho("CPOUT", [u1[20], (u1[20][0], c_cp["p1"][1]), c_cp["p1"]], W_SIG, prefix="CPOUT")

    # REGOUT: U1 Pin 10 -> C_REG p1
    board.route_ortho(
        "REGOUT",
        [u1[10], (u1[10][0], c_reg["p1"][1]), c_reg["p1"]],
        W_SIG,
        prefix="REGOUT",
    )

    # 3V3: J1_P3 (wide trunk) -> Pin 8 (VLOGIC) -> through chip belly -> Pin 13 (VDD) -> C_VDD p2
    board.route_ortho("3V3", [j1[3], (16.50, j1[3][1])], W_PWR, prefix="VDD_TRUNK")
    board.route_ortho(
        "3V3",
        [(16.50, j1[3][1]), (16.50, 9.10), (u1[8][0], 9.10), u1[8]],
        W_SIG,
        prefix="VDD_P8",
    )
    board.route_ortho(
        "3V3",
        [u1[8], (u1[8][0], u1[13][1]), u1[13], (c_vdd["p2"][0], u1[13][1]), c_vdd["p2"]],
        W_SIG,
        prefix="VDD_P13",
    )

    # GND: J1_P4 (wide trunk) -> bottom bus y=12.50 -> right bus x=25.60 -> up to C_CP p2
    board.route_ortho(
        "GND",
        [j1[4], (16.50, j1[4][1]), (16.50, 12.50), (25.60, 12.50), (25.60, c_cp["p2"][1]), c_cp["p2"]],
        W_PWR,
        prefix="GND_TRUNK",
    )
    # Connect C_VDD p1 (top pad) to right GND bus & U1 Pin 18 (GND)
    board.route_ortho("GND", [u1[18], (c_vdd["p1"][0], u1[18][1]), c_vdd["p1"], (25.60, c_vdd["p1"][1])], W_SIG, prefix="GND_P18")
    # Connect C_REG p2 -> bottom GND bus
    board.route_ortho("GND", [c_reg["p2"], (c_reg["p2"][0], 12.50)], W_SIG, prefix="GND_CREG")
    # Connect U1 Pin 9 (AD0) -> bottom GND bus
    board.route_ortho("GND", [u1[9], (u1[9][0], 12.50)], W_SIG, prefix="GND_P9")
    # Connect U1 Pin 11 (FSYNC) -> C_REG p2
    board.route_ortho("GND", [u1[11], (u1[11][0], 9.50), (c_reg["p2"][0], 9.50), c_reg["p2"]], W_SIG, prefix="GND_P11")

    report = board.export_svg(
        output_svg,
        comments=[
            "Top view (Pin 1 at top of left edge). All units in mm (1:1).",
            "J1 (Left, top->bottom): P1=SCL, P2=SDA, P3=3V3, P4=GND.",
            "Signal width=0.20mm, Power trunk=0.60mm, 0603 pads=0.80x0.80mm.",
        ],
        min_clearance=0.25,
    )
    board.export_assembly_preview(os.path.splitext(output_svg)[0] + "_assembly.svg")
    print("DRC PASSED:", report)


if __name__ == "__main__":
    build_mpu6050_patch()
