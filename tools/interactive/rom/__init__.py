"""FAST Interactive: a program is stored once, as code that also lists itself."""

from functools import cache

from . import arithmetic, asm, editor, link, listing, runtime, translate


@cache
def build():
    """The assembly source, the image and the size of each routine."""
    parts = [(n, s, True) for n, s in arithmetic.support()]
    parts += [(n, s, True) for n, s in editor.raw()]
    for module in (arithmetic, editor, translate, link, runtime, listing):
        parts += [(n, s, False) for n, s in module.routines()]
    return asm.place(parts, {"entry": 0, "reset": 1, "classes": 2, "glyphs": 3})
