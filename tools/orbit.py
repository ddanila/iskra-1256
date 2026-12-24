"""Orbit. Draw a fixed 30 Hz silent negative in character-cell coordinates."""

import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path("build/cinema")
SCENES = (
    "Observatory",
    "Launch",
    "Ascent",
    "Orbit",
    "Eclipse",
    "Re-entry",
    "Landing",
    "Night sky",
)
START = (0, 24, 51, 81, 117, 141, 171, 201, 219)


def scene(t):
    return sum(t >= x for x in START[1:-1])


def picture(i):
    t = i / 30
    s = scene(t)
    u = (t - START[s]) / (START[s + 1] - START[s])
    im = Image.new("L", (320, 112))
    pen = ImageDraw.Draw(im)

    def xy(x, y):
        return round(x * 5), round(y * 7)

    def line(points, c=255, width=4):
        pen.line([xy(x, y) for x, y in points], fill=c, width=width)

    def poly(points, c=255):
        pen.polygon([xy(x, y) for x, y in points], fill=c)

    def disc(x, y, r, c=255):
        pen.ellipse((*xy(x - r, y - r * 0.41), *xy(x + r, y + r * 0.41)), fill=c)

    def hills(offset=0):
        points = [
            (
                x,
                12
                + 1.6 * math.sin((x + offset) * 0.23)
                + 0.55 * math.sin((x + offset) * 0.84),
            )
            for x in range(-1, 66)
        ]
        poly([(-1, 17), *points, (65, 17)])
        line([(x, y + 1.5) for x, y in points], 0, 6)

    def ship(x, y):
        poly(
            [(x - 2, y + 2), (x - 2, y - 1), (x, y - 3), (x + 2, y - 1), (x + 2, y + 2)]
        )
        poly([(x - 4, y + 2), (x, y - 1), (x + 4, y + 2)])
        disc(x, y - 0.5, 1.3, 0)
        line([(x - 2, y + 1), (x + 2, y + 1)], 0)

    for j in range(25):
        x = (j * 41 + 5) % 64
        y = (j * 13 + j * j * 7) % 29 / 2
        if j != int(t * 4) % 25:
            disc(x + 0.5, y + 0.5, 1)
    if s in (0, 7):
        hills()
        disc(14, 11, 7)
        line([(10, 11), (18, 11)], 0)
        a = 0.6 * math.sin(math.pi * u) if s == 0 else -0.35 * math.sin(math.pi * u)
        line([(14, 10), (25 - 6 * a, 7 - 4 * a)], 255, 10)
        if s == 0:
            x = 66 - 40 * u
            disc(x, 3 + u * 2, 2)
            line([(x + 2, 3 + u * 2), (x + 7, 2.5 + u * 2)])
        else:
            x = 65 - 69 * u
            line([(x, 2 + 6 * u), (x + 6, 1 + 6 * u)])
    elif s == 1:
        line([(0, 14), (64, 14)], 255, 9)
        line([(22, 14), (22, 5), (29, 5)], 255, 7)
        for y in range(6, 14, 2):
            line([(19, y), (24, y + 1)])
        y = 10 - 14 * u**3
        ship(32, y)
        for j in range(3):
            x = 30 + j * 2
            line([(x, y + 2), (x, y + 3 + u * 4 + math.sin(11 * t + j))])
        for j in range(6):
            disc(32 + (-1) ** j * (j + 1) * u * 5, 14, 1 + 4 * u)
    elif s == 2:
        ship(32, 6)
        poly([(30, 8), (34, 8), (32, 12 + math.cos(10 * t))])
        for j in range(5):
            x = (j * 17 + 2) % 64
            y = (j * 7 + u * 38) % 23 - 4
            disc(x, y, 5)
            disc(x + 5, y + 0.5, 3)
    elif s == 3:
        disc(30, 8, 17)
        for j in range(5):
            a = 2 * math.pi * (u + j / 5)
            if math.cos(a) > 0:
                x = 30 + 12 * math.sin(a)
                disc(x, 6 + j % 3 * 2, 4, 0)
                disc(x + 2, 7 + j % 3 * 2, 2, 0)
        x = 32 + 27 * math.cos(u * math.tau)
        y = 8 + 6 * math.sin(u * math.tau)
        disc(x, y, 3)
        line([(x - 5, y - 1), (x + 5, y + 1)])
    elif s == 4:
        disc(32, 8, 15)
        disc(2 + 60 * u, 8, 15, 0)
        if 0.45 <= u < 0.55:
            im = im.point(lambda p: 255 - p)
    elif s == 5:
        x = 7 + 47 * u
        y = 2 + 10 * u
        poly([(x - 3, y + 1), (x + 3, y + 1), (x + 2, y - 1), (x - 1, y - 2)])
        for j in range(3):
            length = 9 + 3 * math.sin(9 * t + j)
            line([(x - 2, y + j - 1), (x - length, y + j - 1 - length * 0.22)])
        disc(32, 40 - 10 * u, 45)
    else:
        hills(22 * (1 - u) ** 2)
        x = 40 - 12 * u
        y = 1 + 9 * (1 - (1 - u) ** 2)
        disc(x, y - 3, 8)
        line([(x - 7, y - 3), (x, y), (x + 7, y - 3)])
        poly([(x - 2, y), (x + 2, y), (x + 3, y + 2), (x - 3, y + 2)])
    return im


def generate():
    ROOT.mkdir(exist_ok=True, parents=True)
    with (ROOT / "orbit.gray").open("wb") as out:
        for i in range(219 * 30):
            out.write(picture(i).tobytes())


def frames(w, h, fps):
    with (ROOT / "orbit.gray").open("rb") as src:
        for i in range(219 * fps):
            src.seek((i * 30 // fps) * 320 * 112)
            im = Image.frombytes("L", (320, 112), src.read(320 * 112))
            if w == 48:
                dst = Image.new("L", (384, 112))
                dst.paste(im, (32, 0))
                im = dst
            yield (
                im.resize((w, h), Image.Resampling.BOX)
                .point(lambda p: 118 if p >= 108 else 32)
                .tobytes()
            )
