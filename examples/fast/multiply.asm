; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Unrolled shift and add. Test multiplier bits from high to low.
    ST B2
    ADD B1
    ANDI 128
    BW1 bit7
    ADD B0
    ADD B2
    ST B2
bit7:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 64
    BW1 bit6
    ADD B0
    ADD B2
    ST B2
bit6:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 32
    BW1 bit5
    ADD B0
    ADD B2
    ST B2
bit5:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 16
    BW1 bit4
    ADD B0
    ADD B2
    ST B2
bit4:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 8
    BW1 bit3
    ADD B0
    ADD B2
    ST B2
bit3:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 4
    BW1 bit2
    ADD B0
    ADD B2
    ST B2
bit2:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 2
    BW1 bit1
    ADD B0
    ADD B2
    ST B2
bit1:
    ADD B2
    ADD B2
    ST B2
    ADD B1
    ANDI 1
    BW1 bit0
    ADD B0
    ADD B2
    ST B2
bit0:
done:
    JMP done
