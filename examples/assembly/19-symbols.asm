; Follow a named call across banks
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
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
