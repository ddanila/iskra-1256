; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Input B0 <= 127. Composite flags initially clear in page 1.
    ST B1
    ADDK 1
    PAGE
    ADDK 2
    ST A0
outer:
    ADD B0
    SUB A0
    BW2 test
    JMP done
test:
    ADD [A0]
    XORI 0
    BNW1 next
    ADD B1
    ADDK.ST 1
    ADD A0
    ADD A0
    ST A1
inner:
    ADD B0
    SUB A1
    BW2 mark
next:
    ADD A0
    ADDK.ST 1
    JMP outer
mark:
    ADDK 1
    ST [A1]
    ADD A1
    ADD A0
    ST A1
    JMP inner
done:
    JMP done
