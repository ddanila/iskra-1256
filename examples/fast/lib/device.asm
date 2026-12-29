; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Any device, for DEVICE and OUTPUT of common programs.

; The result is 0 if the device does not answer.
.proc choose
.param number, byte, B0
.result byte, B0
    ADD B0
    XCHG
    ANDI 0
    IO
    BNW1 .none
    ADDK 1
.none:
    ST B0
    RET
.endproc

; Send a command and a byte. The status comes back in the high half of the result
; and what the device sent in the low one.
.proc exchange
.param command, byte, B0
.param value, byte, B1
.result word, B0, B1
    ADD B1
    XCHG
    ANDI 0
    ADD B0
    IO
    ST B1
    XCHG
    ST B0
    RET
.endproc
