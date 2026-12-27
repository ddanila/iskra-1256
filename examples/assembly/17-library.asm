; Include a CRT routine
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.equ CRT, 5
.equ STARS, 3
start:
    ADDI     CRT
    XCHG
    IO
    ANDI     0
.if STARS > 0
.repeat STARS
    ADDI     '*'
    CALL     put
.endrepeat
.else
    ADDI     '-'
    CALL     put
.endif
done:
    JMP      done

.include "lib/crt.inc"
