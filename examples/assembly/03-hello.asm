; Hello on device 5
; Select the CRT, then send HELLO using command 9.
    ADDI 5
    XCHG
    IO
    ANDI 0
    ADDI $48
    CALL put
    ADDI $45
    CALL put
    ADDI $4C
    CALL put
    ADDI $4C
    CALL put
    ADDI $4F
    CALL put
done: JMP done

put:
    XCHG
    ADDI 9
    IO
    ANDI 0
    RET
