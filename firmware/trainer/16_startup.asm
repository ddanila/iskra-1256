; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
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
; Contract · With ACC zero, pass $37 to $20A2 in bank one.
;   Read pointer three at $6C and $6D, copy to seven at $74 and
;   $75. A1 and A0 finish at $6D and $75. Return with ACC and PAGE
;   zero in bank zero. The alternative below omits the bias.
copy_pointer_three_to_seven:
    ADDI $37                  ; 1639 +С
; Contract · After p12-grammar-quote-flip, $165F supplies $3B as
;   the offset here. With ACC zero both indices are zero. Copy
;   $66 and $67 to themselves and return zero via $163E. This
;   happens for offsets $FE and $FF without a TABLE instruction.
;   In p12-grammar-width-flip, $16C6 instead reads $31 here.
copy_grammar_stack_pointer_to_itself:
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
    .byte lo(reset_program_cursors) ; 1646 dispatch offset

; observed · Read low offset $69 into B0 and select the ROM page from $68
; ROM address = $1600 + 256 × RAM[$68] + RAM[$69]. The byte returns in ACC.
; Page selector zero reads this very page through $16C6. Selectors one to nine reach pages $17–1F.
; Contract · In bank zero with ACC zero, read $68 and $69 directly.
;   $68 selects a grammar page and $69 its offset in B0. For selectors 0…9 a TABLE
;   reader returns the requested byte in ACC with both flags
;   clear. The cursor is unchanged. Advance it separately to
;   fetch an operand. The switch has no upper bound check.
;   $0E takes $80 from $165C and reaches the startup grammar
;   as code. $11 takes $3B from $165F and copies pointer zero.
;   Both require changed payloads in the recordings below.
fetch_translation_table:
    ADD [pointer_1_low]       ; 1647 +Я
    ST B0                     ; 1649 ↑В
    ADD [pointer_1_high]      ; 164A +Я
    DISPATCH $16              ; 164C ПК
    .byte lo(select_unit_grammar) ; 164E dispatch offset
    .byte lo(select_block_grammar) ; 164F dispatch offset
    .byte lo(select_parameter_grammar) ; 1650 dispatch offset
    .byte lo(select_conditional_grammar) ; 1651 dispatch offset
    .byte lo(select_expression_grammar) ; 1652 dispatch offset
    .byte lo(select_storage_grammar) ; 1653 dispatch offset
    .byte lo(select_initializer_grammar) ; 1654 dispatch offset
    .byte lo(select_transfer_grammar) ; 1655 dispatch offset
    .byte lo(select_io_list_grammar) ; 1656 dispatch offset
    .byte lo(select_character_grammar) ; 1657 dispatch offset

; observed · Use B0 to select a byte on page $16 for program and unit headings
; Contract · $164C selects this path for program and unit headings.
;   With zero ACC and B0 holding the offset, call $16C6 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_unit_grammar:
    ADD B0                    ; 1658 +В
    CALL read_unit_grammar    ; 1659 ПВ
    RET                       ; 165B ВВ

; observed · Use B0 to select a byte on page $17 for ALGOL blocks and declarations
; Contract · $164C selects this path for ALGOL blocks and declarations.
;   With zero ACC and B0 holding the offset, call $1744 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_block_grammar:
    ADD B0                    ; 165C +В · also the $80 offset for $164C with selector $0E
    CALL read_block_grammar   ; 165D ПВ
    RET                       ; 165F ВВ · also the $3B offset for $164C with selector $11

; observed · Use B0 to select a byte on page $18 for ALGOL parameters and statements
; Contract · $164C selects this path for ALGOL parameters and statements.
;   With zero ACC and B0 holding the offset, call $183A in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_parameter_grammar:
    ADD B0                    ; 1660 +В
    CALL read_parameter_grammar ; 1661 ПВ
    RET                       ; 1663 ВВ

; observed · Use B0 to select a byte on page $19 for control and Boolean expressions
; Contract · $164C selects this path for control and Boolean expressions.
;   With zero ACC and B0 holding the offset, call $192F in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_conditional_grammar:
    ADD B0                    ; 1664 +В
    CALL read_conditional_grammar ; 1665 ПВ
    RET                       ; 1667 ВВ

; observed · Use B0 to select a byte on page $1A for shared expressions
; Contract · $164C selects this path for shared expressions.
;   With zero ACC and B0 holding the offset, call $1AC5 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_expression_grammar:
    ADD B0                    ; 1668 +В
    CALL read_expression_grammar ; 1669 ПВ
    RET                       ; 166B ВВ

; observed · Use B0 to select a byte on page $1B for output and FORTRAN storage declarations
; Contract · $164C selects this path for output and FORTRAN storage declarations.
;   With zero ACC and B0 holding the offset, call $1BDD in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_storage_grammar:
    ADD B0                    ; 166C +В
    CALL read_storage_grammar ; 166D ПВ
    RET                       ; 166F ВВ

; observed · Use B0 to select a byte on page $1C for initializers and FORTRAN statements
; Contract · $164C selects this path for initializers and FORTRAN statements.
;   With zero ACC and B0 holding the offset, call $1CA3 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_initializer_grammar:
    ADD B0                    ; 1670 +В
    CALL read_initializer_grammar ; 1671 ПВ
    RET                       ; 1673 ВВ

; observed · Use B0 to select a byte on page $1D for FORTRAN transfers and I/O
; Contract · $164C selects this path for FORTRAN transfers and I/O.
;   With zero ACC and B0 holding the offset, call $1D20 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_transfer_grammar:
    ADD B0                    ; 1674 +В
    CALL read_transfer_grammar ; 1675 ПВ
    RET                       ; 1677 ВВ

; observed · Use B0 to select a byte on page $1E for I/O lists and shared names
; Contract · $164C selects this path for I/O lists and shared names.
;   With zero ACC and B0 holding the offset, call $1E5E in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_io_list_grammar:
    ADD B0                    ; 1678 +В
    CALL read_io_list_grammar ; 1679 ПВ
    RET                       ; 167B ВВ

; observed · Use B0 to select a byte on page $1F for character ranges
; Contract · $164C selects this path for character ranges.
;   With zero ACC and B0 holding the offset, call $1F34 in П10.
;   Both returns keep the byte in ACC. Adding B0 to zero clears both flags.
select_character_grammar:
    ADD B0                    ; 167C +В
    CALL read_character_grammar ; 167D ПВ
    RET                       ; 167F ВВ

; The ordinary decoder reads three records here. Each crosses
; an instruction boundary. Check these addresses in both views.
; $1680 grammar_argument $01, $00
; $1682 grammar_argument_depth $00, $00
; $1684 grammar_call $1688
;
; Contract · Only p12-grammar-rank-flip enters here as code.
;   A skipped return has restored $0E0A from $0FED and $0FEE.
;   $200C advanced the low byte. $164C took the $80 from $165C,
;   clearing ACC. With A1 = $69, A2 = $68 and bank zero, enter
;   the packer below its first load. It changes A2 to $56.
;   Call the startup vector and send $03 to device five. The
;   next keyboard wait occurs inside the exchange at $1603.
;   No return to $1685 has been observed.
restart_from_grammar_bytes:
    ADD.L A1                  ; 1680 +МА · descriptor and low digit of the pointer address
    CALL pack_exponent_digits.merge_addend ; 1681 ПВ · argument and depth descriptor
    CALL power_on             ; 1683 ПВ · depth argument and grammar page
    .byte lo($1688)           ; 1685 offset read on the ordinary call at $1684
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
; In p12-pause-finish-skip the cursor moved back to $169A.
; A failed range test leaves $36 set on reaching the $87 here.
; The skip path reads $23B4 and discards the next argument.
    grammar_action $07        ; 169D save an alternative on a match
    grammar_action $00        ; 169E compare the key with a range
    .byte $F4, $F9            ; 169F lower and upper bounds · $2697 and $26B6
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
; Immediately after BEGIN, try a separate procedure heading. Only a
; matched КОД and semicolon reach $16B9. Otherwise try COMMENT and
; the ordinary block grammar. Compare bridge-af-real and bridge-af-late.
    grammar_call $170C        ; 16B7 lookup
    grammar_action $01        ; 16B9 descriptor · bridge-af-real
    grammar_call $16C1        ; 16BA lookup
    .byte $84                 ; 16BC lookup
    grammar_call $1735        ; 16BD lookup
    grammar_depth $08         ; 16BF lookup
    grammar_action $02        ; 16C0 lookup
    grammar_option $EC        ; 16C1 lookup
    grammar_call $1771        ; 16C2 descriptor · edit-comment · COMMENT path
    grammar_option $3B        ; 16C4 descriptor · edit-comment
    grammar_action $02        ; 16C5 descriptor · edit-comment

; observed · Read a byte for program and unit headings at the offset in ACC
; Contract · With ACC holding the offset into page $16,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the separate ALGOL body at $16D8 in bridge-fa-value.
read_unit_grammar:
    TABLE                     ; 16C6 ТАБ
    RET                       ; 16C7 ВВ
; After the unit separator, $F8 and $F9 select SUBROUTINE and FUNCTION.
; The alternative at $16D4 can accept an ALGOL procedure even when
; the main program used FORTRAN. The separator returns to $16A5.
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
; Read the name, enter the definition with selector six, then parse
; the formals and body through $1807. Match the final semicolon.
    grammar_call $1EC6        ; 16D8 descriptor · bridge-fa-value
    grammar_argument_depth $02, $06 ; 16DA descriptor · bridge-fa-value
    grammar_argument_depth $00, $00 ; 16DC descriptor · bridge-fa-value
    grammar_call $1807        ; 16DE descriptor · bridge-fa-value
    grammar_argument_depth $01, $04 ; 16E0 descriptor · bridge-fa-value
    grammar_option $3B        ; 16E2 descriptor · bridge-fa-value
    grammar_action $02        ; 16E3 descriptor · bridge-fa-value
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
