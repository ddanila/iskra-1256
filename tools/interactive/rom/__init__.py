"""FAST Interactive: a program is stored once, as code that also lists itself."""

from functools import cache

from . import arithmetic, asm, editor, link, listing, runtime, tape, translate

# What most statements of a running program use.
HOT = (
    "next gates eval ops operand ingroup outgroup group subscript item witem index windex "
    "setvar amend save jump split widesplit divide modulo doubleword "
    "fn_add fn_sub fn_mul fn_eq fn_ne fn_lt fn_gt fn_le fn_ge fn_shl fn_shr "
    "fn_band fn_bor mask s_let s_leta s_update s_if s_for s_endf s_call s_enter s_endp "
    "s_addto s_subto put inline printing s_put s_at listen number_out decimal char"
).split()

# Routines that keep their own code, though parts of it occur elsewhere. WAIT counts
# time, and programs spend enough of theirs in the others for a call to show.
WHOLE = (
    "s_wait product chance shuffle s_poll slice span fn_bxor stepone links l_array l_pages"
).split()


@cache
def build():
    """The assembly source, the image and the size of each routine."""
    parts = [(n, s, True) for n, s in arithmetic.support()]
    parts += [(n, s, True) for n, s in (*editor.raw(), *tape.library())]
    for module in (arithmetic, editor, translate, link, runtime, listing, tape):
        parts += [(n, s, False) for n, s in module.routines()]
    fixed = {"entry": 0, "reset": 1, "classes": 2, "glyphs": 3}
    return asm.place(parts, fixed, HOT, WHOLE)
