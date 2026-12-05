#!/usr/bin/env python3
"""news-image-20261205: draw "The World Today", a 1024x1024 poster summing up
Saturday 5 December 2026 in six stories, and write it to /output/entry.png.

Pure Python 3 standard library only: the program rasterises its own 5x7 bitmap
font, draws every picture from shapes, and encodes the PNG by hand, so two
runs write byte-identical output. No network, no randomness, no clock.

    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

Stories (each first reported on 5 December 2026, as carried that day by BBC,
Reuters, AP, AFP and the wires):
  1. A US F-16 crashes near the Strait of Hormuz; the pilot is rescued by a
     US drone boat.
  2. A munitions blast at Russia's Sarov nuclear centre kills five.
  3. Riots over Papua self-rule kill 62 in Indonesia.
  4. Germany's Bundestag passes a new military service law; students strike.
  5. The US approves nuclear-powered submarines for South Korea.
  6. Congo and Rwanda sign a peace deal in Washington; fighting resumes
     within hours.
Also noted: US jobs fall 6,000 in November, India raises rates to 6%,
Joshua Wong appeals a 10-year term, a mine raid in Pakistan takes hostages,
Christine Lagarde is named to lead the World Economic Forum, and Warren
Buffett is buried in a small ceremony.
"""

import hashlib
import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 231)
INK = (20, 32, 46)
RED = (179, 58, 42)
NAVY = (31, 58, 95)
GREY = (90, 96, 104)
LIGHT_LINE = (205, 198, 184)
WHITE = (255, 255, 255)

PANELS = [
    # tag, accent, tint, headline, caption
    ("MIDDLE EAST", (46, 94, 140), (220, 233, 242),
     "F-16 CRASHES NEAR STRAIT OF HORMUZ",
     "PILOT RESCUED BY A US DRONE BOAT AFTER THE JET GOES DOWN"),
    ("RUSSIA", (179, 64, 42), (246, 221, 211),
     "BLAST AT SAROV NUCLEAR CENTRE KILLS FIVE",
     "MUNITIONS BLAST AT WEAPONS SITE; OFFICIALS SEE NO RADIATION RISK"),
    ("INDONESIA", (46, 125, 79), (221, 240, 226),
     "PAPUA SELF-RULE RIOTS KILL 62 IN INDONESIA",
     "PROTESTS OVER SELF-RULE TURN DEADLY IN EASTERN PROVINCE"),
    ("GERMANY", (32, 32, 32), (242, 227, 201),
     "GERMANY VOTES TO BRING BACK MILITARY SERVICE",
     "STUDENTS STRIKE AS BUNDESTAG PASSES THE LAW"),
    ("SOUTH KOREA", (15, 118, 110), (213, 237, 234),
     "US CLEARS NUCLEAR SUBMARINES FOR SOUTH KOREA",
     "SEOUL TO JOIN THE SMALL CLUB OF NUCLEAR SUB POWERS"),
    ("AFRICA", (124, 63, 88), (240, 230, 210),
     "CONGO-RWANDA DEAL SIGNED, FIGHTING RESUMES",
     "GUNS BACK WITHIN HOURS OF THE WASHINGTON CEREMONY"),
]

ALSO_LINES = [
    "US JOBS: -6,000 IN NOVEMBER | INDIA RAISES RATES TO 6% | BUFFETT BURIED",
    "WONG APPEALS 10-YEAR TERM | PAKISTAN MINE RAID | LAGARDE TO LEAD WEF",
]

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank. All text on the
# poster is set in capitals, so only capitals, digits and punctuation are
# defined. Written out by hand for this poster.
FONT = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    "C": (" ### ", "#   #", "#    ", "#    ", "#    ", "#   #", " ### "),
    "D": ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    "E": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    "F": ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    "G": (" ### ", "#   #", "#    ", "# ###", "#   #", "#   #", " ####"),
    "H": ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "I": (" ### ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "J": ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    "K": ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    "L": ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    "M": ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    "N": ("#   #", "##  #", "# # #", "#  ##", "#   #", "#   #", "#   #"),
    "O": (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "P": ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    "Q": (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    "R": ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    "S": (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    "T": ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    "U": ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    "V": ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    "W": ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    "X": ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    "Y": ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    "Z": ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    "0": (" ### ", "#   #", "#  ##", "# # #", "##  #", "#   #", " ### "),
    "1": ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    "2": (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    "3": ("#####", "   # ", "  #  ", "   # ", "    #", "#   #", " ### "),
    "4": ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    "5": ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    "6": ("  ## ", " #   ", "#    ", "#### ", "#   #", "#   #", " ### "),
    "7": ("#####", "    #", "   # ", "  #  ", " #   ", " #   ", " #   "),
    "8": (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    "9": (" ### ", "#   #", "#   #", " ####", "    #", "   # ", " ##  "),
    " ": ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    ".": ("     ", "     ", "     ", "     ", "     ", " ##  ", " ##  "),
    ",": ("     ", "     ", "     ", "     ", " ##  ", "  #  ", " #   "),
    ":": ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    ";": ("     ", " ##  ", " ##  ", "     ", " ##  ", "  #  ", " #   "),
    "'": ("  #  ", "  #  ", " #   ", "     ", "     ", "     ", "     "),
    "-": ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    "!": ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    "?": (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    "/": ("    #", "   # ", "   # ", "  #  ", " #   ", " #   ", "#    "),
    "&": (" ##  ", "#  # ", "# #  ", " #   ", "# # #", "#  # ", " ## #"),
    "(": ("   # ", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   # "),
    ")": (" #   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", " #   "),
    "%": ("##  #", "## # ", "    #", "   # ", "  #  ", " # ##", "#  ##"),
    "+": ("     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "),
    "=": ("     ", "     ", "#####", "     ", "#####", "     ", "     "),
    '"': (" # # ", " # # ", "     ", "     ", "     ", "     ", "     "),
    "*": ("     ", "# # #", " ### ", "#####", " ### ", "# # #", "     "),
    "_": ("     ", "     ", "     ", "     ", "     ", "     ", "#####"),
}


def text_width(text, scale):
    """Pixel width of text at the given scale (6 units per glyph, 1 gap)."""
    return len(text) * 6 * scale - scale if text else 0


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines fitting max_width pixels."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = c

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill_rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else -1
            if dx >= 0:
                self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)

    def ellipse(self, x, y, w, h, c):
        rx, ry = w / 2.0, h / 2.0
        cx, cy = x + rx, y + ry
        for yy in range(y, y + h):
            t = 1.0 - ((yy + 0.5 - cy) / ry) ** 2
            if t < 0:
                continue
            dx = rx * (t ** 0.5)
            self.fill_rect(int(cx - dx), yy, int(2 * dx) + 1, 1, c)

    def polygon(self, pts, c):
        """Scanline fill for a simple polygon given as [(x, y), ...]."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), yy, int(xs[k + 1]) - int(xs[k]) + 1, 1, c)

    def ring(self, cx, cy, r, thick, c):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick <= d <= r:
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c, align="left"):
        if align == "center":
            x -= text_width(s, scale) // 2
        elif align == "right":
            x -= text_width(s, scale)
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row, line in enumerate(glyph):
                for col, cell in enumerate(line):
                    if cell == "#":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, c)
            cx += 6 * scale
        return cx

    def rect_border(self, x, y, w, h, c, t=2):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

# ------------------------------------------------------------- illustrations
# Each draws inside a 160x200 box at (x, y). Bold flat shapes, no fine detail.

def draw_jet(cv, x, y):
    sky = (220, 233, 242)
    cv.fill_rect(x, y, 160, 200, sky)
    cv.disc(x + 128, y + 26, 16, (240, 180, 60))            # sun
    sea = (46, 94, 140)
    cv.fill_rect(x, y + 158, 160, 42, sea)
    for wy in (y + 168, y + 180, y + 192):                   # waves
        for wx in range(x + 6, x + 154, 26):
            cv.line(wx, wy, wx + 12, wy, WHITE)
    jet = (20, 32, 46)
    # fuselage, nose to the right, banking down
    cv.polygon([(x + 16, y + 84), (x + 120, y + 98), (x + 142, y + 104),
                (x + 120, y + 110), (x + 16, y + 98)], jet)
    cv.polygon([(x + 64, y + 98), (x + 96, y + 104), (x + 78, y + 126),
                (x + 60, y + 116)], jet)                    # swept wing
    cv.polygon([(x + 24, y + 80), (x + 38, y + 86), (x + 32, y + 98),
                (x + 22, y + 94)], jet)                     # tail fin
    cv.disc(x + 120, y + 102, 4, (120, 170, 210))            # cockpit
    # parachute coming down on the left: a dome canopy and its lines
    cv.disc(x + 37, y + 130, 14, (240, 120, 60))
    cv.fill_rect(x + 23, y + 130, 28, 14, sky)
    cv.line(x + 26, y + 132, x + 37, y + 150, INK)
    cv.line(x + 48, y + 132, x + 37, y + 150, INK)
    cv.disc(x + 37, y + 152, 3, INK)


def draw_blast(cv, x, y):
    cv.fill_rect(x, y, 160, 200, (246, 221, 211))
    ground = (120, 110, 100)
    cv.fill_rect(x, y + 168, 160, 32, ground)
    # research buildings
    cv.fill_rect(x + 14, y + 128, 46, 40, (90, 96, 104))
    cv.fill_rect(x + 70, y + 112, 56, 56, (70, 76, 86))
    cv.fill_rect(x + 132, y + 140, 20, 28, (90, 96, 104))
    for bx in (x + 24, x + 42, x + 82, x + 104):
        cv.fill_rect(bx, y + 138, 8, 8, (240, 220, 160))
    # explosion starburst
    cx, cy = x + 80, y + 62
    for ang in range(0, 360, 30):
        import math
        a = math.radians(ang)
        tip = (cx + int(58 * math.cos(a)), cy + int(58 * math.sin(a)))
        base_a = math.radians(ang + 14)
        base_b = math.radians(ang - 14)
        b1 = (cx + int(16 * math.cos(base_a)), cy + int(16 * math.sin(base_a)))
        b2 = (cx + int(16 * math.cos(base_b)), cy + int(16 * math.sin(base_b)))
        cv.polygon([b1, tip, b2], (240, 140, 40) if ang % 60 == 0 else (240, 90, 30))
    cv.disc(cx, cy, 22, (250, 200, 60))
    cv.disc(cx, cy, 12, (255, 240, 160))
    # smoke puffs
    for sx, sy, sr in ((x + 30, y + 40, 10), (x + 128, y + 34, 12),
                       (x + 44, y + 22, 8)):
        cv.disc(sx, sy, sr, (150, 148, 142))


def draw_crowd(cv, x, y):
    cv.fill_rect(x, y, 160, 200, (221, 240, 226))
    cv.disc(x + 130, y + 24, 14, (240, 180, 60))            # sun
    cv.fill_rect(x, y + 150, 160, 50, (120, 150, 110))      # ground
    skins = [(222, 184, 150), (190, 140, 100), (240, 205, 170),
             (170, 120, 88), (222, 184, 150)]
    shirts = [(46, 125, 79), (179, 64, 42), (31, 58, 95),
              (200, 160, 40), (124, 63, 88)]
    for i in range(5):
        hx = x + 16 + i * 30
        cv.disc(hx + 11, y + 138, 11, skins[i])
        cv.polygon([(hx, y + 200), (hx, y + 152), (hx + 22, y + 152),
                    (hx + 22, y + 200)], shirts[i])
    # placards held high
    for px, py, pc in ((x + 18, y + 78, WHITE), (x + 96, y + 66, WHITE)):
        cv.fill_rect(px, py, 44, 30, pc)
        cv.fill_rect(px + 6, py + 6, 32, 4, RED)
        cv.fill_rect(px + 6, py + 14, 24, 4, INK)
        cv.fill_rect(px + 20, py + 30, 3, 46, (90, 70, 50))
    cv.line(x + 30, y + 76, x + 30, y + 128, (90, 70, 50))


def draw_parliament(cv, x, y):
    cv.fill_rect(x, y, 160, 200, (242, 227, 201))
    cv.disc(x + 26, y + 26, 13, (240, 180, 60))
    # flag pole with black-red-gold tricolour
    cv.fill_rect(x + 78, y + 14, 3, 34, INK)
    cv.fill_rect(x + 81, y + 14, 34, 7, (20, 20, 20))
    cv.fill_rect(x + 81, y + 21, 34, 7, (200, 30, 20))
    cv.fill_rect(x + 81, y + 28, 34, 7, (240, 200, 40))
    # building: pediment, columns, base, steps
    cv.polygon([(x + 18, y + 62), (x + 142, y + 62), (x + 80, y + 44)],
               (60, 60, 60))
    cv.disc(x + 80, y + 58, 6, (240, 220, 160))
    cv.fill_rect(x + 18, y + 62, 124, 8, (60, 60, 60))
    cv.fill_rect(x + 18, y + 70, 124, 78, (150, 142, 122))
    for cx in (x + 30, x + 56, x + 82, x + 108, x + 130):
        cv.fill_rect(cx, y + 70, 8, 78, (240, 232, 214))
    cv.fill_rect(x + 62, y + 108, 36, 40, (40, 40, 40))
    cv.fill_rect(x + 10, y + 148, 140, 10, (110, 102, 86))
    cv.fill_rect(x + 4, y + 158, 152, 10, (90, 84, 70))
    cv.fill_rect(x, y + 168, 160, 32, (120, 110, 100))
    for dx in range(10, 150, 22):                            # marching dots
        cv.disc(x + dx, y + 184, 4, INK)


def draw_sub(cv, x, y):
    cv.fill_rect(x, y, 160, 200, (213, 237, 234))
    for wy in (y + 30, y + 42):                              # surface waves
        for wx in range(x + 4, x + 156, 24):
            cv.line(wx, wy, wx + 12, wy, (15, 118, 110))
    cv.fill_rect(x, y + 48, 160, 152, (24, 90, 104))         # sea
    hull = (16, 40, 56)
    cv.ellipse(x + 12, y + 96, 136, 44, hull)
    cv.polygon([(x + 12, y + 112), (x + 30, y + 96), (x + 30, y + 140),
                (x + 12, y + 128)], hull)                    # stern taper
    cv.polygon([(x + 128, y + 104), (x + 148, y + 112), (x + 148, y + 120),
                (x + 128, y + 132)], hull)                   # bow taper
    cv.fill_rect(x + 62, y + 76, 34, 24, hull)               # tower
    cv.fill_rect(x + 88, y + 62, 3, 16, hull)                # periscope
    cv.disc(x + 89, y + 60, 3, hull)
    for px in (x + 52, x + 76, x + 100):
        cv.disc(px, y + 118, 5, (180, 220, 225))             # portholes
    for bx, by, br in ((x + 30, y + 70, 4), (x + 44, y + 58, 3),
                       (x + 120, y + 66, 5), (x + 134, y + 52, 3)):
        cv.ring(bx, by, br, 2, (200, 235, 238))              # bubbles
    cv.fill_rect(x, y + 158, 160, 42, (18, 70, 84))          # deep water


def draw_dove(cv, x, y):
    cv.fill_rect(x, y, 160, 200, (240, 230, 210))
    cv.disc(x + 128, y + 26, 15, (240, 180, 60))
    # olive branch
    cv.line(x + 18, y + 176, x + 78, y + 158, (46, 125, 79))
    for lx, ly in ((x + 30, y + 172), (x + 46, y + 168), (x + 62, y + 163)):
        cv.ellipse(lx, ly - 5, 18, 9, (70, 150, 90))
    # dove body, head, beak, wing, tail
    body = WHITE
    cv.ellipse(x + 42, y + 78, 84, 52, body)
    cv.disc(x + 118, y + 82, 16, body)
    cv.polygon([(x + 132, y + 78), (x + 146, y + 84), (x + 132, y + 88)],
               (240, 140, 40))
    cv.disc(x + 122, y + 78, 3, INK)
    cv.polygon([(x + 58, y + 88), (x + 96, y + 66), (x + 108, y + 96),
                (x + 72, y + 108)], (214, 226, 238))
    cv.polygon([(x + 44, y + 92), (x + 24, y + 104), (x + 30, y + 116),
                (x + 48, y + 110)], body)
    cv.polygon([(x + 44, y + 98), (x + 20, y + 116), (x + 30, y + 124),
                (x + 50, y + 114)], (228, 236, 242))
    # cracked ground line: peace broken
    cv.line(x + 14, y + 150, x + 70, y + 150, RED)
    cv.line(x + 70, y + 150, x + 78, y + 156, RED)
    cv.line(x + 78, y + 156, x + 86, y + 150, RED)
    cv.line(x + 86, y + 150, x + 146, y + 150, RED)


DRAWERS = [draw_jet, draw_blast, draw_crowd, draw_parliament, draw_sub,
           draw_dove]

# ------------------------------------------------------------------ compose

def build():
    cv = Canvas(W, H, PAPER)
    # header
    cv.fill_rect(0, 0, W, 10, RED)
    cv.text(W // 2, 30, "THE WORLD TODAY", 6, INK, align="center")
    cv.text(W // 2, 92, "SATURDAY 5 DECEMBER 2026", 3, RED, align="center")
    cv.fill_rect(312, 126, 400, 3, LIGHT_LINE)
    cv.text(W // 2, 140, "THE DAY IN SIX STORIES", 2, GREY, align="center")
    # story grid: 2 columns x 3 rows
    px0, py0, pw, ph, gap = 20, 176, 482, 224, 20
    for i, (tag, accent, tint, headline, caption) in enumerate(PANELS):
        col, row = i % 2, i // 2
        x = px0 + col * (pw + gap)
        y = py0 + row * (ph + gap)
        cv.fill_rect(x, y, pw, ph, WHITE)
        cv.rect_border(x, y, pw, ph, LIGHT_LINE, 2)
        cv.fill_rect(x, y, pw, 6, accent)
        DRAWERS[i](cv, x + 12, y + 14)
        tx = x + 186
        cv.text(tx, y + 20, tag, 2, accent)
        cv.fill_rect(tx, y + 40, 64, 3, accent)
        lines = wrap_text(headline, 2, 282)
        ly = y + 54
        for ln in lines[:3]:
            cv.text(tx, ly, ln, 2, INK)
            ly += 20
        cv.fill_rect(tx, ly + 4, 282, 2, LIGHT_LINE)
        clines = wrap_text(caption, 2, 282)
        cy = ly + 16
        for ln in clines[:3]:
            cv.text(tx, cy, ln, 2, GREY)
            cy += 20
    # also-today strip
    sy = 900
    cv.fill_rect(20, sy, 984, 88, INK)
    cv.text(36, sy + 12, "ALSO TODAY", 2, (240, 180, 60))
    cv.text(36, sy + 38, ALSO_LINES[0], 2, WHITE)
    cv.text(36, sy + 62, ALSO_LINES[1], 2, WHITE)
    cv.fill_rect(20, 996, 984, 2, LIGHT_LINE)
    return cv


# ---------------------------------------------------------------------- png

def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * stride:(yy + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {path}: {len(data)} bytes, 1024x1024, sha256 {digest}")
    if len(data) > 1048576:
        print("picture cap: entry.png is over 1 MiB", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
