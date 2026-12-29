; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Byte address is 256 * (page & 31) + offset in the card SRAM.
.proc slot_seek
.param page, byte, A0
.param offset, byte, A1
    ADDI $F1
    P7TOKEN
    ADDI $F2
    P7TOKEN
    ADD.L A1
    ORI $A0
    P7TOKEN
    ADD.H A1
    ORI $B0
    P7TOKEN
    ADD A0
    ANDI 31
    ORI $C0
    P7TOKEN
    RET
.endproc

.proc slot_patch
.param page, byte, A0
.param offset, byte, A1
.param value, byte, A2
    CALL slot_seek
    ADD.L A2
    ORI $80
    P7TOKEN
    ADD.H A2
    ORI $90
    P7TOKEN
    ADDI $F3
    P7TOKEN
    RET
.endproc

.proc slot_read
.param page, byte, A0
.param offset, byte, A1
.result byte, B0
    CALL slot_seek
    ADDI $F4
    P7TOKEN
    ST B0
    ADDI $F3
    P7TOKEN
    RET
.endproc
