; Cross-bank call
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; Step through RET. The stack restores the caller bank and ACC holds 42.
    BANK
    CALL     remote
done:
    JMP      done
.org $2100
remote:
    ADDI     42
    RET
