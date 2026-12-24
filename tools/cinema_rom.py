"""ICV3 extensions to the stock experimental loader and display loop."""

from .native_rom import source


def player(w, h, base, tape, *, changed="CALL get", **kwargs):
    return (
        source(w, h, base, tape, cinema=True, **kwargs)
        + f"""
.org $0700
mode:
 CALL get
 ST B0
 ADD B0
 XORI 4
 BNW1 dispatch
 CALL dictionary
 CALL get
 ST B0
dispatch:
 ADD B0
 XORI 2
 BW1 mask
 ADD B0
 XORI 3
 BNW1 other
 CALL patches
other:
 ST A5
 ST A6
 RET
mask:
 CALL get
 ST A5
 CALL get
 ST A6
 RET
rowcode:
 ADD B0
 XORI 2
 BW1 masked
 ADD B0
 XORI 1
 BW1 inverse
 ADD B0
 XORI 3
 BW1 repaint
 RET
masked:
 ADD B3
 XORI {h - 8 if h > 8 else 255}
 BNW1 shift
 ADD A6
 ST A5
shift:
 ADD A5
 ADD A5
 ST A5
 BW2 changed
 RET
changed:
 {changed}
 RET
inverse:
 ADD B2
 PAGE
invert:
 ADD [A2]
 XORI 86
 ST [A2]
 ADD A2
 ADDK.ST 1
 ADD B4
 SUBK.ST 1
 ADD B4
 XORI 0
 BNW1 invert
repaint:
 ADD B2
 PAGE
 CALL draw
 RET

.org $0800
slice:
 CALL get
 ADD A3
 ST A2
 CALL get
 ST B5
copyspan:
 CALL get
 ST [A2]
 ADD A2
 ADDK.ST 1
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 copyspan
 RET
sparse:
 ADD BA
 ADDI 127
 ST B5
edit:
 CALL get
 ST B6
 ADD B6
 ADD A2
 ST A2
 ADD B6
 XORI 0
 BW1 togglecell
right:
 ADDI 9
 CALL put
 ADD B6
 SUBK.ST 1
 ADD B6
 XORI 0
 BNW1 right
togglecell:
 ADD [A2]
 XORI 86
 ST [A2]
 ADD [A2]
 CALL put
 ADD A2
 ADDK.ST 1
 ADD B5
 SUBK.ST 1
 ADD B5
 XORI 0
 BNW1 edit
 RET

.org $0900
dictionary:
 CALL get
 ST B7
 ADDI 5
 ST B2
 ST A7
entry:
 ADDI 16
 ST B6
dictbyte:
 CALL get
 ST [A7]
 ADD A7
 ADDK.ST 1
 ADD B6
 SUBK.ST 1
 ADD B6
 XORI 0
 BNW1 dictbyte
 ADD A7
 XORI 0
 BNW1 same
 ADD B2
 ADDK.ST 1
same:
 ADD B7
 SUBK.ST 1
 ADD B7
 XORI 0
 BNW1 entry
 RET

.org $0a00
patches:
 CALL get
 ST B7
patch:
 CALL get
 ST BA
 ADDI 1
 ST B2
vertical:
 ADD BA
 ADDI {256 - w // 4}
 BW2 downpage
 JMP horizontal
downpage:
 ADD BA
 ADDI {256 - w // 4}
 ST BA
 ADD B2
 ADDK.ST 1
 JMP vertical
horizontal:
 ADD BA
 ADD BA
 ST BA
 ADD BA
 ADD BA
 ST A2
 CALL get
 ST BA
 ADDI 5
 ST B8
tilepage:
 ADD BA
 ADDI 240
 BW2 nexttile
 JMP tileptr
nexttile:
 ADD BA
 ADDI 240
 ST BA
 ADD B8
 ADDK.ST 1
 JMP tilepage
tileptr:
 ADDI 4
 ST BB
times:
 ADD BA
 ADD BA
 ST BA
 ADD BB
 SUBK.ST 1
 ADD BB
 XORI 0
 BNW1 times
 ADD BA
 ST A7
 ADDI 4
 ST BB
tilerow:
 ADDI 4
 ST B6
tilecell:
 ADD B8
 PAGE
 ADD [A7]
 ST BA
 ADD B2
 PAGE
 ADD BA
 ST [A2]
 ADD A7
 ADDK.ST 1
 ADD A2
 ADDK.ST 1
 ADD B6
 SUBK.ST 1
 ADD B6
 XORI 0
 BNW1 tilecell
 ADD A2
 ADDI 60
 ST A2
 ADD BB
 SUBK.ST 1
 ADD BB
 XORI 0
 BNW1 tilerow
 ADD B7
 SUBK.ST 1
 ADD B7
 XORI 0
 BNW1 patch
 RET
"""
    )
