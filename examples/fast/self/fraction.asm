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

; A value that has to wait goes behind the fractions of the program. [$6F] is the page and
; [$6E] tells where the next one goes. The first one goes to 1, so that the last one ends
; with the page. The program stops here then.
.proc fpush
    ADD [$6F]
    ST BA
    ADD [$6E]
    ST A1
    CALL fr_keep
    ADD A1
    ADDK.ST 1
.full:
    BW2 .full
    ADD A1
    ST [$6E]
    RET
.endproc

.proc fpop
    ADD [$6F]
    ST BA
    ADD [$6E]
    ADDI 251
    ST A1
    ADD A1
    ST [$6E]
    CALL fr_load
    RET
.endproc

; What waits is the left operand, and F the right one.
.proc fback
    CALL fr_part
    CALL fpop
    RET
.endproc

; Forget an earlier error. All fractions begin with 0. Their pages are the first ones, and
; values wait in the next one.
.proc fbegin
.param waits, byte, BA
    ST BC
    ST A1
    PAGE
    ADDK 1
    ST [$6E]
    ADD BA
    ST [$6F]
.page:
    ADD BA
    SUBK.ST 1
    ADD BA
    XORI 0
    BW1 .done
    ADD BA
    PAGE
.cell:
    ST [A1]
    ADD A1
    ADDK.ST 1
    BW2 .page
    JMP .cell
.done:
    PAGE
    RET
.endproc
