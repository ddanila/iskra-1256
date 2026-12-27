; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; 32 x 16 pixel centres. A4:A3 output, A1:A0 real, A2:00 imaginary.
    ADDK 1
    ST A4
    ADDI $F1
    ST A2
row:
    ADDI $E0
    ST A1
    ADDI $C0
    ST A0
    ADDI 32
    ST A5
pixel:
    ADD A0
    ST BB
    ADD A1
    ST BC
    ST BD
    ADD A2
    ST BE
    ADDK 1
    ST BA
iterate:
    CALL radius
    ADD BF
    XORI 0
    BNW1 emitcount
    ADD BA
    XORI 32
    BW1 inside
    CALL update
    ADD BA
    ADDK.ST 1
    JMP iterate
inside:
    ST BA
emitcount:
    ADD A4
    PAGE
    ADD BA
    ST [A3]
    ADD A3
    ADDK.ST 1
    BW2 pageup
advance:
    ADD A0
    ADDI 128
    ST A0
    BW2 crcarry
    ADD A1
    ADDK.ST 1
    JMP nextpixel
crcarry:
    ADD A1
    ADDK.ST 2
nextpixel:
    ADD A5
    SUBK.ST 1
    ADD A5
    XORI 0
    BNW1 pixel
    ADD A2
    ADDK.ST 2
    ADD A2
    XORI 17
    BNW1 row
done: JMP done
pageup:
    ADD A4
    ADDK.ST 1
    JMP advance

; Convert x and y to magnitudes. B9 holds the sign bit of xy.
.org 256
radius:
    ADDK 1
    ST BF
    ADD BC
    ANDI 128
    ST B9
    ADD BE
    ANDI 128
    ADD B9
    ST B9
    ADD BC
    ANDI 128
    BW1 ypos
    SUB BB
    ST BB
    BW2 xhigh
    SUB BC
    SUBK 1
    ST BC
    JMP ypos
xhigh:
    SUB BC
    ST BC
ypos:
    ADD BE
    ANDI 128
    BW1 check
    SUB BD
    ST BD
    BW2 yhigh
    SUB BE
    SUBK 1
    ST BE
    JMP check
yhigh:
    SUB BE
    ST BE
check:
    ADD BC
    ADDI 223
    BW2 outside
    ADD BE
    ADDI 223
    BW2 outside
    ADD BB
    ST B0
    ADD BC
    ST B1
    ADD BB
    ST B2
    ADD BC
    ST B3
    CALL product
    ADD B4
    ST [$30]
    ADD B5
    ST [$31]
    ADD B6
    ST [$32]
    ADD B7
    ST [$33]
    CALL align
    ADD B6
    ST [$34]
    ADD B7
    ST [$35]
    ADD BD
    ST B0
    ADD BE
    ST B1
    ADD BD
    ST B2
    ADD BE
    ST B3
    CALL product
    ; Compare the exact sum against 04000000.
    ADD B4
    ADD [$30]
    ST A6
    BW2 c5
    ADD B5
    ADD [$31]
    ST A7
    BW2 c6
sixth:
    ADD B6
    ADD [$32]
    ST B0
    BW2 c7
seventh:
    ADD B7
    ADD [$33]
    ST B1
    JMP compare
c5:
    ADD B5
    ADD [$31]
    ST A7
    BW2 inc5
    ADD A7
    ADDK.ST 1
    BW2 c6
    JMP sixth
inc5:
    ADD A7
    ADDK.ST 1
c6:
    ADD B6
    ADD [$32]
    ST B0
    BW2 inc6
    ADD B0
    ADDK.ST 1
    BW2 c7
    JMP seventh
inc6:
    ADD B0
    ADDK.ST 1
c7:
    ADD B7
    ADD [$33]
    ADDK 1
    ST B1
compare:
    ADD B1
    SUBK 4
    BW2 boundary
bounded:
    ST BF
outside:
    RET
boundary:
    ADD B1
    XORI 4
    BNW1 outside
    ADD A6
    XORI 0
    BNW1 outside
    ADD A7
    XORI 0
    BNW1 outside
    ADD B0
    XORI 0
    BW1 bounded
    RET

.org 512
; Return bits 12..27 of the product in B7:B6.
align:
    ADD B6
    ST A6
    ADD B7
    ST A7
    ADD.H A6
    ST B7
    ADD A7
    ST.H A7
    ADD.L A7
    ST.H A6
    ADD A6
    ANDI 240
    ADD B7
    ST B7
    ADD B6
    ST A6
    ADD B5
    ST A7
    ADD.H A7
    ST A7
    ADD A6
    ST.H A7
    ADD A7
    ST B6
    RET
update:
    CALL align
    ADD [$34]
    SUB B6
    ST A6
    BW2 noborrow
    ADD [$35]
    SUB B7
    SUBK 1
    ST A7
    JMP addcr
noborrow:
    ADD [$35]
    SUB B7
    ST A7
addcr:
    ADD A6
    ADD A0
    ST [$34]
    BW2 carry
    ADD A7
    ADD A1
    ST [$35]
    JMP xy
carry:
    ADD A7
    ADD A1
    ADDK 1
    ST [$35]
xy:
    ADD BB
    ST B0
    ADD BC
    ST B1
    ADD BD
    ST B2
    ADD BE
    ST B3
    CALL product
    CALL align
    ADD B9
    XORI 0
    BW1 twice
    SUB B6
    ST B6
    BW2 neg
    SUB B7
    SUBK 1
    ST B7
    JMP twice
neg:
    SUB B7
    ST B7
twice:
    ADD B6
    ADD B6
    ST BD
    BW2 highbit
    ADD B7
    ADD B7
    ADD A2
    ST BE
    JMP real
highbit:
    ADD B7
    ADD B7
    ADDK 1
    ADD A2
    ST BE
real:
    ADD [$34]
    ST BB
    ADD [$35]
    ST BC
    RET
.org 768
