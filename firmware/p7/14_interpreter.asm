; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1400

; Traced | reads 6 addresses | writes 80 addresses
sub_1400:
    ADD BC                    ; 1400 +В
    SUBK 1                    ; 1401 −К
    ST [$31]                  ; 1402 ↑Я
    BW2 branch_1407           ; 1404 УП2
    SUBK 1                    ; 1406 −К

branch_1407:
    ADD BA                    ; 1407 +В
    ST [$32]                  ; 1408 ↑Я
    ADD [$31]                 ; 140A +Я
    ST [$4B]                  ; 140C ↑Я
    ADD [$32]                 ; 140E +Я
    ST [$4C]                  ; 1410 ↑Я
    ADDI $E0                  ; 1412 +С
    ADD [$31]                 ; 1414 +Я
    ST [$46]                  ; 1416 ↑Я
    BW2 branch_141B           ; 1418 УП2
    SUBK 1                    ; 141A −К

branch_141B:
    ADD [$32]                 ; 141B +Я
    ST [$47]                  ; 141D ↑Я
    CALL sub_13A9             ; 141F ПВ
    ADD [$31]                 ; 1421 +Я
    ST A7                     ; 1423 ↑А
    ADD [$32]                 ; 1424 +Я
    PAGE                      ; 1426 УСМ
    ADDI $2C                  ; 1427 +С
    ST [A7]                   ; 1429 ↑(А)
    CALL sub_0FEA             ; 142A ПВ
    ADDK 1                    ; 142C +К
    ST BE                     ; 142D ↑В
    ST B4                     ; 142E ↑В
    ADD [ram_limit]           ; 142F +Я
    ST [$38]                  ; 1431 ↑Я
    ST [$37]                  ; 1433 ↑Я

; Traced | reads $3A
call_1395_1435:
    CALL sub_1395             ; 1435 ПВ
    ADD [$3A]                 ; 1437 +Я
    SUBK 1                    ; 1439 −К
    BW2 branch_14E8           ; 143A УП2
    CALL save_program_position ; 143C ПВ
    ADD [$3A]                 ; 143E +Я
    DISPATCH $14              ; 1440 ПК
    .byte lo(call_1395_1435), lo(case_1447), lo(case_145F), lo(call_150A_14A3), lo(call_137C_14E4) ; 1442 dispatch offsets

; Traced | reads 7 addresses | writes 8 addresses
case_1447:
    ADD [position_low]        ; 1447 +Я
    ST A7                     ; 1449 ↑А
    ADD [position_page]       ; 144A +Я
    ST BD                     ; 144C ↑В
    CALL sub_0BC2             ; 144D ПВ
    ADD B4                    ; 144F +В
    ST A0                     ; 1450 ↑А
    ADD BE                    ; 1451 +В
    PAGE                      ; 1452 УСМ
    ADD A7                    ; 1453 +А
    ST [A0]                   ; 1454 ↑(А)
    ADD A0                    ; 1455 +А
    ADDK.ST 1                 ; 1456 +К↑
    ADD BD                    ; 1457 +В
    ST [A0]                   ; 1458 ↑(А)
    ADD B4                    ; 1459 +В
    ADDK.ST 2                 ; 145A +К↑
    BW2 branch_14FA           ; 145B УП2
    JMP call_1395_1435        ; 145D БП

; Traced | reads 12 addresses | writes 312 addresses
case_145F:
    SUB B4                    ; 145F −В
    BW2 branch_14FC           ; 1460 УП2
    ADD B4                    ; 1462 +В
    SUBK 1                    ; 1463 −К
    ST A0                     ; 1464 ↑А
    ADDK 1                    ; 1465 +К
    PAGE                      ; 1466 УСМ
    ADD [A0]                  ; 1467 +(А)
    ST A5                     ; 1468 ↑А
    ADD A5                    ; 1469 +А
    ST A1                     ; 146A ↑А
    ADD [$37]                 ; 146B +Я
    ST A7                     ; 146D ↑А
    ADD [$38]                 ; 146E +Я
    ST BD                     ; 1470 ↑В
    ADD BD                    ; 1471 +В
    PAGE                      ; 1472 УСМ
    ADD A5                    ; 1473 +А
    ST [A7]                   ; 1474 ↑(А)
    ADD A0                    ; 1475 +А
    SUBK.ST 1                 ; 1476 −К↑
    ADDK 1                    ; 1477 +К
    PAGE                      ; 1478 УСМ
    ADD [A0]                  ; 1479 +(А)
    ST A5                     ; 147A ↑А
    ADD A7                    ; 147B +А
    ADDK.ST 1                 ; 147C +К↑
    BW2 branch_1481           ; 147D УП2
    JMP branch_1483           ; 147F БП

branch_1481:
    ADD BD                    ; 1481 +В ?
    ADDK.ST 1                 ; 1482 +К↑ ?

branch_1483:
    ADD BD                    ; 1483 +В
    PAGE                      ; 1484 УСМ
    ADD A5                    ; 1485 +А
    ST [A7]                   ; 1486 ↑(А)
    ADD B4                    ; 1487 +В
    SUBK.ST 2                 ; 1488 −К↑
    ADD A5                    ; 1489 +А
    ST A7                     ; 148A ↑А
    ADD A1                    ; 148B +А
    ST BD                     ; 148C ↑В
    CALL sub_0BC2             ; 148D ПВ
    CALL call_0914_0DC3       ; 148F ПВ
    CALL call_0914_0DC3       ; 1491 ПВ
    CALL sub_0BC2             ; 1493 ПВ
    ADD BD                    ; 1495 +В
    PAGE                      ; 1496 УСМ
    ADD [$37]                 ; 1497 +Я
    ST [A7]                   ; 1499 ↑(А)
    CALL sub_0BC2             ; 149A ПВ
    ADD BD                    ; 149C +В
    PAGE                      ; 149D УСМ
    ADD [$38]                 ; 149E +Я
    ST [A7]                   ; 14A0 ↑(А)
    JMP call_1395_1435        ; 14A1 БП

; Traced | reads 10 addresses | writes 188 addresses
call_150A_14A3:
    CALL sub_150A             ; 14A3 ПВ
    CALL sub_091A             ; 14A5 ПВ
    CALL sub_1132             ; 14A7 ПВ
    ADD [$39]                 ; 14A9 +Я
    SUBK 1                    ; 14AB −К
    BW2 branch_14FE           ; 14AC УП2
    ADD [$46]                 ; 14AE +Я
    ADDI $DD                  ; 14B0 +С
    ST [$46]                  ; 14B2 ↑Я
    BW2 branch_14B9           ; 14B4 УП2
    ADD [$47]                 ; 14B6 +Я
    SUBK.ST 1                 ; 14B8 −К↑

branch_14B9:
    CALL sub_13A9             ; 14B9 ПВ
    ADD [$31]                 ; 14BB +Я
    ADDI $DF                  ; 14BD +С
    ST A0                     ; 14BF ↑А
    BW2 branch_14C3           ; 14C0 УП2
    SUBK 1                    ; 14C2 −К

branch_14C3:
    ADD [$32]                 ; 14C3 +Я
    ST A1                     ; 14C5 ↑А
    ADD A1                    ; 14C6 +А
    PAGE                      ; 14C7 УСМ
    ADD [$3A]                 ; 14C8 +Я
    ST [A0]                   ; 14CA ↑(А)
    CALL sub_08F7             ; 14CB ПВ
    ADD [$38]                 ; 14CD +Я
    ST [A0]                   ; 14CF ↑(А)
    CALL sub_08F7             ; 14D0 ПВ
    ADD [$37]                 ; 14D2 +Я
    ST [A0]                   ; 14D4 ↑(А)
    ADD [$31]                 ; 14D5 +Я
    ADDI $DD                  ; 14D7 +С
    ST [$31]                  ; 14D9 ↑Я
    BW2 branch_14E0           ; 14DB УП2
    ADD [$32]                 ; 14DD +Я
    SUBK.ST 1                 ; 14DF −К↑

branch_14E0:
    CALL sub_0FEA             ; 14E0 ПВ
    JMP call_1395_1435        ; 14E2 БП

; Traced
call_137C_14E4:
    CALL sub_137C             ; 14E4 ПВ
    JMP call_1395_1435        ; 14E6 БП

branch_14E8:
    CALL sub_150A             ; 14E8 ПВ

; Traced | reads $46,$47 | writes $1E,$28
sub_14EA:
    ADD [$47]                 ; 14EA +Я
    ST A6                     ; 14EC ↑А
    ADD [$46]                 ; 14ED +Я
    ST B8                     ; 14EF ↑В
    RET                       ; 14F0 ВВ

; Traced | reads $19
sub_14F1:
    ADD.L A1                  ; 14F1 +МА
    DISPATCH $1D              ; 14F2 ПК
    .byte lo(call_043E_1DA0)  ; 14F4 dispatch offsets
    .byte $E9                 ; 14F5 unclassified
    .byte lo(call_11B6_1DEB), lo(call_1F9D_1DED), lo(case_1DCA), lo(call_0DCD_1D76) ; 14F6 dispatch offsets

branch_14FA:
    CALL sub_13EB             ; 14FA ПВ ?

branch_14FC:
    CALL sub_13E9             ; 14FC ПВ

branch_14FE:
    CALL sub_13E0             ; 14FE ПВ ?

.org $1500
    .byte $01, $03, $03, $04, $04, $05, $01, $01 ; 1500 lookup
    .byte $01, $02            ; 1508 lookup

; Traced | reads $24
sub_150A:
    SUB B4                    ; 150A −В
    BW2 branch_150F           ; 150B УП2
    CALL sub_13E8             ; 150D ПВ

branch_150F:
    RET                       ; 150F ВВ

loop_1510:
    ST B4                     ; 1510 ↑В
    ADD.L A3                  ; 1511 +МА
    DISPATCH $3B              ; 1512 ПК
    .byte lo(call_39F0_3B52), lo(call_3E61_3BD6), lo(call_3C5A_3BD8), lo(case_3BDA) ; 1514 dispatch offsets
    .byte $A5                 ; 1518 unclassified
    .byte lo(case_3BDD), lo(call_3AB1_3BE0), lo(case_3BE2) ; 1519 dispatch offsets

; Traced | writes $24
store_b4_151C:
    ST B4                     ; 151C ↑В

; Traced
sub_151D:
    ORI $88                   ; 151D ∨

; Traced | writes $2F
store_bf_151F:
    ST BF                     ; 151F ↑В

; Traced | reads $60 | writes $1B
sub_1520:
    ST.L A3                   ; 1520 ↑МА
    PAGE                      ; 1521 УСМ
    ADD [$60]                 ; 1522 +Я
    SUBK 1                    ; 1524 −К
    BNW1 branch_15E7          ; 1525 УП0

; Traced
call_0914_1527:
    CALL previous_program_byte ; 1527 ПВ

; Traced | reads $1D
sub_1529:
    ADD.H A5                  ; 1529 +СА
    DISPATCH $1B              ; 152A ПК
    .byte lo(call_154B_1BE2), lo(call_1562_1BE4), lo(call_153C_1BE6), lo(case_1B20), lo(call_1F18_1BE8), lo(call_180D_1BEA), lo(call_1C1D_1BAF), lo(call_0421_1B8C) ; 152C dispatch offsets
    .byte lo(call_0421_1B8C), lo(call_0421_1B8C), lo(call_1D65_1BEC), lo(case_1B56), lo(case_1B56), lo(case_1B56), lo(case_1B56), lo(case_1B56) ; 1534 dispatch offsets

; Traced | reads $1D | writes $19,$2E
sub_153C:
    ADDI $06                  ; 153C +С
    ADD.L A5                  ; 153E +МА
    ST A1                     ; 153F ↑А
    BW1 branch_15E9           ; 1540 УП1
    ADDI $12                  ; 1542 +С
    ST BE                     ; 1544 ↑В
    CALL sub_0F03             ; 1545 ПВ
    CALL sub_1236             ; 1547 ПВ
    JMP sub_1529              ; 1549 БП

; Traced | reads $1D | writes $1D
sub_154B:
    ADD.L A5                  ; 154B +МА
    ADDK 4                    ; 154C +К
    BW1 branch_155E           ; 154D УП1
    ADD.L A5                  ; 154F +МА

; observed · Inline selectors include ПЕЧАТЬ and cassette operations
dispatch_statement:
    DISPATCH $20              ; 1550 ПК
    .byte $DE                 ; 1552 unclassified
    .byte lo(call_3F00_20E0), lo(tape_input_m) ; 1553 dispatch offsets
    .byte $E4                 ; 1555 unclassified
    .byte lo(call_3F7E_20E6)  ; 1556 dispatch offsets
    .byte $E8                 ; 1557 unclassified
    .byte lo(direct_sub), lo(case_2081), lo(begin_cycle), lo(print_format), lo(computed_branch), lo(case_20F2) ; 1558 dispatch offsets

branch_155E:
    ADD.L A5                  ; 155E +МА
    ADDI $08                  ; 155F +С
    ST.L A5                   ; 1561 ↑МА

; Traced | reads $1D,$66 | writes $19,$1A
sub_1562:
    ADD.L A5                  ; 1562 +МА
    SUBK 3                    ; 1563 −К
    ADDI $06                  ; 1564 +С
    ST A1                     ; 1566 ↑А
    BW1 branch_15EB           ; 1567 УП1
    ADD.L A5                  ; 1569 +МА
    ST.H A2                   ; 156A ↑СА
    SUBK 1                    ; 156B −К
    ADD [$66]                 ; 156C +Я
    BW1 branch_15ED           ; 156E УП1
    ADD.L A5                  ; 1570 +МА

; Traced | reads $1A | writes $1A
lookup_1571:
    SUBK 3                    ; 1571 −К
    TABLE                     ; 1572 ТАБ
    ST.L A2                   ; 1573 ↑МА
    ADD A2                    ; 1574 +А

; Traced | reads $1C | writes $24,$2E
store_be_1575:
    ST BE                     ; 1575 ↑В
    ST B4                     ; 1576 ↑В
    SUB.H A4                  ; 1577 −СА
    BW1 sub_15CC              ; 1578 УП1

; Traced | reads $1A,$1C,$24,$2E | writes $1A,$1B
lookup_157A:
    SUB.L A4                  ; 157A −МА
    BNW1 branch_15EF          ; 157B УП0
    ADD BE                    ; 157D +В
    ST A2                     ; 157E ↑А
    ADD.H A4                  ; 157F +СА
    SUBK 3                    ; 1580 −К
    TABLE                     ; 1581 ТАБ
    SUB.L A2                  ; 1582 −МА
    BNW1 branch_15F1          ; 1583 УП0
    SUB B4                    ; 1585 −В
    BW1 branch_158C           ; 1586 УП1
    CALL sub_122F             ; 1588 ПВ
    CALL lookup_1712          ; 158A ПВ

branch_158C:
    ADDK 3                    ; 158C +К
    ST.L A3                   ; 158D ↑МА
    ADD.H A4                  ; 158E +СА
    SUBK 4                    ; 158F −К
    DISPATCH $15              ; 1590 ПК
    .byte lo(call_1636_159A), lo(call_1632_159E), lo(call_1602_15A2), lo(execute_division), lo(call_1D54_15F3), lo(call_1196_15AA), lo(call_1165_15B2), lo(call_1163_15AE) ; 1592 dispatch offsets

; Traced | reads $1B | writes $24
call_1636_159A:
    CALL add_path             ; 159A ПВ
    JMP loop_1510             ; 159C БП

; Traced | reads $1B | writes $24
call_1632_159E:
    CALL negate_then_add      ; 159E ПВ
    JMP loop_1510             ; 15A0 БП

; Traced | reads $1B | writes $24
call_1602_15A2:
    CALL multiply_path        ; 15A2 ПВ
    JMP loop_1510             ; 15A4 БП

; observed · Call division and rejoin the interpreter at $1510
; Traced | reads $1B | writes $24
execute_division:
    CALL divide_path          ; 15A6 ПВ
    JMP loop_1510             ; 15A8 БП

; Traced | reads $1B | writes $24
call_1196_15AA:
    CALL store_a0_1196        ; 15AA ПВ
    JMP loop_1510             ; 15AC БП

; Traced | reads $1B | writes $24
call_1163_15AE:
    CALL call_1B00_1163       ; 15AE ПВ
    JMP loop_1510             ; 15B0 БП

; Traced | reads $1B | writes $24
call_1165_15B2:
    CALL call_1C00_1165       ; 15B2 ПВ
    JMP loop_1510             ; 15B4 БП

; Traced | reads $1B | writes $24
call_1600_15B6:
    CALL call_1B06_1600       ; 15B6 ПВ
    JMP loop_1510             ; 15B8 БП

; Traced | reads $1B | writes $24
call_100C_15BA:
    CALL call_1B00_100C       ; 15BA ПВ
    JMP loop_1510             ; 15BC БП

; Traced | reads $1B | writes $24
call_105C_15BE:
    CALL decimal_sequence     ; 15BE ПВ
    JMP loop_1510             ; 15C0 БП

; Traced | reads $1B | writes $24
call_1055_15C2:
    CALL call_1C1D_1055       ; 15C2 ПВ
    JMP loop_1510             ; 15C4 БП

; Traced | reads $33 | writes $2E
store_be_15C6:
    ST BE                     ; 15C6 ↑В
    CALL sub_091A             ; 15C7 ПВ
    ADD [$33]                 ; 15C9 +Я
    ST BE                     ; 15CB ↑В

; Traced | reads 30 addresses | writes $18,$1C,$24,$5A
sub_15CC:
    ADD B6                    ; 15CC +В
    SUB B7                    ; 15CD −В
    SUBK 1                    ; 15CE −К
    BW2 branch_15D3           ; 15CF УП2
    CALL sub_1EC6             ; 15D1 ПВ

branch_15D3:
    ADDK 1                    ; 15D3 +К
    ST B4                     ; 15D4 ↑В
    ORI $F7                   ; 15D5 ∨
    ADD B1                    ; 15D7 +В
    ADD B7                    ; 15D8 +В
    ST A0                     ; 15D9 ↑А
    BW2 branch_15DD           ; 15DA УП2
    SUBK 1                    ; 15DC −К ?

branch_15DD:
    ADD BB                    ; 15DD +В
    ST [$5A]                  ; 15DE ↑Я
    ADD [$5A]                 ; 15E0 +Я
    PAGE                      ; 15E2 УСМ
    ADD [A0]                  ; 15E3 +(А)
    ST A4                     ; 15E4 ↑А
    JMP lookup_157A           ; 15E5 БП

branch_15E7:
    CALL sub_1810             ; 15E7 ПВ

branch_15E9:
    CALL sub_14F1             ; 15E9 ПВ

branch_15EB:
    CALL sub_1D5C             ; 15EB ПВ

branch_15ED:
    CALL sub_1ED9             ; 15ED ПВ

branch_15EF:
    CALL sub_1EDD             ; 15EF ПВ

branch_15F1:
    CALL sub_1E9A             ; 15F1 ПВ

; Traced
call_1D54_15F3:
    CALL sub_1D54             ; 15F3 ПВ

; Traced
call_04FA_15F5:
    CALL call_122F_04FA       ; 15F5 ПВ

; Traced
case_15F7:
    BANK                      ; 15F7 УСП
    CALL sub_3BA5             ; 15F8 ПВ

; Traced
case_15FA:
    BANK                      ; 15FA УСП
    CALL sub_3E5B             ; 15FB ПВ

; Traced
call_1B52_15FD:
    CALL call_1236_1B52       ; 15FD ПВ
    .byte $00                 ; 15FF unclassified
