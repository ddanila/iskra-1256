; Inspect the reconstructed П7 reset path
; Re-encode the first two surviving instructions, then stop in stock code.
.expect 0, $F0
.expect 1, $58
.expect 2, $3F
    ST       A0
    SUBK.ST  1
done:
    PAGE

; Enter a line in the interpreter to exercise this reconstructed fragment.
.expect $216A, $86
.expect $216B, $F0
.expect $216C, $8C
.expect $216D, $F4
.org $216A
copy_tail:
    ADD      B6
    ST       A0
    ADD      BC
    ST       A4
