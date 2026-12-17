; Packed decimal
.var left[8] = 0
.var right[8] = $10
; 59 + 73 = 132. Read little-endian RAM 0000..0001 as 32 01.
    ADDI     $59
    ST       [left]
    ADDI     $73
    ST       [right]
    BCDADD
done:
    JMP      done
