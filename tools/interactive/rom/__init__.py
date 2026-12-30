"""FAST Interactive: a program is stored once, as code that also lists itself."""

from functools import cache

from . import arithmetic, asm, editor, fraction, link, listing, runtime, tape, translate

# What most statements of a running program use, the most used statements first.
HOT = (
    "next gates eval ops operand ingroup outgroup group subscript item witem index windex "
    "setvar amend save jump resume split widesplit divide modulo doubleword "
    "fn_add fn_sub fn_mul fn_eq fn_ne fn_lt fn_gt fn_le fn_ge fn_shl fn_shr "
    "fn_band fn_bor mask s_let s_leta s_update s_if s_for s_endf s_call s_enter s_endp "
    "s_addto s_subto put inline printing s_put s_at listen number_out decimal char"
).split()

# Routines that keep their own code, though parts of it occur elsewhere. WAIT counts
# time, the call of KEY in the next three tells the DAC what a program waits for, and
# programs spend enough of their time in the others for a further call to show.
WHOLE = (
    "s_wait s_key key arm s_ask readnumber tape_put tape_get tape_wait "
    "product align sized radius fn_bxor "
    "chance shuffle s_poll slice span stretch limits "
    "fr_shift fr_top fr_clear fr_copy fr_put fr_swap fr_move fr_finish"
).split()


@cache
def build():
    """The assembly source, the image and the size of each routine."""
    parts = [(n, s, True) for n, s in arithmetic.support()]
    parts += [(n, s, True) for n, s in (*editor.raw(), *tape.library())]
    parts += [(n, s, True) for n, s in fraction.library()]
    for module in (
        arithmetic,
        editor,
        translate,
        link,
        runtime,
        fraction,
        listing,
        tape,
    ):
        parts += [(n, s, False) for n, s in module.routines()]
    fixed = {"entry": 0, "reset": 1, "classes": 2, "glyphs": 3}
    return asm.place(parts, fixed, HOT, WHOLE)
