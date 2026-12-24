#!/usr/bin/env python3
"""T10: antenna keepout assertion for bno085-xiao-esp32cam-pcb.

Computes the XIAO antenna region rect from the placed U3 footprint (silk
antenna tab geometry transformed by position/rotation), then asserts that
zero copper items (pads, tracks, vias, zones) intersect it. Also prints the
U3->U2 center distance and the mounting-hole annular rings.
"""
import math
import sys

import pcbnew

# SWIG Python 3.14 iterator fix
pcbnew.SwigPyIterator.next = lambda self: self.__next__()

BOARD = str(__import__("pathlib").Path(__file__).resolve().parents[1]) + "/bno085-xiao.kicad_pcb"

# XIAO-ESP32-S3-SMD antenna tab (silk) in footprint-local mm
TAB_X0, TAB_X1 = 4.395, 13.394
TAB_Y0, TAB_Y1 = -22.547, -21.037  # Y0 = top (more negative)


def mm(v):
    return v * 1e6


def main():
    board = pcbnew.LoadBoard(BOARD)

    u3 = next((f for f in board.GetFootprints() if f.GetReference() == "U3"), None)
    assert u3 is not None, "U3 not found"
    pos = u3.GetPosition()
    rot = u3.GetOrientationDegrees()
    rad = math.radians(rot)
    c, s = math.cos(rad), math.sin(rad)

    def tf(x, y):
        # KiCad footprint transform: board = pos + RotatePoint(local, rot)
        return (pos.x / mm(1) + x * c - y * s, pos.y / mm(1) + x * s + y * c)

    corners = [tf(TAB_X0, TAB_Y0), tf(TAB_X1, TAB_Y0),
               tf(TAB_X1, TAB_Y1), tf(TAB_X0, TAB_Y1)]
    xs = [p[0] for p in corners]
    ys = [p[1] for p in corners]
    rect = (min(xs), min(ys), max(xs), max(ys))
    print(f"U3 pos ({pos.x/mm(1):.3f}, {pos.y/mm(1):.3f}) rot {rot:.0f}")
    print(f"antenna rect (mm): x {rect[0]:.3f}..{rect[2]:.3f}, "
          f"y {rect[1]:.3f}..{rect[3]:.3f}")

    # collect copper items
    copper = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            copper.append(("pad", fp.GetReference(), pad.GetNumber(),
                           pad.GetBoundingBox()))
    for tr in board.GetTracks():
        copper.append(("track", tr.GetStart(), tr.GetEnd(), tr.GetBoundingBox()))
    for zn in board.Zones():
        copper.append(("zone", zn.GetBoundingBox()))

    def intersects(bbox):
        x0 = bbox.GetLeft() / mm(1)
        x1 = bbox.GetRight() / mm(1)
        y0 = bbox.GetTop() / mm(1)
        y1 = bbox.GetBottom() / mm(1)
        return not (x1 < rect[0] or x0 > rect[2] or y1 < rect[1] or y0 > rect[3])

    hits = [c for c in copper if intersects(c[-1])]
    print(f"copper items checked: {len(copper)}, "
          f"intersecting antenna rect: {len(hits)}")
    for h in hits:
        print("  HIT:", h[:3])
    ok = len(hits) == 0
    print(f"ANTENNA_KEEPOUT: {'PASS' if ok else 'FAIL'}")

    # U3 -> U2 center distance (pad-bbox centers, not footprint origins:
    # XIAO origin is at module top-left, BNO08X origin is package center)
    def fp_center(fp):
        pads = list(fp.Pads())
        x0 = min(p.GetBoundingBox().GetLeft() for p in pads)
        x1 = max(p.GetBoundingBox().GetRight() for p in pads)
        y0 = min(p.GetBoundingBox().GetTop() for p in pads)
        y1 = max(p.GetBoundingBox().GetBottom() for p in pads)
        return ((x0 + x1) / 2, (y0 + y1) / 2)

    u2 = next((f for f in board.GetFootprints() if f.GetReference() == "U2"), None)
    c3 = fp_center(u3)
    c2 = fp_center(u2)
    dist = math.hypot(c3[0] - c2[0], c3[1] - c2[1]) / mm(1)
    print(f"U3 center ({c3[0]/mm(1):.3f}, {c3[1]/mm(1):.3f}) "
          f"U2 center ({c2[0]/mm(1):.3f}, {c2[1]/mm(1):.3f})")
    print(f"U3->U2 center distance: {dist:.2f} mm (limit 15mm)")

    # mounting hole annular rings
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        if fp.GetReference().startswith("H"):
            pad = list(fp.Pads())[0]
            sz = pad.GetSize()
            dr = pad.GetDrillSize()
            ring = (sz.x - dr.x) / 2 / mm(1)
            print(f"{fp.GetReference()} at ({fp.GetPosition().x/mm(1):.1f},"
                  f"{fp.GetPosition().y/mm(1):.1f}) pad {sz.x/mm(1):.1f}mm "
                  f"drill {dr.x/mm(1):.1f}mm ring {ring:.2f}mm")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())