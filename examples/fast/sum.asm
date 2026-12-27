; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; B0 holds n. Add n through zero, leaving the sum in B1.
    ST B1
again:
    ADD B0
    ADD B1
    ST B1
    ADD B0
    SUBK.ST 1
    BW2 again
done:
    JMP done
