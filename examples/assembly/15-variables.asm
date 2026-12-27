; Variable allocation and arrays
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; The fixed cell splits the range. The array starts at $43.
.ram $40, $7F
.var samples, 4
.var result = $42
start:
    ADDI     42
    ST       [samples + 3]
    ADD      [samples + sizeof(samples) - 1]
    ST       [result]
done:
    JMP      done
