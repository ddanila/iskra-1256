; Experimental BANK.39
    BANK.39
    CALL     remote
done:
    JMP      done
.org $2100
remote:
    ADDI     42
    RET
