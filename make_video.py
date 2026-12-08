#!/usr/bin/env python3
"""ASTRAL AGE — pilot for an 80s New Age space-magic fantasy series.

This program makes the whole entry itself: every frame is drawn from
code (nebula skies, chrome geometry, glowing sigils, and one original
hooded traveller, the Star Pilgrim, who opens the minute and closes
it) and every sound is synthesised from oscillators (detuned synth
pads, a slow pentatonic arpeggio, sub bass, star shimmer). No clips,
art, music, logos, characters or people are borrowed from anywhere.

Running it writes video.mp4 (720x1280 vertical, 60 seconds, H.264 +
AAC) next to this file and prints the path. It needs Pillow, numpy
and ffmpeg on PATH.
"""

import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 720, 1280, 24, 60.0
SCENE = DUR / 8.0                      # eight shots, one per still
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
rng = np.random.default_rng(19840714)   # fixed seed: same film every run


# ---------------------------------------------------------------- sky

def sky(stops):
    """Vertical gradient from (position, (r, g, b)) stops."""
    ys = np.linspace(0.0, 1.0, H)
    cols = np.zeros((H, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1)
        t = ((ys[m] - p0) / max(p1 - p0, 1e-6))[:, None]
        cols[m] = np.array(c0) * (1 - t) + np.array(c1) * t
    cols[ys < stops[0][0]] = stops[0][1]
    cols[ys > stops[-1][0]] = stops[-1][1]
    return Image.fromarray(np.repeat(cols[:, None, :], W, axis=1)
                           .astype(np.uint8))


def nebula(img, blobs):
    """Soft additive colour clouds: (x, y, radius, colour, strength)."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x, y, r, col, s in blobs:
        d.ellipse([x - r, y - r * 0.62, x + r, y + r * 0.62],
                  fill=tuple(int(c * s) for c in col))
    layer = layer.filter(ImageFilter.GaussianBlur(90))
    return Image.fromarray(np.clip(
        np.asarray(img, dtype=np.int32) + np.asarray(layer, dtype=np.int32),
        0, 255).astype(np.uint8))


def star_field(n=420, ymax=H):
    xs = rng.uniform(0, W, n)
    ys = rng.uniform(0, ymax, n) ** 1.15 / (ymax ** 0.15)
    return xs, ys, rng.uniform(0.35, 1.0, n), rng.uniform(0, 6.28, n)


def draw_stars(arr, field, t):
    xs, ys, base, phase = field
    tw = base * (0.55 + 0.45 * np.sin(phase + t * 2.4))
    xi = np.clip(xs.astype(int), 0, W - 1)
    yi = np.clip(ys.astype(int), 0, H - 1)
    v = (tw * 255).astype(np.uint8)
    arr[yi, xi] = np.maximum(arr[yi, xi],
                             np.stack([v, v, (v * 0.92).astype(np.uint8)], 1))
    big = base > 0.86
    arr[np.clip(yi[big] + 1, 0, H - 1), xi[big]] = 200
    arr[yi[big], np.clip(xi[big] + 1, 0, W - 1)] = 200
    return arr


def glow_dot(img, x, y, r, col):
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(layer).ellipse([x - r, y - r, x + r, y + r], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.7))
    return Image.fromarray(np.clip(
        np.asarray(img, dtype=np.int32) + np.asarray(layer, dtype=np.int32),
        0, 255).astype(np.uint8))


# ------------------------------------------------------------- chrome

def chrome_text(text, size, tracking=6):
    """80s chrome lettering: sky-to-horizon gradient inside the glyphs."""
    font = ImageFont.truetype(SERIF, size)
    widths = [font.getlength(c) + tracking for c in text]
    tw, th = int(sum(widths)) + 8, int(size * 1.45)
    mask = Image.new("L", (tw, th), 0)
    d = ImageDraw.Draw(mask)
    x = 4
    for c, wch in zip(text, widths):
        d.text((x, size * 0.12), c, font=font, fill=255)
        x += wch
    grad = np.zeros((th, tw, 3))
    stops = [(0.0, (240, 248, 255)), (0.42, (140, 190, 235)),
             (0.52, (30, 40, 90)), (0.58, (255, 170, 220)),
             (0.78, (120, 70, 200)), (1.0, (250, 230, 255))]
    ys = np.linspace(0, 1, th)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1)
        t = ((ys[m] - p0) / (p1 - p0))[:, None]
        grad[m] = (np.array(c0) * (1 - t) + np.array(c1) * t)[:, None, :]
    out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    out.paste(Image.fromarray(grad.astype(np.uint8)), (0, 0), mask)
    edge = mask.filter(ImageFilter.MaxFilter(5))
    halo = Image.new("RGBA", (tw, th), (20, 10, 60, 0))
    halo.putalpha(edge.point(lambda a: int(a * 0.85)))
    halo.alpha_composite(out)
    return halo


def caption(img, text, y, size=30, col=(235, 240, 255)):
    font = ImageFont.truetype(SANS, size)
    spaced = " ".join(text)
    tw = font.getlength(spaced)
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, y - 12, W, y + size + 16], fill=(6, 4, 28, 150))
    d.text(((W - tw) / 2 + 2, y + 2), spaced, font=font, fill=(0, 0, 0, 160))
    d.text(((W - tw) / 2, y), spaced, font=font, fill=col + (235,))
    return img


def paste_centred(img, layer, cx, cy):
    img.alpha_composite(layer, (int(cx - layer.width / 2),
                                int(cy - layer.height / 2)))
    return img


# ---------------------------------------------------------- traveller

def pilgrim(height, staff=True, arms_up=False, rim=(120, 230, 255)):
    """The Star Pilgrim: hooded cloak, shadowed face, two star eyes,
    a staff crowned with a glowing crystal. Drawn once, scaled per shot
    so the same traveller is recognised from first frame to last."""
    s = height / 400.0
    img = Image.new("RGBA", (int(300 * s), int(420 * s)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx = 150 * s
    cloak = (16, 14, 44, 255)
    # cloak: bell of cloth from shoulders to a wavy hem
    pts = []
    for i in range(25):
        t = i / 24
        x = cx + (t - 0.5) * 190 * s
        y = 400 * s - abs(math.sin(t * math.pi * 3)) * 14 * s
        pts.append((x, y))
    body = [(cx - 52 * s, 120 * s), (cx + 52 * s, 120 * s),
            (cx + 95 * s, 400 * s)] + pts[::-1] + [(cx - 95 * s, 400 * s)]
    d.polygon(body, fill=cloak)
    # rim light down both edges of the cloak
    for side in (-1, 1):
        edge = [(cx + side * (52 + 43 * (y / 400)) * s, y * s)
                for y in range(125, 400, 12)]
        d.line(edge, fill=rim + (200,), width=max(2, int(3 * s)))
    # hood: a tall pointed cowl
    hood = [(cx - 58 * s, 150 * s), (cx - 46 * s, 62 * s),
            (cx - 8 * s, 18 * s), (cx + 30 * s, 34 * s),
            (cx + 56 * s, 92 * s), (cx + 58 * s, 150 * s),
            (cx + 30 * s, 118 * s), (cx - 30 * s, 118 * s)]
    d.polygon(hood, fill=(24, 20, 62, 255))
    d.line(hood[:6], fill=rim + (220,), width=max(2, int(3 * s)))
    # face: pure shadow, two cyan star-eyes, a crescent clasp
    d.ellipse([cx - 34 * s, 62 * s, cx + 34 * s, 140 * s],
              fill=(4, 4, 16, 255))
    for ex in (-13, 13):
        d.ellipse([cx + (ex - 4) * s, 96 * s, cx + (ex + 4) * s, 104 * s],
                  fill=(170, 245, 255, 255))
    d.arc([cx - 16 * s, 138 * s, cx + 16 * s, 170 * s], 20, 160,
          fill=(255, 215, 130, 255), width=max(2, int(4 * s)))
    # glowing sash and hem runes
    d.line([(cx - 62 * s, 250 * s), (cx + 62 * s, 232 * s)],
           fill=(255, 120, 210, 220), width=max(2, int(5 * s)))
    for i in range(7):
        x = cx + (i - 3) * 24 * s
        d.line([(x, 368 * s), (x + 6 * s, 382 * s)],
               fill=(140, 240, 255, 200), width=max(1, int(2 * s)))
    if arms_up:
        for side in (-1, 1):
            d.line([(cx + side * 48 * s, 160 * s),
                    (cx + side * 118 * s, 66 * s)],
                   fill=cloak, width=max(4, int(20 * s)))
            d.ellipse([cx + side * 118 * s - 9 * s, 52 * s,
                       cx + side * 118 * s + 9 * s, 70 * s],
                      fill=(240, 220, 200, 255))
    if staff:
        sx = cx + 108 * s
        d.line([(sx, 400 * s), (sx, 96 * s)], fill=(200, 205, 225, 255),
               width=max(2, int(5 * s)))
        # crystal: a faceted diamond with a bright heart
        cry = [(sx, 34 * s), (sx + 20 * s, 74 * s), (sx, 116 * s),
               (sx - 20 * s, 74 * s)]
        d.polygon(cry, fill=(90, 220, 255, 235))
        d.polygon([(sx, 34 * s), (sx + 20 * s, 74 * s), (sx, 74 * s)],
                  fill=(200, 250, 255, 255))
        d.ellipse([sx - 6 * s, 68 * s, sx + 6 * s, 80 * s],
                  fill=(255, 255, 255, 255))
    return img


def sigil_ring(radius, col=(140, 240, 255), teeth=36):
    """A rotating magic circle: rings, a star polygon, rune ticks."""
    r = radius
    img = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    c = r + 4
    for frac, wdt in ((1.0, 4), (0.86, 2), (0.62, 3), (0.40, 2)):
        rr = r * frac
        d.ellipse([c - rr, c - rr, c + rr, c + rr],
                  outline=col + (230,), width=wdt)
    pts = []
    for i in range(9):
        a = -math.pi / 2 + i * 4 * math.pi / 9
        pts.append((c + r * 0.62 * math.cos(a), c + r * 0.62 * math.sin(a)))
    d.line(pts + [pts[0]], fill=col + (200,), width=3)
    for i in range(teeth):
        a = i * 2 * math.pi / teeth
        long = i % 3 == 0
        r0, r1 = r * (0.86 if long else 0.92), r * 0.99
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                (c + r1 * math.cos(a), c + r1 * math.sin(a))],
               fill=(255, 190, 240, 220), width=3 if long else 2)
    for i in range(6):
        a = i * math.pi / 3
        x, y = c + r * 0.73 * math.cos(a), c + r * 0.73 * math.sin(a)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 225, 150, 255))
    return img


def planet(cx, cy, r, bands, ring=True):
    """A banded gas giant with a chrome ring, returned as a layer."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    inside = dist <= r
    shade = np.clip(1.15 - dist / r * 0.75
                    - (xx - cx) / r * 0.35, 0.12, 1.25)
    band = ((yy - cy) / r * 3.2 + 0.25 * np.sin((xx - cx) / r * 2.0))
    idx = np.clip(((band + 3.6) / 7.2 * len(bands)).astype(int),
                  0, len(bands) - 1)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    for i, col in enumerate(bands):
        m = inside & (idx == i)
        for ch in range(3):
            arr[..., ch][m] = np.clip(col[ch] * shade[m], 0, 255)
    arr[..., 3][inside] = 255
    rings = ((1.55, 16, (220, 200, 255, 170)),
             (1.38, 8, (255, 180, 230, 200)),
             (1.72, 6, (150, 220, 255, 150)))
    if ring:  # far half of the ring passes behind the planet
        for rr, wdt, col in rings:
            box = [cx - r * rr, cy - r * rr * 0.30,
                   cx + r * rr, cy + r * rr * 0.30]
            d.arc(box, 180, 360, fill=col, width=wdt)
    img.alpha_composite(Image.fromarray(arr))
    if ring:  # near half crosses in front of the disc
        for rr, wdt, col in rings:
            box = [cx - r * rr, cy - r * rr * 0.30,
                   cx + r * rr, cy + r * rr * 0.30]
            d.arc(box, 0, 180, fill=col, width=wdt)
    d.ellipse([cx - r, cy - r, cx + r, cy + r],
              outline=(190, 235, 255, 160), width=3)
    return img


# -------------------------------------------------------------- shots
# Each shot returns (base image, star field, animator). The animator
# receives the base, local seconds and a copy to draw moving parts on.

def shot1_title():
    img = sky([(0, (6, 4, 34)), (0.45, (38, 16, 92)),
               (0.75, (110, 34, 130)), (1, (24, 8, 52))])
    img = nebula(img, [(150, 300, 300, (70, 40, 180), 0.55),
                       (580, 520, 260, (200, 60, 160), 0.4),
                       (360, 150, 240, (30, 120, 200), 0.45)])
    img = img.convert("RGBA")
    img.alpha_composite(planet(360, 400, 215,
                               [(250, 210, 235), (235, 150, 205),
                                (170, 110, 220), (110, 80, 200),
                                (80, 60, 170), (140, 90, 210)]))
    d = ImageDraw.Draw(img, "RGBA")
    # chrome pyramid steps the pilgrim stands on
    for i in range(6):
        y = 1010 + i * 46
        half = 150 + i * 62
        d.polygon([(360 - half, y + 46), (360 + half, y + 46),
                   (360 + half - 46, y), (360 - half + 46, y)],
                  fill=(52 + i * 10, 44 + i * 8, 110 + i * 12, 255))
        d.line([(360 - half + 46, y), (360 + half - 46, y)],
               fill=(170, 240, 255, 230), width=3)
    paste_centred(img, pilgrim(330), 330, 845)
    title = chrome_text("ASTRAL AGE", 72)
    paste_centred(img, title, 360, 112)
    caption(img, "ONE MINUTE OF STAR MAGIC", 188, 24, (255, 205, 240))
    field = star_field(460, 980)

    def anim(base, t):
        out = base.copy()
        ring = sigil_ring(120).rotate(t * 14, resample=Image.BILINEAR,
                                      expand=False)
        paste_centred(out, ring, 560, 860)
        return out
    return img, field, anim


def shot2_closeup():
    img = sky([(0, (4, 10, 44)), (0.5, (16, 30, 96)), (1, (52, 16, 96))])
    img = nebula(img, [(120, 240, 280, (30, 160, 200), 0.5),
                       (620, 900, 320, (150, 50, 190), 0.5),
                       (600, 200, 200, (230, 90, 170), 0.35)])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # floating chrome torus pair, tilted
    for cx, cy, rx, col in ((150, 330, 120, (190, 225, 255)),
                            (585, 520, 88, (255, 190, 235))):
        for k in range(3):
            d.ellipse([cx - rx + k * 7, cy - rx * 0.34 + k * 3,
                       cx + rx - k * 7, cy + rx * 0.34 - k * 3],
                      outline=col + (210 - k * 55,), width=7 - k * 2)
    paste_centred(img, pilgrim(880), 345, 700)
    caption(img, "THE PILGRIM WAKES", 1150, 30)
    field = star_field(520)

    def anim(base, t):
        out = base.copy()
        for cx, cy, r, sp in ((150, 330, 86, 20), (585, 520, 62, -26),
                              (600, 1050, 74, 16)):
            ring = sigil_ring(r).rotate(t * sp, resample=Image.BILINEAR)
            paste_centred(out, ring, cx, cy)
        return out
    return img, field, anim


def shot3_grid_temple():
    img = sky([(0, (10, 2, 40)), (0.55, (74, 18, 110)),
               (0.72, (235, 90, 140)), (0.74, (30, 6, 60)),
               (1, (8, 2, 34))])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # striped retro sun on the horizon
    for i in range(26):
        y = 560 + i * 13
        half = math.sqrt(max(0, 300 ** 2 - (y - 880) ** 2)) if y < 880 else 0
        if half > 4 and i % 3 != 2:
            col = (255, 214 - i * 4, 120 + i * 3)
            d.line([(360 - half, y), (360 + half, y)], fill=col + (255,),
                   width=10)
    # twin moons
    d.ellipse([70, 120, 190, 240], fill=(225, 235, 255, 255))
    d.ellipse([105, 105, 205, 225], fill=(16, 8, 58, 255))
    d.ellipse([560, 200, 640, 280], fill=(255, 215, 240, 255))
    # chrome obelisks flanking a floating temple diamond
    for cx, hgt in ((105, 520), (615, 520), (205, 380), (515, 380)):
        top = 950 - hgt
        d.polygon([(cx - 34, 950), (cx, top), (cx + 34, 950)],
                  fill=(70, 80, 150, 255))
        d.polygon([(cx, top), (cx + 34, 950), (cx, 950)],
                  fill=(130, 150, 220, 255))
        d.line([(cx, top), (cx, 950)], fill=(190, 245, 255, 255), width=3)
    d.polygon([(360, 300), (470, 470), (360, 640), (250, 470)],
              fill=(90, 200, 235, 235))
    d.polygon([(360, 300), (470, 470), (360, 470)],
              fill=(215, 250, 255, 255))
    d.polygon([(360, 640), (470, 470), (360, 470)],
              fill=(60, 90, 200, 255))
    # laser grid floor
    horizon = 950
    for i in range(-8, 9):
        d.line([(360 + i * 46, horizon), (360 + i * 190, H)],
               fill=(255, 90, 210, 200), width=3)
    for i in range(9):
        y = horizon + (i ** 1.7) * 9
        if y < H:
            d.line([(0, y), (W, y)], fill=(120, 240, 255, 190), width=3)
    paste_centred(img, pilgrim(300), 330, 1010)
    caption(img, "THE CHROME TEMPLE", 1180, 30)
    field = star_field(380, 700)

    def anim(base, t):
        out = base.copy()
        ring = sigil_ring(150).rotate(-t * 11, resample=Image.BILINEAR)
        paste_centred(out, ring, 360, 470)
        return out
    return img, field, anim


def shot4_crystals():
    img = sky([(0, (2, 18, 40)), (0.5, (8, 60, 84)), (1, (20, 10, 60))])
    img = nebula(img, [(360, 260, 340, (30, 200, 170), 0.4),
                       (120, 700, 260, (60, 90, 220), 0.45),
                       (620, 620, 240, (190, 70, 200), 0.35)])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # aurora ribbons
    for k, col in enumerate([(90, 255, 190), (120, 200, 255),
                             (230, 130, 255)]):
        pts = [(x, 190 + k * 70 + 60 * math.sin(x / 130 + k * 1.7))
               for x in range(-20, W + 21, 20)]
        d.line(pts, fill=col + (120,), width=26)
    d = ImageDraw.Draw(img, "RGBA")
    # quartz crystal forest, back row then front row
    def crystal(cx, base_y, hgt, wid, col, lite):
        tip = (cx + wid * 0.18, base_y - hgt)
        d.polygon([(cx - wid, base_y), tip, (cx + wid, base_y)],
                  fill=col + (255,))
        d.polygon([tip, (cx + wid, base_y), (cx, base_y)],
                  fill=lite + (255,))
        d.line([tip, (cx, base_y)], fill=(240, 255, 255, 230), width=3)
    for cx, hgt, wid in ((70, 560, 62), (190, 700, 74), (545, 660, 70),
                         (660, 520, 58), (330, 470, 52)):
        crystal(cx, 1120, hgt, wid, (44, 90, 150), (110, 200, 235))
    d.rectangle([0, 1100, W, H], fill=(10, 16, 48, 255))
    d.line([(0, 1100), (W, 1100)], fill=(140, 255, 220, 220), width=4)
    for cx, hgt, wid in ((95, 330, 52), (640, 380, 56), (520, 250, 40)):
        crystal(cx, 1210, hgt, wid, (70, 60, 160), (190, 150, 255))
    paste_centred(img, pilgrim(340), 330, 940)
    caption(img, "THE SINGING QUARTZ", 1180, 30)
    field = star_field(430, 800)

    def anim(base, t):
        out = base.copy()
        for cx, cy, r, sp in ((190, 400, 66, 18), (560, 330, 54, -22)):
            ring = sigil_ring(r, (160, 255, 220)).rotate(
                t * sp, resample=Image.BILINEAR)
            paste_centred(out, ring, cx, cy)
        return out
    return img, field, anim


def shot5_portal():
    img = sky([(0, (16, 2, 44)), (0.5, (60, 14, 104)), (1, (12, 4, 40))])
    img = nebula(img, [(360, 560, 380, (120, 50, 210), 0.55),
                       (90, 150, 220, (230, 80, 170), 0.4),
                       (640, 1050, 260, (40, 140, 220), 0.45)])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # light spilling from the portal mouth
    for r, a in ((300, 60), (240, 80), (180, 110), (125, 150)):
        d.ellipse([360 - r, 560 - r, 360 + r, 560 + r],
                  fill=(190, 240, 255, a))
    d.ellipse([360 - 92, 560 - 92, 360 + 92, 560 + 92],
              fill=(255, 255, 255, 255))
    # broken chrome pillars the portal tore apart
    for cx, top, bot in ((70, 300, 1080), (650, 380, 1080),
                         (150, 700, 1080), (575, 760, 1080)):
        d.rectangle([cx - 26, top, cx + 26, bot], fill=(66, 70, 140, 255))
        d.rectangle([cx, top, cx + 26, bot], fill=(140, 160, 225, 255))
        d.line([(cx - 26, top), (cx + 26, top)],
               fill=(200, 245, 255, 255), width=4)
    d.rectangle([0, 1080, W, H], fill=(14, 8, 44, 255))
    paste_centred(img, pilgrim(430), 330, 880)
    caption(img, "THE SIGIL GATE", 1180, 30)
    field = star_field(480)

    def anim(base, t):
        out = base.copy()
        big = sigil_ring(320).rotate(t * 9, resample=Image.BILINEAR)
        paste_centred(out, big, 360, 560)
        small = sigil_ring(205, (255, 190, 240)).rotate(
            -t * 15, resample=Image.BILINEAR)
        paste_centred(out, small, 360, 560)
        return out
    return img, field, anim


def shot6_whale():
    img = sky([(0, (2, 8, 38)), (0.55, (14, 34, 92)), (1, (44, 14, 84))])
    img = nebula(img, [(200, 420, 320, (40, 120, 220), 0.5),
                       (560, 820, 300, (170, 60, 200), 0.45),
                       (620, 200, 210, (240, 120, 180), 0.35)])
    img = img.convert("RGBA")
    img.alpha_composite(planet(590, 230, 105,
                               [(200, 240, 255), (140, 200, 245),
                                (90, 140, 225), (70, 100, 200)],
                               ring=False))
    d = ImageDraw.Draw(img, "RGBA")
    # the star-whale: a translucent nebula leviathan, drawn from curves
    body = []
    for i in range(41):
        t = i / 40
        x = 100 + t * 540
        y = 640 - 150 * math.sin(t * math.pi) - 40 * t
        body.append((x, y))
    belly = [(x, y + 128 * math.sin((i / 40) * math.pi) ** 0.7 + 8)
             for i, (x, y) in enumerate(body)][::-1]
    d.polygon(body + belly, fill=(86, 150, 235, 205))
    d.polygon(body + [(x, y + 46) for x, y in body][::-1],
              fill=(170, 225, 255, 190))
    # tail flukes and a long pectoral fin
    d.polygon([(112, 618), (14, 520), (66, 660), (18, 790), (120, 700)],
              fill=(110, 180, 250, 215))
    d.polygon([(360, 660), (285, 850), (450, 720)],
              fill=(130, 200, 255, 200))
    # glowing spots along the flank, one kind eye
    for i in range(9):
        x = 185 + i * 50
        y = 640 - 150 * math.sin((x - 100) / 540 * math.pi) + 62
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(200, 250, 255, 240))
    d.ellipse([568, 548, 594, 574], fill=(10, 16, 44, 255))
    d.ellipse([576, 554, 586, 564], fill=(255, 255, 255, 255))
    # rider: the pilgrim, small against the whale
    paste_centred(img, pilgrim(240), 350, 392)
    # drifting chrome bubbles below
    for cx, cy, r in ((120, 1010, 34), (250, 1100, 22), (520, 1040, 42),
                      (640, 1140, 26), (420, 1160, 18)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  outline=(180, 240, 255, 220), width=4)
        d.ellipse([cx - r * 0.45, cy - r * 0.55, cx - r * 0.1,
                   cy - r * 0.2], fill=(255, 255, 255, 200))
    caption(img, "RIDING THE STAR-WHALE", 1180, 28)
    field = star_field(560)

    def anim(base, t):
        out = base.copy()
        ring = sigil_ring(80, (255, 210, 150)).rotate(
            t * 13, resample=Image.BILINEAR)
        paste_centred(out, ring, 140, 240)
        return out
    return img, field, anim


def shot7_islands():
    img = sky([(0, (24, 8, 66)), (0.5, (96, 36, 130)),
               (0.8, (240, 130, 150)), (1, (60, 20, 80))])
    img = nebula(img, [(140, 300, 260, (200, 80, 170), 0.4),
                       (600, 520, 280, (80, 90, 220), 0.45)])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    def island(cx, cy, wid, tower):
        d.polygon([(cx - wid, cy), (cx + wid, cy), (cx + wid * 0.3, cy + 120),
                   (cx, cy + 190), (cx - wid * 0.35, cy + 115)],
                  fill=(58, 44, 110, 255))
        d.ellipse([cx - wid, cy - 26, cx + wid, cy + 26],
                  fill=(70, 190, 160, 255))
        d.ellipse([cx - wid * 0.8, cy - 34, cx + wid * 0.8, cy + 14],
                  fill=(120, 235, 190, 255))
        if tower:
            d.rectangle([cx - 20, cy - 150, cx + 20, cy - 10],
                        fill=(210, 220, 245, 255))
            d.polygon([(cx - 30, cy - 150), (cx, cy - 215),
                       (cx + 30, cy - 150)], fill=(255, 140, 210, 255))
            d.ellipse([cx - 9, cy - 120, cx + 9, cy - 96],
                      fill=(255, 240, 170, 255))
        # waterfall falling off the world into space
        for k in range(5):
            x = cx - wid * 0.55 + k * 9
            d.line([(x, cy + 16), (x - 14, cy + 330)],
                   fill=(160, 235, 255, 150 - k * 18), width=5)
    island(150, 430, 130, True)
    island(575, 560, 115, True)
    island(360, 800, 190, False)
    # bridge of light between the islands
    pts = [(150 + i * 8.5, 430 + 370 * (i / 50) ** 1.6
            - 90 * math.sin(i / 50 * math.pi)) for i in range(51)]
    d.line(pts, fill=(255, 240, 190, 235), width=7)
    d.line([(x, y + 16) for x, y in pts], fill=(255, 170, 225, 170),
           width=4)
    paste_centred(img, pilgrim(330), 330, 640)
    caption(img, "ISLANDS ABOVE THE VOID", 1180, 28)
    field = star_field(400, 760)

    def anim(base, t):
        out = base.copy()
        for cx, cy, r, sp in ((150, 215, 58, 17), (575, 345, 50, -19)):
            ring = sigil_ring(r, (255, 220, 160)).rotate(
                t * sp, resample=Image.BILINEAR)
            paste_centred(out, ring, cx, cy)
        return out
    return img, field, anim


def shot8_finale():
    img = sky([(0, (8, 4, 40)), (0.42, (70, 24, 110)),
               (0.68, (250, 140, 130)), (0.82, (255, 205, 140)),
               (1, (40, 12, 60))])
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # planet sunrise: a great disc cresting the horizon
    d.ellipse([360 - 330, 880 - 330, 360 + 330, 880 + 330],
              fill=(255, 190, 150, 255))
    d.ellipse([360 - 330, 880 - 330, 360 + 330, 880 + 330],
              outline=(255, 245, 215, 255), width=6)
    for i, yy in enumerate(range(640, 880, 42)):
        half = math.sqrt(max(0, 330 ** 2 - (yy - 880) ** 2))
        d.line([(360 - half, yy), (360 + half, yy)],
               fill=(240, 130, 170, 150), width=12)
    d.rectangle([0, 880, W, H], fill=(16, 8, 46, 255))
    d.line([(0, 880), (W, 880)], fill=(255, 230, 180, 255), width=5)
    # pilgrim silhouetted, arms raised to the rising world
    paste_centred(img, pilgrim(470, staff=False, arms_up=True,
                               rim=(255, 200, 150)), 360, 880)
    title = chrome_text("ASTRAL AGE", 72)
    paste_centred(img, title, 360, 124)
    caption(img, "EPISODE ONE", 212, 32, (255, 230, 190))
    caption(img, "THE STARS REMEMBER", 1160, 30, (255, 225, 200))
    field = star_field(420, 620)

    def anim(base, t):
        out = base.copy()
        ring = sigil_ring(190, (255, 215, 150)).rotate(
            t * 10, resample=Image.BILINEAR)
        paste_centred(out, ring, 360, 700)
        return out
    return img, field, anim


SHOTS = [shot1_title, shot2_closeup, shot3_grid_temple, shot4_crystals,
         shot5_portal, shot6_whale, shot7_islands, shot8_finale]


# -------------------------------------------------------------- audio
# Original score from oscillators only: detuned saw pads through a
# slow filter sweep, a pentatonic arpeggio of soft plucks, sub bass
# roots and a breath of filtered noise for star shimmer. Chords drift
# Am9 - Fmaj7 - Cmaj9 - G6, one per fifteen seconds, the classic
# New Age lift.

SR = 44100


def note_hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def soft_saw(freq, tt):
    """A band-limited saw: six harmonics with a steep rolloff, so the
    pad stays mellow without a filter pass."""
    out = np.zeros_like(tt)
    for k in range(1, 7):
        out += np.sin(2 * np.pi * freq * k * tt) / k ** 1.6
    return out


def moving_average(x, width):
    csum = np.concatenate([[0.0], np.cumsum(x)])
    idx = np.arange(len(x))
    lo = np.maximum(idx - width, 0)
    return (csum[idx + 1] - csum[lo]) / (idx + 1 - lo)


def make_audio(path):
    n = int(SR * DUR)
    t = np.arange(n) / SR
    left = np.zeros(n)
    right = np.zeros(n)
    chords = [[57, 60, 64, 71],      # Am9
              [53, 57, 60, 64],      # Fmaj7
              [48, 55, 59, 62],      # Cmaj9
              [55, 59, 62, 64]]      # G6
    roots = [33, 29, 36, 31]
    seg = DUR / len(chords)
    for ci, chord in enumerate(chords):
        start = int(ci * seg * SR)
        length = int(seg * SR) + SR          # one second of overlap
        tt = np.arange(length) / SR
        env = np.minimum(tt / 3.5, 1.0) * np.exp(-np.maximum(tt - seg, 0) / 1.2)
        env *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * tt + ci) ** 2
        for midi in chord:
            f = note_hz(midi)
            for detune, side in ((-6, 0), (6, 1)):
                fd = f * 2 ** (detune / 1200)
                pad = soft_saw(fd, tt) * env * 0.075
                if side == 0:
                    left[start:start + length] += pad[:n - start]
                else:
                    right[start:start + length] += pad[:n - start]
        # sub root, sine with a slow swell
        f = note_hz(roots[ci] + 12)
        sub = np.sin(2 * np.pi * f * tt) * env * 0.16
        left[start:start + length] += sub[:n - start]
        right[start:start + length] += sub[:n - start]
    # pentatonic arpeggio plucks, eighth notes at a dreamy 72 bpm
    scale = [69, 72, 76, 79, 81, 84, 79, 76]
    step = 60 / 72 / 2
    k = 0
    while k * step < DUR - 1:
        start = int(k * step * SR)
        length = int(1.6 * SR)
        tt = np.arange(length) / SR
        f = note_hz(scale[k % len(scale)] + (12 if (k // 16) % 2 else 0))
        pluck = (np.sin(2 * np.pi * f * tt)
                 + 0.35 * np.sin(4 * np.pi * f * tt)) \
            * np.exp(-tt * 2.6) * 0.11
        pan = 0.5 + 0.38 * math.sin(k * 0.9)
        left[start:start + length] += (pluck * (1 - pan))[:n - start]
        right[start:start + length] += (pluck * pan)[:n - start]
        k += 1
    # star shimmer: highpassed noise, barely there
    noise = rng.normal(0, 1, n)
    shimmer = (noise - moving_average(noise, 48)) * 0.006
    shimmer *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)
    left += shimmer
    right += np.roll(shimmer, 977)
    # gentle master fade so the minute breathes in and out
    fade = np.minimum(t / 2.5, 1.0) * np.minimum((DUR - t) / 3.5, 1.0)
    stereo = np.stack([left * fade, right * fade], axis=1)
    stereo = np.tanh(stereo * 1.15) * 0.82
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ------------------------------------------------------------- render

def frame_at(shots, t):
    """One frame: shot, slow push-in, twinkling stars, crossfade."""
    idx = min(int(t // SCENE), 7)
    local = t - idx * SCENE
    base, field, anim = shots[idx]
    img = anim(base, local)
    arr = np.asarray(img.convert("RGB")).copy()
    draw_stars(arr, field, t)
    img = Image.fromarray(arr)
    # slow push-in (alternating direction keeps the minute alive)
    p = local / SCENE
    zoom = 1.0 + 0.07 * (p if idx % 2 == 0 else 1 - p)
    cw, ch = int(W / zoom), int(H / zoom)
    x0, y0 = (W - cw) // 2, (H - ch) // 2
    img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H),
                                                       Image.BILINEAR)
    # crossfade into the next shot over the last 0.7 seconds
    if idx < 7 and local > SCENE - 0.7:
        nxt_base, nxt_field, nxt_anim = shots[idx + 1]
        nxt = nxt_anim(nxt_base, local - SCENE)
        narr = np.asarray(nxt.convert("RGB")).copy()
        draw_stars(narr, nxt_field, t)
        nxt = Image.fromarray(narr)
        img = Image.blend(img, nxt, (local - (SCENE - 0.7)) / 0.7)
    return img


def main():
    shots = [build() for build in SHOTS]
    wav = os.path.join(HERE, "score.wav")
    make_audio(wav)
    out = os.path.join(HERE, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for i in range(total):
        proc.stdin.write(frame_at(shots, i / FPS).tobytes())
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed with {proc.returncode}")
    print(out)


if __name__ == "__main__":
    main()
