; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; ALGOL translation pages and embedded readers
; ============================================

; Focus · ALGOL grammar 1 · Follow the first language-specific TABLE read.
.org $1700
    .byte $96, $B1, $04, $82, $02, $21, $81, $B7 ; 1700 lookup via $1744
    .byte $05, $AB, $AD, $82  ; 1708 lookup via $1744
    .byte $87, $00, $E4, $08  ; 170C lookup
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
    .byte $4B, $4F, $64, $A5, $3B, $82, $08, $C6 ; 1725 lookup
    .byte $B2, $02, $85, $DD, $06 ; 172D lookup
    .byte $36                 ; 1732 lookup via $1744
    .byte $86, $82, $87, $80, $F2, $F7, $88, $01 ; 1733 lookup
    .byte $46, $81            ; 173B lookup
    .byte $B4, $03, $01, $59, $B4, $04, $82 ; 173D lookup via $1744

; observed · Read the indexed byte on ROM page $17
read_algol_first_grammar:
    TABLE                     ; 1744 ТАБ
    RET                       ; 1745 ВВ
    .byte $B0, $00, $01, $89, $01, $6B, $83, $01 ; 1746 lookup
    .byte $89, $01, $6B, $84, $A0, $01, $59, $A8 ; 174E lookup
    .byte $B1, $03, $82, $02, $CA, $83, $01, $6B ; 1756 lookup
    .byte $02, $CA, $84, $D4, $85, $87, $01, $78 ; 175E lookup
    .byte $88, $01            ; 1766 lookup
    .byte $71                 ; 1768 lookup via $1744
    .byte $86, $82, $3B, $83, $00, $C1, $84, $82 ; 1769 lookup
    .byte $A4, $83, $01, $78, $84, $A5, $82 ; 1771 lookup via $1744
    .byte $27, $81, $01, $7D, $82, $20, $81, $23 ; 1778 lookup
    .byte $81, $80, $28, $3A, $81, $80, $3C, $7E ; 1780 lookup
    .byte $82, $91, $04, $91, $05, $01, $A2, $01 ; 1788 lookup
    .byte $AC, $81, $F3, $91  ; 1790 lookup
    .byte $15                 ; 1794 lookup via $1744
    .byte $01                 ; 1795 lookup
    .byte $C2                 ; 1796 lookup via $1744
    .byte $81, $F7, $B6       ; 1797 lookup
    .byte $05                 ; 179A lookup via $1744
    .byte $01                 ; 179B lookup
    .byte $FC                 ; 179C lookup via $1744
    .byte $81, $F2, $02       ; 179D lookup
    .byte $AA                 ; 17A0 lookup via $1744
    .byte $82, $F5, $81, $F4, $91, $15, $81, $F6 ; 17A1 lookup
    .byte $91                 ; 17A9 lookup
    .byte $24                 ; 17AA lookup via $1744
    .byte $82, $F3, $01       ; 17AB lookup
    .byte $C2                 ; 17AE lookup via $1744
    .byte $81, $F7, $B6       ; 17AF lookup
    .byte $04                 ; 17B2 lookup via $1744
    .byte $01                 ; 17B3 lookup
    .byte $FC                 ; 17B4 lookup via $1744
    .byte $81, $B6, $02, $01, $2B, $83, $2C, $B5 ; 17B5 lookup
    .byte $95                 ; 17BD lookup via $1744
    .byte $01                 ; 17BE lookup
    .byte $2B                 ; 17BF lookup via $1744
    .byte $84, $82            ; 17C0 lookup
    .byte $B6, $03, $01, $D3, $83, $2C, $B5 ; 17C2 lookup via $1744
    .byte $95                 ; 17C9 unclassified
    .byte $01                 ; 17CA lookup via $1744
    .byte $D3                 ; 17CB unclassified
    .byte $84, $85, $DD, $06  ; 17CC lookup via $1744
    .byte $1B                 ; 17D0 unclassified
    .byte $86                 ; 17D1 lookup via $1744
    .byte $82, $08, $C6, $B2, $02, $AB, $01, $DC ; 17D2 lookup via $1744
    .byte $AD, $82, $2C, $01  ; 17DA lookup via $1744
    .byte $D3                 ; 17DE unclassified
    .byte $81, $5B, $B0       ; 17DF lookup via $1744
    .byte $60, $B5, $CB, $B3, $00, $01, $F4, $83 ; 17E2 lookup via $1744
    .byte $2C, $B5, $95, $01, $F4, $84, $5D, $B1 ; 17EA lookup via $1744
    .byte $06, $82, $05, $00, $3A, $A9, $05, $00 ; 17F2 lookup via $1744
    .byte $AC, $82, $08, $C6, $B2, $02 ; 17FA lookup via $1744

; Focus · ALGOL grammar 2 · Compare the selected bytes with page $17.
.org $1800
    .byte $B0, $00, $02, $07, $B1, $02, $82, $A7 ; 1800 lookup via $183A
    .byte $A3, $02, $15, $B4, $00, $B4, $0C, $02 ; 1808 lookup via $183A
    .byte $C5, $B1, $03, $A5, $82, $02, $21, $01 ; 1810 lookup via $183A
    .byte $6B, $02, $56, $81, $AB, $AD, $01, $6B ; 1818 lookup via $183A
    .byte $82, $28, $B6, $0F, $91, $04, $91, $05 ; 1820 lookup via $183A
    .byte $AB, $02, $34, $83, $02, $3C, $02, $34 ; 1828 lookup via $183A
    .byte $84, $29, $AD, $82, $08, $C6, $B2, $01 ; 1830 lookup via $183A
    .byte $AC, $82            ; 1838 lookup via $183A

; observed · Read the indexed byte on ROM page $18
read_algol_second_grammar:
    TABLE                     ; 183A ТАБ
    RET                       ; 183B ВВ
    .byte $2C, $A9, $81, $87, $92, $00, $29, $09 ; 183C lookup via $183A
    .byte $16, $88, $02       ; 1844 lookup via $183A
    .byte $49                 ; 1847 unclassified
    .byte $82                 ; 1848 lookup via $183A
    .byte $29, $A9, $A4       ; 1849 unclassified
    .byte $09, $16, $83, $09, $16, $84, $3A, $28 ; 184C unclassified
    .byte $A5, $82            ; 1854 unclassified
    .byte $AB, $85, $F0, $02, $68, $86 ; 1856 lookup via $183A
    .byte $02, $76, $02, $9C, $83, $02, $76, $02 ; 185C lookup via $183A
    .byte $9C                 ; 1864 unclassified
    .byte $84, $AD, $82, $08, $C6, $B2, $0D ; 1865 lookup via $183A
    .byte $83, $2C, $08       ; 186C lookup via $183A
    .byte $C6                 ; 186F unclassified
    .byte $B2                 ; 1870 lookup via $183A
    .byte $0D                 ; 1871 unclassified
    .byte $84, $01            ; 1872 lookup via $183A
    .byte $6B, $82, $91, $04, $91, $05, $01, $A2 ; 1874 lookup via $183A
    .byte $02, $91, $81, $F3, $91 ; 187C lookup via $183A
    .byte $15                 ; 1881 unclassified
    .byte $B6                 ; 1882 lookup via $183A
    .byte $03                 ; 1883 unclassified
    .byte $81, $F7, $B6       ; 1884 lookup via $183A
    .byte $05                 ; 1887 unclassified
    .byte $81, $F2, $B6       ; 1888 lookup via $183A
    .byte $06                 ; 188B unclassified
    .byte $81, $F1, $B6       ; 188C lookup via $183A
    .byte $07                 ; 188F unclassified
    .byte $82, $F3, $B6       ; 1890 lookup via $183A
    .byte $03                 ; 1893 unclassified
    .byte $81, $F7, $B6       ; 1894 lookup via $183A
    .byte $04                 ; 1897 unclassified
    .byte $81, $B6, $02, $82  ; 1898 lookup via $183A
    .byte $08, $C6, $B2, $0E, $83, $2C, $08 ; 189C lookup via $183A
    .byte $C6                 ; 18A3 unclassified
    .byte $B2                 ; 18A4 lookup via $183A
    .byte $0E                 ; 18A5 unclassified
    .byte $84, $01, $6B, $82, $B6, $06 ; 18A6 lookup via $183A
    .byte $08, $C6, $B2, $02, $A3, $DD, $AB, $02 ; 18AC lookup via $183A
    .byte $BD, $83, $2C, $02, $BD, $84, $AD, $A5 ; 18B4 lookup via $183A
    .byte $82, $09, $2B, $91, $15, $B2, $0C, $AC ; 18BC lookup via $183A
    .byte $82                 ; 18C4 lookup via $183A
    .byte $A0, $02, $CA, $A8, $82, $E3, $02 ; 18C5 lookup
    .byte $DB                 ; 18CC lookup via $183A
    .byte $81, $E2, $03, $01, $81, $02, $F7, $3A ; 18CD lookup
    .byte $02                 ; 18D5 lookup
    .byte $CA                 ; 18D6 lookup via $183A
    .byte $81, $03, $31, $82  ; 18D7 lookup
    .byte $03, $A3, $DB, $A3, $02, $EA, $A5, $85 ; 18DB lookup via $183A
    .byte $DA, $A3, $02, $CA, $A5, $86, $82, $02 ; 18E3 lookup via $183A
    .byte $F7, $3A, $02       ; 18EB lookup via $183A
    .byte $EA                 ; 18EE unclassified
    .byte $81, $E2, $03, $01  ; 18EF lookup via $183A
    .byte $81, $03, $31, $82  ; 18F3 lookup via $183A
    .byte $87, $08, $C6, $3A, $88, $09 ; 18F7 lookup
    .byte $2B                 ; 18FD lookup via $183A
    .byte $B2                 ; 18FE lookup
    .byte $08                 ; 18FF lookup via $183A

; Focus · ALGOL grammar 3 · Trace the last ALGOL reader into shared translation.
.org $1900
    .byte $82, $08, $B4, $B7, $02, $B8, $04, $DD ; 1900 lookup
    .byte $03, $14, $D3, $A3, $B0, $40, $02, $C5 ; 1908 lookup
    .byte $B1, $06, $A5, $82, $04, $14, $03, $23 ; 1910 lookup
    .byte $85, $2C, $B5       ; 1918 lookup
    .byte $92                 ; 191B lookup via $192F
    .byte $A3, $03            ; 191C lookup
    .byte $14                 ; 191E lookup via $192F
    .byte $B4                 ; 191F lookup
    .byte $06                 ; 1920 lookup via $192F
    .byte $86, $82, $D0, $04, $14, $D1, $04, $14 ; 1921 lookup
    .byte $81                 ; 1929 lookup
    .byte $D2, $03, $A3, $81, $82 ; 192A lookup via $192F

; observed · Read the indexed byte on ROM page $19
read_algol_third_grammar:
    TABLE                     ; 192F ТАБ
    RET                       ; 1930 ВВ
    .byte $E9, $03            ; 1931 lookup
    .byte $58                 ; 1933 lookup via $192F
    .byte $81, $E1, $83, $00  ; 1934 lookup
    .byte $C1                 ; 1938 lookup via $192F
    .byte $84, $01            ; 1939 lookup
    .byte $35                 ; 193B lookup via $192F
    .byte $81, $91, $03, $91, $24, $09, $77, $83 ; 193C lookup
    .byte $03, $6D, $84, $03, $86, $81, $07, $CC ; 1944 lookup
    .byte $81, $E5, $05, $54, $29, $81, $E7, $05 ; 194C lookup
    .byte $69, $29, $81       ; 1954 lookup
    .byte $82, $87, $08, $C6, $5B, $88, $08, $B4 ; 1957 lookup via $192F
    .byte $B7, $06, $5B, $B5, $CA, $05, $00, $5D ; 195F lookup via $192F
    .byte $81, $09, $2B, $B2, $0C, $82 ; 1967 lookup via $192F
    .byte $87, $08, $C6, $03, $7E, $DD, $88, $8B ; 196D lookup
    .byte $08, $BB, $B4, $0D, $8D, $03, $7E, $DD ; 1975 lookup
    .byte $82, $5B, $04       ; 197D lookup
    .byte $F0                 ; 1980 lookup via $192F
    .byte $5D, $81, $07, $BE, $82, $92, $04, $04 ; 1981 lookup
    .byte $14, $81, $92, $00, $E3, $03 ; 1989 lookup
    .byte $94                 ; 198F unclassified
    .byte $81, $03, $AA, $82  ; 1990 lookup
    .byte $8B, $03, $A3, $8C, $DB, $A3, $03, $AA ; 1994 unclassified
    .byte $A5, $DA, $A3, $03, $86, $A5, $82 ; 199C unclassified
    .byte $91                 ; 19A3 lookup via $192F
    .byte $83, $91, $24, $03, $86, $82 ; 19A4 lookup via $192F
    .byte $03, $B8, $83, $92, $24, $80, $D5 ; 19AA lookup
    .byte $D8                 ; 19B1 lookup via $192F
    .byte $91                 ; 19B2 lookup
    .byte $83                 ; 19B3 lookup via $192F
    .byte $03                 ; 19B4 lookup
    .byte $B8                 ; 19B5 lookup via $192F
    .byte $84, $82, $85, $D9, $91 ; 19B6 lookup
    .byte $83                 ; 19BB lookup via $192F
    .byte $86, $8B, $03, $C2, $8D, $82, $03, $DF ; 19BC lookup
    .byte $83, $92, $03, $04, $3C, $91 ; 19C4 lookup
    .byte $04                 ; 19CA lookup via $192F
    .byte $8B, $04            ; 19CB lookup
    .byte $4B                 ; 19CD lookup via $192F
    .byte $8C, $84, $85, $92, $03, $03, $FF, $91 ; 19CE lookup
    .byte $83, $91, $24, $8B, $04, $2A, $8C, $86 ; 19D6 lookup
    .byte $82, $28, $03       ; 19DE lookup
    .byte $86                 ; 19E1 lookup via $192F
    .byte $29, $81, $92, $00, $03 ; 19E2 lookup
    .byte $FB                 ; 19E7 lookup via $192F
    .byte $91                 ; 19E8 lookup
    .byte $83                 ; 19E9 lookup via $192F
    .byte $81, $08, $B4, $B4, $0D, $8B, $04, $64 ; 19EA lookup
    .byte $8C, $81            ; 19F2 lookup
    .byte $91, $04, $8B, $04, $2A, $8C, $82, $E8 ; 19F4 lookup via $192F
    .byte $81, $EA, $82       ; 19FC lookup via $192F
    .byte $3D                 ; 19FF lookup
