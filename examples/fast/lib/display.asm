; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.proc put
.param code, byte, B0
    ADDI 5
    XCHG
    ANDI 0
    IO
    ANDI 0
    ADD B0
    XCHG
    ANDI 0
    ADDI 9
    IO
    ANDI 0
    RET
.endproc

.proc clear
.clobber B0
    ADDK 3
    ST B0
    CALL put
    RET
.endproc

; Home, advance by rows and then by columns.
.proc cursor
.param x, byte, B1
.param y, byte, B2
.clobber B0
    ADDK 1
    ST B0
    CALL put
.rows:
    ADD B2
    SUBK.ST 1
    BW2 .down
.cols:
    ADD B1
    SUBK.ST 1
    BW2 .right
    RET
.down:
    ADDI 10
    ST B0
    CALL put
    JMP .rows
.right:
    ADDI 9
    ST B0
    CALL put
    JMP .cols
.endproc
