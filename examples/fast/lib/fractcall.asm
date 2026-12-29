; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; What native FAST needs around the routines of fraction.asm and
; fractext.asm. The compiler of common programs calls these. FAST Interactive has its own.

; Forget an earlier error and turn to page zero, where the other routines work.
.proc fr_begin
.clobber BC
    ST BC
    PAGE
    RET
.endproc

.proc fr_page
    PAGE
    RET
.endproc

; The error of the calculation, or 0.
.proc fr_fault
.result byte, B0
    ADD BC
    ST B0
    RET
.endproc

; Load F, or G, from a page of fractions.
.proc fr_load
.param p, page, BA
.param at, byte, A1
.clobber $02, $03, $04, $05, $06
    ADD BA
    PAGE
    ADD [A1]
    ST [$02]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$03]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$04]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$05]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$06]
    PAGE
    RET
.endproc

.proc fr_second
.param p, page, BA
.param at, byte, A1
.clobber $0A, $0B, $0C, $0D, $0E
    ADD BA
    PAGE
    ADD [A1]
    ST [$0A]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$0B]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$0C]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$0D]
    ADD A1
    ADDK.ST 1
    ADD [A1]
    ST [$0E]
    PAGE
    RET
.endproc

; Store F.
.proc fr_keep
.param p, page, BA
.param at, byte, A1
    ADD BA
    PAGE
    ADD [$02]
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD [$03]
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD [$04]
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD [$05]
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD [$06]
    ST [A1]
    PAGE
    RET
.endproc

; F, or G, is a constant.
.proc fr_value
.param top, byte, $02
.param low, byte, $03
.param second, byte, $04
.param third, byte, $05
.param high, byte, $06
    RET
.endproc

.proc fr_other
.param top, byte, $0A
.param low, byte, $0B
.param second, byte, $0C
.param third, byte, $0D
.param high, byte, $0E
    RET
.endproc

; G = F
.proc fr_part
.clobber $0A, $0B, $0C, $0D, $0E
    ADD [$02]
    ST [$0A]
    ADD [$03]
    ST [$0B]
    ADD [$04]
    ST [$0C]
    ADD [$05]
    ST [$0D]
    ADD [$06]
    ST [$0E]
    RET
.endproc

.proc fr_abs
.clobber $02
    ADD [$02]
    ANDI 127
    ST [$02]
    RET
.endproc

; F becomes 1 or 0 for a condition.
.proc fr_not
.clobber B0, B1
    ST B0
    ST B1
    ADD [$06]
    XORI 0
    BNW1 .no
    ADDK 1
    ST B0
.no:
    CALL fr_from
    RET
.endproc

.proc fr_and
.clobber B0, B1
    ADD [$06]
    XORI 0
    BNW1 .second
    RET
.second:
    ST B0
    ADD [$0E]
    XORI 0
    BW1 .no
    ADDK 1
    ST B0
.no:
    ST B1
    CALL fr_from
    RET
.endproc

.proc fr_or
.clobber B0, B1
    ADD [$06]
    XORI 0
    BNW1 .yes
    ST B0
    ADD [$0E]
    XORI 0
    BW1 .no
.yes:
    ADDK 1
    ST B0
.no:
    ST B1
    CALL fr_from
    RET
.endproc

; The digit after those that fr_whole has taken.
.proc fr_tenths
.result byte, B0
.clobber A1
    PAGE
    ADDI 6
    ST A1
    ADD.H [A1]
    ST B0
    RET
.endproc

; Start to read a number into F.
.proc fr_blank
.clobber A1
    PAGE
    ST A1
    CALL fr_clear
    ADDI 6
    CALL fr_start
    RET
.endproc

; Take a code of fr_take. The result is not 0 if it does not fit.
.proc fr_accept
.param code, byte, B9
.result byte, B0
    PAGE
    CALL fr_take
    ST B0
    RET
.endproc

; Complete the number. The result is not 0 if its exponent does not fit.
.proc fr_ended
.result byte, B0
.clobber A1
    PAGE
    ADDK 2
    ST A1
    CALL fr_close
    ST B0
    RET
.endproc

; Did the number have a point or an exponent?
.proc fr_pointed
.result byte, B0
    ADD [$72]
    ST B0
    RET
.endproc

; The next character of the number that fr_format prepares, or 0. E and the
; exponent follow the digits, and $74 tells how far they are.
.proc fr_letter
.result byte, B0
.clobber B1, $74, $75
    PAGE
    CALL fr_char
    ST B0
    ADD B0
    XORI 0
    BNW1 .done
    ADD [$74]
    XORI 0
    BW1 .done
    ADD [$74]
    XORI 1
    BNW1 .tail
    ADDK 2
    ST [$74]
    ADDI 69
    ST B0
.done:
    RET
.tail:
    ADD [$75]
    ANDI 128
    BW1 .plus
    ADD [$75]
    ST B0
    SUB B0
    ST [$75]
    ADDI 45
    ST B0
    RET
.plus:
    ADD [$74]
    XORI 3
    BW1 .units
    ADDK 3
    ST [$74]
    ADD [$75]
    ADDI 246
    BW2 .tens
    JMP .units
.tens:
    ADDI 48
    ST B0
.count:
    ADD [$75]
    ADDI 246
    ST B1
    BW2 .more
    RET
.more:
    ADD B1
    ST [$75]
    ADD B0
    ADDK.ST 1
    JMP .count
.units:
    ST [$74]
    ADD [$75]
    ADDI 48
    ST B0
    RET
.endproc
