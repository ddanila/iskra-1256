; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Signed arithmetic and decimal digit alignment
; =============================================

; Focus · Multiplication · Enter at multiply_path and follow the decimal work area.
.org $1600

; Contract · With ACC and page zero, exchange only the digits. Multiplication combines the signs and exponents symmetrically. Fall through with A0 = $08 and A1 = $10.
exchange_and_multiply:
    CALL exchange_digit_groups; 1600 ПВ

; observed · Probe 9*3
; Contract · Combine the signs in B4. Round the first factor at B1 before
;   adding the two scales and one in B2. Prepare both shifts of the second
;   factor, process the first factor in pairs, units before tens, and put
;   each multiplier digit in B3. Normalize the resulting group. See П10 $0302.
multiply_path:
    CALL combine_operand_signs ; 1602 ПВ
    CALL inspect_leading_digit ; 1604 ПВ
    ADD B3                    ; 1606 +В
    ADD B2                    ; 1607 +В
    ADDK.ST 1                 ; 1608 +К↑
    CALL select_second_group_start ; 1609 ПВ
    ADD A0                    ; 160B +А
    ST A1                     ; 160C ↑А
    ORI $10                   ; 160D ∨
    ST A2                     ; 160F ↑А
; A1 receives the pairs starting at $09. A2 starts with the high
; digit at $08. Division exchanges the two destinations.
    CALL finish_shifted_digit_pair ; 1610 ПВ
    ADD B1                    ; 1612 +В
    ST A0                     ; 1613 ↑А
    ORI $06                   ; 1614 ∨
    SUB B1                    ; 1616 −В
    ST A1                     ; 1617 ↑А
    ORI $16                   ; 1618 ∨
    SUB B1                    ; 161A −В
    ST A2                     ; 161B ↑А

.exchange_low_digits:
    ADD A0                    ; 161C +А
    ADDK.ST 1                 ; 161D +К↑
    ADD.L [A0]                ; 161E +М(А)
    ST B3                     ; 161F ↑В
    ST.L [A0]                 ; 1620 ↑М(А)
    ADD.L [A2]                ; 1621 +М(А)
    CALL begin_bcd_addition   ; 1622 ПВ
    ADD A2                    ; 1624 +А
    SUBK.ST 1                 ; 1625 −К↑
    ADD.H [A0]                ; 1626 +С(А)
    ST B3                     ; 1627 ↑В
    ST.H [A0]                 ; 1628 ↑С(А)
    ADD.H [A2]                ; 1629 +С(А)
    CALL begin_bcd_addition   ; 162A ПВ
    ADD A1                    ; 162C +А
    SUBK.ST 1                 ; 162D −К↑
    BW1 .exchange_low_digits  ; 162E УП1
    JMP check_first_digit     ; 1630 БП

; observed · Flip sign bit of B3 before falling through
toggle_operand_sign:
    ADD B3                    ; 1632 +В
    XORI $80                  ; 1633 ДС
    ST B3                     ; 1635 ↑В

; observed · Common addition after sign handling
add_path:
    CALL extract_sign         ; 1636 ПВ
    ADD B2                    ; 1638 +В
    SUB B3                    ; 1639 −В
    ST A2                     ; 163A ↑А
    ADD A0                    ; 163B +А
    ST B3                     ; 163C ↑В
    SUB A2                    ; 163D −А
    BW2 .choose_sign_path     ; 163E УП2
    ADD A2                    ; 1640 +А
    ADD A2                    ; 1641 +А
    BW2 .adjust_exponent      ; 1642 УП2
    ORI $08                   ; 1644 ∨

.prepare_alignment:
    ST A1                     ; 1646 ↑А
    ADD A1                    ; 1647 +А
    ST A0                     ; 1648 ↑А
    SUB.H A2                  ; 1649 −СА
    BW1 .scale_digit_offset   ; 164A УП1
    CALL transfer_second_digit_group ; 164C ПВ
    SUB.H A1                  ; 164E −СА
    BNW1 finish_arithmetic    ; 164F УП0
    ADD B3                    ; 1651 +В
    ST B4                     ; 1652 ↑В
    JMP finish_arithmetic     ; 1653 БП

.adjust_exponent:
    SUB A2                    ; 1655 −А
    ST A2                     ; 1656 ↑А
    ADD A2                    ; 1657 +А
    ADD B2                    ; 1658 +В
    ST B2                     ; 1659 ↑В
    JMP .prepare_alignment    ; 165A БП

.scale_digit_offset:
    CALL scale_group_index_by_eight ; 165C ПВ
    ADD A0                    ; 165E +А
    ADD.H A2                  ; 165F +СА
    ST A0                     ; 1660 ↑А
    ADD.L A2                  ; 1661 +МА
    ADD.L A2                  ; 1662 +МА
    BNW1 .copy_aligned_group  ; 1663 УП0
    CALL copy_high_to_low     ; 1665 ПВ
    JMP .advance_padding      ; 1667 БП

.copy_aligned_group:
    ST A2                     ; 1669 ↑А
    CALL transfer_between_pages ; 166A ПВ

.pad_group:
    ST [A1]                   ; 166C ↑(А)

.advance_padding:
    ADD A1                    ; 166D +А
    ADDK.ST 1                 ; 166E +К↑
    ADD A1                    ; 166F +А
    ANDI $07                  ; 1670 ∧
    BNW1 .pad_group           ; 1672 УП0

.choose_sign_path:
    ADD B3                    ; 1674 +В
    ADD B4                    ; 1675 +В
    SUBK 1                    ; 1676 −К
    BW2 .compare_signs        ; 1677 УП2
    ORI $08                   ; 1679 ∨
; A carry out of the packed group inserts a leading one and increases the exponent.
    BCDADD                    ; 167B ЦСЛ
    BW2 .begin_initialize_nibble_copy ; 167C УП2
    JMP finish_arithmetic     ; 167E БП

.begin_initialize_nibble_copy:
    CALL initialize_nibble_copy ; 1680 ПВ
    ADDK 1                    ; 1682 +К
    ST.H [A1]                 ; 1683 ↑С(А)
    ADD B2                    ; 1684 +В
    ADDK.ST 1                 ; 1685 +К↑
    JMP finish_arithmetic     ; 1686 БП

.compare_signs:
    SUB B4                    ; 1688 −В
    BW2 .subtract_groups      ; 1689 УП2
    CALL exchange_digit_groups; 168B ПВ

.subtract_groups:
    ORI $08                   ; 168D ∨
    BCDSUB                    ; 168F ЦВЧ
    BW2 .clear_result_group   ; 1690 УП2
    ST A0                     ; 1692 ↑А
    CALL test_via_a0_w1       ; 1693 ПВ
    ORI sign_bit              ; 1695 ∨

.clear_result_group:
    ST B4                     ; 1697 ↑В

; observed · Start at digit seven and test the byte addressed by A0
; Contract · With ACC zero, scan from pair seven. Each empty pair costs two decimal positions in B2. With no pairs left, mark the exponent. Compare trainer $0640.
check_first_digit:
.scope
.reg pair_index, A0
.reg padding_end, A1
.reg exponent, B2
    CALL select_first_digit_group ; 1698 ПВ
    ADD pair_index            ; 169A +А
    ST padding_end            ; 169B ↑А

.test_leading_pair:
    SUB [pair_index]          ; 169C −(А)
    BW2 .skip_zero_pair       ; 169D УП2
    ADD.H [pair_index]        ; 169F +С(А)
    SUBK 1                    ; 16A0 −К
    BW1 .check_group_boundary ; 16A1 УП1
    ADD exponent              ; 16A3 +В
    SUBK.ST 1                 ; 16A4 −К↑
    CALL shift_low_digit_in_place ; 16A5 ПВ
    JMP .retreat_padding      ; 16A7 БП

.skip_zero_pair:
    ADD exponent              ; 16A9 +В
    SUBK.ST 2                 ; 16AA −К↑
    ADD pair_index            ; 16AB +А
    SUBK.ST 1                 ; 16AC −К↑
    BW2 .test_leading_pair    ; 16AD УП2
    JMP mark_exponent         ; 16AF БП

.check_group_boundary:
    ORI $09                   ; 16B1 ∨
    ADD pair_index            ; 16B3 +А
    BW1 finish_arithmetic     ; 16B4 УП1
    CALL copy_digit_backwards ; 16B6 ПВ

.write_and_retreat:
    ST [padding_end]          ; 16B8 ↑(А)

.retreat_padding:
    ADD padding_end           ; 16B9 +А
    SUBK.ST 1                 ; 16BA −К↑
    BW1 .write_and_retreat    ; 16BB УП1
.endscope

; observed · Shared tail from addition, multiplication and division
; Contract · A3.L controls whether to inspect the leading digit before the exponent check.
finish_arithmetic:
    SUB.L A3                  ; 16BD −МА
    BW1 .check_exponent       ; 16BE УП1
    CALL inspect_leading_digit ; 16C0 ПВ

.check_exponent:
    ORI $C0                   ; 16C2 ∨
    ADD B2                    ; 16C4 +В
    ANDI $C0                  ; 16C5 ∧
    ST A1                     ; 16C7 ↑А
    BW1 fail_exponent_overflow ; 16C8 УП1
    ADD A1                    ; 16CA +А
    ADD A1                    ; 16CB +А
    BW2 merge_magnitude_and_sign ; 16CC УП2
    CALL select_first_digit_group ; 16CE ПВ
    CALL fill_digit_group     ; 16D0 ПВ

mark_exponent:
    ORI $40                   ; 16D2 ∨
    JMP store_adjusted_exponent ; 16D4 БП

merge_magnitude_and_sign:
    ADD B2                    ; 16D6 +В
    ANDI magnitude_mask       ; 16D7 ∧
    ADD B4                    ; 16D9 +В

store_adjusted_exponent:
    ST B2                     ; 16DA ↑В
    RET                       ; 16DB ВВ

read_digit_prefix_and_operand:
    CALL previous_program_byte ; 16DC ПВ
    ADD A5                    ; 16DE +А
    ST BE                     ; 16DF ↑В
    CALL previous_program_byte ; 16E0 ПВ
    CALL check_index_prefix_mode ; 16E2 ПВ
    RET                       ; 16E4 ВВ

; observed · Read two previous bytes and install the new BD:A7
load_cursor_from_program:
    CALL previous_program_byte ; 16E5 ПВ
    ADD A5                    ; 16E7 +А
    ST A0                     ; 16E8 ↑А
    CALL previous_program_byte ; 16E9 ПВ
    ADD A5                    ; 16EB +А
    ST BD                     ; 16EC ↑В
    ADD A0                    ; 16ED +А
    ST A7                     ; 16EE ↑А
    RET                       ; 16EF ВВ

; observed · Save BD:A7 at $75:$74
; Contract · Save BD:A7 in work_page and work_low. The matching restore is $16F7.
save_work_position:
    ADD cursor_offset         ; 16F0 +А
    ST [work_low]             ; 16F1 ↑Я
    ADD cursor_page           ; 16F3 +В
    ST [work_page]            ; 16F4 ↑Я
    RET                       ; 16F6 ВВ

; observed · Restore BD:A7 from the saved working pointer
; Contract · Reload BD:A7 from the work position saved by $16F0. No program byte is consumed.
restore_work_position:
    ADD [work_low]            ; 16F7 +Я
    ST cursor_offset          ; 16F9 ↑А
    ADD [work_page]           ; 16FA +Я
    ST cursor_page            ; 16FC ↑В
    RET                       ; 16FD ВВ

fail_exponent_overflow:
    CALL report_exponent_overflow ; 16FE ПВ · p7-495

; Focus · Arithmetic completion · Inspect the end marker and the high digit.
.org $1700
    .byte $08                 ; 1700 lookup
    .byte $24, $07, $68, $2E, $FE ; 1701 unclassified

load_end_marker_into_a1:
    ADD [$06]                 ; 1706 +Я
    ST A1                     ; 1708 ↑А

; Contract · With ACC zero, convert packed A1 to binary. For tens t and units u, 16t + u − 6t = 10t + u. Only A1 and flags change. All nine bytes match trainer $07AA.
unpack_decimal_pair:
.scope
.reg packed_pair, A1
    SUB.H packed_pair         ; 1709 −СА
    SUB.H packed_pair         ; 170A −СА
    SUB.H packed_pair         ; 170B −СА
    SUB.H packed_pair         ; 170C −СА
    SUB.H packed_pair         ; 170D −СА
    SUB.H packed_pair         ; 170E −СА
    ADD packed_pair           ; 170F +А
    ST packed_pair            ; 1710 ↑А
    RET                       ; 1711 ВВ
.endscope

select_preceding_digit_byte:
    ADD B7                    ; 1712 +В
    SUBK 1                    ; 1713 −К
    ST A1                     ; 1714 ↑А
    BW2 .save_source_page     ; 1715 УП2
    ADD BB                    ; 1717 +В ?
    SUBK.ST 1                 ; 1718 −К↑ ?

.save_source_page:
    ADD BB                    ; 1719 +В
    ST [digit_page]           ; 171A ↑Я
    TABLE                     ; 171C ТАБ
    ST A0                     ; 171D ↑А

retreat_digit_destination:
    ADD A0                    ; 171E +А
    SUBK.ST 1                 ; 171F −К↑

copy_digit_from_source_page:
    ADD [digit_page]          ; 1720 +Я
    PAGE                      ; 1722 УСМ
    ADD [A1]                  ; 1723 +(А)
    ST A2                     ; 1724 ↑А
    PAGE                      ; 1725 УСМ
    ADD A2                    ; 1726 +А
    ST [A0]                   ; 1727 ↑(А)
    ADD A1                    ; 1728 +А
    SUBK.ST 1                 ; 1729 −К↑
    BW2 .check_group_end      ; 172A УП2
    ADD [digit_page]          ; 172C +Я ?
    SUBK.ST 1                 ; 172E −К↑ ?

.check_group_end:
    ADD B1                    ; 172F +В
    SUB A0                    ; 1730 −А
    ANDI $07                  ; 1731 ∧
    BNW1 retreat_digit_destination ; 1733 УП0
    ADD A0                    ; 1735 +А
    ADD A0                    ; 1736 +А
    BW1 read_digit_for_group_fill ; 1737 УП1
    ADD [digit_page]          ; 1739 +Я
    PAGE                      ; 173B УСМ
    ADD [A1]                  ; 173C +(А)
    ST A4                     ; 173D ↑А
    ADD A1                    ; 173E +А
    ST B7                     ; 173F ↑В
    ADD [digit_page]          ; 1740 +Я
    ST BB                     ; 1742 ↑В
    PAGE                      ; 1743 УСМ
    ADD [A0]                  ; 1744 +(А)
    ST B2                     ; 1745 ↑В
    JMP fill_digit_group      ; 1746 БП

load_1_into_b5:
    ADDK 1                    ; 1748 +К

position_digits_at_tail:
    ST B5                     ; 1749 ↑В
    ORI $07                   ; 174A ∨
    SUB B1                    ; 174C −В
    ST A0                     ; 174D ↑А
    ADD [tail_low]            ; 174E +Я
    ST A1                     ; 1750 ↑А
    ADD [tail_high]           ; 1751 +Я
    ST A2                     ; 1753 ↑А

.retreat_source:
    ADD A1                    ; 1754 +А
    SUB B4                    ; 1755 −В
    ST A1                     ; 1756 ↑А
    BW2 .retreat_destination  ; 1757 УП2
    ADD A2                    ; 1759 +А
    SUBK.ST 1                 ; 175A −К↑

.retreat_destination:
    ADD A0                    ; 175B +А
    SUBK.ST 1                 ; 175C −К↑
    BW1 .retreat_source       ; 175D УП1
    ADD BF                    ; 175F +В
    ANDI low_nibble_mask      ; 1760 ∧
    ADD B1                    ; 1762 +В
    ST A0                     ; 1763 ↑А
    SUB B5                    ; 1764 −В
    BNW1 sum_a0_and_a0        ; 1765 УП0

fetch_next_paged_digit:
    ADD A2                    ; 1767 +А
    PAGE                      ; 1768 УСМ
    ADD [A1]                  ; 1769 +(А)
    ST B4                     ; 176A ↑В
    PAGE                      ; 176B УСМ
    ADD B4                    ; 176C +В
    ST [A0]                   ; 176D ↑(А)
    ADD A1                    ; 176E +А

advance_paged_digit_source:
    ADDK.ST 1                 ; 176F +К↑
    BW2 carry_digit_source_page ; 1770 УП2
    ADD A0                    ; 1772 +А
    ADDK.ST 1                 ; 1773 +К↑
    BNW1 fetch_next_paged_digit ; 1774 УП0
    ADD A0                    ; 1776 +А
    SUBK.ST 1                 ; 1777 −К↑
    SUB [A0]                  ; 1778 −(А)
    BW2 mark_group_before_fill ; 1779 УП2
    TABLE                     ; 177B ТАБ
    ADD B1                    ; 177C +В
    ST A0                     ; 177D ↑А

read_digit_for_group_fill:
    ADD [A0]                  ; 177E +(А)
    JMP save_group_fill_byte  ; 177F БП

carry_digit_source_page:
    ADD A2                    ; 1781 +А
    JMP advance_paged_digit_source ; 1782 БП

sum_a0_and_a0:
    ADD A0                    ; 1784 +А
    ADD A0                    ; 1785 +А
    BW1 .compare_digit        ; 1786 УП1
    ADD B2                    ; 1788 +В
    SUB B3                    ; 1789 −В

.compare_digit:
    ADD B3                    ; 178A +В
    SUB [A0]                  ; 178B −(А)

; observed · Copy a digit byte through B4 to A2:A1. The assignment path writes five bytes for А00.
; Contract · Store ACC + [A0] modulo 256 through A2:A1. When entered with ACC zero this copies one byte. Advance the destination, reset PAGE to zero and repeat until the source reaches an eight-byte boundary.
copy_numeric_result_byte:
.scope
.reg result_source, A0
.reg result_offset, A1
.reg result_page, A2
.reg result_byte, B4
    ADD [result_source]       ; 178C +(А)
    ST result_byte            ; 178D ↑В
    ADD result_page           ; 178E +А
    PAGE                      ; 178F УСМ
    ADD result_byte           ; 1790 +В
    ST [result_offset]        ; 1791 ↑(А)
    PAGE                      ; 1792 УСМ
    ADD result_offset         ; 1793 +А

; observed · Increment through the register latch and test W2
advance_result_destination:
    ADDK.ST 1                 ; 1794 +К↑
    BW2 carry_result_page     ; 1795 УП2
    ADD result_source         ; 1797 +А
    ADDK.ST 1                 ; 1798 +К↑
    ADD result_source         ; 1799 +А
    ANDI $07                  ; 179A ∧
    BNW1 copy_numeric_result_byte ; 179C УП0
    ST [expression_cell]      ; 179E ↑Я
; Short assignment probes reach this return with result_page:result_offset one byte past the stored value.
    RET                       ; 17A0 ВВ

carry_result_page:
    ADD result_page           ; 17A1 +А
    JMP advance_result_destination ; 17A2 БП
.endscope

; Contract · With ACC zero and B1 at the first discarded pair, copy B1
;   into A0. Eleven plus the high digit sets W1 for five or above. Carry
;   into the next pair or fill from A0 down through the group boundary.
;   Compare П10 $0700. In 3^12, B1 is two at $1604 and three at $16C0.
inspect_leading_digit:
    ADD B1                    ; 17A4 +В
    ST A0                     ; 17A5 ↑А
    ADDI $0B                  ; 17A6 +С
    ADD.H [A0]                ; 17A8 +С(А)
    BNW1 fill_digit_group     ; 17A9 УП0

; Entry · Increment A0. A doubled low digit carrying at $17AF puts the
;   one into the scale instead. Otherwise $67 + pair carries for $99,
;   and W1 alone marks a final nine. Add seven or one to correct the pair
;   and clear all following digits. See П10 $0707 and powerstep-twelve.
.round_pair_up:
    ADD A0                    ; 17AB +А
    ADDK.ST 1                 ; 17AC +К↑
    ADD A0                    ; 17AD +А
    ADD A0                    ; 17AE +А
    BW1 raise_rounded_scale   ; 17AF УП1
    ORI $67                   ; 17B1 ∨
    ADD [A0]                  ; 17B3 +(А)
    BW2 .round_pair_up   ; 17B4 УП2
    BNW1 .add_unit ; 17B6 УП0
    ORI $06                   ; 17B8 ∨

.add_unit:
    ADDK 1                    ; 17BA +К
    ADD [A0]                  ; 17BB +(А)
    JMP fill_digit_group      ; 17BC БП

; observed · Load $40 into B3 and fill the group starting at offset fifteen
initialize_long_group:
    CALL select_long_digit_group ; 17BE ПВ

mark_group_before_fill:
    ORI $40                   ; 17C0 ∨

save_group_fill_byte:
    ST B3                     ; 17C2 ↑В
    JMP fill_digit_group      ; 17C3 БП

; Entry · A0 advanced beyond the leading pair. Increment B2, back up
;   A0, and let the next entry replace the group with a leading one.
raise_rounded_scale:
    ADD B2                    ; 17C5 +В · p7-1357
    ADDK.ST 1                 ; 17C6 +К↑ · p7-1357
    ADD A0                    ; 17C7 +А · p7-1357
    SUBK.ST 1                 ; 17C8 −К↑ · p7-1357

; Contract · With ACC zero and A0 at the leading pair, write $10 followed
;   by zeros down to the group boundary. Return through $17D4.
seed_leading_one:
    ORI $10                   ; 17C9 ∨

; observed · Store through A0 and walk down to the eight-byte boundary
; Contract · Store ACC at [A0], then step down to the eight-byte boundary. Subsequent stores use cleared ACC.
fill_digit_group:
.scope
.reg digit_offset, A0
    ST [digit_offset]         ; 17CB ↑(А)

; observed · Decrement A0 and test the next group boundary
step_digit_group:
    ADD digit_offset          ; 17CC +А
    SUBK.ST 1                 ; 17CD −К↑
    ADD digit_offset          ; 17CE +А
    ADDK 1                    ; 17CF +К
    ANDI $07                  ; 17D0 ∧
    BNW1 fill_digit_group     ; 17D2 УП0
    RET                       ; 17D4 ВВ
.endscope

; observed · Fill spaces then save B2 as the editor bound
blank_editor_and_set_bound:
    CALL fill_editor_with_spaces ; 17D5 ПВ
    CALL convert_line_number  ; 17D7 ПВ
    ADD B2                    ; 17D9 +В
    ST [editor_boundary]      ; 17DA ↑Я
    ST B2                     ; 17DC ↑В
    CALL restore_cursor_for_scan ; 17DD ПВ
    ADD A1                    ; 17DF +А
    ADDK 1                    ; 17E0 +К
    ST B2                     ; 17E1 ↑В
    RET                       ; 17E2 ВВ

; observed · Start at the final column. Read backward through the editor until A1 reaches the B2 bound.
; Contract · Start with the final column in B4. Compare the descending offset in A1 with B2 while emitting the line.
emit_buffered_line:
    CALL set_column_limit     ; 17E3 ПВ
    ST A1                     ; 17E5 ↑А

.emit_next_column:
    ADD A1                    ; 17E6 +А
    SUBK.ST 1                 ; 17E7 −К↑
    ADD B2                    ; 17E8 +В
    SUB A1                    ; 17E9 −А
    BW2 .done                 ; 17EA УП2
    CALL read_editor_byte     ; 17EC ПВ
    CALL emit_character       ; 17EE ПВ
    JMP .emit_next_column     ; 17F0 БП

.done:
    RET                       ; 17F2 ВВ

; Static call candidate. Bank selection and return path need a trace.
advance_cursor_three_bytes:
    ADDK 1                    ; 17F3 +К ?

; inferred · Enter one increment before next_program_position
advance_cursor_twice:
    ADDK 1                    ; 17F4 +К ?

; observed · Advance BD:A7 with carry
; Contract · With ACC zero, advance BD:A7 by one byte and propagate carry into BD.
next_program_position:
    ADDK 1                    ; 17F5 +К
    ADD cursor_offset         ; 17F6 +А
    ST cursor_offset          ; 17F7 ↑А
    BW2 .carry                ; 17F8 УП2
    RET                       ; 17FA ВВ

.carry:
    ADD cursor_page           ; 17FB +В
    ADDK.ST 1                 ; 17FC +К↑
    RET                       ; 17FD ВВ
    .byte $13, $DA            ; 17FE unclassified
