#!/usr/bin/env python3
"""Draw the golden-retriever sofa-cushion denial cartoon.

Pure standard library: a tiny rasteriser (ellipses, polygons, thick
lines, a 5x7 pixel font) paints one 1024x1024 scene and encodes it
as a PNG with zlib.  The gag in one frame: a proud golden retriever
sitting dead centre in the exploded middle cushion, fluff everywhere,
eyes sliding sideways, saying it was not him.
"""

import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)

INK = (74, 44, 32)
WALL = (250, 238, 214)
FLOOR = (196, 141, 96)
RUG = (64, 145, 140)
SOFA = (196, 84, 66)
SOFA_DARK = (158, 62, 50)
SOFA_LIGHT = (219, 112, 92)
FLUFF = (255, 252, 244)
FLUFF_SHADE = (232, 222, 200)
GOLD = (232, 168, 74)
GOLD_DARK = (198, 128, 48)
CREAM = (252, 231, 196)
NOSE = (52, 36, 34)
WHITE = (255, 255, 255)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(H, y1)):
        row = (y * W + max(0, x0)) * 3
        px[row:row + (min(W, x1) - max(0, x0)) * 3] = bytes(color) * (min(W, x1) - max(0, x0))


def ellipse(cx, cy, rx, ry, color):
    for y in range(cy - ry, cy + ry + 1):
        if not 0 <= y < H:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = int(rx * math.sqrt(1 - t * t))
        rect(cx - half, y, cx + half + 1, y + 1, color)


def ring(cx, cy, rx, ry, width, color):
    for step in range(720):
        a = step * math.pi / 360
        for w in range(width):
            put(int(cx + (rx - w) * math.cos(a)), int(cy + (ry - w) * math.sin(a)), color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(int(x1 + (y - y1) * (x2 - x1) / (y2 - y1)))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1] + 1, y + 1, color)


def line(x0, y0, x1, y1, width, color):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = max(1, width // 2)
    for s in range(steps + 1):
        ellipse(int(x0 + (x1 - x0) * s / steps), int(y0 + (y1 - y0) * s / steps), r, r, color)


def outlined_ellipse(cx, cy, rx, ry, color, width=6):
    ellipse(cx, cy, rx, ry, INK)
    ellipse(cx, cy, rx - width, ry - width, color)


def rounded(x0, y0, x1, y1, r, color, outline=0):
    if outline:
        rounded(x0 - outline, y0 - outline, x1 + outline, y1 + outline, r + outline, INK)
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


def fluff(cx, cy, scale=1.0):
    blobs = [(-46, 8, 34), (-18, -14, 40), (16, -18, 44), (46, 4, 36), (0, 14, 42), (-30, 20, 30), (32, 20, 30)]
    for dx, dy, r in blobs:
        ellipse(cx + int(dx * scale), cy + int(dy * scale), int(r * scale), int(r * 0.78 * scale), FLUFF_SHADE)
    for dx, dy, r in blobs:
        ellipse(cx + int(dx * scale), cy + int(dy * scale) - 4, int((r - 5) * scale), int((r - 8) * 0.78 * scale), FLUFF)


FONT = {
    "I": ["111", "010", "010", "010", "111"],
    "T": ["11111", "00100", "00100", "00100", "00100"],
    "W": ["10001", "10001", "10101", "10101", "01010"],
    "A": ["01110", "10001", "11111", "10001", "10001"],
    "S": ["01111", "10000", "01110", "00001", "11110"],
    "N": ["10001", "11001", "10101", "10011", "10001"],
    "'": ["010", "010", "000", "000", "000"],
    "M": ["10001", "11011", "10101", "10001", "10001"],
    "E": ["11111", "10000", "11110", "10000", "11111"],
    ".": ["0", "0", "0", "0", "1"],
    " ": ["000", "000", "000", "000", "000"],
}


def text(x, y, s, scale, color):
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale, x + (gx + 1) * scale, y + (gy + 1) * scale, color)
        x += (len(glyph[0]) + 1) * scale
    return x


def text_width(s, scale):
    return sum((len(FONT[ch][0]) + 1) * scale for ch in s) - scale


def scene():
    rect(0, 0, W, 760, WALL)
    rect(0, 760, W, H, FLOOR)
    for i in range(9):  # floor boards
        line(0, 790 + i * 28, W, 782 + i * 28, 3, (172, 118, 76))
    # picture frame, knocked crooked by the blast
    polygon([(96, 92), (300, 66), (322, 240), (118, 268)], INK)
    polygon([(112, 106), (288, 84), (306, 228), (130, 250)], (168, 205, 220))
    ellipse(210, 160, 52, 34, (255, 214, 110))  # the painting's sun
    polygon([(128, 244), (210, 176), (300, 222)], (110, 160, 110))

    ellipse(512, 905, 470, 105, RUG)
    ring(512, 905, 430, 88, 5, (44, 110, 106))
    ring(512, 905, 350, 64, 4, (44, 110, 106))

    # sofa back and arms
    rounded(120, 330, 904, 700, 70, SOFA, outline=7)
    rounded(150, 360, 470, 610, 46, SOFA_LIGHT)
    rounded(554, 360, 874, 610, 46, SOFA_LIGHT)
    rounded(84, 520, 226, 800, 56, SOFA_DARK, outline=7)
    rounded(798, 520, 940, 800, 56, SOFA_DARK, outline=7)
    # seat cushions: left and right intact, middle one has exploded
    rounded(210, 620, 452, 760, 36, SOFA_LIGHT, outline=6)
    rounded(572, 620, 814, 760, 36, SOFA_LIGHT, outline=6)
    polygon([(452, 640), (512, 606), (572, 640), (560, 756), (512, 724), (464, 756)], (120, 48, 40))
    for x, y in ((180, 800), (844, 800)):  # legs
        rect(x, y, x + 26, y + 66, INK)

    # fluff drifts behind and around the dog
    fluff(512, 620, 1.9)
    fluff(318, 680, 1.35)
    fluff(706, 680, 1.35)
    # torn cushion halves flopping open either side of the dog
    polygon([(420, 640), (300, 700), (360, 770), (452, 730)], SOFA_DARK)
    polygon([(604, 640), (724, 700), (664, 770), (572, 730)], SOFA_DARK)
    polygon([(420, 640), (330, 692), (376, 742), (452, 716)], FLUFF)
    polygon([(604, 640), (694, 692), (648, 742), (572, 716)], FLUFF)
    fluff(238, 770, 0.8)
    fluff(792, 772, 0.85)

    # tail, wagging innocently
    line(640, 720, 742, 640, 34, GOLD_DARK)
    line(742, 640, 776, 592, 26, GOLD)
    ellipse(782, 586, 30, 24, CREAM)

    # body, sitting proudly upright in the crater
    outlined_ellipse(512, 640, 150, 168, GOLD, 7)
    ellipse(512, 676, 96, 122, CREAM)          # chest
    ellipse(392, 776, 74, 40, GOLD)            # haunches
    ellipse(632, 776, 74, 40, GOLD)
    for x in (452, 572):                       # front legs and paws
        rounded(x - 30, 660, x + 30, 812, 28, GOLD, outline=6)
        outlined_ellipse(x, 822, 52, 26, CREAM, 5)
        for toe in (-20, 0, 20):
            line(x + toe, 808, x + toe, 830, 4, INK)
    fluff(452, 806, 0.42)                      # fluff stuck to one paw

    # head: smug, calm, eyes sliding away from the evidence
    outlined_ellipse(392, 408, 52, 104, GOLD_DARK, 6)   # ears
    outlined_ellipse(632, 408, 52, 104, GOLD_DARK, 6)
    outlined_ellipse(512, 398, 138, 122, GOLD, 7)
    ellipse(512, 318, 66, 30, (244, 192, 104))          # forehead sheen
    fluff(584, 292, 0.5)                                # fluff on his head
    outlined_ellipse(512, 462, 76, 54, CREAM, 5)        # muzzle
    outlined_ellipse(512, 432, 30, 21, NOSE, 3)
    ellipse(502, 425, 9, 6, WHITE)
    line(512, 453, 512, 472, 5, INK)
    line(512, 472, 478, 486, 5, INK)                    # lopsided smirk
    line(512, 472, 548, 482, 5, INK)
    for cx in (452, 572):                               # eyes, pupils averted
        outlined_ellipse(cx, 386, 27, 31, WHITE, 4)
        ellipse(cx + 13, 392, 11, 13, NOSE)
        ellipse(cx + 17, 386, 4, 4, WHITE)
    line(420, 336, 478, 322, 9, GOLD_DARK)              # raised brows
    line(604, 336, 546, 322, 9, GOLD_DARK)
    ellipse(408, 452, 26, 15, (246, 170, 140))          # blush of innocence
    ellipse(616, 452, 26, 15, (246, 170, 140))

    # airborne fluff and one escaping spring
    for cx, cy, s in ((250, 430, 0.55), (790, 380, 0.6), (700, 250, 0.45),
                      (300, 250, 0.4), (150, 600, 0.5), (880, 580, 0.5),
                      (512, 190, 0.42), (400, 880, 0.7), (640, 886, 0.65)):
        fluff(cx, cy, s)
    for i in range(5):
        ring(716 + i * 4, 520 - i * 26, 26 - i * 2, 13, 5, (120, 120, 128))

    # speech bubble
    rounded(596, 64, 982, 196, 44, WHITE, outline=7)
    polygon([(668, 192), (612, 262), (716, 196)], INK)
    polygon([(672, 188), (630, 240), (706, 192)], WHITE)
    msg = "IT WASN'T ME."
    text(789 - text_width(msg, 5) // 2, 116, msg, 5, INK)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
