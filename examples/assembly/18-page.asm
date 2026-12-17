; Write outside RAM page zero
.reg pointer, A2
.var destination = $0123
start:
    ADDI     lo(destination)
    ST       pointer
    ADDI     page(destination)
    PAGE
    ADDI     42
    ST       [pointer]
done:
    JMP      done
