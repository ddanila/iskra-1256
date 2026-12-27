; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Unsigned byte arithmetic. Both inputs may be destroyed.
.proc multiply
.param a, byte, B0
.param b, byte, B1
.result byte, B2
.clobber B3
    ST B2
    ADDI 8
    ST B3
.loop:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ADD B1
    ST B1
    BW2 .add
.next:
    ADD B3
    SUBK.ST 1
    ADD B3
    XORI 0
    BNW1 .loop
    RET
.add:
    ADD B0
    ADD B2
    ST B2
    JMP .next
.endproc

; Nonzero divisor required. B0 holds the remainder on return.
.proc divide
.param a, byte, B0
.param b, byte, B1
.result byte, B2
.clobber B3
    ST B2
.loop:
    ADD B0
    SUB B1
    ST B3
    BW2 .subtract
    RET
.subtract:
    ADD B3
    ST B0
    ADD B2
    ADDK.ST 1
    JMP .loop
.endproc

.proc remainder
.param a, byte, B0
.param b, byte, B1
.result byte, B0
    CALL divide
    RET
.endproc
