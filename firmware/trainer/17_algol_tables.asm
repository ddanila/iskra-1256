; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; ALGOL translation pages and embedded readers
; ============================================

; $1700 holds the offset of the call that starts at $16FF.
; Focus · ALGOL grammar 1 · Trace the page crossing from $16FF through two TABLE readers.
.org $1701
    grammar_argument_depth $01, $04 ; 1701 lookup via $1744
    grammar_action $02        ; 1703 lookup via $1744
    grammar_call $1821        ; 1704 lookup via $1744
    grammar_action $01        ; 1706 lookup via $1744
    grammar_argument_depth $07, $05 ; 1707 descriptor · shared-row
    grammar_depth $0B         ; 1709 descriptor · shared-row
    grammar_depth $0D         ; 170A descriptor · shared-row
    grammar_action $02        ; 170B descriptor · shared-row
; Try the type, name, parameters and КОД ($4B $4F $64). A Latin D
; has code $44. Only the successful trial reaches the second pass.
    grammar_action $07        ; 170C lookup
    grammar_call $16E4        ; 170D lookup
    grammar_call $1EC6        ; 170F descriptor · a-syntax-4
    grammar_call $1815        ; 1711 descriptor · a-syntax-4
    grammar_option $4B        ; 1713 descriptor · a-diagnostic-10
    grammar_option $4F        ; 1714 descriptor · bridge-af-real
    grammar_option $64        ; 1715 descriptor · bridge-af-real
    grammar_option $3B        ; 1716 descriptor · bridge-af-real
    grammar_action $08        ; 1717 descriptor · bridge-af-real
    grammar_call $16E4        ; 1718 descriptor · bridge-af-real
    grammar_call $1EC6        ; 171A descriptor · bridge-af-real
    grammar_argument_depth $02, $0A ; 171C descriptor · bridge-af-real
    grammar_depth $03         ; 171E descriptor · bridge-af-real
    grammar_argument_depth $00, $00 ; 171F descriptor · bridge-af-real
    grammar_call $1815        ; 1721 descriptor · bridge-af-real
    grammar_argument_depth $01, $01 ; 1723 descriptor · bridge-af-real
    grammar_option $4B        ; 1725 descriptor · bridge-af-real
    grammar_option $4F        ; 1726 descriptor · bridge-af-real
    grammar_option $64        ; 1727 descriptor · bridge-af-real
    grammar_depth $05         ; 1728 descriptor · bridge-af-real
    grammar_option $3B        ; 1729 descriptor · bridge-af-real
    grammar_action $02        ; 172A descriptor · bridge-af-real
; Replay the heading. Selector $0A processes the external name.
; The formals begin at $1815. Accept the marker again before returning.
    grammar_call $1EC6        ; 172B lookup
    grammar_argument_depth $02, $02 ; 172D lookup
    grammar_action $05        ; 172F lookup
    grammar_option $DD        ; 1730 lookup
    grammar_call $1C36        ; 1731 descriptor · a-syntax-5
    .byte $86                 ; 1733 lookup
    grammar_action $02        ; 1734 lookup
    grammar_action $07        ; 1735 lookup
    grammar_action $00        ; 1736 lookup
    .byte $F2, $F7            ; 1737 lookup
    grammar_action $08        ; 1739 lookup
    grammar_call $1746        ; 173A lookup
    grammar_action $01        ; 173C lookup
    grammar_argument_depth $04, $03 ; 173D lookup via $1744
    grammar_call $1759        ; 173F lookup via $1744
    grammar_argument_depth $04, $04 ; 1741 lookup via $1744
    grammar_action $02        ; 1743 lookup via $1744

; observed · Read a byte for ALGOL blocks and declarations at the offset in ACC
; Contract · With ACC holding the offset into page $17,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the two КОД checks in bridge-af-real.
read_block_grammar:
    TABLE                     ; 1744 ТАБ
    RET                       ; 1745 ВВ
    grammar_argument_depth $00, $00 ; 1746 lookup
    grammar_call $1789        ; 1748 lookup
    grammar_call $176B        ; 174A lookup
    grammar_action $03        ; 174C lookup
    grammar_call $1789        ; 174D lookup
    grammar_call $176B        ; 174F lookup
    grammar_action $04        ; 1751 lookup
    grammar_depth $00         ; 1752 lookup
    grammar_call $1759        ; 1753 lookup
    grammar_depth $08         ; 1755 lookup
    grammar_argument_depth $01, $03 ; 1756 lookup
    grammar_action $02        ; 1758 lookup
    grammar_call $18CA        ; 1759 lookup
    grammar_action $03        ; 175B lookup
    grammar_call $176B        ; 175C lookup
    grammar_call $18CA        ; 175E lookup
    grammar_action $04        ; 1760 lookup
    grammar_option $D4        ; 1761 lookup
    grammar_action $05        ; 1762 lookup
    grammar_action $07        ; 1763 lookup
    grammar_call $1778        ; 1764 lookup
    grammar_action $08        ; 1766 descriptor · a-syntax-7
    grammar_call $1771        ; 1767 descriptor · a-syntax-7
    grammar_action $06        ; 1769 descriptor · a-syntax-7
    grammar_action $02        ; 176A lookup
    grammar_option $3B        ; 176B lookup
    grammar_action $03        ; 176C lookup
    grammar_call $16C1        ; 176D lookup
    grammar_action $04        ; 176F descriptor · edit-comment
    grammar_action $02        ; 1770 lookup
    grammar_depth $04         ; 1771 descriptor · edit-comment
    grammar_action $03        ; 1772 descriptor · edit-comment
    grammar_call $1778        ; 1773 descriptor · edit-comment · COMMENT path
    grammar_action $04        ; 1775 descriptor · edit-comment
    grammar_depth $05         ; 1776 descriptor · edit-comment
    grammar_action $02        ; 1777 descriptor · edit-comment
    grammar_option $27        ; 1778 lookup
    .byte $81                 ; 1779 lookup
    grammar_call $177D        ; 177A lookup
    grammar_action $02        ; 177C descriptor · edit-format
    grammar_option $20        ; 177D lookup
    grammar_action $01        ; 177E descriptor · f-comment
    grammar_option $23        ; 177F lookup
    .byte $81                 ; 1780 lookup
    grammar_action $00        ; 1781 lookup
    .byte $28                 ; 1782 lookup
    .byte $3A                 ; 1783 lookup
    grammar_action $01        ; 1784 descriptor · a-syntax-7
    grammar_action $00        ; 1785 lookup
    .byte $3C, $7E            ; 1786 lookup
    grammar_action $02        ; 1788 descriptor · quoted-text
    grammar_argument $01, $04 ; 1789 lookup
    grammar_argument $01, $05 ; 178B lookup
    grammar_call $17A2        ; 178D lookup
    grammar_call $17AC        ; 178F lookup
    grammar_action $01        ; 1791 lookup
    grammar_option $F3        ; 1792 lookup
    grammar_argument $01, $15 ; 1793 lookup
    grammar_call $17C2        ; 1795 lookup
    grammar_action $01        ; 1797 lookup
    grammar_option $F7        ; 1798 lookup
    grammar_argument_depth $06, $05 ; 1799 lookup
    grammar_call $17FC        ; 179B lookup
    grammar_action $01        ; 179D lookup
    grammar_option $F2        ; 179E lookup
    grammar_call $18AA        ; 179F descriptor · pass-switch
    grammar_action $02        ; 17A1 descriptor · pass-switch
    grammar_option $F5        ; 17A2 lookup
    grammar_action $01        ; 17A3 lookup
    grammar_option $F4        ; 17A4 lookup
    grammar_argument $01, $15 ; 17A5 lookup
    grammar_action $01        ; 17A7 lookup
    grammar_option $F6        ; 17A8 lookup
    grammar_argument $01, $24 ; 17A9 descriptor · boolean-true
    grammar_action $02        ; 17AB descriptor · boolean-true
    grammar_option $F3        ; 17AC lookup
    grammar_call $17C2        ; 17AD descriptor · algol-indexed
    grammar_action $01        ; 17AF descriptor · algol-indexed
    grammar_option $F7        ; 17B0 lookup
    grammar_argument_depth $06, $04 ; 17B1 descriptor · value-function
    grammar_call $17FC        ; 17B3 descriptor · value-function
    grammar_action $01        ; 17B5 descriptor · value-function
    grammar_argument_depth $06, $02 ; 17B6 lookup
    grammar_call $172B        ; 17B8 lookup
    grammar_action $03        ; 17BA lookup
    grammar_option $2C        ; 17BB lookup
    grammar_argument_depth $05, $95 ; 17BC lookup
    grammar_call $172B        ; 17BE lookup
    grammar_action $04        ; 17C0 lookup
    grammar_action $02        ; 17C1 lookup
    grammar_argument_depth $06, $03 ; 17C2 lookup via $1744
    grammar_call $17D3        ; 17C4 lookup via $1744
    grammar_action $03        ; 17C6 lookup via $1744
    grammar_option $2C        ; 17C7 lookup via $1744
    grammar_argument_depth $05, $95 ; 17C8 descriptor · two-arrays · argument between array declarations
    grammar_call $17D3        ; 17CA descriptor · two-arrays · for the next declaration
    grammar_action $04        ; 17CC descriptor · two-arrays
    grammar_action $05        ; 17CD lookup via $1744
; ALGOL ARRAY can have := after the bounds. Use the same initializer
; list as FORTRAN DIMENSION, including the repeat prefix at $1C2D.
    grammar_option $DD        ; 17CE lookup via $1744
    grammar_call $1C1B        ; 17CF descriptor · init-pair
    grammar_action $06        ; 17D1 descriptor · init-pair
    grammar_action $02        ; 17D2 lookup via $1744
    grammar_call $1EC6        ; 17D3 lookup via $1744
    grammar_argument_depth $02, $02 ; 17D5 lookup via $1744
    grammar_depth $0B         ; 17D7 lookup via $1744
    grammar_call $17DC        ; 17D8 lookup via $1744
    grammar_depth $0D         ; 17DA lookup via $1744
    grammar_action $02        ; 17DB lookup via $1744
    grammar_option $2C        ; 17DC lookup via $1744
    grammar_call $17D3        ; 17DD descriptor · input-multidecl · for an additional array name
    grammar_action $01        ; 17DF descriptor · input-multidecl
    grammar_option $5B        ; 17E0 lookup via $1744
    grammar_argument_depth $00, $60 ; 17E1 lookup via $1744
    grammar_argument_depth $05, $CB ; 17E3 lookup via $1744
    grammar_argument_depth $03, $00 ; 17E5 lookup via $1744
    grammar_call $17F4        ; 17E7 lookup via $1744
    grammar_action $03        ; 17E9 lookup via $1744
    grammar_option $2C        ; 17EA lookup via $1744
    grammar_argument_depth $05, $95 ; 17EB lookup via $1744
    grammar_call $17F4        ; 17ED lookup via $1744
    grammar_action $04        ; 17EF lookup via $1744
    grammar_option $5D        ; 17F0 lookup via $1744
    grammar_argument_depth $01, $06 ; 17F1 lookup via $1744
    grammar_action $02        ; 17F3 lookup via $1744
    grammar_call $1B00        ; 17F4 lookup via $1744
    grammar_option $3A        ; 17F6 lookup via $1744
    grammar_depth $09         ; 17F7 lookup via $1744
    grammar_call $1B00        ; 17F8 lookup via $1744
    grammar_depth $0C         ; 17FA lookup via $1744
    grammar_action $02        ; 17FB lookup via $1744
    grammar_call $1EC6        ; 17FC lookup via $1744
    grammar_argument_depth $02, $02 ; 17FE lookup via $1744

; Focus · ALGOL grammar 2 · Compare the selected bytes with page $17.
.org $1800
    grammar_argument_depth $00, $00 ; 1800 lookup via $183A
    grammar_call $1807        ; 1802 lookup via $183A
    grammar_argument_depth $01, $02 ; 1804 lookup via $183A
    grammar_action $02        ; 1806 lookup via $183A
    grammar_depth $07         ; 1807 lookup via $183A
    grammar_depth $03         ; 1808 lookup via $183A
    grammar_call $1815        ; 1809 lookup via $183A
    grammar_argument_depth $04, $00 ; 180B lookup via $183A
    grammar_argument_depth $04, $0C ; 180D lookup via $183A
    grammar_call $18C5        ; 180F lookup via $183A
    grammar_argument_depth $01, $03 ; 1811 lookup via $183A
    grammar_depth $05         ; 1813 lookup via $183A
    grammar_action $02        ; 1814 lookup via $183A
    grammar_call $1821        ; 1815 lookup via $183A
    grammar_call $176B        ; 1817 lookup via $183A
    grammar_call $1856        ; 1819 lookup via $183A
    grammar_action $01        ; 181B lookup via $183A
    grammar_depth $0B         ; 181C descriptor · argument-missing
    grammar_depth $0D         ; 181D descriptor · argument-missing
    grammar_call $176B        ; 181E descriptor · argument-missing
    grammar_action $02        ; 1820 descriptor · argument-missing
    grammar_option $28        ; 1821 lookup via $183A
    grammar_argument_depth $06, $0F ; 1822 lookup via $183A
    grammar_argument $01, $04 ; 1824 lookup via $183A
    grammar_argument $01, $05 ; 1826 lookup via $183A
    grammar_depth $0B         ; 1828 lookup via $183A
    grammar_call $1834        ; 1829 lookup via $183A
    grammar_action $03        ; 182B lookup via $183A
    grammar_call $183C        ; 182C lookup via $183A
    grammar_call $1834        ; 182E descriptor · value-list
    grammar_action $04        ; 1830 descriptor · value-list
    grammar_option $29        ; 1831 lookup via $183A
    grammar_depth $0D         ; 1832 lookup via $183A
    grammar_action $02        ; 1833 lookup via $183A
    grammar_call $1EC6        ; 1834 lookup via $183A
    grammar_argument_depth $02, $01 ; 1836 lookup via $183A
    grammar_depth $0C         ; 1838 lookup via $183A
    grammar_action $02        ; 1839 lookup via $183A

; observed · Read a byte for ALGOL parameters and statements at the offset in ACC
; Contract · With ACC holding the offset into page $18,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the word delimiter at $1849 in sep-unequal.
read_parameter_grammar:
    TABLE                     ; 183A ТАБ
    RET                       ; 183B ВВ
; A comma is enough. Otherwise try a closing parenthesis followed by
; a letter, then re-read the full delimiter through $1849.
    grammar_option $2C        ; 183C lookup via $183A
    grammar_depth $09         ; 183D descriptor · argument-comma
    grammar_action $01        ; 183E descriptor · argument-comma
    grammar_action $07        ; 183F lookup via $183A
    grammar_argument $02, $00 ; 1840 lookup via $183A
    grammar_option $29        ; 1842 lookup via $183A
    grammar_call $1F16        ; 1843 lookup via $183A
    grammar_action $08        ; 1845 descriptor · sep-formal
    grammar_call $1849        ; 1846 descriptor · sep-formal
    grammar_action $02        ; 1848 descriptor · sep-formal
    grammar_option $29        ; 1849 descriptor · sep-formal
    grammar_depth $09         ; 184A descriptor · sep-formal
    grammar_depth $04         ; 184B descriptor · sep-formal
    grammar_call $1F16        ; 184C descriptor · sep-formal
    grammar_action $03        ; 184E descriptor · sep-formal
    grammar_call $1F16        ; 184F descriptor · sep-formal
    grammar_action $04        ; 1851 descriptor · sep-formal
    grammar_option $3A        ; 1852 descriptor · sep-formal
    grammar_option $28        ; 1853 descriptor · sep-formal
    grammar_depth $05         ; 1854 descriptor · sep-formal
    grammar_action $02        ; 1855 descriptor · sep-formal
; Match ) then at least one letter and finally :(. $1F16 checks
; each letter. The spellings on the formal and actual sides may differ.
    grammar_depth $0B         ; 1856 lookup via $183A
    grammar_action $05        ; 1857 lookup via $183A
    grammar_option $F0        ; 1858 lookup via $183A
    grammar_call $1868        ; 1859 descriptor · value-array
    grammar_action $06        ; 185B descriptor · value-array
    grammar_call $1876        ; 185C lookup via $183A
    grammar_call $189C        ; 185E lookup via $183A
    grammar_action $03        ; 1860 lookup via $183A
    grammar_call $1876        ; 1861 lookup via $183A
    grammar_call $189C        ; 1863 descriptor · value-list · in the formal parameter list
    grammar_action $04        ; 1865 descriptor · value-list
    grammar_depth $0D         ; 1866 lookup via $183A
    grammar_action $02        ; 1867 lookup via $183A
    grammar_call $1EC6        ; 1868 descriptor · value-array
    grammar_argument_depth $02, $0D ; 186A descriptor · value-array
    grammar_action $03        ; 186C descriptor · value-array
    grammar_option $2C        ; 186D descriptor · value-array
    grammar_call $1EC6        ; 186E descriptor · value-list · for another VALUE parameter
    grammar_argument_depth $02, $0D ; 1870 descriptor · value-list · argument for the VALUE list
    grammar_action $04        ; 1872 descriptor · value-list
    grammar_call $176B        ; 1873 descriptor · value-array
    grammar_action $02        ; 1875 descriptor · value-array
    grammar_argument $01, $04 ; 1876 lookup via $183A
    grammar_argument $01, $05 ; 1878 lookup via $183A
    grammar_call $17A2        ; 187A lookup via $183A
    grammar_call $1891        ; 187C lookup via $183A
    grammar_action $01        ; 187E lookup via $183A
    grammar_option $F3        ; 187F lookup via $183A
    grammar_argument $01, $15 ; 1880 descriptor · value-array-formal · argument after ARRAY
    grammar_argument_depth $06, $03 ; 1882 descriptor · value-array-formal · argument for ARRAY
    grammar_action $01        ; 1884 descriptor · value-array-formal
    grammar_option $F7        ; 1885 lookup via $183A
    grammar_argument_depth $06, $05 ; 1886 descriptor · pass-procedure · argument for PROCEDURE
    grammar_action $01        ; 1888 descriptor · pass-procedure
    grammar_option $F2        ; 1889 lookup via $183A
    grammar_argument_depth $06, $06 ; 188A descriptor · pass-switch · argument for SWITCH
    grammar_action $01        ; 188C descriptor · pass-switch
    grammar_option $F1        ; 188D lookup via $183A
    grammar_argument_depth $06, $07 ; 188E descriptor · label-scalar · argument for LABEL
    grammar_action $02        ; 1890 descriptor · label-scalar
    grammar_option $F3        ; 1891 lookup via $183A
    grammar_argument_depth $06, $03 ; 1892 descriptor · pass-integer-array · argument for a typed array
    grammar_action $01        ; 1894 descriptor · pass-integer-array
    grammar_option $F7        ; 1895 lookup via $183A
    grammar_argument_depth $06, $04 ; 1896 descriptor · pass-function · argument for a typed procedure
    grammar_action $01        ; 1898 descriptor · pass-function
    grammar_argument_depth $06, $02 ; 1899 lookup via $183A
    grammar_action $02        ; 189B lookup via $183A
    grammar_call $1EC6        ; 189C lookup via $183A
    grammar_argument_depth $02, $0E ; 189E lookup via $183A
    grammar_action $03        ; 18A0 lookup via $183A
    grammar_option $2C        ; 18A1 lookup via $183A
    grammar_call $1EC6        ; 18A2 descriptor · value-list · for another parameter name
    grammar_argument_depth $02, $0E ; 18A4 descriptor · value-list · argument for the type specification
    grammar_action $04        ; 18A6 descriptor · value-list
    grammar_call $176B        ; 18A7 lookup via $183A
    grammar_action $02        ; 18A9 lookup via $183A
    grammar_argument_depth $06, $06 ; 18AA descriptor · pass-switch
    grammar_call $1EC6        ; 18AC descriptor · pass-switch
    grammar_argument_depth $02, $02 ; 18AE descriptor · pass-switch
    grammar_depth $03         ; 18B0 descriptor · pass-switch
    grammar_option $DD        ; 18B1 descriptor · pass-switch
    grammar_depth $0B         ; 18B2 descriptor · pass-switch
    grammar_call $18BD        ; 18B3 descriptor · pass-switch
    grammar_action $03        ; 18B5 descriptor · pass-switch
    grammar_option $2C        ; 18B6 descriptor · pass-switch
    grammar_call $18BD        ; 18B7 descriptor · pass-switch
    grammar_action $04        ; 18B9 descriptor · pass-switch
    grammar_depth $0D         ; 18BA descriptor · pass-switch
    grammar_depth $05         ; 18BB descriptor · pass-switch
    grammar_action $02        ; 18BC descriptor · pass-switch
    grammar_call $1F2B        ; 18BD descriptor · pass-switch
    grammar_argument $01, $15 ; 18BF descriptor · pass-switch
    grammar_argument_depth $02, $0C ; 18C1 descriptor · pass-switch
    grammar_depth $0C         ; 18C3 descriptor · pass-switch
    grammar_action $02        ; 18C4 descriptor · pass-switch
    grammar_depth $00         ; 18C5 lookup
    grammar_call $18CA        ; 18C6 lookup
    grammar_depth $08         ; 18C8 lookup
    grammar_action $02        ; 18C9 lookup
    grammar_option $E3        ; 18CA lookup
    grammar_call $18DB        ; 18CB lookup
    grammar_action $01        ; 18CD lookup
    grammar_option $E2        ; 18CE lookup
    grammar_call $1901        ; 18CF lookup
    grammar_action $01        ; 18D1 lookup
    grammar_call $18F7        ; 18D2 lookup
    grammar_option $3A        ; 18D4 lookup
    grammar_call $18CA        ; 18D5 lookup
    grammar_action $01        ; 18D7 lookup
    grammar_call $1931        ; 18D8 lookup
    grammar_action $02        ; 18DA lookup
    grammar_call $19A3        ; 18DB lookup via $183A
    grammar_option $DB        ; 18DD lookup via $183A
    grammar_depth $03         ; 18DE lookup via $183A
    grammar_call $18EA        ; 18DF lookup via $183A
    grammar_depth $05         ; 18E1 lookup via $183A
    grammar_action $05        ; 18E2 lookup via $183A
    grammar_option $DA        ; 18E3 lookup via $183A
    grammar_depth $03         ; 18E4 lookup via $183A
    grammar_call $18CA        ; 18E5 lookup via $183A
    grammar_depth $05         ; 18E7 lookup via $183A
    grammar_action $06        ; 18E8 lookup via $183A
    grammar_action $02        ; 18E9 lookup via $183A
    grammar_call $18F7        ; 18EA lookup via $183A
; A label on a THEN statement re-enters the rule at $18EA.
    grammar_option $3A        ; 18EC goto-then · colon
    grammar_call $18EA        ; 18ED goto-then
    grammar_action $01        ; 18EF goto-then
    grammar_option $E2        ; 18F0 lookup via $183A
    grammar_call $1901        ; 18F1 descriptor · algol-primes
    grammar_action $01        ; 18F3 descriptor · algol-primes
    grammar_call $1931        ; 18F4 lookup via $183A
    grammar_action $02        ; 18F6 lookup via $183A
    grammar_action $07        ; 18F7 lookup
    grammar_call $1EC6        ; 18F8 lookup
    grammar_option $3A        ; 18FA lookup
    grammar_action $08        ; 18FB lookup
    grammar_call $1F2B        ; 18FC lookup
    grammar_argument_depth $02, $08 ; 18FE lookup

; Focus · ALGOL grammar 3 · Trace the last ALGOL reader into shared translation.
.org $1900
    grammar_action $02        ; 1900 lookup
    grammar_call $1EB4        ; 1901 lookup
    grammar_argument_depth $07, $02 ; 1903 lookup
    grammar_argument_depth $08, $04 ; 1905 lookup
    grammar_option $DD        ; 1907 lookup
    grammar_call $1914        ; 1908 lookup
    grammar_option $D3        ; 190A lookup
    grammar_depth $03         ; 190B lookup
    grammar_argument_depth $00, $40 ; 190C lookup
    grammar_call $18C5        ; 190E lookup
    grammar_argument_depth $01, $06 ; 1910 lookup
    grammar_depth $05         ; 1912 lookup
    grammar_action $02        ; 1913 lookup
    grammar_call $1A14        ; 1914 lookup
    grammar_call $1923        ; 1916 lookup
    grammar_action $05        ; 1918 lookup
    grammar_option $2C        ; 1919 lookup
    grammar_argument_depth $05, $92 ; 191A lookup
    grammar_depth $03         ; 191C lookup
    grammar_call $1914        ; 191D lookup
    grammar_argument_depth $04, $06 ; 191F lookup
    grammar_action $06        ; 1921 lookup
    grammar_action $02        ; 1922 lookup
    grammar_option $D0        ; 1923 lookup
    grammar_call $1A14        ; 1924 lookup
    grammar_option $D1        ; 1926 lookup
    grammar_call $1A14        ; 1927 lookup
    grammar_action $01        ; 1929 lookup
    grammar_option $D2        ; 192A lookup via $192F
    grammar_call $19A3        ; 192B descriptor · a-control-8
    grammar_action $01        ; 192D descriptor · a-control-8
    grammar_action $02        ; 192E lookup via $192F

; observed · Read a byte for control and Boolean expressions at the offset in ACC
; Contract · With ACC holding the offset into page $19,
;   return the ROM byte without changing flags or the grammar cursor.
;   See the literal at $19E8 in boolean-literal.
read_conditional_grammar:
    TABLE                     ; 192F ТАБ
    RET                       ; 1930 ВВ
    grammar_option $E9        ; 1931 lookup
    grammar_call $1958        ; 1932 lookup
    grammar_action $01        ; 1934 lookup
    grammar_option $E1        ; 1935 lookup
    grammar_action $03        ; 1936 lookup
    grammar_call $16C1        ; 1937 lookup
    .byte $84                 ; 1939 lookup
    grammar_call $1735        ; 193A lookup
    grammar_action $01        ; 193C lookup
    grammar_argument $01, $03 ; 193D lookup
    grammar_argument $01, $24 ; 193F lookup
    grammar_call $1F77        ; 1941 lookup
    grammar_action $03        ; 1943 lookup
    grammar_call $196D        ; 1944 lookup
    .byte $84                 ; 1946 lookup
    grammar_call $1986        ; 1947 lookup
    grammar_action $01        ; 1949 lookup
    grammar_call $1DCC        ; 194A lookup
    grammar_action $01        ; 194C lookup
    grammar_option $E5        ; 194D lookup
    grammar_call $1B54        ; 194E lookup
    grammar_option $29        ; 1950 lookup
    grammar_action $01        ; 1951 lookup
    grammar_option $E7        ; 1952 lookup
    grammar_call $1B69        ; 1953 lookup
    grammar_option $29        ; 1955 lookup
    grammar_action $01        ; 1956 lookup
    grammar_action $02        ; 1957 descriptor · edit-line
    grammar_action $07        ; 1958 lookup via $192F
    grammar_call $1EC6        ; 1959 lookup via $192F
    grammar_option $5B        ; 195B lookup via $192F
    grammar_action $08        ; 195C descriptor · pass-switch
    grammar_call $1EB4        ; 195D descriptor · pass-switch
    grammar_argument_depth $07, $06 ; 195F descriptor · pass-switch
    grammar_option $5B        ; 1961 descriptor · pass-switch
    grammar_argument_depth $05, $CA ; 1962 descriptor · pass-switch
    grammar_call $1B00        ; 1964 descriptor · pass-switch
    grammar_option $5D        ; 1966 descriptor · pass-switch
    grammar_action $01        ; 1967 descriptor · pass-switch
    grammar_call $1F2B        ; 1968 lookup via $192F
    grammar_argument_depth $02, $0C ; 196A lookup via $192F
    grammar_action $02        ; 196C lookup via $192F
    grammar_action $07        ; 196D lookup
    grammar_call $1EC6        ; 196E lookup
    grammar_call $197E        ; 1970 lookup
    grammar_option $DD        ; 1972 lookup
    grammar_action $08        ; 1973 lookup
    grammar_action $0B        ; 1974 lookup
    grammar_call $1EBB        ; 1975 lookup
    grammar_argument_depth $04, $0D ; 1977 lookup
    grammar_action $0D        ; 1979 lookup
    grammar_call $197E        ; 197A lookup
    grammar_option $DD        ; 197C lookup
    grammar_action $02        ; 197D lookup
    grammar_option $5B        ; 197E lookup
    grammar_call $1AF0        ; 197F lookup
    grammar_option $5D        ; 1981 lookup
    grammar_action $01        ; 1982 lookup
    grammar_call $1DBE        ; 1983 lookup
    grammar_action $02        ; 1985 lookup
    grammar_argument $02, $04 ; 1986 lookup
    grammar_call $1A14        ; 1988 lookup
    grammar_action $01        ; 198A lookup
    grammar_argument $02, $00 ; 198B lookup
    grammar_option $E3        ; 198D lookup
    grammar_call $1994        ; 198E conditional Boolean value
    grammar_action $01        ; 1990
    grammar_call $19AA        ; 1991 lookup
    grammar_action $02        ; 1993 lookup
; B:=IF TRUE THEN TRUE ELSE FALSE in choose-yes. The test re-enters
; through $19A3. The last arm can start another IF (choose-chain).
    grammar_action $0B        ; 1994
    grammar_call $19A3        ; 1995 condition
    grammar_action $0C        ; 1997
    grammar_option $DB        ; 1998 THEN
    grammar_depth $03         ; 1999
    grammar_call $19AA        ; 199A first arm
    grammar_depth $05         ; 199C
    grammar_option $DA        ; 199D ELSE
    grammar_depth $03         ; 199E
    grammar_call $1986        ; 199F second arm
    grammar_depth $05         ; 19A1
    grammar_action $02        ; 19A2
    grammar_argument $01, $83 ; 19A3 lookup via $192F
    grammar_argument $01, $24 ; 19A5 lookup via $192F
    grammar_call $1986        ; 19A7 lookup via $192F
    grammar_action $02        ; 19A9 lookup via $192F
    grammar_call $19B8        ; 19AA lookup
    grammar_action $03        ; 19AC lookup
    grammar_argument $02, $24 ; 19AD lookup
    grammar_action $00        ; 19AF lookup
    .byte $D5                 ; 19B0 lookup
    .byte $D8                 ; 19B1 lookup via $192F
    grammar_argument $01, $83 ; 19B2 descriptor · a-and-1
    grammar_call $19B8        ; 19B4 descriptor · a-and-1
    grammar_action $04        ; 19B6 descriptor · a-and-1
    grammar_action $02        ; 19B7 lookup
    grammar_action $05        ; 19B8 lookup
    grammar_option $D9        ; 19B9 lookup
    grammar_argument $01, $83 ; 19BA descriptor · a-control-4
    grammar_action $06        ; 19BC descriptor · a-control-4
    grammar_action $0B        ; 19BD lookup
    grammar_call $19C2        ; 19BE lookup
    grammar_action $0D        ; 19C0 lookup
    grammar_action $02        ; 19C1 lookup
    grammar_call $19DF        ; 19C2 lookup
    grammar_action $03        ; 19C4 lookup
    grammar_argument $02, $03 ; 19C5 lookup
    grammar_call $1A3C        ; 19C7 lookup
    grammar_argument $01, $04 ; 19C9 lookup
    grammar_action $0B        ; 19CB lookup
    grammar_call $1A4B        ; 19CC lookup
    grammar_action $0C        ; 19CE lookup
    grammar_action $04        ; 19CF lookup
    grammar_action $05        ; 19D0 lookup
    grammar_argument $02, $03 ; 19D1 lookup
    grammar_call $19FF        ; 19D3 lookup
    grammar_argument $01, $83 ; 19D5 lookup
    grammar_argument $01, $24 ; 19D7 lookup
    grammar_action $0B        ; 19D9 lookup
    grammar_call $1A2A        ; 19DA lookup
    grammar_action $0C        ; 19DC lookup
    grammar_action $06        ; 19DD lookup
    grammar_action $02        ; 19DE lookup
    grammar_option $28        ; 19DF lookup
    grammar_call $1986        ; 19E0 descriptor · a-syntax-8
    .byte $29, $81            ; 19E2 lookup
    grammar_argument $02, $00 ; 19E4 lookup
    grammar_call $19FB        ; 19E6 lookup
    grammar_argument $01, $83 ; 19E8 descriptor · boolean-literal
    grammar_action $01        ; 19EA descriptor · boolean-literal
    grammar_call $1EB4        ; 19EB lookup
    grammar_argument_depth $04, $0D ; 19ED lookup
    grammar_action $0B        ; 19EF lookup
    grammar_call $1A64        ; 19F0 lookup
    grammar_action $0C        ; 19F2 lookup
    grammar_action $01        ; 19F3 lookup
    grammar_argument $01, $04 ; 19F4 descriptor · pass-procedure
    grammar_action $0B        ; 19F6 descriptor · pass-procedure
    grammar_call $1A2A        ; 19F7 descriptor · pass-procedure
    grammar_action $0C        ; 19F9 descriptor · pass-procedure
    grammar_action $02        ; 19FA descriptor · pass-procedure
    grammar_option $E8        ; 19FB lookup via $192F
    grammar_action $01        ; 19FC descriptor · boolean-literal
    grammar_option $EA        ; 19FD lookup via $192F
    grammar_action $02        ; 19FE descriptor · a-and-1
    grammar_option $3D        ; 19FF lookup
