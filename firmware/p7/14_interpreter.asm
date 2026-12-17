; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Statement scanning, loop validation and expression dispatch
; ===========================================================

.org $1400

; Start the scan one byte below BA:BC. Preserve the top, then subtract 32
; with borrow to locate the lower edge of the window. $14BB reserves three more bytes.
initialize_statement_scan:
    ADD BC                    ; 1400 +В
    SUBK 1                    ; 1401 −К
    ST [scan_top_low]         ; 1402 ↑Я
    BW2 .add_ba               ; 1404 УП2
    SUBK 1                    ; 1406 −К

.add_ba:
    ADD BA                    ; 1407 +В
    ST [scan_top_page]        ; 1408 ↑Я
    ADD [scan_top_low]        ; 140A +Я
    ST [saved_position_low]   ; 140C ↑Я
    ADD [scan_top_page]       ; 140E +Я
    ST [saved_position_page]  ; 1410 ↑Я
    ADDI scan_window_bias     ; 1412 +С
    ADD [scan_top_low]        ; 1414 +Я
    ST [window_low]           ; 1416 ↑Я
    BW2 .use_scan_top_page    ; 1418 УП2
    SUBK 1                    ; 141A −К

.use_scan_top_page:
    ADD [scan_top_page]       ; 141B +Я
    ST [window_page]          ; 141D ↑Я
    CALL compare_window_page_to_b0 ; 141F ПВ
    ADD [scan_top_low]        ; 1421 +Я
    ST A7                     ; 1423 ↑А
    ADD [scan_top_page]       ; 1424 +Я
    PAGE                      ; 1426 УСМ
    ADDI ','                  ; 1427 +С
    ST [A7]                   ; 1429 ↑(А)
    CALL prepare_scan_window  ; 142A ПВ
    ADDK 1                    ; 142C +К
    ST BE                     ; 142D ↑В
    ST B4                     ; 142E ↑В
    ADD [ram_limit]           ; 142F +Я
    ST [line_position_page]   ; 1431 ↑Я
    ST [line_position_low]    ; 1433 ↑Я

; catalog-workbook-acid · first entry from $1433 with ACC $00
; Dispatch $1440 index $00
inspect_pending_line_span:
    CALL load_pending_lines_into_a7 ; 1435 ПВ
    ADD [scan_tag]            ; 1437 +Я
    SUBK 1                    ; 1439 −К
    BW2 begin_test_b4_w2      ; 143A УП2
    CALL save_program_position ; 143C ПВ
    ADD [scan_tag]            ; 143E +Я
    DISPATCH $14              ; 1440 ПК
    .byte lo(inspect_pending_line_span) ; 1442 dispatch offset
    .byte lo(load_position_low_into_a7) ; 1443 dispatch offset
    .byte lo(check_loop_end)  ; 1444 dispatch offset
    .byte lo(check_duplicate_subroutine) ; 1445 dispatch offset
    .byte lo(adjust_low_digit_before_scan) ; 1446 dispatch offset

; catalog-workbook-acid · first entry from $1440 with ACC $00
load_position_low_into_a7:
    ADD [position_low]        ; 1447 +Я
    ST A7                     ; 1449 ↑А
    ADD [position_page]       ; 144A +Я
    ST BD                     ; 144C ↑В
    CALL bias_cursor_by_minus_one ; 144D ПВ
    ADD B4                    ; 144F +В
    ST A0                     ; 1450 ↑А
    ADD BE                    ; 1451 +В
    PAGE                      ; 1452 УСМ
    ADD A7                    ; 1453 +А
    ST [A0]                   ; 1454 ↑(А)
    ADD A0                    ; 1455 +А
    ADDK.ST 1                 ; 1456 +К↑
    ADD BD                    ; 1457 +В
    ST [A0]                   ; 1458 ↑(А)
    ADD B4                    ; 1459 +В
    ADDK.ST 2                 ; 145A +К↑
    BW2 reject_loop_nesting_limit ; 145B УП2
    JMP inspect_pending_line_span ; 145D БП

; catalog-workbook-acid · first entry from $1440 with ACC $00
; Dispatch $1440 index $02
check_loop_end:
    SUB B4                    ; 145F −В
    BW2 reject_unmatched_loop_end ; 1460 УП2
    ADD B4                    ; 1462 +В
    SUBK 1                    ; 1463 −К
    ST A0                     ; 1464 ↑А
    ADDK 1                    ; 1465 +К
    PAGE                      ; 1466 УСМ
    ADD [A0]                  ; 1467 +(А)
    ST A5                     ; 1468 ↑А
    ADD A5                    ; 1469 +А
    ST A1                     ; 146A ↑А
    ADD [line_position_low]   ; 146B +Я
    ST A7                     ; 146D ↑А
    ADD [line_position_page]  ; 146E +Я
    ST BD                     ; 1470 ↑В
    ADD BD                    ; 1471 +В
    PAGE                      ; 1472 УСМ
    ADD A5                    ; 1473 +А
    ST [A7]                   ; 1474 ↑(А)
    ADD A0                    ; 1475 +А
    SUBK.ST 1                 ; 1476 −К↑
    ADDK 1                    ; 1477 +К
    PAGE                      ; 1478 УСМ
    ADD [A0]                  ; 1479 +(А)
    ST A5                     ; 147A ↑А
    ADD A7                    ; 147B +А
    ADDK.ST 1                 ; 147C +К↑
    BW2 .add_bd               ; 147D УП2
    JMP .select_page_from_bd  ; 147F БП

.add_bd:
    ADD BD                    ; 1481 +В ?
    ADDK.ST 1                 ; 1482 +К↑ ?

.select_page_from_bd:
    ADD BD                    ; 1483 +В
    PAGE                      ; 1484 УСМ
    ADD A5                    ; 1485 +А
    ST [A7]                   ; 1486 ↑(А)
    ADD B4                    ; 1487 +В
    SUBK.ST 2                 ; 1488 −К↑
    ADD A5                    ; 1489 +А
    ST A7                     ; 148A ↑А
    ADD A1                    ; 148B +А
    ST BD                     ; 148C ↑В
    CALL bias_cursor_by_minus_one ; 148D ПВ
    CALL previous_program_byte_then_add_a7 ; 148F ПВ
    CALL previous_program_byte_then_add_a7 ; 1491 ПВ
    CALL bias_cursor_by_minus_one ; 1493 ПВ
    ADD BD                    ; 1495 +В
    PAGE                      ; 1496 УСМ
    ADD [line_position_low]   ; 1497 +Я
    ST [A7]                   ; 1499 ↑(А)
    CALL bias_cursor_by_minus_one ; 149A ПВ
    ADD BD                    ; 149C +В
    PAGE                      ; 149D УСМ
    ADD [line_position_page]  ; 149E +Я
    ST [A7]                   ; 14A0 ↑(А)
    JMP inspect_pending_line_span ; 14A1 БП

; catalog-treasure-island · first entry from $1440 with ACC $00
; Dispatch $1440 index $03
check_duplicate_subroutine:
    CALL test_b4_w2           ; 14A3 ПВ
    CALL read_program_byte_at_cursor ; 14A5 ПВ
    CALL test_a5_w2           ; 14A7 ПВ
    ADD [target_flag]         ; 14A9 +Я
    SUBK 1                    ; 14AB −К
    BW2 fail_duplicate_subroutine ; 14AC УП2
    ADD [window_low]          ; 14AE +Я
    ADDI $DD                  ; 14B0 +С
    ST [window_low]           ; 14B2 ↑Я
    BW2 .call                 ; 14B4 УП2
    ADD [window_page]         ; 14B6 +Я
    SUBK.ST 1                 ; 14B8 −К↑

.call:
    CALL compare_window_page_to_b0 ; 14B9 ПВ
    ADD [scan_top_low]        ; 14BB +Я
    ADDI scan_window_bias - 1 ; 14BD +С
    ST A0                     ; 14BF ↑А
    BW2 .use_scan_top_page    ; 14C0 УП2
    SUBK 1                    ; 14C2 −К

.use_scan_top_page:
    ADD [scan_top_page]       ; 14C3 +Я
    ST A1                     ; 14C5 ↑А
    ADD A1                    ; 14C6 +А
    PAGE                      ; 14C7 УСМ
    ADD [scan_tag]            ; 14C8 +Я
    ST [A0]                   ; 14CA ↑(А)
    CALL decrement_a0         ; 14CB ПВ
    ADD [line_position_page]  ; 14CD +Я
    ST [A0]                   ; 14CF ↑(А)
    CALL decrement_a0         ; 14D0 ПВ
    ADD [line_position_low]   ; 14D2 +Я
    ST [A0]                   ; 14D4 ↑(А)
    ADD [scan_top_low]        ; 14D5 +Я
    ADDI scan_window_bias - 3 ; 14D7 +С
    ST [scan_top_low]         ; 14D9 ↑Я
    BW2 reopen_scan_window    ; 14DB УП2
    ADD [scan_top_page]       ; 14DD +Я
    SUBK.ST 1                 ; 14DF −К↑

reopen_scan_window:
    CALL prepare_scan_window  ; 14E0 ПВ
    JMP inspect_pending_line_span ; 14E2 БП

; catalog-ochko · first entry from $1440 with ACC $00
; Dispatch $1440 index $04
adjust_low_digit_before_scan:
    CALL decimal_subtract_low_a5 ; 14E4 ПВ
    JMP inspect_pending_line_span ; 14E6 БП

begin_test_b4_w2:
    CALL test_b4_w2           ; 14E8 ПВ

; Restore A6:B8 from the window page and low byte. ACC must be clear.
restore_window_address:
    ADD [window_page]         ; 14EA +Я
    ST A6                     ; 14EC ↑А
    ADD [window_low]          ; 14ED +Я
    ST B8                     ; 14EF ↑В
    RET                       ; 14F0 ВВ

; catalog-bottles-adapted · first entry from $15E9 with ACC $00
interpreter_add_low_a1:
    ADD.L A1                  ; 14F1 +МА
    DISPATCH $1D              ; 14F2 ПК
    .byte lo(prepare_subroutine_operand) ; 14F4 dispatch offset
    .byte $E9                 ; 14F5 unclassified
    .byte lo(read_return_stack_operand) ; 14F6 dispatch offset
    .byte lo(fetch_before_range_check) ; 14F7 dispatch offset
    .byte lo(use_statement_default) ; 14F8 dispatch offset
    .byte lo(save_previous_byte_and_advance) ; 14F9 dispatch offset

reject_loop_nesting_limit:
    CALL report_loop_nesting_limit ; 14FA ПВ ?

reject_unmatched_loop_end:
    CALL report_unmatched_loop_end ; 14FC ПВ

fail_duplicate_subroutine:
    CALL report_duplicate_subroutine ; 14FE ПВ ?

.org $1500
    .byte $01, $03, $03, $04, $04, $05, $01, $01 ; 1500 lookup
    .byte $01, $02            ; 1508 lookup

; Recorded calls · read before write B4
test_b4_w2:
    SUB B4                    ; 150A −В
    BW2 .done                 ; 150B УП2
    CALL report_unterminated_loop ; 150D ПВ

.done:
    RET                       ; 150F ВВ

; observed · Store B4 then dispatch to page $3B using the low nibble of A3
dispatch_arithmetic_result:
    ST B4                     ; 1510 ↑В
    ADD.L A3                  ; 1511 +МА
    DISPATCH $3B              ; 1512 ПК
    .byte lo(scientific_lookup_by_b5) ; 1514 dispatch offset
    .byte lo(subtract_b4_from_result) ; 1515 dispatch offset
    .byte lo(test_result_b4)  ; 1516 dispatch offset
    .byte lo(process_binary_result) ; 1517 dispatch offset
    .byte lo(invoke_copy_b3_and_reset_index) ; 1518 possible offset for $1512
    .byte lo(invoke_load_a4_into_b3) ; 1519 dispatch offset
    .byte lo(set_result_control_bits) ; 151A dispatch offset
    .byte lo(invoke_reload_power_operand) ; 151B dispatch offset

; catalog-life · first entry from $1D16 with ACC $00
interpreter_store_b4:
    ST B4                     ; 151C ↑В

; observed · Set bits seven and three before storing BF
set_statement_flags:
    ORI $88                   ; 151D ∨

; observed · Write the statement flags to BF
store_statement_flags:
    ST BF                     ; 151F ↑В

; observed · Check $60 before resuming the interpreter
test_expression_cell:
    ST.L A3                   ; 1520 ↑МА
    PAGE                      ; 1521 УСМ
    ADD [expression_cell]     ; 1522 +Я
    SUBK 1                    ; 1524 −К
    BNW1 begin_input_store_low_a4 ; 1525 УП0

; observed · Fetch the preceding program byte for dispatch
fetch_statement_byte:
    CALL previous_program_byte ; 1527 ПВ

; observed · Dispatch to page $1B using the high nibble of A5
dispatch_statement_nibble:
    ADD.H A5                  ; 1529 +СА
    DISPATCH $1B              ; 152A ПК
    .byte lo(decode_statement_operand) ; 152C dispatch offset
    .byte lo(begin_derive_operand_index) ; 152D dispatch offset
    .byte lo(prepare_device_dispatch) ; 152E dispatch offset
    .byte lo(test_a5_low)     ; 152F dispatch offset
    .byte lo(begin_dispatch_device_operation) ; 1530 dispatch offset
    .byte lo(begin_add_three_to_input_mode) ; 1531 dispatch offset
    .byte lo(clear_long_and_test_bf_flag) ; 1532 dispatch offset
    .byte lo(editor_add_high_a5_then_add_b4) ; 1533 dispatch offset
    .byte lo(editor_add_high_a5_then_add_b4) ; 1534 dispatch offset
    .byte lo(editor_add_high_a5_then_add_b4) ; 1535 dispatch offset
    .byte lo(begin_test_a3_high_against_01) ; 1536 dispatch offset
    .byte lo(prompts_math_add_high_a5) ; 1537 dispatch offset
    .byte lo(prompts_math_add_high_a5) ; 1538 dispatch offset
    .byte lo(prompts_math_add_high_a5) ; 1539 dispatch offset
    .byte lo(prompts_math_add_high_a5) ; 153A dispatch offset
    .byte lo(prompts_math_add_high_a5) ; 153B dispatch offset

; catalog-life · first entry from $1BE6 with ACC $00
interpreter_add_06:
    ADDI $06                  ; 153C +С
    ADD.L A5                  ; 153E +МА
    ST A1                     ; 153F ↑А
    BW1 begin_interpreter_add_low_a1 ; 1540 УП1
    ADDI $12                  ; 1542 +С
    ST BE                     ; 1544 ↑В
    CALL load_10_into_a0      ; 1545 ПВ
    CALL set_bits_c8_in_bf    ; 1547 ПВ
    JMP dispatch_statement_nibble ; 1549 БП

; catalog-life · first entry from $1BE2 with ACC $00
interpreter_add_low_a5:
    ADD.L A5                  ; 154B +МА
    ADDK 4                    ; 154C +К
    BW1 resume_add_l_a5       ; 154D УП1
    ADD.L A5                  ; 154F +МА

; observed · Inline selectors include ПЕЧАТЬ and cassette operations
dispatch_statement:
    DISPATCH $20              ; 1550 ПК
    .byte $DE                 ; 1552 unclassified
    .byte lo(load_program_from_tape) ; 1553 dispatch offset
    .byte lo(input_tape_array) ; 1554 dispatch offset
    .byte lo(tape_output)     ; 1555 possible offset for $1550
    .byte lo(save_program_to_tape) ; 1556 dispatch offset
    .byte $E8                 ; 1557 unclassified
    .byte lo(execute_direct_subroutine) ; 1558 dispatch offset
    .byte lo(invoke_load_cursor_from_program) ; 1559 dispatch offset
    .byte lo(execute_loop_header) ; 155A dispatch offset
    .byte lo(execute_print)   ; 155B dispatch offset
    .byte lo(execute_computed_transfer) ; 155C dispatch offset
    .byte lo(repeat_computed_branch) ; 155D dispatch offset

resume_add_l_a5:
    ADD.L A5                  ; 155E +МА
    ADDI $08                  ; 155F +С
    ST.L A5                   ; 1561 ↑МА

; observed · Bias the low nibble of A5 and store the result in A1
derive_operand_index:
    ADD.L A5                  ; 1562 +МА
    SUBK 3                    ; 1563 −К
    ADDI $06                  ; 1564 +С
    ST A1                     ; 1566 ↑А
    BW1 begin_dispatch_by_operand ; 1567 УП1
    ADD.L A5                  ; 1569 +МА
    ST.H A2                   ; 156A ↑СА
    SUBK 1                    ; 156B −К
    ADD [statement_flag]      ; 156C +Я
    BW1 begin_copy_a5_low_to_a4_high ; 156E УП1
    ADD.L A5                  ; 1570 +МА

; catalog-life · first entry from $1570 with ACC $03
interpreter_subtract_3:
    SUBK 3                    ; 1571 −К
    TABLE                     ; 1572 ТАБ
    ST.L A2                   ; 1573 ↑МА
    ADD A2                    ; 1574 +А

; catalog-life · first entry from $1574 with ACC $31
store_be_and_clear_b4:
    ST BE                     ; 1575 ↑В
    ST B4                     ; 1576 ↑В
    SUB.H A4                  ; 1577 −СА
    BW1 subtract_b7_from_b6   ; 1578 УП1

; catalog-life · first entry from $1578 with ACC $00
test_a4_low:
    SUB.L A4                  ; 157A −МА
    BNW1 display_adc_add_be_then_test_b4_w1 ; 157B УП0
    ADD BE                    ; 157D +В
    ST A2                     ; 157E ↑А
    ADD.H A4                  ; 157F +СА
    SUBK 3                    ; 1580 −К
    TABLE                     ; 1581 ТАБ
    SUB.L A2                  ; 1582 −МА
    BNW1 begin_test_b4_w1     ; 1583 УП0
    SUB B4                    ; 1585 −В
    BW1 .addk_3               ; 1586 УП1
    CALL decimal_add_b2       ; 1588 ПВ
    CALL subtract_1_from_b7   ; 158A ПВ

.addk_3:
    ADDK 3                    ; 158C +К
    ST.L A3                   ; 158D ↑МА
    ADD.H A4                  ; 158E +СА
    SUBK 4                    ; 158F −К
    DISPATCH $15              ; 1590 ПК
    .byte lo(interpreter_add_path) ; 1592 dispatch offset
    .byte lo(interpreter_negate_then_add) ; 1593 dispatch offset
    .byte lo(interpreter_multiply_path) ; 1594 dispatch offset
    .byte lo(execute_division) ; 1595 dispatch offset
    .byte lo(begin_power_operation) ; 1596 dispatch offset
    .byte lo(interpreter_decimal_store_a0) ; 1597 dispatch offset
    .byte lo(run_sign_helper) ; 1598 dispatch offset
    .byte lo(exchange_before_result) ; 1599 dispatch offset

; catalog-life · first entry from $1590 with ACC $00
interpreter_add_path:
    CALL add_path             ; 159A ПВ
    JMP dispatch_arithmetic_result ; 159C БП

; catalog-life · first entry from $1590 with ACC $00
interpreter_negate_then_add:
    CALL negate_then_add      ; 159E ПВ
    JMP dispatch_arithmetic_result ; 15A0 БП

; catalog-bega · first entry from $1590 with ACC $00
interpreter_multiply_path:
    CALL multiply_path        ; 15A2 ПВ
    JMP dispatch_arithmetic_result ; 15A4 БП

; observed · Call division and rejoin the interpreter at $1510
execute_division:
    CALL divide_path          ; 15A6 ПВ
    JMP dispatch_arithmetic_result ; 15A8 БП

; catalog-life · first entry from $1590 with ACC $00
interpreter_decimal_store_a0:
    CALL decimal_store_a0     ; 15AA ПВ
    JMP dispatch_arithmetic_result ; 15AC БП

; catalog-life · first entry from $1590 with ACC $00
; Dispatch $1590 index $07
exchange_before_result:
    CALL begin_exchange_decimal_bytes ; 15AE ПВ
    JMP dispatch_arithmetic_result ; 15B0 БП

; observed · Call the sign path before rejoining the interpreter at $1510
run_sign_helper:
    CALL begin_extract_sign   ; 15B2 ПВ
    JMP dispatch_arithmetic_result ; 15B4 БП

; observed · Call the A1 mask path before rejoining the interpreter
run_digit_selector:
    CALL arithmetic_set_bits_08_in_a1 ; 15B6 ПВ
    JMP dispatch_arithmetic_result ; 15B8 БП

; catalog-manual-49 · first entry from $3B96 with ACC $00
; Dispatch $3B96 index $05
swap_decimal_result:
    CALL decimal_exchange_decimal_bytes ; 15BA ПВ
    JMP dispatch_arithmetic_result ; 15BC БП

; catalog-manual-49 · first entry from $3B96 with ACC $00
; Dispatch $3B96 index $06
evaluate_decimal_sequence:
    CALL decimal_sequence     ; 15BE ПВ
    JMP dispatch_arithmetic_result ; 15C0 БП

; catalog-bega · first entry from $1B45 with ACC $00
; Dispatch $1B45 index $00
initialize_long_result:
    CALL initialize_long_digits ; 15C2 ПВ
    JMP dispatch_arithmetic_result ; 15C4 БП

; observed · Read the current program byte and reload BE during exponentiation
reload_power_operand:
    ST BE                     ; 15C6 ↑В
    CALL read_program_byte_at_cursor ; 15C7 ПВ
    ADD [saved_statement_be]  ; 15C9 +Я
    ST BE                     ; 15CB ↑В

; catalog-life · first entry from $1578 with ACC $00
subtract_b7_from_b6:
    ADD B6                    ; 15CC +В
    SUB B7                    ; 15CD −В
    SUBK 1                    ; 15CE −К
    BW2 .addk_1               ; 15CF УП2
    CALL test_a5_high_against_0a ; 15D1 ПВ

.addk_1:
    ADDK 1                    ; 15D3 +К
    ST B4                     ; 15D4 ↑В
    ORI $F7                   ; 15D5 ∨
    ADD B1                    ; 15D7 +В
    ADD B7                    ; 15D8 +В
    ST A0                     ; 15D9 ↑А
    BW2 .add_bb               ; 15DA УП2
    SUBK 1                    ; 15DC −К ?

.add_bb:
    ADD BB                    ; 15DD +В
    ST [operand_page]         ; 15DE ↑Я
    ADD [operand_page]        ; 15E0 +Я
    PAGE                      ; 15E2 УСМ
    ADD [A0]                  ; 15E3 +(А)
    ST A4                     ; 15E4 ↑А
    JMP test_a4_low           ; 15E5 БП

begin_input_store_low_a4:
    CALL input_store_low_a4   ; 15E7 ПВ

begin_interpreter_add_low_a1:
    CALL interpreter_add_low_a1 ; 15E9 ПВ

begin_dispatch_by_operand:
    CALL dispatch_by_operand  ; 15EB ПВ

begin_copy_a5_low_to_a4_high:
    CALL copy_a5_low_to_a4_high ; 15ED ПВ

display_adc_add_be_then_test_b4_w1:
    CALL display_adc_add_be   ; 15EF ПВ

begin_test_b4_w1:
    CALL test_b4_w1           ; 15F1 ПВ

; observed · Call the power setup path on 9^3
begin_power_operation:
    CALL prepare_power_selector ; 15F3 ПВ

; catalog-workbook-fit · first entry from $1B45 with ACC $00
; Dispatch $1B45 index $01
adjust_b2_before_math:
    CALL editor_decimal_add_b2 ; 15F5 ПВ

; catalog-manual-49 · first entry from $3B96 with ACC $00
; Dispatch $3B96 index $09
reset_index_and_select_digit:
    BANK                      ; 15F7 УСП
    CALL invoke_copy_b3_and_reset_index ; 15F8 ПВ

; catalog-survey1 · first entry from $3B96 with ACC $00
invoke_select_math_digit:
    BANK                      ; 15FA УСП
    CALL select_math_digit    ; 15FB ПВ

; catalog-manual-array · first entry from $3B96 with ACC $00
; Dispatch $3B96 index $0C
set_decimal_control_flags:
    CALL prompts_math_set_bits_c8_in_bf ; 15FD ПВ
    .byte $00                 ; 15FF unclassified
