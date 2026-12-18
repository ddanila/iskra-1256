; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Startup and translation table selection
; =======================================

; Focus · Startup · Follow the keyboard exchange and clearing of boot state.
.org $1600

; observed · Send character three then read the keyboard
boot_keyboard_exchange:
    ADDK 3                    ; 1600 +К
    CALL output_control_or_character ; 1601 ПВ
    CALL read_keyboard        ; 1603 ПВ
    ST B0                     ; 1605 ↑В
    RET                       ; 1606 ВВ

; observed · Clear B0 and cells $62 and $5A
clear_boot_state:
    ST B0                     ; 1607 ↑В
    ST [printer_echo]         ; 1608 ↑Я
    ST [editor_switch]        ; 160A ↑Я
    RET                       ; 160C ВВ

; Observed from $10FB. See cold-record.
emit_newline_and_token:
    ADDK 3                    ; 160D +К
    CALL output_control_or_character ; 160E ПВ
    ADD BF                    ; 1610 +В
    CALL select_diagnostic_token ; 1611 ПВ
    ST A3                     ; 1613 ↑А
    ADDI $08                  ; 1614 +С
    XCHG                      ; 1616 Обмен
    ST B0                     ; 1617 ↑В
    IO                        ; 1618 Вызов
    ST B0                     ; 1619 ↑В
    DISPATCH $15              ; 161A ПК
    .byte lo(check_input_control) ; 161C dispatch offset from $161A

; observed · Advance pointer two by three and copy it to pointer ten
advance_and_copy_pointer_two:
    ADDI $23                  ; 161D +С
    BANK                      ; 161F УСП
    CALL advance_pointer_by_digit ; 1620 ПВ
    ADDI $2A                  ; 1622 +С
    BANK                      ; 1624 УСП
    CALL copy_pointer         ; 1625 ПВ
    RET                       ; 1627 ВВ
    .byte $89, $21, $8A, $81, $07, $DB, $82 ; 1628 lookup

; observed · Retreat pointer six by two and save $47 at $51
retreat_and_save_current:
    ADDI $62                  ; 162F +С
    BANK                      ; 1631 УСП
    CALL retreat_pointer_by_digit ; 1632 ПВ
    ADD [current_byte]        ; 1634 +Я
    ST [execution_mode]       ; 1636 ↑Я
    RET                       ; 1638 ВВ

; observed · Use packed selector $37
copy_pointer_three_to_seven:
    ADDI $37                  ; 1639 +С
    BANK                      ; 163B УСП
    CALL copy_pointer         ; 163C ПВ
    RET                       ; 163E ВВ
    .byte $38                 ; 163F unclassified

; observed · Boot dispatch destination calls 1607
boot_entry:
    CALL clear_boot_state     ; 1640 ПВ
    CALL boot_keyboard_exchange ; 1642 ПВ

; observed · Slot $1646 selects $235C
select_boot_workspace:
    DISPATCH $23              ; 1644 ПК
    .byte lo(set_pair_to_a8_with_82) ; 1646 dispatch offset

; observed · Read low offset $69 into B0 and select the ROM page from $68
; ROM address = $1600 + 256 × RAM[$68] + RAM[$69]. The byte returns in ACC.
; Page selector zero reads this very page through $16C6. Selectors one to nine reach pages $17–1F.
fetch_translation_table:
    ADD [pointer_1_low]       ; 1647 +Я
    ST B0                     ; 1649 ↑В
    ADD [pointer_1_high]      ; 164A +Я
    DISPATCH $16              ; 164C ПК
    .byte lo(select_translation_table_0) ; 164E dispatch offset
    .byte lo(select_algol_first_grammar) ; 164F dispatch offset
    .byte lo(select_algol_second_grammar) ; 1650 dispatch offset
    .byte lo(select_algol_third_grammar) ; 1651 dispatch offset
    .byte lo(select_translation_table_4) ; 1652 dispatch offset
    .byte lo(select_translation_table_5) ; 1653 dispatch offset
    .byte lo(select_fortran_grammar) ; 1654 dispatch offset
    .byte lo(select_translation_table_7) ; 1655 dispatch offset
    .byte lo(select_translation_table_8) ; 1656 dispatch offset
    .byte lo(select_translation_table_9) ; 1657 dispatch offset

; observed · Fetch translation table 0 at the offset in B0
select_translation_table_0:
    ADD B0                    ; 1658 +В
    CALL read_translation_table_0 ; 1659 ПВ
    RET                       ; 165B ВВ

; observed · Fetch translation table 1 at the offset in B0
select_algol_first_grammar:
    ADD B0                    ; 165C +В
    CALL read_algol_first_grammar ; 165D ПВ
    RET                       ; 165F ВВ

; observed · Fetch translation table 2 at the offset in B0
select_algol_second_grammar:
    ADD B0                    ; 1660 +В
    CALL read_algol_second_grammar ; 1661 ПВ
    RET                       ; 1663 ВВ

; observed · Fetch translation table 3 at the offset in B0
select_algol_third_grammar:
    ADD B0                    ; 1664 +В
    CALL read_algol_third_grammar ; 1665 ПВ
    RET                       ; 1667 ВВ

; observed · Fetch translation table 4 at the offset in B0
select_translation_table_4:
    ADD B0                    ; 1668 +В
    CALL read_translation_table_4 ; 1669 ПВ
    RET                       ; 166B ВВ

; observed · Fetch translation table 5 at the offset in B0
select_translation_table_5:
    ADD B0                    ; 166C +В
    CALL read_translation_table_5 ; 166D ПВ
    RET                       ; 166F ВВ

; observed · Fetch translation table 6 at the offset in B0
select_fortran_grammar:
    ADD B0                    ; 1670 +В
    CALL read_fortran_grammar ; 1671 ПВ
    RET                       ; 1673 ВВ

; observed · Fetch translation table 7 at the offset in B0
select_translation_table_7:
    ADD B0                    ; 1674 +В
    CALL read_translation_table_7 ; 1675 ПВ
    RET                       ; 1677 ВВ

; observed · Fetch translation table 8 at the offset in B0
select_translation_table_8:
    ADD B0                    ; 1678 +В
    CALL read_translation_table_8 ; 1679 ПВ
    RET                       ; 167B ВВ

; observed · Fetch translation table 9 at the offset in B0
select_translation_table_9:
    ADD B0                    ; 167C +В
    CALL read_translation_table_9 ; 167D ПВ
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
    .byte $F9                 ; 16A0 lookup via $16C6
    .byte $88, $00            ; 16A1 lookup
    .byte $C8                 ; 16A3 lookup via $16C6
    .byte $84, $24, $82, $E0, $91, $80, $05, $96 ; 16A4 lookup
    .byte $81, $A0, $83, $09, $2B, $B2 ; 16AC lookup
    .byte $08                 ; 16B2 lookup via $16C6
    .byte $3A, $84, $E1, $83, $01, $0C, $81, $00 ; 16B3 lookup
    .byte $C1, $84, $01, $35, $A8, $82, $EC, $01 ; 16BB lookup
    .byte $71                 ; 16C3 lookup via $16C6
    .byte $3B, $82            ; 16C4 lookup

; observed · Read the indexed byte on ROM page $16
read_translation_table_0:
    TABLE                     ; 16C6 ТАБ
    RET                       ; 16C7 ВВ
    .byte $F8, $B6, $05, $00, $F2, $81, $F9, $B6 ; 16C8 lookup via $16C6
    .byte $04, $00, $F2, $81  ; 16D0 lookup via $16C6
    .byte $91, $00, $00, $E4  ; 16D4 unclassified
    .byte $08, $C6, $B2, $06, $B0, $00, $02, $07 ; 16D8 unclassified
    .byte $B1, $04, $3B, $82  ; 16E0 unclassified
    .byte $91, $04, $91, $05, $B6, $05, $85, $01 ; 16E4 lookup
    .byte $A2, $B6, $04, $86, $F7, $82 ; 16EC lookup
    .byte $08, $C6, $B2, $06, $A3, $B0, $00, $A7 ; 16F2 lookup via $16C6
    .byte $01, $04, $A5, $B4, $00, $05 ; 16FA lookup via $16C6
