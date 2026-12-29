; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Reading and writing the numbers of fraction.asm, one character at a time.
; The state is at $70 to $76.

; Start to read a number whose last byte is at ACC. All five bytes must be zero.
; $70 counts the digits from the first that is not 0, $71 is the exponent, $72 the
; part (0 before the point, 1 after it, 2 behind E), $73 is the number
; behind E and $74 its sign, 128 for a minus and 1 otherwise, and $75 is the place of the next digit.
.proc fr_start
.clobber $70, $71, $72, $73, $74, $75, $76
    ST [$75]
    ST [$70]
    ST [$71]
    ST [$72]
    ST [$73]
    ST [$74]
    RET
.endproc

; Take a digit, a point (98), an E (14) or its minus (81). ACC is 0 if it fits.
; Digits after the eighth are cut. PAGE is that of the number.
.proc fr_take
.param code, byte, B9
.clobber A1, BA, $70, $71, $72, $73, $74, $75
    ADD B9
    ADDI 246
    BW2 .mark
    ADD [$72]
    XORI 2
    BW1 .exponent
    ADD [$70]
    XORI 0
    BNW1 .later
    ADD [$72]
    XORI 0
    BW1 .first
    ADD [$71]
    SUBK 1
    ST [$71]
.first:
    ADD B9
    XORI 0
    BNW1 .keep
    RET
.later:
    ADD [$72]
    XORI 0
    BNW1 .keep
    ADD [$71]
    ADDK 1
    ST [$71]
.keep:
    ADD [$70]
    ADDI 248
    BW2 .cut
    ADD [$75]
    ST A1
    ADD [$70]
    ANDI 1
    BNW1 .low
    ADD B9
    ST.H [A1]
    JMP .count
.low:
    ADD B9
    ST.L [A1]
    ADD [$75]
    SUBK 1
    ST [$75]
.count:
    ADD [$70]
    ADDK 1
    ST [$70]
.cut:
    RET
.exponent:
    ADD [$73]
    ADDI 246
    BW2 .no
    ADD [$73]
    ADD [$73]
    ADD [$73]
    ADD [$73]
    ADD [$73]
    ST BA
    ADD BA
    ADD BA
    ADD B9
    ST [$73]
    ADD [$74]
    XORI 0
    BNW1 .cut
    ADDK 1
    ST [$74]
    RET
.mark:
    ADD B9
    XORI 98
    BNW1 .letter
    ADD [$72]
    XORI 0
    BNW1 .no
    ADDK 1
    ST [$72]
    RET
.letter:
    ADD B9
    XORI 14
    BNW1 .sign
    ADD [$72]
    XORI 2
    BW1 .no
    ADDK 2
    ST [$72]
    RET
.sign:
    ADD B9
    XORI 81
    BNW1 .no
    ADD [$72]
    XORI 2
    BNW1 .no
    ADD [$74]
    XORI 0
    BNW1 .no
    ADDI 128
    ST [$74]
    RET
.no:
    ADDK 1
    RET
.endproc

; Complete the number at A1. ACC is 0 if its exponent fits.
.proc fr_close
.param place, byte, A1
.clobber B9
    ADD [$70]
    XORI 0
    BNW1 .some
    RET
.some:
    ADD [$73]
    ST B9
    ADD [$74]
    ANDI 128
    BNW1 .minus
    ADD [$71]
    ADD B9
    JMP .join
.minus:
    ADD [$71]
    SUB B9
.join:
    ST B9
    ADD B9
    ADDI 64
    ANDI 128
    BNW1 .bad
    ADD B9
    ANDI 127
    ST [A1]
    RET
.bad:
    ADDK 1
    RET
.endproc

; Prepare to write F with B9 decimals, or with all its digits if B9 is 255, and
; answer with the number of characters. Further digits are cut. $70 counts zeros
; in front, $71 the digits and $72 the decimals to come. $74 is 1 if E and the
; exponent at $75 have to follow, which the caller writes. $76 is the sign.
.proc fr_format
.param decimals, byte, B9
.result byte, B9
.clobber A1, B1, $00, $01, $02, $70, $71, $72, $74, $75, $76
    CALL fr_size
    ST [$70]
    ST [$74]
    ADD [$02]
    ANDI 128
    ST [$76]
    ADD B9
    XORI 255
    BNW1 .placed
    ADDI 7
    ST B9
    ADDK 3
    ST A1
.zeros:
    ADD.L [A1]
    XORI 0
    BNW1 .last
    ADD B9
    SUBK.ST 1
    ADD.H [A1]
    XORI 0
    BNW1 .last
    ADD B9
    SUBK.ST 1
    ADD A1
    ADDK.ST 1
    ADD A1
    XORI 7
    BNW1 .zeros
.last:
    ADD B1
    ADDI 196
    ADDI 244
    BW2 .exponent
    JMP .count
.exponent:
    ADDK 1
    ST [$74]
    ADD B1
    ADDI 192
    ST [$75]
    ADDI 64
    ST B1
.count:
    ADD B9
    ADDI 64
    SUB B1
    ST B9
    ADD B9
    ANDI 128
    BW1 .placed
    ST B9
.placed:
    ADD B9
    ST [$72]
    ; Digits before the point, or zeros after it.
    ADD B1
    ADDI 192
    ST B1
    BW2 .digits
    SUB B1
    ST [$70]
    ST B1
.digits:
    ADD B1
    ADD B9
    ADDK 1
    ST [$71]
    ST [$00]
    ST [$01]
    ST [$02]
    ADD [$71]
    ST B9
    ADD [$72]
    XORI 0
    BW1 .sign
    ADD B9
    ADDK.ST 1
.sign:
    ; E and its exponent take 2 to 4 characters.
    ADD [$74]
    XORI 0
    BW1 .front
    ADD B9
    ADDK.ST 2
    ADD [$75]
    ST B1
    ADD B1
    ANDI 128
    BW1 .size
    SUB B1
    ST B1
    ADD B9
    ADDK.ST 1
.size:
    ADD B1
    ADDI 246
    BW2 .two
    JMP .front
.two:
    ADD B9
    ADDK.ST 1
.front:
    ADD [$76]
    XORI 0
    BW1 .done
    ADD B9
    ADDK.ST 1
.done:
    RET
.endproc

; The next character, or 0 after the last.
.proc fr_char
.clobber A1, A2, B9, $07, $70, $71, $72, $76
    ADD [$76]
    XORI 0
    BW1 .plain
    ST [$76]
    ADDI 45
    RET
.plain:
    ADD [$71]
    ST B9
    ADD B9
    XORI 0
    BNW1 .more
    RET
.more:
    ADD [$72]
    SUB B9
    XORI 0
    BNW1 .digit
    ADDI 255
    ST [$72]
    ADDI 46
    RET
.digit:
    ADD B9
    SUBK 1
    ST [$71]
    ADD [$70]
    XORI 0
    BW1 .own
    ADD [$70]
    SUBK 1
    ST [$70]
    ADDI 48
    RET
.own:
    ST [$07]
    ST A1
    ST A2
    CALL fr_shift
    ADD [$07]
    ADDI 48
    RET
.endproc
