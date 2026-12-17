; Follow a named call across banks
; Disassemble this ROM to inspect the latch and call target.
    BANK
    CALL     twice
done:
    JMP      done

.org $2100
twice:
    ADDI     21
    ADDI     21
    RET
