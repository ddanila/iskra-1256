; Count to ten
; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
.reg counter, B0
; Watch B0 at RAM 0020. XOR sets W1 for equality. BNW1 clears ACC.
.equ LIMIT, 10
start:
.loop:
    ADD      counter
    ADDK.ST  1
    ADD      counter
    XORI     LIMIT
    BNW1     .loop
done:
    JMP      done
