; Repeated macro with private labels
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.reg counter, B0
.macro count_to limit
.loop:
    ADD      counter
    ADDK.ST  1
    ADD      counter
    XORI     limit
    BNW1     .loop
.endmacro

start:
    COUNT_TO 3
    COUNT_TO 6
done:
    JMP      done
