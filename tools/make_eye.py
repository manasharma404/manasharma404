"""Draws the ASCII eye for the README's fetch block (netra means eye).

Run:  python tools/make_eye.py      (standard library only)
The eye is drawn as a brightness field, sampled per character cell and mapped to a
character ramp, so denser characters mean more light in GitHub's dark theme.
Paste the printed lines into README.md.
"""
import math

COLS, ROWS = 32, 11          # size in characters
SUB_X, SUB_Y = 6, 12         # samples per character (a character is twice as tall as wide)
RAMP = " .:-=+*#%@"

CX, CY = COLS / 2, 12.9      # centre, in "width units" (one row = 2 units tall)
A = COLS * 0.47              # half-width of the eye
UP, DOWN = 8.2, 6.6          # how far the upper and lower lids open
R_IRIS, R_PUPIL = 7.0, 2.7
IRIS_Y = CY + 0.5


def lid_up(t):
    return CY - UP * max(0.0, 1 - t * t) ** 0.8


def lid_down(t):
    return CY + DOWN * max(0.0, 1 - t * t) ** 1.05


def seg_dist(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    k = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - (ax + k * vx), py - (ay + k * vy))


# lashes: short strokes leaning outwards from the upper lid
LASHES = []
for i in range(11):
    t = -0.82 + i * 0.164
    x0 = CX + t * A
    y0 = lid_up(t)
    ang = math.radians(-90 + t * 55)
    length = 2.2 + 1.2 * (1 - abs(t))
    LASHES.append((x0, y0 - 0.3, x0 + math.cos(ang) * length, y0 + math.sin(ang) * length))


def brightness(x, y):
    t = (x - CX) / A
    if abs(t) >= 1:
        return 0.0
    yu, yd = lid_up(t), lid_down(t)
    # lid lines
    if abs(y - yu) < 0.65:
        return 1.0
    if abs(y - yd) < 0.45:
        return 0.75
    if y < yu:
        for lx0, ly0, lx1, ly1 in LASHES:
            if seg_dist(x, y, lx0, ly0, lx1, ly1) < 0.32:
                return 0.85
        crease = CY - (UP + 2.8) * max(0.0, 1 - (t / 0.85) ** 2) ** 0.7
        if abs(t) < 0.78 and abs(y - crease) < 0.3:
            return 0.32
        return 0.0
    if y > yd:
        under = CY + (DOWN + 1.8) * max(0.0, 1 - (t / 0.8) ** 2) ** 1.1
        if abs(t) < 0.7 and abs(y - under) < 0.28:
            return 0.3                               # the line under the eye
        return 0.0
    # inside the eye
    d = math.hypot(x - CX, (y - IRIS_Y))
    shade = 0.75 if y - yu < 1.2 else 1.0           # the lid's shadow
    if (x - (CX - 1.9)) ** 2 + (y - (IRIS_Y - 1.9)) ** 2 < 0.9:
        return 1.0                                   # catchlight
    if d < R_PUPIL:
        return 0.0
    if d < R_IRIS:
        if d > R_IRIS - 0.75:
            return 0.95 * shade                      # limbal ring
        if abs(d - (R_PUPIL + 1.1)) < 0.35:
            return 0.9 * shade                       # collarette
        ang = math.atan2(y - IRIS_Y, x - CX)
        stri = 0.5 + 0.5 * math.cos(ang * 16 + 2.5 * math.sin(d * 1.3))
        return (0.38 + 0.42 * stri) * shade
    # sclera: dim, darker toward the corners
    return (0.16 + 0.14 * (1 - abs(t))) * shade


def render():
    lines = []
    for r in range(ROWS):
        row = ""
        for c in range(COLS):
            total = 0.0
            for sy in range(SUB_Y):
                for sx in range(SUB_X):
                    x = c + (sx + 0.5) / SUB_X
                    y = 2 * (r + (sy + 0.5) / SUB_Y)
                    total += brightness(x, y)
            v = total / (SUB_X * SUB_Y)
            row += RAMP[min(len(RAMP) - 1, int(v * len(RAMP) * 1.15))]
        lines.append(row.rstrip())
    return lines


if __name__ == "__main__":
    print("\n".join(render()))
