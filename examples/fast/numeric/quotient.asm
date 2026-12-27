; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Q4.12 benchmark. Nonnegative B1:B0 divided by positive B3:B2.
; Feed 16 dividend bits and twelve zeroes into B5:B4. The running
; remainder is smaller than the divisor, so its double fits 16 bits.
quotient:
    ST B4
    ST B5
    ST B6
    ST B7
    ADDI 28
    ST B8
again:
    ADD B7
    ADD B7
    ST B7
    ADD B6
    ADD B6
    ST B6
    BW2 carry7
rem:
    ADD B5
    ADD B5
    ST B5
    ADD B4
    ADD B4
    ST B4
    BW2 carry5
input:
    ADD B1
    ADD B1
    ST B1
    BW2 carry4
low:
    ADD B0
    ADD B0
    ST B0
    BW2 carry1
trial:
    ADD B4
    SUB B2
    ST B9
    BW2 high
    ADD B5
    SUB B3
    ST BA
    BW2 borrow
    JMP next
borrow:
    ADD BA
    SUBK.ST 1
    BW2 accept
    JMP next
high:
    ADD B5
    SUB B3
    ST BA
    BW2 accept
next:
    ADD B8
    SUBK.ST 1
    ADD B8
    XORI 0
    BNW1 again
    RET
accept:
    ADD BA
    ST B5
    ADD B9
    ST B4
    ADD B6
    ADDK.ST 1
    JMP next
carry7:
    ADD B7
    ADDK.ST 1
    JMP rem
carry5:
    ADD B5
    ADDK.ST 1
    JMP input
carry4:
    ADD B4
    ADDK.ST 1
    JMP low
carry1:
    ADD B1
    ADDK.ST 1
    JMP trial
