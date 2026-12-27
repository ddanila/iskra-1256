; Send one character in ACC to the selected CRT.
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.equ WRITE, 9
put:
    XCHG
    ADDI     WRITE
    IO
    ANDI     0
    RET
