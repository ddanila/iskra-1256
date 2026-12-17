; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1600

; Traced | writes $20
sub_1600:
    ADDK 3                    ; 1600 +К
    CALL store_b5_0C59        ; 1601 ПВ
    CALL read_keyboard        ; 1603 ПВ
    ST B0                     ; 1605 ↑В
    RET                       ; 1606 ВВ

; observed · Clear B0 and cells $62 and $5A
; Traced | writes $20,$5A,$62
clear_boot_state:
    ST B0                     ; 1607 ↑В
    ST [$62]                  ; 1608 ↑Я
    ST [$5A]                  ; 160A ↑Я
    RET                       ; 160C ВВ
    .byte $6E, $0C, $59, $8F, $0D, $89, $F3, $23 ; 160D unclassified
    .byte $08, $27, $C0, $29, $C0, $30, $15, $00 ; 1615 unclassified

; Traced
sub_161D:
    ADDI $23                  ; 161D +С
    BANK                      ; 161F УСП
    CALL add_low_digit        ; 1620 ПВ
    ADDI $2A                  ; 1622 +С
    BANK                      ; 1624 УСП
    CALL copy_pointer         ; 1625 ПВ
    RET                       ; 1627 ВВ
    .byte $89, $21, $8A, $81, $07, $DB, $82 ; 1628 lookup

; Traced | reads $47 | writes $51
sub_162F:
    ADDI $62                  ; 162F +С
    BANK                      ; 1631 УСП
    CALL subtract_low_digit   ; 1632 ПВ
    ADD [$47]                 ; 1634 +Я
    ST [$51]                  ; 1636 ↑Я
    RET                       ; 1638 ВВ

; Traced
sub_1639:
    ADDI $37                  ; 1639 +С
    BANK                      ; 163B УСП
    CALL copy_pointer         ; 163C ПВ
    RET                       ; 163E ВВ
    .byte $38                 ; 163F unclassified

; observed · Boot dispatch destination calls 1607
; Traced
boot_entry:
    CALL clear_boot_state     ; 1640 ПВ
    CALL sub_1600             ; 1642 ПВ

; observed · Slot $1646 selects $235C
select_boot_workspace:
    DISPATCH $23              ; 1644 ПК
    .byte lo(case_235C)       ; 1646 dispatch offsets

; Traced | reads $68,$69 | writes $20
sub_1647:
    ADD [pointer_1_low]       ; 1647 +Я
    ST B0                     ; 1649 ↑В
    ADD [pointer_1_high]      ; 164A +Я
    DISPATCH $16              ; 164C ПК
    .byte lo(case_1658), lo(case_165C), lo(case_1660), lo(case_1664), lo(case_1668), lo(case_166C), lo(case_1670), lo(case_1674) ; 164E dispatch offsets
    .byte lo(case_1678), lo(case_167C) ; 1656 dispatch offsets

; Traced | reads $20
case_1658:
    ADD B0                    ; 1658 +В
    CALL lookup_16C6          ; 1659 ПВ
    RET                       ; 165B ВВ

; Traced | reads $20
case_165C:
    ADD B0                    ; 165C +В
    CALL lookup_1744          ; 165D ПВ
    RET                       ; 165F ВВ

; Traced | reads $20
case_1660:
    ADD B0                    ; 1660 +В
    CALL lookup_183A          ; 1661 ПВ
    RET                       ; 1663 ВВ

; Traced | reads $20
case_1664:
    ADD B0                    ; 1664 +В
    CALL lookup_192F          ; 1665 ПВ
    RET                       ; 1667 ВВ

; Traced | reads $20
case_1668:
    ADD B0                    ; 1668 +В
    CALL lookup_1AC5          ; 1669 ПВ
    RET                       ; 166B ВВ

; Traced | reads $20
case_166C:
    ADD B0                    ; 166C +В
    CALL lookup_1BDD          ; 166D ПВ
    RET                       ; 166F ВВ

; Traced | reads $20
case_1670:
    ADD B0                    ; 1670 +В
    CALL lookup_1CA3          ; 1671 ПВ
    RET                       ; 1673 ВВ

; Traced | reads $20
case_1674:
    ADD B0                    ; 1674 +В
    CALL lookup_1D20          ; 1675 ПВ
    RET                       ; 1677 ВВ

; Traced | reads $20
case_1678:
    ADD B0                    ; 1678 +В
    CALL lookup_1E5E          ; 1679 ПВ
    RET                       ; 167B ВВ

; Traced | reads $20
case_167C:
    ADD B0                    ; 167C +В
    CALL lookup_1F34          ; 167D ПВ
    RET                       ; 167F ВВ
    .byte $91, $00, $B0, $00, $00, $88, $B1, $00 ; 1680 lookup
    .byte $3F, $90            ; 1688 lookup
    .byte $00                 ; 168A unclassified
    .byte $81, $E7, $05       ; 168B lookup
    .byte $69                 ; 168E unclassified
    .byte $29, $B4            ; 168F lookup
    .byte $0F                 ; 1691 unclassified
    .byte $81, $B0, $00, $00, $A7, $24, $B1, $05 ; 1692 lookup
    .byte $83, $91, $80, $87, $80, $F4 ; 169A lookup
    .byte $F9                 ; 16A0 unclassified
    .byte $88, $00            ; 16A1 lookup
    .byte $C8                 ; 16A3 unclassified
    .byte $84, $24, $82, $E0, $91, $80, $05, $96 ; 16A4 lookup
    .byte $81, $A0, $83, $09, $2B, $B2 ; 16AC lookup
    .byte $08                 ; 16B2 unclassified
    .byte $3A, $84, $E1, $83, $01, $0C, $81, $00 ; 16B3 lookup
    .byte $C1, $84, $01, $35, $A8, $82, $EC, $01 ; 16BB lookup
    .byte $71                 ; 16C3 unclassified
    .byte $3B, $82            ; 16C4 lookup

; Traced
lookup_16C6:
    TABLE                     ; 16C6 ТАБ
    RET                       ; 16C7 ВВ
    .byte $F8, $B6, $05, $00, $F2, $81, $F9, $B6 ; 16C8 unclassified
    .byte $04, $00, $F2, $81, $91, $00, $00, $E4 ; 16D0 unclassified
    .byte $08, $C6, $B2, $06, $B0, $00, $02, $07 ; 16D8 unclassified
    .byte $B1, $04, $3B, $82  ; 16E0 unclassified
    .byte $91, $04, $91, $05, $B6, $05, $85, $01 ; 16E4 lookup
    .byte $A2, $B6, $04, $86, $F7, $82 ; 16EC lookup
    .byte $08, $C6, $B2, $06, $A3, $B0, $00, $A7 ; 16F2 unclassified
    .byte $01, $04, $A5, $B4, $00, $05 ; 16FA unclassified
