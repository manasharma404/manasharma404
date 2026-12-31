"""Draws the profile's pixel-art SVGs: the skyline banner, section headers and link buttons.

Run:  python tools/build_art.py      (needs Pillow and numpy; uses fonts in C:/Windows/Fonts)
Output goes to assets/. Everything is drawn on a pixel grid, so each "unit" below is one
chunky pixel (PX real pixels wide). Change the palette here and re-run.
"""
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- palette (silver + one purple-blue)
BG = "#0a0b0f"          # cool black sky
INK = "#b9bfca"         # main silver
INK_PALE = "#eef1f6"    # bright silver: highlights, stars, the top of the name
INK_DIM = "#5d6370"     # far windows, labels
INK_DEEP = "#262a33"    # sky glow, borders
GLOW = "#3f4552"        # brightest dots of the horizon glow
ACCENT = "#8a8cff"      # the one accent, a cool purple-blue: beacons, neon, light trail
ACCENT_DIM = "#3b3d8f"  # moon, name shadow
FAR = "#1c1f27"         # far buildings (lit by the glow)
NEAR = "#07080b"        # near buildings (silhouettes)
RIM = "#363b47"         # rim light on near rooftops
PANEL = "#0f1116"       # header and button backgrounds
ROAD = "#050608"

FONT_DIR = "C:/Windows/Fonts/"
SERIF = FONT_DIR + "georgiai.ttf"
MONO = FONT_DIR + "consola.ttf"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


# ---------------------------------------------------------------- helpers
def bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def raster_text(text, font_file, size, dither=True):
    """Text as a boolean pixel grid. dither=True keeps soft edges as an ordered-dither texture."""
    font = ImageFont.truetype(font_file, size)
    l, t, r, b = font.getbbox(text)
    img = Image.new("L", (r - l + 2, b - t + 2), 0)
    d = ImageDraw.Draw(img)
    if not dither:
        d.fontmode = "1"
    d.text((1 - l, 1 - t), text, font=font, fill=255)
    a = np.asarray(img) / 255.0
    if not dither:
        return a > 0.5
    return a > (bayer(*a.shape) * 0.9 + 0.05)


def runs_path(mask, ox=0, oy=0):
    """Boolean grid -> compact SVG path data, one subpath per horizontal run."""
    parts = []
    for y in range(mask.shape[0]):
        row = mask[y]
        x = 0
        w = row.shape[0]
        while x < w:
            if row[x]:
                s = x
                while x < w and row[x]:
                    x += 1
                parts.append(f"M{s + ox} {y + oy}h{x - s}v1h{s - x}z")
            else:
                x += 1
    return "".join(parts)


class Layer:
    """A pixel canvas where each cell holds a colour name (or None)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = {}

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cells[(x, y)] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, color)

    def mask(self, mask, x, y, color):
        for yy, xx in zip(*np.nonzero(mask)):
            self.put(x + int(xx), y + int(yy), color)

    def svg(self, extra=""):
        by_color = {}
        for (x, y), c in self.cells.items():
            by_color.setdefault(c, np.zeros((self.h, self.w), bool))[y, x] = True
        return "".join(f'<path fill="{c}" {extra}d="{runs_path(m)}"/>' for c, m in by_color.items())


def banded(layer, mask, x, y, split=0.55):
    """Metallic type: bright silver on the upper part of the letters, plain silver below."""
    cut = int(mask.shape[0] * split)
    top = mask.copy()
    top[cut:] = False
    layer.mask(top, x, y, INK_PALE)
    layer.mask(mask & ~top, x, y, INK)


def sparkle(layer, cx, cy, r, color):
    """Four-point star, pixel style."""
    for i in range(-r, r + 1):
        k = max(0, (r - abs(i)) // 3)
        for j in range(-k, k + 1):
            layer.put(cx + i, cy + j, color)
            layer.put(cx + j, cy + i, color)


def svg_doc(w, h, body, title, style=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{title}" shape-rendering="crispEdges">'
        f"<title>{title}</title><style>{style}"
        "@media (prefers-reduced-motion: reduce){*{animation:none!important}}</style>"
        f"{body}</svg>"
    )


def write(name, text):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"assets/{name}: {len(text) / 1024:.1f} KB")


# 3x5 digits/letters for tiny neon signs
TINY = {
    "4": ["101", "101", "111", "001", "001"],
    "0": ["111", "101", "101", "101", "111"],
}


def tiny_text(layer, s, x, y, color):
    for ch in s:
        for r, row in enumerate(TINY[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    layer.put(x + c, y + r, color)
        x += 4


# ---------------------------------------------------------------- banner
def banner():
    PX, W, H = 4, 320, 110          # 1280 x 440 real pixels
    rnd = random.Random(404)
    GROUND = 104

    sky = Layer(W, H)
    # dithered glow rising from the horizon
    glow_t = bayer(H, W)
    for y in range(56, GROUND):
        dens = ((y - 56) / (GROUND - 56)) ** 1.6 * 0.7
        for x in range(W):
            if glow_t[y, x] < dens:
                sky.put(x, y, INK_DEEP if glow_t[y, x] > dens * 0.25 else GLOW)
    # the moon: dithered disc in the accent colour, denser at the core
    mcx, mcy, mr = 266, 46, 30
    for y in range(mcy - mr, mcy + mr + 1):
        for x in range(mcx - mr, mcx + mr + 1):
            d = ((x - mcx) ** 2 + (y - mcy) ** 2) ** 0.5 / mr
            if d <= 1 and glow_t[y, x] < 0.62 - 0.4 * d:
                sky.put(x, y, ACCENT_DIM)

    stars = [Layer(W, H) for _ in range(3)]
    for _ in range(90):
        x, y = rnd.randrange(W), rnd.randrange(2, 62)
        if (x - mcx) ** 2 + (y - mcy) ** 2 < (mr + 3) ** 2:
            continue
        stars[rnd.randrange(3)].put(x, y, INK_PALE if rnd.random() < 0.5 else INK_DIM)

    sparkles = Layer(W, H)
    sparkle(sparkles, 186, 22, 7, INK)
    sparkle(sparkles, 134, 32, 4, INK_PALE)
    sparkle(sparkles, 306, 34, 3, INK)

    # far skyline (right side, behind the moon)
    far = Layer(W, H)
    x = 0
    while x < W:
        bw = rnd.randint(8, 18)
        bh = rnd.randint(32, 64) if x > 190 else (rnd.randint(20, 34) if x > 150 else rnd.randint(12, 22))
        top = GROUND - bh
        far.rect(x, top, bw, bh, FAR)
        for wy in range(top + 3, GROUND - 2, 3):
            for wx in range(x + 2, x + bw - 2, 3):
                if rnd.random() < 0.16:
                    far.put(wx, wy, INK_DIM)
        x += bw + rnd.randint(0, 3)

    # near skyline: low under the name, rising to the right
    near = Layer(W, H)
    lit = Layer(W, H)
    blink = Layer(W, H)
    x = 0
    beacons = []
    while x < W:
        bw = rnd.randint(10, 24)
        if x < 150:
            bh = rnd.randint(6, 14)
        elif x < 190:
            bh = rnd.randint(14, 26)
        else:
            bh = rnd.randint(22, 46)
        top = GROUND - bh
        near.rect(x, top, bw, bh, NEAR)
        near.rect(x, top, bw, 1, RIM)
        near.rect(x, top, 1, bh, RIM)
        for wy in range(top + 2, GROUND - 1, 3):
            for wx in range(x + 2, x + bw - 1, 2):
                r = rnd.random()
                if r < 0.13:
                    lit.put(wx, wy, INK)
                elif r < 0.155:
                    lit.put(wx, wy, INK_PALE)
                elif r < 0.16:
                    blink.put(wx, wy, ACCENT)
        if rnd.random() < 0.45:                      # antenna with a red beacon
            ax = x + rnd.randint(2, bw - 3)
            ah = rnd.randint(3, 7)
            near.rect(ax, top - ah, 1, ah, NEAR)
            beacons.append((ax, top - ah - 1))
        elif rnd.random() < 0.3:                     # rooftop camera box
            near.rect(x + 2, top - 2, 3, 2, NEAR)
            near.put(x + 5, top - 2, NEAR)
        x += bw

    # the watchtower: tallest thing in the city, with a radar head and a searchlight
    tx = 226
    near.rect(tx, 24, 3, GROUND - 24, NEAR)
    near.rect(tx - 3, 22, 9, 3, NEAR)
    near.rect(tx - 1, 18, 5, 4, NEAR)
    for i in range(5):                               # radar dish
        near.put(tx - 5 + i, 15 + i // 2, NEAR)
    beacons.append((tx + 1, 17))

    # neon signs: a padlock and the 404 from the handle
    neon = Layer(W, H)
    plx, ply = 205, 66
    near.rect(plx - 3, ply - 2, 11, 12, NEAR)
    for p in [(1, 0), (2, 0), (3, 0), (0, 1), (4, 1), (0, 2), (4, 2)]:
        neon.put(plx + p[0], ply + p[1], ACCENT)
    neon.rect(plx - 1, ply + 3, 7, 5, ACCENT)
    neon.put(plx + 2, ply + 5, NEAR)
    near.rect(284, 52, 15, 9, NEAR)                  # rooftop billboard
    near.rect(290, 61, 1, 6, NEAR)
    tiny_text(neon, "404", 286, 54, ACCENT)

    # road and the light trail
    road = Layer(W, H)
    road.rect(0, GROUND, W, H - GROUND, ROAD)
    for x in range(0, W, 10):
        road.rect(x, GROUND + 3, 4, 1, INK_DEEP)
    trail = Layer(90, 3)
    for i in range(90):
        if bayer(3, 90)[1, i] < (i / 90) ** 1.5:
            trail.put(i, 1, ACCENT)
        if i > 70:
            trail.put(i, 0, ACCENT if i > 82 else ACCENT_DIM)
            trail.put(i, 2, ACCENT_DIM)
    trail.rect(86, 0, 4, 3, INK_PALE)

    # type
    ink = Layer(W, H)
    shadow = Layer(W, H)
    for i, word in enumerate(["mana", "sharma."]):
        m = raster_text(word, SERIF, 30)
        banded(ink, m, 16, 17 + i * 27)
        shadow.mask(m, 17, 18 + i * 27, ACCENT_DIM)

    fine = Layer(W * 2, H * 2)                       # half-size pixels for smaller type
    fine.mask(raster_text("design it. break it. secure it.", SERIF, 22), 34, 154, INK_PALE)
    fine.mask(raster_text("~/manasharma404 :: new delhi", MONO, 12, dither=False), 34, 12, INK_DIM)
    fine.mask(raster_text("online since 09.2025", MONO, 12, dither=False), 470, 12, INK_DIM)

    beacon_layer = Layer(W, H)
    for bx, by in beacons:
        beacon_layer.put(bx, by, ACCENT)

    style = (
        "@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}"
        "@keyframes bl{0%,60%{opacity:1}61%,100%{opacity:.1}}"
        "@keyframes fl{0%,92%,96%,100%{opacity:1}94%{opacity:.2}}"
        "@keyframes cur{50%{opacity:0}}"
        "@keyframes ride{0%{transform:translateX(-100px)}55%,100%{transform:translateX(340px)}}"
        "@keyframes sweep{0%{transform:rotate(-28deg)}100%{transform:rotate(18deg)}}"
        "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.55}}"
        ".s0{animation:tw 3.2s infinite}.s1{animation:tw 4.5s 1s infinite}.s2{animation:tw 2.6s 2s infinite}"
        ".bc{animation:bl 1.8s steps(1) infinite}.nn{animation:fl 5s infinite}"
        ".cu{animation:cur 1.1s steps(1) infinite}.sp{animation:pulse 4s infinite}"
        ".tr{animation:ride 7s linear infinite}"
        ".bm{transform-origin:227px 17px;animation:sweep 6s ease-in-out infinite alternate}"
    )
    body = (
        f'<rect width="{W * PX}" height="{H * PX}" fill="{BG}"/>'
        f'<g transform="scale({PX})">'
        + sky.svg()
        + "".join(f'<g class="s{i}">{s.svg()}</g>' for i, s in enumerate(stars))
        + f'<g class="sp">{sparkles.svg()}</g>'
        + f'<polygon class="bm" points="227,17 300,-20 300,10" fill="{INK}" fill-opacity=".09" shape-rendering="auto"/>'
        + far.svg() + near.svg() + lit.svg()
        + f'<g class="bc">{blink.svg()}{beacon_layer.svg()}</g>'
        + f'<g class="nn">{neon.svg()}</g>'
        + road.svg()
        + f'<g transform="translate(0 {GROUND + 1})"><g class="tr">{trail.svg()}</g></g>'
        + shadow.svg() + ink.svg()
        + f'<rect class="cu" x="{(34 + fine_width("design it. break it. secure it.", 22)) // 2 + 3}" y="79" width="3" height="5" fill="{INK}"/>'
        + "</g>"
        + f'<g transform="scale({PX // 2})">{fine.svg()}</g>'
        + f'<pattern id="sl" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000" fill-opacity=".22"/></pattern>'
        + f'<rect width="{W * PX}" height="{H * PX}" fill="url(#sl)"/>'
    )
    write("banner.svg", svg_doc(W * PX, H * PX, body,
          "mana sharma. design it. break it. secure it. A pixel-art silver city at night under a purple-blue moon.", style))


def fine_width(text, size):
    return raster_text(text, SERIF, size).shape[1]


# ---------------------------------------------------------------- section headers
def header(slug, title, number):
    PX, W, H = 4, 320, 26
    rnd = random.Random(slug)
    box = Layer(W, H)
    box.rect(0, 0, W, H, PANEL)
    for x in range(W):
        box.put(x, 0, INK_DEEP)
        box.put(x, H - 1, INK_DEEP)
    for y in range(H):
        box.put(0, y, INK_DEEP)
        box.put(W - 1, y, INK_DEEP)
    t = bayer(H, W)
    dots = Layer(W, H)
    for y in range(2, H - 2):
        for x in range(150, W - 40):
            if t[y, x] < ((x - 150) / (W - 190)) ** 2 * 0.3:
                dots.put(x, y, INK_DEEP)
    # a strip of tiny rooftops along the bottom right
    x = 200
    while x < W - 40:
        bw, bh = rnd.randint(4, 9), rnd.randint(3, 10)
        dots.rect(x, H - 1 - bh, bw, bh, FAR)
        if rnd.random() < 0.5:
            dots.put(x + bw // 2, H - 2 - bh // 2, INK_DIM)
        x += bw + 1
    ink = Layer(W, H)
    m = raster_text(title, SERIF, 17)
    banded(ink, m, 12, (H - m.shape[0]) // 2)
    sp = Layer(W, H)
    sparkle(sp, W - 14, H // 2, 6, INK)
    fine = Layer(W * 2, H * 2)
    fine.mask(raster_text(number, MONO, 12, dither=False), (W - 34) * 2, H - 6, INK_DIM)
    body = (
        f'<g transform="scale({PX})">' + box.svg() + dots.svg() + ink.svg() + sp.svg() + "</g>"
        + f'<g transform="scale({PX // 2})">{fine.svg()}</g>'
    )
    write(f"h-{slug}.svg", svg_doc(W * PX, H * PX, body, title))


# ---------------------------------------------------------------- mudra cover (it has no screenshot)
def mudra_cover():
    """A diagram of what Mudra checks: the chain of programs a Linux PC starts, each verified."""
    PX, W, H = 4, 200, 125          # 800 x 500, 16:10 like the other project images
    lay = Layer(W, H)
    lay.rect(0, 0, W, H, BG)
    t = bayer(H, W)
    for y in range(H):
        for x in range(W):
            if t[y, x] < (y / H) ** 2 * 0.25:
                lay.put(x, y, INK_DEEP)
    ink = Layer(W, H)
    m = raster_text("mudra", SERIF, 30)
    banded(ink, m, 14, 12)
    fine = Layer(W * 2, H * 2)
    fine.mask(raster_text("boot chain integrity checker", MONO, 12, dither=False), 30, 96, INK_PALE)
    # the chain: four boxes, linked, each with a tick
    stages = ["uefi", "shim", "grub", "kernel"]
    bx, by, bw, bh, gap = 14, 64, 36, 22, 10
    for i, name in enumerate(stages):
        x = bx + i * (bw + gap)
        for xx in range(x, x + bw):
            ink.put(xx, by, INK)
            ink.put(xx, by + bh - 1, INK)
        for yy in range(by, by + bh):
            ink.put(x, yy, INK)
            ink.put(x + bw - 1, yy, INK)
        lbl = raster_text(name, MONO, 13, dither=False)
        fine.mask(lbl, (x * 2) + (bw * 2 - lbl.shape[1]) // 2, by * 2 + 10, INK_PALE)
        for dx, dy in [(0, 2), (1, 3), (2, 4), (3, 3), (4, 2), (5, 1), (6, 0)]:   # tick
            ink.put(x + bw // 2 - 3 + dx, by + bh - 7 + dy, INK)
        if i < len(stages) - 1:
            ink.rect(x + bw, by + bh // 2, gap, 1, INK_DIM)
    # padlock in the one accent colour
    plx, ply = 176, 18
    for p in [(1, 0), (2, 0), (3, 0), (4, 0), (0, 1), (5, 1), (0, 2), (5, 2), (0, 3), (5, 3)]:
        ink.put(plx + p[0], ply + p[1], ACCENT)
    ink.rect(plx - 2, ply + 4, 10, 8, ACCENT)
    ink.rect(plx + 2, ply + 7, 2, 3, BG)
    fine.mask(raster_text("two witnesses for every claim", MONO, 12, dither=False), 28, 196, INK)
    body = f'<g transform="scale({PX})">{lay.svg()}{ink.svg()}</g><g transform="scale({PX // 2})">{fine.svg()}</g>'
    write("cover-mudra.svg", svg_doc(W * PX, H * PX, body,
          "Mudra: a diagram of the boot chain it checks, uefi to shim to grub to kernel"))


# ---------------------------------------------------------------- link buttons
def button(slug, label):
    m = raster_text("> " + label, MONO, 13, dither=False)
    W, H = m.shape[1] + 28, 34
    lay = Layer(W, H)
    lay.rect(0, 0, W, H, PANEL)
    for x in range(W):
        lay.put(x, 0, INK_DEEP)
        lay.put(x, H - 1, INK_DEEP)
    for y in range(H):
        lay.put(0, y, INK_DEEP)
        lay.put(W - 1, y, INK_DEEP)
    lay.mask(m, 14, (H - m.shape[0]) // 2, INK)
    write(f"btn-{slug}.svg", svg_doc(W * 2, H * 2, f'<g transform="scale(2)">{lay.svg()}</g>', label))


if __name__ == "__main__":
    banner()
    header("built", "things i've built", "01")
    header("designed", "things i've designed", "02")
    header("toolbox", "my toolbox", "03")
    mudra_cover()
    for slug, label in [("linkedin", "linkedin"), ("behance", "behance"), ("artstation", "artstation")]:
        button(slug, label)
