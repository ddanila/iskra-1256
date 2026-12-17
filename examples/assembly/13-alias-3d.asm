; Experimental BCDADD.3D
.var left[8] = 0
.var right[8] = $10
    ADDI     $59
    ST       [left]
    ADDI     $73
    ST       [right]
    BCDADD.3D
done:
    JMP      done
