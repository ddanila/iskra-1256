; Send one character in ACC to the selected CRT.
.equ WRITE, 9
put:
    XCHG
    ADDI     WRITE
    IO
    ANDI     0
    RET
