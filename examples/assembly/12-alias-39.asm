; Experimental BANK.39
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
    BANK.39
    CALL     remote
done:
    JMP      done
.org $2100
remote:
    ADDI     42
    RET
