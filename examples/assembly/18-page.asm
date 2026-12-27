; Write outside RAM page zero
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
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
