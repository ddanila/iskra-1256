; Hello on device 5
; Select the CRT, then send HELLO using command 9.
.equ CRT, 5
.equ WRITE, 9
    ADDI     CRT
    XCHG
    IO
    ANDI     0
    ADDI     'H'
    CALL     put
    ADDI     'E'
    CALL     put
    ADDI     'L'
    CALL     put
    ADDI     'L'
    CALL     put
    ADDI     'O'
    CALL     put
done:
    JMP      done

put:
    XCHG
    ADDI     WRITE
    IO
    ANDI     0
    RET
