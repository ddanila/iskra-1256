; Registers and carry
.reg saved, B0
; Adding 1 to FF sets both carries. B0 holds FF, ACC holds 00.
.org 0
    ADDI     $FF
    ST       saved
    ADD      saved
    ADDK     1
done:
    JMP      done
