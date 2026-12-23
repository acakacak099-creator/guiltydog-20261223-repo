#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog beside a ruined Christmas dinner.

Pure-Python rasterizer (zlib + struct PNG writer, no PIL), drawn at 2x
and box-downsampled to 1024x1024 for anti-aliased edges.
"""
import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        self.px[base:base + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x * SS, (x + w) * SS - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def ring(self, cx, cy, rx, ry, thick, color):
        cx, cy, rx, ry, thick = cx * SS, cy * SS, rx * SS, ry * SS, thick * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            irx, iry = rx - thick, ry - thick
            ti = (yy - cy) / iry if iry > 0 else 2
            if abs(ti) <= 1:
                dxi = irx * math.sqrt(1 - ti * ti)
                self._span(yy, cx - dx, cx - dxi, color)
                self._span(yy, cx + dxi, cx + dx, color)
            else:
                self._span(yy, cx - dx, cx + dx, color)

    def polygon(self, pts, color):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, thick, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * SS / max(1.0, thick * SS * 0.4)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, color)

    def rounded_rect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    "Y": ["10001", "01010", "00100", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    " ": ["00000"] * 7,
}


def text(c, x, y, s, scale, color):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    c.rect(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx - x


# palette
WALL_TOP = (74, 42, 58)
WALL_BOT = (122, 66, 62)
FLOOR = (96, 58, 40)
FLOOR_D = (78, 45, 31)
CREAM = (250, 238, 214)
WHITE = (255, 252, 244)
RED = (196, 38, 44)
RED_D = (150, 26, 34)
GREEN = (34, 102, 58)
GREEN_D = (24, 78, 44)
GREEN_L = (58, 138, 76)
GOLD = (240, 184, 64)
DOG = (214, 154, 82)
DOG_D = (168, 108, 52)
DOG_DD = (128, 78, 38)
BELLY = (246, 220, 172)
INK = (38, 28, 26)
GRAVY = (116, 66, 30)
PEA = (92, 168, 66)
SILVER = (198, 204, 212)


def draw(c):
    # wall gradient + floor
    for i in range(700):
        t = i / 700
        col = tuple(int(WALL_TOP[k] + (WALL_BOT[k] - WALL_TOP[k]) * t)
                    for k in range(3))
        c.rect(0, i, 1024, 1, col)
    c.rect(0, 700, 1024, 324, FLOOR)
    for i in range(6):
        c.rect(0, 700 + i * 56, 1024, 4, FLOOR_D)
    c.ellipse(512, 950, 470, 66, (140, 44, 48))          # rug
    c.ellipse(512, 950, 420, 54, (168, 58, 56))
    c.ring(512, 950, 452, 60, 5, GOLD)

    # garland with lights across the top
    for i in range(41):
        x = 20 + i * 25
        y = 36 + 34 * math.sin(i / 40 * math.pi * 2)
        c.circle(x, y, 9, GREEN_D)
    bulb_cols = [RED, GOLD, (80, 170, 230), (240, 120, 170), PEA]
    for i in range(20):
        x = 34 + i * 50
        y = 44 + 34 * math.sin((i * 2 + 1) / 40 * math.pi * 2)
        c.circle(x, y, 8, bulb_cols[i % len(bulb_cols)])
        c.circle(x - 2, y - 2, 3, WHITE)

    # Christmas tree, left background, slightly leaning after the raid
    c.rect(96, 640, 34, 70, (92, 56, 32))
    for (cy, rx) in ((610, 150), (500, 122), (395, 92), (300, 60)):
        c.polygon([(112 - rx, cy), (112 + rx, cy), (128, cy - 170)], GREEN_D)
        c.polygon([(112 - rx + 16, cy - 6), (112 + rx - 16, cy - 6),
                   (128, cy - 160)], GREEN)
    for (x, y, col) in ((70, 560, RED), (150, 590, GOLD), (105, 470, GOLD),
                        (160, 440, RED), (90, 390, (80, 170, 230)),
                        (140, 340, RED), (118, 270, GOLD), (60, 640, RED)):
        c.circle(x, y, 13, col)
        c.circle(x - 4, y - 4, 4, WHITE)
    # star, knocked crooked
    c.polygon([(128, 108), (140, 142), (176, 142), (147, 164), (158, 198),
               (128, 176), (98, 198), (109, 164), (80, 142), (116, 142)], GOLD)
    # torn presents under tree
    c.rect(28, 700, 86, 62, RED)
    c.rect(64, 700, 14, 62, GOLD)
    c.polygon([(114, 700), (160, 724), (114, 762)], RED_D)   # ripped flap
    c.rect(150, 724, 70, 50, (52, 110, 160))
    c.rect(178, 724, 12, 50, CREAM)

    # ---- ruined dinner table, right ----
    c.rect(648, 640, 26, 250, (84, 50, 30))
    c.rect(946, 640, 26, 250, (84, 50, 30))
    c.polygon([(600, 560), (1010, 560), (986, 700), (624, 700)], WHITE)
    c.polygon([(600, 560), (1010, 560), (1002, 612), (608, 612)], RED)
    c.polygon([(700, 612), (760, 612), (748, 700), (712, 700)], (240, 226, 198))
    # gravy stain soaking the cloth
    c.ellipse(824, 636, 66, 20, GRAVY)
    c.ellipse(768, 656, 30, 12, GRAVY)
    c.rect(814, 636, 12, 44, GRAVY)
    c.circle(820, 686, 9, GRAVY)
    # turkey platter: mostly bones now
    c.ellipse(806, 548, 150, 34, SILVER)
    c.ellipse(806, 540, 132, 28, (222, 228, 236))
    c.ellipse(790, 506, 104, 52, (172, 104, 48))          # picked-over bird
    c.ellipse(758, 486, 62, 34, (198, 130, 62))
    for bx, by, ang in ((700, 470, -0.7), (884, 462, 0.8)):
        ex, ey = bx + 66 * math.sin(ang), by - 66 * math.cos(ang)
        c.line(bx, by, ex, ey, 15, CREAM)
        c.circle(ex - 9, ey, 13, CREAM)
        c.circle(ex + 9, ey, 13, CREAM)
    c.circle(868, 484, 24, (122, 66, 62))                  # bite taken out
    c.circle(884, 510, 20, (122, 66, 62))
    c.line(724, 516, 820, 500, 6, (140, 80, 36))           # carve marks
    c.line(736, 536, 824, 524, 6, (140, 80, 36))
    # tipped gravy boat + spilled peas + fallen candle
    c.polygon([(928, 556), (992, 530), (996, 560), (940, 574)], SILVER)
    c.ellipse(958, 566, 46, 12, GRAVY)
    for (x, y) in ((660, 548), (692, 566), (726, 552), (918, 590), (952, 604),
                   (640, 596), (884, 574), (700, 600)):
        c.circle(x, y, 9, PEA)
    c.line(636, 584, 700, 560, 17, CREAM)
    c.ellipse(706, 556, 16, 10, GOLD)
    # Christmas pudding with a bite, holly on top
    c.ellipse(958, 500, 52, 42, (92, 54, 34))
    c.ellipse(958, 478, 44, 20, WHITE)
    c.circle(1002, 506, 20, (122, 66, 62))
    c.circle(946, 462, 9, RED)
    c.circle(966, 458, 9, RED)
    c.ellipse(936, 466, 14, 7, GREEN_L)
    c.ellipse(978, 466, 14, 7, GREEN_L)
    # broken plate on the floor + scattered peas and a drumstick
    c.polygon([(700, 918), (800, 896), (812, 934), (724, 946)], WHITE)
    c.polygon([(826, 906), (902, 922), (884, 950), (820, 938)], (238, 232, 218))
    for (x, y) in ((676, 884), (730, 868), (862, 884), (928, 908), (640, 930),
                   (958, 862), (790, 962)):
        c.circle(x, y, 10, PEA)
    c.ellipse(918, 806, 44, 30, (172, 104, 48))
    c.line(950, 824, 996, 856, 14, CREAM)
    c.circle(988, 848, 12, CREAM)
    c.circle(1002, 862, 12, CREAM)

    # gravy paw-print trail from table to dog
    for (x, y, s) in ((612, 852, 1.0), (556, 892, 1.0), (618, 928, 0.9),
                      (540, 956, 0.9)):
        c.ellipse(x, y, 17 * s, 13 * s, GRAVY)
        for dx in (-18, -6, 6, 18):
            c.ellipse(x + dx * s, y - 20 * s, 6 * s, 8 * s, GRAVY)

    # ---- the dog, caught mid-guard ----
    # tail wagging behind, motion arcs
    c.line(548, 820, 652, 748, 44, DOG_D)
    c.circle(660, 742, 30, BELLY)
    c.line(620, 706, 672, 688, 6, (220, 180, 150))         # one wag tick
    # body sitting
    c.ellipse(392, 726, 218, 238, DOG)
    c.ellipse(392, 756, 150, 196, BELLY)
    c.ellipse(214, 856, 96, 78, DOG_D)                     # haunches
    c.ellipse(566, 856, 96, 78, DOG_D)
    # front legs + paws (one paw planted on a stolen drumstick)
    c.line(318, 760, 300, 922, 62, DOG)
    c.line(466, 760, 486, 922, 62, DOG)
    c.ellipse(196, 940, 58, 34, (172, 104, 48))            # drumstick under paw
    c.line(150, 954, 104, 980, 13, CREAM)
    c.circle(98, 972, 11, CREAM)
    c.circle(108, 990, 11, CREAM)
    c.ellipse(300, 936, 56, 30, BELLY)
    c.ellipse(492, 936, 56, 30, BELLY)
    for px in (300, 492):
        for dx in (-26, 0, 26):
            c.line(px + dx, 918, px + dx, 944, 6, DOG_DD)
    # napkin bib, gravy-stained
    c.polygon([(300, 560), (484, 560), (520, 760), (392, 824), (264, 760)],
              WHITE)
    c.polygon([(300, 560), (484, 560), (492, 600), (292, 600)], RED)
    c.ellipse(338, 700, 28, 17, GRAVY)
    c.ellipse(448, 736, 24, 15, GRAVY)
    c.rect(332, 700, 11, 40, GRAVY)
    c.circle(392, 648, 9, RED)
    c.ellipse(374, 654, 14, 7, GREEN_L)
    c.ellipse(410, 654, 14, 7, GREEN_L)
    # raised paw holding a fork, frozen mid-bite
    c.line(520, 660, 634, 556, 58, DOG)
    c.circle(644, 548, 40, BELLY)
    for dx in (-20, 0, 20):
        c.line(644 + dx, 520, 644 + dx, 544, 6, DOG_DD)
    c.line(644, 548, 700, 452, 13, SILVER)                 # fork handle
    c.line(700, 452, 716, 424, 11, SILVER)
    for dx in (-14, 0, 14):
        c.line(716 + dx, 424, 722 + dx, 384, 7, SILVER)
    c.ellipse(722, 372, 22, 16, (198, 130, 62))            # morsel on fork
    # ears, floppy and guilty-flat
    for sx in (-1, 1):
        ex = 392 + sx * 168
        for i in range(7):
            c.circle(ex + sx * i * 4, 330 + i * 34, 52 - i * 3, DOG_DD)
    # head
    c.circle(392, 392, 188, DOG)
    c.ellipse(392, 300, 150, 104, DOG)
    # muzzle with gravy beard
    c.ellipse(392, 486, 122, 84, BELLY)
    c.ellipse(340, 522, 44, 26, GRAVY)
    c.ellipse(448, 516, 36, 22, GRAVY)
    c.rect(382, 528, 15, 44, GRAVY)
    c.ellipse(392, 448, 44, 30, INK)                       # nose
    c.ellipse(378, 438, 14, 9, (120, 104, 100))
    c.line(392, 476, 392, 494, 7, INK)
    c.ellipse(392, 508, 26, 20, (96, 40, 44))             # small oops mouth
    c.ellipse(392, 518, 16, 9, (232, 130, 140))            # tongue tip
    # wide innocent eyes, pupils slid sideways toward the table
    for ex in (312, 472):
        c.ellipse(ex, 368, 46, 54, WHITE)
        c.circle(ex + 20, 356, 21, INK)
        c.circle(ex + 27, 348, 7, WHITE)
    # raised brows selling the innocence
    c.line(262, 292, 344, 272, 15, DOG_DD)
    c.line(440, 272, 522, 292, 15, DOG_DD)
    # crooked Santa hat, flopped over one ear
    c.polygon([(262, 262), (330, 128), (452, 108), (560, 196), (612, 300),
               (540, 316), (486, 224), (300, 306)], RED)
    c.polygon([(300, 306), (486, 224), (540, 316), (470, 300), (330, 330)],
              RED_D)
    c.polygon([(246, 262), (500, 196), (522, 248), (270, 320)], WHITE)
    c.circle(614, 312, 40, WHITE)
    c.circle(600, 298, 14, (238, 228, 208))
    # collar + tag
    c.polygon([(292, 552), (492, 552), (500, 586), (284, 586)], RED_D)
    c.circle(392, 600, 20, GOLD)
    c.circle(392, 600, 11, (252, 214, 110))

    # speech bubble: the defence
    c.polygon([(700, 256), (548, 372), (756, 264)], WHITE)
    c.rounded_rect(540, 84, 468, 180, 36, WHITE)
    text(c, 612, 118, "I WAS JUST", 6, INK)
    text(c, 558, 186, "GUARDING IT.", 6, RED_D)


def write_png(c, path):
    out = bytearray()
    for y in range(1024):
        out.append(0)
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for k in range(3):
                out.append((c.px[i0 + k] + c.px[i0 + 3 + k] +
                            c.px[i1 + k] + c.px[i1 + 3 + k]) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(out), 6)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    c = Canvas()
    draw(c)
    write_png(c, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
