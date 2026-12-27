; Experimental BCDADD.3D
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.var left[8] = 0
.var right[8] = $10
    ADDI     $59
    ST       [left]
    ADDI     $73
    ST       [right]
    BCDADD.3D
done:
    JMP      done
