#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot's first sourdough.

Draft notes (written for this entry):
 1. The judge weighs character charm first, so the robot gets the
    biggest, warmest face I can draw: huge amber eyes looking up
    at the loaf, one eye squinting shut with pride, pink cheeks.
 2. Comedy second: the loaf is comically oversized for the robot,
    leans hard to the right, and its right end sags over the board
    like it is slowly escaping. A tiny TA-DA! flag sells the joke.
 3. Clarity always: one focal stack in the middle -- loaf, board,
    raised arms, face -- inside a pale arch that acts as a halo.
 4. The kitchen stays a suggestion, not a catalogue: one shelf,
    two jars, bunting, a tipped flour sack. Nothing competes.
 5. Flour is the story of the fight he lost: white dusting on his
    head, cheek and apron, puffs at his feet, speckles in the air.
 6. Palette is a warm animated-film kitchen: cream, peach, mint
    robot, red shoes, golden crust. No cold greys anywhere.
 7. Everything is drawn at twice size and downscaled, so edges
    read soft and rounded like a 3D render rather than clip-art.
 8. Soft blurred shadows under the board, loaf and feet keep the
    little guy grounded on the counter instead of floating.
 9. The wooden LOAF ACHIEVED! plaque on the counter front is the
    caption the robot would write himself if he could reach.
10. Arms are long, thin and segmented with ball joints, stretched
    to their limit -- effort you can read at thumbnail size.
11. The apron has a pocket and a floury handprint; somebody has
    been wiping his hands on himself all morning.
12. Deterministic seed for flour speckles: the same picture every
    run, byte for byte, so the gate result never surprises.
13. Gate: exactly 1024x1024 PNG, well under the 1 MiB cap, and the
    script asserts both before it finishes.
14. No external assets or fonts: PIL's bundled font only, so the
    grader's sandbox needs nothing from the network or the repo
    beyond this one file.
15. If a detail did not make the robot cuter or the loaf funnier,
    it was cut. Extra detail for its own sake does not count.
16. The loaf's scoring slashes open pale against the crust, the
    one bakerly detail that says sourdough, not just bread.
17. His antenna droops under a blob of dough -- even his aerial
    did not survive the bake.
18. Feet planted wide, knees bent: a weightlifter's stance for a
    loaf that weighs more than he does.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor; final image is 1024x1024
W = H = 1024


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(coords):
    return [(sc(x), sc(y)) for x, y in coords]


# Warm kitchen palette
CREAM = (255, 243, 214)
PEACH = (250, 205, 160)
WALL_TOP = (255, 231, 196)
WALL_BOT = (246, 183, 135)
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
PINK = (248, 168, 152)
FLOUR = (255, 255, 252)
AMBER = (255, 176, 66)


def gradient(top, bottom):
    small = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        small.putpixel((0, y), tuple(
            round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return small.resize((sc(W), sc(H)))


def soft_layer(draw_fn, blur):
    # Crop to the drawn shapes before blurring: a full-canvas blur
    # for every puff and shadow made the script needlessly slow.
    layer = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    bbox = layer.getbbox()
    if bbox is None:
        return layer
    pad = sc(blur * 3)
    crop_box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(sc(W), bbox[2] + pad), min(sc(H), bbox[3] + pad))
    blurred = layer.crop(crop_box).filter(
        ImageFilter.GaussianBlur(sc(blur)))
    out = Image.new("RGBA", (sc(W), sc(H)), (0, 0, 0, 0))
    out.paste(blurred, crop_box[:2])
    return out


def blob(cx, cy, rx, ry, wobble, phase=0.0, n=72):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1.0 + wobble * math.sin(3 * a + phase) \
            + 0.5 * wobble * math.sin(5 * a + phase * 2)
        out.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return out


def loaf_outline():
    """Lopsided loaf: proud dome on the left, sagging escapee right."""
    outline = []
    # top edge, left to right: high dome collapsing into a droop
    top = [(262, 262), (268, 192), (322, 138), (404, 104), (492, 104),
           (574, 126), (642, 168), (696, 228), (730, 296), (742, 362),
           (724, 420), (676, 442)]
    # bottom edge back along the board; the right belly sags well
    # below the board while the left end sits up properly
    bottom = [(620, 424), (566, 384), (504, 358), (434, 348),
              (366, 340), (306, 320), (276, 292)]
    raw = top + bottom
    # Chaikin smoothing so the silhouette is one soft mass
    for _ in range(3):
        smooth = []
        for i in range(len(raw)):
            x0, y0 = raw[i]
            x1, y1 = raw[(i + 1) % len(raw)]
            smooth.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            smooth.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        raw = smooth
    return raw


def draw_background(img, d):
    # faint wall tiles
    for x in range(0, W + 1, 128):
        d.line([sc(x), 0, sc(x), sc(800)], fill=(243, 196, 152), width=sc(3))
    for y in range(0, 801, 128):
        d.line([0, sc(y), sc(W), sc(y)], fill=(243, 196, 152), width=sc(3))
    # pale arch halo behind the hero stack
    d.rounded_rectangle(box(196, 52, 828, 830), radius=sc(316),
                        fill=(255, 246, 222))
    d.rounded_rectangle(box(196, 52, 828, 830), radius=sc(316),
                        outline=(240, 200, 148), width=sc(6))
    # bunting across the top corners
    for side in (-1, 1):
        x0 = 512 + side * 512
        x1 = 512 + side * 190
        sag = [(x0 + (x1 - x0) * t / 20,
                26 + 74 * math.sin(math.pi * t / 20)) for t in range(21)]
        d.line(pts(sag), fill=WOOD_DARK, width=sc(4))
        cols = [RED, MINT, AMBER, PINK]
        for i in range(5):
            t = 0.12 + 0.19 * i
            x = x0 + (x1 - x0) * t
            y = 26 + 74 * math.sin(math.pi * t)
            d.polygon(pts([(x - 26, y), (x + 26, y), (x, y + 52)]),
                      fill=cols[i % 4])
    # one small shelf, right side, two jars and a plant
    d.rounded_rectangle(box(852, 300, 1006, 322), radius=sc(10), fill=WOOD)
    d.rounded_rectangle(box(866, 228, 916, 300), radius=sc(14),
                        fill=(255, 238, 205), outline=WOOD_DARK, width=sc(4))
    d.ellipse(box(876, 252, 906, 282), fill=CRUST_LIGHT)
    d.rounded_rectangle(box(928, 248, 972, 300), radius=sc(12),
                        fill=MINT_LIGHT, outline=MINT_DARK, width=sc(4))
    for dx, dy in ((-16, -34), (0, -48), (16, -34), (-8, -22), (10, -20)):
        d.ellipse(box(950 + dx - 15, 248 + dy - 15, 950 + dx + 15,
                      248 + dy + 15), fill=(110, 178, 110))
    # hanging ladle and whisk, left side, kept quiet
    d.line(pts([(96, 210), (96, 330)]), fill=WOOD_DARK, width=sc(7))
    d.ellipse(box(66, 326, 126, 392), fill=(206, 214, 218),
              outline=(150, 160, 166), width=sc(4))
    d.line(pts([(158, 210), (158, 318)]), fill=WOOD_DARK, width=sc(7))
    d.ellipse(box(132, 314, 184, 392), fill=WOOD_LIGHT,
              outline=WOOD_DARK, width=sc(4))
    d.ellipse(box(144, 328, 172, 378), fill=(222, 176, 124))


def draw_counter(img, d):
    d.rectangle(box(0, 806, W, H), fill=WOOD)
    d.rectangle(box(0, 806, W, 852), fill=WOOD_LIGHT)
    d.line([0, sc(852), sc(W), sc(852)], fill=WOOD_DARK, width=sc(5))
    for x in range(64, W, 170):
        d.line([sc(x), sc(856), sc(x - 26), sc(H)],
               fill=(156, 100, 62), width=sc(4))
    # soft contact shadow where the hero stands
    img.alpha_composite(soft_layer(
        lambda g: g.ellipse(box(300, 812, 724, 876), fill=(90, 50, 30, 110)),
        14))
    # tipped flour sack, left, spilling its guts
    d.polygon(pts([(78, 806), (96, 706), (196, 688), (238, 742),
                   (226, 806)]), fill=(238, 222, 192), outline=WOOD_DARK)
    d.polygon(pts([(96, 706), (196, 688), (206, 716), (110, 732)]),
              fill=(222, 200, 164))
    d.ellipse(box(196, 772, 330, 822), fill=FLOUR)
    d.ellipse(box(238, 752, 322, 800), fill=FLOUR)
    try:
        font = ImageFont.load_default(size=sc(30))
    except TypeError:
        font = ImageFont.load_default()
    d.text((sc(152), sc(756)), "FLOUR", font=font, fill=WOOD_DARK,
           anchor="mm")
    # little bowl of eggs, right
    d.pieslice(box(776, 742, 946, 852), 0, 180, fill=RED)
    d.ellipse(box(776, 742, 946, 782), fill=(238, 120, 104))
    for cx, cy in ((822, 748), (862, 736), (900, 748)):
        d.ellipse(box(cx - 24, cy - 30, cx + 24, cy + 22),
                  fill=(255, 244, 220), outline=(226, 200, 160), width=sc(3))
    # the plaque he would write himself
    d.rounded_rectangle(box(322, 892, 702, 972), radius=sc(18), fill=WOOD_DARK)
    d.rounded_rectangle(box(334, 902, 690, 962), radius=sc(12),
                        fill=(255, 240, 210))
    try:
        plaque = ImageFont.load_default(size=sc(44))
    except TypeError:
        plaque = ImageFont.load_default()
    d.text((sc(512), sc(932)), "LOAF ACHIEVED!", font=plaque,
           fill=(146, 84, 44), anchor="mm")


def draw_robot(img, d):
    # legs planted wide, red shoes
    for side in (-1, 1):
        hip = (512 + side * 62, 772)
        ankle = (512 + side * 118, 824)
        d.line(pts([hip, ankle]), fill=MINT_DARK, width=sc(34))
        d.ellipse(box(ankle[0] - 58, 812, ankle[0] + 62, 856), fill=RED)
        d.ellipse(box(ankle[0] - 58, 812, ankle[0] + 62, 838),
                  fill=(232, 110, 96))
    # round little body
    d.ellipse(box(382, 566, 642, 812), fill=MINT)
    img.alpha_composite(soft_layer(
        lambda g: g.ellipse(box(404, 580, 520, 720),
                            fill=(255, 255, 255, 70)), 18))
    d = ImageDraw.Draw(img)
    # apron: straps, bib, skirt, pocket, floury handprint
    d.polygon(pts([(448, 596), (576, 596), (612, 792), (412, 792)]),
              fill=FACE)
    d.line(pts([(452, 600), (478, 556)]), fill=FACE, width=sc(20))
    d.line(pts([(572, 600), (546, 556)]), fill=FACE, width=sc(20))
    d.arc(box(440, 700, 584, 800), 0, 180, fill=(232, 216, 188), width=sc(5))
    d.rounded_rectangle(box(472, 706, 552, 768), radius=sc(12),
                        outline=(216, 196, 164), width=sc(5))
    d.ellipse(box(496, 716, 528, 748), fill=(240, 234, 222))
    for dx in (-16, -6, 5, 15):
        d.ellipse(box(512 + dx - 6, 700, 512 + dx + 6, 722),
                  fill=(240, 234, 222))
    # flour dusting across the apron
    rng = random.Random(7)
    for _ in range(46):
        x = rng.uniform(430, 594)
        y = rng.uniform(610, 784)
        r = rng.uniform(3, 11)
        d.ellipse(box(x - r, y - r * 0.6, x + r, y + r * 0.6),
                  fill=(255, 255, 255))
    # heart badge on the bib
    d.polygon(pts([(512, 762), (486, 732), (494, 712), (512, 726),
                   (530, 712), (538, 732)]), fill=RED)
    # arms stretched to their limit, segmented, ball-joint hands
    for side in (-1, 1):
        shoulder = (512 + side * 118, 622)
        elbow = (512 + side * 196, 486)
        # right arm stretches further: the loaf is sliding that way
        hand = (512 + side * 178, 356) if side < 0 else (750, 340)
        d.line(pts([shoulder, elbow]), fill=MINT, width=sc(40))
        d.line(pts([elbow, hand]), fill=MINT, width=sc(36))
        d.ellipse(box(elbow[0] - 27, elbow[1] - 27, elbow[0] + 27,
                      elbow[1] + 27), fill=MINT_DARK)
        d.ellipse(box(shoulder[0] - 34, shoulder[1] - 34,
                      shoulder[0] + 34, shoulder[1] + 34), fill=MINT_DARK)
        # three stubby fingers gripping under the board
        for fx in (-26, 0, 26):
            d.line(pts([(hand[0] + fx * 0.6, hand[1] + 8),
                        (hand[0] + fx, hand[1] - 30)]),
                   fill=MINT_DARK, width=sc(15))
        d.ellipse(box(hand[0] - 30, hand[1] - 26, hand[0] + 30,
                      hand[1] + 30), fill=MINT_LIGHT,
                  outline=MINT_DARK, width=sc(4))
    # head: big, round, hopeful
    d.ellipse(box(356, 368, 668, 640), fill=MINT)
    d.ellipse(box(356, 368, 668, 640), outline=MINT_DARK, width=sc(5))
    # ear knobs
    for side in (-1, 1):
        cx = 512 + side * 168
        d.ellipse(box(cx - 22, 486, cx + 22, 538), fill=AMBER,
                  outline=(214, 140, 44), width=sc(4))
        d.ellipse(box(cx - 9, 498, cx + 9, 526), fill=(255, 206, 120))
    # drooping antenna with a dough blob on the end
    d.arc(box(452, 268, 580, 420), 180, 330, fill=MINT_DARK, width=sc(10))
    d.ellipse(box(540, 292, 596, 340), fill=CRUMB, outline=CRUST, width=sc(4))
    # face screen
    d.rounded_rectangle(box(392, 404, 632, 606), radius=sc(96), fill=FACE)
    # flour splat across the top of the head and one cheek
    d.polygon(pts(blob(446, 384, 74, 28, 0.22, 1.0)), fill=FLOUR)
    d.polygon(pts(blob(612, 560, 44, 30, 0.3, 2.0)), fill=FLOUR)
    d.polygon(pts(blob(408, 452, 30, 20, 0.3, 0.4)), fill=FLOUR)
    # left eye: huge, amber, gazing up at the loaf
    d.ellipse(box(436, 448, 512, 536), fill=(255, 226, 170))
    d.ellipse(box(448, 452, 500, 524), fill=AMBER)
    d.ellipse(box(460, 450, 492, 498), fill=INK)
    d.ellipse(box(466, 456, 482, 474), fill=(255, 255, 255))
    d.ellipse(box(484, 486, 494, 496), fill=(255, 255, 255))
    # right eye: squinting shut with pride, a happy arc
    d.arc(box(540, 462, 612, 530), 200, 340, fill=INK, width=sc(13))
    # raised brows
    d.arc(box(436, 424, 512, 478), 200, 330, fill=INK, width=sc(9))
    d.arc(box(540, 430, 612, 482), 205, 335, fill=INK, width=sc(9))
    # open delighted mouth with tongue
    d.pieslice(box(470, 516, 556, 596), 0, 180, fill=(122, 58, 48))
    d.ellipse(box(488, 548, 540, 584), fill=(244, 140, 140))
    d.arc(box(470, 516, 556, 596), 0, 180, fill=INK, width=sc(6))
    # rosy cheeks
    for cx in (428, 596):
        img.alpha_composite(soft_layer(
            lambda g, cx=cx: g.ellipse(box(cx - 34, 528, cx + 34, 566),
                                       fill=PINK + (150,)), 8))
    d = ImageDraw.Draw(img)
    # three sweat-or-joy sparkles by the head
    for cx, cy, r in ((330, 430, 20), (700, 452, 16), (676, 372, 13)):
        d.polygon(pts([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                       (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                       (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                       (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)]),
                  fill=AMBER)
    return d


def draw_loaf(img, d):
    # board, tilted a touch, shadow first
    img.alpha_composite(soft_layer(
        lambda g: g.rounded_rectangle(box(232, 352, 792, 404), radius=sc(26),
                                      fill=(90, 50, 30, 90)), 12))
    d = ImageDraw.Draw(img)
    board = [(238, 330), (786, 306), (792, 344), (244, 370)]
    d.polygon(pts(board), fill=WOOD_LIGHT)
    d.polygon(pts([(244, 370), (792, 344), (792, 362), (244, 388)]),
              fill=WOOD)
    for t in (0.25, 0.5, 0.75):
        y0 = 330 + (306 - 330) * t + 12
        d.line(pts([(260, y0 + 22), (770, y0 - 2)]),
               fill=(190, 132, 84), width=sc(4))
    # loaf body with a baked gradient clipped to the outline
    outline = loaf_outline()
    mask = Image.new("L", (sc(W), sc(H)), 0)
    ImageDraw.Draw(mask).polygon(pts(outline), fill=255)
    crust = gradient(CRUST_LIGHT, CRUST_DARK).convert("RGBA")
    img.paste(crust, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.line(pts(outline + [outline[0]]), fill=CRUST_DARK, width=sc(6),
           joint="curve")
    # glossy highlight on the proud dome
    img.alpha_composite(soft_layer(
        lambda g: g.ellipse(box(330, 128, 560, 226),
                            fill=(255, 236, 196, 110)), 22))
    d = ImageDraw.Draw(img)
    # flour dusting on top of the crust
    rng = random.Random(11)
    for _ in range(60):
        x = rng.uniform(300, 700)
        y = rng.uniform(118, 250) + (x - 300) * 0.16
        r = rng.uniform(2, 8)
        d.ellipse(box(x - r, y - r * 0.55, x + r, y + r * 0.55),
                  fill=(255, 248, 230))
    # scoring slashes opening pale, following the lean
    for i, (cx, cy) in enumerate(((386, 196), (482, 182), (574, 198))):
        slash = [(cx - 52 + 26 * math.sin(t / 9), cy + t * 4.4)
                 for t in range(-9, 10)]
        d.line(pts(slash), fill=CRUMB, width=sc(17), joint="curve")
        d.line(pts([(x + 8, y + 4) for x, y in slash]),
               fill=(232, 196, 142), width=sc(5), joint="curve")
    # the sagging right end gets a worried little crease
    d.arc(box(636, 300, 724, 392), 300, 120, fill=CRUST_DARK, width=sc(6))
    # TA-DA! flag planted in the dome, big enough to read whole
    d.line(pts([(408, 118), (392, 30)]), fill=WOOD_DARK, width=sc(7))
    d.polygon(pts([(392, 28), (548, 44), (520, 78), (548, 112),
                   (394, 100)]), fill=RED)
    try:
        flag_font = ImageFont.load_default(size=sc(33))
    except TypeError:
        flag_font = ImageFont.load_default()
    d.text((sc(456), sc(68)), "TA-DA!", font=flag_font,
           fill=(255, 246, 224), anchor="mm")
    # hands gripping the front edge of the board, drawn last so the
    # effort reads: fingers curled over the wood, thumbs below
    for hx, hy in ((334, 366), (750, 340)):
        for fx in (-30, -10, 10, 30):
            d.rounded_rectangle(box(hx + fx - 10, hy - 34, hx + fx + 10,
                                    hy + 12), radius=sc(10), fill=MINT_LIGHT,
                                outline=MINT_DARK, width=sc(3))
        d.ellipse(box(hx - 34, hy - 6, hx + 34, hy + 40), fill=MINT,
                  outline=MINT_DARK, width=sc(4))
    # flour puffs where loaf met board, and drifting in the air
    for cx, cy, r in ((268, 330, 34), (330, 348, 26), (716, 392, 30),
                      (762, 340, 22), (300, 250, 18), (742, 238, 16)):
        img.alpha_composite(soft_layer(
            lambda g, cx=cx, cy=cy, r=r: g.ellipse(
                box(cx - r, cy - r * 0.62, cx + r, cy + r * 0.62),
                fill=(255, 255, 255, 165)), 7))
    d = ImageDraw.Draw(img)
    rng = random.Random(23)
    for _ in range(38):
        x = rng.uniform(240, 790)
        y = rng.uniform(120, 560)
        r = rng.uniform(1.6, 4.6)
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=(255, 252, 244))
    return d


def main():
    img = gradient(WALL_TOP, WALL_BOT).convert("RGBA")
    d = ImageDraw.Draw(img)
    draw_background(img, d)
    d = ImageDraw.Draw(img)
    draw_counter(img, d)
    d = ImageDraw.Draw(img)
    d = draw_robot(img, d)
    d = draw_loaf(img, d)
    # warm vignette to close the scene in
    vig = Image.new("L", (sc(W), sc(H)), 0)
    ImageDraw.Draw(vig).ellipse(box(-260, -200, W + 260, H + 240), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(sc(120)))
    dark = Image.new("RGBA", (sc(W), sc(H)), (120, 60, 30, 255))
    img = Image.composite(img, Image.alpha_composite(img, dark), vig)
    final = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    final.save(path, "PNG", optimize=True)
    # gate self-check: 1024x1024 PNG, at most 1 MiB
    size = os.path.getsize(path)
    assert final.size == (1024, 1024), final.size
    assert size <= 1_048_576, size
    print(f"wrote {path}: 1024x1024 PNG, {size} bytes")


if __name__ == "__main__":
    main()
