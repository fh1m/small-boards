#!/usr/bin/env python3
"""T10: board outline + placement for bno085-xiao-esp32cam-pcb.

Loads the authoritative netlist (bno085-xiao.net), creates the 20 footprints
with pad nets, places them at the computed coordinates, adds the 40x50mm
Edge.Cuts outline and 4x MountingHole_3.2mm_M2 holes, and saves the board.
"""
import math
import sys
import xml.etree.ElementTree as ET

import pcbnew

# SWIG Python 3.14 iterator fix
pcbnew.SwigPyIterator.next = lambda self: self.__next__()

PROJ = str(__import__("pathlib").Path(__file__).resolve().parents[1])
NETLIST = f"{PROJ}/bno085-xiao.net"
BOARD = f"{PROJ}/bno085-xiao.kicad_pcb"
LIBS = f"{PROJ}/libs"
STOCK = "/usr/share/kicad/footprints"

# footprint link prefix -> library path
LIB_PATHS = {
    "Capacitor_SMD": f"{STOCK}/Capacitor_SMD.pretty",
    "Connector_USB": f"{STOCK}/Connector_USB.pretty",
    "Crystal": f"{STOCK}/Crystal.pretty",
    "Inductor_SMD": f"{STOCK}/Inductor_SMD.pretty",
    "Package_TO_SOT_SMD": f"{STOCK}/Package_TO_SOT_SMD.pretty",
    "Resistor_SMD": f"{STOCK}/Resistor_SMD.pretty",
    "libs": LIBS,
    "Seeed_Studio_XIAO_Series": LIBS,
}

# placement: ref -> (x_mm, y_mm, rot_deg)
PLACEMENT = {
    "U3": (11.000, 21.022, 0),
    "U2": (6.595, 14.000, 180),
    "Y1": (6.095, 19.200, 0),
    "C4": (4.500, 17.800, 0),
    "C5": (7.700, 17.800, 0),
    "C6": (3.000, 12.582, 180),
    "R4": (3.000, 15.082, 0),
    "R6": (9.500, 11.900, 180),
    "R7": (9.500, 12.750, 180),
    "R8": (9.500, 13.600, 180),
    "R9": (9.500, 14.450, 180),
    "R5": (9.500, 8.000, 0),
    "J1": (20.000, 46.325, 0),
    "R2": (18.750, 41.500, 0),
    "R3": (21.750, 41.500, 0),
    "U1": (20.000, 38.500, 0),
    "FB1": (17.250, 38.500, 0),
    "C2": (18.000, 36.500, 180),
    "C3": (21.500, 36.500, 0),
    "C1": (23.250, 36.500, 0),
}

# mounting holes: ref -> (x_mm, y_mm)
HOLES = {
    "H1": (4, 4),
    "H2": (36, 4),
    "H3": (4, 46),
    "H4": (36, 46),
}

# board outline (mm), closed
OUTLINE = [(0, 0), (40, 0), (40, 50), (0, 50), (0, 0)]


def mm(v):
    return int(round(v * 1e6))


def parse_netlist(path):
    """Return (components, nets): components[ref]=(value, footprint_link),
    nets[(ref, pin)]=net_name."""
    root = ET.parse(path).getroot()
    comps = {}
    for comp in root.find("components"):
        ref = comp.get("ref")
        value = comp.find("value").text or ""
        fp = comp.find("footprint").text or ""
        comps[ref] = (value, fp)
    nets = {}
    for net in root.find("nets"):
        name = net.get("name")
        for node in net.findall("node"):
            nets[(node.get("ref"), node.get("pin"))] = name
    return comps, nets


def main():
    comps, nets = parse_netlist(NETLIST)
    board = pcbnew.NewBoard(BOARD)

    # create net objects
    net_objs = {}
    for name in sorted(set(nets.values())):
        n = board.FindNet(name)
        if n is None:
            n = pcbnew.NETINFO_ITEM(board, name)
            board.Add(n)
        net_objs[name] = n

    # place components
    for ref, (x, y, rot) in PLACEMENT.items():
        value, fp_link = comps[ref]
        lib_nick, _, fp_name = fp_link.partition(":")
        lib_path = LIB_PATHS[lib_nick]
        fp = pcbnew.FootprintLoad(lib_path, fp_name)
        assert fp is not None, f"footprint not found: {fp_link}"
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            key = (ref, pad.GetNumber())
            if key in nets:
                pad.SetNet(net_objs[nets[key]])
        board.Add(fp)

    # mounting holes
    for ref, (x, y) in HOLES.items():
        fp = pcbnew.FootprintLoad(LIBS, "MountingHole_3.2mm_M2")
        assert fp is not None, "MountingHole_3.2mm_M2 not found"
        fp.SetReference(ref)
        fp.SetValue("MountingHole_3.2mm_M2")
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        fp.SetOrientationDegrees(0)
        board.Add(fp)

    # board outline
    for i in range(len(OUTLINE) - 1):
        sh = pcbnew.PCB_SHAPE(board)
        sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
        sh.SetStart(pcbnew.VECTOR2I(mm(OUTLINE[i][0]), mm(OUTLINE[i][1])))
        sh.SetEnd(pcbnew.VECTOR2I(mm(OUTLINE[i + 1][0]), mm(OUTLINE[i + 1][1])))
        sh.SetLayer(pcbnew.Edge_Cuts)
        board.Add(sh)

    pcbnew.SaveBoard(BOARD, board)
    print(f"placed {len(PLACEMENT)} components + {len(HOLES)} holes + outline")
    print(f"nets created: {len(net_objs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())