; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $1800

; Traced | reads $66
sub_1800:
    BANK                      ; 1800 УСП
    CALL sub_3400             ; 1801 ПВ
    SUBK 1                    ; 1803 −К
    ADD [$66]                 ; 1804 +Я
    BW2 branch_18F7           ; 1806 УП2
    CALL sub_0714             ; 1808 ПВ
    BANK                      ; 180A УСП
    CALL warm_prompt          ; 180B ПВ

; Traced
sub_180D:
    ADDK 1                    ; 180D +К

; Traced
sub_180E:
    ADDK 1                    ; 180E +К

; Traced
sub_180F:
    ADDK 1                    ; 180F +К

; Traced | writes $1C
sub_1810:
    ST.L A4                   ; 1810 ↑МА

; Traced | reads $1B,$1C
call_00C5_1811:
    CALL sub_00C5             ; 1811 ПВ
    BNW1 branch_1817          ; 1813 УП0
    CALL call_10D6_015A       ; 1815 ПВ

branch_1817:
    CALL save_work_position   ; 1817 ПВ
    SUB.H A3                  ; 1819 −СА
    BW1 call_068C_1832        ; 181A УП1
    ADD.L A4                  ; 181C +МА
    DISPATCH $18              ; 181D ПК
    .byte lo(call_0741_1823)  ; 181F dispatch offsets
    .byte $27                 ; 1820 unclassified
    .byte lo(call_069A_1830), lo(call_069A_1830) ; 1821 dispatch offsets

; Traced
call_0741_1823:
    CALL sub_0741             ; 1823 ПВ
    JMP call_069A_1830        ; 1825 БП
    .byte $44, $2E, $2E, $1A, $45, $2F, $30, $1A ; 1827 unclassified
    .byte $3A                 ; 182F unclassified

; Traced
call_069A_1830:
    CALL call_0D2F_069A       ; 1830 ПВ

; Traced | reads $1B,$7E,$80 | writes $18,$80 | devices $01
call_068C_1832:
    CALL device_io_068C       ; 1832 ПВ
    ADD [$80]                 ; 1834 +Я
    ADDK.ST 1                 ; 1836 +К↑
    BNW1 branch_1871          ; 1837 УП0
    SUBK.ST 1                 ; 1839 −К↑

; observed · POLL and BW2 at 183A–183B
; Traced | reads $1B,$1D,$1F,$7E | writes $18,$1F,$2D | devices $00,$01,$09
keyboard_poll:
    POLL                      ; 183A Опрос
    BW2 key_ready             ; 183B УП2

loop_183D:
    CALL call_16F7_0089       ; 183D ПВ
    ADD.H A3                  ; 183F +СА
    DISPATCH $18              ; 1840 ПК
    .byte lo(case_1845), lo(keyboard_poll), lo(call_0060_1848) ; 1842 dispatch offsets

; Traced
case_1845:
    BANK                      ; 1845 УСП
    CALL end_check            ; 1846 ПВ

; Traced | reads $1B,$1D,$1F,$7E | writes $18,$1F,$2D | devices $00,$01,$09
call_0060_1848:
    CALL sub_0060             ; 1848 ПВ
    PAGE                      ; 184A УСМ ?

; observed · Taken keyboard branch from 183B
key_ready:
    ORI $90                   ; 184B ∨
    ST A7                     ; 184D ↑А
    ST BD                     ; 184E ↑В

loop_184F:
    CALL previous_program_byte ; 184F ПВ
    ADD A5                    ; 1851 +А
    XCHG                      ; 1852 Обмен
    ST A0                     ; 1853 ↑А
    IO                        ; 1854 Вызов
    XORI $06                  ; 1855 ДС
    BNW1 branch_186D          ; 1857 УП0
    ORI $FB                   ; 1859 ∨ ?
    ST [$80]                  ; 185B ↑Я ?
    ADD.H A3                  ; 185D +СА ?
    XORI $01                  ; 185E ДС ?
    BNW1 branch_1869          ; 1860 УП0 ?
    ADD A5                    ; 1862 +А ?
    ST [$10]                  ; 1863 ↑Я ?
    SUBK 1                    ; 1865 −К ?
    ST.L A3                   ; 1866 ↑МА ?
    CALL sub_05C5             ; 1867 ПВ ?

branch_1869:
    CALL sub_16F7             ; 1869 ПВ ?
    CALL sub_1D22             ; 186B ПВ ?

branch_186D:
    ADD A7                    ; 186D +А
    ADDK 3                    ; 186E +К
    BW1 loop_184F             ; 186F УП1

branch_1871:
    ADD [$7E]                 ; 1871 +Я
    XCHG                      ; 1873 Обмен
    ST A0                     ; 1874 ↑А

; observed · Device 1 selection
select_keyboard:
    IO                        ; 1875 Вызов
    XORI $06                  ; 1876 ДС
    BNW1 loop_183D            ; 1878 УП0
    ADD.H A3                  ; 187A +СА
    XORI $01                  ; 187B ДС
    BNW1 branch_1880          ; 187D УП0
    RET                       ; 187F ВВ

branch_1880:
    ADDK 4                    ; 1880 +К

; observed · Command 4 during keyboard scan
keyboard_status:
    IO                        ; 1881 Вызов
    XCHG                      ; 1882 Обмен
    XORI $4E                  ; 1883 ДС
    BNW1 loop_183D            ; 1885 УП0
    CALL call_0540_1A10       ; 1887 ПВ
    CALL call_057D_13F9       ; 1889 ПВ
    PAGE                      ; 188B УСМ ?

; Traced | reads 14 addresses | writes 5 addresses
call_0914_188C:
    CALL previous_program_byte ; 188C ПВ
    CALL sub_12E7             ; 188E ПВ
    BNW1 branch_1896          ; 1890 УП0
    CALL sub_1C7B             ; 1892 ПВ ?
    JMP branch_18A3           ; 1894 БП ?

branch_1896:
    CALL sub_12EB             ; 1896 ПВ
    BNW1 branch_189E          ; 1898 УП0
    CALL call_0914_0DCD       ; 189A ПВ
    JMP branch_18A3           ; 189C БП

branch_189E:
    CALL call_0914_043E       ; 189E ПВ ?
    ST B3                     ; 18A0 ↑В ?
    ADDK 1                    ; 18A1 +К ?
    ST B5                     ; 18A2 ↑В ?

branch_18A3:
    ADD A2                    ; 18A3 +А
    ST BE                     ; 18A4 ↑В
    SUBK 1                    ; 18A5 −К
    ST B2                     ; 18A6 ↑В
    CALL call_0914_043E       ; 18A7 ПВ
    ADD BE                    ; 18A9 +В
    ST A2                     ; 18AA ↑А
    ADD B5                    ; 18AB +В
    ST BE                     ; 18AC ↑В
    SUB B5                    ; 18AD −В
    BW2 branch_18F4           ; 18AE УП2

loop_18B0:
    ADD B5                    ; 18B0 +В
    SUBK.ST 1                 ; 18B1 −К↑
    BW2 loop_18B7             ; 18B2 УП2
    ST A1                     ; 18B4 ↑А
    JMP branch_18C4           ; 18B5 БП

loop_18B7:
    ADD B3                    ; 18B7 +В
    PAGE                      ; 18B8 УСМ
    ADD [A2]                  ; 18B9 +(А)
    SUB A1                    ; 18BA −А
    SUBK 1                    ; 18BB −К
    BW2 branch_18DC           ; 18BC УП2
    SUB B5                    ; 18BE −В
    BW2 branch_18E0           ; 18BF УП2

loop_18C1:
    ADD BE                    ; 18C1 +В
    SUB B5                    ; 18C2 −В
    ST A1                     ; 18C3 ↑А

branch_18C4:
    ADD A1                    ; 18C4 +А
    ST BE                     ; 18C5 ↑В

loop_18C6:
    CALL call_0914_041F       ; 18C6 ПВ
    BW2 branch_18D3           ; 18C8 УП2
    SUB B2                    ; 18CA −В ?
    BW2 branch_18F9           ; 18CB УП2 ?
    ADD BE                    ; 18CD +В ?
    ST [A2]                   ; 18CE ↑(А) ?
    CALL sub_134F             ; 18CF ПВ ?
    JMP sub_1810              ; 18D1 БП ?

branch_18D3:
    SUB B2                    ; 18D3 −В
    BW2 branch_18E8           ; 18D4 УП2
    CALL sub_134F             ; 18D6 ПВ

loop_18D8:
    CALL sub_1748             ; 18D8 ПВ
    JMP sub_1810              ; 18DA БП

branch_18DC:
    CALL sub_04F3             ; 18DC ПВ
    JMP loop_18B0             ; 18DE БП

branch_18E0:
    ADD BE                    ; 18E0 +В ?
    XORI $00                  ; 18E1 ДС ?
    BNW1 loop_18C1            ; 18E3 УП0 ?
    ST B2                     ; 18E5 ↑В ?
    JMP loop_18C6             ; 18E6 БП ?

branch_18E8:
    ADDK 2                    ; 18E8 +К ?
    ST [$11]                  ; 18E9 ↑Я ?
    ADDI $56                  ; 18EB +С ?
    ST A2                     ; 18ED ↑А ?
    CALL call_1C1D_0922       ; 18EE ПВ ?
    CALL call_123C_1353       ; 18F0 ПВ ?
    JMP loop_18D8             ; 18F2 БП ?

branch_18F4:
    SUBK.ST 1                 ; 18F4 −К↑ ?
    JMP loop_18B7             ; 18F5 БП ?

branch_18F7:
    CALL sub_0167             ; 18F7 ПВ ?

branch_18F9:
    CALL sub_13DB             ; 18F9 ПВ ?

; Traced
sub_18FB:
    BANK                      ; 18FB УСП
    CALL count_delete         ; 18FC ПВ
    RET                       ; 18FE ВВ
    .byte $00                 ; 18FF unclassified

.org $1900

; Traced | writes $1A
store_a2_1900:
    ST A2                     ; 1900 ↑А

; Traced | reads $1A | writes $1A
sub_1901:
    ADD A2                    ; 1901 +А
    ADD A2                    ; 1902 +А
    ADD A2                    ; 1903 +А
    ADD A2                    ; 1904 +А
    ST A2                     ; 1905 ↑А
    ADD A2                    ; 1906 +А
    ADD A2                    ; 1907 +А
    ST A2                     ; 1908 ↑А
    RET                       ; 1909 ВВ

; Traced | reads $18,$1D | writes $18,$1C
call_0914_190A:
    CALL previous_program_byte ; 190A ПВ
    ADD A5                    ; 190C +А
    ST A0                     ; 190D ↑А
    CALL previous_program_byte ; 190E ПВ
    ADDK 3                    ; 1910 +К
    ST.L A4                   ; 1911 ↑МА
    ADD A0                    ; 1912 +А
    DISPATCH $19              ; 1913 ПК
    .byte lo(case_1929), lo(case_1961), lo(case_1933), lo(case_196D) ; 1915 dispatch offsets
    .byte $8A, $94, $99, $A3, $AA, $AF, $B9, $BE ; 1919 unclassified
    .byte lo(case_19C3)       ; 1921 dispatch offsets
    .byte $CD, $D7            ; 1922 unclassified
    .byte lo(case_19DC), lo(case_19E1), lo(device_io_19E8) ; 1924 dispatch offsets
    .byte $F2, $FD            ; 1927 unclassified

; Traced | reads $1D | writes $3C,$3D
case_1929:
    ADD A5                    ; 1929 +А
    ST [$3D]                  ; 192A ↑Я
    CALL previous_program_byte ; 192C ПВ
    ADD A5                    ; 192E +А
    ST [$3C]                  ; 192F ↑Я
    JMP branch_19D5           ; 1931 БП

; Traced | reads $1B,$1D | writes $1C,$21,$3E
case_1933:
    SUB A5                    ; 1933 −А
    BW2 branch_193D           ; 1934 УП2
    SUB A5                    ; 1936 −А
    ADDI $0A                  ; 1937 +С
    BW2 branch_193D           ; 1939 УП2
    JMP branch_194F           ; 193B БП

branch_193D:
    ADD A5                    ; 193D +А
    DISPATCH $19              ; 193E ПК
    .byte lo(case_194B)       ; 1940 dispatch offsets
    .byte $4B, $4B, $4B       ; 1941 unclassified
    .byte lo(case_194B), lo(case_194C), lo(case_194C) ; 1944 dispatch offsets
    .byte $4D                 ; 1947 unclassified
    .byte lo(case_194D)       ; 1948 dispatch offsets
    .byte $4E                 ; 1949 unclassified
    .byte lo(case_194E)       ; 194A dispatch offsets

; Traced
case_194B:
    ADDK 1                    ; 194B +К

; Traced
case_194C:
    ADDK 1                    ; 194C +К

; Traced
case_194D:
    ADDK 1                    ; 194D +К

; Traced | reads $1B,$1D | writes $1C,$21,$3E
case_194E:
    ADDK 1                    ; 194E +К

branch_194F:
    ADDK 1                    ; 194F +К
    ST B1                     ; 1950 ↑В
    CALL previous_program_byte ; 1951 ПВ
    ADD A5                    ; 1953 +А
    ST [$3E]                  ; 1954 ↑Я
    CALL sub_07AA             ; 1956 ПВ

loop_1958:
    ADDK 3                    ; 1958 +К
    ST.L A4                   ; 1959 ↑МА
    ADD.H A3                  ; 195A +СА
    XORI $01                  ; 195B ДС
    BNW1 branch_19D5          ; 195D УП0
    CALL call_1E90_01C1       ; 195F ПВ

; Traced | reads $1B,$1D | writes $1C,$3F,$49
case_1961:
    ADD A5                    ; 1961 +А
    ST [$49]                  ; 1962 ↑Я
    CALL previous_program_byte ; 1964 ПВ
    ADD A5                    ; 1966 +А
    ST [$3F]                  ; 1967 ↑Я
    CALL sub_0794             ; 1969 ПВ
    JMP loop_1958             ; 196B БП

; Traced | reads $1D | writes $40,$44
case_196D:
    ADD A5                    ; 196D +А
    ST [$40]                  ; 196E ↑Я
    CALL previous_program_byte ; 1970 ПВ
    ADD A5                    ; 1972 +А
    ST [$44]                  ; 1973 ↑Я
    JMP branch_19D5           ; 1975 БП

loop_1977:
    ADDI $DF                  ; 1977 +С
    ADD A5                    ; 1979 +А
    BW2 branch_1982           ; 197A УП2
    CALL call_1E3F_0800       ; 197C ПВ
    ADDI $20                  ; 197E +С
    JMP branch_1986           ; 1980 БП

branch_1982:
    CALL call_1E3E_0804       ; 1982 ПВ
    ADDI $40                  ; 1984 +С

branch_1986:
    ST [$45]                  ; 1986 ↑Я
    JMP branch_19D5           ; 1988 БП
    .byte $B5, $25, $41, $09, $14, $B5, $25, $4D ; 198A unclassified
    .byte $2F, $D5, $B5, $25, $42, $2F, $A6, $B5 ; 1992 unclassified
    .byte $25, $5D, $09, $14, $B5, $25, $67, $2F ; 199A unclassified
    .byte $D5, $B5, $25, $5E  ; 19A2 unclassified

loop_19A6:
    CALL sub_0BC2             ; 19A6 ПВ
    JMP branch_19D5           ; 19A8 БП
    .byte $B5, $25, $43, $2F, $A6, $B5, $25, $61 ; 19AA unclassified
    .byte $09, $14, $B5, $25, $83, $18, $0D, $B5 ; 19B2 unclassified
    .byte $25, $62, $2F, $A6, $B5, $25, $63, $2F ; 19BA unclassified
    .byte $A6                 ; 19C2 unclassified

; Traced | reads $1D | writes $64,$69
case_19C3:
    ADD A5                    ; 19C3 +А
    ST [$64]                  ; 19C4 ↑Я
    CALL previous_program_byte ; 19C6 ПВ
    ADD A5                    ; 19C8 +А
    ST [$69]                  ; 19C9 ↑Я
    JMP branch_19D5           ; 19CB БП
    .byte $B5, $25, $65, $09, $14, $B5, $25, $6A ; 19CD unclassified

branch_19D5:
    CALL call_00C5_1811       ; 19D5 ПВ

; Traced
call_00B4_19D7:
    CALL call_139B_00B4       ; 19D7 ПВ
    CALL call_0E1B_0DB0       ; 19D9 ПВ
    RET                       ; 19DB ВВ

; Traced | reads $1D | writes $7E
case_19DC:
    ADD A5                    ; 19DC +А
    ST [$7E]                  ; 19DD ↑Я
    JMP loop_19A6             ; 19DF БП

; Traced | reads $1D | writes $45,$7F
case_19E1:
    ADD A5                    ; 19E1 +А
    ST [output_device]        ; 19E2 ↑Я
    CALL previous_program_byte ; 19E4 ПВ
    JMP loop_1977             ; 19E6 БП

; Traced | reads $18,$1D | writes $18,$1D,$8F | devices $01
device_io_19E8:
    ADD A5                    ; 19E8 +А
    CALL device_io_11AA       ; 19E9 ПВ
    ADDK 2                    ; 19EB +К

; observed · Command 2 during key input
keyboard_data:
    IO                        ; 19EC Вызов
    ANDI $02                  ; 19ED ∧
    BW1 branch_19FD           ; 19EF УП1
    ADD A5                    ; 19F1 +А
    ST A0                     ; 19F2 ↑А
    CALL previous_program_byte ; 19F3 ПВ
    ORI $90                   ; 19F5 ∨
    SUB A5                    ; 19F7 −А
    ST A5                     ; 19F8 ↑А
    ADD A0                    ; 19F9 +А
    ST [A5]                   ; 19FA ↑(А)
    CALL sub_180D             ; 19FB ПВ

branch_19FD:
    CALL sub_13C5             ; 19FD ПВ ?
    .byte $00                 ; 19FF unclassified
