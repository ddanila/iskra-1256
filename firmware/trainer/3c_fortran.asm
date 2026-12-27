; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; FORTRAN expression dispatch
; ===========================

; Focus · FORTRAN execution · Check the expression bias before dispatch.
.org $3C00

; Dispatch $39B7 index $00
; Contract · From marker $10, check for one free array slot and store the current typed value or report 0101. Continue with the precedence comparison. Unlike $3C73 this entry does not consume $48.
store_single_initializer:
    CALL check_initializer_space ; 3C00 ПВ

route_operand_precedence:
    DISPATCH $39              ; 3C02 ПК
    .byte lo(compare_operator_precedence) ; 3C04 dispatch offset

; Dispatch $39B7 index $01
check_workspace_before_decode:
    ADD [expression_mode]     ; 3C05 +Я
    SUBK 1                    ; 3C07 −К
    BW2 route_operand_precedence ; 3C08 УП2
    CALL read_first_group_prefix ; 3C0A ПВ
    CALL multiply_saved_pair  ; 3C0C ПВ
    CALL restore_second_operand ; 3C0E ПВ
    CALL arithmetic_common    ; 3C10 ПВ
    JMP route_operand_precedence ; 3C12 БП

compare_bf_with_94:
    ADD BF                    ; 3C14 +В
    XORI $94                  ; 3C15 ДС
    BW1 route_fortran_expression ; 3C17 УП1
    CALL copy_to_decimal_workspace ; 3C19 ПВ
    ADD [expression_bit_four] ; 3C1B +Я
    ST [saved_expression_bit] ; 3C1D ↑Я
    BANK                      ; 3C1F УСП
    CALL initialize_signed_unit ; 3C20 ПВ
    ST [expression_bit_four]  ; 3C22 ↑Я
    JMP prepare_explicit_do_step.test_candidate ; 3C24 БП

; Entry · $39BD supplies the explicit DO step. Recover the type
;   byte into $32. Load the limit header at $5F and its digits
;   with the precision at $5B before joining $3C2C.
;   In bound-two-f the step two occupies the first group.
prepare_explicit_do_step:
    CALL read_previous_byte   ; 3C26 ПВ
    ST [saved_expression_bit] ; 3C28 ↑Я
    CALL save_byte_and_read_precision ; 3C2A ПВ

; Entry · The default path at $3C24 has supplied one. The
;   explicit step falls through. Exchange the groups, then reload
;   the limit into group zero. On the first pass the second group
;   now holds the step. Later it holds the updated candidate.
;   See bound-one-f. Preserve the type through the exchange.
.test_candidate:
    CALL prepare_loop_candidate    ; 3C2C ПВ
    BANK                      ; 3C2E УСП
    CALL exchange_decimal_operands ; 3C2F ПВ
    CALL restore_execution_b2 ; 3C31 ПВ
    ADD [saved_expression_bit] ; 3C33 +Я
    ST [expression_bit_four]  ; 3C35 ↑Я
    CALL test_loop_limit ; 3C37 ПВ
    ADD [expression_state]    ; 3C39 +Я
    XORI $00                  ; 3C3B ДС
    BW1 route_operand_precedence ; 3C3D УП1
    ADD [continue_loop]       ; 3C3F +Я
    SUBK 1                    ; 3C41 −К
    BW2 route_fortran_pointer ; 3C42 УП2
    CALL begin_advance_stack_pointer ; 3C44 ПВ
    CALL pop_stack_byte       ; 3C46 ПВ
    ST A5                     ; 3C48 ↑А
    ADD A5                    ; 3C49 +А
    XORI $1F                  ; 3C4A ДС
    BNW1 advance_expression_selector ; 3C4C УП0
    CALL pop_pointer_four     ; 3C4E ПВ
    CALL pop_pointer_four     ; 3C50 ПВ
    ADDI $05                  ; 3C52 +С
    CALL retreat_pointer_by_digit ; 3C54 ПВ
    ADDI $46                  ; 3C56 +С
    CALL compare_pointer_equality ; 3C58 ПВ
    BNW1 route_fortran_expression ; 3C5A УП0

begin_retreat_pointer_three_by_two:
    CALL retreat_pointer_three_by_two ; 3C5C ПВ
    CALL read_pair_backwards_with_6b ; 3C5E ПВ
    CALL set_exclamation_after_mode_check ; 3C60 ПВ

route_stacked_mode:
    DISPATCH $29              ; 3C62 ПК
    .byte lo(list_execution_code) ; 3C64 dispatch offset

; Observed from $39B7. See a-control-0.
push_indirect_operand:
    ADDI $6B                  ; 3C65 +С
    CALL read_pair_backwards  ; 3C67 ПВ

begin_push_pointer_two:
    CALL push_pointer_two     ; 3C69 ПВ · ALGOL list operand cursor or FORTRAN DO control record, before marker $22
    ADDI $22                  ; 3C6B +С
    CALL push_byte            ; 3C6D ПВ
    JMP route_fortran_expression ; 3C6F БП
    .byte $38, $38            ; 3C71 unclassified

; $39B7 selects index seven when the popped marker is $17. The loop
; preserves the current number across elements. In repeat-two the
; writes start at $0102 and $0106. The last iteration leaves the
; element cursor on $0106 and the slot count at one. See $3FC0.
; Entry · With ACC zero and a positive repeat count in $48, call $33C9 once per copy. Decrement $48 even after 0101. For a nonzero result advance pointer seven by one record and decrement $7E:$7F. When zero, discard one stack byte and compare priorities again. See repeat-two and repeat-long.
store_repeated_initializer:
    CALL check_initializer_space ; 3C73 ПВ · repeat-two
    ADD [initializer_repetitions] ; 3C75 +Я
    SUBK.ST 1                 ; 3C77 −К↑
    ADD [initializer_repetitions] ; 3C78 +Я
; Test the updated byte. A count of one must still perform one store.
    SUBK 1                    ; 3C7A −К
    BW2 .next_element         ; 3C7B УП2
    CALL advance_stack_pointer ; 3C7D ПВ
    JMP route_operand_precedence ; 3C7F БП

.next_element:
    CALL advance_array_item   ; 3C81 ПВ
    JMP store_repeated_initializer ; 3C83 БП

; Contract · Copy pointer four to eleven and skip two bytes of the FORMAT header. Initialize the independent field and group repeat counts to one. Dispatch through $3C95 to prepare the output line.
initialize_format_scan:
    ADDI (4 << 4) | 11        ; 3C85 +С
    CALL copy_pointer         ; 3C87 ПВ
    ADDI (11 << 4) | 2        ; 3C89 +С
    CALL advance_pointer_by_digit ; 3C8B ПВ
    ADDK 1                    ; 3C8D +К
    ST [field_repetitions]    ; 3C8E ↑Я
    ADDK 1                    ; 3C90 +К
    ST [format_repeat_count]  ; 3C91 ↑Я
    DISPATCH $38              ; 3C93 ПК
    .byte lo(prepare_line_output) ; 3C95 dispatch offset

; In inspect-inner the four bytes at the stack top are 01 25 00 E2.
; The old link at $00E4 is $00B8. Only after DISPLAY does the caller
; replace it with $0125, where it has stored a cleared argument.
; Entry · Selector nine at $39B7 supplies ACC zero. Pop the actual address into seven and the formal into five, advancing pointer zero by four. Skip the formal tag and control, then write the actual high byte first through five. $282D restores five to the first byte written. Page and ACC return to zero. A0–A2, A7 and B0 are scratch. Rejoin precedence dispatch at $3C02.
;   In a-calls-two, X then Y reach $3B9A. This routine binds Y first,
;   popping its actual address and then the formal tag before X.
bind_formal_address:
    ADDI pointer_7_high       ; 3C96 +С
    CALL pop_pair             ; 3C98 ПВ
    ADDI pointer_5_high       ; 3C9A +С
    CALL pop_pair             ; 3C9C ПВ
    ADDI (5 << 4) | 2         ; 3C9E +С
    CALL advance_pointer_by_digit ; 3CA0 ПВ
    ADDI (7 << 4) | 5         ; 3CA2 +С
    CALL store_pair_indirect  ; 3CA4 ПВ · rt-forward links Y to X, then X leads to A.
    JMP route_operand_precedence ; 3CA6 БП

fetch_pair_66_into_control_flags:
    CALL pop_stack_byte       ; 3CA8 ПВ
    ST [control_flags]        ; 3CAA ↑Я
    ADDI (3 << 4) | 7         ; 3CAC +С
    CALL copy_pointer         ; 3CAE ПВ
    ADDI (8 << 4) | 3         ; 3CB0 +С
    CALL copy_pointer         ; 3CB2 ПВ
    CALL extract_selector_count ; 3CB4 ПВ
    CALL decode_dimension     ; 3CB6 ПВ
    CALL pop_pointer_four     ; 3CB8 ПВ
    ADDI $C4                  ; 3CBA +С
    CALL store_pair_indirect  ; 3CBC ПВ · tag+5 receives the element count (six in f-array-order)
    ADDI (7 << 4) | 3         ; 3CBE +С
    CALL copy_pointer         ; 3CC0 ПВ
    JMP route_fortran_expression ; 3CC2 БП

advance_fortran_selector:
    ADDK 1                    ; 3CC4 +К

select_fortran_stack_action:
    DISPATCH $3F              ; 3CC5 ПК
    .byte lo(pop_stack_pointer) ; 3CC7 dispatch offset
    .byte lo(save_expression_operands) ; 3CC8 dispatch offset

; Dispatch $39B7 index $0E
adjust_expression_workspace:
    CALL check_numeric_output_mode ; 3CC9 ПВ
    ADD [expression_bit_five] ; 3CCB +Я
    SUBK 1                    ; 3CCD −К
    BW2 check_fortran_expression_flags ; 3CCE УП2

advance_expression_selector:
    ADDK 1                    ; 3CD0 +К

route_fortran_expression:
    DISPATCH $39              ; 3CD1 ПК
    .byte lo(dispatch_expression_selector) ; 3CD3 dispatch offset
    .byte lo(restore_stacked_operator) ; 3CD4 dispatch offset

check_fortran_expression_flags:
    ADD [expression_flags]    ; 3CD5 +Я
    XORI $00                  ; 3CD7 ДС
    BW1 route_stacked_mode    ; 3CD9 УП1

route_fortran_pointer:
    DISPATCH $36              ; 3CDB ПК
    .byte lo(advance_pointer_two_by_three) ; 3CDD dispatch offset

test_expression_flags:
    ADD [expression_flags]    ; 3CDE +Я
    SUBK 1                    ; 3CE0 −К
    BW2 .begin_pop_pointer_four ; 3CE1 УП2
    CALL begin_advance_stack_pointer ; 3CE3 ПВ
    JMP route_fortran_expression ; 3CE5 БП

.begin_pop_pointer_four:
    CALL pop_pointer_four     ; 3CE7 ПВ
    ADDI $6A                  ; 3CE9 +С
    CALL pop_pair             ; 3CEB ПВ
    CALL pop_stack_byte       ; 3CED ПВ
    ST A5                     ; 3CEF ↑А
    ADDI $23                  ; 3CF0 +С
    CALL advance_pointer_by_digit ; 3CF2 ПВ
    ADDI $06                  ; 3CF4 +С
    CALL retreat_pointer_by_digit ; 3CF6 ПВ
    ADD A5                    ; 3CF8 +А
    CALL push_byte            ; 3CF9 ПВ
    DISPATCH $38              ; 3CFB ПК
    .byte lo(store_expression_flag_a) ; 3CFD dispatch offset
    .byte $38, $38            ; 3CFE unclassified
