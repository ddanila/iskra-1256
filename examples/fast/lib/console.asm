; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; What a common program needs beside display.asm and keyboard.asm.

; Return from the display to the keyboard, which stays armed.
.proc listen
    ADDK 1
    XCHG
    ANDI 0
    IO
    ANDI 0
    RET
.endproc

; About a millisecond, less the loop around the call.
.proc spin
.clobber B0
    ADDI 81
    ST B0
.loop:
    ADD B0
    SUBK.ST 1
    ADD B0
    XORI 0
    BNW1 .loop
    RET
.endproc

; The high word of a product of two words.
.proc high
.param a, word, B0, B1
.param b, word, B2, B3
.result word, B6, B7
.clobber B4, B5, B8
    ST B4
    ST B5
    ST B6
    ST B7
    ADDI 16
    ST B8
.more:
    ADD B7
    ADD B7
    ST B7
    ADD B6
    ADD B6
    ST B6
    BW2 .carry7
.six:
    ADD B5
    ADD B5
    ST B5
    BW2 .carry6
.five:
    ADD B4
    ADD B4
    ST B4
    BW2 .carry5
.factor:
    ADD B3
    ADD B3
    ST B3
    BW2 .plus
.low:
    ADD B2
    ADD B2
    ST B2
    BW2 .carry3
.next:
    ADD B8
    SUBK.ST 1
    ADD B8
    XORI 0
    BNW1 .more
    RET
.carry7:
    ADD B7
    ADDK.ST 1
    JMP .six
.carry6:
    ADD B6
    ADDK.ST 1
    JMP .five
.carry5:
    ADD B5
    ADDK.ST 1
    JMP .factor
.carry3:
    ADD B3
    ADDK.ST 1
    JMP .next
.plus:
    ADD B4
    ADD B0
    ST B4
    BW2 .first
.second:
    ADD B5
    ADD B1
    ST B5
    BW2 .third
    JMP .low
.first:
    ADD B5
    ADDK.ST 1
    BW2 .fourth
    JMP .second
.third:
    ADD B6
    ADDK.ST 1
    BW2 .fifth
    JMP .low
.fourth:
    ADD B6
    ADDK.ST 1
    BW2 .sixth
    JMP .second
.fifth:
    ADD B7
    ADDK.ST 1
    JMP .low
.sixth:
    ADD B7
    ADDK.ST 1
    JMP .second
.endproc
