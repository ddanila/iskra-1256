; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; B0 candidate, B1 count, B2 divisor, B3 remainder.
    ST B1
candidate:
    ADD B0
    SUBK 2
    BW2 trial
    JMP done
trial:
    ADD B0
    SUBK 1
    ST B2
divide:
    ADD B2
    XORI 1
    BW1 prime
    ADD B0
    ST B3
subtract:
    ADD B3
    SUB B2
    ST B4
    BW2 keep
    ADD B3
    XORI 0
    BW1 next
    ADD B2
    SUBK.ST 1
    JMP divide
keep:
    ADD B4
    ST B3
    JMP subtract
prime:
    ADD B1
    ADDK.ST 1
next:
    ADD B0
    SUBK.ST 1
    JMP candidate
done:
    JMP done
