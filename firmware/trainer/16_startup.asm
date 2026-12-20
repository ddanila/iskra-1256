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

; Entry · From $10FB via $10FD in П10, emit control three and announce BF ($10 TAPE or $11 RECORD). Clear the offline flag A3. Put eight on OUT, select it with command zero, save the reply in B0 and dispatch with ACC zero to $1500.
select_tape_device:
    ADDK 3                    ; 160D +К
    CALL output_control_or_character ; 160E ПВ
    ADD tape_command          ; 1610 +В
    CALL select_diagnostic_token ; 1611 ПВ
    ST tape_offline           ; 1613 ↑А
    ADDI tape_device          ; 1614 +С
    XCHG                      ; 1616 Обмен
    ST B0                     ; 1617 ↑В
    IO                        ; 1618 Вызов
    ST B0                     ; 1619 ↑В
    DISPATCH $15              ; 161A ПК
    .byte lo(route_tape_command) ; 161C dispatch offset from $161A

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
    grammar_action $0A        ; 162A descriptor · format-hollerith
    grammar_action $01        ; 162B descriptor · format-hollerith
    grammar_call $1DDB        ; 162C lookup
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
    .byte $38                 ; 163F grammar option via $16C6 after the $1687 call

; In operand-name the skip following $163F reads heads through $167F
; with the same TABLE at $16C6. Head $16 skips a second byte at
; $1640 and $1642. Follow the first ordinary record at $1680.
; Contract · At power on in bank zero call $1607 to clear state
;   then $1600 to clear the display and sample the keyboard. B0 holds
;   the reply. Dispatch through $1646 switches to bank one at $235C.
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
; Contract · On page zero $68 selects a grammar page and $69 its offset. One of ten TABLE readers returns the requested byte in ACC. The cursor is unchanged, so an operand needs a separate increment before fetching.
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
    grammar_argument $01, $00 ; 1680 lookup
    grammar_argument_depth $00, $00 ; 1682 lookup
    grammar_call $1688        ; 1684 lookup
    grammar_argument_depth $01, $00 ; 1686 lookup · entering at $1687 takes $00 $3F as a call to $163F
    grammar_option $3F        ; 1688 lookup · also the offset when the cursor starts one byte earlier
; At power on, ? selects action zero at $2521. The polling loop at
; $2529 stays in the keyboard test even when the next key is DISPLAY.
    grammar_argument $00, $00 ; 1689 instant-pad
    .byte $81                 ; 168B lookup
    grammar_option $E7        ; 168C lookup
; The ВЫВОД( key includes the opening parenthesis. The closing one
; selects the $2D02 action that appends the missing dollar sign.
    grammar_call $1B69        ; 168D immediate output list
    grammar_option $29        ; 168F right parenthesis
    grammar_argument_depth $04, $0F ; 1690 instant-print-sum
    grammar_action $01        ; 1692 resume at the outer grammar
    grammar_argument_depth $00, $00 ; 1693 lookup
    grammar_call $16A7        ; 1695 lookup
    grammar_option $24        ; 1697 lookup
    grammar_argument_depth $01, $05 ; 1698 lookup
    grammar_action $03        ; 169A lookup
    grammar_argument $01, $80 ; 169B lookup
    grammar_action $07        ; 169D lookup
    grammar_action $00        ; 169E lookup
    .byte $F4                 ; 169F lookup
    .byte $F9                 ; 16A0 lookup via $16C6
    grammar_action $08        ; 16A1 lookup
    grammar_call $16C8        ; 16A2 lookup
    grammar_action $04        ; 16A4 lookup
    grammar_option $24        ; 16A5 lookup
    grammar_action $02        ; 16A6 lookup
    grammar_option $E0        ; 16A7 lookup
    grammar_argument $01, $80 ; 16A8 lookup
    grammar_call $1B96        ; 16AA lookup
    grammar_action $01        ; 16AC lookup
    grammar_depth $00         ; 16AD lookup
    grammar_action $03        ; 16AE lookup
    grammar_call $1F2B        ; 16AF lookup
    grammar_argument_depth $02, $08 ; 16B1 descriptor · recall-and-delete
    grammar_option $3A        ; 16B3 descriptor · recall-and-delete
    .byte $84                 ; 16B4 lookup
    grammar_option $E1        ; 16B5 lookup
    grammar_action $03        ; 16B6 lookup
    grammar_call $170C        ; 16B7 lookup
    .byte $81                 ; 16B9 lookup
    grammar_call $16C1        ; 16BA lookup
    .byte $84                 ; 16BC lookup
    grammar_call $1735        ; 16BD lookup
    grammar_depth $08         ; 16BF lookup
    grammar_action $02        ; 16C0 lookup
    grammar_option $EC        ; 16C1 lookup
    grammar_call $1771        ; 16C2 descriptor · edit-comment · COMMENT path
    grammar_option $3B        ; 16C4 descriptor · edit-comment
    grammar_action $02        ; 16C5 descriptor · edit-comment

; observed · Read the indexed byte on ROM page $16
read_translation_table_0:
    TABLE                     ; 16C6 ТАБ
    RET                       ; 16C7 ВВ
    grammar_option $F8        ; 16C8 lookup via $16C6
    grammar_argument_depth $06, $05 ; 16C9 descriptor · shared-row
    grammar_call $16F2        ; 16CB descriptor · shared-row
    grammar_action $01        ; 16CD descriptor · shared-row
    grammar_option $F9        ; 16CE lookup via $16C6
    grammar_argument_depth $06, $04 ; 16CF lookup via $16C6
    grammar_call $16F2        ; 16D1 lookup via $16C6
    grammar_action $01        ; 16D3 lookup via $16C6
    grammar_argument $01, $00 ; 16D4 descriptor · real-function · argument after REAL FUNCTION
    grammar_call $16E4        ; 16D6 descriptor · real-function · after typed heading
    .byte $08, $C6, $B2, $06, $B0, $00, $02, $07 ; 16D8 unclassified
    .byte $B1, $04, $3B, $82  ; 16E0 unclassified
    grammar_argument $01, $04 ; 16E4 lookup
    grammar_argument $01, $05 ; 16E6 lookup
    grammar_argument_depth $06, $05 ; 16E8 lookup
    grammar_action $05        ; 16EA lookup
    grammar_call $17A2        ; 16EB lookup
    grammar_argument_depth $06, $04 ; 16ED lookup
    grammar_action $06        ; 16EF lookup
    grammar_option $F7        ; 16F0 lookup
    grammar_action $02        ; 16F1 descriptor · a-syntax-4
    grammar_call $1EC6        ; 16F2 lookup via $16C6
    grammar_argument_depth $02, $06 ; 16F4 lookup via $16C6
    grammar_depth $03         ; 16F6 lookup via $16C6
    grammar_argument_depth $00, $00 ; 16F7 lookup via $16C6
    grammar_depth $07         ; 16F9 lookup via $16C6
    grammar_call $1704        ; 16FA lookup via $16C6
    grammar_depth $05         ; 16FC lookup via $16C6
    grammar_argument_depth $04, $00 ; 16FD lookup via $16C6
    grammar_call $1B96        ; 16FF lookup via $16C6 and $1744 · offset at $1700
