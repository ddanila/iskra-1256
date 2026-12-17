; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2000

; observed · Increment $6A:$6B
; Traced | reads $6A,$6B | writes $6A,$6B
increment_pair_6a:
    ADD [pointer_2_low]       ; 2000 +Я
    ADDK.ST 1                 ; 2002 +К↑
    BW2 branch_2006           ; 2003 УП2
    RET                       ; 2005 ВВ

branch_2006:
    ADD [pointer_2_high]      ; 2006 +Я
    ADDK.ST 1                 ; 2008 +К↑
    RET                       ; 2009 ВВ

; observed · Increment $68:$69
; Traced | reads $68,$69 | writes $68,$69
increment_pair_68:
    ADD [pointer_1_low]       ; 200A +Я
    ADDK.ST 1                 ; 200C +К↑
    BW2 branch_2010           ; 200D УП2
    RET                       ; 200F ВВ

branch_2010:
    ADD [pointer_1_high]      ; 2010 +Я
    ADDK.ST 1                 ; 2012 +К↑
    RET                       ; 2013 ВВ

; observed · Carry into the adjacent byte via A0
; Traced | reads 20 addresses | writes 20 addresses
increment_pointer:
    ST A0                     ; 2014 ↑А
    PAGE                      ; 2015 УСМ
    ADD [A0]                  ; 2016 +(А)
    ADDK.ST 1                 ; 2017 +К↑
    BW2 branch_201B           ; 2018 УП2
    RET                       ; 201A ВВ

branch_201B:
    ADD A0                    ; 201B +А
    SUBK.ST 1                 ; 201C −К↑
    ADD [A0]                  ; 201D +(А)
    ADDK.ST 1                 ; 201E +К↑
    RET                       ; 201F ВВ

; Traced
sub_2020:
    ADDI $6F                  ; 2020 +С
    CALL increment_pointer    ; 2022 ПВ
    RET                       ; 2024 ВВ

; Traced
sub_2025:
    ADDI $67                  ; 2025 +С
    CALL increment_pointer    ; 2027 ПВ
    RET                       ; 2029 ВВ

; Traced
call_2000_202A:
    CALL increment_pair_6a    ; 202A ПВ
    CALL increment_pair_6a    ; 202C ПВ
    RET                       ; 202E ВВ

; Traced | reads 11 addresses | writes $18,$19
store_a0_202F:
    ST A0                     ; 202F ↑А
    ADD.H A0                  ; 2030 +СА
    ADD.H A0                  ; 2031 +СА
    ADDI $67                  ; 2032 +С
    ST A1                     ; 2034 ↑А
    PAGE                      ; 2035 УСМ
    ADD [A1]                  ; 2036 +(А)
    RET                       ; 2037 ВВ

; observed · Low nibble addition
; Traced | reads 5 addresses | writes 12 addresses
add_low_digit:
    CALL store_a0_202F        ; 2038 ПВ
    ADD.L A0                  ; 203A +МА
    ST [A1]                   ; 203B ↑(А)
    BW2 branch_203F           ; 203C УП2
    RET                       ; 203E ВВ

branch_203F:
    ADD A1                    ; 203F +А
    SUBK.ST 1                 ; 2040 −К↑
    ADD [A1]                  ; 2041 +(А)
    ADDK.ST 1                 ; 2042 +К↑
    RET                       ; 2043 ВВ

; Traced
sub_2044:
    ADDI $42                  ; 2044 +С
    CALL add_low_digit        ; 2046 ПВ
    RET                       ; 2048 ВВ

; observed · Low nibble subtraction
; Traced | reads $18,$19,$6E | writes 7 addresses
subtract_low_digit:
    CALL store_a0_202F        ; 2049 ПВ
    SUB.L A0                  ; 204B −МА
    ST [A1]                   ; 204C ↑(А)
    BW2 branch_2053           ; 204D УП2
    ADD A1                    ; 204F +А
    SUBK.ST 1                 ; 2050 −К↑
    ADD [A1]                  ; 2051 +(А)
    SUBK.ST 1                 ; 2052 −К↑

branch_2053:
    RET                       ; 2053 ВВ

; Traced
sub_2054:
    ADDI $32                  ; 2054 +С
    CALL subtract_low_digit   ; 2056 ПВ
    RET                       ; 2058 ВВ

; observed · Borrow across bytes via A0
; Traced | reads 18 addresses | writes 18 addresses
decrement_pointer:
    ST A0                     ; 2059 ↑А
    PAGE                      ; 205A УСМ
    ADD [A0]                  ; 205B +(А)
    SUBK.ST 1                 ; 205C −К↑
    BW2 branch_2063           ; 205D УП2
    ADD A0                    ; 205F +А
    SUBK.ST 1                 ; 2060 −К↑
    ADD [A0]                  ; 2061 +(А)
    SUBK.ST 1                 ; 2062 −К↑

branch_2063:
    RET                       ; 2063 ВВ

; observed · Decrement $66:$67
; Traced
decrement_pair_66:
    ADDI $67                  ; 2064 +С
    CALL decrement_pointer    ; 2066 ПВ
    RET                       ; 2068 ВВ

; Traced
sub_2069:
    ADDI $6B                  ; 2069 +С
    CALL decrement_pointer    ; 206B ПВ
    RET                       ; 206D ВВ

; observed · Convert A0 nibbles to two offsets from $66
; Traced | reads $18 | writes $18,$19
split_pair_offsets:
    ST A0                     ; 206E ↑А
    PAGE                      ; 206F УСМ
    ADD.H A0                  ; 2070 +СА
    ADD.H A0                  ; 2071 +СА
    ADDI $66                  ; 2072 +С
    ST A1                     ; 2074 ↑А
    ADD.L A0                  ; 2075 +МА
    ADD.L A0                  ; 2076 +МА
    ADDI $66                  ; 2077 +С
    ST A0                     ; 2079 ↑А
    RET                       ; 207A ВВ

; Traced
call_206E_207B:
    CALL split_pair_offsets   ; 207B ПВ

; Traced | reads 14 addresses
sub_207D:
    ADD [A0]                  ; 207D +(А)
    SUB [A1]                  ; 207E −(А)
    XORI $00                  ; 207F ДС
    RET                       ; 2081 ВВ

; Traced | reads 10 addresses | writes $18,$19
call_207B_2082:
    CALL call_206E_207B       ; 2082 ПВ
    BW1 branch_2089           ; 2084 УП1
    ADD [A0]                  ; 2086 +(А)
    SUB [A1]                  ; 2087 −(А)
    RET                       ; 2088 ВВ

branch_2089:
    ADD A1                    ; 2089 +А
    ADDK.ST 1                 ; 208A +К↑
    ADD A0                    ; 208B +А
    ADDK.ST 1                 ; 208C +К↑
    ADD [A1]                  ; 208D +(А)
    SUB [A0]                  ; 208E −(А)
    BW2 branch_2094           ; 208F УП2
    SUBK 1                    ; 2091 −К
    ADDK 1                    ; 2092 +К
    RET                       ; 2093 ВВ

branch_2094:
    ADDK 1                    ; 2094 +К
    RET                       ; 2095 ВВ

; Traced | reads $18,$19 | writes $18,$19
call_207B_2096:
    CALL call_206E_207B       ; 2096 ПВ
    BW1 branch_209B           ; 2098 УП1
    RET                       ; 209A ВВ

branch_209B:
    ADD A1                    ; 209B +А
    ADDK.ST 1                 ; 209C +К↑
    ADD A0                    ; 209D +А
    ADDK.ST 1                 ; 209E +К↑
    CALL sub_207D             ; 209F ПВ
    RET                       ; 20A1 ВВ

; observed · Call $206E then copy two bytes from [A1] to [A0]
; Traced | reads 28 addresses | writes 32 addresses
copy_pointer:
    CALL split_pair_offsets   ; 20A2 ПВ
    ADD [A1]                  ; 20A4 +(А)
    ST [A0]                   ; 20A5 ↑(А)
    ADD A0                    ; 20A6 +А
    ADDK.ST 1                 ; 20A7 +К↑
    ADD A1                    ; 20A8 +А
    ADDK.ST 1                 ; 20A9 +К↑
    ADD [A1]                  ; 20AA +(А)
    ST [A0]                   ; 20AB ↑(А)
    RET                       ; 20AC ВВ

; Traced
sub_20AD:
    ADDI $24                  ; 20AD +С
    CALL copy_pointer         ; 20AF ПВ
    RET                       ; 20B1 ВВ

; Traced
sub_20B2:
    ADDI $38                  ; 20B2 +С
    CALL copy_pointer         ; 20B4 ПВ
    RET                       ; 20B6 ВВ

; Traced
sub_20B7:
    ADDI $42                  ; 20B7 +С
    CALL copy_pointer         ; 20B9 ПВ
    RET                       ; 20BB ВВ

; Traced | writes $20
store_b0_20BC:
    ST B0                     ; 20BC ↑В
    CALL decrement_pair_66    ; 20BD ПВ
    CALL compare_pointers     ; 20BF ПВ
    BW2 branch_20C8           ; 20C1 УП2
    ADDI $66                  ; 20C3 +С
    CALL write_pointed_byte   ; 20C5 ПВ
    RET                       ; 20C7 ВВ

branch_20C8:
    CALL sub_20ED             ; 20C8 ПВ ?

; Traced | reads $20 | writes $20
store_b0_20CA:
    ST B0                     ; 20CA ↑В
    ADDI $39                  ; 20CB +С
    SUB B0                    ; 20CD −В
    BW2 branch_20D1           ; 20CE УП2
    RET                       ; 20D0 ВВ

branch_20D1:
    ADD B0                    ; 20D1 +В
    ADDI $D0                  ; 20D2 +С
    RET                       ; 20D4 ВВ

; Traced | reads $20
call_20CA_20D5:
    CALL store_b0_20CA        ; 20D5 ПВ
    BW2 branch_20EC           ; 20D7 УП2
    ADDI $40                  ; 20D9 +С
    SUB B0                    ; 20DB −В
    BW2 branch_20E3           ; 20DC УП2
    ADDI $5A                  ; 20DE +С
    SUB B0                    ; 20E0 −В
    BW2 branch_20EC           ; 20E1 УП2

branch_20E3:
    ADD B0                    ; 20E3 +В
    ADDI $A0                  ; 20E4 +С
    BW2 branch_20E9           ; 20E6 УП2
    RET                       ; 20E8 ВВ

branch_20E9:
    ADDI $7E                  ; 20E9 +С
    SUB B0                    ; 20EB −В

branch_20EC:
    RET                       ; 20EC ВВ

; Static candidate
sub_20ED:
    ADDI $0B                  ; 20ED +С ?
    BANK                      ; 20EF УСП ?
    CALL call_0D76_0D89       ; 20F0 ПВ ?
    ADD [$31]                 ; 20F2 +Я ?
    SUBK 2                    ; 20F4 −К ?
    BW2 branch_20FE           ; 20F5 УП2 ?
    ST [$60]                  ; 20F7 ↑Я ?
    ADDK 1                    ; 20F9 +К ?
    ST [$5E]                  ; 20FA ↑Я ?
    CALL sub_2293             ; 20FC ПВ ?

branch_20FE:
    CALL sub_28D9             ; 20FE ПВ ?

.org $2100

; Traced | reads $84,$85 | writes $1B,$1C
sub_2100:
    ADD [$84]                 ; 2100 +Я
    ST A3                     ; 2102 ↑А
    ADD [$85]                 ; 2103 +Я
    ST A4                     ; 2105 ↑А
    ADDI $6F                  ; 2106 +С
    CALL copy_pointer         ; 2108 ПВ

loop_210A:
    ADDI $85                  ; 210A +С
    CALL decrement_pointer    ; 210C ПВ
    ADDI $84                  ; 210E +С
    CALL read_pointed_byte    ; 2110 ПВ
    CALL call_20CA_20D5       ; 2112 ПВ
    BW2 loop_210A             ; 2114 УП2
    ADDI $85                  ; 2116 +С
    CALL increment_pointer    ; 2118 ПВ

loop_211A:
    ADDI $84                  ; 211A +С
    CALL read_pointed_byte    ; 211C ПВ
    CALL call_2187_22A2       ; 211E ПВ
    CALL call_207B_2096       ; 2120 ПВ
    BNW1 loop_211A            ; 2122 УП0
    CALL sub_22AB             ; 2124 ПВ
    RET                       ; 2126 ВВ

; observed · Resolve page and A7 from pointer pair
; Traced | reads 24 addresses | writes $18,$1F
resolve_pointer:
    ST A0                     ; 2127 ↑А
    PAGE                      ; 2128 УСМ
    ADD A0                    ; 2129 +А
    ADDK 1                    ; 212A +К
    ST A7                     ; 212B ↑А
    ADD [A7]                  ; 212C +(А)
    ST A7                     ; 212D ↑А
    ADD [A0]                  ; 212E +(А)
    RET                       ; 212F ВВ

; observed · Call $2127, read [A7] and restore page zero
; Traced | reads 2459 addresses | writes $18
read_pointed_byte:
    CALL resolve_pointer      ; 2130 ПВ
    PAGE                      ; 2132 УСМ
    ADD [A7]                  ; 2133 +(А)
    ST A0                     ; 2134 ↑А
    PAGE                      ; 2135 УСМ
    ADD A0                    ; 2136 +А
    RET                       ; 2137 ВВ

; Traced
sub_2138:
    BANK                      ; 2138 УСП
    CALL store_b0_09F1        ; 2139 ПВ
    RET                       ; 213B ВВ

; Static candidate
sub_213C:
    ADDK 1                    ; 213C +К ?
    ST [$5A]                  ; 213D ↑Я ?

; Static candidate
sub_213F:
    BANK                      ; 213F УСП ?
    CALL sub_0D7B             ; 2140 ПВ ?

loop_2142:
    ADDK 1                    ; 2142 +К ?
    ST [$5E]                  ; 2143 ↑Я ?
    ST [$60]                  ; 2145 ↑Я ?
    RET                       ; 2147 ВВ ?

; Static candidate
store_b0_2148:
    ST B0                     ; 2148 ↑В ?
    ADDK 1                    ; 2149 +К ?
    ST [$5A]                  ; 214A ↑Я ?
    ADD B0                    ; 214C +В ?

; Static candidate
sub_214D:
    BANK                      ; 214D УСП ?
    CALL call_0D76_0D82       ; 214E ПВ ?
    JMP loop_2142             ; 2150 БП ?

; observed · Indirect fetch using $66
; Traced | reads $20 | writes $20
fetch_pair_66:
    ADDI $66                  ; 2152 +С
    CALL read_pointed_byte    ; 2154 ПВ
    ST B0                     ; 2156 ↑В
    CALL sub_2025             ; 2157 ПВ
    ADD B0                    ; 2159 +В
    RET                       ; 215A ВВ

; Traced | reads 19 addresses | writes $1A,$20
store_a2_215B:
    ST A2                     ; 215B ↑А
    CALL decrement_pair_66    ; 215C ПВ
    ADD [A2]                  ; 215E +(А)
    ST B0                     ; 215F ↑В
    ADDI $66                  ; 2160 +С
    CALL write_pointed_byte   ; 2162 ПВ
    CALL decrement_pair_66    ; 2164 ПВ
    CALL compare_pointers     ; 2166 ПВ
    BW2 branch_2173           ; 2168 УП2
    ADD A2                    ; 216A +А
    SUBK.ST 1                 ; 216B −К↑
    ADD [A2]                  ; 216C +(А)
    ST B0                     ; 216D ↑В
    ADDI $66                  ; 216E +С
    CALL write_pointed_byte   ; 2170 ПВ
    RET                       ; 2172 ВВ

branch_2173:
    CALL sub_20ED             ; 2173 ПВ ?

; Traced | reads $19 | writes 17 addresses
store_a1_2175:
    ST A1                     ; 2175 ↑А
    ADDI $66                  ; 2176 +С
    CALL read_pointed_byte    ; 2178 ПВ
    ST [A1]                   ; 217A ↑(А)
    CALL sub_2025             ; 217B ПВ
    ADD A1                    ; 217D +А
    ADDK.ST 1                 ; 217E +К↑
    ADDI $66                  ; 217F +С
    CALL read_pointed_byte    ; 2181 ПВ
    ST [A1]                   ; 2183 ↑(А)
    CALL sub_2025             ; 2184 ПВ
    RET                       ; 2186 ВВ

; Traced
sub_2187:
    BANK                      ; 2187 УСП
    CALL store_b6_0CAE        ; 2188 ПВ
    RET                       ; 218A ВВ

; Traced
sub_218B:
    ADDI $6D                  ; 218B +С
    CALL increment_pointer    ; 218D ПВ
    RET                       ; 218F ВВ

; Traced
sub_2190:
    ADDI $6D                  ; 2190 +С
    CALL decrement_pointer    ; 2192 ПВ
    RET                       ; 2194 ВВ

; Traced
call_2190_2195:
    CALL sub_2190             ; 2195 ПВ
    ADDI $6C                  ; 2197 +С
    CALL read_pointed_byte    ; 2199 ПВ
    RET                       ; 219B ВВ

; Static candidate
sub_219C:
    ADD BF                    ; 219C +В ?
    ST B0                     ; 219D ↑В ?
    ST A0                     ; 219E ↑А ?
    ADDI $78                  ; 219F +С ?
    CALL write_pointed_byte   ; 21A1 ПВ ?
    RET                       ; 21A3 ВВ ?

; Traced | reads $18,$6E,$7E,$7F | writes $18
store_a0_21A4:
    ST A0                     ; 21A4 ↑А
    PAGE                      ; 21A5 УСМ
    SUB [A0]                  ; 21A6 −(А)
    BW1 branch_21AB           ; 21A7 УП1
    RET                       ; 21A9 ВВ
    .byte $38                 ; 21AA unclassified

branch_21AB:
    ADD A0                    ; 21AB +А
    ADDK.ST 1                 ; 21AC +К↑
    ADD [A0]                  ; 21AD +(А)
    XORI $00                  ; 21AE ДС
    RET                       ; 21B0 ВВ

; Traced | writes $47
call_200A_21B1:
    CALL increment_pair_68    ; 21B1 ПВ
    BANK                      ; 21B3 УСП
    CALL sub_1647             ; 21B4 ПВ
    ST [$47]                  ; 21B6 ↑Я
    RET                       ; 21B8 ВВ

; Traced
sub_21B9:
    BANK                      ; 21B9 УСП
    CALL store_35_0E6E        ; 21BA ПВ
    RET                       ; 21BC ВВ
    .byte $38                 ; 21BD unclassified

; Traced | writes $42
call_2195_21BE:
    CALL call_2190_2195       ; 21BE ПВ
    ST [$42]                  ; 21C0 ↑Я
    RET                       ; 21C2 ВВ

; Traced | writes $44
call_2195_21C3:
    CALL call_2190_2195       ; 21C3 ПВ
    ST [$44]                  ; 21C5 ↑Я
    RET                       ; 21C7 ВВ

; Traced
sub_21C8:
    ADDI $75                  ; 21C8 +С
    CALL store_a1_2215        ; 21CA ПВ
    RET                       ; 21CC ВВ

; Traced | reads $47
sub_21CD:
    ADD [$47]                 ; 21CD +Я
    CALL store_b0_20BC        ; 21CF ПВ
    RET                       ; 21D1 ВВ

; Traced
sub_21D2:
    ADDI $6E                  ; 21D2 +С
    CALL store_a1_2175        ; 21D4 ПВ
    RET                       ; 21D6 ВВ

; Traced
sub_21D7:
    ADDI $74                  ; 21D7 +С
    CALL store_a1_2244        ; 21D9 ПВ
    RET                       ; 21DB ВВ

; Traced | reads $42
sub_21DC:
    ADD [$42]                 ; 21DC +Я
    CALL store_b0_2251        ; 21DE ПВ
    RET                       ; 21E0 ВВ

; Traced | reads $44
sub_21E1:
    ADD [$44]                 ; 21E1 +Я
    CALL store_b0_2251        ; 21E3 ПВ
    RET                       ; 21E5 ВВ

; Traced
sub_21E6:
    ADDI $6B                  ; 21E6 +С
    CALL store_a2_215B        ; 21E8 ПВ
    RET                       ; 21EA ВВ

; Traced | writes $20
store_b0_21EB:
    ST B0                     ; 21EB ↑В
    ADDI $78                  ; 21EC +С
    CALL write_pointed_byte   ; 21EE ПВ
    ADDI $79                  ; 21F0 +С
    CALL increment_pointer    ; 21F2 ПВ
    ADDI $92                  ; 21F4 +С
    CALL call_207B_2082       ; 21F6 ПВ
    BW1 branch_21FD           ; 21F8 УП1
    ADDK 1                    ; 21FA +К ?
    CALL sub_20ED             ; 21FB ПВ ?

branch_21FD:
    RET                       ; 21FD ВВ
    .byte $38, $38            ; 21FE unclassified

.org $2200

; observed · Compare pairs at $66 and $6C
; Traced | reads $18,$66,$6C | writes $18
compare_pointers:
    ADD [pointer_0_high]      ; 2200 +Я
    ST A0                     ; 2202 ↑А
    ADD [pointer_3_high]      ; 2203 +Я
    SUB A0                    ; 2205 −А
    XORI $00                  ; 2206 ДС
    BW1 branch_220E           ; 2208 УП1
    ADD [pointer_3_high]      ; 220A +Я
    SUB A0                    ; 220C −А
    RET                       ; 220D ВВ

branch_220E:
    ADD [pointer_0_low]       ; 220E +Я ?
    ST A0                     ; 2210 ↑А ?
    ADD [pointer_3_low]       ; 2211 +Я ?
    SUB A0                    ; 2213 −А ?
    RET                       ; 2214 ВВ ?

; Traced | reads $19 | writes 9 addresses
store_a1_2215:
    ST A1                     ; 2215 ↑А
    CALL sub_2190             ; 2216 ПВ
    ADDI $6C                  ; 2218 +С
    CALL read_pointed_byte    ; 221A ПВ
    ST [A1]                   ; 221C ↑(А)
    ADD A1                    ; 221D +А
    SUBK.ST 1                 ; 221E −К↑
    CALL sub_2190             ; 221F ПВ
    ADDI $6C                  ; 2221 +С
    CALL read_pointed_byte    ; 2223 ПВ
    ST [A1]                   ; 2225 ↑(А)
    RET                       ; 2226 ВВ

; Traced
sub_2227:
    ADDI $6E                  ; 2227 +С
    CALL read_pointed_byte    ; 2229 ПВ
    RET                       ; 222B ВВ

; Traced
sub_222C:
    ADDI $6A                  ; 222C +С
    CALL read_pointed_byte    ; 222E ПВ
    RET                       ; 2230 ВВ

; Traced | writes $2F
call_222C_2231:
    CALL sub_222C             ; 2231 ПВ
    ST BF                     ; 2233 ↑В
    RET                       ; 2234 ВВ
    .byte $38                 ; 2235 unclassified

; Traced | writes $2F
call_2227_2236:
    CALL sub_2227             ; 2236 ПВ
    ST BF                     ; 2238 ↑В
    RET                       ; 2239 ВВ
    .byte $38                 ; 223A unclassified

; observed · Store B0 through [A7]
; Traced | reads $1F,$20 | writes 2487 addresses
write_pointed_byte:
    CALL resolve_pointer      ; 223B ПВ
    PAGE                      ; 223D УСМ
    ADD B0                    ; 223E +В
    ST [A7]                   ; 223F ↑(А)
    PAGE                      ; 2240 УСМ
    RET                       ; 2241 ВВ
    .byte $38, $38            ; 2242 unclassified

; Traced | reads 13 addresses | writes $19,$20
store_a1_2244:
    ST A1                     ; 2244 ↑А
    PAGE                      ; 2245 УСМ
    ADD [A1]                  ; 2246 +(А)
    ST B0                     ; 2247 ↑В
    ADDI $6C                  ; 2248 +С
    CALL write_pointed_byte   ; 224A ПВ
    CALL sub_218B             ; 224C ПВ
    ADD A1                    ; 224E +А
    ADDK.ST 1                 ; 224F +К↑
    ADD [A1]                  ; 2250 +(А)

; Traced | writes $20
store_b0_2251:
    ST B0                     ; 2251 ↑В
    ADDI $6C                  ; 2252 +С
    CALL write_pointed_byte   ; 2254 ПВ
    CALL sub_218B             ; 2256 ПВ
    CALL compare_pointers     ; 2258 ПВ
    BW2 branch_225D           ; 225A УП2
    RET                       ; 225C ВВ

branch_225D:
    CALL sub_20ED             ; 225D ПВ ?
    .byte $38                 ; 225F unclassified

; Traced | reads 5 addresses | writes $1A
store_a2_2260:
    ST A2                     ; 2260 ↑А
    PAGE                      ; 2261 УСМ
    ADD [A2]                  ; 2262 +(А)
    CALL store_b0_21EB        ; 2263 ПВ
    ADD A2                    ; 2265 +А
    ADDK.ST 1                 ; 2266 +К↑
    ADD [A2]                  ; 2267 +(А)
    CALL store_b0_21EB        ; 2268 ПВ
    RET                       ; 226A ВВ

; Traced
sub_226B:
    ADDI $35                  ; 226B +С
    CALL subtract_low_digit   ; 226D ПВ
    RET                       ; 226F ВВ
    .byte $23, $72, $02, $60, $3B ; 2270 unclassified

; Traced
sub_2275:
    ADDI $80                  ; 2275 +С
    CALL store_a2_2260        ; 2277 ПВ
    RET                       ; 2279 ВВ
    .byte $C0, $23, $6C, $02, $3B, $3B ; 227A unclassified

; Traced | reads $18 | writes 10 addresses
store_a0_2280:
    ST A0                     ; 2280 ↑А
    PAGE                      ; 2281 УСМ
    ST B0                     ; 2282 ↑В
    ST [A0]                   ; 2283 ↑(А)
    ADD A0                    ; 2284 +А
    ADDK.ST 1                 ; 2285 +К↑
    ADDI $A8                  ; 2286 +С
    ST [A0]                   ; 2288 ↑(А)
    RET                       ; 2289 ВВ

; Traced
sub_228A:
    ADDI $84                  ; 228A +С
    CALL store_a0_2280        ; 228C ПВ
    ADDI $6A                  ; 228E +С
    CALL store_a0_2280        ; 2290 ПВ
    RET                       ; 2292 ВВ

; Traced
sub_2293:
    BANK                      ; 2293 УСП
    CALL keyboard_poll        ; 2294 ПВ
    RET                       ; 2296 ВВ ?

; Static candidate
store_6e_2297:
    ST [$6E]                  ; 2297 ↑Я ?
    ST [$6F]                  ; 2299 ↑Я ?
    RET                       ; 229B ВВ ?

; Traced | writes $20
store_b0_229C:
    ST B0                     ; 229C ↑В
    ADDI $6E                  ; 229D +С
    CALL write_pointed_byte   ; 229F ПВ
    RET                       ; 22A1 ВВ

; Traced
call_2187_22A2:
    CALL sub_2187             ; 22A2 ПВ
    ADDI $85                  ; 22A4 +С
    CALL increment_pointer    ; 22A6 ПВ
    ADDI $F6                  ; 22A8 +С
    RET                       ; 22AA ВВ

; Traced | reads $1B,$1C | writes $84,$85
sub_22AB:
    ADD A3                    ; 22AB +А
    ST [$84]                  ; 22AC ↑Я
    ADD A4                    ; 22AE +А
    ST [$85]                  ; 22AF ↑Я
    RET                       ; 22B1 ВВ
    .byte $38                 ; 22B2 unclassified

; Traced | reads $44
sub_22B3:
    ADD [$44]                 ; 22B3 +Я
    ANDI sign_bit             ; 22B5 ∧
    RET                       ; 22B7 ВВ

; Traced | reads $44
sub_22B8:
    ADD [$44]                 ; 22B8 +Я
    ANDI $20                  ; 22BA ∧
    RET                       ; 22BC ВВ

; Traced | reads $44
sub_22BD:
    ADD [$44]                 ; 22BD +Я
    ANDI $40                  ; 22BF ∧
    RET                       ; 22C1 ВВ

; Traced | reads $44
sub_22C2:
    ADD [$44]                 ; 22C2 +Я
    ANDI $10                  ; 22C4 ∧
    RET                       ; 22C6 ВВ
    .byte $24, $4F, $20, $0F, $3B ; 22C7 unclassified

; Traced | reads $22
sub_22CC:
    ADD B2                    ; 22CC +В
    ANDI sign_bit             ; 22CD ∧
    XORI $80                  ; 22CF ДС
    RET                       ; 22D1 ВВ

; Traced
call_20AD_22D2:
    CALL sub_20AD             ; 22D2 ПВ
    CALL increment_pair_6a    ; 22D4 ПВ
    RET                       ; 22D6 ВВ

; Traced | reads $47
call_21B1_22D7:
    CALL call_200A_21B1       ; 22D7 ПВ
    ADD [$47]                 ; 22D9 +Я
    ANDI $E0                  ; 22DB ∧
    BW1 branch_22EE           ; 22DD УП1
    ADD [$47]                 ; 22DF +Я
    ANDI $C0                  ; 22E1 ∧
    XORI $80                  ; 22E3 ДС
    BNW1 call_21B1_22D7       ; 22E5 УП0
    ADD [$47]                 ; 22E7 +Я
    ANDI $10                  ; 22E9 ∧
    BNW1 branch_22EE          ; 22EB УП0
    RET                       ; 22ED ВВ

branch_22EE:
    CALL increment_pair_68    ; 22EE ПВ
    JMP call_21B1_22D7        ; 22F0 БП
    .byte $24, $31, $20, $01, $2D, $FA, $07, $56 ; 22F2 unclassified
    .byte $6C, $25, $31, $30, $0F, $82 ; 22FA unclassified
