; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Functions of the fractions in fraction.asm. Argument and result are F.
; Each function runs short programs that tools/fast/functions.py writes into the
; tables below. They have three memories of five bytes at $70 to $7E. BC to BF and
; A5 to A7 change as well. Angles are in radians.

; The next byte of a program. A6 is its place and A7 is not 0 for the second table.
.proc fr_next
.param place, byte, A6
.param second, byte, A7
.result byte, BF
    ADD A7
    XORI 0
    BNW1 .second
    CALL fr_table1
    JMP .got
.second:
    CALL fr_table2
.got:
    ST BF
    ADD A6
    ADDK.ST 1
    RET
.endproc

.proc fr_table1
    ADD A6
    ADDI lo(.table)
    TABLE
    RET
.table:
; Table 1
    .byte $61, $30, $7F, $77, $19, $66, $63, $10, $07, $00, $00, $00, $30, $71, $20, $07
    .byte $00, $00, $00, $30, $62, $30, $80, $00, $70, $70, $15, $11, $61, $52, $30, $FB
    .byte $95, $67, $32, $96, $11, $61, $31, $62, $00, $50, $7A, $26, $99, $24, $27, $32
    .byte $10, $FC, $87, $00, $84, $19, $32, $10, $7D, $19, $33, $33, $83, $32, $10, $FF
    .byte $67, $66, $66, $16, $32, $31, $11, $00, $50, $7B, $88, $37, $46, $24, $32, $10
    .byte $FD, $89, $75, $88, $13, $32, $10, $7E, $51, $66, $66, $41, $32, $10, $FF, $00
    .byte $00, $00, $50, $32, $10, $00, $00, $00, $00, $10, $00, $63, $00, $61, $53, $41
    .byte $00, $10, $07, $00, $00, $00, $30, $71, $20, $07, $00, $00, $00, $30, $23, $00
.endproc

.proc fr_table2
    ADD A6
    ADDI lo(.table)
    TABLE
    RET
.table:
; Table 2
    .byte $61, $10, $00, $00, $00, $00, $10, $62, $51, $20, $00, $00, $00, $00, $10, $42
    .byte $00, $61, $50, $80, $00, $00, $00, $10, $41, $00, $61, $31, $00, $62, $50, $7E
    .byte $49, $34, $07, $31, $32, $10, $7E, $09, $60, $71, $65, $32, $10, $7E, $47, $44
    .byte $00, $89, $32, $10, $7F, $86, $38, $09, $11, $32, $10, $7F, $58, $49, $28, $14
    .byte $32, $10, $7F, $87, $99, $99, $19, $32, $10, $7F, $33, $33, $33, $33, $32, $31
    .byte $11, $00, $10, $7F, $16, $98, $53, $78, $10, $7F, $16, $98, $53, $78, $00
.endproc

; Copy a number.
.proc fr_move
.param from, byte, A1
.param to, byte, A2
.clobber BB
    ADDI 5
    ST BB
.loop:
    ADD [A1]
    ST [A2]
    ADD A1
    ADDK.ST 1
    ADD A2
    ADDK.ST 1
    ADD BB
    SUBK.ST 1
    ADD BB
    XORI 0
    BNW1 .loop
    RET
.endproc

; The high half of a code is the operation. The low half is 0 before a constant and
; otherwise the number of a memory plus 1.
.proc fr_run
.param second, byte, A7
.param start, byte, A6
.clobber A1, A2, A5, BD, $70, $71, $72, $73, $74, $75, $76, $77, $78, $79, $7A, $7B, $7C, $7D, $7E
.loop:
    CALL fr_next
    ADD BF
    ST A5
    ADD A5
    XORI 0
    BNW1 .more
    RET
.more:
    ADDI $0A
    ST A2
    ADD.L A5
    XORI 0
    BNW1 .memory
.constant:
    CALL fr_next
    ADD BF
    ST [A2]
    ADD A2
    ADDK.ST 1
    ADD A2
    XORI $0F
    BNW1 .constant
    JMP .go
.memory:
    ADD.L A5
    ADD.L A5
    ADD.L A5
    ADD.L A5
    ADD.L A5
    ADDI $6B
    ST A1
    ADD.H A5
    XORI 6
    BW1 .store
    CALL fr_move
.go:
    ADD.H A5
    DISPATCH page(.go)
    .byte 0, lo(.add), lo(.sub), lo(.mul), lo(.div), lo(.load), 0, lo(.quarter)
.add:
    CALL fr_add
    JMP .loop
.sub:
    CALL fr_sub
    JMP .loop
.mul:
    CALL fr_mul
    JMP .loop
.div:
    CALL fr_div
    JMP .loop
.load:
    CALL fr_swap
    JMP .loop
.store:
    ADD A1
    ST A2
    ADDK 2
    ST A1
    CALL fr_move
    JMP .loop
.quarter:
    ADD [$03]
    ST A5
    ADD.H A5
    ADD.H A5
    ADD.L A5
    ST BD
    JMP .loop
.endproc

.proc fr_sin
.clobber BE
    ST BE
    CALL fr_wave
    RET
.endproc

.proc fr_cos
.clobber BE
    ADDK 1
    ST BE
    CALL fr_wave
    RET
.endproc

; The sine of F plus BE quarters of a turn. A million is too much. Memory 0 gets the
; angle to the nearest quarter, memory 1 its square and BD the number of quarters.
.proc fr_wave
.param quarters, byte, BE
.clobber A6, A7, BC, BD
    CALL fr_size
    ADD B1
    ADDI 186
    BW2 .bad
    ST A7
    ADDI 0 ; start of reduce
    ST A6
    CALL fr_run
    ADD BD
    ADD BE
    ST BD
    CALL fr_quarter
    RET
.bad:
    ADDK 3
    ST BC
    RET
.endproc

.proc fr_quarter
.param quarters, byte, BD
.clobber A6, A7
    ST A7
    ADD BD
    ANDI 1
    BNW1 .odd
    ADDI 41 ; start of sine
    JMP .run
.odd:
    ADDI 72 ; start of cosine
.run:
    ST A6
    CALL fr_run
    ADD BD
    ANDI 2
    BW1 .done
    CALL fr_negate
.done:
    RET
.endproc

.proc fr_tan
.clobber A6, A7, BD
    CALL fr_sin
    ADD BC
    XORI 0
    BNW1 .done
    ST A7
    ADDI 107 ; start of keep
    ST A6
    CALL fr_run
    ADD BD
    ADDK.ST 1
    CALL fr_quarter
    ADDI 109 ; start of over
    ST A6
    CALL fr_run
.done:
    RET
.endproc

; The next eight bytes of the table, a logarithm, to $08. The first is that of 10
; with three digits before the point. The others have one, and are those of 10 and
; of 1 + 10^-k for k from 0 to 7.
.proc fr_logarithm
.param place, byte, A6
.clobber A1
    ADDI 8
    ST A1
.loop:
    ADD A6
    ADDI lo(.table)
    TABLE
    ST [A1]
    ADD A6
    ADDK.ST 1
    ADD A1
    ADDK.ST 1
    ADD A1
    ANDI 7
    BNW1 .loop
    RET
.table:
; Table 3
    .byte $40, $99, $92, $50, $58, $02, $23, $00, $46, $40, $99, $92, $50, $58, $02, $23
    .byte $45, $99, $55, $80, $71, $14, $93, $06, $25, $43, $80, $79, $01, $31, $95, $00
    .byte $68, $31, $85, $30, $03, $95, $09, $00, $84, $30, $33, $00, $95, $99, $00, $00
    .byte $33, $03, $00, $95, $99, $09, $00, $00, $00, $00, $95, $99, $99, $00, $00, $00
    .byte $00, $95, $99, $99, $09, $00, $00, $00, $95, $99, $99, $99, $00, $00, $00, $00
.endproc

; Move the sixteen digits to $10 and ten times them to $08.
.proc fr_aside
.clobber A1, A2
    ST A1
    ADDI 16
    ST A2
    CALL fr_copy
    ST A1
    ADDI 8
    ST A2
    CALL fr_shift
    ST A1
    CALL fr_clear
    RET
.endproc

; Move the digits up as far as they go and then down by two places.
.proc fr_room
.param exponent, byte, B1
.clobber $00, $01, $02, $03, $04, $05, $06, $07
    CALL fr_top
    CALL fr_aside
    ADDK 1
    BCDADD
    RET
.endproc

; Multiply the sixteen digits by 1 + 10^-k. A7 is $70 + k. The old ones stay at $10.
.proc fr_grow
.param place, byte, A7
.clobber B8, $00, $01, $02, $03, $04, $05, $06, $07
    CALL fr_aside
    ADD A7
    ADDI 145
    ST B8
    CALL fr_align
    BCDADD
    RET
.endproc

; Move A7 on by one. W1 tells that it was the last of eight.
.proc fr_step
.clobber A7
    ADD A7
    ADDK.ST 1
    ADD A7
    XORI $78
    RET
.endproc

; Multiply the digits by factors 1 + 10^-k as long as they stay below 10, and count
; them at $70. The sum of the logarithms is that of 10 less that of the digits.
.proc fr_ln
    CALL fr_long
    CALL fr_finish
    RET
.endproc

; The first two digits from those at A1, or 1 if others follow.
.proc fr_first
.param place, byte, A1
.loop:
    ADD [A1]
    XORI 0
    BNW1 .more
    ADD A1
    ADDK.ST 1
    ADD A1
    ANDI 3
    XORI 2
    BNW1 .loop
    ADD [A1]
    RET
.more:
    ADDK 1
    RET
.endproc

; The same with all sixteen digits, for fr_finish. B0 is the sign and B1 the exponent.
.proc fr_long
.clobber A1, A2, A6, A7, B0, B1, B9, BC, BE, $00, $01, $02, $03, $04, $05, $06, $07, $70, $71, $72, $73, $74, $75, $76, $77
    ADD [$06]
    XORI 0
    BW1 .bad
    ADD [$02]
    ANDI 128
    BNW1 .bad
    CALL fr_size
    ADD B1
    ADDI 193
    ST BE
    ; That of 1 has to be exactly 0.
    ADD BE
    XORI 1
    BNW1 .go
    ADDK 3
    ST A1
    CALL fr_first
    XORI $10
    BNW1 .go
    ST A1
    CALL fr_clear
    ST B0
    ST B1
    RET
.go:
    ST [$00]
    ST [$01]
    ST [$02]
    ST [$07]
    ADDI $70
    ST A7
.factor:
    ST [A7]
.more:
    CALL fr_grow
    ADD [$07]
    XORI 0
    BNW1 .back
    ADD [A7]
    ADDK 1
    ST [A7]
    JMP .more
.back:
    ST A2
    ADDI 16
    ST A1
    CALL fr_copy
    CALL fr_step
    BNW1 .factor
    ; What is missing to 10 is less than 10^-6, so its tenth is the logarithm.
    CALL fr_minus
    ST [$07]
    ST A1
    ST A2
    CALL fr_shift
    ADDI 16
    ST A6
    ADDI $70
    ST A7
.sum:
    CALL fr_logarithm
    ADD [A7]
    ST B9
    ADDI 8
    CALL fr_times
    CALL fr_step
    BNW1 .sum
    ; Add as many logarithms of 10 as the exponent says. Near 1 two more digits
    ; count, and there is at most one of them.
    ADD BE
    ANDI 254
    BW1 .near
    ST A1
    ADDI 16
    ST A2
    CALL fr_copy
    ST A1
    CALL fr_clear
    ADDK 1
    BCDADD
    ST A6
    ADDK 2
    JMP .join
.near:
    ADDI 8
    ST A6
.join:
    ST B1
    ADD BE
    ANDI 128
    BNW1 .minus
    ADD BE
    XORI 0
    BW1 .minus
    CALL fr_minus
    ST B0
    ADD BE
    JMP .count
.minus:
    ADDI 128
    ST B0
    SUB BE
.count:
    ST B9
    CALL fr_logarithm
    ADDI 8
    CALL fr_times
    RET
.bad:
    ST [$06]
    ADDK 3
    ST BC
    RET
.endproc

; F to the power of G. A number below 0 needs a whole power.
.proc fr_pow
.clobber A1, A2, A6, A7, B1, B2, B4, B5, B6, B7, BC, BD, $06, $79
    ADD [$0E]
    XORI 0
    BNW1 .some
    ST A1
    CALL fr_clear
    ADDI $10
    ST [$06]
    RET
.divide:
    ADDI 11
    ST BC
    RET
.zero:
    ADD [$0A]
    ANDI 128
    BNW1 .divide
    RET
.some:
    ADD [$06]
    XORI 0
    BW1 .zero
    ; A square is a product.
    ADD [$0A]
    XORI 0
    BNW1 .other
    ADDI $0B
    ST A1
    CALL fr_first
    XORI $20
    BNW1 .other
    ADDK 2
    ST A1
    ADDI $0A
    ST A2
    CALL fr_move
    CALL fr_mul
    RET
.other:
    ADDI $0A
    ST A1
    ADDI $7A
    ST A2
    CALL fr_move
    ST [$79]
    ADD [$02]
    ANDI 128
    BW1 .plus
    ; Is the power whole and odd?
    ADDK 2
    ST A1
    ADDI $75
    ST A2
    CALL fr_move
    CALL fr_swap
    ST A7
    ADDI 113 ; start of whole
    ST A6
    CALL fr_run
    ADD [$06]
    XORI 0
    BNW1 .bad
    ADDI $75
    ST A1
    ADDK 2
    ST A2
    CALL fr_move
    CALL fr_negate
    ADD BD
    ANDI 1
    ST [$79]
.plus:
    CALL fr_long
    ADD [$7A]
    ANDI 128
    ADD B0
    ST BD
    CALL fr_room
    CALL fr_aside
    ADD [$7B]
    ST B4
    ADD [$7C]
    ST B5
    ADD [$7D]
    ST B6
    ADD [$7E]
    ST B7
    ADD B1
    ST B2
    ADD [$7A]
    ST B1
    CALL fr_exponent
    ADD B2
    ADDK 1
    ADD B1
    ST B1
    CALL fr_product
    CALL fr_raise
    ADD [$79]
    XORI 0
    BW1 .done
    CALL fr_negate
.done:
    RET
.bad:
    ADDK 3
    ST BC
    RET
.endproc

.proc fr_exp
.clobber B1, BD, $00, $01, $02, $07
    ADD [$02]
    ANDI 128
    ST BD
    ADD [$02]
    ST B1
    CALL fr_exponent
    ADD B1
    ADDK.ST 2
    ST [$00]
    ST [$01]
    ST [$02]
    ST [$07]
    CALL fr_raise
    RET
.endproc

; e to the power of the sixteen digits, whose first has the exponent B1. BD is the
; sign. A power up to 147 is possible, and below -147 the result is 0. Take off
; logarithms of 10, which gives the exponent, and then those of the factors
; 1 + 10^-k. Multiply these.
.proc fr_raise
.param exponent, byte, B1
.param sign, byte, BD
.clobber A1, A2, A6, A7, B0, B8, BC, BE, $00, $01, $02, $03, $04, $05, $06, $07
    CALL fr_room
    ST A1
    ST A2
    CALL fr_shift
    CALL fr_aside
    ADDK 2
    SUB B1
    ST B8
    ADD B8
    ANDI 128
    BNW1 .large
    ADD B8
    ADDI 245
    BW2 .placed
    CALL fr_align
    ADD [$07]
    ADDI $E0
    BW2 .large
.placed:
    ST A6
    CALL fr_logarithm
    ADDI 8
    CALL fr_digit
    ST BE
    ADD BD
    XORI 0
    BW1 .plus
    ADDI 8
    BCDSUB
    CALL fr_minus
    SUB BE
    SUBK 1
    ST BE
.plus:
    ADDI 16
    ST A6
    ADDI $70
    ST A7
.split:
    CALL fr_logarithm
    ADDI 9
    CALL fr_digit
    ST [A7]
    CALL fr_step
    BNW1 .split
    ; The rest is less than 10^-6 and the logarithm of 1 more.
    ADDI $10
    ST [$06]
    ADDI $70
    ST A7
.build:
    ADD [A7]
    XORI 0
    BW1 .none
    CALL fr_grow
    ADD [A7]
    SUBK 1
    ST [A7]
    JMP .build
.none:
    CALL fr_step
    BNW1 .build
    ADD BE
    ADDK 2
    ST B1
    ST B0
    CALL fr_finish
    RET
.large:
    ADD BD
    XORI 0
    BNW1 .zero
    ADDK 3
    ST BC
    RET
.zero:
    ST A1
    CALL fr_clear
    RET
.endproc

; Digit by digit. The sum of 5, 15, 25 up to 10n - 5 is 5 n squared, so counting
; how many of these go into 5F gives the first digit, and with the digits so far in
; front of them the next one. The rest moves up by one place each time.
.proc fr_sqrt
.clobber A1, A5, B0, B1, B9, BC, BE, $00, $01, $02, $03, $04, $05, $06, $07
    ADD [$06]
    XORI 0
    BNW1 .some
    RET
.some:
    ADD [$02]
    ANDI 128
    BNW1 .bad
    ; Halve the exponent. What is left of it is 0 or 1.
    CALL fr_size
    ADDI 225
    ST BE
.half:
    ADD B1
    ADDI 254
    BW2 .more
    CALL fr_swap
    CALL fr_ready
    ADDI 5
    ST B9
    ADD B1
    XORI 0
    BW1 .even
    ADDI 8
.even:
    CALL fr_times
    ADDI 8
    ST A1
    CALL fr_clear
    ADDI $0F
    ST A5
.low:
    ADD A5
    SUBK 1
    ST A1
    ADDI $50
    ST [A1]
.first:
    CALL fr_fits
    XORI 0
    BW1 .high
    ADD [A5]
    ADDK 1
    ST [A5]
    JMP .first
.high:
    ADD A5
    SUBK.ST 1
    ADD A5
    XORI $0A
    BW1 .done
    ADDI 5
    ST [A5]
.second:
    CALL fr_fits
    XORI 0
    BW1 .next
    ADD [A5]
    ADDI 16
    ST [A5]
    JMP .second
.next:
    ST.L [A5]
    JMP .low
.done:
    ST A1
    CALL fr_clear
    ADDI 8
    BCDADD
    ADD BE
    ST B1
    ST B0
    CALL fr_finish
    RET
.more:
    ADD B1
    SUBK.ST 2
    ADD BE
    ADDK.ST 1
    JMP .half
.bad:
    ADDK 3
    ST BC
    RET
.endproc

; Take the digits at $08 off the rest and return 1, or move it up and return 0.
.proc fr_fits
.clobber A1, A2, $00, $01, $02, $03, $04, $05, $06, $07
    ADDI 8
    BCDSUB
    BW2 .yes
    ADDI 8
    BCDADD
    ST A1
    ST A2
    CALL fr_shift
    RET
.yes:
    ADDK 1
    RET
.endproc

.proc fr_atan
.clobber A6, A7, BD, BE, $02
    ADD [$06]
    XORI 0
    BNW1 .some
    RET
.some:
    ADD [$02]
    ANDI 128
    ST BE
    ADD [$02]
    SUB BE
    ST [$02]
    ; Use the number up to 0.4, -1 / x from 3 and otherwise (x - 1) / (x + 1).
    CALL fr_size
    ADD B1
    ADDI 191
    BW2 .high
    ADD B1
    XORI 64
    BW1 .ones
    ADD B1
    XORI 63
    BNW1 .low
    ADD [$06]
    ADDI $C0
    BW2 .middle
.low:
    ADDI 94 ; start of angle + 12
    ST BD
    JMP .run
.ones:
    ADD [$06]
    ADDI $D0
    BW2 .high
.middle:
    ADDK 1
    ST A7
    ADDI 0 ; start of turn
    ST A6
    CALL fr_run
    ADDI 88 ; start of angle + 6
    ST BD
    JMP .run
.high:
    ADDK 1
    ST A7
    ADDI 17 ; start of reciprocal
    ST A6
    CALL fr_run
    ADDI 82 ; start of angle
    ST BD
.run:
    ADDK 1
    ST A7
    ADDI 26 ; start of square
    ST A6
    CALL fr_run
    CALL fr_negate
    ADDI 29 ; start of inverse
    ST A6
    CALL fr_run
    ADD BD
    ST A6
    CALL fr_run
    ADD BE
    XORI 0
    BW1 .done
    CALL fr_negate
.done:
    RET
.endproc
