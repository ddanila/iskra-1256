; Packed decimal
; 59 + 73 = 132. Read little-endian RAM 0000..0001 as 32 01.
    ADDI $59
    ST [0]
    ADDI $73
    ST [16]
    BCDADD
done: JMP done
