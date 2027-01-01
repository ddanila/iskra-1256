; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Products and quotients of LONG and FIXED numbers. A FIXED has 16 bits before the point and
; 16 behind it. Both compilers use these routines. Results lose what stands behind their last
; bit, so they are never further from 0 than the exact ones.

; The lower half of a product is the same with and without a sign. A number below 0 has many
; bits that are 1, and each of them costs an addition, so B changes its sign, and A with it.
.proc long_times
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.result long, B0, B1, B2, B3
    ADD B7
    ANDI 128
    BW1 .ready
    CALL wide_negate
    CALL wide_below
.ready:
    CALL wide_product
    ADD B8
    ST B0
    ADD B9
    ST B1
    ADD BA
    ST B2
    ADD BB
    ST B3
    RET
.endproc

; The result leaves out the last 16 bits of the product.
; The amount of the product without its last 16 bits gets the sign.
.proc fixed_times
.param a, fixed, B0, B1, B2, B3
.param b, fixed, B4, B5, B6, B7
.result fixed, B0, B1, B2, B3
.clobber BF
    ADD B3
    ANDI 128
    ST BF
    ADD B7
    ANDI 128
    ADD BF
    ST BF
    ADD B3
    ANDI 128
    BW1 .second
    CALL wide_negate
.second:
    ADD B7
    ANDI 128
    BW1 .ready
    CALL wide_below
.ready:
    CALL wide_product
    ADD BA
    ST B0
    ADD BB
    ST B1
    ADD BC
    ST B2
    ADD BD
    ST B3
    ADD BF
    ANDI 128
    BW1 .done
    CALL wide_negate
.done:
    RET
.endproc

; All bytes of B take part at once: for each bit the product at B8 doubles, and A goes to the
; place of every byte of B that has a 1 there. So eight rounds do for 48 bits.
.proc wide_product
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.clobber B8, B9, BA, BB, BC, BD, BE
    ST B8
    ST B9
    ST BA
    ST BB
    ST BC
    ST BD
    ADDI 8
    ST BE
.round:
    CALL wide_double
    ADD B4
    ADD B4
    ST B4
    BW2 .add0
.bit1:
    ADD B5
    ADD B5
    ST B5
    BW2 .add1
.bit2:
    ADD B6
    ADD B6
    ST B6
    BW2 .add2
.bit3:
    ADD B7
    ADD B7
    ST B7
    BW2 .add3
.next:
    ADD BE
    SUBK.ST 1
    ADD BE
    XORI 0
    BNW1 .round
    RET
.add0:
    CALL wide_add0
    JMP .bit1
.add1:
    CALL wide_add1
    JMP .bit2
.add2:
    CALL wide_add2
    JMP .bit3
.add3:
    CALL wide_add3
    JMP .next
.endproc

; Double the product. What leaves a byte goes to the next one, which is even by now.
.proc wide_double
.clobber B8, B9, BA, BB, BC, BD
    ADD BD
    ADD BD
    ST BD
    ADD BC
    ADD BC
    ST BC
    BW2 .carry4
.after4:
    ADD BB
    ADD BB
    ST BB
    BW2 .carry3
.after3:
    ADD BA
    ADD BA
    ST BA
    BW2 .carry2
.after2:
    ADD B9
    ADD B9
    ST B9
    BW2 .carry1
.after1:
    ADD B8
    ADD B8
    ST B8
    BW2 .carry0
.after0:
    RET
.carry0:
    ADD B9
    ADDK.ST 1
    RET
.carry1:
    ADD BA
    ADDK.ST 1
    JMP .after1
.carry2:
    ADD BB
    ADDK.ST 1
    JMP .after2
.carry3:
    ADD BC
    ADDK.ST 1
    JMP .after3
.carry4:
    ADD BD
    ADDK.ST 1
    JMP .after4
.endproc

; Add A to the product as it stands.
.proc wide_add0
.param a, long, B0, B1, B2, B3
.clobber B8, B9, BA, BB, BC, BD
    ADD B8
    ADD B0
    ST B8
    BW2 .carry1
.add1:
    ADD B9
    ADD B1
    ST B9
    BW2 .carry2
.add2:
    ADD BA
    ADD B2
    ST BA
    BW2 .carry3
.add3:
    ADD BB
    ADD B3
    ST BB
    BW2 .carry4
    RET
.carry1:
    ADD B9
    ADDK.ST 1
    BW2 .full1
    JMP .add1
.full1:
    ADD B1
    ST B9
.carry2:
    ADD BA
    ADDK.ST 1
    BW2 .full2
    JMP .add2
.full2:
    ADD B2
    ST BA
.carry3:
    ADD BB
    ADDK.ST 1
    BW2 .full3
    JMP .add3
.full3:
    ADD B3
    ST BB
.carry4:
    ADD BC
    ADDK.ST 1
    BW2 .carry5
    RET
.carry5:
    ADD BD
    ADDK.ST 1
    RET
.endproc

; Add A to the product one byte further up.
.proc wide_add1
.param a, long, B0, B1, B2, B3
.clobber B9, BA, BB, BC, BD
    ADD B9
    ADD B0
    ST B9
    BW2 .carry1
.add1:
    ADD BA
    ADD B1
    ST BA
    BW2 .carry2
.add2:
    ADD BB
    ADD B2
    ST BB
    BW2 .carry3
.add3:
    ADD BC
    ADD B3
    ST BC
    BW2 .carry4
    RET
.carry1:
    ADD BA
    ADDK.ST 1
    BW2 .full1
    JMP .add1
.full1:
    ADD B1
    ST BA
.carry2:
    ADD BB
    ADDK.ST 1
    BW2 .full2
    JMP .add2
.full2:
    ADD B2
    ST BB
.carry3:
    ADD BC
    ADDK.ST 1
    BW2 .full3
    JMP .add3
.full3:
    ADD B3
    ST BC
.carry4:
    ADD BD
    ADDK.ST 1
    RET
.endproc

; Add A to the product two bytes further up.
.proc wide_add2
.param a, long, B0, B1, B2, B3
.clobber BA, BB, BC, BD
    ADD BA
    ADD B0
    ST BA
    BW2 .carry1
.add1:
    ADD BB
    ADD B1
    ST BB
    BW2 .carry2
.add2:
    ADD BC
    ADD B2
    ST BC
    BW2 .carry3
.add3:
    ADD BD
    ADD B3
    ST BD
    RET
.carry1:
    ADD BB
    ADDK.ST 1
    BW2 .full1
    JMP .add1
.full1:
    ADD B1
    ST BB
.carry2:
    ADD BC
    ADDK.ST 1
    BW2 .full2
    JMP .add2
.full2:
    ADD B2
    ST BC
.carry3:
    ADD BD
    ADDK.ST 1
    JMP .add3
.endproc

; Add A to the product three bytes further up.
.proc wide_add3
.param a, long, B0, B1, B2, B3
.clobber BB, BC, BD
    ADD BB
    ADD B0
    ST BB
    BW2 .carry1
.add1:
    ADD BC
    ADD B1
    ST BC
    BW2 .carry2
.add2:
    ADD BD
    ADD B2
    ST BD
    RET
.carry1:
    ADD BC
    ADDK.ST 1
    BW2 .full1
    JMP .add1
.full1:
    ADD B1
    ST BC
.carry2:
    ADD BD
    ADDK.ST 1
    JMP .add2
.endproc

; The quotient comes from a division of whole numbers, 32 bits at a time.
.proc fixed_ratio
.param a, fixed, B0, B1, B2, B3
.param b, fixed, B4, B5, B6, B7
.result fixed, B0, B1, B2, B3
.clobber A0, A1, A2, A3, B8, B9, BA, BB
    CALL wide_signs
    ADD B0
    ST A2
    ADD B1
    ST A3
    ADD B2
    ST B8
    ADD B3
    ST B9
    ST BA
    ST BB
    CALL wide_fits
    XORI 0
    BW1 .ready
; The result is too large for a FIXED. What counts are its lower bits.
    ADD B2
    ST B0
    ADD B3
    ST B1
    ST B2
    ST B3
    ST B8
    ST B9
    ADDI 32
    ST A1
    CALL wide_rounds
.ready:
    ST B0
    ST B1
    ADD A2
    ST B2
    ADD A3
    ST B3
    ADDI 32
    ST A1
    CALL wide_rounds
    ADD A0
    ANDI 128
    BW1 .done
    CALL wide_negate
.done:
    RET
.endproc

.proc long_ratio
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.result long, B0, B1, B2, B3
.clobber A0
    CALL wide_signs
    CALL wide_division
    ADD A0
    ANDI 128
    BW1 .done
    CALL wide_negate
.done:
    RET
.endproc

; The remainder is the same as for a LONG.
.proc fixed_rest
.param a, fixed, B0, B1, B2, B3
.param b, fixed, B4, B5, B6, B7
.result fixed, B0, B1, B2, B3
    CALL long_rest
    RET
.endproc

; The remainder has the sign of A.
.proc long_rest
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.result long, B0, B1, B2, B3
.clobber A2, B8, B9, BA, BB
    CALL wide_signs
    CALL wide_division
    ADD B8
    ST B0
    ADD B9
    ST B1
    ADD BA
    ST B2
    ADD BB
    ST B3
    ADD A2
    XORI 0
    BW1 .done
    CALL wide_negate
.done:
    RET
.endproc

; A goes above 0, and B below it, so adding B takes its amount away. The upper bit of A0
; becomes the sign of the quotient, and A2 that of A. Division by zero stops here.
.proc wide_signs
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.clobber A0, A2
    ADD B3
    ANDI 128
    ST A2
    ADD B7
    ANDI 128
    ADD A2
    ST A0
    ADD A2
    XORI 0
    BW1 .above
    CALL wide_negate
.above:
    ADD B7
    ANDI 128
    BNW1 .below
    CALL wide_below
    ADD B7
    XORI 0
    BNW1 .below
.trap:
    JMP .trap
.below:
    RET
.endproc

; Divide A by what WIDE_SIGNS has made of B. The quotient replaces A, and the remainder stands
; at B8. Empty bytes at the top of A need no rounds. If B has more than 8 or 16 bits, so many
; can go to the remainder at once.
.proc wide_division
.param a, long, B0, B1, B2, B3
.param b, long, B4, B5, B6, B7
.clobber A1, B8, B9, BA, BB
    ST B8
    ST B9
    ST BA
    ST BB
    ADDI 32
    ST A1
.empty:
    ADD A1
    XORI 8
    BW1 .ready
    ADD B3
    XORI 0
    BNW1 .first
    CALL wide_up
    JMP .empty
.first:
    ADD B5
    XORI 255
    BNW1 .one
    ADD B6
    XORI 255
    BNW1 .one
    ADD B7
    XORI 255
    BW1 .ready
.one:
    CALL wide_up
    ADD A1
    XORI 8
    BW1 .ready
    ADD B6
    XORI 255
    BNW1 .two
    ADD B7
    XORI 255
    BW1 .ready
.two:
    CALL wide_up
.ready:
    CALL wide_rounds
    RET
.endproc

; Move A and the remainder up by a byte, which counts as eight rounds.
.proc wide_up
.param count, byte, A1
.param a, long, B0, B1, B2, B3
.clobber B8, B9
    ADD B8
    ST B9
    ADD B3
    ST B8
    ADD B2
    ST B3
    ADD B1
    ST B2
    ADD B0
    ST B1
    ST B0
    ADD A1
    ADDI 248
    ST A1
    RET
.endproc

; Each round moves the next bit of A into the remainder at B8, which goes on from what it is,
; and a bit of the quotient into A.
.proc wide_rounds
.param count, byte, A1
.param a, long, B0, B1, B2, B3
.clobber B8, B9, BA, BB, BC, BD, BE, BF
.round:
    ADD BB
    ADD BB
    ST BB
    ADD BA
    ADD BA
    ST BA
    BW2 .rest2
.rest_2:
    ADD B9
    ADD B9
    ST B9
    BW2 .rest1
.rest_1:
    ADD B8
    ADD B8
    ST B8
    BW2 .rest0
.rest_0:
    ADD B3
    ADD B3
    ST B3
    BW2 .bit3
.bit_3:
    ADD B2
    ADD B2
    ST B2
    BW2 .bit2
.bit_2:
    ADD B1
    ADD B1
    ST B1
    BW2 .bit1
.bit_1:
    ADD B0
    ADD B0
    ST B0
    BW2 .bit0
.bit_0:
    CALL wide_fits
    XORI 0
    BNW1 .take
.next:
    ADD A1
    SUBK.ST 1
    ADD A1
    XORI 0
    BNW1 .round
    RET
.take:
    ADD BC
    ST B8
    ADD BD
    ST B9
    ADD BE
    ST BA
    ADD BF
    ST BB
    ADD B0
    ADDK.ST 1
    JMP .next
.rest2:
    ADD BB
    ADDK.ST 1
    JMP .rest_2
.rest1:
    ADD BA
    ADDK.ST 1
    JMP .rest_1
.rest0:
    ADD B9
    ADDK.ST 1
    JMP .rest_0
.bit3:
    ADD B8
    ADDK.ST 1
    JMP .bit_3
.bit2:
    ADD B3
    ADDK.ST 1
    JMP .bit_2
.bit1:
    ADD B2
    ADDK.ST 1
    JMP .bit_1
.bit0:
    ADD B1
    ADDK.ST 1
    JMP .bit_0
.endproc

; Is the remainder as large as B? Then ACC is 1, and BC has what is left of it.
.proc wide_fits
.param b, long, B4, B5, B6, B7
.clobber B8, B9, BA, BB, BC, BD, BE, BF
    ADD B8
    ADD B4
    ST BC
    BW2 .carry1
.add1:
    ADD B9
    ADD B5
    ST BD
    BW2 .carry2
.add2:
    ADD BA
    ADD B6
    ST BE
    BW2 .carry3
.add3:
    ADD BB
    ADD B7
    ST BF
    BW2 .yes
    RET
.carry1:
    ADD B9
    ADD B5
    ST BD
    BW2 .more1
    ADD BD
    ADDK.ST 1
    BW2 .carry2
    JMP .add2
.more1:
    ADD BD
    ADDK.ST 1
.carry2:
    ADD BA
    ADD B6
    ST BE
    BW2 .more2
    ADD BE
    ADDK.ST 1
    BW2 .carry3
    JMP .add3
.more2:
    ADD BE
    ADDK.ST 1
.carry3:
    ADD BB
    ADD B7
    ST BF
    BW2 .more3
    ADD BF
    ADDK.ST 1
    BW2 .yes
    RET
.more3:
    ADD BF
    ADDK.ST 1
.yes:
    ADDK 1
    RET
.endproc

; The number below 0 for one above it, and the other way round
.proc wide_negate
.param a, long, B0, B1, B2, B3
    ADD B1
    XORI 255
    ST B1
    ADD B2
    XORI 255
    ST B2
    ADD B3
    XORI 255
    ST B3
    SUB B0
    ST B0
    BW2 .carry1
    RET
.carry1:
    ADD B1
    ADDK.ST 1
    BW2 .carry2
    RET
.carry2:
    ADD B2
    ADDK.ST 1
    BW2 .carry3
    RET
.carry3:
    ADD B3
    ADDK.ST 1
    RET
.endproc

; The same for B
.proc wide_below
.param a, long, B4, B5, B6, B7
    ADD B5
    XORI 255
    ST B5
    ADD B6
    XORI 255
    ST B6
    ADD B7
    XORI 255
    ST B7
    SUB B4
    ST B4
    BW2 .carry1
    RET
.carry1:
    ADD B5
    ADDK.ST 1
    BW2 .carry2
    RET
.carry2:
    ADD B6
    ADDK.ST 1
    BW2 .carry3
    RET
.carry3:
    ADD B7
    ADDK.ST 1
    RET
.endproc
