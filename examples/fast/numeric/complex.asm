; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; One complex iteration with FIXED numbers, lowest byte first: x at $30, y at $34 and c at
; $38 and $3C. Store the imaginary result at $40 and return the real one in B0 to B3.
.org 0
    ADD [$30]
    ST B0
    ADD [$31]
    ST B1
    ADD [$32]
    ST B2
    ADD [$33]
    ST B3
    ADD [$34]
    ST B4
    ADD [$35]
    ST B5
    ADD [$36]
    ST B6
    ADD [$37]
    ST B7
    CALL fixed_times
    CALL twice
    CALL imaginary
    ADD [$30]
    ST B0
    ADD [$30]
    ST B4
    ADD [$31]
    ST B1
    ADD [$31]
    ST B5
    ADD [$32]
    ST B2
    ADD [$32]
    ST B6
    ADD [$33]
    ST B3
    ADD [$33]
    ST B7
    CALL fixed_times
    ADD B0
    ST [$44]
    ADD B1
    ST [$45]
    ADD B2
    ST [$46]
    ADD B3
    ST [$47]
    ADD [$34]
    ST B0
    ADD [$34]
    ST B4
    ADD [$35]
    ST B1
    ADD [$35]
    ST B5
    ADD [$36]
    ST B2
    ADD [$36]
    ST B6
    ADD [$37]
    ST B3
    ADD [$37]
    ST B7
    CALL fixed_times
    CALL difference
    CALL real
done:
    JMP done

; Double the product.
.proc twice
.clobber B0, B1, B2, B3
    ADD B3
    ADD B3
    ST B3
    ADD B2
    ADD B2
    ST B2
    BW2 .up23
    JMP .done2
.up23:
    ADD B3
    ADDK 1
    ST B3
.done2:
    ADD B1
    ADD B1
    ST B1
    BW2 .up12
    JMP .done1
.up12:
    ADD B2
    ADDK 1
    ST B2
    BW2 .up13
    JMP .done1
.up13:
    ADD B3
    ADDK 1
    ST B3
.done1:
    ADD B0
    ADD B0
    ST B0
    BW2 .up01
    JMP .done0
.up01:
    ADD B1
    ADDK 1
    ST B1
    BW2 .up02
    JMP .done0
.up02:
    ADD B2
    ADDK 1
    ST B2
    BW2 .up03
    JMP .done0
.up03:
    ADD B3
    ADDK 1
    ST B3
.done0:
    RET
.endproc

; Add the imaginary part of c.
.proc imaginary
.clobber $40, $41, $42, $43, B0, B1, B2, B3, $3C, $3D, $3E, $3F
    ADD B3
    ADD [$3F]
    ST [$43]
    ADD B2
    ADD [$3E]
    ST [$42]
    BW2 .up23
    JMP .done2
.up23:
    ADD [$43]
    ADDK 1
    ST [$43]
.done2:
    ADD B1
    ADD [$3D]
    ST [$41]
    BW2 .up12
    JMP .done1
.up12:
    ADD [$42]
    ADDK 1
    ST [$42]
    BW2 .up13
    JMP .done1
.up13:
    ADD [$43]
    ADDK 1
    ST [$43]
.done1:
    ADD B0
    ADD [$3C]
    ST [$40]
    BW2 .up01
    JMP .done0
.up01:
    ADD [$41]
    ADDK 1
    ST [$41]
    BW2 .up02
    JMP .done0
.up02:
    ADD [$42]
    ADDK 1
    ST [$42]
    BW2 .up03
    JMP .done0
.up03:
    ADD [$43]
    ADDK 1
    ST [$43]
.done0:
    RET
.endproc

; Take the product away from the last one.
.proc difference
.clobber B0, B1, B2, B3, $44, $45, $46, $47
    ADD [$47]
    SUB B3
    ST B3
    ADD [$46]
    SUB B2
    ST B2
    BW2 .done2
    ADD B3
    SUBK 1
    ST B3
.done2:
    ADD [$45]
    SUB B1
    ST B1
    BW2 .done1
    ADD B2
    SUBK 1
    ST B2
    BW2 .done1
    ADD B3
    SUBK 1
    ST B3
.done1:
    ADD [$44]
    SUB B0
    ST B0
    BW2 .done0
    ADD B1
    SUBK 1
    ST B1
    BW2 .done0
    ADD B2
    SUBK 1
    ST B2
    BW2 .done0
    ADD B3
    SUBK 1
    ST B3
.done0:
    RET
.endproc

; Add the real part of c.
.proc real
.clobber B0, B1, B2, B3, $38, $39, $3A, $3B
    ADD B3
    ADD [$3B]
    ST B3
    ADD B2
    ADD [$3A]
    ST B2
    BW2 .up23
    JMP .done2
.up23:
    ADD B3
    ADDK 1
    ST B3
.done2:
    ADD B1
    ADD [$39]
    ST B1
    BW2 .up12
    JMP .done1
.up12:
    ADD B2
    ADDK 1
    ST B2
    BW2 .up13
    JMP .done1
.up13:
    ADD B3
    ADDK 1
    ST B3
.done1:
    ADD B0
    ADD [$38]
    ST B0
    BW2 .up01
    JMP .done0
.up01:
    ADD B1
    ADDK 1
    ST B1
    BW2 .up02
    JMP .done0
.up02:
    ADD B2
    ADDK 1
    ST B2
    BW2 .up03
    JMP .done0
.up03:
    ADD B3
    ADDK 1
    ST B3
.done0:
    RET
.endproc
