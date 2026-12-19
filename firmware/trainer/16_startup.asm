; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Startup and translation table selection
; =======================================

; Focus · Startup · Follow the keyboard exchange and clearing of boot state.
.org $1600

; observed · Send character three then read the keyboard
; Contract · ACC and bank zero. Send $03 through $0C59 to clear the CRT, read device 1, save the reply in B0 and return with ACC zero. Power returns to $1644 with B0 zero. S108 returns to $0F02 with the first contact, $4D in reset-read. B1, B4, B5 and the I/O latches are scratch.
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
    grammar_action $09        ; 1628 lookup
    grammar_option $21        ; 1629 lookup
    .byte $8A, $81            ; 162A lookup
    grammar_call $07          ; 162C lookup
    .byte $DB                 ; 162D lookup
    grammar_action $02        ; 162E lookup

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
    grammar_argument $01      ; 1680 lookup
    .byte $00                 ; 1681 lookup
    grammar_argument_depth $00 ; 1682 lookup
    .byte $00                 ; 1683 lookup
    grammar_call $00          ; 1684 lookup
    .byte $88                 ; 1685 lookup
    grammar_argument_depth $01 ; 1686 lookup
    .byte $00                 ; 1687 lookup
    grammar_option $3F        ; 1688 lookup
    .byte $90                 ; 1689 lookup
    .byte $00                 ; 168A unclassified
    .byte $81                 ; 168B lookup
    grammar_option $E7        ; 168C lookup
    .byte $05                 ; 168D lookup
    .byte $69                 ; 168E unclassified
    .byte $29, $B4            ; 168F lookup
    .byte $0F                 ; 1691 unclassified
    .byte $81                 ; 1692 lookup
    grammar_argument_depth $00 ; 1693 lookup
    .byte $00                 ; 1694 lookup
    grammar_call $00          ; 1695 lookup
    .byte $A7                 ; 1696 lookup
    grammar_option $24        ; 1697 lookup
    grammar_argument_depth $01 ; 1698 lookup
    .byte $05                 ; 1699 lookup
    grammar_action $03        ; 169A lookup
    grammar_argument $01      ; 169B lookup
    .byte $80                 ; 169C lookup
    grammar_action $07        ; 169D lookup
    grammar_action $00        ; 169E lookup
    .byte $F4                 ; 169F lookup
    .byte $F9                 ; 16A0 lookup via $16C6
    grammar_action $08        ; 16A1 lookup
    grammar_call $00          ; 16A2 lookup
    .byte $C8                 ; 16A3 lookup via $16C6
    grammar_action $04        ; 16A4 lookup
    grammar_option $24        ; 16A5 lookup
    grammar_action $02        ; 16A6 lookup
    grammar_option $E0        ; 16A7 lookup
    grammar_argument $01      ; 16A8 lookup
    .byte $80                 ; 16A9 lookup
    grammar_call $05          ; 16AA lookup
    .byte $96                 ; 16AB lookup
    grammar_action $01        ; 16AC lookup
    grammar_depth $00         ; 16AD lookup
    grammar_action $03        ; 16AE lookup
    grammar_call $09          ; 16AF lookup
    .byte $2B, $B2            ; 16B0 lookup
    .byte $08                 ; 16B2 lookup via $16C6
    .byte $3A, $84            ; 16B3 lookup
    grammar_option $E1        ; 16B5 lookup
    grammar_action $03        ; 16B6 lookup
    grammar_call $01          ; 16B7 lookup
    .byte $0C, $81            ; 16B8 lookup
    grammar_call $00          ; 16BA lookup
    .byte $C1, $84            ; 16BB lookup
    grammar_call $01          ; 16BD lookup
    .byte $35                 ; 16BE lookup
    grammar_depth $08         ; 16BF lookup
    grammar_action $02        ; 16C0 lookup
    grammar_option $EC        ; 16C1 lookup
    grammar_call $01          ; 16C2 descriptor · edit-comment
    .byte $71                 ; 16C3 $16C2 call · COMMENT path
    grammar_option $3B        ; 16C4 descriptor · edit-comment
    grammar_action $02        ; 16C5 descriptor · edit-comment

; observed · Read the indexed byte on ROM page $16
read_translation_table_0:
    TABLE                     ; 16C6 ТАБ
    RET                       ; 16C7 ВВ
    grammar_option $F8        ; 16C8 lookup via $16C6
    grammar_argument_depth $06 ; 16C9 descriptor · shared-row
    .byte $05                 ; 16CA lookup via $16C6
    grammar_call $00          ; 16CB descriptor · shared-row
    .byte $F2                 ; 16CC lookup via $16C6
    grammar_action $01        ; 16CD descriptor · shared-row
    grammar_option $F9        ; 16CE lookup via $16C6
    grammar_argument_depth $06 ; 16CF lookup via $16C6
    .byte $04                 ; 16D0 lookup via $16C6
    grammar_call $00          ; 16D1 lookup via $16C6
    .byte $F2                 ; 16D2 lookup via $16C6
    grammar_action $01        ; 16D3 lookup via $16C6
    grammar_argument $01      ; 16D4 descriptor · real-function
    .byte $00                 ; 16D5 $16D4 argument after REAL FUNCTION
    grammar_call $00          ; 16D6 descriptor · real-function
    .byte $E4                 ; 16D7 cursor $00:$E4 after typed heading
    .byte $08, $C6, $B2, $06, $B0, $00, $02, $07 ; 16D8 unclassified
    .byte $B1, $04, $3B, $82  ; 16E0 unclassified
    grammar_argument $01      ; 16E4 lookup
    .byte $04                 ; 16E5 lookup
    grammar_argument $01      ; 16E6 lookup
    .byte $05                 ; 16E7 lookup
    grammar_argument_depth $06 ; 16E8 lookup
    .byte $05                 ; 16E9 lookup
    grammar_action $05        ; 16EA lookup
    grammar_call $01          ; 16EB lookup
    .byte $A2                 ; 16EC lookup
    grammar_argument_depth $06 ; 16ED lookup
    .byte $04                 ; 16EE lookup
    grammar_action $06        ; 16EF lookup
    grammar_option $F7        ; 16F0 lookup
    .byte $82                 ; 16F1 lookup
    grammar_call $08          ; 16F2 lookup via $16C6
    .byte $C6                 ; 16F3 lookup via $16C6
    grammar_argument_depth $02 ; 16F4 lookup via $16C6
    .byte $06                 ; 16F5 lookup via $16C6
    grammar_depth $03         ; 16F6 lookup via $16C6
    grammar_argument_depth $00 ; 16F7 lookup via $16C6
    .byte $00                 ; 16F8 lookup via $16C6
    grammar_depth $07         ; 16F9 lookup via $16C6
    grammar_call $01          ; 16FA lookup via $16C6
    .byte $04                 ; 16FB lookup via $16C6
    grammar_depth $05         ; 16FC lookup via $16C6
    grammar_argument_depth $04 ; 16FD lookup via $16C6
    .byte $00                 ; 16FE lookup via $16C6
    grammar_call $05          ; 16FF lookup via $16C6
