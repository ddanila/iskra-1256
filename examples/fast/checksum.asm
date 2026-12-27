; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
    ST B0
    ADDK 1
    PAGE
    SUBK 1
    ST A0
again:
    ADD B0
    ADD [A0]
    ST B0
    ADD A0
    SUBK.ST 1
    BW2 again
done:
    JMP done
