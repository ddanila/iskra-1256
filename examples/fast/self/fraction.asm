; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; How a program that the Iskra compiled reaches the routines of fraction.asm and the others.
; Each parameter comes from a cell of the program. PAGE is 0 after each routine that brings
; an operand, as the calculations need it. A name with _ at its end takes the page too,
; and the one without it stands for page 1.

.proc fload
.param at, byte, A1
    ADDK 1
    ST BA
    CALL fr_load
    RET
.endproc

.proc fload_
.param at, byte, A1
.param p, byte, BA
    CALL fr_load
    RET
.endproc

.proc fsecond
.param at, byte, A1
    ADDK 1
    ST BA
    CALL fr_second
    RET
.endproc

.proc fsecond_
.param at, byte, A1
.param p, byte, BA
    CALL fr_second
    RET
.endproc

.proc fkeep
.param at, byte, A1
    ADDK 1
    ST BA
    CALL fr_keep
    RET
.endproc

.proc fkeep_
.param at, byte, A1
.param p, byte, BA
    CALL fr_keep
    RET
.endproc

; F, or G, is a constant.
.proc fvalue
.param top, byte, $02
.param low, byte, $03
.param second, byte, $04
.param third, byte, $05
.param high, byte, $06
    PAGE
    RET
.endproc

.proc fother
.param top, byte, $0A
.param low, byte, $0B
.param second, byte, $0C
.param third, byte, $0D
.param high, byte, $0E
    PAGE
    RET
.endproc

; F is a whole number, which may have a sign.
.proc ffrom
.param value, word, B0, B1
.param minus, byte, B2
    PAGE
    ADD B2
    XORI 0
    BNW1 .signed
    CALL fr_from
    RET
.signed:
    CALL fr_signed
    RET
.endproc

.proc fcompare
.param wanted, byte, B9
    CALL fr_compare
    RET
.endproc

; The whole part of F
.proc fwhole
.result word, ACC, B0
    CALL fr_whole
    ADD B0
    ST A6
    ADD B1
    ST B0
    ADD A6
    RET
.endproc
