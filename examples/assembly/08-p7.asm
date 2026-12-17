; Inspect the reconstructed П7 reset path
; Re-encode the first two surviving instructions, then stop in stock code.
.expect 0, $F0
.expect 1, $58
    ST A0
    SUBK.ST 1
done: PAGE

; Enter a line in the interpreter to exercise this reconstructed fragment.
.org $216A
copy_tail:
    ADD B6
    ST A0
    ADD BC
    ST A4
