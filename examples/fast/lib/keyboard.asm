; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.proc arm
    ADDK 1
    XCHG
    ANDI 0
    IO
    ANDI 0
    ADDK 2
    IO
    ANDI 0
    ADDI 13
    IO
    ANDI 0
    RET
.endproc

.proc requested
.result bool, B0
    POLL
    BW2 .yes
    ST B0
    RET
.yes:
    ADDK 1
    ST B0
    RET
.endproc

.proc read_key
.result byte, B0
    CALL arm
.wait:
    ADDK 4
    IO
    XORI 2
    BNW1 .wait
    XCHG
    ST B0
    RET
.endproc
