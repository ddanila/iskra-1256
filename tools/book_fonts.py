"""Subset the book's fonts so that every build prints the same pages.

Needs fonttools and brotli. Pass the folders of the unpacked Liberation 2.1.5
and DejaVu 2.37 releases. The Liberation licence reserves its name, so the
subsets carry another one.
"""

from pathlib import Path
import shutil
import sys

from tools.book_inventory import BOOK

RANGES = [
    (0x20, 0x7E),
    (0xA0, 0xFF),
    (0x3C0, 0x3C0),
    (0x400, 0x45F),
    (0x1D62, 0x1D62),
    (0x2010, 0x203A),
    (0x2070, 0x209F),
    (0x2116, 0x2116),
    (0x2190, 0x21FF),
    (0x2200, 0x22FF),
    (0x2300, 0x23FF),
    (0x2500, 0x25FF),
]
FACES = {
    "sans": ("LiberationSans-Regular", "LiberationSans-Bold"),
    "mono": ("DejaVuSansMono", "DejaVuSansMono-Bold"),
}


def subset(source, dest, name):
    from fontTools import subset as tool
    from fontTools.ttLib import TTFont

    font = TTFont(source, recalcTimestamp=False)
    options = tool.Options(flavor="woff2", hinting=False, layout_features=["kern"])
    worker = tool.Subsetter(options)
    worker.populate(unicodes=[c for a, b in RANGES for c in range(a, b + 1)])
    worker.subset(font)
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 16):
            record.string = name
        elif record.nameID == 6:
            record.string = name.replace(" ", "")
    font.flavor = "woff2"
    font.save(dest)


def main(liberation, dejavu):
    target = BOOK / "fonts"
    target.mkdir(exist_ok=True)
    for kind, names in FACES.items():
        for weight, name in zip(("regular", "bold"), names):
            folder = liberation if kind == "sans" else dejavu / "ttf"
            dest = target / f"{kind}-{weight}.woff2"
            subset(folder / f"{name}.ttf", dest, f"P7 Book {kind} {weight}".title())
            print(dest.name, dest.stat().st_size)
    shutil.copyfile(liberation / "LICENSE", target / "LICENSE-Liberation")
    shutil.copyfile(dejavu / "LICENSE", target / "LICENSE-DejaVu")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
