; Registers and carry
; Adding 1 to FF sets both carries. B0 holds FF, ACC holds 00.
.org 0
    ADDI $FF
    ST B0
    ADD B0
    ADDK 1
done: JMP done
