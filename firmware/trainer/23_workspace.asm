; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2300
    .byte $64, $C8, $2C, $90, $F4, $58, $BC, $20 ; 2300 unclassified
    .byte $84, $00, $00, $01, $01, $01, $02, $02 ; 2308 unclassified
    .byte $03, $03            ; 2310 unclassified

; Traced | reads $22 | writes $7E
sub_2312:
    ADD B2                    ; 2312 +В
    SUBK 3                    ; 2313 −К
    BW2 branch_2352           ; 2314 УП2
    ST [$7E]                  ; 2316 ↑Я
    ADD B2                    ; 2318 +В
    DISPATCH $23              ; 2319 ПК
    .byte lo(case_231E), lo(case_2325) ; 231B dispatch offsets
    .byte $32                 ; 231D unclassified

; Traced | reads $07,$18 | writes $18,$7F
case_231E:
    ADD [$07]                 ; 231E +Я
    ST A0                     ; 2320 ↑А
    ADD.H A0                  ; 2321 +СА
    ST [$7F]                  ; 2322 ↑Я
    RET                       ; 2324 ВВ

; Traced | reads $07,$19 | writes $19,$7F
case_2325:
    ADD [$07]                 ; 2325 +Я
    ST A1                     ; 2327 ↑А
    ADD A1                    ; 2328 +А
    SUB.H A1                  ; 2329 −СА
    SUB.H A1                  ; 232A −СА
    SUB.H A1                  ; 232B −СА
    SUB.H A1                  ; 232C −СА
    SUB.H A1                  ; 232D −СА
    SUB.H A1                  ; 232E −СА
    ST [$7F]                  ; 232F ↑Я
    RET                       ; 2331 ВВ
    .byte $24, $07, $F0, $90, $E1, $24, $06, $F2 ; 2332 unclassified
    .byte $A2, $D1, $03, $28, $A0, $23, $08, $26 ; 233A unclassified
    .byte $25, $7E, $A0, $68, $26, $24, $7F, $25 ; 2342 unclassified
    .byte $7F, $2E, $4E, $3B, $24, $7E, $5C, $3B ; 234A unclassified

branch_2352:
    ADDI $0B                  ; 2352 +С ?
    CALL sub_214D             ; 2354 ПВ ?
    RET                       ; 2356 ВВ ?
    .byte $26, $3B            ; 2357 unclassified

loop_2359:
    DISPATCH $25              ; 2359 ПК
    .byte lo(case_2564)       ; 235B dispatch offsets

; Traced | writes $31,$61
case_235C:
    ADDI $82                  ; 235C +С
    CALL store_a0_2280        ; 235E ПВ
    ADDI $78                  ; 2360 +С
    CALL store_a0_2280        ; 2362 ПВ
    ADDK 1                    ; 2364 +К
    ST [$31]                  ; 2365 ↑Я
    ST [$61]                  ; 2367 ↑Я
    CALL sub_228A             ; 2369 ПВ
    DISPATCH $0F              ; 236B ПК
    .byte lo(case_0F8E)       ; 236D dispatch offsets
    .byte $12, $A0, $23, $6E, $02, $44, $6C, $25 ; 236E unclassified
    .byte $33, $30, $37, $33, $38, $01, $B9, $2F ; 2376 unclassified
    .byte $81                 ; 237E unclassified

; Traced
call_200A_237F:
    CALL increment_pair_68    ; 237F ПВ

; Traced | reads $18,$36,$5E | writes $18,$4A
case_2381:
    ADD [$5E]                 ; 2381 +Я
    SUBK 1                    ; 2383 −К
    BNW1 branch_2388          ; 2384 УП0
    CALL sub_2293             ; 2386 ПВ ?

branch_2388:
    BANK                      ; 2388 УСП
    CALL sub_1647             ; 2389 ПВ
    ST A0                     ; 238B ↑А
    ADD A0                    ; 238C +А
    ST [$4A]                  ; 238D ↑Я
    ADD [$36]                 ; 238F +Я
    SUBK 1                    ; 2391 −К
    BNW1 loop_2359            ; 2392 УП0
    ADD A0                    ; 2394 +А
    ANDI $E0                  ; 2395 ∧
    BW1 call_200A_23BD        ; 2397 УП1
    ADD A0                    ; 2399 +А
    ANDI $C0                  ; 239A ∧
    XORI $80                  ; 239C ДС
    BNW1 call_200A_237F       ; 239E УП0
    ADD A0                    ; 23A0 +А
    ANDI $10                  ; 23A1 ∧
    BNW1 call_200A_23BD       ; 23A3 УП0
    ADD A0                    ; 23A5 +А
    ANDI $20                  ; 23A6 ∧
    BNW1 call_200A_237F       ; 23A8 УП0
    ADD.L A0                  ; 23AA +МА
    DISPATCH $23              ; 23AB ПК
    .byte lo(call_200A_23BD), lo(case_23C1), lo(case_23CA), lo(case_23F5), lo(case_23F5), lo(case_23F5), lo(case_23F5) ; 23AD dispatch offsets
    .byte $7F                 ; 23B4 unclassified
    .byte lo(case_23F5)       ; 23B5 dispatch offsets
    .byte $7F                 ; 23B6 unclassified
    .byte lo(case_23FA), lo(call_200A_237F), lo(call_200A_237F), lo(call_200A_237F) ; 23B7 dispatch offsets
    .byte $7F                 ; 23BB unclassified
    .byte lo(call_200A_237F)  ; 23BC dispatch offsets

; Traced
call_200A_23BD:
    CALL increment_pair_68    ; 23BD ПВ
    JMP call_200A_237F        ; 23BF БП

; Traced | reads $35 | writes $36
case_23C1:
    ADD [$35]                 ; 23C1 +Я
    SUBK 1                    ; 23C3 −К
    BNW1 branch_23FB          ; 23C4 УП0
    ST [$36]                  ; 23C6 ↑Я
    JMP call_200A_237F        ; 23C8 БП

; Traced | reads 7 addresses | writes $20,$35
case_23CA:
    ADD [$35]                 ; 23CA +Я
    SUBK 1                    ; 23CC −К
    BNW1 branch_23E8          ; 23CD УП0
    ADD [$8C]                 ; 23CF +Я
    ST B0                     ; 23D1 ↑В
    ADD [pointer_0_high]      ; 23D2 +Я
    SUB B0                    ; 23D4 −В
    SUBK 1                    ; 23D5 −К
    BW2 branch_23E8           ; 23D6 УП2
    ADD [$8D]                 ; 23D8 +Я
    ST B0                     ; 23DA ↑В
    ADD [pointer_0_low]       ; 23DB +Я
    SUB B0                    ; 23DD −В
    SUBK 1                    ; 23DE −К
    BW2 branch_23E8           ; 23DF УП2
    ADD [$37]                 ; 23E1 +Я
    SUBK 1                    ; 23E3 −К
    BNW1 branch_23EE          ; 23E4 УП0
    ST [$35]                  ; 23E6 ↑Я

branch_23E8:
    ADDI $68                  ; 23E8 +С
    CALL store_a1_2175        ; 23EA ПВ
    JMP call_200A_237F        ; 23EC БП

branch_23EE:
    ADDI $68                  ; 23EE +С ?
    CALL store_a1_2175        ; 23F0 ПВ ?
    DISPATCH $26              ; 23F2 ПК ?
    .byte $A6                 ; 23F4 unclassified

; Traced | reads $18 | writes $18
case_23F5:
    ADD A0                    ; 23F5 +А
    ADDI $7D                  ; 23F6 +С
    ST A0                     ; 23F8 ↑А
    ADDK 1                    ; 23F9 +К

; Traced
case_23FA:
    ADDK 1                    ; 23FA +К

branch_23FB:
    DISPATCH $24              ; 23FB ПК
    .byte $4B                 ; 23FD unclassified
    .byte lo(store_64_24AA), lo(case_2400) ; 23FE dispatch offsets

.org $2400

; Traced | reads $18
case_2400:
    ADD A0                    ; 2400 +А
    DISPATCH $24              ; 2401 ПК
    .byte lo(call_22D7_2409), lo(call_2025_2414), lo(call_22D7_241E), lo(store_35_2418) ; 2403 dispatch offsets
    .byte $11                 ; 2407 unclassified
    .byte lo(case_2428)       ; 2408 dispatch offsets

; Traced | reads $47
call_22D7_2409:
    CALL call_21B1_22D7       ; 2409 ПВ
    ADD [$47]                 ; 240B +Я
    XORI $84                  ; 240D ДС
    BNW1 call_22D7_2409       ; 240F УП0

loop_2411:
    DISPATCH $23              ; 2411 ПК
    .byte lo(call_200A_237F)  ; 2413 dispatch offsets

; Traced
call_2025_2414:
    CALL sub_2025             ; 2414 ПВ
    CALL sub_2025             ; 2416 ПВ

; Traced | writes $35,$36
store_35_2418:
    ST [$35]                  ; 2418 ↑Я
    ST [$36]                  ; 241A ↑Я
    JMP loop_2411             ; 241C БП

; Traced | reads $47
call_22D7_241E:
    CALL call_21B1_22D7       ; 241E ПВ
    ADD [$47]                 ; 2420 +Я
    XORI $86                  ; 2422 ДС
    BNW1 call_22D7_241E       ; 2424 УП0
    JMP loop_2411             ; 2426 БП

; Traced | writes $35
case_2428:
    ADDK 1                    ; 2428 +К
    ST [$35]                  ; 2429 ↑Я
    JMP case_2490             ; 242B БП

; Traced | reads $18
case_242D:
    ADD A0                    ; 242D +А
    ANDI $1F                  ; 242E ∧
    DISPATCH $24              ; 2430 ПК
    .byte lo(case_2445), lo(case_244B), lo(case_244B), lo(case_2457), lo(case_244B), lo(call_200A_2453), lo(store_35_2418), lo(case_2476) ; 2432 dispatch offsets
    .byte lo(case_2490), lo(case_249D), lo(store_64_24AA), lo(case_24E4), lo(call_2152_24DA), lo(case_24B2), lo(store_43_24AE), lo(case_24F0) ; 243A dispatch offsets
    .byte lo(case_24F7), lo(case_24F8), lo(dispatch_24F9) ; 2442 dispatch offsets

; Traced | writes $5B
case_2445:
    ADDK 1                    ; 2445 +К
    ST [$5B]                  ; 2446 ↑Я
    DISPATCH $25              ; 2448 ПК
    .byte lo(case_2599)       ; 244A dispatch offsets

; Traced | writes $35
case_244B:
    ADDI $68                  ; 244B +С
    CALL store_a1_2175        ; 244D ПВ

loop_244F:
    ST [$35]                  ; 244F ↑Я
    JMP loop_2411             ; 2451 БП

; Traced
call_200A_2453:
    CALL increment_pair_68    ; 2453 ПВ
    JMP case_2463             ; 2455 БП

; Traced
case_2457:
    ADDI $69                  ; 2457 +С
    CALL decrement_pointer    ; 2459 ПВ
    ADDI $69                  ; 245B +С
    CALL store_a2_215B        ; 245D ПВ
    CALL increment_pair_68    ; 245F ПВ
    CALL increment_pair_68    ; 2461 ПВ

; Traced | reads $35,$66,$67 | writes $35,$8C,$8D
case_2463:
    ADD [$35]                 ; 2463 +Я
    SUBK 1                    ; 2465 −К
    BW1 branch_2473           ; 2466 УП1
    ADD [pointer_0_high]      ; 2468 +Я
    ST [$8C]                  ; 246A ↑Я
    ADD [pointer_0_low]       ; 246C +Я
    ST [$8D]                  ; 246E ↑Я
    ADDK 1                    ; 2470 +К
    ST [$35]                  ; 2471 ↑Я

branch_2473:
    DISPATCH $23              ; 2473 ПК
    .byte lo(case_2381)       ; 2475 dispatch offsets

; Traced | reads $37,$6A,$6B | writes $37,$8E,$8F
case_2476:
    ADD [$37]                 ; 2476 +Я
    SUBK 1                    ; 2478 −К
    BW2 branch_2483           ; 2479 УП2
    ADD [pointer_2_high]      ; 247B +Я
    ST [$8E]                  ; 247D ↑Я
    ADD [pointer_2_low]       ; 247F +Я
    ST [$8F]                  ; 2481 ↑Я

branch_2483:
    ADD [$37]                 ; 2483 +Я
    ADDK.ST 1                 ; 2485 +К↑
    ADDI $6B                  ; 2486 +С
    CALL store_a2_215B        ; 2488 ПВ
    ADDI $8D                  ; 248A +С
    CALL store_a2_215B        ; 248C ПВ
    JMP loop_2411             ; 248E БП

; Traced | reads $37 | writes $37
case_2490:
    ADDI $8C                  ; 2490 +С
    CALL store_a1_2175        ; 2492 ПВ
    ADDI $6A                  ; 2494 +С
    CALL store_a1_2175        ; 2496 ПВ
    ADD [$37]                 ; 2498 +Я
    SUBK.ST 1                 ; 249A −К↑
    JMP loop_2411             ; 249B БП

; Traced | writes $64
case_249D:
    ADDI $9B                  ; 249D +С
    CALL copy_pointer         ; 249F ПВ
    ADDI $2A                  ; 24A1 +С
    CALL copy_pointer         ; 24A3 ПВ
    ADDK 1                    ; 24A5 +К
    ST [$64]                  ; 24A6 ↑Я
    JMP loop_2411             ; 24A8 БП

; Traced | writes $64
store_64_24AA:
    ST [$64]                  ; 24AA ↑Я
    JMP loop_2411             ; 24AC БП

; Traced | writes $43
store_43_24AE:
    ST [$43]                  ; 24AE ↑Я
    JMP loop_2411             ; 24B0 БП

; Traced | reads $20,$3B,$3C | writes $20,$3B
case_24B2:
    ADD [$3B]                 ; 24B2 +Я
    XORI $00                  ; 24B4 ДС
    BW1 branch_24C7           ; 24B6 УП1
    CALL sub_2025             ; 24B8 ПВ
    CALL fetch_pair_66        ; 24BA ПВ
    ST B0                     ; 24BC ↑В
    ADD [$3C]                 ; 24BD +Я
    SUB B0                    ; 24BF −В
    XORI $00                  ; 24C0 ДС
    BW1 loop_2411             ; 24C2 УП1

loop_24C4:
    DISPATCH $26              ; 24C4 ПК ?
    .byte $9C                 ; 24C6 unclassified

branch_24C7:
    CALL fetch_pair_66        ; 24C7 ПВ
    ST [$3B]                  ; 24C9 ↑Я
    CALL sub_2025             ; 24CB ПВ
    ADD [$3B]                 ; 24CD +Я
    XORI $00                  ; 24CF ДС
    BW1 loop_2411             ; 24D1 УП1
    ADD [$3C]                 ; 24D3 +Я ?
    SUBK 1                    ; 24D5 −К ?
    BW2 loop_2411             ; 24D6 УП2 ?
    JMP loop_24C4             ; 24D8 БП ?

; Traced | writes $3B,$3C
call_2152_24DA:
    CALL fetch_pair_66        ; 24DA ПВ
    ST [$3B]                  ; 24DC ↑Я
    CALL fetch_pair_66        ; 24DE ПВ
    ST [$3C]                  ; 24E0 ↑Я
    JMP loop_2411             ; 24E2 БП

; Traced | reads $3B,$3C | writes $35,$3B
case_24E4:
    ADD [$3C]                 ; 24E4 +Я
    CALL store_b0_20BC        ; 24E6 ПВ
    ADD [$3B]                 ; 24E8 +Я
    CALL store_b0_20BC        ; 24EA ПВ
    ST [$3B]                  ; 24EC ↑Я
    JMP loop_244F             ; 24EE БП

; Traced | reads $43 | writes $43
case_24F0:
    ADD [$43]                 ; 24F0 +Я
    ADDK.ST 1                 ; 24F2 +К↑
    BW1 loop_24C4             ; 24F3 УП1
    JMP loop_2411             ; 24F5 БП

; Traced
case_24F7:
    ADDK 1                    ; 24F7 +К

; Traced
case_24F8:
    ADDK 1                    ; 24F8 +К

; Traced
dispatch_24F9:
    DISPATCH $25              ; 24F9 ПК
    .byte lo(case_2500), lo(case_2512), lo(case_251F) ; 24FB dispatch offsets
    .byte $38, $38            ; 24FE unclassified

.org $2500

; Traced | reads 7 addresses | writes $18,$19
case_2500:
    ADD [$47]                 ; 2500 +Я
    ST A1                     ; 2502 ↑А
    ADD.L A1                  ; 2503 +МА
    ADDI $38                  ; 2504 +С
    ST A0                     ; 2506 ↑А
    ADD.H [A0]                ; 2507 +С(А)
    SUB.H A1                  ; 2508 −СА
    SUBK 1                    ; 2509 −К
    BNW1 loop_250F            ; 250A УП0

; Traced | writes $36
case_250C:
    ADDK 1                    ; 250C +К
    ST [$36]                  ; 250D ↑Я

loop_250F:
    DISPATCH $23              ; 250F ПК
    .byte lo(call_200A_237F)  ; 2511 dispatch offsets

; Traced | reads $18,$19,$47 | writes 8 addresses
case_2512:
    ADD [$47]                 ; 2512 +Я
    ST A1                     ; 2514 ↑А
    ADD.L A1                  ; 2515 +МА
    ADDI $38                  ; 2516 +С
    ST A0                     ; 2518 ↑А
    ADD A1                    ; 2519 +А
    ANDI $F0                  ; 251A ∧
    ST [A0]                   ; 251C ↑(А)
    JMP loop_250F             ; 251D БП

; Traced | reads $47
case_251F:
    ADD [$47]                 ; 251F +Я
    DISPATCH $25              ; 2521 ПК
    .byte $26, $3C            ; 2523 unclassified
    .byte lo(case_2549)       ; 2525 dispatch offsets
    .byte $31, $0C, $A5, $28, $2E, $2E, $2F, $29 ; 2526 unclassified
    .byte $31, $0C, $00, $CA, $25, $41, $31, $0D ; 252E unclassified
    .byte $4B, $31, $12, $BB, $2F, $29, $24, $43 ; 2536 unclassified
    .byte $58, $24, $43, $68, $2E, $0F, $6C, $25 ; 253E unclassified
    .byte $35, $2F, $0C       ; 2546 unclassified

; Traced | reads $18,$20,$2F,$43 | writes $18,$20,$43
case_2549:
    ADD BF                    ; 2549 +В
    ADDI $D0                  ; 254A +С
    ST B0                     ; 254C ↑В
    ADD [$43]                 ; 254D +Я
    ST A0                     ; 254F ↑А
    ADD A0                    ; 2550 +А
    ADDI $EA                  ; 2551 +С
    BW2 branch_25DF           ; 2553 УП2
    ADD A0                    ; 2555 +А
    ADD A0                    ; 2556 +А
    ST A0                     ; 2557 ↑А
    ADD A0                    ; 2558 +А
    ADD A0                    ; 2559 +А
    ADD A0                    ; 255A +А
    ADD A0                    ; 255B +А
    ADD A0                    ; 255C +А
    ADD B0                    ; 255D +В
    ST [$43]                  ; 255E ↑Я
    BW2 branch_25DF           ; 2560 УП2
    JMP loop_250F             ; 2562 БП

; Traced | reads $18,$37,$47,$4A | writes $5B,$68,$69
case_2564:
    ADD A0                    ; 2564 +А
    ANDI $E0                  ; 2565 ∧
    BW1 branch_2587           ; 2567 УП1
    ADD A0                    ; 2569 +А
    ANDI $C0                  ; 256A ∧
    XORI $80                  ; 256C ДС
    BNW1 branch_2597          ; 256E УП0
    ADD A0                    ; 2570 +А
    ANDI $10                  ; 2571 ∧
    BW1 branch_2577           ; 2573 УП1
    CALL call_200A_21B1       ; 2575 ПВ

branch_2577:
    ADD A0                    ; 2577 +А
    ANDI $20                  ; 2578 ∧
    BW1 branch_2584           ; 257A УП1
    ADD [$37]                 ; 257C +Я
    SUBK 1                    ; 257E −К
    BW2 loop_250F             ; 257F УП2
    DISPATCH $2A              ; 2581 ПК
    .byte lo(case_2A00)       ; 2583 dispatch offsets

branch_2584:
    DISPATCH $24              ; 2584 ПК
    .byte lo(case_242D)       ; 2586 dispatch offsets

branch_2587:
    CALL call_200A_21B1       ; 2587 ПВ
    ADDI $69                  ; 2589 +С
    CALL store_a2_215B        ; 258B ПВ
    ADD [$4A]                 ; 258D +Я
    ST [pointer_1_high]       ; 258F ↑Я
    ADD [$47]                 ; 2591 +Я
    ST [pointer_1_low]        ; 2593 ↑Я
    JMP branch_25EC           ; 2595 БП

branch_2597:
    ST [$5B]                  ; 2597 ↑Я

; Traced
case_2599:
    ADDI $2F                  ; 2599 +С
    CALL call_207B_2096       ; 259B ПВ
    BW1 branch_25A3           ; 259D УП1
    CALL call_222C_2231       ; 259F ПВ
    JMP branch_25DE           ; 25A1 БП

branch_25A3:
    CALL sub_2293             ; 25A3 ПВ

; Traced | reads $60
case_25A5:
    ADD [$60]                 ; 25A5 +Я
    SUBK 1                    ; 25A7 −К
    BW1 branch_25AD           ; 25A8 УП1
    DISPATCH $26              ; 25AA ПК
    .byte lo(case_2600)       ; 25AC dispatch offsets

branch_25AD:
    CALL call_222C_2231       ; 25AD ПВ ?

; Traced | reads 5 addresses | writes $54,$88,$89
case_25AF:
    ADD BF                    ; 25AF +В
    ADDI $30                  ; 25B0 +С
    BW2 branch_25B7           ; 25B2 УП2
    ADDK 1                    ; 25B4 +К
    JMP branch_25BB           ; 25B5 БП

branch_25B7:
    ADD BF                    ; 25B7 +В
    BANK                      ; 25B8 УСП
    CALL lookup_0B6F          ; 25B9 ПВ

branch_25BB:
    ADD [$53]                 ; 25BB +Я
    ADDI $BF                  ; 25BD +С
    BW2 branch_25C6           ; 25BF УП2
    ADD [$53]                 ; 25C1 +Я
    SUBK 1                    ; 25C3 −К
    BW2 branch_25CE           ; 25C4 УП2

branch_25C6:
    ADD [pointer_2_high]      ; 25C6 +Я
    ST [$88]                  ; 25C8 ↑Я
    ADD [pointer_2_low]       ; 25CA +Я
    ST [$89]                  ; 25CC ↑Я

branch_25CE:
    ADD [$53]                 ; 25CE +Я
    ST [$54]                  ; 25D0 ↑Я
    ADD BF                    ; 25D2 +В
    CALL sub_2187             ; 25D3 ПВ
    ADDI $85                  ; 25D5 +С
    CALL increment_pointer    ; 25D7 ПВ
    ADD [$31]                 ; 25D9 +Я
    SUBK 1                    ; 25DB −К
    BW1 branch_25E0           ; 25DC УП1

branch_25DE:
    ADDK 1                    ; 25DE +К

branch_25DF:
    ADDK 1                    ; 25DF +К

branch_25E0:
    DISPATCH $26              ; 25E0 ПК
    .byte $59, $9C            ; 25E2 unclassified
    .byte lo(case_264C)       ; 25E4 dispatch offsets
    .byte $38, $C0, $02, $31, $80, $F7, $3B ; 25E5 unclassified

branch_25EC:
    DISPATCH $24              ; 25EC ПК
    .byte lo(case_2463)       ; 25EE dispatch offsets

; Traced | reads $19,$1A,$1B,$1C | writes $1B,$1C
sub_25EF:
    ADD A1                    ; 25EF +А
    ADD A3                    ; 25F0 +А
    ST A3                     ; 25F1 ↑А
    ADD A2                    ; 25F2 +А
    ADD A4                    ; 25F3 +А
    ST A4                     ; 25F4 ↑А
    BW2 branch_25F8           ; 25F5 УП2
    RET                       ; 25F7 ВВ

branch_25F8:
    ADD A3                    ; 25F8 +А ?
    ADDK.ST 1                 ; 25F9 +К↑ ?
    RET                       ; 25FA ВВ ?
    .byte $38, $25, $5E, $2F, $A3 ; 25FB unclassified

.org $2600

; Traced | reads $2F,$82 | writes $20
case_2600:
    ADDI $2E                  ; 2600 +С
    CALL call_207B_2096       ; 2602 ПВ
    BW1 branch_262F           ; 2604 УП1
    ADD [$84]                 ; 2606 +Я ?
    ST A3                     ; 2608 ↑А ?
    ADD [$85]                 ; 2609 +Я ?
    ST A4                     ; 260B ↑А ?
    ADDI $EF                  ; 260C +С ?
    CALL copy_pointer         ; 260E ПВ ?

loop_2610:
    ADDI $F2                  ; 2610 +С ?
    CALL call_207B_2082       ; 2612 ПВ ?
    BW1 branch_2629           ; 2614 УП1 ?
    ADDI $84                  ; 2616 +С ?
    CALL read_pointed_byte    ; 2618 ПВ ?
    ST B0                     ; 261A ↑В ?
    ADDI $85                  ; 261B +С ?
    CALL increment_pointer    ; 261D ПВ ?
    ADDI $84                  ; 261F +С ?
    CALL write_pointed_byte   ; 2621 ПВ ?
    ADDI $F2                  ; 2623 +С ?
    CALL subtract_low_digit   ; 2625 ПВ ?
    JMP loop_2610             ; 2627 БП ?

branch_2629:
    ADD A3                    ; 2629 +А ?
    ST [$84]                  ; 262A ↑Я ?
    ADD A4                    ; 262C +А ?
    ST [$85]                  ; 262D ↑Я ?

branch_262F:
    ADDI $83                  ; 262F +С
    CALL increment_pointer    ; 2631 ПВ
    ADD [$82]                 ; 2633 +Я
    XORI $0E                  ; 2635 ДС
    BNW1 branch_263B          ; 2637 УП0
    CALL sub_20ED             ; 2639 ПВ ?

branch_263B:
    ST B0                     ; 263B ↑В
    ADD BF                    ; 263C +В
    ST B0                     ; 263D ↑В
    ADDI $6A                  ; 263E +С
    CALL write_pointed_byte   ; 2640 ПВ
    DISPATCH $25              ; 2642 ПК
    .byte lo(case_25AF)       ; 2644 dispatch offsets
    .byte $38                 ; 2645 unclassified

; Traced | reads $19
sub_2646:
    BANK                      ; 2646 УСП
    CALL store_a0_0725        ; 2647 ПВ
    ADD A1                    ; 2649 +А
    PAGE                      ; 264A УСМ
    RET                       ; 264B ВВ

; Traced | reads 10 addresses | writes $20,$21,$35,$5D
case_264C:
    ADD [$64]                 ; 264C +Я
    SUBK 1                    ; 264E −К
    BW1 branch_2679           ; 264F УП1
    BANK                      ; 2651 УСП
    CALL sub_09B6             ; 2652 ПВ
    BNW1 branch_2679          ; 2654 УП0
    ADDK 1                    ; 2656 +К
    ST [$5D]                  ; 2657 ↑Я

loop_2659:
    CALL increment_pair_6a    ; 2659 ПВ
    ADD [$60]                 ; 265B +Я
    SUBK 1                    ; 265D −К
    BNW1 branch_2668          ; 265E УП0
    ADDI $2E                  ; 2660 +С ?
    CALL call_207B_2096       ; 2662 ПВ ?
    BNW1 branch_2668          ; 2664 УП0 ?
    ST [$60]                  ; 2666 ↑Я ?

branch_2668:
    ADD [$31]                 ; 2668 +Я
    SUBK 1                    ; 266A −К
    BW1 branch_26AB           ; 266B УП1
    ADD [$37]                 ; 266D +Я
    SUBK 1                    ; 266F −К
    BW1 loop_2676             ; 2670 УП1
    ST B0                     ; 2672 ↑В
    ADD BF                    ; 2673 +В
    CALL store_b0_21EB        ; 2674 ПВ

loop_2676:
    DISPATCH $23              ; 2676 ПК
    .byte lo(case_2381)       ; 2678 dispatch offsets

branch_2679:
    ADD [$5B]                 ; 2679 +Я
    SUBK 1                    ; 267B −К
    BW1 branch_2690           ; 267C УП1
    ST B0                     ; 267E ↑В
    ADD BF                    ; 267F +В
    ST B0                     ; 2680 ↑В
    ADD [$4A]                 ; 2681 +Я
    SUB B0                    ; 2683 −В
    XORI $00                  ; 2684 ДС
    BNW1 loop_269C            ; 2686 УП0

loop_2688:
    CALL increment_pair_68    ; 2688 ПВ
    ST [$5D]                  ; 268A ↑Я
    ST [$35]                  ; 268C ↑Я
    JMP loop_2659             ; 268E БП

branch_2690:
    CALL call_200A_21B1       ; 2690 ПВ
    ADD [$47]                 ; 2692 +Я
    ST B0                     ; 2694 ↑В
    ST B1                     ; 2695 ↑В
    ADD BF                    ; 2696 +В
    SUB B0                    ; 2697 −В
    BW2 branch_26B2           ; 2698 УП2
    CALL increment_pair_68    ; 269A ПВ

loop_269C:
    ADD [$35]                 ; 269C +Я
    SUBK 1                    ; 269E −К
    BW1 branch_26AA           ; 269F УП1
    ADD [$37]                 ; 26A1 +Я
    SUBK 1                    ; 26A3 −К
    BW1 branch_26AA           ; 26A4 УП1
    CALL sub_213F             ; 26A6 ПВ ?
    JMP loop_2676             ; 26A8 БП ?

branch_26AA:
    ADDK 1                    ; 26AA +К

branch_26AB:
    DISPATCH $25              ; 26AB ПК
    .byte $A3                 ; 26AD unclassified
    .byte lo(case_250C)       ; 26AE dispatch offsets
    .byte $38, $26, $3B       ; 26AF unclassified

branch_26B2:
    CALL call_200A_21B1       ; 26B2 ПВ
    ADD [$47]                 ; 26B4 +Я
    SUB BF                    ; 26B6 −В
    BW2 loop_2688             ; 26B7 УП2
    JMP loop_269C             ; 26B9 БП

; Traced | reads $78,$79
sub_26BB:
    ADD [$78]                 ; 26BB +Я
    XORI $00                  ; 26BD ДС
    BNW1 branch_26C8          ; 26BF УП0
    ADD [$79]                 ; 26C1 +Я
    XORI $A8                  ; 26C3 ДС
    BNW1 branch_26C8          ; 26C5 УП0
    RET                       ; 26C7 ВВ

branch_26C8:
    CALL sub_2069             ; 26C8 ПВ ?
    ADDI $79                  ; 26CA +С ?
    CALL decrement_pointer    ; 26CC ПВ ?
    ADDI $78                  ; 26CE +С ?
    CALL read_pointed_byte    ; 26D0 ПВ ?
    ST B0                     ; 26D2 ↑В ?
    ADDI $6A                  ; 26D3 +С ?
    CALL write_pointed_byte   ; 26D5 ПВ ?
    JMP sub_26BB              ; 26D7 БП ?

; Traced | reads $31,$6A | writes $31,$6A
sub_26D9:
    ADD [$31]                 ; 26D9 +Я
    XORI $01                  ; 26DB ДС
    BW1 branch_26E1           ; 26DD УП1
    CALL sub_2756             ; 26DF ПВ ?

branch_26E1:
    ST [$31]                  ; 26E1 ↑Я
    ADDI $E9                  ; 26E3 +С
    CALL copy_pointer         ; 26E5 ПВ
    ADDI $E2                  ; 26E7 +С
    CALL copy_pointer         ; 26E9 ПВ
    ADD [pointer_2_high]      ; 26EB +Я
    ADDK.ST 4                 ; 26ED +К↑
    ADD [pointer_2_high]      ; 26EE +Я
    ADDI $F2                  ; 26F0 +С
    BW2 branch_26F6           ; 26F2 УП2
    JMP branch_26FC           ; 26F4 БП

branch_26F6:
    ADDI $0E                  ; 26F6 +С ?
    ST [pointer_2_high]       ; 26F8 ↑Я ?
    ST [pointer_2_low]        ; 26FA ↑Я ?

branch_26FC:
    DISPATCH $27              ; 26FC ПК
    .byte lo(case_2700)       ; 26FE dispatch offsets
    .byte $38                 ; 26FF unclassified

.org $2700

; Traced | writes $80,$81
case_2700:
    ADDI $2E                  ; 2700 +С
    CALL copy_pointer         ; 2702 ПВ
    CALL sub_26BB             ; 2704 ПВ
    ST [$80]                  ; 2706 ↑Я
    ST [$81]                  ; 2708 ↑Я
    CALL sub_21B9             ; 270A ПВ
    RET                       ; 270C ВВ
    .byte $23, $27, $00, $A2, $24, $8D, $C0, $24 ; 270D unclassified
    .byte $75, $40, $25, $75, $2E, $1C, $6C, $24 ; 2715 unclassified
    .byte $8C, $C0, $24, $74, $40, $25, $74, $01 ; 271D unclassified
    .byte $D7, $25, $64, $23, $9A, $00, $A2, $23 ; 2725 unclassified
    .byte $7B, $00, $59, $23, $7A, $01, $30, $00 ; 272D unclassified
    .byte $D5, $2E, $3D, $23, $7C, $02, $44, $3B ; 2735 unclassified
    .byte $80, $00, $CA, $2E, $47, $6C, $25, $64 ; 273D unclassified
    .byte $2F, $4C, $24, $64, $68, $2D, $50, $23 ; 2745 unclassified
    .byte $AB, $00, $A2, $23, $7B, $00, $59, $2F ; 274D unclassified
    .byte $30                 ; 2755 unclassified

; Static candidate
sub_2756:
    ADD [$31]                 ; 2756 +Я ?
    SUBK 1                    ; 2758 −К ?
    BW1 branch_276B           ; 2759 УП1 ?
    ADD [$37]                 ; 275B +Я ?
    XORI $00                  ; 275D ДС ?
    BW1 branch_2775           ; 275F УП1 ?
    ADD [$8E]                 ; 2761 +Я ?
    ST [pointer_2_high]       ; 2763 ↑Я ?
    ADD [$8F]                 ; 2765 +Я ?
    ST [pointer_2_low]        ; 2767 ↑Я ?
    JMP branch_2775           ; 2769 БП ?

branch_276B:
    ADDI $E9                  ; 276B +С ?
    CALL copy_pointer         ; 276D ПВ ?
    ADDI $0E                  ; 276F +С ?
    ST [pointer_2_high]       ; 2771 ↑Я ?
    ST [pointer_2_low]        ; 2773 ↑Я ?

branch_2775:
    ADDI $21                  ; 2775 +С ?
    CALL copy_pointer         ; 2777 ПВ ?
    CALL sub_26BB             ; 2779 ПВ ?
    ADDI $0E                  ; 277B +С ?
    ST [pointer_3_high]       ; 277D ↑Я ?
    ST [pointer_3_low]        ; 277F ↑Я ?
    ST [$39]                  ; 2781 ↑Я ?
    ADDI $0F                  ; 2783 +С ?
    ST [pointer_0_high]       ; 2785 ↑Я ?
    SUBK 1                    ; 2787 −К ?
    ST [pointer_0_low]        ; 2788 ↑Я ?
    ADD [pointer_2_low]       ; 278A +Я ?
    ADDI $58                  ; 278C +С ?
    ST [$8D]                  ; 278E ↑Я ?
    BW2 branch_2793           ; 2790 УП2 ?
    SUBK 1                    ; 2792 −К ?

branch_2793:
    ADD [pointer_2_high]      ; 2793 +Я ?
    ST [$8C]                  ; 2795 ↑Я ?
    ST B0                     ; 2797 ↑В ?

loop_2798:
    ADDI $21                  ; 2798 +С ?
    CALL call_207B_2082       ; 279A ПВ ?
    BW1 branch_27A8           ; 279C УП1 ?
    ADD [$39]                 ; 279E +Я ?
    SUBK 1                    ; 27A0 −К ?
    BNW1 branch_27DE          ; 27A1 УП0 ?
    ADDI $9E                  ; 27A3 +С ?
    CALL copy_pointer         ; 27A5 ПВ ?
    RET                       ; 27A7 ВВ ?

branch_27A8:
    CALL call_222C_2231       ; 27A8 ПВ ?
    ADD [$39]                 ; 27AA +Я ?
    SUBK 1                    ; 27AC −К ?
    BW1 branch_27C7           ; 27AD УП1 ?
    ADD BF                    ; 27AF +В ?
    ST A0                     ; 27B0 ↑А ?
    ADD.H A0                  ; 27B1 +СА ?
    DISPATCH $27              ; 27B2 ПК ?
    .byte $F6, $F6, $C7, $C7, $C7, $C7, $C7, $C7 ; 27B4 unclassified
    .byte $FB, $C4, $D1, $D1, $E7, $C7, $C7, $C7 ; 27BC unclassified
    .byte $23, $2C, $CF       ; 27C4 unclassified

branch_27C7:
    CALL increment_pair_6a    ; 27C7 ПВ ?
    CALL sub_219C             ; 27C9 ПВ ?
    ADDI $79                  ; 27CB +С ?
    CALL increment_pointer    ; 27CD ПВ ?
    JMP loop_2798             ; 27CF БП ?
    .byte $8F, $21, $7F, $CF, $8F, $20, $22, $2C ; 27D1 unclassified
    .byte $C7, $00, $00, $2F, $98 ; 27D9 unclassified

branch_27DE:
    ADDK 1                    ; 27DE +К ?
    ST [$39]                  ; 27DF ↑Я ?
    ADDI $E1                  ; 27E1 +С ?
    CALL copy_pointer         ; 27E3 ПВ ?
    JMP loop_2798             ; 27E5 БП ?
    .byte $8F, $23, $50, $08, $30, $23, $20, $00 ; 27E7 unclassified
    .byte $38, $8F, $09, $7D, $CF, $2F, $C9, $23 ; 27EF unclassified
    .byte $72, $09, $64, $6C, $30, $28, $BA, $65 ; 27F7 unclassified
    .byte $38                 ; 27FF unclassified
