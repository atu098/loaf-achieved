#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough.

Repair notes (why this file looks the way it does):
 1. The first version drew with PIL. The grading sandbox runs a
    pinned python3.13 image with no third-party packages, so
    `from PIL import Image` died with exit 1 before a single
    pixel was drawn. Lesson learned the hard way.
 2. This rewrite uses the standard library only: a hand-rolled
    RGB canvas, cartoon shape primitives stamped pixel by
    pixel, and a PNG encoder built on zlib + struct. Nothing
    to install, nothing to import beyond os/math/random/zlib.
 3. The scene itself is unchanged in spirit: a tiny mint robot,
    dusted head to toe in flour, hoisting a comically lopsided
    sourdough that leans right and sags over the board.
 4. Charm first: huge amber eye gazing up at the loaf, the
    other eye squinting shut with pride, pink cheeks, open
    delighted mouth, antenna drooping under a blob of dough.
 5. Comedy second: the loaf is bigger than the robot, a TA-DA!
    flag is planted in the dome, and a wooden LOAF ACHIEVED!
    plaque on the counter front captions the whole triumph.
 6. Clarity always: one focal stack in the middle -- loaf,
    board, raised arms, face -- inside a pale arch halo, with
    the kitchen kept to a suggestion (shelf, jars, bunting,
    tipped flour sack, bowl of eggs) so nothing competes.
 7. Flour tells the story of the fight he lost: splats on his
    head and cheek, dusting across the apron, a floury
    handprint on the pocket, puffs at the board, speckles
    drifting in the air, a spilled sack on the counter.
 8. Palette stays a warm animated-film kitchen: cream, peach,
    mint robot, red shoes, golden crust. No cold greys.
 9. Everything is drawn at twice size and box-downscaled, so
    edges read soft and rounded instead of clip-art jagged.
10. Soft translucent shadows under board, loaf and feet keep
    the little guy grounded on the counter, not floating.
11. Arms are long, thin and segmented with ball joints,
    stretched to their limit -- effort readable at thumbnail.
12. Feet planted wide, knees bent: a weightlifter's stance
    for a loaf that plainly weighs more than he does.
13. Text is a tiny hand-drawn 5x7 bitmap font, just the
    letters this picture needs. No font files, no assets.
14. Deterministic seeds for every speckle: the same picture
    byte for byte on every run, so the gate never surprises.
15. Gate: exactly 1024x1024 PNG, at most 1 MiB, written to
    $MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png),
    and the script asserts size and dimensions before exit.
16. Flat colours and a banded wall gradient keep the PNG far
    under the cap even with plain zlib compression.
17. The loaf's scoring slashes open pale against the crust:
    the one bakerly detail that says sourdough, not bread.
18. If a detail did not make the robot cuter or the loaf
    funnier, it was cut. Extra detail does not count.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024          # final picture size, fixed by the gate
SS = 2                # supersample factor for soft edges
CAP_BYTES = 1_048_576  # gate: at most 1 MiB

# Warm kitchen palette (name, rgb) -- no cold greys anywhere.
CREAM = (255, 243, 214)
WALL_TOP = (255, 231, 196)
WALL_BOT = (246, 183, 135)
TILE_LINE = (243, 196, 152)
ARCH = (255, 246, 222)
ARCH_EDGE = (240, 200, 148)
WOOD = (176, 116, 72)
WOOD_DARK = (140, 86, 52)
WOOD_LIGHT = (205, 150, 98)
MINT = (126, 199, 178)
MINT_DARK = (84, 160, 140)
MINT_LIGHT = (178, 228, 210)
FACE = (255, 250, 238)
INK = (74, 48, 40)
CRUST = (214, 138, 62)
CRUST_DARK = (172, 98, 40)
CRUST_LIGHT = (240, 178, 96)
CRUMB = (252, 231, 190)
RED = (216, 84, 72)
RED_LIGHT = (232, 110, 96)
PINK = (248, 168, 152)
FLOUR = (255, 255, 252)
AMBER = (255, 176, 66)
LEAF = (110, 178, 110)
STEEL = (206, 214, 218)
STEEL_EDGE = (150, 160, 166)
SACK = (238, 222, 192)
SACK_SHADE = (222, 200, 164)
SHADOW = (90, 50, 30)


class Canvas:
    """Minimal RGB canvas; logical 1024 coords, stored at SSx."""

    def __init__(self, background):
        self.w = W * SS
        self.h = H * SS
        self.px = bytearray(background * (self.w * self.h))

    # -- low level -------------------------------------------------
    def _row(self, x0, x1, y, colour):
        # Fill one stored-pixel row span, clipped to the canvas.
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def blend_px(self, x, y, colour, alpha):
        # Alpha-blend one stored pixel; alpha is 0..255.
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            inv = 255 - alpha
            self.px[i] = (colour[0] * alpha + self.px[i] * inv) // 255
            self.px[i + 1] = (colour[1] * alpha + self.px[i + 1] * inv) // 255
            self.px[i + 2] = (colour[2] * alpha + self.px[i + 2] * inv) // 255

    # -- shapes (logical coordinates in, supersampled inside) -----
    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._row(int(x0 * SS), int(x1 * SS), y, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        # Scanline ellipse: one span per stored row.
        cy_s, ry_s = cy * SS, max(1.0, ry * SS)
        for y in range(int(cy_s - ry_s), int(cy_s + ry_s) + 1):
            t = (y - cy_s) / ry_s
            if abs(t) > 1:
                continue
            span = int(rx * SS * math.sqrt(1 - t * t))
            self._row(int(cx * SS) - span, int(cx * SS) + span, y, colour)

    def ellipse_blend(self, cx, cy, rx, ry, colour, alpha):
        # Translucent ellipse for shadows, cheeks and flour puffs.
        # Alpha fades toward the rim so edges stay soft.
        cy_s, ry_s = cy * SS, max(1.0, ry * SS)
        for y in range(int(cy_s - ry_s), int(cy_s + ry_s) + 1):
            t = (y - cy_s) / ry_s
            if abs(t) > 1:
                continue
            span = int(rx * SS * math.sqrt(1 - t * t))
            for x in range(int(cx * SS) - span, int(cx * SS) + span + 1):
                u = (x - cx * SS) / max(1.0, rx * SS)
                fall = max(0.0, 1.0 - (u * u + t * t))
                self.blend_px(x, y, colour, int(alpha * fall))

    def rounded_rect(self, x0, y0, x1, y1, radius, colour):
        # Body plus four corner circles reads as rounded corners.
        self.rect(x0 + radius, y0, x1 - radius, y1, colour)
        self.rect(x0, y0 + radius, x1, y1 - radius, colour)
        for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                       (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
            self.ellipse(cx, cy, radius, radius, colour)

    def polygon(self, points, colour):
        # Scanline fill: intersect each logical row with the edges.
        ys = [p[1] for p in points]
        for ly in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay <= ly < by) or (by <= ly < ay):
                    nodes.append(ax + (ly - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                for y in range(ly * SS, ly * SS + SS):
                    self._row(int(a * SS), int(b * SS), y, colour)

    def line(self, x0, y0, x1, y1, thickness, colour):
        # Thick line: stamp small ellipses along the segment.
        dist = max(abs(x1 - x0), abs(y1 - y0), 1)
        steps = int(dist * 2)
        for s in range(steps + 1):
            x = x0 + (x1 - x0) * s / steps
            y = y0 + (y1 - y0) * s / steps
            self.ellipse(x, y, thickness, thickness, colour)

    def polyline(self, points, thickness, colour):
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            self.line(ax, ay, bx, by, thickness, colour)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, thickness, colour):
        # Elliptical arc, angles in degrees, 0 = east, 90 = south.
        # Step count scales with radius or big arcs turn dotted.
        steps = max(72, int((rx + ry) * 2.5))
        for s in range(steps + 1):
            ang = math.radians(start_deg + (end_deg - start_deg) * s / steps)
            self.ellipse(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                         thickness, thickness, colour)

    def ring(self, cx, cy, rx, ry, thickness, colour):
        self.arc(cx, cy, rx, ry, 0, 360, thickness, colour)

    def downscale(self):
        # Box-average SSxSS blocks back to the final 1024x1024.
        out = bytearray(W * H * 3)
        src, sw = self.px, self.w
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * W + x) * 3
                n = SS * SS
                out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
        return out


# Tiny 5x7 bitmap font: only the letters this picture needs.
# Each glyph is 7 rows of 5 bits, '#' = ink. Hand-drawn, chunky
# on purpose -- it should read like painted sign lettering.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(c, cx, cy, text, scale, colour):
    """Centred bitmap text; scale = logical px per font pixel."""
    width = len(text) * 6 * scale - scale
    x = cx - width / 2
    y = cy - 7 * scale / 2
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "#":
                    c.rect(x + col_i * scale, y + row_i * scale,
                           x + (col_i + 1) * scale - 1,
                           y + (row_i + 1) * scale - 1, colour)
        x += 6 * scale


def blob(cx, cy, rx, ry, wobble, phase=0.0, n=48):
    """Wobbly closed outline, for flour splats that look splatted."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1.0 + wobble * math.sin(3 * a + phase) \
            + 0.5 * wobble * math.sin(5 * a + phase * 2)
        out.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return out


def chaikin(points, rounds=3):
    """Corner-cutting smoothing: angular sketch in, soft mass out."""
    raw = points
    for _ in range(rounds):
        smooth = []
        for i in range(len(raw)):
            x0, y0 = raw[i]
            x1, y1 = raw[(i + 1) % len(raw)]
            smooth.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            smooth.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        raw = smooth
    return raw


def draw_background(c):
    """Warm wall, tile lines, arch halo, bunting, shelf, utensils."""
    # Banded vertical gradient: 32 flat bands compress far
    # better than a per-pixel gradient and still read as light.
    bands = 32
    for i in range(bands):
        t = i / (bands - 1)
        colour = tuple(round(WALL_TOP[k] + (WALL_BOT[k] - WALL_TOP[k]) * t)
                       for k in range(3))
        c.rect(0, i * 806 // bands, W, (i + 1) * 806 // bands, colour)
    # Faint wall tiles behind everything.
    for x in range(0, W + 1, 128):
        c.line(x, 0, x, 800, 1.5, TILE_LINE)
    for y in range(0, 801, 128):
        c.line(0, y, W, y, 1.5, TILE_LINE)
    # Pale arch halo behind the hero stack: instant focal point.
    c.rounded_rect(196, 52, 828, 830, 316, ARCH)
    c.arc(512, 368, 316, 316, 180, 360, 3, ARCH_EDGE)
    c.line(196, 368, 196, 820, 3, ARCH_EDGE)
    c.line(828, 368, 828, 820, 3, ARCH_EDGE)
    # Bunting sagging in from both top corners.
    for side in (-1, 1):
        x0 = 512 + side * 512
        x1 = 512 + side * 190
        sag = [(x0 + (x1 - x0) * t / 20, 26 + 74 * math.sin(math.pi * t / 20))
               for t in range(21)]
        c.polyline(sag, 2, WOOD_DARK)
        cols = [RED, MINT, AMBER, PINK]
        for i in range(5):
            t = 0.12 + 0.19 * i
            x = x0 + (x1 - x0) * t
            y = 26 + 74 * math.sin(math.pi * t)
            c.polygon([(x - 26, y), (x + 26, y), (x, y + 52)], cols[i % 4])
    # One small shelf, right side: two jars and a plant.
    c.rounded_rect(852, 300, 1006, 322, 10, WOOD)
    c.rounded_rect(866, 228, 916, 300, 14, (255, 238, 205))
    c.ring(891, 264, 25, 36, 2, WOOD_DARK)
    c.ellipse(891, 267, 15, 15, CRUST_LIGHT)
    c.rounded_rect(928, 248, 972, 300, 12, MINT_LIGHT)
    c.ring(950, 274, 22, 26, 2, MINT_DARK)
    for dx, dy in ((-16, -34), (0, -48), (16, -34), (-8, -22), (10, -20)):
        c.ellipse(950 + dx, 248 + dy, 15, 15, LEAF)
    # Hanging ladle and whisk, left side, kept quiet.
    c.line(96, 210, 96, 330, 3.5, WOOD_DARK)
    c.ellipse(96, 359, 30, 33, STEEL)
    c.ring(96, 359, 30, 33, 2, STEEL_EDGE)
    c.line(158, 210, 158, 318, 3.5, WOOD_DARK)
    c.ellipse(158, 353, 26, 39, WOOD_LIGHT)
    c.ellipse(158, 353, 14, 25, (222, 176, 124))


def draw_counter(c):
    """Wooden counter, flour sack, egg bowl, and the plaque."""
    c.rect(0, 806, W, H, WOOD)
    c.rect(0, 806, W, 852, WOOD_LIGHT)
    c.line(0, 852, W, 852, 2.5, WOOD_DARK)
    for x in range(64, W, 170):
        c.line(x, 856, x - 26, H, 2, (156, 100, 62))
    # Soft contact shadow where the hero stands.
    c.ellipse_blend(512, 844, 212, 32, SHADOW, 110)
    # Tipped flour sack, left, spilling its guts.
    c.polygon([(78, 806), (96, 706), (196, 688), (238, 742), (226, 806)], SACK)
    c.polyline([(78, 806), (96, 706), (196, 688), (238, 742), (226, 806)],
               2, WOOD_DARK)
    c.polygon([(96, 706), (196, 688), (206, 716), (110, 732)], SACK_SHADE)
    c.ellipse(263, 797, 67, 25, FLOUR)
    c.ellipse(280, 776, 42, 24, FLOUR)
    draw_text(c, 152, 756, "FLOUR", 3.2, WOOD_DARK)
    # Little bowl of eggs, right.
    c.polygon(chaikin([(776, 762), (946, 762), (920, 830), (802, 830)], 2), RED)
    c.ellipse(861, 762, 85, 20, (238, 120, 104))
    for cx, cy in ((822, 748), (862, 736), (900, 748)):
        c.ellipse(cx, cy, 24, 26, (255, 244, 220))
        c.ring(cx, cy, 24, 26, 1.5, (226, 200, 160))
    # The plaque he would write himself if he could reach.
    c.rounded_rect(322, 892, 702, 972, 18, WOOD_DARK)
    c.rounded_rect(334, 902, 690, 962, 12, (255, 240, 210))
    # 14 glyphs at scale 4.0 = 332px wide, fits the 356px inset.
    draw_text(c, 512, 932, "LOAF ACHIEVED!", 4.0, (146, 84, 44))


def draw_robot(c):
    """The hero: mint body, apron, stretched arms, hopeful face."""
    # Legs planted wide, red shoes, weightlifter stance.
    for side in (-1, 1):
        hip = (512 + side * 62, 772)
        ankle = (512 + side * 118, 824)
        c.line(hip[0], hip[1], ankle[0], ankle[1], 17, MINT_DARK)
        c.ellipse(ankle[0] + 2, 834, 60, 22, RED)
        c.ellipse(ankle[0] + 2, 825, 60, 13, RED_LIGHT)
    # Round little body with a soft sheen on the left.
    c.ellipse(512, 689, 130, 123, MINT)
    c.ellipse_blend(462, 650, 58, 70, (255, 255, 255), 70)
    # Apron: straps, bib, skirt, pocket, floury handprint.
    c.polygon([(448, 596), (576, 596), (612, 792), (412, 792)], FACE)
    c.line(452, 600, 478, 556, 10, FACE)
    c.line(572, 600, 546, 556, 10, FACE)
    c.arc(512, 750, 72, 50, 0, 180, 2.5, (232, 216, 188))
    c.rounded_rect(472, 706, 552, 768, 12, (250, 244, 230))
    c.arc(512, 737, 40, 31, 0, 360, 2.5, (216, 196, 164))
    c.ellipse(512, 732, 16, 16, (240, 234, 222))
    for dx in (-16, -6, 5, 15):
        c.ellipse(512 + dx, 711, 6, 11, (240, 234, 222))
    # Flour dusting scattered across the apron.
    rng = random.Random(7)
    for _ in range(46):
        x = rng.uniform(430, 594)
        y = rng.uniform(610, 784)
        r = rng.uniform(3, 11)
        c.ellipse(x, y, r, r * 0.6, (255, 255, 255))
    # Heart badge stitched on the bib.
    c.polygon([(512, 762), (486, 732), (494, 712), (512, 726),
               (530, 712), (538, 732)], RED)
    # Arms stretched to their limit, segmented, ball joints.
    # The right arm stretches further: the loaf slides that way.
    for side in (-1, 1):
        shoulder = (512 + side * 118, 622)
        elbow = (512 + side * 196, 486)
        hand = (512 + side * 178, 356) if side < 0 else (750, 340)
        c.line(shoulder[0], shoulder[1], elbow[0], elbow[1], 20, MINT)
        c.line(elbow[0], elbow[1], hand[0], hand[1], 18, MINT)
        c.ellipse(elbow[0], elbow[1], 27, 27, MINT_DARK)
        c.ellipse(shoulder[0], shoulder[1], 34, 34, MINT_DARK)
        for fx in (-26, 0, 26):
            c.line(hand[0] + fx * 0.6, hand[1] + 8,
                   hand[0] + fx, hand[1] - 30, 7.5, MINT_DARK)
        c.ellipse(hand[0], hand[1] + 2, 30, 28, MINT_LIGHT)
        c.ring(hand[0], hand[1] + 2, 30, 28, 2, MINT_DARK)
    # Head: big, round, hopeful.
    c.ellipse(512, 504, 156, 136, MINT)
    c.ring(512, 504, 156, 136, 2.5, MINT_DARK)
    # Ear knobs, amber, like little volume dials.
    for side in (-1, 1):
        cx = 512 + side * 168
        c.ellipse(cx, 512, 22, 26, AMBER)
        c.ring(cx, 512, 22, 26, 2, (214, 140, 44))
        c.ellipse(cx, 512, 9, 14, (255, 206, 120))
    # Drooping antenna with a dough blob on the end.
    c.arc(516, 344, 64, 76, 180, 330, 5, MINT_DARK)
    c.ellipse(568, 316, 28, 24, CRUMB)
    c.ring(568, 316, 28, 24, 2, CRUST)
    # Face screen, warm cream.
    c.rounded_rect(392, 404, 632, 606, 96, FACE)
    # Flour splats: top of head, one cheek, one temple.
    c.polygon(blob(446, 384, 74, 28, 0.22, 1.0), FLOUR)
    c.polygon(blob(612, 560, 44, 30, 0.3, 2.0), FLOUR)
    c.polygon(blob(408, 452, 30, 20, 0.3, 0.4), FLOUR)
    # Left eye: huge, amber, gazing up at the loaf.
    c.ellipse(474, 492, 38, 44, (255, 226, 170))
    c.ellipse(474, 488, 26, 36, AMBER)
    c.ellipse(476, 474, 16, 24, INK)
    c.ellipse(470, 465, 8, 9, (255, 255, 255))
    c.ellipse(486, 491, 5, 5, (255, 255, 255))
    # Right eye: squinting shut with pride, a happy arc.
    c.arc(576, 496, 36, 34, 200, 340, 6.5, INK)
    # Raised brows, both of them, he cannot believe it either.
    c.arc(474, 451, 38, 27, 200, 330, 4.5, INK)
    c.arc(576, 456, 36, 26, 205, 335, 4.5, INK)
    # Open delighted mouth with tongue.
    c.polygon(chaikin([(470, 540), (556, 540), (540, 592), (486, 592)], 2),
              (122, 58, 48))
    c.ellipse(514, 566, 26, 18, (244, 140, 140))
    c.arc(513, 556, 43, 40, 0, 180, 3, INK)
    # Rosy cheeks, soft-edged.
    for cx in (428, 596):
        c.ellipse_blend(cx, 547, 34, 19, PINK, 150)
    # Three joy sparkles by the head.
    for cx, cy, r in ((330, 430, 20), (700, 452, 16), (676, 372, 13)):
        c.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                   (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                   (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                   (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], AMBER)


def loaf_outline():
    """Lopsided loaf: proud dome on the left, sagging escapee right."""
    # Top edge, left to right: high dome collapsing into a droop.
    top = [(262, 262), (268, 192), (322, 138), (404, 104), (492, 104),
           (574, 126), (642, 168), (696, 228), (730, 296), (742, 362),
           (724, 420), (676, 442)]
    # Bottom edge back along the board; the right belly sags well
    # below the board while the left end sits up properly.
    bottom = [(620, 424), (566, 384), (504, 358), (434, 348),
              (366, 340), (306, 320), (276, 292)]
    return chaikin(top + bottom, 3)


def draw_loaf(c):
    """Board, golden loaf, slashes, flag, gripping fingers, puffs."""
    # Board shadow first, then the tilted board itself.
    c.ellipse_blend(512, 378, 280, 26, SHADOW, 90)
    c.polygon([(238, 330), (786, 306), (792, 344), (244, 370)], WOOD_LIGHT)
    c.polygon([(244, 370), (792, 344), (792, 362), (244, 388)], WOOD)
    for t in (0.25, 0.5, 0.75):
        y0 = 330 + (306 - 330) * t + 12
        c.line(260, y0 + 22, 770, y0 - 2, 2, (190, 132, 84))
    # Loaf body: crust colour, darker belly band, pale dome sheen.
    outline = loaf_outline()
    c.polygon(outline, CRUST)
    # No clip mask in this little canvas, so shading is done with
    # soft translucent ellipses kept safely inside the outline.
    c.ellipse_blend(445, 177, 115, 49, (255, 236, 196), 110)
    c.ellipse_blend(640, 360, 90, 70, CRUST_DARK, 90)
    c.polyline(outline + [outline[0]], 3, CRUST_DARK)
    # Flour dusting on top of the crust.
    rng = random.Random(11)
    for _ in range(60):
        x = rng.uniform(300, 700)
        y = rng.uniform(118, 250) + (x - 300) * 0.16
        r = rng.uniform(2, 8)
        c.ellipse(x, y, r, r * 0.55, (255, 248, 230))
    # Scoring slashes opening pale, following the lean.
    for cx, cy in ((386, 196), (482, 182), (574, 198)):
        slash = [(cx - 52 + 26 * math.sin(t / 9), cy + t * 4.4)
                 for t in range(-9, 10)]
        c.polyline(slash, 8.5, CRUMB)
        c.polyline([(x + 8, y + 4) for x, y in slash], 2.5, (232, 196, 142))
    # The sagging right end gets a worried little crease.
    c.arc(680, 346, 44, 46, 300, 120, 3, CRUST_DARK)
    # TA-DA! flag planted in the dome, big enough to read whole.
    c.line(408, 118, 392, 30, 3.5, WOOD_DARK)
    c.polygon([(392, 28), (548, 44), (520, 78), (548, 112), (394, 100)], RED)
    draw_text(c, 462, 70, "TA-DA!", 3.4, (255, 246, 224))
    # Fingers curled over the front edge of the board, drawn last
    # so the effort reads: fingertips on top, thumbs below.
    for hx, hy in ((334, 366), (750, 340)):
        for fx in (-30, -10, 10, 30):
            c.rounded_rect(hx + fx - 10, hy - 34, hx + fx + 10, hy + 12,
                           10, MINT_LIGHT)
            c.arc(hx + fx, hy - 11, 10, 23, 0, 360, 1.5, MINT_DARK)
        c.ellipse(hx, hy + 17, 34, 23, MINT)
        c.ring(hx, hy + 17, 34, 23, 2, MINT_DARK)
    # Flour puffs where loaf met board, and drifting in the air.
    for cx, cy, r in ((268, 330, 34), (330, 348, 26), (716, 392, 30),
                      (762, 340, 22), (300, 250, 18), (742, 238, 16)):
        c.ellipse_blend(cx, cy, r, r * 0.62, (255, 255, 255), 165)
    rng = random.Random(23)
    for _ in range(38):
        x = rng.uniform(240, 790)
        y = rng.uniform(120, 560)
        r = rng.uniform(1.6, 4.6)
        c.ellipse(x, y, r, r, (255, 252, 244))


def encode_png(pixels):
    """Encode raw RGB rows as a PNG: signature, IHDR, IDAT, IEND."""
    def chunk(tag, data):
        # Length, tag, data, CRC32 of tag+data -- the PNG recipe.
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter type 0 (None) on every row
        raw += pixels[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    c = Canvas(CREAM)
    draw_background(c)
    draw_counter(c)
    draw_robot(c)
    draw_loaf(c)
    png = encode_png(c.downscale())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    # Gate self-check: whole PNG, 1024x1024, at most 1 MiB.
    assert png[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    width, height = struct.unpack(">II", png[16:24])
    assert (width, height) == (1024, 1024), (width, height)
    size = os.path.getsize(path)
    assert size <= CAP_BYTES, size
    print(f"wrote {path}: 1024x1024 PNG, {size} bytes")


if __name__ == "__main__":
    main()
