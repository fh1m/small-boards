#!/usr/bin/env python3
"""T11: route bno085-xiao-esp32cam-pcb to zero DRC violations.

Loads the placed board (pcbnew.LoadBoard - NOT NewBoard, which creates an
empty board), nudges R8/R9 to clear the U2.18 3V3 exit, adds all signal and
power tracks + vias, adds GND zones on F.Cu and B.Cu, and saves.

Route geometry was re-derived from the actual board pad dump (several
coordinates in earlier plans were wrong). All clearances >= 0.127mm.
"""
import sys

import pcbnew

# SWIG Python 3.14 iterator fix
pcbnew.SwigPyIterator.next = lambda self: self.__next__()

PROJ = str(__import__("pathlib").Path(__file__).resolve().parents[1])
BOARD = f"{PROJ}/bno085-xiao.kicad_pcb"

F_CU = pcbnew.F_Cu
B_CU = pcbnew.B_Cu


def mm(v):
    return int(round(v * 1e6))


# placement nudges: ref -> (x_mm, y_mm)
# R8/R9 move down to clear the U2.18 3V3 exit corridor (y=13.3, x=8.155..10.01)
# and keep R8.2 pad (13.500..14.140) clear of R9.2 pad (14.330..14.970).
NUDGES = {
    "R8": (9.500, 13.820),
    "R9": (9.500, 14.650),
}

# routes: net -> list of (layer, width_mm, [(x_mm, y_mm), ...])
# each polyline becomes consecutive PCB_TRACK segments on that layer.
ROUTES = {
    "3V3": [
        # trunk: right column of R6/R7/R8/R9 (x=10.01) down to y=34.9, then to U1.5
        (F_CU, 0.508, [(10.010, 11.900), (10.010, 34.900)]),
        (F_CU, 0.508, [(10.010, 34.900), (21.137, 34.900)]),
        (F_CU, 0.508, [(21.137, 34.900), (21.137, 37.550)]),  # U1.5
        # C1.1 branch (C3.1 at (21.020,36.5) sits on the trunk)
        (F_CU, 0.508, [(21.137, 37.550), (21.137, 37.200)]),
        (F_CU, 0.508, [(21.137, 37.200), (22.770, 37.200)]),
        (F_CU, 0.508, [(22.770, 37.200), (22.770, 36.500)]),  # C1.1
        # left rail: y=21.7 from trunk to x=1.8, down to R4.1
        (F_CU, 0.508, [(1.800, 21.700), (10.010, 21.700)]),
        (F_CU, 0.508, [(1.800, 21.700), (1.800, 15.082)]),
        (F_CU, 0.254, [(1.800, 15.082), (2.490, 15.082)]),  # R4.1
        # U2.28 (5.845,16.315) and U2.3 (5.035,15.250)
        (F_CU, 0.254, [(1.800, 16.800), (5.845, 16.800)]),
        (F_CU, 0.254, [(5.845, 16.800), (5.845, 16.315)]),  # U2.28
        (F_CU, 0.254, [(4.150, 16.800), (4.150, 15.250)]),
        (F_CU, 0.254, [(4.150, 15.250), (5.035, 15.250)]),  # U2.3
        # U2.18 3V3 exit (requires R8/R9 nudge)
        (F_CU, 0.127, [(8.155, 13.300), (10.010, 13.300)]),  # U2.18
    ],
    "/ENV_SCL": [
        (F_CU, 0.254, [(8.990, 11.900), (8.990, 11.750)]),  # R6.2
        (F_CU, 0.254, [(8.990, 11.750), (8.155, 11.750)]),  # U2.15
    ],
    "/ENV_SDA": [
        (F_CU, 0.127, [(8.990, 12.750), (8.990, 12.420)]),  # R7.2
        (F_CU, 0.127, [(8.990, 12.420), (8.155, 12.420)]),
        (F_CU, 0.127, [(8.155, 12.420), (8.155, 12.250)]),  # U2.16
    ],
    "/H_SCL": [
        (F_CU, 0.127, [(8.990, 13.820), (8.990, 13.750)]),  # R8.2
        (F_CU, 0.127, [(8.990, 13.750), (8.155, 13.750)]),  # U2.19
    ],
    "/H_SDA": [
        # R9.2 -> U2.20
        (F_CU, 0.127, [(8.990, 14.650), (8.990, 14.350)]),  # R9.2
        (F_CU, 0.127, [(8.990, 14.350), (8.155, 14.350)]),
        (F_CU, 0.127, [(8.155, 14.350), (8.155, 14.250)]),  # U2.20
        # R9.2 -> via1 -> B.Cu -> via2 -> U3.5
        (F_CU, 0.127, [(8.990, 14.650), (8.990, 15.700)]),  # to via1
        (B_CU, 0.127, [(8.990, 15.700), (8.990, 13.500)]),  # from via1
        (B_CU, 0.127, [(8.990, 13.500), (11.835, 13.500)]),  # to via2
        (F_CU, 0.127, [(11.835, 13.500), (11.835, 13.062)]),  # U3.5
    ],
    "/XIN32": [
        (F_CU, 0.254, [(7.345, 19.200), (7.345, 21.100)]),  # Y1.1
        (F_CU, 0.254, [(7.345, 21.100), (3.000, 21.100)]),
        (F_CU, 0.254, [(3.000, 21.100), (3.000, 17.200)]),
        (F_CU, 0.254, [(3.000, 17.800), (4.020, 17.800)]),  # C4.1 stub
        (F_CU, 0.127, [(3.000, 17.200), (6.345, 17.200)]),
        (F_CU, 0.127, [(6.345, 17.200), (6.345, 16.315)]),  # U2.27
    ],
    "/XOUT32": [
        (F_CU, 0.127, [(4.845, 19.200), (4.845, 20.500)]),  # Y1.2
        (F_CU, 0.127, [(4.845, 20.500), (6.650, 20.500)]),
        (F_CU, 0.127, [(6.650, 20.500), (6.650, 17.800)]),
        (F_CU, 0.127, [(6.650, 17.800), (7.220, 17.800)]),  # C5.1
        (F_CU, 0.127, [(7.220, 17.800), (7.220, 16.800)]),
        (F_CU, 0.127, [(7.220, 16.800), (6.845, 16.800)]),
        (F_CU, 0.127, [(6.845, 16.800), (6.845, 16.315)]),  # U2.26
    ],
    "/BOOTN": [
        (F_CU, 0.127, [(3.510, 15.082), (3.510, 14.750)]),  # R4.2
        (F_CU, 0.127, [(3.510, 14.750), (5.035, 14.750)]),  # U2.4
    ],
    "/BNO_CAP": [
        (F_CU, 0.254, [(3.480, 12.582), (3.480, 12.320)]),  # C6.1
        (F_CU, 0.254, [(3.480, 12.320), (5.035, 12.320)]),
        (F_CU, 0.254, [(5.035, 12.320), (5.035, 12.250)]),  # U2.9
    ],
    "/BNO_NRST": [
        (F_CU, 0.254, [(5.845, 11.685), (5.845, 8.000)]),  # U2.11
        (F_CU, 0.254, [(5.845, 8.000), (8.990, 8.000)]),  # R5.1
    ],
    "/H_INTN": [
        (F_CU, 0.254, [(7.345, 11.685), (7.345, 10.250)]),  # U2.14
        (F_CU, 0.254, [(7.345, 10.250), (11.835, 10.250)]),  # U3.4 pad
    ],
    "/XIAO_D0": [
        (F_CU, 0.254, [(10.010, 8.000), (10.010, 2.902)]),  # R5.2
        (F_CU, 0.254, [(10.010, 2.902), (11.835, 2.902)]),  # U3.1
    ],
    "/CC1": [
        (F_CU, 0.254, [(18.240, 41.500), (18.700, 41.500)]),  # R2.1
        (F_CU, 0.254, [(18.700, 41.500), (18.700, 42.645)]),  # J1.A5
    ],
    "/CC2": [
        (F_CU, 0.254, [(21.240, 41.500), (21.700, 41.500)]),  # R3.1
        (F_CU, 0.254, [(21.700, 41.500), (21.700, 42.645)]),  # J1.B5
    ],
    "5V": [
        # J1.A4/B9 stub up to the y=40.3 rail
        (F_CU, 0.254, [(17.500, 42.645), (17.500, 40.300)]),
        # J1.A9/B4 stub down to the y=44.8 bus
        (F_CU, 0.254, [(22.200, 42.645), (22.200, 44.800)]),
        # bus + riser to FB1.1
        (F_CU, 0.635, [(22.200, 44.800), (14.700, 44.800)]),
        (F_CU, 0.635, [(14.700, 44.800), (14.700, 38.500)]),
        (F_CU, 0.635, [(14.700, 38.500), (16.765, 38.500)]),  # FB1.1
        # FB1.1 down to the y=40.3 rail, then to U1.3
        (F_CU, 0.635, [(16.765, 38.500), (16.765, 40.300)]),
        (F_CU, 0.635, [(16.765, 40.300), (18.863, 40.300)]),
        (F_CU, 0.635, [(18.863, 40.300), (18.863, 39.450)]),  # U1.3
        # 5V-XIAO: rail to x=26.1, up to y=2.902, into U3.14
        (F_CU, 0.635, [(18.863, 40.300), (26.100, 40.300)]),
        (F_CU, 0.635, [(26.100, 40.300), (26.100, 2.902)]),
        (F_CU, 0.635, [(26.100, 2.902), (28.000, 2.902)]),  # U3.14
    ],
    "Net-(U1-VIN)": [
        (F_CU, 0.254, [(17.735, 38.500), (17.735, 37.550)]),  # FB1.2
        (F_CU, 0.254, [(17.735, 37.550), (18.863, 37.550)]),  # U1.1
        (F_CU, 0.254, [(18.863, 37.550), (18.863, 36.500)]),  # C2.1
    ],
}

# vias: net -> list of (x_mm, y_mm); 0.6mm dia / 0.3mm drill
VIAS = {
    "/H_SDA": [(8.990, 15.700), (11.835, 13.500)],
}

# GND zones: (layer, clearance_mm) covering the full board outline
ZONES = [
    (F_CU, 0.2),
    (B_CU, 0.2),
]
OUTLINE = [(0, 0), (40, 0), (40, 50), (0, 50), (0, 0)]


def main():
    board = pcbnew.LoadBoard(BOARD)
    assert board is not None, f"failed to load {BOARD}"

    # 1. placement nudges
    for ref, (x, y) in NUDGES.items():
        fp = board.FindFootprintByReference(ref)
        assert fp is not None, f"footprint not found: {ref}"
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        print(f"nudged {ref} -> ({x:.3f}, {y:.3f})")

    # 2. tracks
    n_tracks = 0
    for net_name, polylines in ROUTES.items():
        net = board.FindNet(net_name)
        assert net is not None, f"net not found: {net_name}"
        for layer, width, pts in polylines:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
                tr.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
                tr.SetWidth(mm(width))
                tr.SetLayer(layer)
                tr.SetNetCode(net.GetNetCode())
                board.Add(tr)
                n_tracks += 1
    print(f"added {n_tracks} track segments")

    # 3. vias
    n_vias = 0
    for net_name, via_pts in VIAS.items():
        net = board.FindNet(net_name)
        assert net is not None, f"net not found: {net_name}"
        for (x, y) in via_pts:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
            via.SetDrill(mm(0.3))
            via.SetWidth(mm(0.6))
            via.SetLayerPair(F_CU, B_CU)
            via.SetNetCode(net.GetNetCode())
            board.Add(via)
            n_vias += 1
    print(f"added {n_vias} vias")

    # 4. GND zones
    gnd = board.FindNet("GND")
    assert gnd is not None, "GND net not found"
    for layer, clearance in ZONES:
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNetCode(gnd.GetNetCode())
        zone.SetLocalClearance(mm(clearance))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        outline = zone.Outline()
        outline.NewOutline()
        for (x, y) in OUTLINE:
            outline.Append(pcbnew.VECTOR2I(mm(x), mm(y)))
        board.Add(zone)
    print(f"added {len(ZONES)} GND zones")

    pcbnew.SaveBoard(BOARD, board)
    print(f"saved {BOARD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())