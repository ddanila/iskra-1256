; © LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256
; The cassette drive, device 8. FAST Interactive uses the same routines.
; Commands and replies are those of table 10 in docs/logic-unit.md.

; Select the drive. The result holds its state, or 0 if it does not answer.
; 1 ready, 2 at the start, 4 at the end, 8 moving, 16 protected.
.proc tape_state
.result byte, B0
    ADDI 8
    XCHG
    ANDI 0
    IO
    XORI 2
    BNW1 .none
    ADDI 15
    IO
    ANDI 0
    XCHG
.none:
    ST B0
    RET
.endproc

; 0 stops, 4 records, 12 plays and 15 rewinds.
.proc tape_move
.param code, byte, B0
    ADD B0
    XCHG
    ANDI 0
    ADDI 11
    IO
    ANDI 0
    RET
.endproc

; Wait for the end of a transfer. B2 becomes its status, or 0 if the tape stops.
.proc tape_wait
.clobber B2, B3
    ST B3
.loop:
    ADDK 4
    IO
    ST B2
    ADD B2
    XORI 1
    BNW1 .done
    ADD B3
    ADDK.ST 1
    BW2 .check
    JMP .loop
.check:
    ADDI 15
    IO
    ANDI 0
    XCHG
    ANDI 9
    XORI 9
    BW1 .loop
    ST B2
.done:
    RET
.endproc

; Record a byte. Command 8 starts a zone and 9 continues it. The result is 0,
; or 16 if the tape cannot take the byte.
.proc tape_put
.param value, byte, B0
.param command, byte, B1
.result byte, B1
.clobber B2, B3
    ADD B0
    XCHG
    ANDI 0
    ADD B1
    IO
    ST B2
    ST B1
    ADD B2
    XORI 1
    BNW1 .ready
    CALL tape_wait
.ready:
    ADD B2
    XORI 2
    BW1 .done
    ADDI 16
    ST B1
.done:
    RET
.endproc

; Read a byte. The high half of the result is 0, or 17 after a fault.
.proc tape_get
.result word, B0, B1
.clobber B2, B3
    ADDI 13
    IO
    ST B2
    ST B1
    ADD B2
    XORI 1
    BNW1 .ready
    CALL tape_wait
.ready:
    XCHG
    ST B0
    ADD B2
    XORI 2
    BW1 .done
    ADDI 17
    ST B1
.done:
    RET
.endproc

; Look for the next zone for a while. The result is 0 at a zone, 1 if there is
; none so far and 16 at the end of the tape. Call again with 1 to go on. Inside
; a zone a mark follows every 5 ms, so only one after 11 ms or more starts a zone.
.proc tape_seek
.param waited, byte, B1
.result byte, B0
.clobber B2, B3
    ST B3
    ADDI 254
    ST B0
    ADD B1
    XORI 0
    BNW1 .loop
.issue:
    ADDI 12
    IO
    ST B2
    ADD B2
    XORI 2
    BW1 .found
    ADD B2
    XORI 0
    BW1 .end
    ST B3
    ADDI 252
    ST B0
.loop:
    ADDK 4
    IO
    ST B2
    ADD B2
    XORI 1
    BNW1 .mark
    ADD B3
    ADDK.ST 1
    BW2 .round
    JMP .loop
.round:
    ADD B0
    ADDK.ST 1
    BW2 .check
    JMP .loop
.mark:
    ADD B2
    XORI 2
    BNW1 .issue
    ADD B0
    ADDK 2
    BW2 .found
    ANDI 0
    JMP .issue
.check:
    ADDI 15
    IO
    ANDI 0
    XCHG
    ANDI 9
    XORI 9
    BNW1 .end
    ADDK 1
    ST B0
    RET
.end:
    ADDI 16
    ST B0
    RET
.found:
    ANDI 0
    ST B0
    RET
.endproc

; Wait this many milliseconds.
.proc tape_rest
.param ms, byte, B1
.clobber B0
.loop:
    ADDI 80
    ST B0
.spin:
    ADD B0
    SUBK.ST 1
    ADD B0
    XORI 0
    BNW1 .spin
    ADD B1
    SUBK.ST 1
    ADD B1
    XORI 0
    BNW1 .loop
    RET
.endproc
