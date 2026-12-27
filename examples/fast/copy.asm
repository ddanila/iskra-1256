; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
    SUBK 1
    ST A0
again:
    ADDK 1
    PAGE
    ADD [A0]
    ST B0
    ADDK 2
    PAGE
    ADD B0
    ST [A0]
    ADD A0
    SUBK.ST 1
    BW2 again
done:
    JMP done
