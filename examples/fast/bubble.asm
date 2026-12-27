; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
    ADDK 1
    PAGE
outer:
    ADD B0
    SUBK 2
    BW2 begin
    JMP done
begin:
    ST A0
    ADDK 1
    ST A1
inner:
    ADD [A0]
    ST B1
    ADD [A1]
    SUB B1
    BW2 next
    ADD [A1]
    ST [A0]
    ADD B1
    ST [A1]
next:
    ADD A1
    ST A0
    ADD A1
    ADDK.ST 1
    ADD A1
    SUB B0
    BW2 shrink
    JMP inner
shrink:
    ADD B0
    SUBK.ST 1
    JMP outer
done:
    JMP done
