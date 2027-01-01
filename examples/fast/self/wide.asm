; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Where the values of LONG and DECIMAL wait in a program that the Iskra compiled. They stand
; on page 1, the lowest byte first, and [$70] tells where the next one goes. Sixteen digits
; at $00 and at $08 are what BCDADD and BCDSUB take. PAGE is 0 after each routine.

.proc w_begin
    PAGE
    ST [$70]
    RET
.endproc

; The program stops here if there is no more room.
.proc w_push
.param value, word, B0, B1
    ADD [$70]
    ST A1
    ADDK 1
    PAGE
    ADD B0
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD B1
    ST [A1]
    PAGE
    ADD A1
    ADDK.ST 1
    ADD A1
    ST [$70]
.full:
    ADD A1
    XORI 0
    BW1 .full
    RET
.endproc

.proc w_pop
.result word, ACC, B0
    ADD [$70]
    ADDI 255
    ST A1
    ADDK 1
    PAGE
    ADD [A1]
    ST B0
    ADD A1
    ADDI 255
    ST A1
    ADD A1
    ST [$70]
    ADD [A1]
    ST A6
    PAGE
    ADD A6
    RET
.endproc

; Eight bytes go to page zero. This is the place of the last one.
.proc w_take
.param to, byte, A2
.loop:
    ADD [$70]
    ADDI 255
    ST A1
    ADD A1
    ST [$70]
    ADDK 1
    PAGE
    ADD [A1]
    ST B0
    PAGE
    ADD B0
    ST [A2]
    ADD A2
    ANDI 7
    BW1 .done
    ADD A2
    ADDI 255
    ST A2
    JMP .loop
.done:
    RET
.endproc

; Eight bytes from page zero wait. This is the place of the first one.
.proc w_give
.param from, byte, A2
.loop:
    ADD [$70]
    ST A1
    ADD [A2]
    ST B0
    ADDK 1
    PAGE
    ADD B0
    ST [A1]
    PAGE
    ADD A1
    ADDI 1
    ST [$70]
    ADD A2
    ADDK.ST 1
    ADD A2
    ANDI 7
    BNW1 .loop
.full:
    ADD [$70]
    XORI 0
    BW1 .full
    RET
.endproc

; An element of an array waits. Its bytes stand so many places from each other.
.proc w_load
.param at, byte, B0
.param step, byte, B1
.param count, byte, B2
.param data, page, B3
    ADD [$70]
    ST A1
.loop:
    ADD B0
    ST A6
    ADD B3
    PAGE
    ADD [A6]
    ST B4
    ADDK 1
    PAGE
    ADD B4
    ST [A1]
    ADD A1
    ADDK.ST 1
.full:
    ADD A1
    XORI 0
    BW1 .full
    ADD B0
    ADD B1
    ST B0
    ADD B2
    ADDI 255
    ST B2
    ADD B2
    XORI 0
    BNW1 .loop
    PAGE
    ADD A1
    ST [$70]
    RET
.endproc

; The last value that waits goes to an element.
.proc w_store
.param at, byte, B0
.param step, byte, B1
.param count, byte, B2
.param data, page, B3
    ADD [$70]
    SUB B2
    ST A1
    ADD A1
    ST [$70]
.loop:
    ADDK 1
    PAGE
    ADD [A1]
    ST B4
    ADD B0
    ST A6
    ADD B3
    PAGE
    ADD B4
    ST [A6]
    ADD A1
    ADDK.ST 1
    ADD B0
    ADD B1
    ST B0
    ADD B2
    ADDI 255
    ST B2
    ADD B2
    XORI 0
    BNW1 .loop
    PAGE
    RET
.endproc

; Add $08 to $00 or take it away. The result is 1 if a sum has more than sixteen digits or a
; difference is not below 0.
.proc d_sum
.param minus, byte, B0
.result byte, ACC
    PAGE
    ADD B0
    XORI 0
    BNW1 .minus
    ADDI 8
    BCDADD
    BW2 .one
    RET
.minus:
    ADDI 8
    BCDSUB
    BW2 .one
    RET
.one:
    ADDK 1
    RET
.endproc

; Products, quotients and remainders. The routines of long.asm have their operands in B0 to B7
; and the result in B0 to B3.
.proc l_times
    CALL w_operands
    CALL long_times
    CALL w_result
    RET
.endproc

.proc f_times
    CALL w_operands
    CALL fixed_times
    CALL w_result
    RET
.endproc

.proc l_ratio
    CALL w_operands
    CALL long_ratio
    CALL w_result
    RET
.endproc

.proc l_rest
    CALL w_operands
    CALL long_rest
    CALL w_result
    RET
.endproc

.proc f_ratio
    CALL w_operands
    CALL fixed_ratio
    CALL w_result
    RET
.endproc

.proc w_operands
    ADD [$70]
    ST A1
    ADDK 1
    PAGE
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B7
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B6
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B5
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B4
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B3
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B2
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B1
    ADD A1
    ADDI 255
    ST A1
    ADD [A1]
    ST B0
    ADD A1
    ST [$70]
    PAGE
    RET
.endproc

; They have left room for it.
.proc w_result
    ADD [$70]
    ST A1
    ADDK 1
    PAGE
    ADD B0
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD B1
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD B2
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD B3
    ST [A1]
    ADD A1
    ADDK.ST 1
    ADD A1
    ST [$70]
    PAGE
    RET
.endproc
