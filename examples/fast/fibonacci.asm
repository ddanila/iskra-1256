; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Alternate destinations to avoid moving the pair.
    ST B1
    ADDK 1
    ST B2
again:
    ADD B0
    SUBK.ST 1
    BW2 odd
    JMP done
odd:
    ADD B1
    ADD B2
    ST B1
    ADD B0
    SUBK.ST 1
    BW2 even
    ADD B2
    ST B1
    JMP done
even:
    ADD B1
    ADD B2
    ST B2
    JMP again
done:
    JMP done
