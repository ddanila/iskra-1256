; Registers and carry
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.reg saved, B0
; Adding 1 to FF sets both carries. B0 holds FF, ACC holds 00.
.org 0
    ADDI     $FF
    ST       saved
    ADD      saved
    ADDK     1
done:
    JMP      done
