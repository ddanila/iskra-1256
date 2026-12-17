; Experimental DISPATCH.38
    DISPATCH.38 page(target)
.byte lo(target)
target:
    ADDI     42
done:
    JMP      done
