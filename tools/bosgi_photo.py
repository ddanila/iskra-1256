"""Measure four 5x7 dot grids on Nzeemin's original Iskra CRT photograph."""
import sys
from PIL import Image

# Top left dot center, vertical pitch. Photo coordinates, origin at top left.
# The two rows have different scale due to perspective and tube curvature.
SAMPLES = {':': (421,578,6), '1': (446,579,5.95),
           '*': (498,582,5.95), '6': (490,846,5.4)}


def sample(photo, x, y, pitch):
    for line in range(7):
        for col in range(5):
            u = round(x + 4.25*col + 0.36*line)
            v = round(y + pitch*line + 0.19*col)
            yield photo.getpixel((u, v))[1]


if __name__ == '__main__':
    with Image.open(sys.argv[1]) as photo:
        if photo.size != (3753,2933):
            sys.exit('Use the full resolution 2024 photograph linked in docs/bosgi.md')
        for label, grid in SAMPLES.items():
            samples = list(sample(photo, *grid))
            print(label, 'green channel at dot centers')
            for n in range(0,35,5):
                row = samples[n:n+5]
                print(''.join('#' if v >= 222 else '.' for v in row), *row)
