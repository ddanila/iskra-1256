; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Q4.12 benchmark, nonnegative inputs B1:B0 and B3:B2.
; Keep a 32-bit product in B7:B4. Four final shifts align the
; high word with the binary point. B7:B6 is the return value.
product:
    ST B4
    ST B5
    ST B6
    ST B7
    ADDI 20
    ST B8
more:
    ADD B7
    ADD B7
    ST B7
    ADD B6
    ADD B6
    ST B6
    BW2 carry7
six:
    ADD B5
    ADD B5
    ST B5
    BW2 carry6
five:
    ADD B4
    ADD B4
    ST B4
    BW2 carry5
factor:
    ADD B3
    ADD B3
    ST B3
    BW2 plus
low:
    ADD B2
    ADD B2
    ST B2
    BW2 carry3
next:
    ADD B8
    SUBK.ST 1
    ADD B8
    XORI 0
    BNW1 more
    RET
carry7:
    ADD B7
    ADDK.ST 1
    JMP six
carry6:
    ADD B6
    ADDK.ST 1
    JMP five
carry5:
    ADD B5
    ADDK.ST 1
    JMP factor
carry3:
    ADD B3
    ADDK.ST 1
    JMP next
plus:
    ADD B5
    ADD B1
    ST B5
    BW2 high
addlow:
    ADD B4
    ADD B0
    ST B4
    BW2 mid
    JMP low
mid:
    ADD B5
    ADDK.ST 1
    BW2 upper
    JMP low
upper:
    ADD B6
    ADDK.ST 1
    BW2 top
    JMP low
top:
    ADD B7
    ADDK.ST 1
    JMP low
high:
    ADD B6
    ADDK.ST 1
    BW2 overflow
    JMP addlow
overflow:
    ADD B7
    ADDK.ST 1
    JMP addlow
