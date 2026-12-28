"""FAST Interactive: a program is stored once, as code that also lists itself."""

from functools import cache

from . import asm, editor, link, listing, runtime, translate


@cache
def build():
    """The assembly source, the image and the size of each routine."""
    from ..engine import support

    drop = {"mulbyte", "storeword", "fn_div", "fn_mod"}
    parts = [(n, s, True) for n, s in support() if n not in drop]
    parts += [(n, s, True) for n, s in editor.raw()]
    for module in (editor, translate, link, runtime, listing):
        parts += [(n, s, False) for n, s in module.routines()]
    return asm.place(parts, {"entry": 0, "reset": 1, "classes": 2, "glyphs": 3})
