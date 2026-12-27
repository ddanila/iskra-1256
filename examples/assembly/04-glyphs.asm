; БОСГИ character chart
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.reg character, B0
; Write all 96 screen codes from 20 to 7F, including the blank.
    ADDI     5
    XCHG
    IO
    ANDI     0
    ADDI     $20
    ST       character
loop:
    ADD      character
    XCHG
    ADDI     9
    IO
    ANDI     0
    ADD      character
    ADDK.ST  1
    ADD      character
    XORI     $80
    BNW1     loop
done:
    JMP      done
