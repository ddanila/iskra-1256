"""Recover the character and row pitch of a lit Iskra CRT from a photograph.

Each legible character is located by correlating its 5x7 dots with the photo.
A plane-to-image homography is fitted to the centers. With the camera's focal
length its first two columns give the ratio of the two pitches without
assuming the shape of the tube. Needs numpy and Pillow."""

import sys

import numpy as np
from PIL import Image, ImageFilter

from .console import screen_text

# Focal lengths in pixels: iPhone 12 main camera 4.2 mm over 1.4 um pixels,
# Sony DSC-H5 10 mm (EXIF) over a 5.76 mm wide sensor of 2592 pixels.
# Seeds are (column, row, x, y) of four hand-read character centers.
PHOTOS = {
    (3753, 2933): dict(
        focal=3000,
        lines=[
            (12, "СВОБОДНАЯ ПАМЯТЬ=64352"),
            (0, ":1 *6"),
            (10, "ОШИБКА 1"),
            (0, "1 *6"),
            (0, ":56*6=>A00"),
            (0, "= 336.00000"),
        ],
        seeds=[
            (12, 0, 722, 512),
            (33, 0, 1347, 518),
            (0, 5, 461, 947),
            (10, 5, 718, 959),
        ],
    ),
    (2592, 1944): dict(
        focal=4500,
        lines=[
            (12, "СВОБОДНАЯ ПАМЯТЬ=64352"),
            (0, ":1.0000001^(2^27)=>A01"),
            (0, "= 674530.61"),
            (0, ":A01-12370106=>A02"),
            (0, "=-11695575"),
            (0, ":WWW.LENINGRAD.SU/MUSEUM/"),
        ],
        seeds=[
            (0, 1, 243, 420),
            (21, 1, 990, 432),
            (0, 5, 239, 803),
            (24, 5, 1068, 810),
        ],
    ),
}


def glyphs():
    """Dots of each character, from the masks written by make bosgi."""
    with open("build/bosgi/masks.hex") as f:
        rom = [int(x, 16) for x in f.read().split()]
    # Three four-column banks, then the fifth column of each in one chip.
    table = {}
    for code in range(0x20, 0x80):
        bank, slot = divmod(code - 0x20, 32)
        dots = []
        for line in range(1, 8):
            address = 8 * slot + line
            left = ~rom[256 * bank + address] & 15
            last = ~rom[768 + address] >> bank & 1
            dots.append([left >> i & 1 for i in range(4)] + [last])
        table.setdefault(screen_text(bytes([code])), np.array(dots))
    return table


def project(h, points):
    """The last element of h bends the plane radially about the text area."""
    h, bend = h[:9].reshape(3, 3), h[9]
    middle = np.array([31.5, 7.5])
    p = points - middle
    r = ((p / [32, 11]) ** 2).sum(1, keepdims=True)
    points = middle + p * (1 + bend * r)
    p = np.c_[points, np.ones(len(points))] @ h.T
    return p[:, :2] / p[:, 2:]


def flat(points, image):
    scale = np.abs(image).max()
    rows = []
    for (x, y), (u, v) in zip(points, image / scale, strict=True):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, -u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, -v])
    h = np.linalg.svd(np.array(rows, float))[2][-1].reshape(3, 3)
    h = np.diag([scale, scale, 1]) @ h
    return np.append(h / h[2, 2], 0)


def fit(points, image, bend=True):
    """Gauss-Newton from the flat solution."""
    h = flat(points, image)
    free = [0, 1, 2, 3, 4, 5, 6, 7] + [9] * bend
    for _ in range(12):
        base = project(h, points)
        columns = []
        for i in free:
            step = max(abs(h[i]) * 1e-5, 1e-8)
            moved = h.copy()
            moved[i] += step
            columns.append((project(moved, points) - base).ravel() / step)
        a = np.array(columns).T
        size = np.linalg.norm(a, axis=0)
        h[free] += (
            np.linalg.lstsq(a / size, (image - base).ravel(), rcond=None)[0] / size
        )
    return h


def pitch(h, focal, center):
    k = np.array([[focal, 0, center[0]], [0, focal, center[1]], [0, 0, 1]])
    a, b, _ = (np.linalg.inv(k) @ h[:9].reshape(3, 3)).T
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return na / nb, np.degrees(np.arccos(a @ b / na / nb))


def main(path):
    photo = Image.open(path)
    setup = PHOTOS[photo.size]
    light = np.asarray(photo, float)[:, :, 1]
    # Subtract the local background, then blur over about one dot.
    box = Image.fromarray(light.astype("uint8"))
    fine = np.asarray(box.filter(ImageFilter.GaussianBlur(1.5)), float)
    light = fine - np.asarray(box.filter(ImageFilter.GaussianBlur(20)), float)
    table = glyphs()
    cells = [
        (col + i, row, table[ch])
        for row, (col, text) in enumerate(setup["lines"])
        for i, ch in enumerate(text)
        if ch != " "
    ]
    grid = np.array([c[:2] for c in cells], float)
    seeds = np.array(setup["seeds"], float)
    h = flat(seeds[:, :2], seeds[:, 2:])
    offsets = np.array([(x - 2, y - 3) for y in range(7) for x in range(5)], float)
    du, dv = np.meshgrid(np.arange(-14, 15), np.arange(-14, 15))

    def scores(spacing, i):
        """Correlation of one character over a window of shifts."""
        uv = project(h, grid[i] + offsets * spacing).round().astype(int)
        weight = cells[i][2].ravel() - cells[i][2].mean()
        values = light[uv[:, 1, None, None] + dv, uv[:, 0, None, None] + du]
        return np.tensordot(weight, values, 1) / np.sqrt((weight**2).sum())

    spacing = np.array([0.16, 0.075])
    for step in range(5):
        # Dot spacing inside a cell, as fractions of the two pitches.
        best = max(
            (
                sum(scores(np.array([x, y]), i).max() for i in range(0, len(cells), 3)),
                x,
                y,
            )
            for x in np.arange(0.12, 0.201, 0.01 if step < 4 else 0.005)
            for y in np.arange(0.05, 0.111, 0.005 if step < 4 else 0.0025)
        )
        spacing = np.array(best[1:])
        found = []
        for i in range(len(cells)):
            s = scores(spacing, i)
            v, u = np.unravel_index(s.argmax(), s.shape)
            found.append(project(h, grid[i : i + 1])[0] + (du[v, u], dv[v, u]))
        found = np.array(found)
        keep = np.ones(len(cells), bool)
        for _ in range(4):
            h = fit(grid[keep], found[keep], step > 0)
            error = np.linalg.norm(project(h, grid) - found, axis=1)
            keep = error < max(3, 2.5 * np.median(error))
    center = np.array(photo.size) / 2
    # One edge of the field of view cannot fix the curvature, so show both.
    ratio, angle = pitch(fit(grid[keep], found[keep], False), setup["focal"], center)
    print(f"flat grid: 64 x 16 area {4 * ratio:.3f}, axes {angle:.1f} degrees")
    ratio, angle = pitch(h, setup["focal"], center)
    print(
        f"{keep.sum()} of {len(cells)} characters, median error {np.median(error[keep]):.1f} px"
    )
    print(f"bend {h[9]:.3f}")
    print(f"character / row pitch {ratio:.3f}, axes {angle:.1f} degrees")
    print(
        f"64 x 16 area {4 * ratio:.3f}, dots {spacing[0]:.3f} x {spacing[1]:.3f} of a cell"
    )
    print(f"dot aspect {spacing[0] * ratio / spacing[1]:.2f}")
    rng = np.random.default_rng(1)
    index = np.flatnonzero(keep)
    trials = []
    for _ in range(300):
        pick = rng.choice(index, len(index))
        trial = fit(grid[pick], found[pick])
        f = setup["focal"] * rng.uniform(0.9, 1.1)
        trials.append(pitch(trial, f, center + rng.uniform(-150, 150, 2))[0])
    low, high = np.percentile(trials, [5, 95])
    print(f"resampled characters, focal length and center give {low:.3f} to {high:.3f}")
    left = project(
        h, np.array([[-0.5, -0.5], [63.5, -0.5], [63.5, 15.5], [-0.5, 15.5]])
    )
    print("extrapolated corners", left.round().astype(int).tolist())


if __name__ == "__main__":
    main(sys.argv[1])
