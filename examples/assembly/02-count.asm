; Count to ten
; Watch B0 at RAM 0020. XOR sets W1 for equality. BNW1 clears ACC.
loop:
    ADD B0
    ADDK.ST 1
    ADD B0
    XORI 10
    BNW1 loop
done: JMP done
