; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1600

; Traced
call_1B06_1600:
    CALL sub_1B06             ; 1600 ПВ

; observed · Probe 9*3
; Traced | reads 19 addresses | writes 11 addresses
multiply_path:
    CALL sub_1C05             ; 1602 ПВ
    CALL sub_17A4             ; 1604 ПВ
    ADD B3                    ; 1606 +В
    ADD B2                    ; 1607 +В
    ADDK.ST 1                 ; 1608 +К↑
    CALL begin_short_clear    ; 1609 ПВ
    ADD A0                    ; 160B +А
    ST A1                     ; 160C ↑А
    ORI $10                   ; 160D ∨
    ST A2                     ; 160F ↑А
    CALL sub_1308             ; 1610 ПВ
    ADD B1                    ; 1612 +В
    ST A0                     ; 1613 ↑А
    ORI $06                   ; 1614 ∨
    SUB B1                    ; 1616 −В
    ST A1                     ; 1617 ↑А
    ORI $16                   ; 1618 ∨
    SUB B1                    ; 161A −В
    ST A2                     ; 161B ↑А

loop_161C:
    ADD A0                    ; 161C +А
    ADDK.ST 1                 ; 161D +К↑
    ADD.L [A0]                ; 161E +М(А)
    ST B3                     ; 161F ↑В
    ST.L [A0]                 ; 1620 ↑М(А)
    ADD.L [A2]                ; 1621 +М(А)
    CALL sub_1340             ; 1622 ПВ
    ADD A2                    ; 1624 +А
    SUBK.ST 1                 ; 1625 −К↑
    ADD.H [A0]                ; 1626 +С(А)
    ST B3                     ; 1627 ↑В
    ST.H [A0]                 ; 1628 ↑С(А)
    ADD.H [A2]                ; 1629 +С(А)
    CALL sub_1340             ; 162A ПВ
    ADD A1                    ; 162C +А
    SUBK.ST 1                 ; 162D −К↑
    BW1 loop_161C             ; 162E УП1
    JMP call_1C20_1698        ; 1630 БП

; observed · Flip sign bit of B3 before falling through
; Traced | reads $23 | writes $23
negate_then_add:
    ADD B3                    ; 1632 +В
    XORI $80                  ; 1633 ДС
    ST B3                     ; 1635 ↑В

; observed · Common addition after sign handling
; Traced | reads 22 addresses | writes 19 addresses
add_path:
    CALL extract_sign         ; 1636 ПВ
    ADD B2                    ; 1638 +В
    SUB B3                    ; 1639 −В
    ST A2                     ; 163A ↑А
    ADD A0                    ; 163B +А
    ST B3                     ; 163C ↑В
    SUB A2                    ; 163D −А
    BW2 branch_1674           ; 163E УП2
    ADD A2                    ; 1640 +А
    ADD A2                    ; 1641 +А
    BW2 branch_1655           ; 1642 УП2
    ORI $08                   ; 1644 ∨

loop_1646:
    ST A1                     ; 1646 ↑А
    ADD A1                    ; 1647 +А
    ST A0                     ; 1648 ↑А
    SUB.H A2                  ; 1649 −СА
    BW1 branch_165C           ; 164A УП1
    CALL sub_123F             ; 164C ПВ
    SUB.H A1                  ; 164E −СА
    BNW1 finish_arithmetic    ; 164F УП0
    ADD B3                    ; 1651 +В
    ST B4                     ; 1652 ↑В
    JMP finish_arithmetic     ; 1653 БП

branch_1655:
    SUB A2                    ; 1655 −А
    ST A2                     ; 1656 ↑А
    ADD A2                    ; 1657 +А
    ADD B2                    ; 1658 +В
    ST B2                     ; 1659 ↑В
    JMP loop_1646             ; 165A БП

branch_165C:
    CALL sub_1901             ; 165C ПВ
    ADD A0                    ; 165E +А
    ADD.H A2                  ; 165F +СА
    ST A0                     ; 1660 ↑А
    ADD.L A2                  ; 1661 +МА
    ADD.L A2                  ; 1662 +МА
    BNW1 branch_1669          ; 1663 УП0
    CALL sub_0909             ; 1665 ПВ
    JMP branch_166D           ; 1667 БП

branch_1669:
    ST A2                     ; 1669 ↑А
    CALL sub_1243             ; 166A ПВ

loop_166C:
    ST [A1]                   ; 166C ↑(А)

branch_166D:
    ADD A1                    ; 166D +А
    ADDK.ST 1                 ; 166E +К↑
    ADD A1                    ; 166F +А
    ANDI $07                  ; 1670 ∧
    BNW1 loop_166C            ; 1672 УП0

branch_1674:
    ADD B3                    ; 1674 +В
    ADD B4                    ; 1675 +В
    SUBK 1                    ; 1676 −К
    BW2 branch_1688           ; 1677 УП2
    ORI $08                   ; 1679 ∨
    BCDADD                    ; 167B ЦСЛ
    BW2 branch_1680           ; 167C УП2
    JMP finish_arithmetic     ; 167E БП

branch_1680:
    CALL store_a0_0900        ; 1680 ПВ
    ADDK 1                    ; 1682 +К
    ST.H [A1]                 ; 1683 ↑С(А)
    ADD B2                    ; 1684 +В
    ADDK.ST 1                 ; 1685 +К↑
    JMP finish_arithmetic     ; 1686 БП

branch_1688:
    SUB B4                    ; 1688 −В
    BW2 branch_168D           ; 1689 УП2
    CALL sub_1B06             ; 168B ПВ

branch_168D:
    ORI $08                   ; 168D ∨
    BCDSUB                    ; 168F ЦВЧ
    BW2 branch_1697           ; 1690 УП2
    ST A0                     ; 1692 ↑А
    CALL sub_1E7C             ; 1693 ПВ
    ORI $80                   ; 1695 ∨

branch_1697:
    ST B4                     ; 1697 ↑В

; Traced | reads 11 addresses | writes 5 addresses
call_1C20_1698:
    CALL begin_digit_clear    ; 1698 ПВ
    ADD A0                    ; 169A +А
    ST A1                     ; 169B ↑А

loop_169C:
    SUB [A0]                  ; 169C −(А)
    BW2 branch_16A9           ; 169D УП2
    ADD.H [A0]                ; 169F +С(А)
    SUBK 1                    ; 16A0 −К
    BW1 branch_16B1           ; 16A1 УП1
    ADD B2                    ; 16A3 +В
    SUBK.ST 1                 ; 16A4 −К↑
    CALL sub_110F             ; 16A5 ПВ
    JMP branch_16B9           ; 16A7 БП

branch_16A9:
    ADD B2                    ; 16A9 +В
    SUBK.ST 2                 ; 16AA −К↑
    ADD A0                    ; 16AB +А
    SUBK.ST 1                 ; 16AC −К↑
    BW2 loop_169C             ; 16AD УП2
    JMP branch_16D2           ; 16AF БП

branch_16B1:
    ORI $09                   ; 16B1 ∨
    ADD A0                    ; 16B3 +А
    BW1 finish_arithmetic     ; 16B4 УП1
    CALL sub_1002             ; 16B6 ПВ

loop_16B8:
    ST [A1]                   ; 16B8 ↑(А)

branch_16B9:
    ADD A1                    ; 16B9 +А
    SUBK.ST 1                 ; 16BA −К↑
    BW1 loop_16B8             ; 16BB УП1

; observed · Shared tail from addition, multiplication and division
; Traced | reads $19,$1B,$22,$24 | writes $19,$22
finish_arithmetic:
    SUB.L A3                  ; 16BD −МА
    BW1 branch_16C2           ; 16BE УП1
    CALL sub_17A4             ; 16C0 ПВ

branch_16C2:
    ORI $C0                   ; 16C2 ∨
    ADD B2                    ; 16C4 +В
    ANDI $C0                  ; 16C5 ∧
    ST A1                     ; 16C7 ↑А
    BW1 branch_16FE           ; 16C8 УП1
    ADD A1                    ; 16CA +А
    ADD A1                    ; 16CB +А
    BW2 branch_16D6           ; 16CC УП2
    CALL begin_digit_clear    ; 16CE ПВ
    CALL store_a0_17CB        ; 16D0 ПВ

branch_16D2:
    ORI $40                   ; 16D2 ∨
    JMP branch_16DA           ; 16D4 БП

branch_16D6:
    ADD B2                    ; 16D6 +В
    ANDI $7F                  ; 16D7 ∧
    ADD B4                    ; 16D9 +В

branch_16DA:
    ST B2                     ; 16DA ↑В
    RET                       ; 16DB ВВ

; Traced | reads $1D | writes $2E
call_0914_16DC:
    CALL previous_program_byte ; 16DC ПВ
    ADD A5                    ; 16DE +А
    ST BE                     ; 16DF ↑В
    CALL previous_program_byte ; 16E0 ПВ
    CALL sub_10EC             ; 16E2 ПВ
    RET                       ; 16E4 ВВ

; Traced | reads $18,$1D | writes $18,$1F,$2D
call_0914_16E5:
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
; Traced | reads $1F,$2D | writes $74,$75
save_work_position:
    ADD cursor_offset         ; 16F0 +А
    ST [work_low]             ; 16F1 ↑Я
    ADD cursor_page           ; 16F3 +В
    ST [work_page]            ; 16F4 ↑Я
    RET                       ; 16F6 ВВ

; Traced | reads $74,$75 | writes $1F,$2D
sub_16F7:
    ADD [work_low]            ; 16F7 +Я
    ST A7                     ; 16F9 ↑А
    ADD [work_page]           ; 16FA +Я
    ST BD                     ; 16FC ↑В
    RET                       ; 16FD ВВ

branch_16FE:
    CALL sub_13D7             ; 16FE ПВ ?

.org $1700
    .byte $08                 ; 1700 lookup
    .byte $24, $07, $68, $2E, $FE ; 1701 unclassified

; Traced | reads $06 | writes $19
sub_1706:
    ADD [$06]                 ; 1706 +Я
    ST A1                     ; 1708 ↑А

; Traced | reads $19 | writes $19
sub_1709:
    SUB.H A1                  ; 1709 −СА
    SUB.H A1                  ; 170A −СА
    SUB.H A1                  ; 170B −СА
    SUB.H A1                  ; 170C −СА
    SUB.H A1                  ; 170D −СА
    SUB.H A1                  ; 170E −СА
    ADD A1                    ; 170F +А
    ST A1                     ; 1710 ↑А
    RET                       ; 1711 ВВ

; Traced | reads $18,$27,$2B | writes $18,$19,$3A
lookup_1712:
    ADD B7                    ; 1712 +В
    SUBK 1                    ; 1713 −К
    ST A1                     ; 1714 ↑А
    BW2 branch_1719           ; 1715 УП2
    ADD BB                    ; 1717 +В ?
    SUBK.ST 1                 ; 1718 −К↑ ?

branch_1719:
    ADD BB                    ; 1719 +В
    ST [$3A]                  ; 171A ↑Я
    TABLE                     ; 171C ТАБ
    ST A0                     ; 171D ↑А

loop_171E:
    ADD A0                    ; 171E +А
    SUBK.ST 1                 ; 171F −К↑

; Traced | reads 234 addresses | writes 21 addresses
sub_1720:
    ADD [$3A]                 ; 1720 +Я
    PAGE                      ; 1722 УСМ
    ADD [A1]                  ; 1723 +(А)
    ST A2                     ; 1724 ↑А
    PAGE                      ; 1725 УСМ
    ADD A2                    ; 1726 +А
    ST [A0]                   ; 1727 ↑(А)
    ADD A1                    ; 1728 +А
    SUBK.ST 1                 ; 1729 −К↑
    BW2 branch_172F           ; 172A УП2
    ADD [$3A]                 ; 172C +Я ?
    SUBK.ST 1                 ; 172E −К↑ ?

branch_172F:
    ADD B1                    ; 172F +В
    SUB A0                    ; 1730 −А
    ANDI $07                  ; 1731 ∧
    BNW1 loop_171E            ; 1733 УП0
    ADD A0                    ; 1735 +А
    ADD A0                    ; 1736 +А
    BW1 branch_177E           ; 1737 УП1
    ADD [$3A]                 ; 1739 +Я
    PAGE                      ; 173B УСМ
    ADD [A1]                  ; 173C +(А)
    ST A4                     ; 173D ↑А
    ADD A1                    ; 173E +А
    ST B7                     ; 173F ↑В
    ADD [$3A]                 ; 1740 +Я
    ST BB                     ; 1742 ↑В
    PAGE                      ; 1743 УСМ
    ADD [A0]                  ; 1744 +(А)
    ST B2                     ; 1745 ↑В
    JMP store_a0_17CB         ; 1746 БП

; Traced
sub_1748:
    ADDK 1                    ; 1748 +К

; Traced | reads 1181 addresses | writes 1310 addresses
store_b5_1749:
    ST B5                     ; 1749 ↑В
    ORI $07                   ; 174A ∨
    SUB B1                    ; 174C −В
    ST A0                     ; 174D ↑А
    ADD [$5B]                 ; 174E +Я
    ST A1                     ; 1750 ↑А
    ADD [$5C]                 ; 1751 +Я
    ST A2                     ; 1753 ↑А

loop_1754:
    ADD A1                    ; 1754 +А
    SUB B4                    ; 1755 −В
    ST A1                     ; 1756 ↑А
    BW2 branch_175B           ; 1757 УП2
    ADD A2                    ; 1759 +А
    SUBK.ST 1                 ; 175A −К↑

branch_175B:
    ADD A0                    ; 175B +А
    SUBK.ST 1                 ; 175C −К↑
    BW1 loop_1754             ; 175D УП1
    ADD BF                    ; 175F +В
    ANDI $0F                  ; 1760 ∧
    ADD B1                    ; 1762 +В
    ST A0                     ; 1763 ↑А
    SUB B5                    ; 1764 −В
    BNW1 branch_1784          ; 1765 УП0

loop_1767:
    ADD A2                    ; 1767 +А
    PAGE                      ; 1768 УСМ
    ADD [A1]                  ; 1769 +(А)
    ST B4                     ; 176A ↑В
    PAGE                      ; 176B УСМ
    ADD B4                    ; 176C +В
    ST [A0]                   ; 176D ↑(А)
    ADD A1                    ; 176E +А

loop_176F:
    ADDK.ST 1                 ; 176F +К↑
    BW2 branch_1781           ; 1770 УП2
    ADD A0                    ; 1772 +А
    ADDK.ST 1                 ; 1773 +К↑
    BNW1 loop_1767            ; 1774 УП0
    ADD A0                    ; 1776 +А
    SUBK.ST 1                 ; 1777 −К↑
    SUB [A0]                  ; 1778 −(А)
    BW2 branch_17C0           ; 1779 УП2
    TABLE                     ; 177B ТАБ
    ADD B1                    ; 177C +В
    ST A0                     ; 177D ↑А

branch_177E:
    ADD [A0]                  ; 177E +(А)
    JMP branch_17C2           ; 177F БП

branch_1781:
    ADD A2                    ; 1781 +А
    JMP loop_176F             ; 1782 БП

branch_1784:
    ADD A0                    ; 1784 +А
    ADD A0                    ; 1785 +А
    BW1 branch_178A           ; 1786 УП1
    ADD B2                    ; 1788 +В
    SUB B3                    ; 1789 −В

branch_178A:
    ADD B3                    ; 178A +В
    SUB [A0]                  ; 178B −(А)

loop_178C:
    ADD [A0]                  ; 178C +(А)
    ST B4                     ; 178D ↑В
    ADD A2                    ; 178E +А
    PAGE                      ; 178F УСМ
    ADD B4                    ; 1790 +В
    ST [A1]                   ; 1791 ↑(А)
    PAGE                      ; 1792 УСМ
    ADD A1                    ; 1793 +А

loop_1794:
    ADDK.ST 1                 ; 1794 +К↑
    BW2 branch_17A1           ; 1795 УП2
    ADD A0                    ; 1797 +А
    ADDK.ST 1                 ; 1798 +К↑
    ADD A0                    ; 1799 +А
    ANDI $07                  ; 179A ∧
    BNW1 loop_178C            ; 179C УП0
    ST [$60]                  ; 179E ↑Я
    RET                       ; 17A0 ВВ

branch_17A1:
    ADD A2                    ; 17A1 +А
    JMP loop_1794             ; 17A2 БП

; Traced | reads 9 addresses | writes $18
sub_17A4:
    ADD B1                    ; 17A4 +В
    ST A0                     ; 17A5 ↑А
    ADDI $0B                  ; 17A6 +С
    ADD.H [A0]                ; 17A8 +С(А)
    BNW1 store_a0_17CB        ; 17A9 УП0

loop_17AB:
    ADD A0                    ; 17AB +А
    ADDK.ST 1                 ; 17AC +К↑
    ADD A0                    ; 17AD +А
    ADD A0                    ; 17AE +А
    BW1 branch_17C5           ; 17AF УП1
    ORI $67                   ; 17B1 ∨
    ADD [A0]                  ; 17B3 +(А)
    BW2 loop_17AB             ; 17B4 УП2
    BNW1 branch_17BA          ; 17B6 УП0
    ORI $06                   ; 17B8 ∨

branch_17BA:
    ADDK 1                    ; 17BA +К
    ADD [A0]                  ; 17BB +(А)
    JMP store_a0_17CB         ; 17BC БП

; Traced | writes $23
call_1C1D_17BE:
    CALL begin_long_clear     ; 17BE ПВ

branch_17C0:
    ORI $40                   ; 17C0 ∨

branch_17C2:
    ST B3                     ; 17C2 ↑В
    JMP store_a0_17CB         ; 17C3 БП

branch_17C5:
    ADD B2                    ; 17C5 +В ?
    ADDK.ST 1                 ; 17C6 +К↑ ?
    ADD A0                    ; 17C7 +А ?
    SUBK.ST 1                 ; 17C8 −К↑ ?

; Traced
sub_17C9:
    ORI $10                   ; 17C9 ∨

; Traced | reads $18 | writes 24 addresses
store_a0_17CB:
    ST [A0]                   ; 17CB ↑(А)

; Traced | reads $18 | writes $18
sub_17CC:
    ADD A0                    ; 17CC +А
    SUBK.ST 1                 ; 17CD −К↑
    ADD A0                    ; 17CE +А
    ADDK 1                    ; 17CF +К
    ANDI $07                  ; 17D0 ∧
    BNW1 store_a0_17CB        ; 17D2 УП0
    RET                       ; 17D4 ВВ

; Traced | reads $19,$22 | writes $22,$52
call_076E_17D5:
    CALL sub_076E             ; 17D5 ПВ
    CALL sub_1A8D             ; 17D7 ПВ
    ADD B2                    ; 17D9 +В
    ST [$52]                  ; 17DA ↑Я
    ST B2                     ; 17DC ↑В
    CALL sub_0948             ; 17DD ПВ
    ADD A1                    ; 17DF +А
    ADDK 1                    ; 17E0 +К
    ST B2                     ; 17E1 ↑В
    RET                       ; 17E2 ВВ

; Traced | reads $19,$22 | writes $19
call_053B_17E3:
    CALL sub_053B             ; 17E3 ПВ
    ST A1                     ; 17E5 ↑А

loop_17E6:
    ADD A1                    ; 17E6 +А
    SUBK.ST 1                 ; 17E7 −К↑
    ADD B2                    ; 17E8 +В
    SUB A1                    ; 17E9 −А
    BW2 branch_17F2           ; 17EA УП2
    CALL sub_0A05             ; 17EC ПВ
    CALL emit_character       ; 17EE ПВ
    JMP loop_17E6             ; 17F0 БП

branch_17F2:
    RET                       ; 17F2 ВВ

; Static candidate
sub_17F3:
    ADDK 1                    ; 17F3 +К ?

; Static candidate
sub_17F4:
    ADDK 1                    ; 17F4 +К ?

; observed · Advance BD:A7 with carry
; Traced | reads $1F,$2D | writes $1F,$2D
next_program_position:
    ADDK 1                    ; 17F5 +К
    ADD cursor_offset         ; 17F6 +А
    ST cursor_offset          ; 17F7 ↑А
    BW2 branch_17FB           ; 17F8 УП2
    RET                       ; 17FA ВВ

branch_17FB:
    ADD cursor_page           ; 17FB +В
    ADDK.ST 1                 ; 17FC +К↑
    RET                       ; 17FD ВВ
    .byte $13, $DA            ; 17FE unclassified
