"""Generate the KiCad project + schematic for the Brake Relay Board (Rev A, 2026-12-01).

K1 G5LE-1 DC24 selects the brake supply (+24V TB on NC, E_24V on NO), F1 fuses it,
D1/D2 flyback across each brake, D3/D4 steer both brake - lines to the push button,
D6 across the K1 coil. D1-D4 SS510 (SMC), D5/D6 SS210 (SMA). D5 (SS210) in series with E_24V. Phoenix MSTBVA 5.08 mm vertical: J1 3-pos (top), J2 5-pos (bottom); J5 JST XH feedback.

Writes (next to this gen/ folder):
  brake_relay_board.kicad_pro  project (rules / net classes)
  brake_relay_board.kicad_sch  schematic (single sheet)
  fp-lib-table                 project footprint library (lib/brake_board.pretty)
Run with plain python3; gen/build.sh runs the whole flow. The PCB (make_pcb.py) reads the
netlist exported from this schematic.
"""
import copy
import json
import math
import os
import uuid

import sexp
from sexp import Sym

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJECT = "brake_relay_board"
SYSLIB = os.path.expanduser("~/.local/share/kicad/10.0-appimage-libs/symbols")
TEMPLATE_PRO = os.path.expanduser(
    "~/Downloads/pcb+design/SiC461_Configurable_Buck_Converter/KiCad/SiC461_Configurable_Buck.kicad_pro")
ROOT_UUID = "b7a4e000-0000-4000-8000-0000000000d1"   # fixed: PCB footprint paths depend on it
UUIDS_FILE = os.path.join(HERE, "sch_uuids.json")
DATE, REV = "2026-12-01", "E"

_uuid_map = json.load(open(UUIDS_FILE)) if os.path.exists(UUIDS_FILE) else {}


def U():
    return str(uuid.uuid4())


def stable_uuid(key):
    if key not in _uuid_map:
        _uuid_map[key] = U()
    return _uuid_map[key]


# ------------------------------------------------------------------ parts ----
FP_C5 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBVA_2,5_5-G-5,08_1x05_P5.08mm_Vertical"
FP_C3 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBVA_2,5_3-G-5,08_1x03_P5.08mm_Vertical"
FP_SS510 = "Diode_SMD:D_SMC"
FP_JST = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
FP_RELAY = "Relay_THT:Relay_SPDT_Omron-G5LE-1"
FP_SMA = "Diode_SMD:D_SMA"
FP_FUSE = "brake_board:FuseHolder_Blade_4pin_Robu_L15mm"
FP_R = "Resistor_SMD:R_1206_3216Metric"
FP_LED = "LED_SMD:LED_0805_2012Metric"
R_F = [("MPN", "RC1206FR-074K7L"), ("Manufacturer", "YAGEO"), ("Description", "4.7k 1% 1206 0.25 W (LED ~4.7 mA at 24 V)")]
LED_F = [("MPN", "LTST-C170KGKT"), ("Manufacturer", "Lite-On"), ("Description", "Green LED 0805 - K1 coil / external battery ON")]
LED2_F = [("MPN", "LTST-C170KGKT"), ("Manufacturer", "Lite-On"), ("Description", "Green LED 0805 - +24V TB (robot supply) ON")]
SS210_F = [("MPN", "SS210"), ("Manufacturer", "MDD / onsemi"), ("Description", "Schottky 2 A 100 V, SMA - series diode on E_24V")]
SS210C_F = [("MPN", "SS210"), ("Manufacturer", "MDD / onsemi"), ("Description", "Schottky 2 A 100 V, SMA - K1 coil suppression")]
SS510_F = [("MPN", "SS510"), ("Manufacturer", "MDD / onsemi"), ("Description", "Schottky 5 A 100 V, SMC")]
C5_F = [("MPN", "MSTBVA 2,5/5-G-5,08"), ("Manufacturer", "Phoenix Contact"),
        ("Mating plug", "MVSTBW 2,5/5-ST-5,08"), ("Description", "5-pos pluggable header 5.08 mm, vertical")]
C3_F = [("MPN", "MSTBVA 2,5/3-G-5,08"), ("Manufacturer", "Phoenix Contact"),
        ("Mating plug", "MVSTBW 2,5/3-ST-5,08"), ("Description", "3-pos pluggable header 5.08 mm, vertical")]
JST_F = [("MPN", "B2B-XH-A"), ("Manufacturer", "JST"), ("Mating plug", "XHP-2 + SXH-001T-P0.6"),
         ("Description", "2-pin XH header 2.50 mm")]
RELAY_F = [("MPN", "G5LE-1 DC24"), ("Manufacturer", "Omron"), ("Description", "Relay SPDT 10 A, 24 V DC coil")]
FUSE_F = [("MPN", "Robu small PCB blade fuse holder"), ("Manufacturer", "Robu.in"),
          ("Fuse", "Blade fuse, rating TBD"), ("Description", "4-pin PCB blade fuse holder, 15 mm")]

# ref: (lib_id, value, footprint, fields, pin -> net)
# G5LE-1: 1 = COM, 2/5 = coil, 3 = NC, 4 = NO.  Device:D: 1 = K, 2 = A.
PARTS = {
    "J1": ("Connector_Generic:Conn_01x03", "POWER IN", FP_C3, C3_F, {"1": "+24V_TB", "2": "E_24V_IN", "3": "GND"}),
    "J5": ("Connector_Generic:Conn_01x02", "FB (JST XH)", FP_JST, JST_F, {"1": "BRK_L-", "2": "BRK_R-"}),
    "D5": ("Device:D", "SS210", FP_SMA, SS210_F, {"2": "E_24V_IN", "1": "E_24V"}),
    "K1": ("Relay:G5LE-1", "G5LE-1 DC24", FP_RELAY, RELAY_F,
           {"1": "COM", "5": "E_24V", "2": "GND", "3": "+24V_TB", "4": "E_24V"}),
    "D6": ("Device:D", "SS210", FP_SMA, SS210C_F, {"1": "E_24V", "2": "GND"}),
    "R1": ("Device:R", "4.7k", FP_R, R_F, {"1": "E_24V", "2": "LED_A"}),
    "D10": ("Device:LED", "GREEN", FP_LED, LED_F, {"2": "LED_A", "1": "GND"}),
    "R2": ("Device:R", "4.7k", FP_R, R_F, {"1": "+24V_TB", "2": "LED2_A"}),
    "D11": ("Device:LED", "GREEN", FP_LED, LED2_F, {"2": "LED2_A", "1": "GND"}),
    "F1": ("Device:Fuse", "FUSE (TBD)", FP_FUSE, FUSE_F, {"1": "COM", "2": "BRAKE_24V"}),
    "D1": ("Device:D", "SS510", FP_SS510, SS510_F, {"1": "BRAKE_24V", "2": "BRK_L-"}),
    "D3": ("Device:D", "SS510", FP_SS510, SS510_F, {"1": "SW_REL", "2": "BRK_L-"}),
    "D2": ("Device:D", "SS510", FP_SS510, SS510_F, {"1": "BRAKE_24V", "2": "BRK_R-"}),
    "D4": ("Device:D", "SS510", FP_SS510, SS510_F, {"1": "SW_REL", "2": "BRK_R-"}),
    "J2": ("Connector_Generic:Conn_01x05", "BOTTOM: BRAKES / SW", FP_C5, C5_F,
           {"1": "BRAKE_24V", "2": "BRK_L-", "3": "SW_REL", "4": "BRK_R-", "5": "BRAKE_24V"}),
}
# short pin descriptions drawn beside each connector: (text, side) side -1 = left of symbol
PIN_TEXT = {
    "J1": ({"1": "+24V TB", "2": "E_24V ext.", "3": "GND"}, -1),
}
G = 2.54
# ref: (x, y, rotation, mirror)
POS = {
    "J1": (30.48, 81.28, 0, True), "D5": (48.26, 74.93, 270, False),
    "D6": (58.42, 81.28, 270, False), "K1": (99.06, 81.28, 0, False),
    "R1": (68.58, 76.2, 0, False), "D10": (68.58, 88.9, 90, False),
    "R2": (81.28, 76.2, 0, False), "D11": (81.28, 88.9, 90, False),
    "F1": (120.65, 96.52, 90, False),
    "D1": (167.64, 73.66, 270, False), "D3": (167.64, 93.98, 90, False),
    "J5": (190.5, 76.2, 90, False),
    "D2": (210.82, 73.66, 270, False), "D4": (210.82, 93.98, 90, False),
    "J2": (189.23, 137.16, 270, True),       # horizontal, pins up, pin 1 on the left
}
FRAMES = [("SUPPLY SELECT + FUSE  (K1 G5LE-1 DC24)", 11.43, 50.8, 127.0, 104.14),
          ("BRAKES  (D1/D2 flyback, D3/D4 release steering)", 128.27, 46.99, 240.03, 143.51)]
# every connection is a drawn wire. Each route is a polyline; ("REF", "pin") means that pin's end point.
ROUTES = [
    # +24V TB (robot supply) -> K1 NC (pin 3)
    [("J1", "1"), (43.18, 78.74), (43.18, 60.96), (106.68, 60.96), ("K1", "3")],
    # E_24V (external battery) -> D5 SS210 (series) -> K1 NO (pin 4), K1 coil (pin 5), D6 cathode
    [("J1", "2"), (48.26, 81.28), ("D5", "2")],
    [("D5", "1"), (48.26, 68.58), (101.6, 68.58), ("K1", "4")],
    [("D6", "1"), (58.42, 68.58)],
    [("K1", "5"), (93.98, 68.58)],
    # GND -> K1 coil (pin 2), D6 anode
    [("J1", "3"), (40.64, 83.82), (40.64, 99.06), (93.98, 99.06), ("K1", "2")],
    [("D6", "2"), (58.42, 99.06)],
    # coil-supply indicator: E_24V -> R1 -> LED D10 -> GND
    [("R1", "1"), (68.58, 68.58)],
    [("R1", "2"), ("D10", "2")],
    [("D10", "1"), (68.58, 99.06)],
    # +24V TB indicator: TB rail -> R2 -> LED D11 -> GND (crosses the E_24V wire, no dot = not connected)
    [("R2", "1"), (81.28, 60.96)],
    [("R2", "2"), ("D11", "2")],
    [("D11", "1"), (81.28, 99.06)],
    # COM -> F1
    [("K1", "1"), (104.14, 96.52), ("F1", "1")],
    # BRAKE_24V bus: F1 -> D1 K, D2 K, J2-1 (B+ L), J2-5 (B+ R)
    [("F1", "2"), (129.54, 96.52), (129.54, 55.88), (226.06, 55.88)],
    [("D1", "1"), (167.64, 55.88)],
    [("D2", "1"), (210.82, 55.88)],
    [(157.48, 55.88), (157.48, 129.54), (184.15, 129.54), ("J2", "1")],
    [(226.06, 55.88), (226.06, 129.54), (194.31, 129.54), ("J2", "5")],
    # BRK_L-: D1 A - D3 A node -> J2-2 (brake L -, drive J3/2) and J1-4 (feedback)
    [("D1", "2"), ("D3", "2")],
    [(167.64, 81.28), (162.56, 81.28), (162.56, 127.0), (186.69, 127.0), ("J2", "2")],
    # BRK_R-: D2 A - D4 A node -> J2-4 (brake R -, drive J3/5) and J1-5 (feedback)
    [("D2", "2"), ("D4", "2")],
    [(210.82, 81.28), (215.9, 81.28), (215.9, 127.0), (191.77, 127.0), ("J2", "4")],
    # feedback: J5 (JST XH) 1 = BRK L-, 2 = BRK R- (V6-card X4 / X5)
    [("J5", "1"), (190.5, 83.82), (167.64, 83.82)],
    [("J5", "2"), (193.04, 86.36), (210.82, 86.36)],
    # SW_REL: D3 K + D4 K common -> J2-3 (push button S1a)
    [("D3", "1"), (167.64, 116.84), (210.82, 116.84), ("D4", "1")],
    [(189.23, 116.84), ("J2", "3")],
]
JUNCTIONS = [(58.42, 68.58), (93.98, 68.58), (58.42, 99.06), (68.58, 68.58), (68.58, 99.06), (81.28, 60.96), (81.28, 99.06),
             (157.48, 55.88), (167.64, 55.88), (210.82, 55.88),
             (167.64, 81.28), (167.64, 83.82), (210.82, 81.28), (210.82, 86.36), (189.23, 116.84)]
# plain text naming the main wires (not net labels)
WIRE_NAMES = [("+24V TB  (robot supply)", 60.96, 57.9), ("E_24V  (after D5)", 60.96, 65.5),
              ("GND", 74.93, 99.8), ("COM", 106.68, 97.3), ("BRAKE_24V", 175.26, 52.6),
              ("BRK L-", 170.18, 79.5), ("BRK R-", 203.2, 79.5), ("FB to V6 X4 / X5", 174.0, 66.0),
              ("SW_REL  (push button S1a)", 170.18, 117.6),
              ("B- L", 170.18, 127.25), ("B+ L", 170.18, 129.8), ("B- R", 203.2, 127.25), ("B+ R", 210.82, 129.8),
              ("coil ON", 61.6, 90.4), ("TB ON", 84.33, 93.0)]
J2_LEGEND = ("J2 (bottom edge)\\n1  B+ L   brake L +, drive J3/3\\n2  B- L   brake L -, drive J3/2\\n"
             "3  SW_REL  push button S1a\\n4  B- R   brake R -, drive J3/5\\n5  B+ R   brake R +, drive J3/6")
NOTES = (
    "BRAKE RELAY BOARD  -  CIRCUIT NOTES\\n"
    "1. K1 off (no external battery): BRAKE_24V is fed from +24V TB through NC (pin 3) -> F1.\\n"
    "   External battery plugged in: E_24V passes D5 (SS210, series) -> K1 coil energises -> BRAKE_24V is fed through NO (pin 4).\\n"
    "2. F1 protects the brake supply. D1 / D2 (flyback) sit across each brake coil (B+ to B-).\\n"
    "3. D3 / D4 (steering): the push button S1a ties SW_REL to GND -> both brake - lines pulled low -> both brakes released.\\n"
    "4. D6 suppresses the K1 coil spike. R1 + D10 light while the K1 coil is powered; R2 + D11 light while +24V TB is present.\\n"
    "5. J1 (3-pos) and J2 (5-pos) are Phoenix MSTBVA 5.08 mm vertical headers for MVSTBW plugs; brake - and drive wire share one J2 terminal per side.\\n"
    "   J5 (JST XH) carries the feedback BRK L- / BRK R- to the V6-card X4 / X5 inputs.\\n"
    "6. GND = E_GND = -24V TB (used here only for the K1 coil). Brakes are spring-applied: no BRAKE_24V = brakes engaged.")

# ------------------------------------------------------------ libraries ----
_cache = {}


def load_symbol(lib_id):
    lib, name = lib_id.split(":")
    fn = os.path.join(SYSLIB, lib + ".kicad_sym")
    if fn not in _cache:
        _cache[fn] = sexp.parse(open(fn, encoding="utf-8").read())
    syms = {s[1]: s for s in sexp.find(_cache[fn], "symbol")}
    return copy.deepcopy(syms[name])


def pins_of(symdef):
    out = {}
    for sub in sexp.find(symdef, "symbol"):
        for p in sexp.find(sub, "pin"):
            at = sexp.first(p, "at")
            out[sexp.first(p, "number")[1]] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
    return out


def xform(X, Y, rot, x, y, mirror=False):
    dx, dy = x, -y                      # KiCad: rotate first, then "mirror y" flips the x offset
    r = math.radians(rot)
    c, s = round(math.cos(r)), round(math.sin(r))
    ox, oy = dx * c + dy * s, -dx * s + dy * c
    return (X + (-ox if mirror else ox), Y + oy)


def outward(rot, ang):
    a = math.radians(ang + 180)
    dx, dy = round(math.cos(a)), -round(math.sin(a))
    r = math.radians(rot)
    c, s = round(math.cos(r)), round(math.sin(r))
    return (dx * c + dy * s, -dx * s + dy * c)


def r2(v):
    return round(v * 100) / 100


# ------------------------------------------------------------ primitives ----
def prop(name, val, x, y, hide=False, ang=0, justify=None, size=1.27):
    eff = [Sym("effects"), [Sym("font"), [Sym("size"), size, size]]]
    if justify:
        eff.append([Sym("justify")] + [Sym(j) for j in justify.split()])
    if hide:
        eff.append([Sym("hide"), Sym("yes")])
    return [Sym("property"), name, val, [Sym("at"), r2(x), r2(y), ang], eff]


def instance(ref, lib_id, value, fp, fields, X, Y, rot, pins, ref_at, val_at, mirror=False):
    e = [Sym("symbol"), [Sym("lib_id"), lib_id], [Sym("at"), r2(X), r2(Y), rot]]
    if mirror:
        e.append([Sym("mirror"), Sym("y")])
    e += [[Sym("unit"), 1],
          [Sym("exclude_from_sim"), Sym("no")], [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")],
          [Sym("dnp"), Sym("no")], [Sym("fields_autoplaced"), Sym("yes")], [Sym("uuid"), stable_uuid(ref)]]
    fa = 90 if rot in (90, 270) else 0          # keeps the text horizontal on rotated symbols
    jj = "right" if rot == 90 else "left"       # justification is mirrored on 90-degree symbols
    if mirror:
        jj = "right"                            # mirrored symbols mirror field justification too
    e.append(prop("Reference", ref, *ref_at, ang=fa, justify=jj))
    e.append(prop("Value", value, *val_at, ang=fa, justify=jj))
    e.append(prop("Footprint", fp, X, Y, True))
    e.append(prop("Datasheet", "", X, Y, True))
    for k, v in fields:
        e.append(prop(k, v, X, Y, True, size=1.0))
    for p in pins:
        e.append([Sym("pin"), p, [Sym("uuid"), stable_uuid(f"{ref}.pin{p}")]])
    e.append([Sym("instances"), [Sym("project"), PROJECT,
                                 [Sym("path"), "/" + ROOT_UUID, [Sym("reference"), ref], [Sym("unit"), 1]]]])
    return e


def wire(x1, y1, x2, y2):
    return [Sym("wire"), [Sym("pts"), [Sym("xy"), r2(x1), r2(y1)], [Sym("xy"), r2(x2), r2(y2)]],
            [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]], [Sym("uuid"), U()]]


def junction(x, y):
    return [Sym("junction"), [Sym("at"), r2(x), r2(y)], [Sym("diameter"), 0], [Sym("color"), 0, 0, 0, 0],
            [Sym("uuid"), U()]]


def label(net, x, y, dx, dy):
    ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
    just = "left bottom" if ang in (0, 90) else "right bottom"
    return [Sym("label"), net, [Sym("at"), r2(x), r2(y), ang], [Sym("fields_autoplaced"), Sym("yes")],
            [Sym("effects"), [Sym("font"), [Sym("size"), 1.27, 1.27]], [Sym("justify")] + [Sym(j) for j in just.split()]],
            [Sym("uuid"), U()]]


def text(s, x, y, size=1.27, bold=False, right=False, italic=False):
    font = [Sym("font"), [Sym("size"), size, size]] + ([[Sym("bold"), Sym("yes")]] if bold else []) + \
           ([[Sym("italic"), Sym("yes")]] if italic else [])
    return [Sym("text"), s, [Sym("exclude_from_sim"), Sym("no")], [Sym("at"), r2(x), r2(y), 0],
            [Sym("effects"), font, [Sym("justify"), Sym("right" if right else "left"), Sym("top")]], [Sym("uuid"), U()]]


def rect(x1, y1, x2, y2):
    return [Sym("rectangle"), [Sym("start"), x1, y1], [Sym("end"), x2, y2],
            [Sym("stroke"), [Sym("width"), 0.25], [Sym("type"), Sym("dash")]], [Sym("fill"), [Sym("type"), Sym("none")]],
            [Sym("uuid"), U()]]


# ----------------------------------------------------------------- build ----
FIELD_AT = {   # (ref offset, value offset) from the symbol origin
    "J1": ((-2.54, -7.62), (-2.54, 7.62)), "J5": ((5.08, -2.54), (5.08, 0.0)), "J2": ((8.89, -1.27), (8.89, 1.27)),
    "D5": ((2.2, -1.0), (2.2, 1.5)), "K1": ((10.16, 5.08), (10.16, 7.62)),
    "F1": ((-3.81, -3.81), (-6.35, 3.81)),
}


def build():
    items, libs = [], {}
    pinpos = {}
    for ref, (lib_id, value, fp, fields, nets) in PARTS.items():
        sym = load_symbol(lib_id)
        libs[lib_id] = sym
        pins = pins_of(sym)
        X, Y, rot, mir = POS[ref]
        ro, vo = FIELD_AT.get(ref, ((3.0, -1.0), (3.0, 1.5)))
        items.append(instance(ref, lib_id, value, fp, fields, X, Y, rot, list(pins),
                              (X + ro[0], Y + ro[1]), (X + vo[0], Y + vo[1]), mirror=mir))
        for num, (px, py, pa) in pins.items():
            pinpos[(ref, num)] = xform(X, Y, rot, px, py, mir)
    # wires
    def pt(p):
        return pinpos[p] if isinstance(p[0], str) else p
    for route in ROUTES:
        pts = [pt(p) for p in route]
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            assert abs(x1 - x2) < 1e-6 or abs(y1 - y2) < 1e-6, f"diagonal wire in {route}"
            items.append(wire(x1, y1, x2, y2))
    for x, y in JUNCTIONS:
        items.append(junction(x, y))
    # descriptive text (not net labels)
    for t_, x, y in WIRE_NAMES:
        items.append(text(t_, x, y, 1.1, italic=True))
    for ref, (names, side) in PIN_TEXT.items():
        X, Y, rot, mir = POS[ref]
        for num, t_ in names.items():
            px, py = pinpos[(ref, num)]
            if side < 0:                       # mirrored connector: body on the left of its pins
                items.append(text(f"{t_}  {num}", X - 3.3, py - 0.6, 1.1, right=True))
            elif side > 0:
                items.append(text(f"{num}  {t_}", X + 3.3, py - 0.6, 1.1))
    for t_, x1, y1, x2, y2 in FRAMES:
        items.append(rect(x1, y1, x2, y2))
        items.append(text(t_, x1 + 1.7, y1 + 1.2, 1.5, True))
    items.append(text(J2_LEGEND, 134.62, 132.08, 1.1))
    items.append(text(NOTES, 20.32, 149.86, 1.3))
    return items, libs


def write_sch():
    items, libs = build()
    head = [Sym("kicad_sch"), [Sym("version"), 20250114], [Sym("generator"), "eeschema"],
            [Sym("generator_version"), "9.0"], [Sym("uuid"), ROOT_UUID], [Sym("paper"), "A4"],
            [Sym("title_block"), [Sym("title"), "Brake Relay Board (K1 + F1 + brake diodes)"], [Sym("date"), DATE], [Sym("rev"), REV],
             [Sym("company"), "Peppermint Robotics"],
             [Sym("comment"), 1, "External-battery brake release - ZL-Tech traction motors"],
             [Sym("comment"), 2, "Generated by gen/make_sch.py - edit the script, not this sheet, then run gen/build.sh"],
             [Sym("comment"), 3, "Fuse holder footprint from product photo - verify pin pitch with calipers before ordering"]]]
    lib = [Sym("lib_symbols")]
    for lid, s in sorted(libs.items()):
        s = copy.deepcopy(s)
        s[1] = lid
        lib.append(s)
    head.append(lib)
    head += items
    head.append([Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]])
    head.append([Sym("embedded_fonts"), Sym("no")])
    with open(os.path.join(ROOT, PROJECT + ".kicad_sch"), "w", encoding="utf-8") as f:
        f.write(sexp.dump(head) + "\n")
    json.dump(_uuid_map, open(UUIDS_FILE, "w"), indent=0)


def write_project():
    d = json.load(open(TEMPLATE_PRO))
    d["meta"]["filename"] = PROJECT + ".kicad_pro"
    d["sheets"] = [[ROOT_UUID, "Root"]]
    ns = d["net_settings"]
    default = [c for c in ns["classes"] if c["name"] == "Default"][0]
    power = dict(default, name="Brake", priority=0, track_width=1.0, clearance=0.25,
                 via_diameter=0.8, via_drill=0.4, schematic_color="rgb(194, 0, 0)")
    ns["classes"] = [default, power]
    ns["netclass_assignments"] = {}
    ns["netclass_patterns"] = [{"netclass": "Brake", "pattern": "/*"}]
    d["pcbnew"]["last_paths"] = {}
    d["schematic"]["top_level_sheets"] = [{"filename": PROJECT + ".kicad_sch", "name": PROJECT,
                                           "uuid": ROOT_UUID}] if "top_level_sheets" in d["schematic"] else []
    json.dump(d, open(os.path.join(ROOT, PROJECT + ".kicad_pro"), "w"), indent=2)
    with open(os.path.join(ROOT, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "brake_board")(type "KiCad")'
                '(uri "${KIPRJMOD}/lib/brake_board.pretty")(options "")(descr "Project footprints: Robu blade fuse holder"))\n)\n')


if __name__ == "__main__":
    write_project()
    write_sch()
    print("wrote", PROJECT + ".kicad_pro / .kicad_sch / fp-lib-table")
