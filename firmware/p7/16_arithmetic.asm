; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Signed arithmetic and decimal digit alignment
; =============================================

.org $1600

; catalog-library-04 · from $15B6 to RET $16DB · ACC $00 → $00
arithmetic_set_bits_08_in_a1:
    CALL set_bits_08_in_a1    ; 1600 ПВ

; observed · Probe 9*3
; Recorded calls · read before write A3, B1, B2, B3
multiply_path:
    CALL prompts_math_add_b3  ; 1602 ПВ
    CALL load_b1_into_a0      ; 1604 ПВ
    ADD B3                    ; 1606 +В
    ADD B2                    ; 1607 +В
    ADDK.ST 1                 ; 1608 +К↑
    CALL begin_short_clear    ; 1609 ПВ
    ADD A0                    ; 160B +А
    ST A1                     ; 160C ↑А
    ORI $10                   ; 160D ∨
    ST A2                     ; 160F ↑А
    CALL copy_via_a0_high_to_via_a2_low ; 1610 ПВ
    ADD B1                    ; 1612 +В
    ST A0                     ; 1613 ↑А
    ORI $06                   ; 1614 ∨
    SUB B1                    ; 1616 −В
    ST A1                     ; 1617 ↑А
    ORI $16                   ; 1618 ∨
    SUB B1                    ; 161A −В
    ST A2                     ; 161B ↑А

.add_a0:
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
    BW1 .add_a0               ; 162E УП1
    JMP check_first_digit     ; 1630 БП

; observed · Flip sign bit of B3 before falling through
; Recorded calls · read before write A3, B1, B2, B3
negate_then_add:
    ADD B3                    ; 1632 +В
    XORI $80                  ; 1633 ДС
    ST B3                     ; 1635 ↑В

; observed · Common addition after sign handling
; Recorded calls · read before write A3, B1, B2, B3
add_path:
    CALL extract_sign         ; 1636 ПВ
    ADD B2                    ; 1638 +В
    SUB B3                    ; 1639 −В
    ST A2                     ; 163A ↑А
    ADD A0                    ; 163B +А
    ST B3                     ; 163C ↑В
    SUB A2                    ; 163D −А
    BW2 .add_b3               ; 163E УП2
    ADD A2                    ; 1640 +А
    ADD A2                    ; 1641 +А
    BW2 .sub_a2               ; 1642 УП2
    ORI $08                   ; 1644 ∨

.st_a1:
    ST A1                     ; 1646 ↑А
    ADD A1                    ; 1647 +А
    ST A0                     ; 1648 ↑А
    SUB.H A2                  ; 1649 −СА
    BW1 .begin_sum_a2_and_a2  ; 164A УП1
    CALL load_08_into_a0      ; 164C ПВ
    SUB.H A1                  ; 164E −СА
    BNW1 finish_arithmetic    ; 164F УП0
    ADD B3                    ; 1651 +В
    ST B4                     ; 1652 ↑В
    JMP finish_arithmetic     ; 1653 БП

.sub_a2:
    SUB A2                    ; 1655 −А
    ST A2                     ; 1656 ↑А
    ADD A2                    ; 1657 +А
    ADD B2                    ; 1658 +В
    ST B2                     ; 1659 ↑В
    JMP .st_a1                ; 165A БП

.begin_sum_a2_and_a2:
    CALL sum_a2_and_a2        ; 165C ПВ
    ADD A0                    ; 165E +А
    ADD.H A2                  ; 165F +СА
    ST A0                     ; 1660 ↑А
    ADD.L A2                  ; 1661 +МА
    ADD.L A2                  ; 1662 +МА
    BNW1 .st_a2               ; 1663 УП0
    CALL copy_high_to_low     ; 1665 ПВ
    JMP .add_a1               ; 1667 БП

.st_a2:
    ST A2                     ; 1669 ↑А
    CALL transfer_between_pages ; 166A ПВ

.st_via_a1:
    ST [A1]                   ; 166C ↑(А)

.add_a1:
    ADD A1                    ; 166D +А
    ADDK.ST 1                 ; 166E +К↑
    ADD A1                    ; 166F +А
    ANDI $07                  ; 1670 ∧
    BNW1 .st_via_a1           ; 1672 УП0

.add_b3:
    ADD B3                    ; 1674 +В
    ADD B4                    ; 1675 +В
    SUBK 1                    ; 1676 −К
    BW2 .sub_b4               ; 1677 УП2
    ORI $08                   ; 1679 ∨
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

.sub_b4:
    SUB B4                    ; 1688 −В
    BW2 .ori_08               ; 1689 УП2
    CALL set_bits_08_in_a1    ; 168B ПВ

.ori_08:
    ORI $08                   ; 168D ∨
    BCDSUB                    ; 168F ЦВЧ
    BW2 .st_b4                ; 1690 УП2
    ST A0                     ; 1692 ↑А
    CALL test_via_a0_w1       ; 1693 ПВ
    ORI sign_bit              ; 1695 ∨

.st_b4:
    ST B4                     ; 1697 ↑В

; observed · Start at digit seven and test the byte addressed by A0
check_first_digit:
    CALL begin_digit_clear    ; 1698 ПВ
    ADD A0                    ; 169A +А
    ST A1                     ; 169B ↑А

.sub_via_a0:
    SUB [A0]                  ; 169C −(А)
    BW2 .add_b2               ; 169D УП2
    ADD.H [A0]                ; 169F +С(А)
    SUBK 1                    ; 16A0 −К
    BW1 .ori_09               ; 16A1 УП1
    ADD B2                    ; 16A3 +В
    SUBK.ST 1                 ; 16A4 −К↑
    CALL copy_via_a0_low_to_via_a1_high ; 16A5 ПВ
    JMP .add_a1               ; 16A7 БП

.add_b2:
    ADD B2                    ; 16A9 +В
    SUBK.ST 2                 ; 16AA −К↑
    ADD A0                    ; 16AB +А
    SUBK.ST 1                 ; 16AC −К↑
    BW2 .sub_via_a0           ; 16AD УП2
    JMP resume_ori_40         ; 16AF БП

.ori_09:
    ORI $09                   ; 16B1 ∨
    ADD A0                    ; 16B3 +А
    BW1 finish_arithmetic     ; 16B4 УП1
    CALL load_via_a0_into_via_a1 ; 16B6 ПВ

.st_via_a1:
    ST [A1]                   ; 16B8 ↑(А)

.add_a1:
    ADD A1                    ; 16B9 +А
    SUBK.ST 1                 ; 16BA −К↑
    BW1 .st_via_a1            ; 16BB УП1

; observed · Shared tail from addition, multiplication and division
; Recorded calls · read before write A3, B1, B2, B4 · changed on return A0, A1, B2
finish_arithmetic:
    SUB.L A3                  ; 16BD −МА
    BW1 .ori_c0               ; 16BE УП1
    CALL load_b1_into_a0      ; 16C0 ПВ

.ori_c0:
    ORI $C0                   ; 16C2 ∨
    ADD B2                    ; 16C4 +В
    ANDI $C0                  ; 16C5 ∧
    ST A1                     ; 16C7 ↑А
    BW1 fail_exponent_overflow ; 16C8 УП1
    ADD A1                    ; 16CA +А
    ADD A1                    ; 16CB +А
    BW2 add_b2                ; 16CC УП2
    CALL begin_digit_clear    ; 16CE ПВ
    CALL fill_digit_group     ; 16D0 ПВ

resume_ori_40:
    ORI $40                   ; 16D2 ∨
    JMP st_b2                 ; 16D4 БП

add_b2:
    ADD B2                    ; 16D6 +В
    ANDI magnitude_mask       ; 16D7 ∧
    ADD B4                    ; 16D9 +В

st_b2:
    ST B2                     ; 16DA ↑В
    RET                       ; 16DB ВВ

; Recorded calls · read before write A4, A7, BD · changed on return A0, A5, A7, B3
previous_program_byte_then_add_a5:
    CALL previous_program_byte ; 16DC ПВ
    ADD A5                    ; 16DE +А
    ST BE                     ; 16DF ↑В
    CALL previous_program_byte ; 16E0 ПВ
    CALL compare_be_with_01   ; 16E2 ПВ
    RET                       ; 16E4 ВВ

; observed · Read two previous bytes and install the new BD:A7
; Recorded calls · read before write A7, BD · changed on return A0, A5, A7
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
; Recorded calls · read before write A7, BD
save_work_position:
    ADD cursor_offset         ; 16F0 +А
    ST [work_low]             ; 16F1 ↑Я
    ADD cursor_page           ; 16F3 +В
    ST [work_page]            ; 16F4 ↑Я
    RET                       ; 16F6 ВВ

; observed · Restore BD:A7 from the saved working pointer
; Recorded calls · changed on return A7, BD
restore_work_position:
    ADD [work_low]            ; 16F7 +Я
    ST cursor_offset          ; 16F9 ↑А
    ADD [work_page]           ; 16FA +Я
    ST cursor_page            ; 16FC ↑В
    RET                       ; 16FD ВВ

fail_exponent_overflow:
    CALL report_exponent_overflow ; 16FE ПВ ?

.org $1700
    .byte $08                 ; 1700 lookup
    .byte $24, $07, $68, $2E, $FE ; 1701 unclassified

; catalog-manual-plot · from $34A5 to RET $1711 · ACC $00 → $00
load_end_marker_into_a1:
    ADD [$06]                 ; 1706 +Я
    ST A1                     ; 1708 ↑А

; Recorded calls · read before write A1 · changed on return A1
arithmetic_subtract_high_a1:
    SUB.H A1                  ; 1709 −СА
    SUB.H A1                  ; 170A −СА
    SUB.H A1                  ; 170B −СА
    SUB.H A1                  ; 170C −СА
    SUB.H A1                  ; 170D −СА
    SUB.H A1                  ; 170E −СА
    ADD A1                    ; 170F +А
    ST A1                     ; 1710 ↑А
    RET                       ; 1711 ВВ

; catalog-library-02 · from $158A to RET $17D4 · ACC $00 → $00
subtract_1_from_b7:
    ADD B7                    ; 1712 +В
    SUBK 1                    ; 1713 −К
    ST A1                     ; 1714 ↑А
    BW2 .add_bb               ; 1715 УП2
    ADD BB                    ; 1717 +В ?
    SUBK.ST 1                 ; 1718 −К↑ ?

.add_bb:
    ADD BB                    ; 1719 +В
    ST [digit_page]           ; 171A ↑Я
    TABLE                     ; 171C ТАБ
    ST A0                     ; 171D ↑А

arithmetic_add_a0:
    ADD A0                    ; 171E +А
    SUBK.ST 1                 ; 171F −К↑

; Recorded calls · read before write A0, A1, B1 · changed on return A0, A1, A2, B3
select_digit_page:
    ADD [digit_page]          ; 1720 +Я
    PAGE                      ; 1722 УСМ
    ADD [A1]                  ; 1723 +(А)
    ST A2                     ; 1724 ↑А
    PAGE                      ; 1725 УСМ
    ADD A2                    ; 1726 +А
    ST [A0]                   ; 1727 ↑(А)
    ADD A1                    ; 1728 +А
    SUBK.ST 1                 ; 1729 −К↑
    BW2 .add_b1               ; 172A УП2
    ADD [digit_page]          ; 172C +Я ?
    SUBK.ST 1                 ; 172E −К↑ ?

.add_b1:
    ADD B1                    ; 172F +В
    SUB A0                    ; 1730 −А
    ANDI $07                  ; 1731 ∧
    BNW1 arithmetic_add_a0    ; 1733 УП0
    ADD A0                    ; 1735 +А
    ADD A0                    ; 1736 +А
    BW1 resume_add_via_a0     ; 1737 УП1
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

; Recorded calls · read before write B1, B2, B3, B4, BF · changed on return A0, A1, A2, B4, B5
load_1_into_b5:
    ADDK 1                    ; 1748 +К

; Recorded calls · read before write B1, B4, BF
arithmetic_store_b5:
    ST B5                     ; 1749 ↑В
    ORI $07                   ; 174A ∨
    SUB B1                    ; 174C −В
    ST A0                     ; 174D ↑А
    ADD [tail_low]            ; 174E +Я
    ST A1                     ; 1750 ↑А
    ADD [tail_high]           ; 1751 +Я
    ST A2                     ; 1753 ↑А

.add_a1:
    ADD A1                    ; 1754 +А
    SUB B4                    ; 1755 −В
    ST A1                     ; 1756 ↑А
    BW2 .add_a0               ; 1757 УП2
    ADD A2                    ; 1759 +А
    SUBK.ST 1                 ; 175A −К↑

.add_a0:
    ADD A0                    ; 175B +А
    SUBK.ST 1                 ; 175C −К↑
    BW1 .add_a1               ; 175D УП1
    ADD BF                    ; 175F +В
    ANDI low_nibble_mask      ; 1760 ∧
    ADD B1                    ; 1762 +В
    ST A0                     ; 1763 ↑А
    SUB B5                    ; 1764 −В
    BNW1 sum_a0_and_a0        ; 1765 УП0

add_a2:
    ADD A2                    ; 1767 +А
    PAGE                      ; 1768 УСМ
    ADD [A1]                  ; 1769 +(А)
    ST B4                     ; 176A ↑В
    PAGE                      ; 176B УСМ
    ADD B4                    ; 176C +В
    ST [A0]                   ; 176D ↑(А)
    ADD A1                    ; 176E +А

addk_st_1:
    ADDK.ST 1                 ; 176F +К↑
    BW2 add                   ; 1770 УП2
    ADD A0                    ; 1772 +А
    ADDK.ST 1                 ; 1773 +К↑
    BNW1 add_a2               ; 1774 УП0
    ADD A0                    ; 1776 +А
    SUBK.ST 1                 ; 1777 −К↑
    SUB [A0]                  ; 1778 −(А)
    BW2 arithmetic_ori_40     ; 1779 УП2
    TABLE                     ; 177B ТАБ
    ADD B1                    ; 177C +В
    ST A0                     ; 177D ↑А

resume_add_via_a0:
    ADD [A0]                  ; 177E +(А)
    JMP resume_st_b3          ; 177F БП

add:
    ADD A2                    ; 1781 +А
    JMP addk_st_1             ; 1782 БП

sum_a0_and_a0:
    ADD A0                    ; 1784 +А
    ADD A0                    ; 1785 +А
    BW1 .add_b3               ; 1786 УП1
    ADD B2                    ; 1788 +В
    SUB B3                    ; 1789 −В

.add_b3:
    ADD B3                    ; 178A +В
    SUB [A0]                  ; 178B −(А)

; observed · Copy a digit byte through B4 to A2:A1. The assignment path writes five bytes for А00.
copy_numeric_result_byte:
    ADD [A0]                  ; 178C +(А)
    ST B4                     ; 178D ↑В
    ADD A2                    ; 178E +А
    PAGE                      ; 178F УСМ
    ADD B4                    ; 1790 +В
    ST [A1]                   ; 1791 ↑(А)
    PAGE                      ; 1792 УСМ
    ADD A1                    ; 1793 +А

; observed · Increment through the register latch and test W2
increment_and_check_carry:
    ADDK.ST 1                 ; 1794 +К↑
    BW2 resume_add_a2         ; 1795 УП2
    ADD A0                    ; 1797 +А
    ADDK.ST 1                 ; 1798 +К↑
    ADD A0                    ; 1799 +А
    ANDI $07                  ; 179A ∧
    BNW1 copy_numeric_result_byte ; 179C УП0
    ST [expression_cell]      ; 179E ↑Я
    RET                       ; 17A0 ВВ

resume_add_a2:
    ADD A2                    ; 17A1 +А
    JMP increment_and_check_carry ; 17A2 БП

; Recorded calls · read before write B1 · changed on return A0
load_b1_into_a0:
    ADD B1                    ; 17A4 +В
    ST A0                     ; 17A5 ↑А
    ADDI $0B                  ; 17A6 +С
    ADD.H [A0]                ; 17A8 +С(А)
    BNW1 fill_digit_group     ; 17A9 УП0

.add_a0:
    ADD A0                    ; 17AB +А
    ADDK.ST 1                 ; 17AC +К↑
    ADD A0                    ; 17AD +А
    ADD A0                    ; 17AE +А
    BW1 increment_b2          ; 17AF УП1
    ORI $67                   ; 17B1 ∨
    ADD [A0]                  ; 17B3 +(А)
    BW2 .add_a0               ; 17B4 УП2
    BNW1 .addk_1              ; 17B6 УП0
    ORI $06                   ; 17B8 ∨

.addk_1:
    ADDK 1                    ; 17BA +К
    ADD [A0]                  ; 17BB +(А)
    JMP fill_digit_group      ; 17BC БП

; observed · Load $40 into B3 and fill the group starting at offset fifteen
; Recorded calls · changed on return A0, B3
initialize_long_group:
    CALL begin_long_clear     ; 17BE ПВ

arithmetic_ori_40:
    ORI $40                   ; 17C0 ∨

resume_st_b3:
    ST B3                     ; 17C2 ↑В
    JMP fill_digit_group      ; 17C3 БП

increment_b2:
    ADD B2                    ; 17C5 +В ?
    ADDK.ST 1                 ; 17C6 +К↑ ?
    ADD A0                    ; 17C7 +А ?
    SUBK.ST 1                 ; 17C8 −К↑ ?

; Recorded calls · read before write A0 · changed on return A0
set_bits_10_in_via_a0:
    ORI $10                   ; 17C9 ∨

; observed · Store through A0 and walk down to the eight-byte boundary
; Recorded calls · read before write A0 · changed on return A0
fill_digit_group:
    ST [A0]                   ; 17CB ↑(А)

; observed · Decrement A0 and test the next group boundary
; Recorded calls · read before write A0 · changed on return A0
step_digit_group:
    ADD A0                    ; 17CC +А
    SUBK.ST 1                 ; 17CD −К↑
    ADD A0                    ; 17CE +А
    ADDK 1                    ; 17CF +К
    ANDI $07                  ; 17D0 ∧
    BNW1 fill_digit_group     ; 17D2 УП0
    RET                       ; 17D4 ВВ

; observed · Fill spaces then save B2 as the editor bound
; Recorded calls · read before write A3
blank_editor_and_set_bound:
    CALL fill_editor_with_spaces ; 17D5 ПВ
    CALL convert_line_number  ; 17D7 ПВ
    ADD B2                    ; 17D9 +В
    ST [editor_boundary]      ; 17DA ↑Я
    ST B2                     ; 17DC ↑В
    CALL program_add_position_low ; 17DD ПВ
    ADD A1                    ; 17DF +А
    ADDK 1                    ; 17E0 +К
    ST B2                     ; 17E1 ↑В
    RET                       ; 17E2 ВВ

; Recorded calls · read before write B2 · changed on return A1, A2, A3, A5, B4
prepare_column_limit:
    CALL set_column_limit     ; 17E3 ПВ
    ST A1                     ; 17E5 ↑А

.add_a1:
    ADD A1                    ; 17E6 +А
    SUBK.ST 1                 ; 17E7 −К↑
    ADD B2                    ; 17E8 +В
    SUB A1                    ; 17E9 −А
    BW2 .done                 ; 17EA УП2
    CALL read_editor_byte     ; 17EC ПВ
    CALL emit_character       ; 17EE ПВ
    JMP .add_a1               ; 17F0 БП

.done:
    RET                       ; 17F2 ВВ

; Static call candidate. Bank selection and return path need a trace.
arithmetic_add_1:
    ADDK 1                    ; 17F3 +К ?

; inferred · Enter one increment before next_program_position
advance_cursor_twice:
    ADDK 1                    ; 17F4 +К ?

; observed · Advance BD:A7 with carry
; Recorded calls · read before write A7 · changed on return A7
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
