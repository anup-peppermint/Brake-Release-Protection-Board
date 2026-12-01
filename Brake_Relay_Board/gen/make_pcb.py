#!/usr/bin/env python3
"""Brake Relay Board, Rev A PCB -> ../brake_relay_board.kicad_pcb

Run with KiCad's python (kicad-python). Nets, values, footprints and symbol links come
from Reports/brake_relay_board.net (exported from the schematic by gen/build.sh).
Placement is fixed below. No copper by default; pass --route to auto-route with Freerouting.

Board is a fixed 35 x 73 mm for a DIN-rail housing: every part keeps 2 mm from every edge
(2 mm keep-out rule areas along all four edges, checked by DRC).
Edges:  top    J1 3-pos Phoenix MSTBVA 2,5/3-G-5,08 (vertical) (+24V TB, E_24V, GND), J5 JST XH (FB BRK L-, BRK R-)
        bottom J2 5-pos Phoenix MSTBVA 2,5/5-G-5,08 (vertical) (B+ L, B- L, SW_REL, B- R, B+ R)
"""
import os
import subprocess
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import sexp  # noqa: E402

OUT = os.path.join(ROOT, "brake_relay_board.kicad_pcb")
NETLIST = os.path.join(ROOT, "Reports", "brake_relay_board.net")
SYSFP = "/home/ramkrushna/.local/share/kicad/10.0-appimage-libs/footprints/"
LOCFP = os.path.join(ROOT, "lib")
FREEROUTING = os.path.expanduser("~/.cache/kicad-eda-mcp/freerouting.jar")
MM = pcbnew.FromMM
W, H = 35.0, 73.0          # fixed board outline (mm)
MARGIN = 2.0               # DIN-rail housing: parts keep 2 mm from every edge

# ------------------------------------------------------------ netlist ----
_nl = sexp.parse(open(NETLIST, encoding="utf-8").read())
COMP, PINNET = {}, {}
for c in sexp.find(sexp.first(_nl, "components"), "comp"):
    ref = sexp.first(c, "ref")[1]
    flds = sexp.first(c, "fields")
    extra = {}
    for fl in (sexp.find(flds, "field") if flds else []):
        nm = sexp.first(fl, "name")[1]
        val = fl[2] if len(fl) > 2 and not isinstance(fl[2], list) else ""
        if nm not in ("Footprint", "Datasheet") and val:
            extra[nm] = val
    COMP[ref] = {"value": sexp.first(c, "value")[1], "fp": sexp.first(c, "footprint")[1],
                 "uuid": sexp.find(c, "tstamps")[-1][1], "fields": extra}
for n in sexp.find(sexp.first(_nl, "nets"), "net"):
    for node in sexp.find(n, "node"):
        PINNET[(sexp.first(node, "ref")[1], sexp.first(node, "pin")[1])] = sexp.first(n, "name")[1]

# ------------------------------------------------------------ placement ----
PIN_TOP = 7.4                  # vertical MSTBVA header: courtyard 5.34 mm above the pin row -> 2.06 mm margin
PIN_BOT = H - 6.4              # 4.34 mm below the pin row -> 2.26 mm margin
PLACE = {                      # ref: (x, y, rotation)
    "J1": (6.2, PIN_TOP, 0),             # top edge, vertical, pins 1..3 left to right
    "J5": (27.4, 4.95, 0),               # top-right, JST XH feedback
    "J2": (7.34, PIN_BOT, 0),            # bottom edge, vertical, pins 1..5 left to right, centred
    "D5": (28.4, 11.6, 0),               # SS210 series diode on E_24V, under J5
    "K1": (5.0, 23.1, 90),
    "D6": (29.6, 23.1, 90),              # SS210 across the K1 coil
    "F1": (4.2, 34.2, 90),
    # coil LED (R1 + D10) and +24V TB LED (R2 + D11) beside the fuse
    "R1": (21.5, 33.0, 0), "D10": (27.0, 33.0, 0),
    "R2": (21.5, 36.6, 0), "D11": (27.0, 36.6, 0),
    # SS510 (SMC) brake diodes above J2: left pair D1/D3, right pair D2/D4
    "D1": (9.5, 46.5, 0), "D2": (25.5, 46.5, 0),
    "D3": (9.5, 54.0, 0), "D4": (25.5, 54.0, 0),
}


def build():
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for name in sorted(set(PINNET.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
    for ref, (x, y, rot) in PLACE.items():
        comp = COMP[ref]
        lib, name = comp["fp"].split(":")
        path = os.path.join(LOCFP if lib == "brake_board" else SYSFP, lib + ".pretty")
        f = pcbnew.FootprintLoad(path, name)
        assert f is not None, comp["fp"]
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(ref)
        f.SetValue(comp["value"])
        f.SetPath(pcbnew.KIID_PATH("/" + comp["uuid"]))
        f.SetSheetname("/")
        f.SetSheetfile("brake_relay_board.kicad_sch")
        for k, v in comp["fields"].items():
            f.SetField(k, v)
            f.GetField(k).SetVisible(False)
        board.Add(f)
        f.SetPosition(V(x, y))
        f.SetOrientationDegrees(rot)
        for p in f.Pads():
            key = (ref, p.GetNumber())
            if key in PINNET:
                p.SetNet(nets[PINNET[key]])
        f.Value().SetVisible(False)
        f.Reference().SetTextSize(V(0.9, 0.9))
        f.Reference().SetTextThickness(MM(0.15))
    refpos = {"K1": (14.0, 23.1), "F1": (10.0, 38.4), "D6": (26.5, 23.1), "D5": (32.0, 15.0),
              "D1": (15.9, 46.5), "D2": (19.1, 46.5), "D3": (15.9, 54.0), "D4": (19.1, 54.0),
              "R1": (18.4, 33.0), "R2": (18.4, 36.6), "J1": (22.4, 7.4), "J2": (32.3, 59.9), "J5": (25.2, 9.4)}
    for f in board.GetFootprints():
        r = f.GetReference()
        if r in ("D10", "D11"):
            f.Reference().SetVisible(False)       # named by the COIL / TB text beside each LED
        if r in refpos:
            f.Reference().SetPosition(V(*refpos[r]))
            f.Reference().SetTextAngleDegrees(0)
    outline(board)
    edge_keepouts(board)
    silk(board)
    ds = board.GetDesignSettings()
    ds.m_MinClearance = MM(0.2)
    return board


def V(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def outline(board):
    R, Y0, Y1 = 1.0, 0.0, H
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a)); s.SetEnd(V(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        board.Add(s)
    for a, b in (((R, Y0), (W - R, Y0)), ((W, Y0 + R), (W, Y1 - R)), ((W - R, Y1), (R, Y1)), ((0, Y1 - R), (0, Y0 + R))):
        seg(a, b)
    for c, s0 in (((W - R, Y0 + R), (W - R, Y0)), ((W - R, Y1 - R), (W, Y1 - R)),
                  ((R, Y1 - R), (R, Y1)), ((R, Y0 + R), (0, Y0 + R))):
        arc = pcbnew.PCB_SHAPE(board)
        arc.SetShape(pcbnew.SHAPE_T_ARC)
        arc.SetCenter(V(*c)); arc.SetStart(V(*s0))
        arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        arc.SetLayer(pcbnew.Edge_Cuts); arc.SetWidth(MM(0.1))
        board.Add(arc)


def text(board, s, x, y, size=0.8, layer=pcbnew.F_SilkS, just=0, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(V(size, size))
    t.SetTextThickness(MM(0.15))
    t.SetTextAngleDegrees(rot)
    if just:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if just < 0 else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


def edge_keepouts(board):
    """2 mm rule areas along all four edges (DIN-rail housing guides): no parts, copper, tracks or vias."""
    M = MARGIN
    for x0, y0, x1, y1 in ((0, 0, W, M), (0, H - M, W, H), (0, M, M, H - M), (W - M, M, W, H - M)):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(True)
        z.SetDoNotAllowFootprints(True); z.SetDoNotAllowZoneFills(True)
        z.SetZoneName("DIN edge keep-out 2mm")
        o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            o.Append(MM(x), MM(y))
        board.Add(z)


def silk(board):
    # pin names next to each connector
    for x, t in ((6.2, "TB24V"), (11.28, "E24V"), (16.36, "GND")):
        text(board, t, x, 12.7)
    text(board, "1=L- 2=R-", 30.3, 9.4)
    for x, t in ((7.34, "B+L"), (12.42, "B-L"), (17.5, "SW"), (22.58, "B-R"), (27.66, "B+R")):
        text(board, t, x, 59.9)
    text(board, "COIL", 29.4, 33.0, just=-1)
    text(board, "TB", 29.4, 36.6, just=-1)
    rows = ["BRAKE RELAY BRD REV E  35x73",
            "J1 1=TB24V 2=E24V 3=GND",
            "J5 JST XH 1=BRK L- 2=BRK R-",
            "J2 1=B+L 2=B-L 3=SW_REL",
            "   4=B-R 5=B+R",
            "PLUGS MVSTBW 2,5/..-ST-5,08",
            "K1 G5LE-1 DC24  D1-D4 SS510",
            "D5/D6 SS210  D10 COIL D11 TB"]
    for i, r in enumerate(rows):
        text(board, r, 31.5, 46.3 + i * 1.15, layer=pcbnew.B_SilkS, just=-1, size=0.8)


def route():
    rep = os.path.join(ROOT, "Reports", "freerouting")
    os.makedirs(rep, exist_ok=True)
    dsn, ses = os.path.join(rep, "brake_relay_board.dsn"), os.path.join(rep, "brake_relay_board.ses")
    if os.path.exists(ses):
        os.remove(ses)
    board = pcbnew.LoadBoard(OUT)
    # the DSN export uses the default net class: every net on this board carries brake current
    nc = board.GetDesignSettings().m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(MM(1.0))
    nc.SetClearance(MM(0.3))
    nc.SetViaDiameter(MM(1.0))
    nc.SetViaDrill(MM(0.5))
    assert pcbnew.ExportSpecctraDSN(board, dsn), "DSN export failed"
    subprocess.run(["java", "-jar", FREEROUTING, "-de", dsn, "-do", ses, "-mp", "40"],
                   cwd=rep, stdout=open(os.path.join(rep, "fr.log"), "w"), stderr=subprocess.STDOUT, timeout=600)
    assert os.path.exists(ses), "Freerouting produced no SES (see Reports/freerouting/fr.log)"
    assert pcbnew.ImportSpecctraSES(board, ses), "SES import failed"
    pcbnew.SaveBoard(OUT, board)
    n = sum(1 for t in board.GetTracks())
    print("routed:", n, "track/via items")


if __name__ == "__main__":
    b = build()
    pcbnew.SaveBoard(OUT, b)
    print("placed", OUT, "%.1f x %.1f mm" % (W, H))
    if "--route" in sys.argv:          # placement only by default; routing is opt-in
        route()
