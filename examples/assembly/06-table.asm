; Lookup and dispatch
; A table byte selects the second destination. ACC ends at 2A.
    ADDI     lo(index)
    TABLE
    DISPATCH page(first)
.byte lo(first), lo(second)
first:
    ADDI     12
    JMP      done
second:
    ADDI     42
done:
    JMP      done
index:
.byte 1
