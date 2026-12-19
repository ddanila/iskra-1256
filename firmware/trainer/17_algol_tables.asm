; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; ALGOL translation pages and embedded readers
; ============================================

; Focus · ALGOL grammar 1 · Follow the first language-specific TABLE read.
.org $1700
    .byte $96                 ; 1700 lookup via $1744
    grammar_argument_depth $01 ; 1701 lookup via $1744
    .byte $04                 ; 1702 lookup via $1744
    grammar_action $02        ; 1703 lookup via $1744
    grammar_call $02          ; 1704 lookup via $1744
    .byte $21                 ; 1705 lookup via $1744
    grammar_action $01        ; 1706 lookup via $1744
    grammar_argument_depth $07 ; 1707 descriptor · shared-row
    .byte $05                 ; 1708 lookup via $1744
    grammar_depth $0B         ; 1709 descriptor · shared-row
    grammar_depth $0D         ; 170A descriptor · shared-row
    grammar_action $02        ; 170B descriptor · shared-row
    grammar_action $07        ; 170C lookup
    grammar_call $00          ; 170D lookup
    .byte $E4, $08            ; 170E lookup
    .byte $C6                 ; 1710 lookup via $1744
    .byte $02                 ; 1711 lookup
    .byte $15                 ; 1712 lookup via $1744
    .byte $4B, $4F, $64, $3B, $88, $00 ; 1713 lookup
    .byte $E4                 ; 1719 unclassified
    .byte $08                 ; 171A lookup
    .byte $C6                 ; 171B unclassified
    .byte $B2                 ; 171C lookup
    .byte $0A                 ; 171D unclassified
    .byte $A3, $B0            ; 171E lookup
    .byte $00                 ; 1720 unclassified
    .byte $02                 ; 1721 lookup
    .byte $15                 ; 1722 unclassified
    .byte $B1                 ; 1723 lookup
    .byte $01                 ; 1724 unclassified
    .byte $4B, $4F, $64, $A5, $3B, $82 ; 1725 lookup
    grammar_call $08          ; 172B lookup
    .byte $C6                 ; 172C lookup
    grammar_argument_depth $02 ; 172D lookup
    .byte $02                 ; 172E lookup
    grammar_action $05        ; 172F lookup
    grammar_option $DD        ; 1730 lookup
    .byte $06                 ; 1731 lookup
    .byte $36                 ; 1732 lookup via $1744
    .byte $86                 ; 1733 lookup
    grammar_action $02        ; 1734 lookup
    grammar_action $07        ; 1735 lookup
    grammar_action $00        ; 1736 lookup
    .byte $F2, $F7            ; 1737 lookup
    grammar_action $08        ; 1739 lookup
    grammar_call $01          ; 173A lookup
    .byte $46                 ; 173B lookup
    grammar_action $01        ; 173C lookup
    grammar_argument_depth $04 ; 173D lookup via $1744
    .byte $03                 ; 173E lookup via $1744
    grammar_call $01          ; 173F lookup via $1744
    .byte $59                 ; 1740 lookup via $1744
    grammar_argument_depth $04 ; 1741 lookup via $1744
    .byte $04                 ; 1742 lookup via $1744
    grammar_action $02        ; 1743 lookup via $1744

; observed · Read the indexed byte on ROM page $17
read_algol_first_grammar:
    TABLE                     ; 1744 ТАБ
    RET                       ; 1745 ВВ
    grammar_argument_depth $00 ; 1746 lookup
    .byte $00                 ; 1747 lookup
    grammar_call $01          ; 1748 lookup
    .byte $89                 ; 1749 lookup
    grammar_call $01          ; 174A lookup
    .byte $6B                 ; 174B lookup
    grammar_action $03        ; 174C lookup
    grammar_call $01          ; 174D lookup
    .byte $89                 ; 174E lookup
    grammar_call $01          ; 174F lookup
    .byte $6B                 ; 1750 lookup
    grammar_action $04        ; 1751 lookup
    grammar_depth $00         ; 1752 lookup
    grammar_call $01          ; 1753 lookup
    .byte $59                 ; 1754 lookup
    grammar_depth $08         ; 1755 lookup
    grammar_argument_depth $01 ; 1756 lookup
    .byte $03                 ; 1757 lookup
    grammar_action $02        ; 1758 lookup
    grammar_call $02          ; 1759 lookup
    .byte $CA                 ; 175A lookup
    grammar_action $03        ; 175B lookup
    grammar_call $01          ; 175C lookup
    .byte $6B                 ; 175D lookup
    grammar_call $02          ; 175E lookup
    .byte $CA                 ; 175F lookup
    grammar_action $04        ; 1760 lookup
    grammar_option $D4        ; 1761 lookup
    grammar_action $05        ; 1762 lookup
    grammar_action $07        ; 1763 lookup
    grammar_call $01          ; 1764 lookup
    .byte $78                 ; 1765 lookup
    .byte $88, $01            ; 1766 lookup
    .byte $71                 ; 1768 lookup via $1744
    .byte $86                 ; 1769 lookup
    grammar_action $02        ; 176A lookup
    grammar_option $3B        ; 176B lookup
    grammar_action $03        ; 176C lookup
    grammar_call $00          ; 176D lookup
    .byte $C1                 ; 176E lookup
    grammar_action $04        ; 176F descriptor · edit-comment
    grammar_action $02        ; 1770 lookup
    grammar_depth $04         ; 1771 descriptor · edit-comment
    grammar_action $03        ; 1772 descriptor · edit-comment
    grammar_call $01          ; 1773 descriptor · edit-comment
    .byte $78                 ; 1774 $1773 call · COMMENT path
    grammar_action $04        ; 1775 descriptor · edit-comment
    grammar_depth $05         ; 1776 descriptor · edit-comment
    grammar_action $02        ; 1777 descriptor · edit-comment
    grammar_option $27        ; 1778 lookup
    .byte $81                 ; 1779 lookup
    grammar_call $01          ; 177A lookup
    .byte $7D                 ; 177B lookup
    grammar_action $02        ; 177C descriptor · edit-format
    grammar_option $20        ; 177D lookup
    .byte $81                 ; 177E lookup
    grammar_option $23        ; 177F lookup
    .byte $81                 ; 1780 lookup
    grammar_action $00        ; 1781 lookup
    .byte $28, $3A, $81       ; 1782 lookup
    grammar_action $00        ; 1785 lookup
    .byte $3C, $7E            ; 1786 lookup
    grammar_action $02        ; 1788 descriptor · quoted-text
    grammar_argument $01      ; 1789 lookup
    .byte $04                 ; 178A lookup
    grammar_argument $01      ; 178B lookup
    .byte $05                 ; 178C lookup
    grammar_call $01          ; 178D lookup
    .byte $A2                 ; 178E lookup
    grammar_call $01          ; 178F lookup
    .byte $AC                 ; 1790 lookup
    grammar_action $01        ; 1791 lookup
    grammar_option $F3        ; 1792 lookup
    grammar_argument $01      ; 1793 lookup
    .byte $15                 ; 1794 lookup via $1744
    grammar_call $01          ; 1795 lookup
    .byte $C2                 ; 1796 lookup via $1744
    grammar_action $01        ; 1797 lookup
    grammar_option $F7        ; 1798 lookup
    grammar_argument_depth $06 ; 1799 lookup
    .byte $05                 ; 179A lookup via $1744
    grammar_call $01          ; 179B lookup
    .byte $FC                 ; 179C lookup via $1744
    grammar_action $01        ; 179D lookup
    grammar_option $F2        ; 179E lookup
    grammar_call $02          ; 179F descriptor · pass-switch
    .byte $AA                 ; 17A0 lookup via $1744
    grammar_action $02        ; 17A1 descriptor · pass-switch
    grammar_option $F5        ; 17A2 lookup
    grammar_action $01        ; 17A3 lookup
    grammar_option $F4        ; 17A4 lookup
    grammar_argument $01      ; 17A5 lookup
    .byte $15                 ; 17A6 lookup
    grammar_action $01        ; 17A7 lookup
    grammar_option $F6        ; 17A8 lookup
    grammar_argument $01      ; 17A9 descriptor · boolean-true
    .byte $24                 ; 17AA lookup via $1744
    grammar_action $02        ; 17AB descriptor · boolean-true
    grammar_option $F3        ; 17AC lookup
    grammar_call $01          ; 17AD descriptor · algol-indexed
    .byte $C2                 ; 17AE lookup via $1744
    grammar_action $01        ; 17AF descriptor · algol-indexed
    grammar_option $F7        ; 17B0 lookup
    grammar_argument_depth $06 ; 17B1 descriptor · value-function
    .byte $04                 ; 17B2 lookup via $1744
    grammar_call $01          ; 17B3 descriptor · value-function
    .byte $FC                 ; 17B4 lookup via $1744
    grammar_action $01        ; 17B5 descriptor · value-function
    grammar_argument_depth $06 ; 17B6 lookup
    .byte $02                 ; 17B7 lookup
    grammar_call $01          ; 17B8 lookup
    .byte $2B                 ; 17B9 lookup
    grammar_action $03        ; 17BA lookup
    grammar_option $2C        ; 17BB lookup
    grammar_argument_depth $05 ; 17BC lookup
    .byte $95                 ; 17BD lookup via $1744
    grammar_call $01          ; 17BE lookup
    .byte $2B                 ; 17BF lookup via $1744
    grammar_action $04        ; 17C0 lookup
    grammar_action $02        ; 17C1 lookup
    grammar_argument_depth $06 ; 17C2 lookup via $1744
    .byte $03                 ; 17C3 lookup via $1744
    grammar_call $01          ; 17C4 lookup via $1744
    .byte $D3                 ; 17C5 lookup via $1744
    grammar_action $03        ; 17C6 lookup via $1744
    grammar_option $2C        ; 17C7 lookup via $1744
    grammar_argument_depth $05 ; 17C8 descriptor · two-arrays
    .byte $95                 ; 17C9 $17C8 argument between array declarations
    grammar_call $01          ; 17CA descriptor · two-arrays
    .byte $D3                 ; 17CB cursor $01:$D3 for the next declaration
    grammar_action $04        ; 17CC descriptor · two-arrays
    grammar_action $05        ; 17CD lookup via $1744
    grammar_option $DD        ; 17CE lookup via $1744
    .byte $06                 ; 17CF lookup via $1744
    .byte $1B                 ; 17D0 unclassified
    .byte $86                 ; 17D1 lookup via $1744
    grammar_action $02        ; 17D2 lookup via $1744
    grammar_call $08          ; 17D3 lookup via $1744
    .byte $C6                 ; 17D4 lookup via $1744
    grammar_argument_depth $02 ; 17D5 lookup via $1744
    .byte $02                 ; 17D6 lookup via $1744
    grammar_depth $0B         ; 17D7 lookup via $1744
    grammar_call $01          ; 17D8 lookup via $1744
    .byte $DC                 ; 17D9 lookup via $1744
    grammar_depth $0D         ; 17DA lookup via $1744
    grammar_action $02        ; 17DB lookup via $1744
    grammar_option $2C        ; 17DC lookup via $1744
    grammar_call $01          ; 17DD descriptor · input-multidecl
    .byte $D3                 ; 17DE cursor $01:$D3 for an additional array name
    grammar_action $01        ; 17DF descriptor · input-multidecl
    grammar_option $5B        ; 17E0 lookup via $1744
    grammar_argument_depth $00 ; 17E1 lookup via $1744
    .byte $60                 ; 17E2 lookup via $1744
    grammar_argument_depth $05 ; 17E3 lookup via $1744
    .byte $CB                 ; 17E4 lookup via $1744
    grammar_argument_depth $03 ; 17E5 lookup via $1744
    .byte $00                 ; 17E6 lookup via $1744
    grammar_call $01          ; 17E7 lookup via $1744
    .byte $F4                 ; 17E8 lookup via $1744
    grammar_action $03        ; 17E9 lookup via $1744
    grammar_option $2C        ; 17EA lookup via $1744
    grammar_argument_depth $05 ; 17EB lookup via $1744
    .byte $95                 ; 17EC lookup via $1744
    grammar_call $01          ; 17ED lookup via $1744
    .byte $F4                 ; 17EE lookup via $1744
    grammar_action $04        ; 17EF lookup via $1744
    grammar_option $5D        ; 17F0 lookup via $1744
    grammar_argument_depth $01 ; 17F1 lookup via $1744
    .byte $06                 ; 17F2 lookup via $1744
    grammar_action $02        ; 17F3 lookup via $1744
    grammar_call $05          ; 17F4 lookup via $1744
    .byte $00                 ; 17F5 lookup via $1744
    grammar_option $3A        ; 17F6 lookup via $1744
    grammar_depth $09         ; 17F7 lookup via $1744
    grammar_call $05          ; 17F8 lookup via $1744
    .byte $00                 ; 17F9 lookup via $1744
    grammar_depth $0C         ; 17FA lookup via $1744
    grammar_action $02        ; 17FB lookup via $1744
    grammar_call $08          ; 17FC lookup via $1744
    .byte $C6                 ; 17FD lookup via $1744
    grammar_argument_depth $02 ; 17FE lookup via $1744
    .byte $02                 ; 17FF lookup via $1744

; Focus · ALGOL grammar 2 · Compare the selected bytes with page $17.
.org $1800
    grammar_argument_depth $00 ; 1800 lookup via $183A
    .byte $00                 ; 1801 lookup via $183A
    grammar_call $02          ; 1802 lookup via $183A
    .byte $07                 ; 1803 lookup via $183A
    grammar_argument_depth $01 ; 1804 lookup via $183A
    .byte $02                 ; 1805 lookup via $183A
    grammar_action $02        ; 1806 lookup via $183A
    grammar_depth $07         ; 1807 lookup via $183A
    grammar_depth $03         ; 1808 lookup via $183A
    grammar_call $02          ; 1809 lookup via $183A
    .byte $15                 ; 180A lookup via $183A
    grammar_argument_depth $04 ; 180B lookup via $183A
    .byte $00                 ; 180C lookup via $183A
    grammar_argument_depth $04 ; 180D lookup via $183A
    .byte $0C                 ; 180E lookup via $183A
    grammar_call $02          ; 180F lookup via $183A
    .byte $C5                 ; 1810 lookup via $183A
    grammar_argument_depth $01 ; 1811 lookup via $183A
    .byte $03                 ; 1812 lookup via $183A
    grammar_depth $05         ; 1813 lookup via $183A
    grammar_action $02        ; 1814 lookup via $183A
    grammar_call $02          ; 1815 lookup via $183A
    .byte $21                 ; 1816 lookup via $183A
    grammar_call $01          ; 1817 lookup via $183A
    .byte $6B                 ; 1818 lookup via $183A
    grammar_call $02          ; 1819 lookup via $183A
    .byte $56                 ; 181A lookup via $183A
    grammar_action $01        ; 181B lookup via $183A
    grammar_depth $0B         ; 181C descriptor · argument-missing
    grammar_depth $0D         ; 181D descriptor · argument-missing
    grammar_call $01          ; 181E descriptor · argument-missing
    .byte $6B                 ; 181F lookup via $183A
    grammar_action $02        ; 1820 descriptor · argument-missing
    grammar_option $28        ; 1821 lookup via $183A
    grammar_argument_depth $06 ; 1822 lookup via $183A
    .byte $0F                 ; 1823 lookup via $183A
    grammar_argument $01      ; 1824 lookup via $183A
    .byte $04                 ; 1825 lookup via $183A
    grammar_argument $01      ; 1826 lookup via $183A
    .byte $05                 ; 1827 lookup via $183A
    grammar_depth $0B         ; 1828 lookup via $183A
    grammar_call $02          ; 1829 lookup via $183A
    .byte $34                 ; 182A lookup via $183A
    grammar_action $03        ; 182B lookup via $183A
    grammar_call $02          ; 182C lookup via $183A
    .byte $3C                 ; 182D lookup via $183A
    grammar_call $02          ; 182E descriptor · value-list
    .byte $34                 ; 182F lookup via $183A
    grammar_action $04        ; 1830 descriptor · value-list
    grammar_option $29        ; 1831 lookup via $183A
    grammar_depth $0D         ; 1832 lookup via $183A
    grammar_action $02        ; 1833 lookup via $183A
    grammar_call $08          ; 1834 lookup via $183A
    .byte $C6                 ; 1835 lookup via $183A
    grammar_argument_depth $02 ; 1836 lookup via $183A
    .byte $01                 ; 1837 lookup via $183A
    grammar_depth $0C         ; 1838 lookup via $183A
    grammar_action $02        ; 1839 lookup via $183A

; observed · Read the indexed byte on ROM page $18
read_algol_second_grammar:
    TABLE                     ; 183A ТАБ
    RET                       ; 183B ВВ
    grammar_option $2C        ; 183C lookup via $183A
    grammar_depth $09         ; 183D descriptor · argument-comma
    grammar_action $01        ; 183E descriptor · argument-comma
    grammar_action $07        ; 183F lookup via $183A
    grammar_argument $02      ; 1840 lookup via $183A
    .byte $00                 ; 1841 lookup via $183A
    grammar_option $29        ; 1842 lookup via $183A
    grammar_call $09          ; 1843 lookup via $183A
    .byte $16, $88, $02       ; 1844 lookup via $183A
    .byte $49                 ; 1847 unclassified
    .byte $82                 ; 1848 lookup via $183A
    .byte $29, $A9, $A4       ; 1849 unclassified
    .byte $09, $16, $83, $09, $16, $84, $3A, $28 ; 184C unclassified
    .byte $A5, $82            ; 1854 unclassified
    grammar_depth $0B         ; 1856 lookup via $183A
    grammar_action $05        ; 1857 lookup via $183A
    grammar_option $F0        ; 1858 lookup via $183A
    grammar_call $02          ; 1859 descriptor · value-array
    .byte $68                 ; 185A lookup via $183A
    grammar_action $06        ; 185B descriptor · value-array
    grammar_call $02          ; 185C lookup via $183A
    .byte $76                 ; 185D lookup via $183A
    grammar_call $02          ; 185E lookup via $183A
    .byte $9C                 ; 185F lookup via $183A
    grammar_action $03        ; 1860 lookup via $183A
    grammar_call $02          ; 1861 lookup via $183A
    .byte $76                 ; 1862 lookup via $183A
    grammar_call $02          ; 1863 descriptor · value-list
    .byte $9C                 ; 1864 cursor $02:$9C in the formal parameter list
    grammar_action $04        ; 1865 descriptor · value-list
    grammar_depth $0D         ; 1866 lookup via $183A
    grammar_action $02        ; 1867 lookup via $183A
    grammar_call $08          ; 1868 descriptor · value-array
    .byte $C6                 ; 1869 lookup via $183A
    grammar_argument_depth $02 ; 186A descriptor · value-array
    .byte $0D                 ; 186B lookup via $183A
    grammar_action $03        ; 186C descriptor · value-array
    grammar_option $2C        ; 186D descriptor · value-array
    grammar_call $08          ; 186E descriptor · value-list
    .byte $C6                 ; 186F cursor $08:$C6 for another VALUE parameter
    grammar_argument_depth $02 ; 1870 descriptor · value-list
    .byte $0D                 ; 1871 $1870 argument for the VALUE list
    grammar_action $04        ; 1872 descriptor · value-list
    grammar_call $01          ; 1873 descriptor · value-array
    .byte $6B                 ; 1874 lookup via $183A
    grammar_action $02        ; 1875 descriptor · value-array
    grammar_argument $01      ; 1876 lookup via $183A
    .byte $04                 ; 1877 lookup via $183A
    grammar_argument $01      ; 1878 lookup via $183A
    .byte $05                 ; 1879 lookup via $183A
    grammar_call $01          ; 187A lookup via $183A
    .byte $A2                 ; 187B lookup via $183A
    grammar_call $02          ; 187C lookup via $183A
    .byte $91                 ; 187D lookup via $183A
    grammar_action $01        ; 187E lookup via $183A
    grammar_option $F3        ; 187F lookup via $183A
    grammar_argument $01      ; 1880 descriptor · value-array-formal
    .byte $15                 ; 1881 $1880 argument after ARRAY
    grammar_argument_depth $06 ; 1882 descriptor · value-array-formal
    .byte $03                 ; 1883 $1882 argument for ARRAY
    grammar_action $01        ; 1884 descriptor · value-array-formal
    grammar_option $F7        ; 1885 lookup via $183A
    grammar_argument_depth $06 ; 1886 descriptor · pass-procedure
    .byte $05                 ; 1887 $1886 argument for PROCEDURE
    grammar_action $01        ; 1888 descriptor · pass-procedure
    grammar_option $F2        ; 1889 lookup via $183A
    grammar_argument_depth $06 ; 188A descriptor · pass-switch
    .byte $06                 ; 188B $188A argument for SWITCH
    grammar_action $01        ; 188C descriptor · pass-switch
    grammar_option $F1        ; 188D lookup via $183A
    grammar_argument_depth $06 ; 188E descriptor · label-scalar
    .byte $07                 ; 188F $188E argument for LABEL
    grammar_action $02        ; 1890 descriptor · label-scalar
    grammar_option $F3        ; 1891 lookup via $183A
    grammar_argument_depth $06 ; 1892 descriptor · pass-integer-array
    .byte $03                 ; 1893 $1892 argument for a typed array
    grammar_action $01        ; 1894 descriptor · pass-integer-array
    grammar_option $F7        ; 1895 lookup via $183A
    grammar_argument_depth $06 ; 1896 descriptor · pass-function
    .byte $04                 ; 1897 $1896 argument for a typed procedure
    grammar_action $01        ; 1898 descriptor · pass-function
    grammar_argument_depth $06 ; 1899 lookup via $183A
    .byte $02                 ; 189A lookup via $183A
    grammar_action $02        ; 189B lookup via $183A
    grammar_call $08          ; 189C lookup via $183A
    .byte $C6                 ; 189D lookup via $183A
    grammar_argument_depth $02 ; 189E lookup via $183A
    .byte $0E                 ; 189F lookup via $183A
    grammar_action $03        ; 18A0 lookup via $183A
    grammar_option $2C        ; 18A1 lookup via $183A
    grammar_call $08          ; 18A2 descriptor · value-list
    .byte $C6                 ; 18A3 cursor $08:$C6 for another parameter name
    grammar_argument_depth $02 ; 18A4 descriptor · value-list
    .byte $0E                 ; 18A5 $18A4 argument for the type specification
    grammar_action $04        ; 18A6 descriptor · value-list
    grammar_call $01          ; 18A7 lookup via $183A
    .byte $6B                 ; 18A8 lookup via $183A
    grammar_action $02        ; 18A9 lookup via $183A
    grammar_argument_depth $06 ; 18AA descriptor · pass-switch
    .byte $06                 ; 18AB lookup via $183A
    grammar_call $08          ; 18AC descriptor · pass-switch
    .byte $C6                 ; 18AD lookup via $183A
    grammar_argument_depth $02 ; 18AE descriptor · pass-switch
    .byte $02                 ; 18AF lookup via $183A
    grammar_depth $03         ; 18B0 descriptor · pass-switch
    grammar_option $DD        ; 18B1 descriptor · pass-switch
    grammar_depth $0B         ; 18B2 descriptor · pass-switch
    grammar_call $02          ; 18B3 descriptor · pass-switch
    .byte $BD                 ; 18B4 lookup via $183A
    grammar_action $03        ; 18B5 descriptor · pass-switch
    grammar_option $2C        ; 18B6 descriptor · pass-switch
    grammar_call $02          ; 18B7 descriptor · pass-switch
    .byte $BD                 ; 18B8 lookup via $183A
    grammar_action $04        ; 18B9 descriptor · pass-switch
    grammar_depth $0D         ; 18BA descriptor · pass-switch
    grammar_depth $05         ; 18BB descriptor · pass-switch
    grammar_action $02        ; 18BC descriptor · pass-switch
    grammar_call $09          ; 18BD descriptor · pass-switch
    .byte $2B                 ; 18BE lookup via $183A
    grammar_argument $01      ; 18BF descriptor · pass-switch
    .byte $15                 ; 18C0 lookup via $183A
    grammar_argument_depth $02 ; 18C1 descriptor · pass-switch
    .byte $0C                 ; 18C2 lookup via $183A
    grammar_depth $0C         ; 18C3 descriptor · pass-switch
    grammar_action $02        ; 18C4 descriptor · pass-switch
    grammar_depth $00         ; 18C5 lookup
    grammar_call $02          ; 18C6 lookup
    .byte $CA                 ; 18C7 lookup
    grammar_depth $08         ; 18C8 lookup
    grammar_action $02        ; 18C9 lookup
    grammar_option $E3        ; 18CA lookup
    grammar_call $02          ; 18CB lookup
    .byte $DB                 ; 18CC lookup via $183A
    grammar_action $01        ; 18CD lookup
    grammar_option $E2        ; 18CE lookup
    grammar_call $03          ; 18CF lookup
    .byte $01                 ; 18D0 lookup
    grammar_action $01        ; 18D1 lookup
    grammar_call $02          ; 18D2 lookup
    .byte $F7                 ; 18D3 lookup
    grammar_option $3A        ; 18D4 lookup
    grammar_call $02          ; 18D5 lookup
    .byte $CA                 ; 18D6 lookup via $183A
    grammar_action $01        ; 18D7 lookup
    grammar_call $03          ; 18D8 lookup
    .byte $31                 ; 18D9 lookup
    grammar_action $02        ; 18DA lookup
    grammar_call $03          ; 18DB lookup via $183A
    .byte $A3                 ; 18DC lookup via $183A
    grammar_option $DB        ; 18DD lookup via $183A
    grammar_depth $03         ; 18DE lookup via $183A
    grammar_call $02          ; 18DF lookup via $183A
    .byte $EA                 ; 18E0 lookup via $183A
    grammar_depth $05         ; 18E1 lookup via $183A
    grammar_action $05        ; 18E2 lookup via $183A
    grammar_option $DA        ; 18E3 lookup via $183A
    grammar_depth $03         ; 18E4 lookup via $183A
    grammar_call $02          ; 18E5 lookup via $183A
    .byte $CA                 ; 18E6 lookup via $183A
    grammar_depth $05         ; 18E7 lookup via $183A
    grammar_action $06        ; 18E8 lookup via $183A
    grammar_action $02        ; 18E9 lookup via $183A
    grammar_call $02          ; 18EA lookup via $183A
    .byte $F7, $3A, $02       ; 18EB lookup via $183A
    .byte $EA                 ; 18EE unclassified
    .byte $81                 ; 18EF lookup via $183A
    grammar_option $E2        ; 18F0 lookup via $183A
    .byte $03, $01            ; 18F1 lookup via $183A
    .byte $81                 ; 18F3 lookup via $183A
    grammar_call $03          ; 18F4 lookup via $183A
    .byte $31                 ; 18F5 lookup via $183A
    grammar_action $02        ; 18F6 lookup via $183A
    grammar_action $07        ; 18F7 lookup
    grammar_call $08          ; 18F8 lookup
    .byte $C6                 ; 18F9 lookup
    grammar_option $3A        ; 18FA lookup
    grammar_action $08        ; 18FB lookup
    grammar_call $09          ; 18FC lookup
    .byte $2B                 ; 18FD lookup via $183A
    grammar_argument_depth $02 ; 18FE lookup
    .byte $08                 ; 18FF lookup via $183A

; Focus · ALGOL grammar 3 · Trace the last ALGOL reader into shared translation.
.org $1900
    grammar_action $02        ; 1900 lookup
    grammar_call $08          ; 1901 lookup
    .byte $B4                 ; 1902 lookup
    grammar_argument_depth $07 ; 1903 lookup
    .byte $02                 ; 1904 lookup
    grammar_argument_depth $08 ; 1905 lookup
    .byte $04                 ; 1906 lookup
    grammar_option $DD        ; 1907 lookup
    grammar_call $03          ; 1908 lookup
    .byte $14                 ; 1909 lookup
    grammar_option $D3        ; 190A lookup
    grammar_depth $03         ; 190B lookup
    grammar_argument_depth $00 ; 190C lookup
    .byte $40                 ; 190D lookup
    grammar_call $02          ; 190E lookup
    .byte $C5                 ; 190F lookup
    grammar_argument_depth $01 ; 1910 lookup
    .byte $06                 ; 1911 lookup
    grammar_depth $05         ; 1912 lookup
    grammar_action $02        ; 1913 lookup
    grammar_call $04          ; 1914 lookup
    .byte $14                 ; 1915 lookup
    grammar_call $03          ; 1916 lookup
    .byte $23                 ; 1917 lookup
    grammar_action $05        ; 1918 lookup
    grammar_option $2C        ; 1919 lookup
    grammar_argument_depth $05 ; 191A lookup
    .byte $92                 ; 191B lookup via $192F
    grammar_depth $03         ; 191C lookup
    grammar_call $03          ; 191D lookup
    .byte $14                 ; 191E lookup via $192F
    grammar_argument_depth $04 ; 191F lookup
    .byte $06                 ; 1920 lookup via $192F
    grammar_action $06        ; 1921 lookup
    grammar_action $02        ; 1922 lookup
    grammar_option $D0        ; 1923 lookup
    grammar_call $04          ; 1924 lookup
    .byte $14                 ; 1925 lookup
    grammar_option $D1        ; 1926 lookup
    grammar_call $04          ; 1927 lookup
    .byte $14                 ; 1928 lookup
    grammar_action $01        ; 1929 lookup
    grammar_option $D2        ; 192A lookup via $192F
    .byte $03, $A3, $81       ; 192B lookup via $192F
    grammar_action $02        ; 192E lookup via $192F

; observed · Read the indexed byte on ROM page $19
read_algol_third_grammar:
    TABLE                     ; 192F ТАБ
    RET                       ; 1930 ВВ
    grammar_option $E9        ; 1931 lookup
    grammar_call $03          ; 1932 lookup
    .byte $58                 ; 1933 lookup via $192F
    grammar_action $01        ; 1934 lookup
    grammar_option $E1        ; 1935 lookup
    grammar_action $03        ; 1936 lookup
    grammar_call $00          ; 1937 lookup
    .byte $C1                 ; 1938 lookup via $192F
    .byte $84                 ; 1939 lookup
    grammar_call $01          ; 193A lookup
    .byte $35                 ; 193B lookup via $192F
    grammar_action $01        ; 193C lookup
    grammar_argument $01      ; 193D lookup
    .byte $03                 ; 193E lookup
    grammar_argument $01      ; 193F lookup
    .byte $24                 ; 1940 lookup
    grammar_call $09          ; 1941 lookup
    .byte $77                 ; 1942 lookup
    grammar_action $03        ; 1943 lookup
    grammar_call $03          ; 1944 lookup
    .byte $6D, $84            ; 1945 lookup
    grammar_call $03          ; 1947 lookup
    .byte $86                 ; 1948 lookup
    grammar_action $01        ; 1949 lookup
    grammar_call $07          ; 194A lookup
    .byte $CC                 ; 194B lookup
    grammar_action $01        ; 194C lookup
    grammar_option $E5        ; 194D lookup
    grammar_call $05          ; 194E lookup
    .byte $54                 ; 194F lookup
    grammar_option $29        ; 1950 lookup
    grammar_action $01        ; 1951 lookup
    grammar_option $E7        ; 1952 lookup
    grammar_call $05          ; 1953 lookup
    .byte $69                 ; 1954 lookup
    grammar_option $29        ; 1955 lookup
    grammar_action $01        ; 1956 lookup
    grammar_action $02        ; 1957 descriptor · edit-line
    grammar_action $07        ; 1958 lookup via $192F
    grammar_call $08          ; 1959 lookup via $192F
    .byte $C6                 ; 195A lookup via $192F
    grammar_option $5B        ; 195B lookup via $192F
    grammar_action $08        ; 195C descriptor · pass-switch
    grammar_call $08          ; 195D descriptor · pass-switch
    .byte $B4                 ; 195E lookup via $192F
    grammar_argument_depth $07 ; 195F descriptor · pass-switch
    .byte $06                 ; 1960 lookup via $192F
    grammar_option $5B        ; 1961 descriptor · pass-switch
    grammar_argument_depth $05 ; 1962 descriptor · pass-switch
    .byte $CA                 ; 1963 lookup via $192F
    grammar_call $05          ; 1964 descriptor · pass-switch
    .byte $00                 ; 1965 lookup via $192F
    grammar_option $5D        ; 1966 descriptor · pass-switch
    grammar_action $01        ; 1967 descriptor · pass-switch
    grammar_call $09          ; 1968 lookup via $192F
    .byte $2B                 ; 1969 lookup via $192F
    grammar_argument_depth $02 ; 196A lookup via $192F
    .byte $0C                 ; 196B lookup via $192F
    grammar_action $02        ; 196C lookup via $192F
    grammar_action $07        ; 196D lookup
    grammar_call $08          ; 196E lookup
    .byte $C6                 ; 196F lookup
    grammar_call $03          ; 1970 lookup
    .byte $7E                 ; 1971 lookup
    grammar_option $DD        ; 1972 lookup
    grammar_action $08        ; 1973 lookup
    grammar_action $0B        ; 1974 lookup
    grammar_call $08          ; 1975 lookup
    .byte $BB                 ; 1976 lookup
    grammar_argument_depth $04 ; 1977 lookup
    .byte $0D                 ; 1978 lookup
    grammar_action $0D        ; 1979 lookup
    grammar_call $03          ; 197A lookup
    .byte $7E                 ; 197B lookup
    grammar_option $DD        ; 197C lookup
    grammar_action $02        ; 197D lookup
    grammar_option $5B        ; 197E lookup
    grammar_call $04          ; 197F lookup
    .byte $F0                 ; 1980 lookup via $192F
    grammar_option $5D        ; 1981 lookup
    grammar_action $01        ; 1982 lookup
    grammar_call $07          ; 1983 lookup
    .byte $BE                 ; 1984 lookup
    grammar_action $02        ; 1985 lookup
    grammar_argument $02      ; 1986 lookup
    .byte $04                 ; 1987 lookup
    grammar_call $04          ; 1988 lookup
    .byte $14                 ; 1989 lookup
    grammar_action $01        ; 198A lookup
    grammar_argument $02      ; 198B lookup
    .byte $00                 ; 198C lookup
    grammar_option $E3        ; 198D lookup
    .byte $03                 ; 198E lookup
    .byte $94                 ; 198F unclassified
    .byte $81                 ; 1990 lookup
    grammar_call $03          ; 1991 lookup
    .byte $AA                 ; 1992 lookup
    grammar_action $02        ; 1993 lookup
    .byte $8B, $03, $A3, $8C, $DB, $A3, $03, $AA ; 1994 unclassified
    .byte $A5, $DA, $A3, $03, $86, $A5, $82 ; 199C unclassified
    grammar_argument $01      ; 19A3 lookup via $192F
    .byte $83                 ; 19A4 lookup via $192F
    grammar_argument $01      ; 19A5 lookup via $192F
    .byte $24                 ; 19A6 lookup via $192F
    grammar_call $03          ; 19A7 lookup via $192F
    .byte $86                 ; 19A8 lookup via $192F
    grammar_action $02        ; 19A9 lookup via $192F
    grammar_call $03          ; 19AA lookup
    .byte $B8                 ; 19AB lookup
    grammar_action $03        ; 19AC lookup
    grammar_argument $02      ; 19AD lookup
    .byte $24                 ; 19AE lookup
    grammar_action $00        ; 19AF lookup
    .byte $D5                 ; 19B0 lookup
    .byte $D8                 ; 19B1 lookup via $192F
    .byte $91                 ; 19B2 lookup
    .byte $83                 ; 19B3 lookup via $192F
    .byte $03                 ; 19B4 lookup
    .byte $B8                 ; 19B5 lookup via $192F
    .byte $84                 ; 19B6 lookup
    grammar_action $02        ; 19B7 lookup
    grammar_action $05        ; 19B8 lookup
    grammar_option $D9        ; 19B9 lookup
    .byte $91                 ; 19BA lookup
    .byte $83                 ; 19BB lookup via $192F
    .byte $86                 ; 19BC lookup
    grammar_action $0B        ; 19BD lookup
    grammar_call $03          ; 19BE lookup
    .byte $C2                 ; 19BF lookup
    grammar_action $0D        ; 19C0 lookup
    grammar_action $02        ; 19C1 lookup
    grammar_call $03          ; 19C2 lookup
    .byte $DF                 ; 19C3 lookup
    grammar_action $03        ; 19C4 lookup
    grammar_argument $02      ; 19C5 lookup
    .byte $03                 ; 19C6 lookup
    grammar_call $04          ; 19C7 lookup
    .byte $3C                 ; 19C8 lookup
    grammar_argument $01      ; 19C9 lookup
    .byte $04                 ; 19CA lookup via $192F
    grammar_action $0B        ; 19CB lookup
    grammar_call $04          ; 19CC lookup
    .byte $4B                 ; 19CD lookup via $192F
    grammar_action $0C        ; 19CE lookup
    grammar_action $04        ; 19CF lookup
    grammar_action $05        ; 19D0 lookup
    grammar_argument $02      ; 19D1 lookup
    .byte $03                 ; 19D2 lookup
    grammar_call $03          ; 19D3 lookup
    .byte $FF                 ; 19D4 lookup
    grammar_argument $01      ; 19D5 lookup
    .byte $83                 ; 19D6 lookup
    grammar_argument $01      ; 19D7 lookup
    .byte $24                 ; 19D8 lookup
    grammar_action $0B        ; 19D9 lookup
    grammar_call $04          ; 19DA lookup
    .byte $2A                 ; 19DB lookup
    grammar_action $0C        ; 19DC lookup
    grammar_action $06        ; 19DD lookup
    grammar_action $02        ; 19DE lookup
    grammar_option $28        ; 19DF lookup
    .byte $03                 ; 19E0 lookup
    .byte $86                 ; 19E1 lookup via $192F
    .byte $29, $81            ; 19E2 lookup
    grammar_argument $02      ; 19E4 lookup
    .byte $00                 ; 19E5 lookup
    grammar_call $03          ; 19E6 lookup
    .byte $FB                 ; 19E7 lookup via $192F
    grammar_argument $01      ; 19E8 descriptor · boolean-literal
    .byte $83                 ; 19E9 lookup via $192F
    grammar_action $01        ; 19EA descriptor · boolean-literal
    grammar_call $08          ; 19EB lookup
    .byte $B4                 ; 19EC lookup
    grammar_argument_depth $04 ; 19ED lookup
    .byte $0D                 ; 19EE lookup
    grammar_action $0B        ; 19EF lookup
    grammar_call $04          ; 19F0 lookup
    .byte $64                 ; 19F1 lookup
    grammar_action $0C        ; 19F2 lookup
    grammar_action $01        ; 19F3 lookup
    grammar_argument $01      ; 19F4 descriptor · pass-procedure
    .byte $04                 ; 19F5 lookup via $192F
    grammar_action $0B        ; 19F6 descriptor · pass-procedure
    grammar_call $04          ; 19F7 descriptor · pass-procedure
    .byte $2A                 ; 19F8 lookup via $192F
    grammar_action $0C        ; 19F9 descriptor · pass-procedure
    grammar_action $02        ; 19FA descriptor · pass-procedure
    grammar_option $E8        ; 19FB lookup via $192F
    grammar_action $01        ; 19FC descriptor · boolean-literal
    grammar_option $EA        ; 19FD lookup via $192F
    .byte $82                 ; 19FE lookup via $192F
    grammar_option $3D        ; 19FF lookup
