; Experimental DISPATCH.38
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
    DISPATCH.38 page(target)
.byte lo(target)
target:
    ADDI     42
done:
    JMP      done
