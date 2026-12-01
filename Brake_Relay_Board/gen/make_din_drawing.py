#!/usr/bin/env python3
"""DIN-rail mounting drawing for the Brake Relay Board -> renders/din_mounting.png (+ .pdf)

Front view (board on a TS35 rail, plugs fitted) and side view (rail profile, PCB, part heights).
Board picture = renders/top_flat.png (kicad-cli pcb render --side top --zoom 1 --background transparent).
Part heights are from KiCad's STEP models; plug outlines are approximate.
Run with plain python3 (needs Pillow) after gen/build.sh and the renders.
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
S = 12                                   # px per mm
W, H, M = 35.0, 73.0, 2.0                # board, edge margin
PIN_TOP, PIN_BOT = 7.4, 6.4             # vertical header pin rows from the top / bottom edge (make_pcb)
CW, CH = 310, 178                        # canvas (mm)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_s, f_m, f_l, f_t = (ImageFont.truetype(FONT, int(S * k)) for k in (2.2, 2.6, 3.0, 2.6))
f_b, f_h = ImageFont.truetype(FONTB, int(S * 3.2)), ImageFont.truetype(FONTB, int(S * 4.2))
INK, DIM, RED, RAIL, HOUSE = (20, 20, 20), (0, 70, 160), (200, 30, 30), (175, 178, 184), (110, 170, 110)

img = Image.new("RGB", (CW * S, CH * S), "white")
d = ImageDraw.Draw(img, "RGBA")


def P(x, y):
    return (round(x * S), round(y * S))


def rect(x0, y0, x1, y1, fill=None, outline=INK, w=0.25, dash=False):
    if dash:
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            dline(a, b, outline, w)
        if fill:
            d.rectangle([P(x0, y0), P(x1, y1)], fill=fill)
        return
    d.rectangle([P(x0, y0), P(x1, y1)], fill=fill, outline=outline, width=max(1, round(w * S)))


def line(a, b, c=INK, w=0.2):
    d.line([P(*a), P(*b)], fill=c, width=max(1, round(w * S)))


def dline(a, b, c=INK, w=0.2, on=1.6, off=1.0):
    (x0, y0), (x1, y1) = a, b
    L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    t = 0.0
    while t < L:
        t1 = min(t + on, L)
        line((x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L), (x0 + (x1 - x0) * t1 / L, y0 + (y1 - y0) * t1 / L), c, w)
        t = t1 + off


def text(s, x, y, f=f_m, c=INK, anchor="la"):
    d.text(P(x, y), s, font=f, fill=c, anchor=anchor)


def arrow(tip, direction, c=DIM):
    x, y = tip
    dx, dy = direction
    L, Wd = 1.6, 0.6
    bx, by = x - dx * L, y - dy * L
    d.polygon([P(x, y), P(bx - dy * Wd, by + dx * Wd), P(bx + dy * Wd, by - dx * Wd)], fill=c)


def hdim(x0, x1, y, label, ext_from=None, above=True, f=f_m):
    """horizontal dimension at height y between x0 and x1; ext_from = y of the feature (extension lines)"""
    if ext_from is not None:
        for x in (x0, x1):
            line((x, ext_from), (x, y + (-0.8 if y < ext_from else 0.8)), DIM, 0.12)
    line((x0, y), (x1, y), DIM, 0.15)
    if x1 - x0 > 4:
        arrow((x0, y), (-1, 0)); arrow((x1, y), (1, 0))
    else:                                 # small dimension: arrows from outside
        arrow((x0, y), (1, 0)); arrow((x1, y), (-1, 0))
        line((x0 - 3, y), (x0, y), DIM, 0.15); line((x1, y), (x1 + 3, y), DIM, 0.15)
    text(label, (x0 + x1) / 2, y - 0.6 if above else y + 0.8, f, DIM, "md" if above else "ma")


def vdim(y0, y1, x, label, ext_from=None, right=True, f=f_m):
    if ext_from is not None:
        for y in (y0, y1):
            line((ext_from, y), (x + (0.8 if x > ext_from else -0.8), y), DIM, 0.12)
    line((x, y0), (x, y1), DIM, 0.15)
    if y1 - y0 > 4:
        arrow((x, y0), (0, -1)); arrow((x, y1), (0, 1))
    else:
        arrow((x, y0), (0, 1)); arrow((x, y1), (0, -1))
        line((x, y0 - 3), (x, y0), DIM, 0.15); line((x, y1), (x, y1 + 3), DIM, 0.15)
    text(label, x + 0.8 if right else x - 0.8, (y0 + y1) / 2, f, DIM, "lm" if right else "rm")


# =========================================================== FRONT VIEW ====
ox, oy = 62.0, 40.0                      # board top-left (mm on the sheet)
text("FRONT VIEW  (component side, module on a horizontal TS35 rail)", 12, 12, f_b)

# TS35 rail (EN 60715, 35 x 7.5) behind the module, centred on the board
ry0, ry1 = oy + H / 2 - 17.5, oy + H / 2 + 17.5
rx0, rx1 = ox - 40, ox + W + 40
rect(rx0, ry0, rx1, ry1, fill=RAIL, outline=(120, 120, 125), w=0.2)
rect(rx0, ry0 + 4.5, rx1, ry1 - 4.5, fill=(160, 163, 170), outline=None)     # hat face
for sx in range(int(rx0) + 3, int(rx1) - 14, 25):                              # mounting slots 15 x 5.2
    d.rounded_rectangle([P(sx, oy + H / 2 - 2.6), P(sx + 15, oy + H / 2 + 2.6)], radius=round(2.6 * S),
                        fill=(235, 235, 238), outline=(120, 120, 125), width=2)
text("TS35 DIN rail  (EN 60715, 35 x 7.5 mm)", ox + W + 7.5, ry1 + 1.0, f_s, (90, 90, 95))

# DIN housing / carrier (shape as in the reference photo; holds the 2 mm board edge band)
hx0, hx1, hy0, hy1 = ox - 3.0, ox + W + 3.0, oy - 1.0, oy + H + 1.0
d.rounded_rectangle([P(hx0, hy0), P(hx1, hy1)], radius=S * 2, fill=HOUSE + (255,), outline=(60, 120, 60), width=3)
for yy in (hy0 + 6, hy1 - 6):           # side snap tabs of the housing
    rect(hx0 - 2.0, yy - 2.5, hx0, yy + 2.5, fill=HOUSE, outline=(60, 120, 60), w=0.15)
    rect(hx1, yy - 2.5, hx1 + 2.0, yy + 2.5, fill=HOUSE, outline=(60, 120, 60), w=0.15)

# board picture
src = Image.open(os.path.join(ROOT, "renders", "top_flat.png")).convert("RGBA")
bbox = src.split()[3].point(lambda v: 255 if v > 250 else 0).getbbox()
brd = src.crop(bbox).resize((round(W * S), round(H * S)), Image.LANCZOS)
img.paste(brd, P(ox, oy), brd)

# 2 mm keep-clear band (housing guide slots)
band = (230, 60, 60, 70)
for x0, y0, x1, y1 in ((ox, oy, ox + W, oy + M), (ox, oy + H - M, ox + W, oy + H),
                       (ox, oy + M, ox + M, oy + H - M), (ox + W - M, oy + M, ox + W, oy + H - M)):
    d.rectangle([P(x0, y0), P(x1, y1)], fill=band)
rect(ox + M, oy + M, ox + W - M, oy + H - M, outline=RED, w=0.18, dash=True)

# pluggable connectors fitted (approximate outlines)
def plug(x0, x1, y_face, y_out, label, up):
    rect(x0, min(y_face, y_out), x1, max(y_face, y_out), fill=(70, 160, 90, 150), outline=(30, 90, 40), w=0.15)
    n = round((x1 - x0) / 5.08)
    for i in range(n):
        wx = x0 + (x1 - x0) * (i + 0.5) / n
        line((wx, y_out), (wx, y_out + (-7 if up else 7)), (60, 60, 60), 0.45)
    text(label, x1 + 1.2, (y_face + y_out) / 2, f_s, (30, 90, 40), "lm")

j1x = (ox + 6.2, ox + 6.2 + 10.16)                   # J1 pin 1 .. pin 3
j2x = (ox + 7.34, ox + 7.34 + 20.32)                 # J2 pin 1 .. pin 5
plug(j1x[0] - 3.4, j1x[1] + 3.4, oy + 11.7, oy - 6.0, "", True)
text("MVSTBW 2,5/3-ST-5,08", j1x[0] - 4.6, oy - 3.0, f_s, (30, 90, 40), "rm")
plug(j2x[0] - 3.4, j2x[1] + 3.4, oy + H - 11.7, oy + H + 6.0, "", False)
text("MVSTBW 2,5/5-ST-5,08  (pitch 5.08)", j2x[1] + 4.6, oy + H + 3.0, f_s, (30, 90, 40), "lm")
text("J5: JST XHP-2 plugs in from the front", ox + W + 6.5, oy - 3.5, f_s, (30, 90, 40), "lm")
line((ox + W + 6.3, oy - 3.5), (ox + 29.5, oy + 4.0), (30, 90, 40), 0.12)

# dimensions
hdim(ox, ox + W, oy + H + 21, "35.0", ext_from=oy + H)
vdim(oy, oy + H, ox - 14, "73.0", ext_from=ox, right=False)
hdim(ox, ox + M, oy - 16, "2.0", ext_from=oy)
vdim(oy, oy + M, ox - 7, "2.0", ext_from=ox, right=False)
vdim(oy, oy + PIN_TOP, ox + W + 13, "7.4  J1 pin row", ext_from=ox + W)
vdim(oy + H - PIN_BOT, oy + H, ox + W + 13, "6.4  J2 pin row", ext_from=ox + W)
vdim(ry0, ry1, rx1 - 3, "35  rail", right=False)
text("2 mm keep-clear on all sides", ox - 3, oy + H + 26.5, f_m, RED)
text("(no parts, copper or vias - housing guide slots)", ox - 3, oy + H + 30.0, f_s, RED)

# ============================================================ SIDE VIEW ====
sx0, sy = 205.0, oy                     # mounting plate x, board top y
text("SIDE VIEW  (from the right, looking along the rail)", 190, 12, f_b)
rect(sx0 - 3, sy - 14, sx0, sy + H + 14, fill=(215, 215, 215), outline=(120, 120, 120), w=0.15)
text("mounting plate", sx0 - 3.5, sy + H + 14, f_s, (90, 90, 90), "rd")
# rail hat profile 35 x 7.5, 1 mm sheet
cy = sy + H / 2
hat = [(sx0, cy - 17.5), (sx0, cy - 12.5), (sx0 + 7.5, cy - 12.5), (sx0 + 7.5, cy + 12.5), (sx0, cy + 12.5), (sx0, cy + 17.5),
       (sx0 + 1, cy + 17.5), (sx0 + 1, cy + 13.5), (sx0 + 8.5, cy + 13.5), (sx0 + 8.5, cy - 13.5), (sx0 + 1, cy - 13.5),
       (sx0 + 1, cy - 17.5)]
hat = [(sx0 + (x - sx0) * 1.0, y) for x, y in hat]
d.polygon([P(x, y) for x, y in hat], fill=(150, 153, 160), outline=(90, 90, 95))
# housing body (clip foot + carrier) - shape depends on the housing actually used
hb0 = sx0 + 8.5
d.rounded_rectangle([P(hb0, sy - 1), P(hb0 + 6.0, sy + H + 1)], radius=S, fill=HOUSE, outline=(60, 120, 60), width=3)
text("housing / carrier (depth depends on housing)", hb0 + 3.0, sy + H + 30.0, f_s, (60, 120, 60), "ma")
line((hb0 + 3.0, sy + H + 29.5), (hb0 + 3.0, sy + H + 1.0), (60, 120, 60), 0.12)
# PCB 1.6 mm
px0 = hb0 + 6.0
rect(px0, sy, px0 + 1.6, sy + H, fill=(30, 90, 50), outline=(10, 50, 20), w=0.1)
pz = px0 + 1.6                          # component side
# parts seen from the side: (board y0, y1, height above PCB, colour, label)
parts = [(2.1, 11.7, 12.9, (90, 190, 110), "J1 (J5 7.0)"), (14.6, 31.6, 19.1, (60, 60, 64), "K1 G5LE"),
         (31.9, 36.5, 11.0, (40, 40, 44), "F1"), (43.1, 57.4, 2.6, (50, 50, 50), "D1-D4 SS510"),
         (61.3, 70.9, 12.9, (90, 190, 110), "J2")]
for y0, y1, h, c, lab in parts:
    rect(pz, sy + y0, pz + h, sy + y1, fill=c, outline=(20, 20, 20), w=0.1)
    if lab:
        text(lab, pz + h + 1.0, sy + (y0 + y1) / 2, f_s, INK, "lm")
# plugs beyond the edges (approximate)
rect(pz + 6.0, sy - 6.0, pz + 21.0, sy + 11.7, fill=(70, 160, 90, 150), outline=(30, 90, 40), w=0.12, dash=True)
rect(pz + 6.0, sy + H - 11.7, pz + 21.0, sy + H + 6.0, fill=(70, 160, 90, 150), outline=(30, 90, 40), w=0.12, dash=True)
text("plugs (approx.)", pz + 22.0, sy - 3.0, f_s, (30, 90, 40), "lm")
# side-view dimensions
hdim(sx0, sx0 + 7.5, cy - 20.5, "7.5", ext_from=cy - 17.5)
vdim(cy - 17.5, cy + 17.5, sx0 - 6, "35", right=False)
hdim(pz, pz + 19.1, sy + 39.3, "", ext_from=sy + 31.6)
text("19.1 K1", pz + 20.5, sy + 39.3, f_m, DIM, "lm")
hdim(px0, pz, sy + H + 20.0, "1.6 PCB", ext_from=sy + H, above=False, f=f_s)
vdim(sy, sy + H, pz + 36, "73.0", ext_from=pz + 21.5)
hdim(pz, pz + 12.9, sy + H + 25.0, "12.9 headers", ext_from=sy + H + 6.0, above=False, f=f_s)

# ================================================================ notes ====
notes = ["BRAKE RELAY BOARD REV E  -  DIN-RAIL MOUNTING      all dimensions in mm",
         "Board 35.0 x 73.0 x 1.6, every component >= 2.0 mm from every edge (2 mm keep-out checked by KiCad DRC).",
         "Top edge: J1 Phoenix MSTBVA 2,5/3-G-5,08 vertical (+24V TB, E_24V, GND) + J5 JST B2B-XH-A (FB BRK L-, BRK R-).",
         "Bottom edge: J2 Phoenix MSTBVA 2,5/5-G-5,08 vertical (B+ L, B- L, SW_REL, B- R, B+ R). D1-D4 SS510 (SMC), D5/D6 SS210 (SMA).",
         "Part heights from KiCad STEP models; housing and plug outlines are illustrative - check against the actual DIN housing."]
for i, n in enumerate(notes):
    text(n, 12, CH - 30 + i * 4.6, f_b if i == 0 else f_t)

out = os.path.join(ROOT, "renders", "din_mounting.png")
img.save(out)
img.save(os.path.join(ROOT, "Documentation", "DIN_mounting_brake_relay_board.pdf"), resolution=S * 25.4)
print("wrote", out)
