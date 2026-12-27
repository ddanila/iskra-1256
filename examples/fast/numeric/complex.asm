; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; One complex iteration. Keep x,y in BC:BB,BE:BD and c in A1:A0,A3:A2.
; Store imaginary result in A5:A4 and return real in B7:B6.
    ADD BB
    ST B0
    ADD BC
    ST B1
    ADD BD
    ST B2
    ADD BE
    ST B3
    CALL product
    ADD B6
    ADD B6
    ST A4
    BW2 imagcarry
    ADD B7
    ADD B7
    ST A5
    JMP imagoffset
imagcarry:
    ADD B7
    ADD B7
    ADDK 1
    ST A5
imagoffset:
    ADD A4
    ADD A2
    ST A4
    BW2 imaghi
    ADD A5
    ADD A3
    ST A5
    JMP square
imaghi:
    ADD A5
    ADD A3
    ADDK 1
    ST A5
square:
    ADD BD
    ST B0
    ADD BE
    ST B1
    ADD BD
    ST B2
    ADD BE
    ST B3
    CALL product
    ADD B6
    ST BD
    ADD B7
    ST BE
    ADD BB
    ST B0
    ADD BC
    ST B1
    ADD BB
    ST B2
    ADD BC
    ST B3
    CALL product
    ADD B6
    SUB BD
    ST B6
    BW2 realhi
    ADD B7
    SUB BE
    SUBK 1
    ST B7
    JMP realoffset
realhi:
    ADD B7
    SUB BE
    ST B7
realoffset:
    ADD B6
    ADD A0
    ST B6
    BW2 offsetcarry
    ADD B7
    ADD A1
    ST B7
    JMP done
offsetcarry:
    ADD B7
    ADD A1
    ADDK 1
    ST B7
