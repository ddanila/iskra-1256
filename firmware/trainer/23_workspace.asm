; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Workspace selectors and pair transfers
; ======================================

; Focus · DIMENSION · Convert packed decimal bounds into an unsigned binary size.
.org $2300
; DIMENSION · the hundreds digit minus one selects a column in both rows.
hundreds_low:
    .byte lo(100), lo(200), lo(300) ; 2300 hundreds
    .byte lo(400), lo(500), lo(600) ; 2303 hundreds
    .byte lo(700), lo(800), lo(900) ; 2306 hundreds
hundreds_high:
    .byte hi(100), hi(200), hi(300) ; 2309 hundreds
    .byte hi(400), hi(500), hi(600) ; 230C hundreds
    .byte hi(700), hi(800), hi(900) ; 230F hundreds

; DIMENSION X(n) · B2 = digit count − 1. The first digits are packed at $07:$06.
; Return an unsigned binary size at $7E:$7F. Four digits take the error path.
decode_dimension:
    ADD bound_exponent        ; 2312 +В
    SUBK 3                    ; 2313 −К
    BW2 reject_long_dimension ; 2314 УП2
    ST [dimension_high]       ; 2316 ↑Я
    ADD bound_exponent        ; 2318 +В
    DISPATCH $23              ; 2319 ПК
    .byte lo(decode_one_digit) ; 231B dispatch offset
    .byte lo(decode_two_digits) ; 231C dispatch offset
    .byte lo(decode_three_digits) ; 231D dispatch offset

; A single digit occupies the high half of the first packed byte.
decode_one_digit:
    ADD [dimension_digits]    ; 231E +Я
    ST leading_pair           ; 2320 ↑А
    ADD.H leading_pair        ; 2321 +СА
    ST [dimension_low]        ; 2322 ↑Я
    RET                       ; 2324 ВВ

; Copy the packed tens and units into A1. Fall through to the shared conversion.
decode_two_digits:
    ADD [dimension_digits]    ; 2325 +Я
    ST tens_units             ; 2327 ↑А

; ACC zero, A1 = 16 × tens + units. Six subtractions of the high digit
; leave 10 × tens + units. Return the binary byte in dimension_low.
bcd_pair_to_binary:
    ADD tens_units            ; 2328 +А
    SUB.H tens_units          ; 2329 −СА
    SUB.H tens_units          ; 232A −СА
    SUB.H tens_units          ; 232B −СА
    SUB.H tens_units          ; 232C −СА
    SUB.H tens_units          ; 232D −СА
    SUB.H tens_units          ; 232E −СА
    ST [dimension_low]        ; 232F ↑Я
    RET                       ; 2331 ВВ

; B2 = 2. Join the tens and units across the packed-byte boundary.
; Add the hundreds contribution as a 16-bit value. X(257) exercises carry.
; Dispatch $2319 index $02
decode_three_digits:
    ADD [dimension_digits]    ; 2332 +Я
    ST leading_pair           ; 2334 ↑А
    ADD.L leading_pair        ; 2335 +МА
    ST.H tens_units           ; 2336 ↑СА
    ADD [dimension_tail]      ; 2337 +Я
    ST trailing_pair          ; 2339 ↑А
    ADD.H trailing_pair       ; 233A +СА
    ST.L tens_units           ; 233B ↑МА
.bank 1
    CALL bcd_pair_to_binary   ; 233C ПВ
    ADD.H leading_pair        ; 233E +СА
    ADDI lo(hundreds_high) - 1 ; 233F +С
    TABLE                     ; 2341 ТАБ
    ST [dimension_high]       ; 2342 ↑Я
    ADD.H leading_pair        ; 2344 +СА
    SUBK 1                    ; 2345 −К
    TABLE                     ; 2346 ТАБ
    ADD [dimension_low]       ; 2347 +Я
    ST [dimension_low]        ; 2349 ↑Я
    BW2 .carry                ; 234B УП2
    RET                       ; 234D ВВ

.carry:
    ADD [dimension_high]      ; 234E +Я
    ADDK.ST 1                 ; 2350 +К↑
    RET                       ; 2351 ВВ

; Four-digit DIMENSION X(1000) reaches this path and prints !0013 ERROR.
reject_long_dimension:
    ADDI $0B                  ; 2352 +С
    CALL report_diagnostic_across_banks ; 2354 ПВ
    RET                       ; 2356 ВВ
    .byte $26, $3B            ; 2357 unclassified

; observed · Select the next workspace handler on page $25
dispatch_workspace_state:
    DISPATCH $25              ; 2359 ПК
    .byte lo(decode_grammar_descriptor) ; 235B dispatch offset

set_pair_to_a8_with_82:
    ADDI $82                  ; 235C +С
    CALL set_pair_to_a8       ; 235E ПВ
    ADDI $78                  ; 2360 +С
    CALL set_pair_to_a8       ; 2362 ПВ
    ADDK 1                    ; 2364 +К
    ST [interpreter_state]    ; 2365 ↑Я
    ST [key_state]            ; 2367 ↑Я
    CALL initialize_workspace_pointers ; 2369 ПВ
    DISPATCH $0F              ; 236B ПК
    .byte lo(compare_state_and_copy_pointer) ; 236D dispatch offset

; Observed from $383E. See a-control-8.
append_stack_pair:
    CALL begin_advance_stack_pointer ; 236E ПВ
    ADDI $6E                  ; 2370 +С
    CALL append_pair          ; 2372 ПВ
    ADDK 1                    ; 2374 +К
    ST [evaluation_flag]      ; 2375 ↑Я
    DISPATCH $37              ; 2377 ПК
    .byte lo(reposition_operand_pointer) ; 2379 dispatch offset from $2377
    .byte $38                 ; 237A unclassified

; Observed from $10BF. See cold-editor-1.
select_workspace_mode:
    CALL reset_editor_across_banks ; 237B ПВ
    JMP dispatch_workspace_operation ; 237D БП

; observed · Advance pointer one before dispatching to page $25
; Contract · Advance pointer one and test pointer_flag before selecting the next workspace handler.
advance_workspace_cursor:
    CALL advance_pointer_one  ; 237F ПВ

; observed · Read the inline page $25 dispatch table
dispatch_workspace_operation:
    ADD [pointer_flag]        ; 2381 +Я
    SUBK 1                    ; 2383 −К
    BNW1 fetch_workspace_byte ; 2384 УП0
    CALL poll_keyboard_across_banks ; 2386 ПВ

; observed · Read via the translator table and save the result at $4A
fetch_workspace_byte:
    BANK                      ; 2388 УСП
    CALL fetch_translation_table ; 2389 ПВ
    ST A0                     ; 238B ↑А
    ADD A0                    ; 238C +А
    ST [workspace_offset]     ; 238D ↑Я
    ADD [workspace_flag]      ; 238F +Я
    SUBK 1                    ; 2391 −К
    BNW1 dispatch_workspace_state ; 2392 УП0
    ADD A0                    ; 2394 +А
    ANDI $E0                  ; 2395 ∧
    BW1 skip_workspace_byte   ; 2397 УП1
    ADD A0                    ; 2399 +А
    ANDI $C0                  ; 239A ∧
    XORI $80                  ; 239C ДС
    BNW1 advance_workspace_cursor ; 239E УП0
    ADD A0                    ; 23A0 +А
    ANDI $10                  ; 23A1 ∧
    BNW1 skip_workspace_byte  ; 23A3 УП0
    ADD A0                    ; 23A5 +А
    ANDI $20                  ; 23A6 ∧
    BNW1 advance_workspace_cursor ; 23A8 УП0
    ADD.L A0                  ; 23AA +МА
    DISPATCH $23              ; 23AB ПК
    .byte lo(skip_workspace_byte) ; 23AD dispatch offset
    .byte lo(test_workspace_mode) ; 23AE dispatch offset
    .byte lo(select_workspace_pointer) ; 23AF dispatch offset
    .byte lo(bias_workspace_selector) ; 23B0 dispatch offset
    .byte lo(bias_workspace_selector) ; 23B1 dispatch offset
    .byte lo(bias_workspace_selector) ; 23B2 dispatch offset
    .byte lo(bias_workspace_selector) ; 23B3 dispatch offset
    .byte lo(advance_workspace_cursor) ; 23B4 possible offset for $23AB
    .byte lo(bias_workspace_selector) ; 23B5 dispatch offset
    .byte lo(advance_workspace_cursor) ; 23B6 dispatch offset from $23AB
    .byte lo(advance_workspace_selector) ; 23B7 dispatch offset
    .byte lo(advance_workspace_cursor) ; 23B8 dispatch offset
    .byte lo(advance_workspace_cursor) ; 23B9 dispatch offset
    .byte lo(advance_workspace_cursor) ; 23BA dispatch offset
    .byte lo(advance_workspace_cursor) ; 23BB possible offset for $23AB
    .byte lo(advance_workspace_cursor) ; 23BC dispatch offset

; observed · Advance pointer one twice via the shared dispatch
skip_workspace_byte:
    CALL advance_pointer_one  ; 23BD ПВ
    JMP advance_workspace_cursor ; 23BF БП

; Dispatch $23AB index $01
test_workspace_mode:
    ADD [workspace_mode]      ; 23C1 +Я
    SUBK 1                    ; 23C3 −К
    BNW1 select_workspace_switch ; 23C4 УП0
    ST [workspace_flag]       ; 23C6 ↑Я
    JMP advance_workspace_cursor ; 23C8 БП

; Dispatch $23AB index $02
select_workspace_pointer:
    ADD [workspace_mode]      ; 23CA +Я
    SUBK 1                    ; 23CC −К
    BNW1 .pop_workspace_pointer ; 23CD УП0
    ADD [saved_stack_high]    ; 23CF +Я
    ST B0                     ; 23D1 ↑В
    ADD [pointer_0_high]      ; 23D2 +Я
    SUB B0                    ; 23D4 −В
    SUBK 1                    ; 23D5 −К
    BW2 .pop_workspace_pointer ; 23D6 УП2
    ADD [saved_stack_low]     ; 23D8 +Я
    ST B0                     ; 23DA ↑В
    ADD [pointer_0_low]       ; 23DB +Я
    SUB B0                    ; 23DD −В
    SUBK 1                    ; 23DE −К
    BW2 .pop_workspace_pointer ; 23DF УП2
    ADD [workspace_depth]     ; 23E1 +Я
    SUBK 1                    ; 23E3 −К
    BNW1 .pop_for_comparison  ; 23E4 УП0
    ST [workspace_mode]       ; 23E6 ↑Я

.pop_workspace_pointer:
    ADDI $68                  ; 23E8 +С
    CALL pop_pair             ; 23EA ПВ
    JMP advance_workspace_cursor ; 23EC БП

.pop_for_comparison:
    ADDI $68                  ; 23EE +С
    CALL pop_pair             ; 23F0 ПВ
    DISPATCH $26              ; 23F2 ПК
    .byte lo(report_workspace) ; 23F4 dispatch offset from $23F2

bias_workspace_selector:
    ADD A0                    ; 23F5 +А
    ADDI $7D                  ; 23F6 +С
    ST A0                     ; 23F8 ↑А
    ADDK 1                    ; 23F9 +К

; Dispatch $23AB index $0A
advance_workspace_selector:
    ADDK 1                    ; 23FA +К

select_workspace_switch:
; The missing-index example reaches this dispatch with ACC zero
; from $23C4. The adjacent two inputs each increment the selector.
    DISPATCH $24              ; 23FB ПК
    .byte lo(restore_workspace_pair) ; 23FD dispatch offset · missing-index
    .byte lo(set_workspace_switch) ; 23FE dispatch offset
    .byte lo(select_workspace_action) ; 23FF dispatch offset

; Focus · Workspace selection · Follow the current byte through the mode tests.
.org $2400

select_workspace_action:
    ADD A0                    ; 2400 +А
    DISPATCH $24              ; 2401 ПК
    .byte lo(scan_to_workspace_marker) ; 2403 dispatch offset
    .byte lo(advance_stack_twice) ; 2404 dispatch offset
    .byte lo(scan_to_action_marker) ; 2405 dispatch offset
    .byte lo(reset_workspace_flags) ; 2406 dispatch offset
    .byte lo(dispatch_workspace_action) ; 2407 possible offset for $2401
    .byte lo(enter_workspace_mode) ; 2408 dispatch offset

; Dispatch $2401 index $00
; observed · Advance the workspace reader until current_byte is $84.
scan_to_workspace_marker:
    CALL classify_workspace_byte ; 2409 ПВ
    ADD [current_byte]        ; 240B +Я
    XORI $84                  ; 240D ДС
    BNW1 scan_to_workspace_marker ; 240F УП0

; observed · Transfer to page $23 through the inline table
; Contract · ACC selects a workspace dispatch offset. The destination page is $23.
dispatch_workspace_action:
    DISPATCH $23              ; 2411 ПК
    .byte lo(advance_workspace_cursor) ; 2413 dispatch offset

; Dispatch $2401 index $01
advance_stack_twice:
    CALL advance_stack_pointer ; 2414 ПВ
    CALL advance_stack_pointer ; 2416 ПВ

reset_workspace_flags:
    ST [workspace_mode]       ; 2418 ↑Я
    ST [workspace_flag]       ; 241A ↑Я
    JMP dispatch_workspace_action ; 241C БП

; Dispatch $2401 index $02
; observed · Skip input through $86 before dispatching the next workspace action.
scan_to_action_marker:
    CALL classify_workspace_byte ; 241E ПВ
    ADD [current_byte]        ; 2420 +Я
    XORI $86                  ; 2422 ДС
    BNW1 scan_to_action_marker ; 2424 УП0
    JMP dispatch_workspace_action ; 2426 БП

enter_workspace_mode:
    ADDK 1                    ; 2428 +К
    ST [workspace_mode]       ; 2429 ↑Я
    JMP pop_pair_with_8c      ; 242B БП

; observed · Mask A0 to a five-bit index for page $24
dispatch_low_five_bits:
    ADD A0                    ; 242D +А
    ANDI $1F                  ; 242E ∧
    DISPATCH $24              ; 2430 ПК
    .byte lo(enable_workspace_option) ; 2432 dispatch offset
    .byte lo(restore_workspace_pair) ; 2433 dispatch offset
    .byte lo(restore_workspace_pair) ; 2434 dispatch offset
    .byte lo(rewind_and_push_pointer_one) ; 2435 dispatch offset
    .byte lo(restore_workspace_pair) ; 2436 dispatch offset
    .byte lo(advance_translation_cursor) ; 2437 dispatch offset
    .byte lo(reset_workspace_flags) ; 2438 dispatch offset
    .byte lo(test_workspace_depth) ; 2439 dispatch offset
    .byte lo(pop_pair_with_8c) ; 243A dispatch offset
    .byte lo(copy_pointer_with_9b) ; 243B dispatch offset
    .byte lo(set_workspace_switch) ; 243C dispatch offset
    .byte lo(push_workspace_aux) ; 243D dispatch offset
    .byte lo(save_stack_pointer_byte) ; 243E dispatch offset
    .byte lo(test_workspace_byte) ; 243F dispatch offset
    .byte lo(save_workspace_selector) ; 2440 dispatch offset
    .byte lo(advance_workspace_index) ; 2441 dispatch offset
    .byte lo(route_biased_table_byte) ; 2442 dispatch offset
    .byte lo(route_current_byte) ; 2443 dispatch offset
    .byte lo(select_byte_handler) ; 2444 dispatch offset

enable_workspace_option:
    ADDK 1                    ; 2445 +К
    ST [workspace_option]     ; 2446 ↑Я
    DISPATCH $25              ; 2448 ПК
    .byte lo(compare_pointer_two_and_fifteen) ; 244A dispatch offset

; observed · Pop the pair beginning at $68
restore_workspace_pair:
    ADDI $68                  ; 244B +С
    CALL pop_pair             ; 244D ПВ

; observed · Store ACC at $35 then rejoin the workspace loop
update_workspace_state:
    ST [workspace_mode]       ; 244F ↑Я
    JMP dispatch_workspace_action ; 2451 БП

; Dispatch $2430 index $05
advance_translation_cursor:
    CALL advance_pointer_one  ; 2453 ПВ
    JMP test_workspace_mode_one ; 2455 БП

rewind_and_push_pointer_one:
    ADDI $69                  ; 2457 +С
    CALL decrement_pointer    ; 2459 ПВ
    ADDI $69                  ; 245B +С
    CALL push_pair            ; 245D ПВ
    CALL advance_pointer_one  ; 245F ПВ
    CALL advance_pointer_one  ; 2461 ПВ

test_workspace_mode_one:
    ADD [workspace_mode]      ; 2463 +Я
    SUBK 1                    ; 2465 −К
    BW1 .route_operation      ; 2466 УП1
    ADD [pointer_0_high]      ; 2468 +Я
    ST [saved_stack_high]     ; 246A ↑Я
    ADD [pointer_0_low]       ; 246C +Я
    ST [saved_stack_low]      ; 246E ↑Я
    ADDK 1                    ; 2470 +К
    ST [workspace_mode]       ; 2471 ↑Я

.route_operation:
    DISPATCH $23              ; 2473 ПК
    .byte lo(dispatch_workspace_operation) ; 2475 dispatch offset

test_workspace_depth:
    ADD [workspace_depth]     ; 2476 +Я
    SUBK 1                    ; 2478 −К
    BW2 .use_workspace_depth  ; 2479 УП2
    ADD [pointer_2_high]      ; 247B +Я
    ST [saved_pointer_two_high] ; 247D ↑Я
    ADD [pointer_2_low]       ; 247F +Я
    ST [saved_pointer_two_low] ; 2481 ↑Я

.use_workspace_depth:
    ADD [workspace_depth]     ; 2483 +Я
    ADDK.ST 1                 ; 2485 +К↑
    ADDI $6B                  ; 2486 +С
    CALL push_pair            ; 2488 ПВ
    ADDI $8D                  ; 248A +С
    CALL push_pair            ; 248C ПВ
    JMP dispatch_workspace_action ; 248E БП

pop_pair_with_8c:
    ADDI $8C                  ; 2490 +С
    CALL pop_pair             ; 2492 ПВ
    ADDI $6A                  ; 2494 +С
    CALL pop_pair             ; 2496 ПВ
    ADD [workspace_depth]     ; 2498 +Я
    SUBK.ST 1                 ; 249A −К↑
    JMP dispatch_workspace_action ; 249B БП

copy_pointer_with_9b:
    ADDI (9 << 4) | 11        ; 249D +С
    CALL copy_pointer         ; 249F ПВ
    ADDI (2 << 4) | 10        ; 24A1 +С
    CALL copy_pointer         ; 24A3 ПВ
    ADDK 1                    ; 24A5 +К
    ST [workspace_switch]     ; 24A6 ↑Я
    JMP dispatch_workspace_action ; 24A8 БП

set_workspace_switch:
    ST [workspace_switch]     ; 24AA ↑Я
    JMP dispatch_workspace_action ; 24AC БП

; Dispatch $2430 index $0E
save_workspace_selector:
    ST [workspace_index]      ; 24AE ↑Я
    JMP dispatch_workspace_action ; 24B0 БП

test_workspace_byte:
    ADD [workspace_byte]      ; 24B2 +Я
    XORI $00                  ; 24B4 ДС
    BW1 resume_fetch_pair_66  ; 24B6 УП1
    CALL advance_stack_pointer ; 24B8 ПВ
    CALL pop_stack_byte       ; 24BA ПВ
    ST B0                     ; 24BC ↑В
    ADD [workspace_aux]       ; 24BD +Я
    SUB B0                    ; 24BF −В
    XORI $00                  ; 24C0 ДС
    BW1 dispatch_workspace_action ; 24C2 УП1

route_workspace_mode_check:
    DISPATCH $26              ; 24C4 ПК
    .byte lo(check_workspace_space.check_workspace_mode) ; 24C6 dispatch offset from $24C4

resume_fetch_pair_66:
    CALL pop_stack_byte       ; 24C7 ПВ
    ST [workspace_byte]       ; 24C9 ↑Я
    CALL advance_stack_pointer ; 24CB ПВ
    ADD [workspace_byte]      ; 24CD +Я
    XORI $00                  ; 24CF ДС
    BW1 dispatch_workspace_action ; 24D1 УП1
    ADD [workspace_aux]       ; 24D3 +Я
    SUBK 1                    ; 24D5 −К
    BW2 dispatch_workspace_action ; 24D6 УП2
    JMP route_workspace_mode_check ; 24D8 БП

save_stack_pointer_byte:
    CALL pop_stack_byte       ; 24DA ПВ
    ST [workspace_byte]       ; 24DC ↑Я
    CALL pop_stack_byte       ; 24DE ПВ
    ST [workspace_aux]        ; 24E0 ↑Я
    JMP dispatch_workspace_action ; 24E2 БП

push_workspace_aux:
    ADD [workspace_aux]       ; 24E4 +Я
    CALL push_byte            ; 24E6 ПВ
    ADD [workspace_byte]      ; 24E8 +Я
    CALL push_byte            ; 24EA ПВ
    ST [workspace_byte]       ; 24EC ↑Я
    JMP update_workspace_state ; 24EE БП

advance_workspace_index:
    ADD [workspace_index]     ; 24F0 +Я
    ADDK.ST 1                 ; 24F2 +К↑
    BW1 route_workspace_mode_check ; 24F3 УП1
    JMP dispatch_workspace_action ; 24F5 БП

; Dispatch $2430 index $10
route_biased_table_byte:
    ADDK 1                    ; 24F7 +К

; Dispatch $2430 index $11
route_current_byte:
    ADDK 1                    ; 24F8 +К

select_byte_handler:
    DISPATCH $25              ; 24F9 ПК
    .byte lo(index_low_digit_from_byte) ; 24FB dispatch offset
    .byte lo(store_tag_by_low_nibble) ; 24FC dispatch offset
    .byte lo(dispatch_current_byte_value) ; 24FD dispatch offset
    .byte $38, $38            ; 24FE unclassified

; Focus · Workspace flags · Extract the low digit before selecting the flag path.
.org $2500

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
    BNW1 resume_workspace_scan ; 250A УП0

enable_workspace_flag:
    ADDK 1                    ; 250C +К
    ST [workspace_flag]       ; 250D ↑Я

resume_workspace_scan:
    DISPATCH $23              ; 250F ПК
    .byte lo(advance_workspace_cursor) ; 2511 dispatch offset

; observed · Store the high nibble of current_byte in the slot indexed by its low nibble plus $38.
store_tag_by_low_nibble:
    ADD [current_byte]        ; 2512 +Я
    ST A1                     ; 2514 ↑А
    ADD.L A1                  ; 2515 +МА
    ADDI $38                  ; 2516 +С
    ST A0                     ; 2518 ↑А
    ADD A1                    ; 2519 +А
    ANDI high_nibble_mask     ; 251A ∧
    ST [A0]                   ; 251C ↑(А)
    JMP resume_workspace_scan ; 251D БП

; Dispatch $24F9 index $02
dispatch_current_byte_value:
    ADD [current_byte]        ; 251F +Я
    DISPATCH $25              ; 2521 ПК
    .byte $26                  ; 2523 unclassified
    .byte lo(decrement_format_index) ; 2524 dispatch offset via $2521
    .byte lo(form_biased_byte_index) ; 2525 dispatch offset
    .byte $31, $0C, $A5, $28, $2E, $2E, $2F, $29 ; 2526 unclassified
    .byte $31, $0C, $00, $CA, $25, $41, $31, $0D ; 252E unclassified
    .byte $4B, $31, $12, $BB, $2F, $29 ; 2536 unclassified

; Audit · format-hollerith
decrement_format_index:
    ADD [workspace_index]      ; 253C +Я
    SUBK.ST 1                  ; 253E −К↑
    ADD [workspace_index]      ; 253F +Я
    SUBK 1                     ; 2541 −К
    BW2 resume_workspace_scan  ; 2542 УП2
    ADDK 1                     ; 2544 +К
    ST [workspace_mode]        ; 2545 ↑Я
    JMP enable_workspace_flag  ; 2547 БП

; Dispatch $2521 index $02
form_biased_byte_index:
    ADD BF                    ; 2549 +В
    ADDI $D0                  ; 254A +С
    ST B0                     ; 254C ↑В
    ADD [workspace_index]     ; 254D +Я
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
    ST [workspace_index]      ; 255E ↑Я
    BW2 add_one_to_workspace_index ; 2560 УП2
    JMP resume_workspace_scan ; 2562 БП

; Translation descriptors · $2389 reads through $68:$69 and $238B saves the byte.
; $00–1F saves the return position and replaces the grammar cursor.
; $80–BF uses two independent controls. Other classes enter the workspace option path.
decode_grammar_descriptor:
.scope
.reg descriptor, A0
.equ class_bits, $E0
.equ family_bits, $C0
.equ action_family, $80
.equ fetch_argument, $10
.equ check_depth, $20
    ADD descriptor            ; 2564 +А
    ANDI class_bits           ; 2565 ∧
    BW1 .push_next_position   ; 2567 УП1
    ADD descriptor            ; 2569 +А
    ANDI family_bits          ; 256A ∧
    XORI action_family        ; 256C ДС
    BNW1 .set_workspace_option ; 256E УП0
    ADD descriptor            ; 2570 +А
    ANDI fetch_argument       ; 2571 ∧
    BW1 .check_depth_flag     ; 2573 УП1
    CALL translate_next_byte  ; 2575 ПВ
.check_depth_flag:
    ADD descriptor            ; 2577 +А
    ANDI check_depth          ; 2578 ∧
    BW1 .dispatch_to_workspace ; 257A УП1
.endscope
    ADD [workspace_depth]     ; 257C +Я
    SUBK 1                    ; 257E −К
    BW2 resume_workspace_scan ; 257F УП2
    DISPATCH $2A              ; 2581 ПК
    .byte lo(read_expression_mode_into_b6) ; 2583 dispatch offset

.dispatch_to_workspace:
    DISPATCH $24              ; 2584 ПК
    .byte lo(dispatch_low_five_bits) ; 2586 dispatch offset

.push_next_position:
    CALL translate_next_byte  ; 2587 ПВ
    ADDI $69                  ; 2589 +С
    CALL push_pair            ; 258B ПВ
    ADD [workspace_offset]    ; 258D +Я
    ST [pointer_1_high]       ; 258F ↑Я
    ADD [current_byte]        ; 2591 +Я
    ST [pointer_1_low]        ; 2593 ↑Я
    JMP route_workspace_mode  ; 2595 БП

.set_workspace_option:
    ST [workspace_option]     ; 2597 ↑Я

; observed · Pass selector $2F to the pointer equality test
compare_pointer_two_and_fifteen:
    ADDI $2F                  ; 2599 +С
    CALL compare_pointer_equality ; 259B ПВ
    BW1 .poll                 ; 259D УП1
    CALL fetch_source_character ; 259F ПВ
    JMP add_two_to_workspace_index ; 25A1 БП

.poll:
    CALL poll_keyboard_across_banks ; 25A3 ПВ

test_console_mode_one:
    ADD [console_mode]        ; 25A5 +Я
    SUBK 1                    ; 25A7 −К
    BW1 .load_bf_from_pointer_two ; 25A8 УП1
    DISPATCH $26              ; 25AA ПК
    .byte lo(check_pointer_limit) ; 25AC dispatch offset

.load_bf_from_pointer_two:
    CALL fetch_source_character ; 25AD ПВ ?

; Dispatch $2642 index $00
test_digit_bias:
    ADD BF                    ; 25AF +В
    ADDI $30                  ; 25B0 +С
    BW2 .read_spelling_length ; 25B2 УП2
    ADDK 1                    ; 25B4 +К
    JMP .check_line_width     ; 25B5 БП

.read_spelling_length:
    ADD BF                    ; 25B7 +В
    BANK                      ; 25B8 УСП
    CALL read_token_length    ; 25B9 ПВ

.check_line_width:
    ADD [output_column]       ; 25BB +Я
    ADDI $BF                  ; 25BD +С
    BW2 .save_output_position ; 25BF УП2
    ADD [output_column]       ; 25C1 +Я
    SUBK 1                    ; 25C3 −К
    BW2 .save_column          ; 25C4 УП2

.save_output_position:
    ADD [pointer_2_high]      ; 25C6 +Я
    ST [pointer_17_high]      ; 25C8 ↑Я
    ADD [pointer_2_low]       ; 25CA +Я
    ST [pointer_17_low]       ; 25CC ↑Я

.save_column:
    ADD [output_column]       ; 25CE +Я
    ST [saved_column]         ; 25D0 ↑Я
    ADD BF                    ; 25D2 +В
    CALL emit_encoded_byte    ; 25D3 ПВ
    ADDI $85                  ; 25D5 +С
    CALL increment_pointer    ; 25D7 ПВ
    ADD [interpreter_state]   ; 25D9 +Я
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
    .byte lo(check_workspace_space.retry_increment_pair_6a) ; 25E2 dispatch offset from $25E0
    .byte $9C                 ; 25E3 dispatch offset via $25E0
    .byte lo(check_workspace_space) ; 25E4 dispatch offset
    .byte $38, $C0, $02, $31, $80, $F7, $3B ; 25E5 unclassified

route_workspace_mode:
    DISPATCH $24              ; 25EC ПК
    .byte lo(test_workspace_mode_one) ; 25EE dispatch offset

; observed · Add A1:A2 into A3:A4 with carry
; Contract · Add A1:A2 to A3:A4, including low-byte carry. The sum replaces A3:A4.
add_pointer_pairs:
.scope
.reg addend_high, A1
.reg addend_low, A2
.reg sum_high, A3
.reg sum_low, A4
    ADD addend_high           ; 25EF +А
    ADD sum_high              ; 25F0 +А
    ST sum_high               ; 25F1 ↑А
    ADD addend_low            ; 25F2 +А
    ADD sum_low               ; 25F3 +А
    ST sum_low                ; 25F4 ↑А
    BW2 .carry_high_byte      ; 25F5 УП2
    RET                       ; 25F7 ВВ

.carry_high_byte:
    ADD sum_high              ; 25F8 +А
    ADDK.ST 1                 ; 25F9 +К↑
    RET                       ; 25FA ВВ
    .byte $38                 ; 25FB unclassified
.endscope

; Observed from $0F88. See cold-editor-3.
save_pointer_flag:
    ST [pointer_flag]         ; 25FC ↑Я
    JMP compare_pointer_two_and_fifteen.poll ; 25FE БП

; Focus · Pointer equality · Compare the selected pair before filling digits.
.org $2600

check_pointer_limit:
    ADDI $2E                  ; 2600 +С
    CALL compare_pointer_equality ; 2602 ПВ
    BW1 .advance_pointer      ; 2604 УП1
    ADD [pointer_15_high]     ; 2606 +Я
    ST A3                     ; 2608 ↑А
    ADD [pointer_15_low]      ; 2609 +Я
    ST A4                     ; 260B ↑А
    ADDI (14 << 4) | 15       ; 260C +С
    CALL copy_pointer         ; 260E ПВ

.compare_workspace_end:
    ADDI $F2                  ; 2610 +С
    CALL compare_pointer_order ; 2612 ПВ
    BW1 .save_pointer_pair    ; 2614 УП1
    ADDI $84                  ; 2616 +С
    CALL read_pointed_byte    ; 2618 ПВ
    ST B0                     ; 261A ↑В
    ADDI $85                  ; 261B +С
    CALL increment_pointer    ; 261D ПВ
    ADDI $84                  ; 261F +С
    CALL write_pointed_byte   ; 2621 ПВ
    ADDI $F2                  ; 2623 +С
    CALL retreat_pointer_by_digit ; 2625 ПВ
    JMP .compare_workspace_end ; 2627 БП

.save_pointer_pair:
    ADD A3                    ; 2629 +А
    ST [pointer_15_high]      ; 262A ↑Я
    ADD A4                    ; 262C +А
    ST [pointer_15_low]       ; 262D ↑Я

.advance_pointer:
    ADDI $83                  ; 262F +С
    CALL increment_pointer    ; 2631 ПВ
    ADD [pointer_14_high]     ; 2633 +Я
    XORI $0E                  ; 2635 ДС
    BNW1 .write_workspace_byte ; 2637 УП0
    CALL report_pointer_limit ; 2639 ПВ ?

.write_workspace_byte:
    ST B0                     ; 263B ↑В
    ADD BF                    ; 263C +В
    ST B0                     ; 263D ↑В
    ADDI $6A                  ; 263E +С
    CALL write_pointed_byte   ; 2640 ПВ
    DISPATCH $25              ; 2642 ПК
    .byte lo(test_digit_bias) ; 2644 dispatch offset
    .byte $38                 ; 2645 unclassified

fill_and_restore_page:
    BANK                      ; 2646 УСП
    CALL fill_digit_group     ; 2647 ПВ
    ADD A1                    ; 2649 +А
    PAGE                      ; 264A УСМ
    RET                       ; 264B ВВ

; observed · Test $64 before comparing BF with the space code
check_workspace_space:
    ADD [workspace_switch]    ; 264C +Я
    SUBK 1                    ; 264E −К
    BW1 .use_workspace_option ; 264F УП1
    BANK                      ; 2651 УСП
    CALL check_space_or_exclamation ; 2652 ПВ
    BNW1 .use_workspace_option ; 2654 УП0
    ADDK 1                    ; 2656 +К
    ST [workspace_ready]      ; 2657 ↑Я

.retry_increment_pair_6a:
    CALL advance_pointer_two  ; 2659 ПВ
    ADD [console_mode]        ; 265B +Я
    SUBK 1                    ; 265D −К
    BNW1 .check_interpreter_mode ; 265E УП0
    ADDI $2E                  ; 2660 +С ?
    CALL compare_pointer_equality ; 2662 ПВ ?
    BNW1 .check_interpreter_mode ; 2664 УП0 ?
    ST [console_mode]         ; 2666 ↑Я ?

.check_interpreter_mode:
    ADD [interpreter_state]   ; 2668 +Я
    SUBK 1                    ; 266A −К
    BW1 report_workspace.route_space_check ; 266B УП1
    ADD [workspace_depth]     ; 266D +Я
    SUBK 1                    ; 266F −К
    BW1 .route_operation      ; 2670 УП1
    ST B0                     ; 2672 ↑В
    ADD BF                    ; 2673 +В
    CALL append_translation_byte ; 2674 ПВ

.route_operation:
    DISPATCH $23              ; 2676 ПК
    .byte lo(dispatch_workspace_operation) ; 2678 dispatch offset

.use_workspace_option:
    ADD [workspace_option]    ; 2679 +Я
    SUBK 1                    ; 267B −К
    BW1 .read_next_byte       ; 267C УП1
    ST B0                     ; 267E ↑В
    ADD BF                    ; 267F +В
    ST B0                     ; 2680 ↑В
    ADD [workspace_offset]    ; 2681 +Я
    SUB B0                    ; 2683 −В
    XORI $00                  ; 2684 ДС
    BNW1 .check_workspace_mode ; 2686 УП0

.retry_increment_pair_68:
    CALL advance_pointer_one  ; 2688 ПВ
    ST [workspace_ready]      ; 268A ↑Я
    ST [workspace_mode]       ; 268C ↑Я
    JMP .retry_increment_pair_6a ; 268E БП

.read_next_byte:
    CALL translate_next_byte  ; 2690 ПВ
    ADD [current_byte]        ; 2692 +Я
    ST B0                     ; 2694 ↑В
    ST B1                     ; 2695 ↑В
    ADD BF                    ; 2696 +В
    SUB B0                    ; 2697 −В
    BW2 report_workspace.fetch_workspace_byte ; 2698 УП2
    CALL advance_pointer_one  ; 269A ПВ

.check_workspace_mode:
    ADD [workspace_mode]      ; 269C +Я
    SUBK 1                    ; 269E −К
    BW1 report_workspace.dispatch_space_result ; 269F УП1
    ADD [workspace_depth]     ; 26A1 +Я
    SUBK 1                    ; 26A3 −К
    BW1 report_workspace.dispatch_space_result ; 26A4 УП1

; Observed from $23F2. See cold-recall.
report_workspace:
    CALL report_pointer_across_banks ; 26A6 ПВ
    JMP check_workspace_space.route_operation ; 26A8 БП

.dispatch_space_result:
    ADDK 1                    ; 26AA +К

.route_space_check:
    DISPATCH $25              ; 26AB ПК
    .byte lo(compare_pointer_two_and_fifteen.poll) ; 26AD dispatch offset from $26AB
    .byte lo(enable_workspace_flag) ; 26AE dispatch offset
    .byte $38, $26, $3B       ; 26AF unclassified

.fetch_workspace_byte:
    CALL translate_next_byte  ; 26B2 ПВ
    ADD [current_byte]        ; 26B4 +Я
    SUB BF                    ; 26B6 −В
    BW2 check_workspace_space.retry_increment_pair_68 ; 26B7 УП2
    JMP check_workspace_space.check_workspace_mode ; 26B9 БП

compare_pointer_9_high_with_00:
    ADD [pointer_9_high]      ; 26BB +Я
    XORI $00                  ; 26BD ДС
    BNW1 .retreat             ; 26BF УП0
    ADD [pointer_9_low]       ; 26C1 +Я
    XORI $A8                  ; 26C3 ДС
    BNW1 .retreat             ; 26C5 УП0
    RET                       ; 26C7 ВВ

.retreat:
    CALL retreat_pointer_two  ; 26C8 ПВ
    ADDI $79                  ; 26CA +С
    CALL decrement_pointer    ; 26CC ПВ
    ADDI $78                  ; 26CE +С
    CALL read_pointed_byte    ; 26D0 ПВ
    ST B0                     ; 26D2 ↑В
    ADDI $6A                  ; 26D3 +С
    CALL write_pointed_byte   ; 26D5 ПВ
    JMP compare_pointer_9_high_with_00 ; 26D7 БП

compare_state_one:
    ADD [interpreter_state]   ; 26D9 +Я
    XORI $01                  ; 26DB ДС
    BW1 .save_interpreter_state ; 26DD УП1
    CALL initialize_workspace_scan ; 26DF ПВ

.save_interpreter_state:
    ST [interpreter_state]    ; 26E1 ↑Я
    ADDI (14 << 4) | 9        ; 26E3 +С
    CALL copy_pointer         ; 26E5 ПВ
    ADDI (14 << 4) | 2        ; 26E7 +С
    CALL copy_pointer         ; 26E9 ПВ
    ADD [pointer_2_high]      ; 26EB +Я
    ADDK.ST 4                 ; 26ED +К↑
    ADD [pointer_2_high]      ; 26EE +Я
    ADDI $F2                  ; 26F0 +С
    BW2 .select_workspace_page ; 26F2 УП2
    JMP .route_pointer_copy   ; 26F4 БП

.select_workspace_page:
    ADDI $0E                  ; 26F6 +С ?
    ST [pointer_2_high]       ; 26F8 ↑Я ?
    ST [pointer_2_low]        ; 26FA ↑Я ?

.route_pointer_copy:
    DISPATCH $27              ; 26FC ПК
    .byte lo(copy_pointer_with_2e) ; 26FE dispatch offset
    .byte $38                 ; 26FF unclassified

; Focus · Pointer transfer · Follow the packed selector into the state test.
.org $2700

copy_pointer_with_2e:
    ADDI (2 << 4) | 14        ; 2700 +С
    CALL copy_pointer         ; 2702 ПВ
    CALL compare_pointer_9_high_with_00 ; 2704 ПВ
    ST [pointer_13_high]      ; 2706 ↑Я
    ST [pointer_13_low]       ; 2708 ↑Я
    CALL reset_editor_across_banks ; 270A ПВ
    RET                       ; 270C ВВ

; Observed from $28CB. See key-tran.
subtract_saved_stack_position:
    ADDI $27                  ; 270D +С
    CALL copy_pointer         ; 270F ПВ
    ADD [saved_stack_low]     ; 2711 +Я
    ST B0                     ; 2713 ↑В
    ADD [pointer_7_low]       ; 2714 +Я
    SUB B0                    ; 2716 −В
    ST [pointer_7_low]        ; 2717 ↑Я
    BW2 subtract_stack_high_byte ; 2719 УП2
    ADDK 1                    ; 271B +К

subtract_stack_high_byte:
    ADD [saved_stack_high]    ; 271C +Я
    ST B0                     ; 271E ↑В
    ADD [pointer_7_high]      ; 271F +Я
    SUB B0                    ; 2721 −В
    ST [pointer_7_high]       ; 2722 ↑Я
    CALL append_pointer_seven ; 2724 ПВ
    ST [workspace_switch]     ; 2726 ↑Я
    ADDI $9A                  ; 2728 +С
    CALL copy_pointer         ; 272A ПВ
    ADDI $7B                  ; 272C +С
    CALL decrement_pointer    ; 272E ПВ

classify_workspace_character:
    ADDI $7A                  ; 2730 +С
    CALL read_pointed_byte    ; 2732 ПВ
    CALL classify_letter_or_digit ; 2734 ПВ
    BW2 enable_switch_for_digit ; 2736 УП2
    ADDI $7C                  ; 2738 +С
    CALL append_pair          ; 273A ПВ
    RET                       ; 273C ВВ

enable_switch_for_digit:
    ADD B0                    ; 273D +В
    CALL decode_digit         ; 273E ПВ
    BW2 unobserved_digit_exit ; 2740 УП2
    ADDK 1                    ; 2742 +К
    ST [workspace_switch]     ; 2743 ↑Я
    JMP retreat_workspace_scan ; 2745 БП

; Branch destination only. No observed entry.
unobserved_digit_exit:
    .byte $24, $64, $68, $2D, $50 ; 2747 unclassified

retreat_workspace_scan:
    ADDI $AB                  ; 274C +С
    CALL copy_pointer         ; 274E ПВ
    ADDI $7B                  ; 2750 +С
    CALL decrement_pointer    ; 2752 ПВ
    JMP classify_workspace_character ; 2754 БП

; Contract · With ACC zero a nonzero low state nibble saves pointer fourteen to nine and initializes pointer two to $0E00. Otherwise restore pointer two only when depth is nonzero. Copy two to one and scan using the workspace loop at $2798.
initialize_workspace_scan:
    ADD [interpreter_state]   ; 2756 +Я
    SUBK 1                    ; 2758 −К
    BW1 .copy_workspace_pair  ; 2759 УП1
    ADD [workspace_depth]     ; 275B +Я
    XORI $00                  ; 275D ДС
    BW1 .copy_scan_pointer    ; 275F УП1
    ADD [saved_pointer_two_high] ; 2761 +Я · trainer-144
    ST [pointer_2_high]       ; 2763 ↑Я · trainer-144
    ADD [saved_pointer_two_low] ; 2765 +Я · trainer-144
    ST [pointer_2_low]        ; 2767 ↑Я · trainer-144
    JMP .copy_scan_pointer    ; 2769 БП · trainer-144

.copy_workspace_pair:
    ADDI (14 << 4) | 9        ; 276B +С
    CALL copy_pointer         ; 276D ПВ
    ADDI $0E                  ; 276F +С
    ST [pointer_2_high]       ; 2771 ↑Я
    ST [pointer_2_low]        ; 2773 ↑Я

.copy_scan_pointer:
    ADDI (2 << 4) | 1         ; 2775 +С
    CALL copy_pointer         ; 2777 ПВ
    CALL compare_pointer_9_high_with_00 ; 2779 ПВ
    ADDI $0E                  ; 277B +С
    ST [pointer_3_high]       ; 277D ↑Я
    ST [pointer_3_low]        ; 277F ↑Я
    ST [$39]                  ; 2781 ↑Я
    ADDI $0F                  ; 2783 +С
    ST [pointer_0_high]       ; 2785 ↑Я
    SUBK 1                    ; 2787 −К
    ST [pointer_0_low]        ; 2788 ↑Я
    ADD [pointer_2_low]       ; 278A +Я
    ADDI $58                  ; 278C +С
    ST [saved_stack_low]      ; 278E ↑Я
    BW2 .save_pointer_two     ; 2790 УП2
    SUBK 1                    ; 2792 −К

.save_pointer_two:
    ADD [pointer_2_high]      ; 2793 +Я
    ST [saved_stack_high]     ; 2795 ↑Я
    ST B0                     ; 2797 ↑В

.repeat:
    ADDI $21                  ; 2798 +С
    CALL compare_pointer_order ; 279A ПВ
    BW1 .read_scan_byte       ; 279C УП1
    ADD [$39]                 ; 279E +Я
    SUBK 1                    ; 27A0 −К
    BNW1 strip_sign_and_check_quote.mark_workspace ; 27A1 УП0
    ADDI (9 << 4) | 14        ; 27A3 +С
    CALL copy_pointer         ; 27A5 ПВ
    RET                       ; 27A7 ВВ

.read_scan_byte:
    CALL fetch_source_character ; 27A8 ПВ
    ADD [$39]                 ; 27AA +Я
    SUBK 1                    ; 27AC −К
    BW1 .advance_scan         ; 27AD УП1
    ADD BF                    ; 27AF +В
    ST A0                     ; 27B0 ↑А
    ADD.H A0                  ; 27B1 +СА
    DISPATCH $27              ; 27B2 ПК
    .byte lo(rewind_before_execution) ; 27B4 dispatch offset from $27B2
    .byte $F6                 ; 27B5 unclassified
    .byte lo(.advance_scan)   ; 27B6 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27B7 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27B8 dispatch offset from $27B2
    .byte $C7, $C7, $C7       ; 27B9 unclassified
    .byte lo(route_execution_byte) ; 27BC dispatch offset from $27B2
    .byte $C4                 ; 27BD unclassified
    .byte lo(strip_sign_and_check_quote) ; 27BE dispatch offset from $27B2
    .byte lo(strip_sign_and_check_quote) ; 27BF dispatch offset from $27B2
    .byte $E7                 ; 27C0 unclassified
    .byte lo(.advance_scan)   ; 27C1 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27C2 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27C3 dispatch offset from $27B2
    .byte $23, $2C, $CF       ; 27C4 unclassified

.advance_scan:
    CALL advance_pointer_two  ; 27C7 ПВ
    CALL write_bf_at_pointer_nine ; 27C9 ПВ
    ADDI $79                  ; 27CB +С
    CALL increment_pointer    ; 27CD ПВ
    JMP .repeat               ; 27CF БП

; Observed from $27B2. See cold-editor-3.
strip_sign_and_check_quote:
    ADD BF                    ; 27D1 +В
    ANDI $7F                  ; 27D2 ∧
    ST BF                     ; 27D4 ↑В
    ADD BF                    ; 27D5 +В
    XORI $22                  ; 27D6 ДС
    BNW1 initialize_workspace_scan.advance_scan ; 27D8 УП0
    CALL advance_pointer_two  ; 27DA ПВ
    JMP initialize_workspace_scan.repeat ; 27DC БП

.mark_workspace:
    ADDK 1                    ; 27DE +К
    ST [$39]                  ; 27DF ↑Я
    ADDI (14 << 4) | 1        ; 27E1 +С
    CALL copy_pointer         ; 27E3 ПВ
    JMP initialize_workspace_scan.repeat ; 27E5 БП
    .byte $8F, $23, $50, $08, $30, $23, $20, $00 ; 27E7 unclassified
    .byte $38, $8F, $09, $7D, $CF, $2F, $C9 ; 27EF unclassified

; Observed from $27B2. See key-tran.
rewind_before_execution:
    ADDI $72                  ; 27F6 +С
    CALL rewind_indirect_pointer ; 27F8 ПВ
    ADDK 1                    ; 27FA +К

; Observed from $27B2. See cold-editor-3.
route_execution_byte:
    DISPATCH $28              ; 27FB ПК
    .byte lo(check_field_upper_bound) ; 27FD dispatch offset from $27FB
    .byte lo(initialize_pointer_ten) ; 27FE dispatch offset from $27FB
    .byte $38                 ; 27FF unclassified
