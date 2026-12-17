; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $2300
    .byte $64, $C8, $2C, $90, $F4, $58, $BC, $20 ; 2300 unclassified
    .byte $84, $00, $00, $01, $01, $01, $02, $02 ; 2308 unclassified
    .byte $03, $03            ; 2310 unclassified

; Traced | reads $22 | writes $7E
compare_b2_with_3:
    ADD B2                    ; 2312 +В
    SUBK 3                    ; 2313 −К
    BW2 resume_addi_0b        ; 2314 УП2
    ST [$7E]                  ; 2316 ↑Я
    ADD B2                    ; 2318 +В
    DISPATCH $23              ; 2319 ПК
    .byte lo(load_cell_07_into_a0) ; 231B dispatch offset
    .byte lo(load_cell_07_into_a1) ; 231C dispatch offset
    .byte $32                 ; 231D unclassified

; Traced | reads $07,$18 | writes $18,$7F
load_cell_07_into_a0:
    ADD [$07]                 ; 231E +Я
    ST A0                     ; 2320 ↑А
    ADD.H A0                  ; 2321 +СА
    ST [$7F]                  ; 2322 ↑Я
    RET                       ; 2324 ВВ

; Traced | reads $07,$19 | writes $19,$7F
load_cell_07_into_a1:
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

resume_addi_0b:
    ADDI $0B                  ; 2352 +С ?
    CALL invoke_editor_store_ba_and_clear_a2 ; 2354 ПВ ?
    RET                       ; 2356 ВВ ?
    .byte $26, $3B            ; 2357 unclassified

; observed · Select the next workspace handler on page $25
dispatch_workspace_state:
    DISPATCH $25              ; 2359 ПК
    .byte lo(classify_table_byte) ; 235B dispatch offset

; Traced | writes $31,$61
set_pair_to_a8_with_82:
    ADDI $82                  ; 235C +С
    CALL set_pair_to_a8       ; 235E ПВ
    ADDI $78                  ; 2360 +С
    CALL set_pair_to_a8       ; 2362 ПВ
    ADDK 1                    ; 2364 +К
    ST [$31]                  ; 2365 ↑Я
    ST [$61]                  ; 2367 ↑Я
    CALL initialize_workspace_pointers ; 2369 ПВ
    DISPATCH $0F              ; 236B ПК
    .byte lo(invoke_compare_cell_31_with_01) ; 236D dispatch offset
    .byte $12, $A0, $23, $6E, $02, $44, $6C, $25 ; 236E unclassified
    .byte $33, $30, $37, $33, $38, $01, $B9, $2F ; 2376 unclassified
    .byte $81                 ; 237E unclassified

; observed · Advance pointer one before dispatching to page $25
advance_and_dispatch:
    CALL increment_pair_68    ; 237F ПВ

; observed · Read the inline page $25 dispatch table
dispatch_workspace_operation:
    ADD [$5E]                 ; 2381 +Я
    SUBK 1                    ; 2383 −К
    BNW1 fetch_workspace_byte ; 2384 УП0
    CALL poll_keyboard_across_banks ; 2386 ПВ ?

; observed · Read via the translator table and save the result at $4A
fetch_workspace_byte:
    BANK                      ; 2388 УСП
    CALL fetch_translation_table ; 2389 ПВ
    ST A0                     ; 238B ↑А
    ADD A0                    ; 238C +А
    ST [$4A]                  ; 238D ↑Я
    ADD [$36]                 ; 238F +Я
    SUBK 1                    ; 2391 −К
    BNW1 dispatch_workspace_state ; 2392 УП0
    ADD A0                    ; 2394 +А
    ANDI $E0                  ; 2395 ∧
    BW1 skip_workspace_byte   ; 2397 УП1
    ADD A0                    ; 2399 +А
    ANDI $C0                  ; 239A ∧
    XORI $80                  ; 239C ДС
    BNW1 advance_and_dispatch ; 239E УП0
    ADD A0                    ; 23A0 +А
    ANDI $10                  ; 23A1 ∧
    BNW1 skip_workspace_byte  ; 23A3 УП0
    ADD A0                    ; 23A5 +А
    ANDI $20                  ; 23A6 ∧
    BNW1 advance_and_dispatch ; 23A8 УП0
    ADD.L A0                  ; 23AA +МА
    DISPATCH $23              ; 23AB ПК
    .byte lo(skip_workspace_byte)  ; 23AD dispatch offset
    .byte lo(test_workspace_mode) ; 23AE dispatch offset
    .byte lo(select_workspace_pointer) ; 23AF dispatch offset
    .byte lo(store_adjusted_a0_in_a0) ; 23B0 dispatch offset
    .byte lo(store_adjusted_a0_in_a0) ; 23B1 dispatch offset
    .byte lo(store_adjusted_a0_in_a0) ; 23B2 dispatch offset
    .byte lo(store_adjusted_a0_in_a0) ; 23B3 dispatch offset
    .byte $7F                 ; 23B4 unclassified
    .byte lo(store_adjusted_a0_in_a0) ; 23B5 dispatch offset
    .byte $7F                 ; 23B6 unclassified
    .byte lo(advance_workspace_selector) ; 23B7 dispatch offset
    .byte lo(advance_and_dispatch) ; 23B8 dispatch offset
    .byte lo(advance_and_dispatch) ; 23B9 dispatch offset
    .byte lo(advance_and_dispatch) ; 23BA dispatch offset
    .byte $7F                 ; 23BB unclassified
    .byte lo(advance_and_dispatch) ; 23BC dispatch offset

; observed · Advance pointer one twice via the shared dispatch
skip_workspace_byte:
    CALL increment_pair_68    ; 23BD ПВ
    JMP advance_and_dispatch  ; 23BF БП

; Traced | reads $35 | writes $36
; Dispatch $23AB index $01
test_workspace_mode:
    ADD [$35]                 ; 23C1 +Я
    SUBK 1                    ; 23C3 −К
    BNW1 dispatch_to_page_24  ; 23C4 УП0
    ST [$36]                  ; 23C6 ↑Я
    JMP advance_and_dispatch  ; 23C8 БП

; Traced | reads 7 addresses | writes $20,$35
; Dispatch $23AB index $02
select_workspace_pointer:
    ADD [$35]                 ; 23CA +Я
    SUBK 1                    ; 23CC −К
    BNW1 .addi_68             ; 23CD УП0
    ADD [$8C]                 ; 23CF +Я
    ST B0                     ; 23D1 ↑В
    ADD [pointer_0_high]      ; 23D2 +Я
    SUB B0                    ; 23D4 −В
    SUBK 1                    ; 23D5 −К
    BW2 .addi_68              ; 23D6 УП2
    ADD [$8D]                 ; 23D8 +Я
    ST B0                     ; 23DA ↑В
    ADD [pointer_0_low]       ; 23DB +Я
    SUB B0                    ; 23DD −В
    SUBK 1                    ; 23DE −К
    BW2 .addi_68              ; 23DF УП2
    ADD [$37]                 ; 23E1 +Я
    SUBK 1                    ; 23E3 −К
    BNW1 .pop_pair_with_68    ; 23E4 УП0
    ST [$35]                  ; 23E6 ↑Я

.addi_68:
    ADDI $68                  ; 23E8 +С
    CALL pop_pair             ; 23EA ПВ
    JMP advance_and_dispatch  ; 23EC БП

.pop_pair_with_68:
    ADDI $68                  ; 23EE +С ?
    CALL pop_pair             ; 23F0 ПВ ?
    DISPATCH $26              ; 23F2 ПК ?
    .byte $A6                 ; 23F4 unclassified

; Traced | reads $18 | writes $18
store_adjusted_a0_in_a0:
    ADD A0                    ; 23F5 +А
    ADDI $7D                  ; 23F6 +С
    ST A0                     ; 23F8 ↑А
    ADDK 1                    ; 23F9 +К

; Traced
; Dispatch $23AB index $0A
advance_workspace_selector:
    ADDK 1                    ; 23FA +К

dispatch_to_page_24:
    DISPATCH $24              ; 23FB ПК
    .byte $4B                 ; 23FD unclassified
    .byte lo(workspace_store_cell_64) ; 23FE dispatch offset
    .byte lo(dispatch_by_a0)       ; 23FF dispatch offset

.org $2400

; Traced | reads $18
dispatch_by_a0:
    ADD A0                    ; 2400 +А
    DISPATCH $24              ; 2401 ПК
    .byte lo(fetch_and_test_current_byte) ; 2403 dispatch offset
    .byte lo(advance_stack_twice) ; 2404 dispatch offset
    .byte lo(fetch_next_workspace_action) ; 2405 dispatch offset
    .byte lo(store_cell_35_and_clear_cell_36) ; 2406 dispatch offset
    .byte $11                 ; 2407 unclassified
    .byte lo(load_1_into_cell_35)  ; 2408 dispatch offset

; Traced | reads $47
; Dispatch $2401 index $00
fetch_and_test_current_byte:
    CALL begin_advance_and_fetch ; 2409 ПВ
    ADD [current_byte]        ; 240B +Я
    XORI $84                  ; 240D ДС
    BNW1 fetch_and_test_current_byte ; 240F УП0

; observed · Transfer to page $23 through the inline table
dispatch_workspace_action:
    DISPATCH $23              ; 2411 ПК
    .byte lo(advance_and_dispatch) ; 2413 dispatch offset

; Traced
; Dispatch $2401 index $01
advance_stack_twice:
    CALL advance_stack_pointer ; 2414 ПВ
    CALL advance_stack_pointer ; 2416 ПВ

; Traced | writes $35,$36
store_cell_35_and_clear_cell_36:
    ST [$35]                  ; 2418 ↑Я
    ST [$36]                  ; 241A ↑Я
    JMP dispatch_workspace_action ; 241C БП

; Traced | reads $47
; Dispatch $2401 index $02
fetch_next_workspace_action:
    CALL begin_advance_and_fetch ; 241E ПВ
    ADD [current_byte]        ; 2420 +Я
    XORI $86                  ; 2422 ДС
    BNW1 fetch_next_workspace_action ; 2424 УП0
    JMP dispatch_workspace_action ; 2426 БП

; Traced | writes $35
load_1_into_cell_35:
    ADDK 1                    ; 2428 +К
    ST [$35]                  ; 2429 ↑Я
    JMP pop_pair_with_8c      ; 242B БП

; Traced | reads $18
; observed · Mask A0 to a five-bit index for page $24
dispatch_low_five_bits:
    ADD A0                    ; 242D +А
    ANDI $1F                  ; 242E ∧
    DISPATCH $24              ; 2430 ПК
    .byte lo(load_1_into_cell_5b)  ; 2432 dispatch offset
    .byte lo(restore_workspace_pair) ; 2433 dispatch offset
    .byte lo(restore_workspace_pair) ; 2434 dispatch offset
    .byte lo(decrement_pointer_with_69) ; 2435 dispatch offset
    .byte lo(restore_workspace_pair) ; 2436 dispatch offset
    .byte lo(advance_translation_cursor) ; 2437 dispatch offset
    .byte lo(store_cell_35_and_clear_cell_36) ; 2438 dispatch offset
    .byte lo(compare_cell_37_with_1) ; 2439 dispatch offset
    .byte lo(pop_pair_with_8c)     ; 243A dispatch offset
    .byte lo(copy_pointer_with_9b) ; 243B dispatch offset
    .byte lo(workspace_store_cell_64) ; 243C dispatch offset
    .byte lo(push_byte_with_cell_3c) ; 243D dispatch offset
    .byte lo(fetch_pair_66_into_cell_3b) ; 243E dispatch offset
    .byte lo(compare_cell_3b_with_00) ; 243F dispatch offset
    .byte lo(save_workspace_selector) ; 2440 dispatch offset
    .byte lo(increment_cell_43)    ; 2441 dispatch offset
    .byte lo(route_biased_table_byte) ; 2442 dispatch offset
    .byte lo(route_current_byte) ; 2443 dispatch offset
    .byte lo(dispatch_to_page_25)  ; 2444 dispatch offset

; Traced | writes $5B
load_1_into_cell_5b:
    ADDK 1                    ; 2445 +К
    ST [$5B]                  ; 2446 ↑Я
    DISPATCH $25              ; 2448 ПК
    .byte lo(compare_pointer_two_and_fifteen) ; 244A dispatch offset

; observed · Pop the pair beginning at $68
restore_workspace_pair:
    ADDI $68                  ; 244B +С
    CALL pop_pair             ; 244D ПВ

; observed · Store ACC at $35 then rejoin the workspace loop
update_workspace_state:
    ST [$35]                  ; 244F ↑Я
    JMP dispatch_workspace_action ; 2451 БП

; Traced
; Dispatch $2430 index $05
advance_translation_cursor:
    CALL increment_pair_68    ; 2453 ПВ
    JMP compare_cell_35_with_1 ; 2455 БП

; Traced
decrement_pointer_with_69:
    ADDI $69                  ; 2457 +С
    CALL decrement_pointer    ; 2459 ПВ
    ADDI $69                  ; 245B +С
    CALL push_pair            ; 245D ПВ
    CALL increment_pair_68    ; 245F ПВ
    CALL increment_pair_68    ; 2461 ПВ

; Traced | reads $35,$66,$67 | writes $35,$8C,$8D
compare_cell_35_with_1:
    ADD [$35]                 ; 2463 +Я
    SUBK 1                    ; 2465 −К
    BW1 .dispatch_to_page_23  ; 2466 УП1
    ADD [pointer_0_high]      ; 2468 +Я
    ST [$8C]                  ; 246A ↑Я
    ADD [pointer_0_low]       ; 246C +Я
    ST [$8D]                  ; 246E ↑Я
    ADDK 1                    ; 2470 +К
    ST [$35]                  ; 2471 ↑Я

.dispatch_to_page_23:
    DISPATCH $23              ; 2473 ПК
    .byte lo(dispatch_workspace_operation) ; 2475 dispatch offset

; Traced | reads $37,$6A,$6B | writes $37,$8E,$8F
compare_cell_37_with_1:
    ADD [$37]                 ; 2476 +Я
    SUBK 1                    ; 2478 −К
    BW2 .add_cell_37          ; 2479 УП2
    ADD [pointer_2_high]      ; 247B +Я
    ST [$8E]                  ; 247D ↑Я
    ADD [pointer_2_low]       ; 247F +Я
    ST [$8F]                  ; 2481 ↑Я

.add_cell_37:
    ADD [$37]                 ; 2483 +Я
    ADDK.ST 1                 ; 2485 +К↑
    ADDI $6B                  ; 2486 +С
    CALL push_pair            ; 2488 ПВ
    ADDI $8D                  ; 248A +С
    CALL push_pair            ; 248C ПВ
    JMP dispatch_workspace_action ; 248E БП

; Traced | reads $37 | writes $37
pop_pair_with_8c:
    ADDI $8C                  ; 2490 +С
    CALL pop_pair             ; 2492 ПВ
    ADDI $6A                  ; 2494 +С
    CALL pop_pair             ; 2496 ПВ
    ADD [$37]                 ; 2498 +Я
    SUBK.ST 1                 ; 249A −К↑
    JMP dispatch_workspace_action ; 249B БП

; Traced | writes $64
copy_pointer_with_9b:
    ADDI $9B                  ; 249D +С
    CALL copy_pointer         ; 249F ПВ
    ADDI $2A                  ; 24A1 +С
    CALL copy_pointer         ; 24A3 ПВ
    ADDK 1                    ; 24A5 +К
    ST [$64]                  ; 24A6 ↑Я
    JMP dispatch_workspace_action ; 24A8 БП

; Traced | writes $64
workspace_store_cell_64:
    ST [$64]                  ; 24AA ↑Я
    JMP dispatch_workspace_action ; 24AC БП

; Traced | writes $43
; Dispatch $2430 index $0E
save_workspace_selector:
    ST [$43]                  ; 24AE ↑Я
    JMP dispatch_workspace_action ; 24B0 БП

; Traced | reads $20,$3B,$3C | writes $20,$3B
compare_cell_3b_with_00:
    ADD [$3B]                 ; 24B2 +Я
    XORI $00                  ; 24B4 ДС
    BW1 resume_fetch_pair_66  ; 24B6 УП1
    CALL advance_stack_pointer ; 24B8 ПВ
    CALL fetch_pair_66        ; 24BA ПВ
    ST B0                     ; 24BC ↑В
    ADD [$3C]                 ; 24BD +Я
    SUB B0                    ; 24BF −В
    XORI $00                  ; 24C0 ДС
    BW1 dispatch_workspace_action ; 24C2 УП1

dispatch_to_page_26:
    DISPATCH $26              ; 24C4 ПК ?
    .byte $9C                 ; 24C6 unclassified

resume_fetch_pair_66:
    CALL fetch_pair_66        ; 24C7 ПВ
    ST [$3B]                  ; 24C9 ↑Я
    CALL advance_stack_pointer ; 24CB ПВ
    ADD [$3B]                 ; 24CD +Я
    XORI $00                  ; 24CF ДС
    BW1 dispatch_workspace_action ; 24D1 УП1
    ADD [$3C]                 ; 24D3 +Я ?
    SUBK 1                    ; 24D5 −К ?
    BW2 dispatch_workspace_action ; 24D6 УП2 ?
    JMP dispatch_to_page_26   ; 24D8 БП ?

; Traced | writes $3B,$3C
fetch_pair_66_into_cell_3b:
    CALL fetch_pair_66        ; 24DA ПВ
    ST [$3B]                  ; 24DC ↑Я
    CALL fetch_pair_66        ; 24DE ПВ
    ST [$3C]                  ; 24E0 ↑Я
    JMP dispatch_workspace_action ; 24E2 БП

; Traced | reads $3B,$3C | writes $35,$3B
push_byte_with_cell_3c:
    ADD [$3C]                 ; 24E4 +Я
    CALL push_byte            ; 24E6 ПВ
    ADD [$3B]                 ; 24E8 +Я
    CALL push_byte            ; 24EA ПВ
    ST [$3B]                  ; 24EC ↑Я
    JMP update_workspace_state ; 24EE БП

; Traced | reads $43 | writes $43
increment_cell_43:
    ADD [$43]                 ; 24F0 +Я
    ADDK.ST 1                 ; 24F2 +К↑
    BW1 dispatch_to_page_26   ; 24F3 УП1
    JMP dispatch_workspace_action ; 24F5 БП

; Traced
; Dispatch $2430 index $10
route_biased_table_byte:
    ADDK 1                    ; 24F7 +К

; Traced
; Dispatch $2430 index $11
route_current_byte:
    ADDK 1                    ; 24F8 +К

; Traced
dispatch_to_page_25:
    DISPATCH $25              ; 24F9 ПК
    .byte lo(index_low_digit_from_byte) ; 24FB dispatch offset
    .byte lo(load_current_byte_into_a1) ; 24FC dispatch offset
    .byte lo(dispatch_current_byte_value) ; 24FD dispatch offset
    .byte $38, $38            ; 24FE unclassified

.org $2500

; Traced | reads 7 addresses | writes $18,$19
; Dispatch $24F9 index $00
index_low_digit_from_byte:
    ADD [current_byte]        ; 2500 +Я
    ST A1                     ; 2502 ↑А
    ADD.L A1                  ; 2503 +МА
    ADDI $38                  ; 2504 +С
    ST A0                     ; 2506 ↑А
    ADD.H [A0]                ; 2507 +С(А)
    SUB.H A1                  ; 2508 −СА
    SUBK 1                    ; 2509 −К
    BNW1 repeat_dispatch_page_23 ; 250A УП0

; Traced | writes $36
load_1_into_cell_36:
    ADDK 1                    ; 250C +К
    ST [$36]                  ; 250D ↑Я

repeat_dispatch_page_23:
    DISPATCH $23              ; 250F ПК
    .byte lo(advance_and_dispatch) ; 2511 dispatch offset

; Traced | reads $18,$19,$47 | writes 8 addresses
load_current_byte_into_a1:
    ADD [current_byte]        ; 2512 +Я
    ST A1                     ; 2514 ↑А
    ADD.L A1                  ; 2515 +МА
    ADDI $38                  ; 2516 +С
    ST A0                     ; 2518 ↑А
    ADD A1                    ; 2519 +А
    ANDI $F0                  ; 251A ∧
    ST [A0]                   ; 251C ↑(А)
    JMP repeat_dispatch_page_23 ; 251D БП

; Traced | reads $47
; Dispatch $24F9 index $02
dispatch_current_byte_value:
    ADD [current_byte]        ; 251F +Я
    DISPATCH $25              ; 2521 ПК
    .byte $26, $3C            ; 2523 unclassified
    .byte lo(form_biased_byte_index) ; 2525 dispatch offset
    .byte $31, $0C, $A5, $28, $2E, $2E, $2F, $29 ; 2526 unclassified
    .byte $31, $0C, $00, $CA, $25, $41, $31, $0D ; 252E unclassified
    .byte $4B, $31, $12, $BB, $2F, $29, $24, $43 ; 2536 unclassified
    .byte $58, $24, $43, $68, $2E, $0F, $6C, $25 ; 253E unclassified
    .byte $35, $2F, $0C       ; 2546 unclassified

; Traced | reads $18,$20,$2F,$43 | writes $18,$20,$43
; Dispatch $2521 index $02
form_biased_byte_index:
    ADD BF                    ; 2549 +В
    ADDI $D0                  ; 254A +С
    ST B0                     ; 254C ↑В
    ADD [$43]                 ; 254D +Я
    ST A0                     ; 254F ↑А
    ADD A0                    ; 2550 +А
    ADDI $EA                  ; 2551 +С
    BW2 add_one_to_workspace_index ; 2553 УП2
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
    BW2 add_one_to_workspace_index ; 2560 УП2
    JMP repeat_dispatch_page_23 ; 2562 БП

; Traced | reads $18,$37,$47,$4A | writes $5B,$68,$69
; observed · Test the top three bits of A0 before selecting a table operation
classify_table_byte:
    ADD A0                    ; 2564 +А
    ANDI $E0                  ; 2565 ∧
    BW1 .begin_advance_and_fetch ; 2567 УП1
    ADD A0                    ; 2569 +А
    ANDI $C0                  ; 256A ∧
    XORI $80                  ; 256C ДС
    BNW1 .st_cell_5b          ; 256E УП0
    ADD A0                    ; 2570 +А
    ANDI $10                  ; 2571 ∧
    BW1 .test_bit_five        ; 2573 УП1
    CALL advance_and_fetch    ; 2575 ПВ

.test_bit_five:
    ADD A0                    ; 2577 +А
    ANDI $20                  ; 2578 ∧
    BW1 .dispatch_to_workspace ; 257A УП1
    ADD [$37]                 ; 257C +Я
    SUBK 1                    ; 257E −К
    BW2 repeat_dispatch_page_23 ; 257F УП2
    DISPATCH $2A              ; 2581 ПК
    .byte lo(load_cell_38_into_b6) ; 2583 dispatch offset

.dispatch_to_workspace:
    DISPATCH $24              ; 2584 ПК
    .byte lo(dispatch_low_five_bits) ; 2586 dispatch offset

.begin_advance_and_fetch:
    CALL advance_and_fetch    ; 2587 ПВ
    ADDI $69                  ; 2589 +С
    CALL push_pair            ; 258B ПВ
    ADD [$4A]                 ; 258D +Я
    ST [pointer_1_high]       ; 258F ↑Я
    ADD [current_byte]        ; 2591 +Я
    ST [pointer_1_low]        ; 2593 ↑Я
    JMP resume_dispatch_page_24 ; 2595 БП

.st_cell_5b:
    ST [$5B]                  ; 2597 ↑Я

; Traced
; observed · Pass selector $2F to the pointer equality test
compare_pointer_two_and_fifteen:
    ADDI $2F                  ; 2599 +С
    CALL compare_pointer_equality ; 259B ПВ
    BW1 .call                 ; 259D УП1
    CALL load_bf_from_pointer_two ; 259F ПВ
    JMP add_two_to_workspace_index ; 25A1 БП

.call:
    CALL poll_keyboard_across_banks ; 25A3 ПВ

; Traced | reads $60
compare_cell_60_with_1:
    ADD [$60]                 ; 25A5 +Я
    SUBK 1                    ; 25A7 −К
    BW1 .load_bf_from_pointer_two ; 25A8 УП1
    DISPATCH $26              ; 25AA ПК
    .byte lo(compare_pointer_equality_with_2e) ; 25AC dispatch offset

.load_bf_from_pointer_two:
    CALL load_bf_from_pointer_two ; 25AD ПВ ?

; Traced | reads 5 addresses | writes $54,$88,$89
; Dispatch $2642 index $00
test_digit_bias:
    ADD BF                    ; 25AF +В
    ADDI $30                  ; 25B0 +С
    BW2 .add_bf               ; 25B2 УП2
    ADDK 1                    ; 25B4 +К
    JMP .add_cell_53          ; 25B5 БП

.add_bf:
    ADD BF                    ; 25B7 +В
    BANK                      ; 25B8 УСП
    CALL read_token_length    ; 25B9 ПВ

.add_cell_53:
    ADD [$53]                 ; 25BB +Я
    ADDI $BF                  ; 25BD +С
    BW2 .add_pointer_2_high   ; 25BF УП2
    ADD [$53]                 ; 25C1 +Я
    SUBK 1                    ; 25C3 −К
    BW2 .load_cell_53_into_cell_54 ; 25C4 УП2

.add_pointer_2_high:
    ADD [pointer_2_high]      ; 25C6 +Я
    ST [$88]                  ; 25C8 ↑Я
    ADD [pointer_2_low]       ; 25CA +Я
    ST [$89]                  ; 25CC ↑Я

.load_cell_53_into_cell_54:
    ADD [$53]                 ; 25CE +Я
    ST [$54]                  ; 25D0 ↑Я
    ADD BF                    ; 25D2 +В
    CALL emit_character_across_banks ; 25D3 ПВ
    ADDI $85                  ; 25D5 +С
    CALL increment_pointer    ; 25D7 ПВ
    ADD [$31]                 ; 25D9 +Я
    SUBK 1                    ; 25DB −К
    BW1 dispatch_workspace_index ; 25DC УП1

; observed · Add two before dispatching to page $26
add_two_to_workspace_index:
    ADDK 1                    ; 25DE +К

; observed · Add one before dispatching to page $26
add_one_to_workspace_index:
    ADDK 1                    ; 25DF +К

; observed · Select a page $26 handler by the adjusted index
dispatch_workspace_index:
    DISPATCH $26              ; 25E0 ПК
    .byte $59, $9C            ; 25E2 unclassified
    .byte lo(check_workspace_space) ; 25E4 dispatch offset
    .byte $38, $C0, $02, $31, $80, $F7, $3B ; 25E5 unclassified

resume_dispatch_page_24:
    DISPATCH $24              ; 25EC ПК
    .byte lo(compare_cell_35_with_1) ; 25EE dispatch offset

; observed · Add A1:A2 into A3:A4 with carry
add_register_pairs:
    ADD A1                    ; 25EF +А
    ADD A3                    ; 25F0 +А
    ST A3                     ; 25F1 ↑А
    ADD A2                    ; 25F2 +А
    ADD A4                    ; 25F3 +А
    ST A4                     ; 25F4 ↑А
    BW2 .add_a3               ; 25F5 УП2
    RET                       ; 25F7 ВВ

.add_a3:
    ADD A3                    ; 25F8 +А ?
    ADDK.ST 1                 ; 25F9 +К↑ ?
    RET                       ; 25FA ВВ ?
    .byte $38, $25, $5E, $2F, $A3 ; 25FB unclassified

.org $2600

; Traced | reads $2F,$82 | writes $20
compare_pointer_equality_with_2e:
    ADDI $2E                  ; 2600 +С
    CALL compare_pointer_equality ; 2602 ПВ
    BW1 .addi_83              ; 2604 УП1
    ADD [pointer_15_high]     ; 2606 +Я ?
    ST A3                     ; 2608 ↑А ?
    ADD [pointer_15_low]      ; 2609 +Я ?
    ST A4                     ; 260B ↑А ?
    ADDI $EF                  ; 260C +С ?
    CALL copy_pointer         ; 260E ПВ ?

.addi_f2:
    ADDI $F2                  ; 2610 +С ?
    CALL compare_pointer_order ; 2612 ПВ ?
    BW1 .add_a3               ; 2614 УП1 ?
    ADDI $84                  ; 2616 +С ?
    CALL read_pointed_byte    ; 2618 ПВ ?
    ST B0                     ; 261A ↑В ?
    ADDI $85                  ; 261B +С ?
    CALL increment_pointer    ; 261D ПВ ?
    ADDI $84                  ; 261F +С ?
    CALL write_pointed_byte   ; 2621 ПВ ?
    ADDI $F2                  ; 2623 +С ?
    CALL subtract_low_digit   ; 2625 ПВ ?
    JMP .addi_f2              ; 2627 БП ?

.add_a3:
    ADD A3                    ; 2629 +А ?
    ST [pointer_15_high]      ; 262A ↑Я ?
    ADD A4                    ; 262C +А ?
    ST [pointer_15_low]       ; 262D ↑Я ?

.addi_83:
    ADDI $83                  ; 262F +С
    CALL increment_pointer    ; 2631 ПВ
    ADD [$82]                 ; 2633 +Я
    XORI $0E                  ; 2635 ДС
    BNW1 .st_b0               ; 2637 УП0
    CALL report_pointer_limit ; 2639 ПВ ?

.st_b0:
    ST B0                     ; 263B ↑В
    ADD BF                    ; 263C +В
    ST B0                     ; 263D ↑В
    ADDI $6A                  ; 263E +С
    CALL write_pointed_byte   ; 2640 ПВ
    DISPATCH $25              ; 2642 ПК
    .byte lo(test_digit_bias) ; 2644 dispatch offset
    .byte $38                 ; 2645 unclassified

; Traced | reads $19
invoke_fill_digit_group:
    BANK                      ; 2646 УСП
    CALL fill_digit_group     ; 2647 ПВ
    ADD A1                    ; 2649 +А
    PAGE                      ; 264A УСМ
    RET                       ; 264B ВВ

; Traced | reads 10 addresses | writes $20,$21,$35,$5D
; observed · Test $64 before comparing BF with the space code
check_workspace_space:
    ADD [$64]                 ; 264C +Я
    SUBK 1                    ; 264E −К
    BW1 .add_cell_5b          ; 264F УП1
    BANK                      ; 2651 УСП
    CALL compare_bf_with_20   ; 2652 ПВ
    BNW1 .add_cell_5b         ; 2654 УП0
    ADDK 1                    ; 2656 +К
    ST [$5D]                  ; 2657 ↑Я

.retry_increment_pair_6a:
    CALL increment_pair_6a    ; 2659 ПВ
    ADD [$60]                 ; 265B +Я
    SUBK 1                    ; 265D −К
    BNW1 .add_cell_31         ; 265E УП0
    ADDI $2E                  ; 2660 +С ?
    CALL compare_pointer_equality ; 2662 ПВ ?
    BNW1 .add_cell_31         ; 2664 УП0 ?
    ST [$60]                  ; 2666 ↑Я ?

.add_cell_31:
    ADD [$31]                 ; 2668 +Я
    SUBK 1                    ; 266A −К
    BW1 .dispatch_to_page_25  ; 266B УП1
    ADD [$37]                 ; 266D +Я
    SUBK 1                    ; 266F −К
    BW1 .dispatch_to_page_23  ; 2670 УП1
    ST B0                     ; 2672 ↑В
    ADD BF                    ; 2673 +В
    CALL append_byte_at_pointer_nine ; 2674 ПВ

.dispatch_to_page_23:
    DISPATCH $23              ; 2676 ПК
    .byte lo(dispatch_workspace_operation) ; 2678 dispatch offset

.add_cell_5b:
    ADD [$5B]                 ; 2679 +Я
    SUBK 1                    ; 267B −К
    BW1 .begin_advance_and_fetch ; 267C УП1
    ST B0                     ; 267E ↑В
    ADD BF                    ; 267F +В
    ST B0                     ; 2680 ↑В
    ADD [$4A]                 ; 2681 +Я
    SUB B0                    ; 2683 −В
    XORI $00                  ; 2684 ДС
    BNW1 .add_cell_35         ; 2686 УП0

.retry_increment_pair_68:
    CALL increment_pair_68    ; 2688 ПВ
    ST [$5D]                  ; 268A ↑Я
    ST [$35]                  ; 268C ↑Я
    JMP .retry_increment_pair_6a ; 268E БП

.begin_advance_and_fetch:
    CALL advance_and_fetch    ; 2690 ПВ
    ADD [current_byte]        ; 2692 +Я
    ST B0                     ; 2694 ↑В
    ST B1                     ; 2695 ↑В
    ADD BF                    ; 2696 +В
    SUB B0                    ; 2697 −В
    BW2 .resume_advance_and_fetch ; 2698 УП2
    CALL increment_pair_68    ; 269A ПВ

.add_cell_35:
    ADD [$35]                 ; 269C +Я
    SUBK 1                    ; 269E −К
    BW1 .addk_1               ; 269F УП1
    ADD [$37]                 ; 26A1 +Я
    SUBK 1                    ; 26A3 −К
    BW1 .addk_1               ; 26A4 УП1
    CALL invoke_add_pointer_1_low_into_ba ; 26A6 ПВ ?
    JMP .dispatch_to_page_23  ; 26A8 БП ?

.addk_1:
    ADDK 1                    ; 26AA +К

.dispatch_to_page_25:
    DISPATCH $25              ; 26AB ПК
    .byte $A3                 ; 26AD unclassified
    .byte lo(load_1_into_cell_36)  ; 26AE dispatch offset
    .byte $38, $26, $3B       ; 26AF unclassified

.resume_advance_and_fetch:
    CALL advance_and_fetch    ; 26B2 ПВ
    ADD [current_byte]        ; 26B4 +Я
    SUB BF                    ; 26B6 −В
    BW2 .retry_increment_pair_68 ; 26B7 УП2
    JMP .add_cell_35          ; 26B9 БП

; Traced | reads $78,$79
compare_pointer_9_high_with_00:
    ADD [pointer_9_high]      ; 26BB +Я
    XORI $00                  ; 26BD ДС
    BNW1 .call                ; 26BF УП0
    ADD [pointer_9_low]       ; 26C1 +Я
    XORI $A8                  ; 26C3 ДС
    BNW1 .call                ; 26C5 УП0
    RET                       ; 26C7 ВВ

.call:
    CALL retreat_pointer_two  ; 26C8 ПВ ?
    ADDI $79                  ; 26CA +С ?
    CALL decrement_pointer    ; 26CC ПВ ?
    ADDI $78                  ; 26CE +С ?
    CALL read_pointed_byte    ; 26D0 ПВ ?
    ST B0                     ; 26D2 ↑В ?
    ADDI $6A                  ; 26D3 +С ?
    CALL write_pointed_byte   ; 26D5 ПВ ?
    JMP compare_pointer_9_high_with_00 ; 26D7 БП ?

; Traced | reads $31,$6A | writes $31,$6A
compare_cell_31_with_01:
    ADD [$31]                 ; 26D9 +Я
    XORI $01                  ; 26DB ДС
    BW1 .st_cell_31           ; 26DD УП1
    CALL compare_cell_31_with_1 ; 26DF ПВ ?

.st_cell_31:
    ST [$31]                  ; 26E1 ↑Я
    ADDI $E9                  ; 26E3 +С
    CALL copy_pointer         ; 26E5 ПВ
    ADDI $E2                  ; 26E7 +С
    CALL copy_pointer         ; 26E9 ПВ
    ADD [pointer_2_high]      ; 26EB +Я
    ADDK.ST 4                 ; 26ED +К↑
    ADD [pointer_2_high]      ; 26EE +Я
    ADDI $F2                  ; 26F0 +С
    BW2 .addi_0e              ; 26F2 УП2
    JMP .dispatch_to_page_27  ; 26F4 БП

.addi_0e:
    ADDI $0E                  ; 26F6 +С ?
    ST [pointer_2_high]       ; 26F8 ↑Я ?
    ST [pointer_2_low]        ; 26FA ↑Я ?

.dispatch_to_page_27:
    DISPATCH $27              ; 26FC ПК
    .byte lo(copy_pointer_with_2e) ; 26FE dispatch offset
    .byte $38                 ; 26FF unclassified

.org $2700

; Traced | writes $80,$81
copy_pointer_with_2e:
    ADDI $2E                  ; 2700 +С
    CALL copy_pointer         ; 2702 ПВ
    CALL compare_pointer_9_high_with_00 ; 2704 ПВ
    ST [$80]                  ; 2706 ↑Я
    ST [$81]                  ; 2708 ↑Я
    CALL pointers_editor_store_cell_35 ; 270A ПВ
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
compare_cell_31_with_1:
    ADD [$31]                 ; 2756 +Я ?
    SUBK 1                    ; 2758 −К ?
    BW1 .addi_e9              ; 2759 УП1 ?
    ADD [$37]                 ; 275B +Я ?
    XORI $00                  ; 275D ДС ?
    BW1 .addi_21              ; 275F УП1 ?
    ADD [$8E]                 ; 2761 +Я ?
    ST [pointer_2_high]       ; 2763 ↑Я ?
    ADD [$8F]                 ; 2765 +Я ?
    ST [pointer_2_low]        ; 2767 ↑Я ?
    JMP .addi_21              ; 2769 БП ?

.addi_e9:
    ADDI $E9                  ; 276B +С ?
    CALL copy_pointer         ; 276D ПВ ?
    ADDI $0E                  ; 276F +С ?
    ST [pointer_2_high]       ; 2771 ↑Я ?
    ST [pointer_2_low]        ; 2773 ↑Я ?

.addi_21:
    ADDI $21                  ; 2775 +С ?
    CALL copy_pointer         ; 2777 ПВ ?
    CALL compare_pointer_9_high_with_00 ; 2779 ПВ ?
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
    BW2 .add_pointer_2_high   ; 2790 УП2 ?
    SUBK 1                    ; 2792 −К ?

.add_pointer_2_high:
    ADD [pointer_2_high]      ; 2793 +Я ?
    ST [$8C]                  ; 2795 ↑Я ?
    ST B0                     ; 2797 ↑В ?

.repeat:
    ADDI $21                  ; 2798 +С ?
    CALL compare_pointer_order ; 279A ПВ ?
    BW1 .load_bf_from_pointer_two ; 279C УП1 ?
    ADD [$39]                 ; 279E +Я ?
    SUBK 1                    ; 27A0 −К ?
    BNW1 .addk_1              ; 27A1 УП0 ?
    ADDI $9E                  ; 27A3 +С ?
    CALL copy_pointer         ; 27A5 ПВ ?
    RET                       ; 27A7 ВВ ?

.load_bf_from_pointer_two:
    CALL load_bf_from_pointer_two ; 27A8 ПВ ?
    ADD [$39]                 ; 27AA +Я ?
    SUBK 1                    ; 27AC −К ?
    BW1 .begin_increment_pair_6a ; 27AD УП1 ?
    ADD BF                    ; 27AF +В ?
    ST A0                     ; 27B0 ↑А ?
    ADD.H A0                  ; 27B1 +СА ?
    DISPATCH $27              ; 27B2 ПК ?
    .byte $F6, $F6, $C7, $C7, $C7, $C7, $C7, $C7 ; 27B4 unclassified
    .byte $FB, $C4, $D1, $D1, $E7, $C7, $C7, $C7 ; 27BC unclassified
    .byte $23, $2C, $CF       ; 27C4 unclassified

.begin_increment_pair_6a:
    CALL increment_pair_6a    ; 27C7 ПВ ?
    CALL write_bf_at_pointer_nine ; 27C9 ПВ ?
    ADDI $79                  ; 27CB +С ?
    CALL increment_pointer    ; 27CD ПВ ?
    JMP .repeat               ; 27CF БП ?
    .byte $8F, $21, $7F, $CF, $8F, $20, $22, $2C ; 27D1 unclassified
    .byte $C7, $00, $00, $2F, $98 ; 27D9 unclassified

.addk_1:
    ADDK 1                    ; 27DE +К ?
    ST [$39]                  ; 27DF ↑Я ?
    ADDI $E1                  ; 27E1 +С ?
    CALL copy_pointer         ; 27E3 ПВ ?
    JMP .repeat               ; 27E5 БП ?
    .byte $8F, $23, $50, $08, $30, $23, $20, $00 ; 27E7 unclassified
    .byte $38, $8F, $09, $7D, $CF, $2F, $C9, $23 ; 27EF unclassified
    .byte $72, $09, $64, $6C, $30, $28, $BA, $65 ; 27F7 unclassified
    .byte $38                 ; 27FF unclassified
