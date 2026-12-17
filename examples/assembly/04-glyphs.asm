; БОСГИ character chart
; Write all 96 screen codes from 20 to 7F, including the blank.
    ADDI 5
    XCHG
    IO
    ANDI 0
    ADDI $20
    ST B0
loop:
    ADD B0
    XCHG
    ADDI 9
    IO
    ANDI 0
    ADD B0
    ADDK.ST 1
    ADD B0
    XORI $80
    BNW1 loop
done: JMP done
