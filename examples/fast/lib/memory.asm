; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; All three routines cover offsets 255 through 0 inclusive.
.proc checksum
.param p, page, B0
.result byte, B1
.clobber A0
    ST B1
    ADD B0
    PAGE
    SUBK 1
    ST A0
.loop:
    ADD B1
    ADD [A0]
    ST B1
    ADD A0
    SUBK.ST 1
    BW2 .loop
    RET
.endproc

.proc fill_page
.param p, page, B0
.param value, byte, B1
.clobber A0
    ADD B0
    PAGE
    SUBK 1
    ST A0
.loop:
    ADD B1
    ST [A0]
    ADD A0
    SUBK.ST 1
    BW2 .loop
    RET
.endproc

.proc copy_page
.param src, page, B0
.param dest, page, B1
.clobber A0, B2
    SUBK 1
    ST A0
.loop:
    ADD B0
    PAGE
    ADD [A0]
    ST B2
    ADD B1
    PAGE
    ADD B2
    ST [A0]
    ADD A0
    SUBK.ST 1
    BW2 .loop
    RET
.endproc
