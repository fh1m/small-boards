#!/usr/bin/env python3
"""Generate bno085-xiao.kicad_sch power section (T7).

Layout: USB-C (J1) -> CC pulldowns (R2/R3); 5V -> FB1 -> U1(AP2112K) -> 3V3;
C2 input cap on FB1-U1 node; C3/C1 output caps; XIAO wired 5V+GND only.

Geometry notes (validated against a known-good KiCad 10 schematic):
  * pin connection point (tip) = symbol origin + rotate(pin.at, rot) with the
    Y component NEGATED   ->  tip = (ox + rx, oy - ry).
  * stub direction is chosen as "away from the symbol's pin centroid" so wires
    never run back into the symbol body.
  * lib_symbols entries MUST be named "<lib>:<name>"; nested sub-symbols keep
    the bare name.
"""
import re, uuid, sys, math, copy
sys.setrecursionlimit(100000)

OUT = "/home/fh1m/Projects/bno085-xiao-esp32cam-pcb/bno085-xiao.kicad_sch"
SCH_UUID = "7c466713-9443-46a6-92ab-ee0e8670edca"

# ---------------------------------------------------------------- sexp utils
def tokenize(text):
    toks = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
        elif c == '(':
            toks.append('('); i += 1
        elif c == ')':
            toks.append(')'); i += 1
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                if text[j] == '\\':
                    j += 1
                j += 1
            toks.append(text[i:j+1]); i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()':
                j += 1
            toks.append(text[i:j]); i = j
    return toks

def parse(toks):
    def rec(idx):
        assert toks[idx] == '(', idx
        idx += 1
        lst = []
        while toks[idx] != ')':
            if toks[idx] == '(':
                sub, idx = rec(idx)
                lst.append(sub)
            else:
                lst.append(toks[idx]); idx += 1
        return lst, idx + 1
    out, _ = rec(0)
    return out

def sexp_str(node, indent=0):
    pad = '\t' * indent
    if isinstance(node, str):
        return pad + node
    if len(node) == 0:
        return pad + '()'
    if all(isinstance(x, str) for x in node):
        return pad + '(' + ' '.join(node) + ')'
    lines = [pad + '(']
    for x in node:
        lines.append(sexp_str(x, indent + 1))
    lines.append(pad + ')')
    return '\n'.join(lines)

def find_symbols(tree):
    out = {}
    for node in tree:
        if isinstance(node, list) and node and node[0] == 'symbol' and len(node) > 1 and isinstance(node[1], str):
            out[node[1].strip('"')] = node
    return out

def get_pins(node):
    """Return {number: (name, x, y, angle, length, hidden)}.

    Scans every nested sub-symbol of the form <name>_<unit>_<style> (including
    _0_0 / _0_1, where e.g. PWR_FLAG keeps its pin). Resolves (extends "BASE")."""
    for sub in node:
        if isinstance(sub, list) and sub and sub[0] == 'extends' and len(sub) > 1:
            base_name = sub[1].strip('"')
            for lib in libs.values():
                if base_name in lib:
                    return get_pins(lib[base_name])
    pins = {}
    for sub in node:
        if isinstance(sub, list) and sub and sub[0] == 'symbol' and len(sub) > 1:
            sname = sub[1].strip('"')
            if not re.search(r'_\d+_\d+$', sname):
                continue
            for pin in sub[2:]:
                if isinstance(pin, list) and pin and pin[0] == 'pin':
                    at = None; name = None; num = None; length = 2.54; hidden = False
                    for p in pin[1:]:
                        if isinstance(p, list):
                            if p[0] == 'at':
                                at = (float(p[1]), float(p[2]), float(p[3]) if len(p) > 3 else 0)
                            elif p[0] == 'name':
                                name = p[1].strip('"')
                            elif p[0] == 'number':
                                num = p[1].strip('"')
                            elif p[0] == 'length':
                                length = float(p[1])
                            elif p[0] == 'hide':
                                hidden = True
                    if at and num and num not in pins:
                        pins[num] = (name, at[0], at[1], at[2], length, hidden)
    return pins

def load_symbols(path):
    with open(path) as f:
        tree = parse(tokenize(f.read()))
    return find_symbols(tree)

# ---------------------------------------------------------------- load libs
libs = {}
for libname, path in [
    ('Connector', '/usr/share/kicad/symbols/Connector.kicad_sym'),
    ('Device', '/usr/share/kicad/symbols/Device.kicad_sym'),
    ('Regulator_Linear', '/usr/share/kicad/symbols/Regulator_Linear.kicad_sym'),
    ('power', '/usr/share/kicad/symbols/power.kicad_sym'),
    ('Seeed_Studio_XIAO_Series', '/home/fh1m/Projects/bno085-xiao-esp32cam-pcb/libs/Seeed_Studio_XIAO_Series.kicad_sym'),
    ('BNO085', '/home/fh1m/Projects/bno085-xiao-esp32cam-pcb/libs/BNO085.kicad_sym'),
]:
    libs[libname] = load_symbols(path)

def sym(lib, name):
    return libs[lib][name]

# ---------------------------------------------------------------- lib_symbols
def lib_def(lib, name):
    """Deep copy of a symbol with '<lib>:<name>' top-level id and any
    (extends BASE) flattened by splicing in the base's sub-symbols."""
    node = copy.deepcopy(sym(lib, name))
    base = None
    for sub in node:
        if isinstance(sub, list) and sub and sub[0] == 'extends' and len(sub) > 1:
            base = sub[1].strip('"')
    if base:
        keep = [x for x in node if not (isinstance(x, list) and x and x[0] == 'extends')]
        for table in libs.values():
            if base in table:
                for sub in table[base]:
                    if isinstance(sub, list) and sub and sub[0] == 'symbol' and len(sub) > 1:
                        nsub = copy.deepcopy(sub)
                        nm = nsub[1].strip('"')
                        if nm.startswith(base + '_'):
                            nsub[1] = '"%s%s"' % (name, nm[len(base):])
                        keep.append(nsub)
                break
        node = keep
    node[1] = '"%s:%s"' % (lib, name)
    return node

def power_def(name):
    """Power symbol definition named 'power:<name>'.

    For 5V / 3V3 the stock geometry of +5V / +3V3 is cloned and the Value (which
    determines the net name) is changed so the net is exactly '5V' / '3V3'.
    GND and PWR_FLAG already exist with the wanted names."""
    src = {'5V': '+5V', '3V3': '+3V3'}.get(name, name)
    node = copy.deepcopy(sym('power', src))
    node[1] = '"power:%s"' % name
    for sub in node:
        if isinstance(sub, list) and sub and sub[0] == 'symbol' and len(sub) > 1:
            nm = sub[1].strip('"')
            if nm.startswith(src + '_'):
                sub[1] = '"%s%s"' % (name, nm[len(src):])
        if isinstance(sub, list) and sub and sub[0] == 'property' and len(sub) > 1:
            key = sub[1].strip('"')
            if key == 'Value':
                sub[2] = '"%s"' % name
            elif key == 'Description':
                sub[2] = '"Power symbol creates a global label with name \\"%s\\""' % name
    return node

# ---------------------------------------------------------------- placement
# (lib, name, ref, value, footprint, lcsc, x, y, rot)
# All parts are kept at rot=0: the rotation transform for placed symbols has not
# been validated on this machine, and rot=0 is verified.  rot==180 would also be
# convention-independent if a rotation is ever needed.
PLACED = [
    ('Connector', 'USB_C_Receptacle_USB2.0_16P', 'J1', 'USB_C_Receptacle_USB2.0_16P',
     'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal', 'C2765186', 45, 62, 0),
    ('Device', 'R', 'R2', '4.7k', 'Resistor_SMD:R_0402_1005Metric', 'C105871', 88, 40, 0),
    ('Device', 'R', 'R3', '4.7k', 'Resistor_SMD:R_0402_1005Metric', 'C105871', 88, 84, 0),
    ('Device', 'FerriteBead', 'FB1', 'FerriteBead', 'Inductor_SMD:L_0402_1005Metric', 'C50326002', 138, 62, 0),
    ('Regulator_Linear', 'AP2112K-3.3', 'U1', 'AP2112K-3.3',
     'Package_TO_SOT_SMD:SOT-23-5', 'C51118', 172, 59.46, 0),
    ('Device', 'C', 'C2', '10uF', 'Capacitor_SMD:C_0603_1608Metric', 'C19702', 151.19, 69.62, 0),
    ('Device', 'C', 'C3', '1uF', 'Capacitor_SMD:C_0402_1005Metric', 'C167339', 208, 46, 0),
    ('Device', 'C', 'C1', '100nF', 'Capacitor_SMD:C_0402_1005Metric', 'C1525', 208, 78, 0),
    ('Seeed_Studio_XIAO_Series', 'XIAO-ESP32-S3-SMD', 'U3', 'XIAO-ESP32-S3-SMD',
     'Seeed_Studio_XIAO_Series:XIAO-ESP32-S3-SMD', None, 248, 62, 0),
    # --- T8: BNO085 IMU section
    ('BNO085', 'BNO085', 'U2', 'BNO085', 'libs:BNO08X-28LGA', 'C5189642', 60, 140, 0),
    ('Device', 'C', 'C4', '22pF', 'Capacitor_SMD:C_0402_1005Metric', 'C1555', 40, 160, 0),
    ('Device', 'C', 'C5', '22pF', 'Capacitor_SMD:C_0402_1005Metric', 'C1555', 75, 160, 0),
    ('Device', 'C', 'C6', '100nF', 'Capacitor_SMD:C_0402_1005Metric', 'C1525', 110, 160, 0),
    ('Device', 'R', 'R4', '10k', 'Resistor_SMD:R_0402_1005Metric', 'C60490', 145, 160, 0),
    ('Device', 'Crystal', 'Y1', '32.768kHz', 'Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm', 'C97606', 185, 160, 0),
    ('Device', 'R', 'R5', '10k', 'Resistor_SMD:R_0402_1005Metric', 'C60490', 40, 185, 0),
    ('Device', 'R', 'R6', '10k', 'Resistor_SMD:R_0402_1005Metric', 'C60490', 75, 185, 0),
    ('Device', 'R', 'R7', '10k', 'Resistor_SMD:R_0402_1005Metric', 'C60490', 110, 185, 0),
    ('Device', 'R', 'R8', '4.7k', 'Resistor_SMD:R_0402_1005Metric', 'C105871', 145, 185, 0),
    ('Device', 'R', 'R9', '4.7k', 'Resistor_SMD:R_0402_1005Metric', 'C105871', 180, 185, 0),
]

# ---------------------------------------------------------------- geometry
def _rot(px, py, rot):
    ra = math.radians(rot)
    return px * math.cos(ra) - py * math.sin(ra), px * math.sin(ra) + py * math.cos(ra)

def pin_tip(symnode, pin_num, ox, oy, rot):
    """Absolute pin connection point. Y is negated: (ox+rx, oy-ry)."""
    name, px, py, ang, length, hidden = get_pins(symnode)[pin_num]
    rx, ry = _rot(px, py, rot)
    return ox + rx, oy - ry, name

def _pin_centroid(symnode, ox, oy, rot):
    pins = get_pins(symnode)
    sx = sy = 0.0
    for name, px, py, ang, length, hidden in pins.values():
        rx, ry = _rot(px, py, rot)
        sx += ox + rx; sy += oy - ry
    n = len(pins)
    return sx / n, sy / n

def pin_dir(symnode, pin_num, ox, oy, rot):
    """Unit vector pointing away from the symbol's pin centroid."""
    tx, ty, _ = pin_tip(symnode, pin_num, ox, oy, rot)
    cx, cy = _pin_centroid(symnode, ox, oy, rot)
    dx, dy = tx - cx, ty - cy
    m = math.hypot(dx, dy) or 1.0
    return dx / m, dy / m

def rnd(v):
    return round(v, 4)

# ---------------------------------------------------------------- build
lines = []
lines.append('(kicad_sch')
lines.append('\t(version 20250114)')
lines.append('\t(generator "eeschema")')
lines.append('\t(generator_version "10.0")')
lines.append(f'\t(uuid "{SCH_UUID}")')
lines.append('\t(paper "A4")')
lines.append('\t(title_block')
lines.append('\t\t(title "BNO085 XIAO ESP32-S3 Carrier Board")')
lines.append('\t\t(date "2026-09-17")')
lines.append('\t\t(rev "1.0")')
lines.append('\t\t(company "bno085-xiao")')
lines.append('\t)')

# ---- lib_symbols (prefixed names, deduped, extends flattened, power defs)
lib_order = []
lib_nodes = {}
for lib, name, ref, value, fp, lcsc, x, y, rot in PLACED:
    key = (lib, name)
    if key not in lib_nodes:
        lib_nodes[key] = lib_def(lib, name)
        lib_order.append(key)
for pname in ('5V', '3V3', 'GND', 'PWR_FLAG'):
    key = ('power', pname)
    if key not in lib_nodes:
        lib_nodes[key] = power_def(pname)
        lib_order.append(key)

lines.append('\t(lib_symbols')
for key in lib_order:
    lines.append(sexp_str(lib_nodes[key], 2))
lines.append('\t)')

# ---- placed symbols
ALL_TIPS = {}   # (ref, pin) -> (x, y)
for lib, name, ref, value, fp, lcsc, x, y, rot in PLACED:
    node = sym(lib, name)
    pins = get_pins(node)
    for num in pins:
        tx, ty, _ = pin_tip(node, num, x, y, rot)
        ALL_TIPS[(ref, num)] = (rnd(tx), rnd(ty))
    suuid = str(uuid.uuid4())
    lines.append('\t(symbol')
    lines.append(f'\t\t(lib_id "{lib}:{name}")')
    lines.append(f'\t\t(at {rnd(x)} {rnd(y)} {rot})')
    lines.append('\t\t(unit 1)')
    lines.append('\t\t(in_bom yes)')
    lines.append('\t\t(on_board yes)')
    lines.append('\t\t(dnp no)')
    lines.append(f'\t\t(uuid "{suuid}")')
    for prop, pval in (('Reference', ref), ('Value', value), ('Footprint', fp), ('Datasheet', '')):
        hide = prop in ('Footprint', 'Datasheet')
        pdy = -12.7 if prop == 'Reference' else (12.7 if prop == 'Value' else 0)
        lines.append(f'\t\t(property "{prop}" "{pval}"')
        lines.append(f'\t\t\t(at {rnd(x)} {rnd(y + pdy)} 0)')
        lines.append('\t\t\t(effects')
        lines.append('\t\t\t\t(font')
        lines.append('\t\t\t\t\t(size 1.27 1.27)')
        lines.append('\t\t\t\t)')
        lines.append('\t\t\t)')
        if hide:
            lines.append('\t\t\t(hide yes)')
        lines.append('\t\t)')
    if lcsc:
        lines.append(f'\t\t(property "LCSC" "{lcsc}"')
        lines.append(f'\t\t\t(at {rnd(x)} {rnd(y)} 0)')
        lines.append('\t\t\t(effects')
        lines.append('\t\t\t\t(font')
        lines.append('\t\t\t\t\t(size 1.27 1.27)')
        lines.append('\t\t\t\t)')
        lines.append('\t\t\t)')
        lines.append('\t\t\t(hide yes)')
        lines.append('\t\t)')
    for num in sorted(pins.keys(), key=lambda n: (len(n), n)):
        lines.append(f'\t\t(pin "{num}" (uuid "{uuid.uuid4()}"))')
    lines.append('\t\t(instances')
    lines.append('\t\t\t(project ""')
    lines.append(f'\t\t\t\t(path "/{SCH_UUID}"')
    lines.append(f'\t\t\t\t\t(reference "{ref}")')
    lines.append('\t\t\t\t\t(unit 1)')
    lines.append('\t\t\t\t)')
    lines.append('\t\t\t)')
    lines.append('\t\t)')
    lines.append('\t)')

# ---- wires / labels / power / no-connects
WIRES = []      # (x1,y1,x2,y2)
LABELS = []     # (text, x, y)
PWR = []        # (name, x, y)
NOCONN = []     # (x, y)

def wire(x1, y1, x2, y2):
    WIRES.append((x1, y1, x2, y2))

def label(text, x, y):
    LABELS.append((text, x, y))

def add_pwr(name, x, y, rot=0):
    PWR.append((name, x, y, rot))

def _attach(text, ex, ey, rot):
    if text in ('5V', '3V3', 'GND'):
        add_pwr(text, ex, ey, rot)
    else:
        label(text, ex, ey)

def stub(symnode, pin, x, y, rot, text, ext=5.08):
    """Wire from a pin tip outwards; attach label or power symbol at the end."""
    tx, ty, _ = pin_tip(symnode, pin, x, y, rot)
    dx, dy = pin_dir(symnode, pin, x, y, rot)
    ex, ey = tx + dx * ext, ty + dy * ext
    wire(tx, ty, ex, ey)
    _attach(text, ex, ey, 0)
    return (tx, ty), (ex, ey), (dx, dy)

def stub_dir(symnode, pin, x, y, rot, direction, text, ext=5.08, pwr_rot=0):
    """Axis-aligned stub: ignore the centroid heuristic and go along `direction`.

    Used for the XIAO edge pins whose centroid-derived direction would come out
    diagonal (the 25-pin centroid sits low because pins 23-25 hang at y=-30.48).
    `pwr_rot` orients the power symbol so its graphic points away from the wire.
    """
    tx, ty, _ = pin_tip(symnode, pin, x, y, rot)
    dx, dy = direction
    ex, ey = tx + dx * ext, ty + dy * ext
    wire(tx, ty, ex, ey)
    _attach(text, ex, ey, pwr_rot)
    return (tx, ty), (ex, ey), (dx, dy)

# J1: only one of each stacked power pin is wired (A4/A1); A9/B9/A12/B12 sit on
# the identical coordinate and therefore share the net automatically.
j1 = sym('Connector', 'USB_C_Receptacle_USB2.0_16P')
stub(j1, 'A4', 45, 62, 0, '5V')     # VBUS  (B4/A9/B9 stacked)
stub(j1, 'A5', 45, 62, 0, 'CC1')    # CC1
stub(j1, 'B5', 45, 62, 0, 'CC2')    # CC2
stub(j1, 'A1', 45, 62, 0, 'GND')    # GND   (B1/A12/B12 stacked)
stub(j1, 'SH', 45, 62, 0, 'GND')    # shield
# Deliberately unused USB-C data pins (power-only carrier): no-connect markers.
# D+/D- (A6/A7/B6/B7) and SBU (A8/B8) exist on the 16-pin USB-2.0-only part and
# stay intentionally no-connect.  The 8 USB-3.x SuperSpeed pins (A2/A3/A10/A11/
# B2/B3/B10/B11) do NOT exist on this 16-pin symbol/footprint by design.
for j1_nc in ('A6', 'A7', 'A8', 'B6', 'B7', 'B8'):
    NOCONN.append(pin_tip(j1, j1_nc, 45, 62, 0)[:2])

# R2 / R3: CC pulldowns (4.7k; no 5.1k in inventory)
r = sym('Device', 'R')
stub(r, '1', 88, 40, 0, 'CC1'); stub(r, '2', 88, 40, 0, 'GND')
stub(r, '1', 88, 84, 0, 'CC2'); stub(r, '2', 88, 84, 0, 'GND')

# FB1: pin1 -> 5V ; pin2 -> intermediate node
fb = sym('Device', 'FerriteBead')
_, (fb2_ex, fb2_ey), (fb2_dx, fb2_dy) = stub(fb, '1', 138, 62, 0, '5V')
fb1_5v_end = (fb2_ex, fb2_ey)   # rename clarity: this is FB1 pin1 -> 5V end
fb2_tip = pin_tip(fb, '2', 138, 62, 0)[:2]

# U1 AP2112K-3.3
u1 = sym('Regulator_Linear', 'AP2112K-3.3')
stub(u1, '3', 172, 59.46, 0, '5V')    # EN tied to 5V
stub(u1, '2', 172, 59.46, 0, 'GND')   # GND
stub(u1, '5', 172, 59.46, 0, '3V3')   # VOUT
# pin 4 is electrical type no_connect in the symbol -> no flag required
u1_vin = pin_tip(u1, '1', 172, 59.46, 0)[:2]

# C2 on the intermediate node (pin1 = node, pin2 = GND)
c = sym('Device', 'C')
stub(c, '2', 151.19, 69.62, 0, 'GND')
c2_pin1 = pin_tip(c, '1', 151.19, 69.62, 0)[:2]

# C3 / C1 on 3V3
stub(c, '1', 208, 46, 0, '3V3'); stub(c, '2', 208, 46, 0, 'GND')
stub(c, '1', 208, 78, 0, '3V3'); stub(c, '2', 208, 78, 0, 'GND')

# XIAO: 5V + GND only; 3V3_OUT must stay unconnected
xiao = sym('Seeed_Studio_XIAO_Series', 'XIAO-ESP32-S3-SMD')
stub(xiao, '14', 248, 62, 0, '5V')
stub(xiao, '13', 248, 62, 0, 'GND')
# Deliberately unused XIAO pins (carrier uses D0/D3/D4/D5, 5V, GND only):
# D1/D2/D6-D10, JTAG (MTDI/MTDO/MTMS/MTCK), EN, USB_DN/USB_DP, VBAT, 3V3_OUT.
for xiao_nc in ('2', '3', '7', '8', '9', '10', '11', '12',
                '15', '16', '17', '19', '20', '21', '22', '23'):
    NOCONN.append(pin_tip(xiao, xiao_nc, 248, 62, 0)[:2])
# Remaining ground-referenced pins.  Pin 18 is on the top edge (outward = up);
# pins 24/25 are on the bottom edge (outward = down).  GND graphics hang below
# their anchor, hence rot 180 for the top-edge symbol.  Pin 25 "PAD" grounding is
# per the pin-25 decision in design-notes.md.
stub_dir(xiao, '18', 248, 62, 0, (0, -1), 'GND', pwr_rot=180)
stub_dir(xiao, '24', 248, 62, 0, (0, 1), 'GND')
stub_dir(xiao, '25', 248, 62, 0, (0, 1), 'GND')

# ---- intermediate net: FB1.2 -- C2.1 -- U1.VIN (one auto-named net)
# Route the rail at y == fb2_tip.y from FB1 to x == RAIL_X, turn up at RAIL_X
# (clear of U1's EN pin tip, which sits at u1_vin.x), then run into VIN.
# C2 pin1 lands directly on the rail (junction will be emitted).
RAIL_X = 158.0
rail_y = rnd(fb2_tip[1])
wire(fb2_tip[0], fb2_tip[1], RAIL_X, rail_y)
wire(RAIL_X, rail_y, RAIL_X, u1_vin[1])
wire(RAIL_X, u1_vin[1], u1_vin[0], u1_vin[1])

# PWR_FLAG on the intermediate net (FB1.2-C2.1-U1.1): U1 VIN is a power input
# and the net has no power-output pin, so ERC needs an explicit driver flag.
flag_x = RAIL_X + 5.08
wire(RAIL_X, rail_y, flag_x, rail_y)
add_pwr('PWR_FLAG', flag_x, rail_y)

# ---- PWR_FLAG on the 5V and GND nets (3V3 is driven by U1 VOUT power_out).
# Attach with a second wire so the flag does not overlap the power symbol.
def flag_on(tip_from, ext=5.08):
    """Continue 5.08mm further along the same direction as the existing stub."""
    x1, y1 = tip_from
    for (a, b, c_, d) in WIRES:
        if (rnd(a), rnd(b)) == (rnd(x1), rnd(y1)):
            vx, vy = c_ - a, d - b
        elif (rnd(c_), rnd(d)) == (rnd(x1), rnd(y1)):
            vx, vy = a - c_, b - d
        else:
            continue
        m = math.hypot(vx, vy) or 1.0
        ex, ey = x1 + vx / m * ext, y1 + vy / m * ext
        wire(x1, y1, ex, ey)
        add_pwr('PWR_FLAG', ex, ey)
        return

flag_on(pin_tip(j1, 'A4', 45, 62, 0)[:2])   # 5V net
flag_on(pin_tip(j1, 'A1', 45, 62, 0)[:2])   # GND net

# ================================================================ T8: BNO085 IMU
# Label-based connectivity: each IMU pin is stubbed to a named net; the matching
# XIAO host pin is stubbed with the same name, so nets join by name without long
# cross-sheet routing.  U2 stubs are axis-aligned (stub_dir) because the 28-pin
# symbol's centroid turns the centroid-outward heuristic into a diagonal.
bno = sym('BNO085', 'BNO085')

def u2(pin, direction, text, ext=5.08):
    return stub_dir(bno, pin, 60, 140, 0, direction, text, ext=ext)

u2('3',  (-1, 0), '3V3')            # VDD
u2('28', (-1, 0), '3V3')            # VDDIO
u2('2',  (-1, 0), 'GND')
u2('25', (-1, 0), 'GND')
u2('5',  (0, 1),  'GND')            # PS1 -> GND : I2C protocol
u2('6',  (0, 1),  'GND')            # PS0/WAKE -> GND
u2('10', (-1, 0), 'GND')            # CLKSEL0 = 0 : crystal mode
u2('17', (1, 0),  'GND')            # SA0 = 0 : I2C address 0x4A
u2('18', (1, 0),  '3V3')            # H_CSN de-asserted (active-low; don't-care in I2C mode)
u2('19', (1, 0),  'H_SCL')
u2('20', (1, 0),  'H_SDA')
u2('14', (1, 0),  'H_INTN')
u2('4',  (0, 1),  'BOOTN')
u2('11', (0, 1),  'BNO_NRST')
u2('15', (1, 0),  'ENV_SCL')
u2('16', (1, 0),  'ENV_SDA')
u2('9',  (-1, 0), 'BNO_CAP')
u2('27', (-1, 0), 'XIN32')
u2('26', (-1, 0), 'XOUT32')

for pnum in ('1', '7', '8', '12', '13', '21', '22', '23', '24'):
    NOCONN.append(pin_tip(bno, pnum, 60, 140, 0)[:2])

r = sym('Device', 'R')
c = sym('Device', 'C')
xtal = sym('Device', 'Crystal')

def pass_pair(symnode, p1, p2, x, y, rot=0, ext=5.08):
    stub(symnode, '1', x, y, rot, p1, ext=ext)
    stub(symnode, '2', x, y, rot, p2, ext=ext)

pass_pair(c, 'XIN32',   'GND', 40, 160)     # C4 22pF crystal load
pass_pair(c, 'XOUT32',  'GND', 75, 160)     # C5 22pF crystal load
pass_pair(c, 'BNO_CAP', 'GND', 110, 160)    # C6 100nF CAP decoupling
pass_pair(r, '3V3',     'BOOTN', 145, 160)  # R4 10k BOOTN pull-up
pass_pair(xtal, 'XIN32', 'XOUT32', 185, 160)  # Y1 32.768 kHz
pass_pair(r, 'BNO_NRST', 'XIAO_D0', 40, 185)  # R5 10k NRST series -> host D0
pass_pair(r, '3V3',     'ENV_SCL', 75, 185)   # R6 10k ENV_SCL pull-up
pass_pair(r, '3V3',     'ENV_SDA', 110, 185)  # R7 10k ENV_SDA pull-up
pass_pair(r, '3V3',     'H_SCL', 145, 185)    # R8 4.7k I2C SCL pull-up
pass_pair(r, '3V3',     'H_SDA', 180, 185)    # R9 4.7k I2C SDA pull-up

stub_dir(xiao, '1', 248, 62, 0, (-1, 0), 'XIAO_D0')
stub_dir(xiao, '4', 248, 62, 0, (-1, 0), 'H_INTN')
stub_dir(xiao, '5', 248, 62, 0, (-1, 0), 'H_SDA')
stub_dir(xiao, '6', 248, 62, 0, (-1, 0), 'H_SCL')

# ---------------------------------------------------------------- validation
def on_segment(px, py, x1, y1, x2, y2, tol=1e-4):
    if abs(x1 - x2) < tol:  # vertical
        return abs(px - x1) < tol and min(y1, y2) + tol < py < max(y1, y2) - tol
    if abs(y1 - y2) < tol:  # horizontal
        return abs(py - y1) < tol and min(x1, x2) + tol < px < max(x1, x2) - tol
    return False

warnings = []
intended = set()
for (ref, num), tip in ALL_TIPS.items():
    intended.add((tip[0], tip[1]))
for (x1, y1, x2, y2) in WIRES:
    for (ref, num), tip in ALL_TIPS.items():
        if on_segment(tip[0], tip[1], x1, y1, x2, y2):
            warnings.append(f"  pin {ref}.{num} at {tip} lies on wire {(x1,y1,x2,y2)}")
    for (ref, num), tip in ALL_TIPS.items():
        for e in ((x1, y1), (x2, y2)):
            if (rnd(e[0]), rnd(e[1])) == (tip[0], tip[1]):
                pass  # expected: wire starts at a pin tip

# ---------------------------------------------------------------- emit
for (x1, y1, x2, y2) in WIRES:
    if rnd(x1) == rnd(x2) and rnd(y1) == rnd(y2):
        continue
    lines.append('\t(wire')
    lines.append('\t\t(pts')
    lines.append(f'\t\t\t(xy {rnd(x1)} {rnd(y1)}) (xy {rnd(x2)} {rnd(y2)})')
    lines.append('\t\t)')
    lines.append('\t\t(stroke')
    lines.append('\t\t\t(width 0)')
    lines.append('\t\t\t(type default)')
    lines.append('\t\t)')
    lines.append(f'\t\t(uuid "{uuid.uuid4()}")')
    lines.append('\t)')

# ---- junctions: pin tips landing mid-wire, and wire ends landing mid-wire
JUNCTIONS = set()
for (ref, num), tip in ALL_TIPS.items():
    for (x1, y1, x2, y2) in WIRES:
        if on_segment(tip[0], tip[1], x1, y1, x2, y2):
            JUNCTIONS.add((tip[0], tip[1]))
for (x1, y1, x2, y2) in WIRES:
    for (x3, y3, x4, y4) in WIRES:
        if (x1, y1, x2, y2) == (x3, y3, x4, y4):
            continue
        for e in ((x1, y1), (x2, y2)):
            if on_segment(e[0], e[1], x3, y3, x4, y4):
                JUNCTIONS.add((rnd(e[0]), rnd(e[1])))
for (x, y) in sorted(JUNCTIONS):
    lines.append('\t(junction')
    lines.append(f'\t\t(at {rnd(x)} {rnd(y)})')
    lines.append('\t\t(diameter 0)')
    lines.append('\t\t(color 0 0 0 0)')
    lines.append(f'\t\t(uuid "{uuid.uuid4()}")')
    lines.append('\t)')

for (text, x, y) in LABELS:
    lines.append(f'\t(label "{text}"')
    lines.append(f'\t\t(at {rnd(x)} {rnd(y)} 0)')
    lines.append('\t\t(effects')
    lines.append('\t\t\t(font')
    lines.append('\t\t\t\t(size 1.27 1.27)')
    lines.append('\t\t\t)')
    lines.append('\t\t\t(justify left bottom)')
    lines.append('\t\t)')
    lines.append(f'\t\t(uuid "{uuid.uuid4()}")')
    lines.append('\t)')

for (x, y) in NOCONN:
    lines.append('\t(no_connect')
    lines.append(f'\t\t(at {rnd(x)} {rnd(y)})')
    lines.append(f'\t\t(uuid "{uuid.uuid4()}")')
    lines.append('\t)')

# ---- power symbols (deduplicated by name+position)
pwr_ref = 0
flg_ref = 0
seen_pwr = set()
for (name, x, y, rot) in PWR:
    key = (name, rnd(x), rnd(y), rot)
    if key in seen_pwr:
        continue
    seen_pwr.add(key)
    if name == 'PWR_FLAG':
        flg_ref += 1
        ref = f'#FLG{flg_ref:02d}'
    else:
        pwr_ref += 1
        ref = f'#PWR{pwr_ref:02d}'
    lines.append('\t(symbol')
    lines.append(f'\t\t(lib_id "power:{name}")')
    lines.append(f'\t\t(at {rnd(x)} {rnd(y)} {rot})')
    lines.append('\t\t(unit 1)')
    lines.append('\t\t(in_bom yes)')
    lines.append('\t\t(on_board yes)')
    lines.append('\t\t(dnp no)')
    lines.append(f'\t\t(uuid "{uuid.uuid4()}")')
    lines.append(f'\t\t(property "Reference" "{ref}"')
    lines.append(f'\t\t\t(at {rnd(x)} {rnd(y)} 0)')
    lines.append('\t\t\t(effects')
    lines.append('\t\t\t\t(font')
    lines.append('\t\t\t\t\t(size 1.27 1.27)')
    lines.append('\t\t\t\t)')
    lines.append('\t\t\t)')
    lines.append('\t\t\t(hide yes)')
    lines.append('\t\t)')
    lines.append(f'\t\t(property "Value" "{name}"')
    lines.append(f'\t\t\t(at {rnd(x)} {rnd(y)} 0)')
    lines.append('\t\t\t(effects')
    lines.append('\t\t\t\t(font')
    lines.append('\t\t\t\t\t(size 1.27 1.27)')
    lines.append('\t\t\t\t)')
    lines.append('\t\t\t)')
    lines.append('\t\t)')
    lines.append(f'\t\t(pin "1" (uuid "{uuid.uuid4()}"))')
    lines.append('\t\t(instances')
    lines.append('\t\t\t(project ""')
    lines.append(f'\t\t\t\t(path "/{SCH_UUID}"')
    lines.append(f'\t\t\t\t\t(reference "{ref}")')
    lines.append('\t\t\t\t\t(unit 1)')
    lines.append('\t\t\t\t)')
    lines.append('\t\t\t)')
    lines.append('\t\t)')
    lines.append('\t)')

lines.append(')')

with open(OUT, 'w') as f:
    f.write('\n'.join(lines) + '\n')

print(f"Wrote {OUT}: {len(lines)} lines")
print(f"Wires: {len(WIRES)}, Labels: {len(LABELS)}, Power symbols: {len(PWR)}, No-connects: {len(NOCONN)}")
print(f"lib_symbols: {[f'{l}:{n}' for l, n in lib_order]}")
print(f"Junctions: {len(JUNCTIONS)}")
if warnings:
    print("GEOMETRY WARNINGS:")
    print('\n'.join(warnings))
else:
    print("Geometry check: no pin tip lies on an unrelated wire.")
print("Key tips:", {k: ALL_TIPS[k] for k in [('J1','A4'),('J1','A1'),('J1','SH'),('U1','1'),('U1','5'),('U1','2'),('U1','3'),('FB1','1'),('FB1','2'),('C2','1'),('C2','2'),('U3','14'),('U3','13'),('U3','12')]})
