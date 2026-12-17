; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2000

; Traced
sub_2000:
    ADDK 1                    ; 2000 +К

; Traced | reads 5 addresses | writes 108 addresses
store_7d_2001:
    ST [$7D]                  ; 2001 ↑Я
    ADD A2                    ; 2003 +А
    SUB B6                    ; 2004 −В
    SUBK 1                    ; 2005 −К
    BW2 branch_200D           ; 2006 УП2
    ADD B0                    ; 2008 +В
    SUB BB                    ; 2009 −В
    SUBK 1                    ; 200A −К
    BNW1 branch_2015          ; 200B УП0

branch_200D:
    CALL sub_2133             ; 200D ПВ
    ADD [$7D]                 ; 200F +Я
    ST [A2]                   ; 2011 ↑(А)
    PAGE                      ; 2012 УСМ
    CALL sub_350A             ; 2013 ПВ

branch_2015:
    RET                       ; 2015 ВВ

; Traced | reads $19,$1C,$1F,$24 | writes $24,$25,$58
sub_2016:
    ADD.L A7                  ; 2016 +МА
    ST [$58]                  ; 2017 ↑Я
    ADDK 3                    ; 2019 +К
    ST B5                     ; 201A ↑В
    ADD.H A7                  ; 201B +СА
    CALL store_b4_2D04        ; 201C ПВ
    ADDK 2                    ; 201E +К
    ST B5                     ; 201F ↑В
    ADD.L A1                  ; 2020 +МА
    CALL store_b4_2D04        ; 2021 ПВ
    ADDK 1                    ; 2023 +К
    ST B5                     ; 2024 ↑В
    ADD.H A1                  ; 2025 +СА
    CALL store_b4_2D04        ; 2026 ПВ
    ADD.H A1                  ; 2028 +СА
    ST B4                     ; 2029 ↑В

loop_202A:
    SUB B4                    ; 202A −В
    BW2 branch_2036           ; 202B УП2
    ADDK 3                    ; 202D +К ?
    ADD [$59]                 ; 202E +Я ?
    ST [$59]                  ; 2030 ↑Я ?
    ADD B4                    ; 2032 +В ?
    SUBK.ST 1                 ; 2033 −К↑ ?
    JMP loop_202A             ; 2034 БП ?

branch_2036:
    ST B5                     ; 2036 ↑В
    ADD.L A4                  ; 2037 +МА
    CALL store_b4_2D04        ; 2038 ПВ
    ADD.L A4                  ; 203A +МА
    ST B4                     ; 203B ↑В
    SUB B4                    ; 203C −В
    BW2 exit_digit            ; 203D УП2
    .byte $23                 ; 203F unclassified

.org $2047
    .hole 2                   ; 2047 unresolved A6

.org $2059
    .hole 3                   ; 2059 unresolved A6

.org $2066
    .hole 1                   ; 2066 unresolved A6

.org $2077
    .hole 4                   ; 2077 unresolved A6

.org $207D
    .hole 1                   ; 207D unresolved A6

.org $2081

; Traced | reads 7 addresses | writes 13 addresses
case_2081:
    BANK                      ; 2081 УСП
    CALL call_0914_16E5       ; 2082 ПВ
    CALL sub_31F9             ; 2084 ПВ
    ADD A5                    ; 2086 +А
    ST [$60]                  ; 2087 ↑Я
    BANK                      ; 2089 УСП
    CALL call_0421_0B00       ; 208A ПВ
    BANK                      ; 208C УСП
    CALL sub_123C             ; 208D ПВ
    BANK                      ; 208F УСП
    CALL call_0914_16DC       ; 2090 ПВ
    ADD B3                    ; 2092 +В
    ST [$56]                  ; 2093 ↑Я
    BANK                      ; 2095 УСП
    CALL add_path             ; 2096 ПВ
    ADD [$60]                 ; 2098 +Я
    ST A5                     ; 209A ↑А
    BANK                      ; 209B УСП
    CALL sub_0421             ; 209C ПВ
    BW2 branch_20BA           ; 209E УП2
    ADD B2                    ; 20A0 +В
    ANDI sign_bit             ; 20A1 ∧
    BNW1 error_index          ; 20A3 УП0
    ST [A2]                   ; 20A5 ↑(А)
    ADD A2                    ; 20A6 +А
    ST A5                     ; 20A7 ↑А
    ADD B2                    ; 20A8 +В
    ANDI $40                  ; 20A9 ∧
    BNW1 compare_limit        ; 20AB УП0
    BANK                      ; 20AD УСП
    CALL sub_122F             ; 20AE ПВ
    BANK                      ; 20B0 УСП
    CALL sub_0BD2             ; 20B1 ПВ
    ADD A1                    ; 20B3 +А
    ST [A5]                   ; 20B4 ↑(А)
    BANK                      ; 20B5 УСП
    CALL sub_123C             ; 20B6 ПВ
    JMP compare_limit         ; 20B8 БП

branch_20BA:
    ADDI $C0                  ; 20BA +С
    ST BF                     ; 20BC ↑В
    BANK                      ; 20BD УСП
    CALL sub_1748             ; 20BE ПВ

.org $20DB
    .hole 3                   ; 20DB unresolved A6

.org $20E8
    .hole 2                   ; 20E8 unresolved A6

.org $20F5
    .hole 6                   ; 20F5 unresolved A6

.org $20FE
    .hole 2                   ; 20FE unresolved A6

.org $2100

; Traced | reads 6 addresses | writes 22 addresses
store_a0_2100:
    ST A0                     ; 2100 ↑А
    ADDI $0E                  ; 2101 +С
    ST [$37]                  ; 2103 ↑Я
    CALL sub_3D92             ; 2105 ПВ
    ADD B6                    ; 2107 +В
    ST A2                     ; 2108 ↑А
    ADD B0                    ; 2109 +В
    ST BB                     ; 210A ↑В
    ADDI $17                  ; 210B +С
    ST A6                     ; 210D ↑А
    ST.L A3                   ; 210E ↑МА
    ST A4                     ; 210F ↑А
    ST BF                     ; 2110 ↑В
    ST [$04]                  ; 2111 ↑Я
    ST [$07]                  ; 2113 ↑Я
    ST [$59]                  ; 2115 ↑Я
    ST [$06]                  ; 2117 ↑Я
    ST [$05]                  ; 2119 ↑Я
    ST [$6C]                  ; 211B ↑Я
    ST [$10]                  ; 211D ↑Я
    ST [$58]                  ; 211F ↑Я
    ADD [$8A]                 ; 2121 +Я
    ADDK.ST 1                 ; 2123 +К↑
    ST [$71]                  ; 2124 ↑Я
    ADD B9                    ; 2126 +В
    ST [$6F]                  ; 2127 ↑Я
    ADD B1                    ; 2129 +В
    ST [$6D]                  ; 212A ↑Я
    ST B1                     ; 212C ↑В
    ADD B2                    ; 212D +В
    ST [$6E]                  ; 212E ↑Я
    CALL call_2BEB_2A18       ; 2130 ПВ
    RET                       ; 2132 ВВ

; Traced | reads $1A,$2B | writes $1A,$2B
sub_2133:
    ADD A2                    ; 2133 +А
    SUBK.ST 1                 ; 2134 −К↑
    BW2 branch_2139           ; 2135 УП2
    ADD BB                    ; 2137 +В
    SUBK.ST 1                 ; 2138 −К↑

branch_2139:
    ADD BB                    ; 2139 +В
    PAGE                      ; 213A УСМ
    RET                       ; 213B ВВ

; Traced | reads $06,$18,$21,$29 | writes $18,$29,$58
sub_213C:
    ADD B1                    ; 213C +В
    ADDK 1                    ; 213D +К
    BW2 branch_2152           ; 213E УП2

.org $214B
    .hole 1                   ; 214B unresolved A6

.org $2180
    ST B7                     ; 2180 ↑В
    ADD B0                    ; 2181 +В
    ST BB                     ; 2182 ↑В
    RET                       ; 2183 ВВ

    ADD A4                    ; 2184 +А
    SUBK.ST 1                 ; 2185 −К↑
    BW2 branch_218A           ; 2186 УП2
    ADD BA                    ; 2188 +В
    SUBK.ST 1                 ; 2189 −К↑

branch_218A:
    ADD A0                    ; 218A +А
    SUBK.ST 1                 ; 218B −К↑
    BW2 branch_2190           ; 218C УП2
    ADD B0                    ; 218E +В ?
    SUBK.ST 1                 ; 218F −К↑ ?

branch_2190:
    ADD B0                    ; 2190 +В
    PAGE                      ; 2191 УСМ
    ADD [A0]                  ; 2192 +(А)
    ST A2                     ; 2193 ↑А
    ADD BA                    ; 2194 +В
    PAGE                      ; 2195 УСМ
    ADD A2                    ; 2196 +А
    ST [A4]                   ; 2197 ↑(А)
    JMP loop_216E             ; 2198 БП

; Traced | reads $7E | writes $60
    BANK                      ; 219A УСП
    CALL colon_prompt         ; 219B ПВ
    CALL sub_3CF1             ; 219D ПВ
    ADD [$7E]                 ; 219F +Я
    ST [$60]                  ; 21A1 ↑Я
    BANK                      ; 21A3 УСП
    CALL sub_0C00             ; 21A4 ПВ

; Traced | reads 8 addresses | writes 7 addresses
    ADD [$52]                 ; 21A6 +Я
    ST A1                     ; 21A8 ↑А
    ADD B2                    ; 21A9 +В
    SUB A1                    ; 21AA −А
    BW2 prompt_continue       ; 21AB УП2
    CALL store_a0_2100        ; 21AD ПВ
    SUBK 3                    ; 21AF −К
    ADD.H A3                  ; 21B0 +СА
    BW1 command_dispatch      ; 21B1 УП1
    ADD [$52]                 ; 21B3 +Я
    ADDK 1                    ; 21B5 +К
    BW2 immediate_cursor      ; 21B6 УП2
    ADD A7                    ; 21B8 +А
    ST BC                     ; 21B9 ↑В
    ADD BD                    ; 21BA +В
    ST BA                     ; 21BB ↑В
    ADD A7                    ; 21BC +А
    ST [$46]                  ; 21BD ↑Я
    ADD BD                    ; 21BF +В

.org $21D7
    .hole 1                   ; 21D7 unresolved A6

.org $21E0
    .hole 2                   ; 21E0 unresolved A6

.org $21EB
    .hole 1                   ; 21EB unresolved A6

.org $21FF
    .hole 1                   ; 21FF unresolved A6

.org $2200

; Traced | writes $1E
call_205F_2200:
    CALL read_count           ; 2200 ПВ
    ADDK 1                    ; 2202 +К
    ST A6                     ; 2203 ↑А
    CALL sub_32F4             ; 2204 ПВ

; Traced | reads 7 addresses | writes 8 addresses
store_a0_2206:
    ST A0                     ; 2206 ↑А
    CALL sub_31F9             ; 2207 ПВ
    CALL sub_3879             ; 2209 ПВ
    ADD A5                    ; 220B +А
    ST A2                     ; 220C ↑А
    BANK                      ; 220D УСП
    CALL sub_1321             ; 220E ПВ
    ADD.L A2                  ; 2210 +МА
    SUBK 1                    ; 2211 −К
    ST B5                     ; 2212 ↑В
    BW2 branch_2217           ; 2213 УП2
    CALL sub_2CD9             ; 2215 ПВ

branch_2217:
    ADD B5                    ; 2217 +В
    ST [$37]                  ; 2218 ↑Я
    ADD.H A0                  ; 221A +СА
    ADD.H A2                  ; 221B +СА
    ST.H A4                   ; 221C ↑СА
    BANK                      ; 221D УСП
    CALL begin_digit_clear    ; 221E ПВ
    ADDK 4                    ; 2220 +К
    SUB.H A4                  ; 2221 −СА
    BW2 branch_222A           ; 2222 УП2
    ADDI $32                  ; 2224 +С
    CALL store_a0_2FDD        ; 2226 ПВ
    ADDI $64                  ; 2228 +С

branch_222A:
    ADDI $12                  ; 222A +С
    CALL store_a0_2FDD        ; 222C ПВ
    ADDI $80                  ; 222E +С
    CALL store_a0_2FDD        ; 2230 ПВ
    ADD BE                    ; 2232 +В
    ST BD                     ; 2233 ↑В
    ADD [$39]                 ; 2234 +Я
    ST BE                     ; 2236 ↑В
    ADDK 1                    ; 2237 +К
    ST [$56]                  ; 2238 ↑Я
    JMP sub_223F              ; 223A БП

loop_223C:
    BANK                      ; 223C УСП ?
    CALL sub_13E2             ; 223D ПВ ?

; Traced | reads 7 addresses | writes 6 addresses
sub_223F:
    ADD BD                    ; 223F +В

.org $226B
    .hole 1                   ; 226B unresolved A6

.org $2277
    .hole 3                   ; 2277 unresolved A6

.org $227E
    .hole 1                   ; 227E unresolved A6

.org $2281
    CALL store_a5_2FA2        ; 2281 ПВ ?

    ADD [$56]                 ; 2283 +Я
    ADDK 1                    ; 2285 +К
    BW2 branch_22F1           ; 2286 УП2
    JMP sub_223F              ; 2288 БП

    CALL sub_2BFC             ; 228A ПВ
    BNW1 branch_2298          ; 228C УП0
    SUB B5                    ; 228E −В
    SUBK 1                    ; 228F −К
    ADD B2                    ; 2290 +В
    BW2 loop_223C             ; 2291 УП2
    ADD B2                    ; 2293 +В
    CALL sub_2E3C             ; 2294 ПВ
    JMP advance_variable      ; 2296 БП

branch_2298:
    CALL sub_2E43             ; 2298 ПВ ?
    JMP advance_variable      ; 229A БП ?
    .byte $6D, $6D, $C2, $78, $2E, $D9, $0B, $FC ; 229C unclassified
    .byte $2C, $3C, $31, $1C, $00, $B0, $F5, $31 ; 22A4 unclassified
    .byte $11, $73, $68, $2E, $3C, $31, $1C, $1D ; 22AC unclassified
    .byte $B7, $F2, $F7, $F1, $D4, $83, $30, $22 ; 22B4 unclassified
    .byte $D5, $C5, $CF, $C1  ; 22BC unclassified

.org $22E3
    .hole 1                   ; 22E3 unresolved A6

.org $22F0
    .hole 1                   ; 22F0 unresolved A6

branch_22F1:
    .hole 2                   ; 22F1 unresolved A6

.org $22FF
    .hole 1                   ; 22FF unresolved A6

.org $2300

    ADD.H A4                  ; 2300 +СА
    ANDI $01                  ; 2301 ∧
    BW1 loop_2307             ; 2303 УП1
    CALL sub_3A57             ; 2305 ПВ ?

loop_2307:
    CALL call_2FF9_3A4A       ; 2307 ПВ
    ADD [$56]                 ; 2309 +Я
    ADDK 1                    ; 230B +К
    BW2 branch_23C5           ; 230C УП2
    CALL sub_223F             ; 230E ПВ

; Traced
call_32F4_2310:
    CALL sub_32F4             ; 2310 ПВ
    BANK                      ; 2312 УСП
    CALL sub_00C9             ; 2313 ПВ
    ADDI $80                  ; 2315 +С
    CALL store_a0_2206        ; 2317 ПВ

; Traced | reads 9 addresses | writes 9 addresses
call_28F6_2319:
    CALL call_3A57_28F6       ; 2319 ПВ
    ST B3                     ; 231B ↑В
    ADD B5                    ; 231C +В
    ST.L A4                   ; 231D ↑МА
    ADDI $30                  ; 231E +С
    ST A7                     ; 2320 ↑А
    SUBK 1                    ; 2321 −К
    ST B2                     ; 2322 ↑В

    CALL sub_3A57             ; 2323 ПВ
    ADD A7                    ; 2325 +А
    SUB A5                    ; 2326 −А
    BW2 decimal_point         ; 2327 УП2
    ADDI $07                  ; 2329 +С
    SUB A0                    ; 232B −А
    BW2 loc_234c              ; 232C УП2
    ADDI $2E                  ; 232E +С
    ST A7                     ; 2330 ↑А
    ADD.L A2                  ; 2331 +МА
    SUBK 1                    ; 2332 −К
    ST.L A2                   ; 2333 ↑МА
    BW2 branch_233C           ; 2334 УП2
    ADD.L A5                  ; 2336 +МА
    ST.H [A0]                 ; 2337 ↑С(А)
    ADDK 1                    ; 2338 +К
    ST.L A2                   ; 2339 ↑МА
    JMP branch_233F           ; 233A БП

branch_233C:
    ADD.L A5                  ; 233C +МА
    CALL sub_2FD9             ; 233D ПВ

branch_233F:
    SUB.H A2                  ; 233F −СА

.org $234B
    .hole 1                   ; 234B unresolved A6

.org $237D
    .hole 3                   ; 237D unresolved A6
    .byte $00                 ; 2380 unclassified

; Traced | reads 5 addresses | writes 5 addresses
call_2FE1_2381:
    CALL store_bf_2FE1        ; 2381 ПВ
    ST A5                     ; 2383 ↑А
    CALL sub_2FEB             ; 2384 ПВ

loop_2386:
    SUB.L A2                  ; 2386 −МА
    BW2 branch_2399           ; 2387 УП2

loop_2389:
    ADD B3                    ; 2389 +В
    ADDK.ST 2                 ; 238A +К↑
    ADD.L A2                  ; 238B +МА
    ST.H [A0]                 ; 238C ↑С(А)
    ADD.H A1                  ; 238D +СА
    CALL sub_2FD9             ; 238E ПВ

loop_2390:
    ADD.L A1                  ; 2390 +МА
    ST.H [A0]                 ; 2391 ↑С(А)
    JMP loop_2307             ; 2392 БП

loop_2394:
    ADDI $40                  ; 2394 +С
    ST B3                     ; 2396 ↑В
    JMP loop_2307             ; 2397 БП

branch_2399:
    SUB A1                    ; 2399 −А
    BW2 loop_2394             ; 239A УП2
    SUB.H A1                  ; 239C −СА
    BW2 loop_2390             ; 239D УП2

    ADD B3                    ; 239F +В
    ADDK.ST 1                 ; 23A0 +К↑
    ADD A1                    ; 23A1 +А
    ST [A0]                   ; 23A2 ↑(А)
    JMP loop_2307             ; 23A3 БП

; Traced | reads 6 addresses | writes 5 addresses
call_2FE1_23A5:
    CALL store_bf_2FE1        ; 23A5 ПВ
    ST BF                     ; 23A7 ↑В
    CALL sub_3A57             ; 23A8 ПВ
    PAGE                      ; 23AA УСМ
    PAGE                      ; 23AB УСМ
    CALL sub_2FEB             ; 23AC ПВ
    SUB.L A4                  ; 23AE −МА
    BW2 branch_23B9           ; 23AF УП2
    ADD.L A4                  ; 23B1 +МА
    ST.H [A0]                 ; 23B2 ↑С(А)
    ADD.H A2                  ; 23B3 +СА
    CALL sub_2FD9             ; 23B4 ПВ
    ADDK 2                    ; 23B6 +К
    JMP loop_2389             ; 23B7 БП

branch_23B9:
    SUB.H A2                  ; 23B9 −СА
    BW2 loop_2386             ; 23BA УП2
    ADD A2                    ; 23BC +А ?
    CALL store_a0_2FDD        ; 23BD ПВ ?
    ADDK 2                    ; 23BF +К ?

.org $23C4
    .hole 1                   ; 23C4 unresolved A6

branch_23C5:
    .hole 2                   ; 23C5 unresolved A6

.org $23DF
    .hole 4                   ; 23DF unresolved A6

.org $23F2
    .hole 3                   ; 23F2 unresolved A6

.org $23F8
    .hole 1                   ; 23F8 unresolved A6

.org $23FE
    .hole 2                   ; 23FE unresolved A6
