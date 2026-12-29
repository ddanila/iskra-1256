; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Fractions of eight decimal digits. FAST Interactive uses the same routines.
;
; A number takes five bytes, as in П7. The first has the sign in bit 7 and the
; exponent of ten in the others, from -64 to 63. Four bytes hold the digits d.ddddddd,
; the last ones first. Zero is five zero bytes.
;
; F is at $02 and G at $0A, so that their digits lie where BCDADD wants them. The
; routines leave their result in F and change G, page zero up to $17, B0 to BB, A1
; and A2. PAGE stays 0. An error leaves its code in BC.

; Clear up to the next multiple of 8.
.proc fr_clear
.param from, byte, A1
.loop:
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD A1
    ANDI 7
    BNW1 .loop
    RET
.endproc

; Copy B4 to B7.
.proc fr_put
.param to, byte, A2
.clobber A1
    ADDI $24
    ST A1
.loop:
    ADD [A1]
    ST [A2]
    ADD A2
    ADDK.ST 1
    ADD A1
    ADDK.ST 1
    ADD A1
    ANDI 3
    BNW1 .loop
    RET
.endproc

; Copy up to the next multiple of 8.
.proc fr_copy
.param from, byte, A1
.param to, byte, A2
.loop:
    ADD [A1]
    ST [A2]
    ADD A2
    ADDK.ST 1
    ADD A1
    ADDK.ST 1
    ADD A1
    ANDI 7
    BNW1 .loop
    RET
.endproc

; Take eight bytes times ten to another place, or the same.
.proc fr_shift
.param from, byte, A1
.param to, byte, A2
.clobber BA, BB
    ST BB
.loop:
    ADD.H [A1]
    ST BA
    ADD.L [A1]
    ST.H [A2]
    ADD BB
    ST.L [A2]
    ADD BA
    ST BB
    ADD A1
    ADDK.ST 1
    ADD A2
    ADDK.ST 1
    ADD A2
    ANDI 7
    BNW1 .loop
    RET
.endproc

; The exponent of a first byte, as a signed byte.
.proc fr_exponent
.param value, byte, B1
.result byte, B1
    ADD B1
    ANDI 127
    XORI 64
    ADDI 192
    ST B1
    RET
.endproc

; Signs of F and G to B0 and B3, exponents to B1 and B2.
.proc fr_open
.clobber B0, B1, B2, B3
    ADD [$0A]
    ST B1
    CALL fr_exponent
    ADD B1
    ST B2
    ADD [$02]
    ST B1
    CALL fr_exponent
    ADD [$0A]
    ANDI 128
    ST B3
    ADD [$02]
    ANDI 128
    ST B0
    RET
.endproc

; Put the digits of G at $10 and 10G at $08, clear the rest and move F to B4.
; BCDSUB answers W2 from the first digit of its $08 operand but from the second
; digit of the other, which therefore must be the one with more room at its top.
.proc fr_ready
.clobber A1, A2, B4, B5, B6, B7, $08, $09, $0A, $0F
    ST [$08]
    ST [$09]
    ST [$0A]
    ST [$0F]
    ADDI 8
    ST A1
    ADDI 16
    ST A2
    CALL fr_copy
    ADDI 8
    ST A1
    ADDI 8
    ST A2
    CALL fr_shift
    ADD [$03]
    ST B4
    ADD [$04]
    ST B5
    ADD [$05]
    ST B6
    ADD [$06]
    ST B7
    ST A1
    CALL fr_clear
    RET
.endproc

; Move the sixteen digits at $00 up until the first is not 0. B1 is its exponent.
; They may all be 0.
.proc fr_top
.param exponent, byte, B1
.clobber A1, A2, B9
    ADDI 16
    ST B9
.shift:
    ADD [$07]
    ANDI $F0
    BNW1 .done
    ST A1
    ST A2
    CALL fr_shift
    ADD B1
    SUBK.ST 1
    ADD B9
    SUBK.ST 1
    ADD B9
    XORI 0
    BNW1 .shift
.done:
    RET
.endproc

; Sixteen digits at $00 become a number with the sign B0.
.proc fr_finish
.param exponent, byte, B1
.param sign, byte, B0
.clobber A1, BC, $00, $01, $02, $03, $04, $05, $06, $07, $0B
    CALL fr_top
    ADD [$07]
    XORI 0
    BNW1 .round
    RET
.round:
    ADDI 8
    ST A1
    CALL fr_clear
    ADDI $50
    ST [$0B]
    ADDI 8
    BCDADD
    BW2 .carry
    JMP .store
.carry:
    ADDI $10
    ST [$07]
    ADD B1
    ADDK.ST 1
.store:
    ADD B1
    ADDI 64
    ANDI 128
    BNW1 .range
    ADD [$04]
    ST [$03]
    ADD [$05]
    ST [$04]
    ADD [$06]
    ST [$05]
    ADD [$07]
    ST [$06]
    ADD B1
    ANDI 127
    ADD B0
    ST [$02]
    RET
.range:
    ADD B1
    ANDI 128
    BNW1 .small
    ADDK 3
    ST BC
.small:
    ST A1
    CALL fr_clear
    RET
.endproc

; F = F - G
.proc fr_sub
.clobber $0A
    ADD [$0A]
    ADDI 128
    ST [$0A]
    CALL fr_add
    RET
.endproc

; F = F + G
.proc fr_add
.clobber A1, A2, B0, B1, B8, $00, $01, $02, $03, $04, $05, $06, $07
    ADD [$0E]
    XORI 0
    BW1 .done
    ADD [$06]
    XORI 0
    BW1 .swap
    CALL fr_open
    ADD B1
    SUB B2
    ST B8
    ADD B8
    ANDI 128
    BNW1 .swap
    ADD B8
    ADDI 246
    BW2 .done
    CALL fr_ready
    ; The digits of G go down by B8 places.
    ADD B8
    ADDK.ST 1
    CALL fr_align
    ADDI 8
    ST A1
    CALL fr_clear
    ADDI $0B
    ST A2
    CALL fr_put
    ADD B1
    ADDK.ST 2
    ADD B0
    SUB B3
    XORI 0
    BNW1 .minus
    ADDI 8
    BCDADD
    JMP .finish
.minus:
    ADDI 8
    BCDSUB
    BW2 .larger
    CALL fr_minus
    JMP .finish
.larger:
    ADD B3
    ST B0
.finish:
    CALL fr_finish
    RET
.done:
    RET
.swap:
    CALL fr_swap
    JMP fr_add
.endproc

; Add the number at $10 moved down by B8 - 1 places. $08 has it moved up by one.
.proc fr_align
.param places, byte, B8
.clobber $00, $01, $02, $03, $04, $05, $06, $07
    ADD B8
    ADDI lo(.places)
    TABLE
    BCDADD
    RET
.places:
    .byte 8, 0, 9, 1, 10, 2, 11, 3, 12, 4, 13
.endproc

; Take the sixteen digits from zero.
.proc fr_minus
.clobber A1, A2, $00, $01, $02, $03, $04, $05, $06, $07
    ST A1
    ADDI 8
    ST A2
    CALL fr_copy
    ST A1
    CALL fr_clear
    ADDI 8
    BCDSUB
    RET
.endproc

.proc fr_swap
.clobber A1, A2, BA
    ADDK 2
    ST A1
.loop:
    ADD A1
    ADDI 8
    ST A2
    ADD [A1]
    ST BA
    ADD [A2]
    ST [A1]
    ADD BA
    ST [A2]
    ADD A1
    ADDK.ST 1
    ADD A1
    XORI 7
    BNW1 .loop
    RET
.endproc

; F = F * G
.proc fr_mul
.clobber B0, B1
    CALL fr_open
    ADD B3
    ADD B0
    ST B0
    ADD B1
    ADD B2
    ADDK 1
    ST B1
    CALL fr_ready
    CALL fr_product
    CALL fr_finish
    RET
.endproc

; Add the number at $10 times the digits in B4 to B7. $08 has ten times the number.
.proc fr_product
.clobber A1, B8, B9
    ADDK 3
    ST B8
    ADDI $24
    ST A1
.next:
    ADD.L [A1]
    ST B9
    ADD B8
    CALL fr_times
    ADD.H [A1]
    ST B9
    ADD B8
    ADDI 8
    CALL fr_times
    ADD A1
    ADDK.ST 1
    ADD B8
    SUBK.ST 1
    BW2 .next
    RET
.endproc

; Add the operand that ACC selects B9 times.
.proc fr_times
.clobber B9, BA, $00, $01, $02, $03, $04, $05, $06, $07
    ST BA
.loop:
    ADD B9
    SUBK.ST 1
    BW2 .more
    RET
.more:
    ADD BA
    BCDADD
    JMP .loop
.endproc

; F = F / G
.proc fr_div
.clobber A1, A2, B0, B1, B8, BC, $03
    ADD [$0E]
    XORI 0
    BW1 .zero
    CALL fr_open
    ADD B3
    ADD B0
    ST B0
    ADD B1
    SUB B2
    ST B1
    CALL fr_ready
    ; F moves up by one place, so that the rest never leaves the bytes in use.
    ADDK 3
    ST A2
    CALL fr_put
    ST A1
    ST A2
    CALL fr_shift
    ST B8
    ADDI $27
    ST A1
.next:
    ADD B8
    ADDI 8
    CALL fr_digit
    ST.H [A1]
    ADD B8
    CALL fr_digit
    ST.L [A1]
    ADD A1
    SUBK.ST 1
    ADD B8
    ADDK.ST 1
    ADD B8
    XORI 5
    BNW1 .next
    ST A1
    CALL fr_clear
    ADDK 4
    ST A2
    CALL fr_put
    ADD B3
    ST [$03]
    CALL fr_finish
    RET
.zero:
    ADDI 11
    ST BC
    RET
.endproc

; How often the operand that ACC selects goes into the rest.
.proc fr_digit
.clobber B9, BA, $00, $01, $02, $03, $04, $05, $06, $07
    ST BA
    ST B9
.loop:
    ADD BA
    BCDSUB
    BW2 .more
    ADD BA
    BCDADD
    ADD B9
    RET
.more:
    ADD B9
    ADDK.ST 1
    JMP .loop
.endproc

; Change the sign of F.
.proc fr_negate
.clobber $02
    ADD [$06]
    XORI 0
    BW1 .zero
    ADD [$02]
    ADDI 128
    ST [$02]
.zero:
    RET
.endproc

; The exponent of F plus 64 in B1.
.proc fr_size
.result byte, B1
    ADD [$02]
    ANDI 127
    XORI 64
    ST B1
    RET
.endproc

; A word as a number. BCDADD doubles the digits and its carry adds a bit.
.proc fr_from
.param value, word, B0, B1
.clobber A1, B9, BA, $00, $01, $02, $03, $04, $05, $06, $07, $0D, $0E, $0F
    ST A1
    CALL fr_clear
    ADD B1
    XORI 0
    BNW1 .large
    ADD B0
    ADDI 246
    BW2 .large
    ADDK 4
    ADDK 2
    ST A1
    ADD B0
    ST.H [A1]
    RET
.large:
    ADDI 16
    ST B9
.loop:
    ADD [$00]
    ST [$0D]
    ADD [$01]
    ST [$0E]
    ADD [$02]
    ST [$0F]
    ADDI 13
    ST BA
    ADD B1
    ADD B1
    ST B1
    BW2 .one
    JMP .low
.one:
    ADDI 141
    ST BA
.low:
    ADD B0
    ADD B0
    ST B0
    BW2 .carry
    JMP .add
.carry:
    ADD B1
    ADDK.ST 1
.add:
    ADD BA
    BCDADD
    ADD B9
    SUBK.ST 1
    ADD B9
    XORI 0
    BNW1 .loop
    ADD [$00]
    ST [$05]
    ADD [$01]
    ST [$06]
    ADD [$02]
    ST [$07]
    ST [$00]
    ST [$01]
    ST [$02]
    ADDI 5
    ST B1
    CALL fr_finish
    RET
.endproc

; The same for a word with a sign.
.proc fr_signed
.param value, word, B0, B1
    ADD B1
    ANDI 128
    BNW1 .minus
    CALL fr_from
    RET
.minus:
    CALL fr_turn
    CALL fr_from
    CALL fr_negate
    RET
.endproc

; B1:B0 with the other sign.
.proc fr_turn
.clobber B0, B1
    SUB B0
    ST B0
    BW2 .none
    SUB B1
    SUBK 1
    ST B1
    RET
.none:
    SUB B1
    ST B1
    RET
.endproc

; Ten times a word and a digit. ACC is 1 if that is more than a word.
.proc fr_ten
.param value, word, B0, B1
.param digit, byte, B2
.result word, B0, B1
.clobber B3, BA
    ST B3
    ADDI 10
    ST BA
.loop:
    ADD B0
    ADD B2
    ST B2
    BW2 .carry
    JMP .high
.carry:
    ADD B3
    ADDK.ST 1
    BW2 .bad
.high:
    ADD B1
    ADD B3
    ST B3
    BW2 .bad
    ADD BA
    SUBK.ST 1
    ADD BA
    XORI 0
    BNW1 .loop
    ADD B2
    ST B0
    ADD B3
    ST B1
    RET
.bad:
    ADDK 1
    RET
.endproc

; Cut F to a word B1:B0, from -32768 to 65535.
.proc fr_whole
.result word, B0, B1
.clobber A1, A2, B2, B8, B9, BC, $00, $01, $02, $07
    ST B0
    ST B1
    ADD [$02]
    ANDI 128
    ST B8
    CALL fr_size
    ADD B1
    ADDI 192
    ST B9
    ST B1
    BW2 .some
    RET
.some:
    ST [$00]
    ST [$01]
    ST [$02]
.next:
    ST [$07]
    ST A1
    ST A2
    CALL fr_shift
    ADD [$07]
    ST B2
    CALL fr_ten
    XORI 0
    BNW1 .bad
    ADD B9
    SUBK.ST 1
    BW2 .next
    ADD B8
    XORI 0
    BNW1 .minus
    RET
.minus:
    CALL fr_turn
    ; Of the numbers above 32767 only 32768 keeps the top bit.
    ADD B0
    ADD B1
    XORI 0
    BW1 .done
    ADD B1
    ANDI 128
    BW1 .bad
.done:
    RET
.bad:
    ADDK 3
    ST BC
    RET
.endproc

; Compare F with G. B9 asks for equal (0), less (1) or greater (2), and with bit 7
; for the opposite. F becomes 1 or 0.
.proc fr_compare
.param wanted, byte, B9
.clobber B0, B1, BA, BE
    ADD B9
    ST BE
    CALL fr_sub
    ST BA
    ADD [$06]
    XORI 0
    BW1 .told
    ADD [$02]
    ANDI 128
    BNW1 .less
    ADDK 1
.less:
    ADDK 1
    ST BA
.told:
    ADD BE
    SUB BA
    ST BA
    ST B0
    ST B1
    ADD BA
    ANDI 3
    BNW1 .other
    ADDK 1
    ST B0
.other:
    ADD BE
    ANDI 128
    BW1 .done
    ADD B0
    XORI 1
    ST B0
.done:
    CALL fr_from
    RET
.endproc
