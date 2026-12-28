; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Token translation, quoted strings and program emission
; ======================================================

; Focus · Grammar records · Split class and payload, saving a retry offset in B4.
.org $2A00

; The caller at $2C9A writes at $012D in quote-limit, then retreats
; to $012C. Both addresses are on page one. The second comparison
; falls through at $2A0D. The different-page error at $2A04 is unvisited.
; Contract · ACC zero. Compare descending BD:A7 against growing BB:A2. A lower page or, on equal pages, a lower offset calls cleanup. Equality returns with W2 set and ACC zero. Preserve both cursors. The four callers include a check after destination growth at $3511.
compare_cursor_and_destination:
    ADD cursor_page           ; 2A00 +В
    SUB destination_page      ; 2A01 −В
    BW2 .compare_pages        ; 2A02 УП2
    CALL compiler_cleanup     ; 2A04 ПВ ?

.compare_pages:
    ADD cursor_page           ; 2A06 +В
    SUB destination_page      ; 2A07 −В
; $2A02 already excluded a lower cursor page. Subtracting one again
; now distinguishes strictly higher from equal pages.
    SUBK 1                    ; 2A08 −К
    BW2 .done                 ; 2A09 УП2
    ADD cursor_offset         ; 2A0B +А
    SUB destination_offset    ; 2A0C −А
    BW2 .done                 ; 2A0D УП2
    CALL compiler_cleanup     ; 2A0F ПВ · p7-1932

.done:
    RET                       ; 2A11 ВВ

; Borrow A1 for one editor read. Save the updated offset before restoring A1.
read_editor_preserving_a1:
    ADD A1                    ; 2A12 +А
    ST [saved_editor_a1]      ; 2A13 ↑Я
    ADD [editor_offset]       ; 2A15 +Я
    ST A1                     ; 2A17 ↑А

; observed · Read the editor byte and switch A1 to the saved grammar offset
enter_grammar_lookup:
    CALL read_editor_byte_and_step ; 2A18 ПВ
    ADD A1                    ; 2A1A +А
    ST [editor_offset]        ; 2A1B ↑Я
    ADD [saved_editor_a1]     ; 2A1D +Я
    ST A1                     ; 2A1F ↑А

; observed · Bias the page selector by $F2 before dispatch
; Subtract the first page code modulo 256. A0 is the offset within the selected page.
; Contract · Put ACC.low in A4.high and add the page bias $F2 to RAM[$37]. Slots $2A27–$2A2D select readers by index. A0 supplies the offset. Compare the trainer’s zero-based page at $1647.
dispatch_grammar_page:
    ST.H A4                   ; 2A20 ↑СА
    ADD [grammar_page_code]   ; 2A21 +Я
    ADDI grammar_page_bias    ; 2A23 +С
    DISPATCH $2A              ; 2A25 ПК
    .byte lo(select_grammar_table_0) ; 2A27 dispatch offset
    .byte lo(select_grammar_table_1) ; 2A28 dispatch offset
    .byte lo(select_grammar_table_2) ; 2A29 dispatch offset
    .byte lo(select_grammar_table_3) ; 2A2A dispatch offset
    .byte lo(select_grammar_table_4) ; 2A2B dispatch offset
    .byte lo(select_grammar_table_5) ; 2A2C dispatch offset
    .byte lo(select_power_grammar) ; 2A2D dispatch offset

; observed · Fetch grammar table 0 and pass the result to BE
select_grammar_table_0:
    CALL read_grammar_table_0 ; 2A2E ПВ
    JMP accept_grammar_byte   ; 2A30 БП

; observed · Fetch grammar table 1 and pass the result to BE
select_grammar_table_1:
    CALL read_grammar_table_1 ; 2A32 ПВ
    JMP accept_grammar_byte   ; 2A34 БП

; observed · Fetch grammar table 2 and pass the result to BE
select_grammar_table_2:
    CALL read_grammar_table_2 ; 2A36 ПВ
    JMP accept_grammar_byte   ; 2A38 БП

; observed · Fetch grammar table 3 and pass the result to BE
select_grammar_table_3:
    CALL read_grammar_table_3 ; 2A3A ПВ
    JMP accept_grammar_byte   ; 2A3C БП

; observed · Fetch grammar table 6 and pass the result to BE
select_power_grammar:
    CALL read_power_grammar   ; 2A3E ПВ
    JMP accept_grammar_byte   ; 2A40 БП

; observed · Fetch grammar table 4 and pass the result to BE
select_grammar_table_4:
    CALL read_grammar_table_4 ; 2A42 ПВ
    JMP accept_grammar_byte   ; 2A44 БП

; observed · Fetch grammar table 5 and pass the result to BE
select_grammar_table_5:
    CALL read_grammar_table_5 ; 2A46 ПВ

; A0 advances past the fetched byte. On a new record, split the class
; from the low six bits. B4 saves a restart position for the next attempt.
.scope
.reg grammar_byte, BE
.reg remaining, B9
.reg record_class, B3
.reg restart_offset, B4
.equ payload_mask, $3F
.equ class_mask, $C0
; Contract · Save ACC in BE and advance A0. grammar_state determines how the class and payload bits are interpreted.
accept_grammar_byte:
    ST grammar_byte           ; 2A48 ↑В
    ADD A0                    ; 2A49 +А
    ADDK.ST 1                 ; 2A4A +К↑
    ADD [grammar_state]       ; 2A4B +Я
    SUBK 1                    ; 2A4D −К
    BW2 .decrement_count      ; 2A4E УП2
    ST B2                     ; 2A50 ↑В
    ADD grammar_byte          ; 2A51 +В
    ANDI payload_mask         ; 2A52 ∧
    ST remaining              ; 2A54 ↑В
    ADD grammar_byte          ; 2A55 +В
    ANDI class_mask           ; 2A56 ∧
    ST record_class           ; 2A58 ↑В
    ADD remaining             ; 2A59 +В
    SUBK.ST 1                 ; 2A5A −К↑
    SUB remaining             ; 2A5B −В
    BW2 .retry_route_grammar_class ; 2A5C УП2
    ADD A0                    ; 2A5E +А
    ADD remaining             ; 2A5F +В
    ST restart_offset         ; 2A60 ↑В
    ADDK 1                    ; 2A61 +К
    ST [grammar_state]        ; 2A62 ↑Я
    SUBK 1                    ; 2A64 −К
    ADD record_class          ; 2A65 +В
    BW2 dispatch_grammar_page ; 2A66 УП2
    ADDK 2                    ; 2A68 +К
    JMP dispatch_grammar_page ; 2A69 БП

.retry_route_grammar_class:
    CALL route_grammar_class  ; 2A6B ПВ
    JMP dispatch_grammar_page ; 2A6D БП

.decrement_count:
    ADD remaining             ; 2A6F +В
    SUBK.ST 1                 ; 2A70 −К↑
    SUB.H A4                  ; 2A71 −СА
    BW2 .check_grammar_state  ; 2A72 УП2
    ADD.H A4                  ; 2A74 +СА
    SUBK 2                    ; 2A75 −К
    BNW1 .save_grammar_offset ; 2A76 УП0
    ADD grammar_byte          ; 2A78 +В
    ST [position_page]        ; 2A79 ↑Я
    ADDK 1                    ; 2A7B +К
    JMP dispatch_grammar_page ; 2A7C БП

.save_grammar_offset:
    ADD grammar_byte          ; 2A7E +В
    ST [grammar_offset]       ; 2A7F ↑Я
    SUB remaining             ; 2A81 −В
    BW2 .retry_route_grammar_class ; 2A82 УП2
    JMP dispatch_grammar_page ; 2A84 БП

.check_grammar_state:
    SUB.L A4                  ; 2A86 −МА
    BW1 .isolate_top_bit      ; 2A87 УП1
    ADD.L A4                  ; 2A89 +МА
    ADDK 1                    ; 2A8A +К
    BW1 .advance_grammar_state ; 2A8B УП1
    ST.L A4                   ; 2A8D ↑МА
    ADD [$56]                 ; 2A8E +Я
    SUBK 1                    ; 2A90 −К
    BW2 .skip_record_payload ; 2A91 УП2
    CALL emit_pending_program_byte      ; 2A93 ПВ
    SUB remaining             ; 2A95 −В
    BW2 .route_grammar_class  ; 2A96 УП2
    JMP dispatch_grammar_page ; 2A98 БП

.skip_record_payload:
    CALL retreat_program_by_length      ; 2A9A ПВ
    SUB remaining             ; 2A9C −В
    BW2 .route_grammar_class  ; 2A9D УП2
    JMP dispatch_grammar_page ; 2A9F БП

.advance_grammar_state:
    ST.L A4                   ; 2AA1 ↑МА
    CALL compare_grammar_positions ; 2AA2 ПВ
    JMP dispatch_grammar_page ; 2AA4 БП

.isolate_top_bit:
    ADD grammar_byte          ; 2AA6 +В
    ANDI sign_bit             ; 2AA7 ∧
    ST B7                     ; 2AA9 ↑В
    SUB B7                    ; 2AAA −В
    BW2 .strip_high_bit       ; 2AAB УП2
    CALL split_translation_payload ; 2AAD ПВ
    ADD [operator_mode]       ; 2AAF +Я
    XORI $01                  ; 2AB1 ДС
    BNW1 .check_remaining     ; 2AB3 УП0
    ADD A5                    ; 2AB5 +А
    XORI $1F                  ; 2AB6 ДС
    BNW1 finish_token_translation ; 2AB8 УП0
    BANK                      ; 2ABA УСП
    CALL next_program_position ; 2ABB ПВ
    CALL restore_translation_registers ; 2ABD ПВ
    RET                       ; 2ABF ВВ

.check_remaining:
    SUB remaining             ; 2AC0 −В
    BW2 .route_grammar_class  ; 2AC1 УП2
    JMP dispatch_grammar_page ; 2AC3 БП

.strip_high_bit:
    ADD A5                    ; 2AC5 +А
    ST [translation_argument] ; 2AC6 ↑Я
    ADD A5                    ; 2AC8 +А
    ANDI magnitude_mask       ; 2AC9 ∧
    ST A5                     ; 2ACB ↑А
    ADD grammar_byte          ; 2ACC +В
    SUB A5                    ; 2ACD −А
    SUBK 1                    ; 2ACE −К
    BW2 .check_grammar_match  ; 2ACF УП2
    ADDK 1                    ; 2AD1 +К
    ST B2                     ; 2AD2 ↑В
    CALL set_statement_marker ; 2AD3 ПВ
    ST.L A3                   ; 2AD5 ↑МА
    SUB remaining             ; 2AD6 −В
    BW2 .resume_route_grammar_class ; 2AD7 УП2
    JMP read_editor_preserving_a1 ; 2AD9 БП

.resume_route_grammar_class:
    CALL route_grammar_class  ; 2ADB ПВ
    JMP read_editor_preserving_a1 ; 2ADD БП

.route_grammar_class:
    CALL route_grammar_class  ; 2ADF ПВ
    JMP dispatch_grammar_page ; 2AE1 БП

.check_grammar_match:
    SUB B2                    ; 2AE3 −В
    BW2 .restart_lookup       ; 2AE4 УП2
    SUB.L A3                  ; 2AE6 −МА · p7-37
    BW1 finish_token_translation ; 2AE7 УП1 · p7-37
    ST.L A3                   ; 2AE9 ↑МА · p7-365
    CALL load_grammar_position ; 2AEA ПВ · p7-365
    JMP dispatch_grammar_page ; 2AEC БП · p7-365

.restart_lookup:
    ADD restart_offset        ; 2AEE +В
    ST A0                     ; 2AEF ↑А
    ST [grammar_state]        ; 2AF0 ↑Я
    JMP dispatch_grammar_page ; 2AF2 БП

.endscope

; Contract · Enter tape write selection and finish the transfer before processing editor control.
begin_select_tape_write:
    CALL select_tape_write    ; 2AF4 ПВ
    CALL return_after_transfer ; 2AF6 ПВ
    SUBK 1                    ; 2AF8 −К
    ST A1                     ; 2AF9 ↑А
    CALL write_editor_code_1f ; 2AFA ПВ
    RET                       ; 2AFC ВВ

finish_token_translation:
    BANK                      ; 2AFD УСП · p7-37
    CALL finish_input_translation ; 2AFE ПВ · p7-37

; Focus · Translation payload · Test bit 6 before interpreting the low six bits.
.org $2B00

; BE bit 6 chooses the treatment of the low six bits. Save that bit
; in B7 before changing BE. A4.low accompanies the translation byte.
split_translation_payload:
    ADD BE                    ; 2B00 +В
    ANDI $40                  ; 2B01 ∧
    ST B7                     ; 2B03 ↑В
    SUB B7                    ; 2B04 −В
    BW2 .mask_descriptor      ; 2B05 УП2
    ADD BE                    ; 2B07 +В
    ANDI $3F                  ; 2B08 ∧
    ST [translation_byte]     ; 2B0A ↑Я
    SUBK 1                    ; 2B0C −К
    ST.L A4                   ; 2B0D ↑МА
    RET                       ; 2B0E ВВ

.mask_descriptor:
    ADD BE                    ; 2B0F +В
    ANDI $3F                  ; 2B10 ∧
    ST BE                     ; 2B12 ↑В
    ADD BE                    ; 2B13 +В
    SUBK 2                    ; 2B14 −К
    BW2 .dispatch_action      ; 2B15 УП2
    ADDK 1                    ; 2B17 +К
    ST.L A4                   ; 2B18 ↑МА
    ADD BE                    ; 2B19 +В
    ST [translation_byte]     ; 2B1A ↑Я
    RET                       ; 2B1C ВВ

; BE holds an action in 2..63. Subtract the two reserved values to
; index the inline offsets at $2B21. DISPATCH clears ACC on entry.
.dispatch_action:
    ADD BE                    ; 2B1D +В
    SUBK 2                    ; 2B1E −К
    DISPATCH $2B              ; 2B1F ПК
    .byte lo(grammar_store_cursor_page) ; 2B21 dispatch offset
    .byte lo(grammar_emit_token) ; 2B22 dispatch offset
    .byte lo(fetch_translation_argument) ; 2B23 dispatch offset
    .byte lo(grammar_store_low_digit) ; 2B24 dispatch offset
    .byte lo(remember_translation_byte) ; 2B25 dispatch offset
    .byte $5F                 ; 2B26 unclassified
    .byte lo(route_selector_five) ; 2B27 dispatch offset
    .byte lo(route_selector_six) ; 2B28 dispatch offset
    .byte lo(route_selector_seven) ; 2B29 dispatch offset
    .byte lo(check_operator_flag) ; 2B2A dispatch offset
    .byte lo(route_selector_nine) ; 2B2B dispatch offset
    .byte lo(route_selector_ten) ; 2B2C dispatch offset
    .byte $74                 ; 2B2D unclassified
    .byte lo(route_selector_twelve) ; 2B2E dispatch offset
    .byte lo(route_selector_thirteen) ; 2B2F dispatch offset
    .byte lo(route_selector_fourteen) ; 2B30 dispatch offset
    .byte lo(route_selector_fifteen) ; 2B31 dispatch offset
    .byte lo(begin_translation_save) ; 2B32 dispatch offset
    .byte lo(check_translation_argument) ; 2B33 dispatch offset
    .byte lo(set_argument_pending) ; 2B34 dispatch offset
    .byte lo(check_end_marker_one) ; 2B35 dispatch offset
    .byte lo(select_indexed_token) ; 2B36 dispatch offset
    .byte lo(grammar_add_line_marker) ; 2B37 dispatch offset
    .byte lo(grammar_set_high_digit) ; 2B38 dispatch offset
    .byte lo(grammar_add_saved_start) ; 2B39 dispatch offset
    .byte lo(grammar_add_saved_digit) ; 2B3A dispatch offset
    .byte lo(grammar_advance_position) ; 2B3B dispatch offset
    .byte lo(grammar_add_workspace_byte) ; 2B3C dispatch offset
    .byte lo(check_token_count) ; 2B3D dispatch offset
    .byte lo(check_argument_one) ; 2B3E dispatch offset
    .byte lo(commit_selector) ; 2B3F dispatch offset
    .byte lo(check_translation_cursor) ; 2B40 dispatch offset
    .byte lo(route_argument_class) ; 2B41 dispatch offset
    .byte lo(route_end_marker) ; 2B42 dispatch offset
    .byte lo(grammar_select_operator_three) ; 2B43 dispatch offset
    .byte lo(route_argument) ; 2B44 dispatch offset
    .byte lo(translate_string_literal) ; 2B45 dispatch offset
    .byte lo(enable_operator_mode) ; 2B46 dispatch offset
    .byte lo(check_argument_three) ; 2B47 dispatch offset
    .byte lo(parse_slash)     ; 2B48 dispatch offset
    .byte lo(parse_asterisk)  ; 2B49 dispatch offset
    .byte lo(parse_minus)     ; 2B4A dispatch offset
    .byte lo(parse_plus)      ; 2B4B dispatch offset
    .byte lo(grammar_select_operator_one) ; 2B4C dispatch offset
    .byte lo(emit_delimiter_pair) ; 2B4D dispatch offset
    .byte lo(check_end_marker_two) ; 2B4E dispatch offset
    .byte lo(enable_operator_flag) ; 2B4F dispatch offset

; Dispatch $2B1F index $00
grammar_store_cursor_page:
    CALL save_cursor_in_translation_buffer ; 2B50 ПВ
    RET                       ; 2B52 ВВ

; Dispatch $2B1F index $01
grammar_emit_token:
    CALL store_token_and_retreat ; 2B53 ПВ
    RET                       ; 2B55 ВВ

; Contract · Fetch the argument through the grammar dispatch trampoline.
fetch_translation_argument:
    CALL load_translation_argument ; 2B56 ПВ
    RET                       ; 2B58 ВВ

; Dispatch $2B1F index $03
grammar_store_low_digit:
    CALL advance_translation_cursor ; 2B59 ПВ
    RET                       ; 2B5B ВВ

; Contract · Save the translated byte through the grammar trampoline.
remember_translation_byte:
    CALL save_translation_byte ; 2B5C ПВ
    RET                       ; 2B5E ВВ
    .byte $0C, $7D, $3B       ; 2B5F unclassified

; Contract · Select action five and return to the grammar dispatcher.
route_selector_five:
    CALL select_translation_5 ; 2B62 ПВ
    RET                       ; 2B64 ВВ

; Contract · Select action six and return to the grammar dispatcher.
route_selector_six:
    CALL select_translation_6 ; 2B65 ПВ
    RET                       ; 2B67 ВВ

; Contract · Select action seven and return to the grammar dispatcher.
route_selector_seven:
    CALL select_translation_7 ; 2B68 ПВ
    RET                       ; 2B6A ВВ

; Contract · Test the pending operator flag without emitting another token.
check_operator_flag:
    CALL compare_operator_flag_with_1 ; 2B6B ПВ
    RET                       ; 2B6D ВВ

; Dispatch $2B1F index $0A
route_selector_nine:
    CALL select_translation_9 ; 2B6E ПВ
    RET                       ; 2B70 ВВ

; Contract · Select action ten and return through the common grammar table.
route_selector_ten:
    CALL select_translation_10 ; 2B71 ПВ
    RET                       ; 2B73 ВВ
    .byte $0C, $77, $3B       ; 2B74 unclassified

; Contract · Select action twelve through the shared increment ladder.
route_selector_twelve:
    CALL select_translation_12 ; 2B77 ПВ
    RET                       ; 2B79 ВВ

; Contract · Select action thirteen through the shared increment ladder.
route_selector_thirteen:
    CALL select_translation_13 ; 2B7A ПВ
    RET                       ; 2B7C ВВ

; Contract · Select action fourteen through the shared increment ladder.
route_selector_fourteen:
    CALL select_translation_14 ; 2B7D ПВ
    RET                       ; 2B7F ВВ

; Dispatch $2B1F index $10
route_selector_fifteen:
    CALL select_translation_15 ; 2B80 ПВ
    RET                       ; 2B82 ВВ

; Contract · Save A5 through the grammar dispatch trampoline.
begin_translation_save:
    CALL save_translation_a5  ; 2B83 ПВ
    RET                       ; 2B85 ВВ

; Contract · Test the translation argument at the grammar boundary.
check_translation_argument:
    CALL select_argument_nibble ; 2B86 ПВ
    RET                       ; 2B88 ВВ

; Contract · Mark an argument pending before the next grammar action.
set_argument_pending:
    CALL start_argument_digits ; 2B89 ПВ
    RET                       ; 2B8B ВВ

; Contract · Check the first marker state before advancing the program.
check_end_marker_one:
    CALL compare_end_marker_with_1 ; 2B8C ПВ
    RET                       ; 2B8E ВВ

; Dispatch $2B1F index $15
select_indexed_token:
    CALL select_token_from_index ; 2B8F ПВ
    RET                       ; 2B91 ВВ

; Dispatch $2B1F index $16
grammar_add_line_marker:
    CALL add_translation_argument ; 2B92 ПВ
    RET                       ; 2B94 ВВ

; Dispatch $2B1F index $17
grammar_set_high_digit:
    CALL restore_format_nibble ; 2B95 ПВ
    RET                       ; 2B97 ВВ

; Dispatch $2B1F index $18
grammar_add_saved_start:
    CALL translation_add_saved_start ; 2B98 ПВ
    RET                       ; 2B9A ВВ

; Dispatch $2B1F index $19
grammar_add_saved_digit:
    CALL read_format_nibble   ; 2B9B ПВ
    RET                       ; 2B9D ВВ

; Dispatch $2B1F index $1A
grammar_advance_position:
    CALL translation_next_program_position ; 2B9E ПВ
    RET                       ; 2BA0 ВВ

; Dispatch $2B1F index $1B
grammar_add_workspace_byte:
    CALL check_operator_format ; 2BA1 ПВ
    RET                       ; 2BA3 ВВ

; Contract · Check the token count at the grammar boundary.
check_token_count:
    CALL test_translation_count ; 2BA4 ПВ
    RET                       ; 2BA6 ВВ

; Contract · Test the first argument state before consuming more input.
check_argument_one:
    CALL test_first_digit_stage ; 2BA7 ПВ
    RET                       ; 2BA9 ВВ

; Contract · Commit the action selector chosen by the grammar.
commit_selector:
    CALL store_selector       ; 2BAA ПВ
    RET                       ; 2BAC ВВ

; Dispatch $2B1F index $1F
check_translation_cursor:
    CALL check_cursor_wrap    ; 2BAD ПВ
    RET                       ; 2BAF ВВ

; Dispatch $2B1F index $20
route_argument_class:
    CALL dispatch_argument_class ; 2BB0 ПВ
    RET                       ; 2BB2 ВВ

; Contract · Route the pending end marker through the grammar handler.
route_end_marker:
    CALL dispatch_by_end_marker ; 2BB3 ПВ
    RET                       ; 2BB5 ВВ

; Dispatch $2B1F index $22
grammar_select_operator_three:
    CALL select_operator_class ; 2BB6 ПВ
    RET                       ; 2BB8 ВВ

; Contract · Route an argument through the translation handler.
route_argument:
    CALL dispatch_by_bf       ; 2BB9 ПВ
    RET                       ; 2BBB ВВ

; Contract · Copy literal text through the string handler. See manual-strings.
translate_string_literal:
    CALL copy_quoted_characters ; 2BBC ПВ
    RET                       ; 2BBE ВВ

; Contract · Enable operator processing for the following grammar action.
enable_operator_mode:
    CALL set_operator_mode    ; 2BBF ПВ
    RET                       ; 2BC1 ВВ

; Contract · Test for the third argument state.
check_argument_three:
    CALL test_third_digit_stage ; 2BC2 ПВ
    RET                       ; 2BC4 ВВ

; observed · Dispatch from $2B1F selects the quotient
parse_slash:
    CALL quotient_selector    ; 2BC5 ПВ
    RET                       ; 2BC7 ВВ

; observed · Dispatch from $2B1F selects the product
parse_asterisk:
    CALL product_selector     ; 2BC8 ПВ
    RET                       ; 2BCA ВВ

; observed · Dispatch from $2B1F selects subtraction
parse_minus:
    CALL minus_selector       ; 2BCB ПВ
    RET                       ; 2BCD ВВ

; observed · Dispatch from $2B1F selects addition
parse_plus:
    CALL plus_selector        ; 2BCE ПВ
    RET                       ; 2BD0 ВВ

; Contract · Send the delimiter pair through the program writer.
emit_delimiter_pair:
    CALL encode_delimiters    ; 2BD1 ПВ
    RET                       ; 2BD3 ВВ

; Contract · Check the second marker state before advancing.
check_end_marker_two:
    CALL compare_end_marker_with_02 ; 2BD4 ПВ
    RET                       ; 2BD6 ВВ

; Contract · Set the operator flag at a grammar boundary.
enable_operator_flag:
    CALL load_1_into_operator_flag ; 2BD7 ПВ
    RET                       ; 2BD9 ВВ

; Dispatch $2B1F index $2B
grammar_select_operator_one:
    CALL bias_operator_selector ; 2BDA ПВ
    RET                       ; 2BDC ВВ

; Contract · Save the current position for a later translation restart.
translation_save_work_position:
    BANK                      ; 2BDD УСП
    CALL save_work_position   ; 2BDE ПВ
    ADD A1                    ; 2BE0 +А
    ST [workspace_offset]     ; 2BE1 ↑Я
    CALL test_a3_high         ; 2BE3 ПВ
    RET                       ; 2BE5 ВВ

; Contract · With ACC zero select the other bank and store A5 at $0100 + A1 via $0A00. Decrement A1 modulo 256. Return ACC zero, W2 clear on wrap. In quote-limit $04D6 and $04E2 write the arrow through this entry.
write_editor_byte_and_step:
    BANK                      ; 2BE6 УСП
    CALL write_editor_byte    ; 2BE7 ПВ
    JMP retreat_editor_offset ; 2BE9 БП

; observed · Read from page one and decrement A1
; Contract · Read the editor character at A1 into A5 through the other bank and decrement A1 after the read.
read_editor_byte_and_step:
.scope
.reg editor_offset, A1
    BANK                      ; 2BEB УСП
    CALL read_editor_byte     ; 2BEC ПВ

retreat_editor_offset:
    ADD editor_offset         ; 2BEE +А
    SUBK.ST 1                 ; 2BEF −К↑
    RET                       ; 2BF0 ВВ
.endscope

; Contract · Keep the top bit of B3. Its meaning depends on the active record.
check_record_high_bit:
    ADD B3                    ; 2BF1 +В
    ANDI sign_bit             ; 2BF2 ∧
    BW1 store_workspace_byte_with_20 ; 2BF4 УП1

; observed · Add selector thirteen on the COS probe
select_cosine:
    ADDI $0D                  ; 2BF6 +С

; Contract · Include $20 in the workspace byte on this path.
store_workspace_byte_with_20:
    ADDI $20                  ; 2BF8 +С
    CALL store_workspace_byte ; 2BFA ПВ

; observed · Return the bit selected by mask $40
; Contract · With ACC zero, isolate bit six of B3. W1 reports whether the masked value is zero.
test_translation_class_bit:
    ADD B3                    ; 2BFC +В
    ANDI $40                  ; 2BFD ∧
    RET                       ; 2BFF ВВ

; Focus · Stored program · Follow the write at $2C2B down from the top of RAM.
.org $2C00

; Contract · Save the cursor so the translator can resume from this position.
save_cursor_in_translation_buffer:
    PAGE                      ; 2C00 УСМ
    ADD BD                    ; 2C01 +В
    ST [A6]                   ; 2C02 ↑(А)
    ADD A6                    ; 2C03 +А
    SUBK.ST 1                 ; 2C04 −К↑
    ADD A7                    ; 2C05 +А
    ST [A6]                   ; 2C06 ↑(А)
    ADD A6                    ; 2C07 +А
    SUBK.ST 1                 ; 2C08 −К↑
    RET                       ; 2C09 ВВ

; Contract · Select the terminator path by marker state. See the adjacent token ladder.
dispatch_by_end_marker:
    ADD [end_marker]          ; 2C0A +Я
    DISPATCH $2C              ; 2C0C ПК
    .byte lo(select_token_1d) ; 2C0E dispatch offset
    .byte lo(emit_token_0f)   ; 2C0F dispatch offset
    .byte lo(emit_token_0e) ; 2C10 dispatch offset
    .byte lo(emit_token_0d)   ; 2C11 dispatch offset
    .byte lo(emit_token_0c)  ; 2C12 dispatch offset

; Dispatch $2C0C index $01
emit_token_0f:
    ADDK 1                    ; 2C13 +К

; Contract · Emit token $0E when entered with zero ACC. Fall through two increments.
emit_token_0e:
    ADDK 1                    ; 2C14 +К

; Dispatch $2C0C index $03
emit_token_0d:
    ADDK 1                    ; 2C15 +К

; Contract · Emit token $0C with zero ACC. Earlier entries add their bias before this point.
emit_token_0c:
    ADDI $0C                  ; 2C16 +С
    ST B5                     ; 2C18 ↑В
    BANK                      ; 2C19 УСП
    CALL next_program_position ; 2C1A ПВ
    ST [end_marker]           ; 2C1C ↑Я
    JMP store_token_and_retreat ; 2C1E БП

; Dispatch $2C0C index $00
select_token_1d:
    ADDI $1D                  ; 2C20 +С
    JMP write_translation_byte ; 2C22 БП

; Contract · Pass the pending byte in BE through the boundary check and descending store.
emit_pending_program_byte:
    ADD BE                    ; 2C24 +В

write_translation_byte:
    ST B5                     ; 2C25 ↑В

; observed · Check the destination, write B5 at BD:A7 and retreat. In 9+3 the first bytes are $29 $14 $23.
; Later stores can replace provisional bytes. For А00, $13 becomes $B0.
; А01 and А10 change this byte and the corresponding $70 print reference.
; Contract · With ACC zero check BD:A7 against BB:A2, write B5 and retreat the cursor through the other bank. Equality permits the store here. Compare trainer $21EB, where equality after advancing reports RECALL. On П7 with 4 KiB, $0FFE distinguishes + ($14), − ($15), × ($16) and / ($17).
store_token_and_retreat:
    CALL compare_cursor_and_destination ; 2C26 ПВ
    ADD cursor_page           ; 2C28 +В
    PAGE                      ; 2C29 УСМ
    ADD translation_token     ; 2C2A +В
    ST [cursor_offset]        ; 2C2B ↑(А)
    BANK                      ; 2C2C УСП
    CALL retreat_program_cursor ; 2C2D ПВ
    RET                       ; 2C2F ВВ

; Contract · Subtract BE from the program cursor. Borrow retreats the page in BD.
retreat_program_by_length:
    ADD BE                    ; 2C30 +В
    ST B7                     ; 2C31 ↑В
    ADD A7                    ; 2C32 +А
    SUB B7                    ; 2C33 −В
    ST A7                     ; 2C34 ↑А
    BW2 .adjust_operand_page  ; 2C35 УП2
    SUBK 1                    ; 2C37 −К

.adjust_operand_page:
    ADD BD                    ; 2C38 +В
    ST BD                     ; 2C39 ↑В
    RET                       ; 2C3A ВВ

; Contract · Load the current grammar argument for the next action.
load_translation_argument:
    ADD [translation_argument] ; 2C3B +Я
    ST A1                     ; 2C3D ↑А
    ADDK 2                    ; 2C3E +К
    ST.H A1                   ; 2C3F ↑СА

; Contract · Derive a token from the index before issuing the program write.
select_token_from_index:
    ADD A1                    ; 2C40 +А
    ST B5                     ; 2C41 ↑В
    RET                       ; 2C42 ВВ

; Entry · The closing quote reaches this check with ACC zero. $23C7 checks for an empty field. On return save the updated input offset from A1, then advance the translation cursor.
finish_quoted_text:
    CALL check_next_offset    ; 2C43 ПВ
    ADD A1                    ; 2C45 +А
    ST [editor_offset]        ; 2C46 ↑Я

; Contract · Update only the low half of the packed A3 field.
advance_translation_cursor:
    ST.L A3                   ; 2C48 ↑МА
    ADD A6                    ; 2C49 +А
    ADDK.ST 1                 ; 2C4A +К↑
    ADD A2                    ; 2C4B +А
    ST B7                     ; 2C4C ↑В
    PAGE                      ; 2C4D УСМ
    ADD [A6]                  ; 2C4E +(А)
    ST A2                     ; 2C4F ↑А
    ST [A6]                   ; 2C50 ↑(А)
    ADD A6                    ; 2C51 +А
    ADDK.ST 1                 ; 2C52 +К↑
    PAGE                      ; 2C53 УСМ
    ADD [A6]                  ; 2C54 +(А)
    ST [indirect_page]        ; 2C55 ↑Я
    ST [A6]                   ; 2C57 ↑(А)
    ADD.L A3                  ; 2C58 +МА
    SUBK 1                    ; 2C59 −К
    BW2 .use_indirect_page    ; 2C5A УП2
    ADD A2                    ; 2C5C +А
    SUB A7                    ; 2C5D −А
    SUBK 1                    ; 2C5E −К
    ST [translation_byte]     ; 2C5F ↑Я

.use_indirect_page:
    ADD [indirect_page]       ; 2C61 +Я
    PAGE                      ; 2C63 УСМ
    ADD [translation_byte]    ; 2C64 +Я
    ST [A2]                   ; 2C66 ↑(А)
    ST.L A3                   ; 2C67 ↑МА
    ADD B7                    ; 2C68 +В
    ST A2                     ; 2C69 ↑А
    RET                       ; 2C6A ВВ

; Contract · Latch B5 as the translation byte and clear the pending marker.
save_translation_byte:
    ADD B5                    ; 2C6B +В
    ST [translation_byte]     ; 2C6C ↑Я
    ST [end_marker]           ; 2C6E ↑Я
    ADDK 1                    ; 2C70 +К
    JMP advance_translation_cursor ; 2C71 БП

; Count the increments down to the shared selector write. Direct entries assume ACC zero.
; Contract · Select action fifteen from zero ACC. The ladder ends at $2C7E.
select_translation_15:
    ADDK 1                    ; 2C73 +К

; observed · Add fourteen through the selector ladder ending at $58
select_translation_14:
    ADDK 1                    ; 2C74 +К

; Contract · Select action thirteen from zero ACC. The ladder ends at $2C7E.
select_translation_13:
    ADDK 1                    ; 2C75 +К

; Contract · Select action twelve from zero ACC. The ladder ends at $2C7E.
select_translation_12:
    ADDK 1                    ; 2C76 +К

; Contract · Select action eleven from zero ACC. The ladder ends at $2C7E.
select_translation_11:
    ADDK 1                    ; 2C77 +К

; Contract · Select action ten from zero ACC. The ladder ends at $2C7E.
select_translation_10:
    ADDK 1                    ; 2C78 +К

; Contract · Select action nine from zero ACC. This entry adds two before fallthrough.
select_translation_9:
    ADDK 2                    ; 2C79 +К

; observed · Add seven before storing at $58
select_translation_7:
    ADDK 1                    ; 2C7A +К

; Contract · Select action six from zero ACC. The final increment contributes four.
select_translation_6:
    ADDK 1                    ; 2C7B +К

; observed · Add five before storing at $58
select_translation_5:
    ADDK 1                    ; 2C7C +К
    ADDK 4                    ; 2C7D +К
    ST [translation_selector] ; 2C7E ↑Я
    RET                       ; 2C80 ВВ

; Contract · A first-state end marker gates a call to next_program_position.
compare_end_marker_with_1:
    ADD [end_marker]          ; 2C81 +Я
    SUBK 1                    ; 2C83 −К
    BNW1 .done                ; 2C84 УП0
    BANK                      ; 2C86 УСП
    CALL next_program_position ; 2C87 ПВ
    ADD [end_marker]          ; 2C89 +Я
    DISPATCH $2C              ; 2C8B ПК
    .byte $94                 ; 2C8D unclassified
    .byte lo(select_translation_15) ; 2C8E dispatch offset
    .byte lo(select_translation_14) ; 2C8F dispatch offset
    .byte lo(select_translation_13) ; 2C90 dispatch offset
    .byte lo(select_translation_12) ; 2C91 dispatch offset
    .byte lo(select_translation_11) ; 2C92 dispatch offset
    .byte $94                 ; 2C93 unclassified

.done:
    RET                       ; 2C94 ВВ

; observed · Copy A5 into the descending program buffer until a closing quote. See ИСКРА in manual-strings.
; Contract · A5 supplies the next character and A1 follows the editor read. A closing quote ends the copy. Otherwise check the descending cursor, write through BD:A7, retreat and read the next byte. An absent quote in quote-limit reaches cleanup at $21D8 after 180 writes.
copy_quoted_characters:
    ADD quoted_character      ; 2C95 +А
    XORI '"'                  ; 2C96 ДС
    BW1 finish_quoted_text    ; 2C98 УП1
; In quote-limit the editor suppressed the closing quote. The read
; at $01EF finds the appended '='. The source at $01F5 starts 21
; bytes above the destination at $01E0. Both retreat by one, so
; the 22nd read repeats the first write. See firmware/capacity.md.
    CALL compare_cursor_and_destination ; 2C9A ПВ
    ADD cursor_page           ; 2C9C +В
    PAGE                      ; 2C9D УСМ
    ADD quoted_character      ; 2C9E +А
    ST [cursor_offset]        ; 2C9F ↑(А)
    BANK                      ; 2CA0 УСП
    CALL retreat_program_cursor ; 2CA1 ПВ
    ADD [editor_offset]       ; 2CA3 +Я
    ST A1                     ; 2CA5 ↑А
    CALL read_editor_byte_and_step ; 2CA6 ПВ
    ADD A1                    ; 2CA8 +А
    ST [editor_offset]        ; 2CA9 ↑Я
    JMP copy_quoted_characters ; 2CAB БП

; Contract · Check whether the digit collection stage in BF has reached three.
test_third_digit_stage:
    ADD BF                    ; 2CAD +В
    XORI $03                  ; 2CAE ДС
    BW1 .save_token_state     ; 2CB0 УП1
    BANK                      ; 2CB2 УСП
    CALL unpack_decimal_pair  ; 2CB3 ПВ
    ADD A1                    ; 2CB5 +А
    ST B5                     ; 2CB6 ↑В

.save_token_state:
    ST BF                     ; 2CB7 ↑В
    JMP store_token_and_retreat ; 2CB8 БП

; Contract · BF selects the stage at which to consume the next argument nibble.
select_argument_nibble:
    ADD BF                    ; 2CBA +В
    SUBK 1                    ; 2CBB −К
    BW2 .check_argument       ; 2CBC УП2
    ADD [translation_argument] ; 2CBE +Я
    ST.H A1                   ; 2CC0 ↑СА
    RET                       ; 2CC1 ВВ

.check_argument:
    ADD [translation_argument] ; 2CC2 +Я
    ST.L A1                   ; 2CC4 ↑МА
    BANK                      ; 2CC5 УСП
    CALL unpack_decimal_pair  ; 2CC6 ПВ
    ST BF                     ; 2CC8 ↑В
    RET                       ; 2CC9 ВВ

; Contract · Preserve the complete byte before extracting the low six bits of B2.
extract_grammar_count:
    ADD B2                    ; 2CCA +В
    ST B3                     ; 2CCB ↑В
    ADD B2                    ; 2CCC +В
    ANDI $3F                  ; 2CCD ∧
    ST B2                     ; 2CCF ↑В
    ST BF                     ; 2CD0 ↑В
    ST A2                     ; 2CD1 ↑А
    ADDK 1                    ; 2CD2 +К
    ST B4                     ; 2CD3 ↑В
    ADDK 1                    ; 2CD4 +К
    ST.L A4                   ; 2CD5 ↑МА
    BANK                      ; 2CD6 УСП
    CALL select_first_digit_group ; 2CD7 ПВ

; Contract · Double B1 and compare the result with $0E for the following branch.
test_doubled_count_for_fourteen:
    ADD B1                    ; 2CD9 +В
    ADD B1                    ; 2CDA +В
    XORI $0E                  ; 2CDB ДС
    SUBK 1                    ; 2CDD −К
    ST B5                     ; 2CDE ↑В
    RET                       ; 2CDF ВВ

; Contract · Reduce the pending translation value before the next test.
reduce_pending_value:
    SUBK 1                    ; 2CE0 −К
    ST A1                     ; 2CE1 ↑А
    CALL write_editor_code_01 ; 2CE2 ПВ
    CALL previous_byte_across_banks ; 2CE4 ПВ
    ADD A5                    ; 2CE6 +А
    XORI $1F                  ; 2CE7 ДС
    BNW1 .next_program_position ; 2CE9 УП0
    CALL previous_byte_across_banks ; 2CEB ПВ · fields-pair
    ADD A5                    ; 2CED +А · fields-pair
    ST B4                     ; 2CEE ↑В · fields-pair

.check_more_bytes:
    SUB B4                    ; 2CEF −В · fields-pair
    BW2 .emit_code_1f ; 2CF0 УП2 · fields-pair
    CALL previous_byte_across_banks ; 2CF2 ПВ · fields-pair
    CALL write_editor_byte_and_step ; 2CF4 ПВ · fields-pair
    ADD B4                    ; 2CF6 +В · fields-pair
    SUBK.ST 1                 ; 2CF7 −К↑ · fields-pair
    JMP .check_more_bytes     ; 2CF8 БП · fields-pair

.next_program_position:
    BANK                      ; 2CFA УСП
    CALL next_program_position ; 2CFB ПВ

.emit_code_1f:
    CALL write_editor_code_1f ; 2CFD ПВ
    RET                       ; 2CFF ВВ

; Focus · Marker handling · Compare the end marker and the saved cursor.
.org $2D00
    .byte $10                 ; 2D00 unclassified
    .byte $E8                 ; 2D01 lookup via $2D09
    .byte $64                 ; 2D02 lookup via $2D09
    .byte $0A                 ; 2D03 lookup

; Contract · Check the saved offset before using the earlier grammar position.
check_saved_offset:
    ST B4                     ; 2D04 ↑В

.next_field:
    SUB B4                    ; 2D05 −В
    BW2 .done                 ; 2D06 УП2
    ADD B5                    ; 2D08 +В
    TABLE                     ; 2D09 ТАБ
    ADD [translation_selector] ; 2D0A +Я
    ST [translation_selector] ; 2D0C ↑Я
    BW2 .advance_field        ; 2D0E УП2
    JMP .count_fields         ; 2D10 БП

.advance_field:
    ADD [format_nibble]       ; 2D12 +Я · fields-short
    ADDK.ST 1                 ; 2D14 +К↑ · fields-short

.count_fields:
    ADD B4                    ; 2D15 +В
    SUBK.ST 1                 ; 2D16 −К↑
    JMP .next_field           ; 2D17 БП

.done:
    RET                       ; 2D19 ВВ

; Contract · Test the second marker state in the translation tail.
compare_end_marker_with_02:
    ADD [end_marker]          ; 2D1A +Я
    XORI $02                  ; 2D1C ДС
    BNW1 finish_translation_adjustment ; 2D1E УП0

increase_a0_by_2:
    ADD A0                    ; 2D20 +А
    ADDK.ST 2                 ; 2D21 +К↑
    ADD B9                    ; 2D22 +В
    SUBK.ST 2                 ; 2D23 −К↑

; observed · Return after the A0 and B9 adjustment
finish_translation_adjustment:
    RET                       ; 2D24 ВВ

; Contract · Preserve A5 while processing the pending argument.
save_translation_a5:
    ADD A5                    ; 2D25 +А
    ST [saved_translation_a5] ; 2D26 ↑Я
    ST A5                     ; 2D28 ↑А
    ADD [translation_selector] ; 2D29 +Я
    ST.H A5                   ; 2D2B ↑СА
    ADD A5                    ; 2D2C +А
    ADD A1                    ; 2D2D +А
    ST B5                     ; 2D2E ↑В
    ADD [saved_translation_a5] ; 2D2F +Я
    ST A5                     ; 2D31 ↑А
    ST [end_marker]           ; 2D32 ↑Я
    RET                       ; 2D34 ВВ

; Contract · Combine the pending argument with the partial translation value.
add_translation_argument:
    ADD [translation_argument] ; 2D35 +Я
    ST.L A1                   ; 2D37 ↑МА
    ADD.L A1                  ; 2D38 +МА

store_format_nibble:
    ST [format_nibble]        ; 2D39 ↑Я
    RET                       ; 2D3B ВВ

; Contract · Restore the saved format digit for the next operation.
restore_format_nibble:
    ADD [format_nibble]       ; 2D3C +Я
    ST.H A1                   ; 2D3E ↑СА
    RET                       ; 2D3F ВВ

; Contract · Read a packed format digit from the current input.
read_format_nibble:
    ADD [format_nibble]       ; 2D40 +Я
    ST.L A1                   ; 2D42 ↑МА
    ADD A1                    ; 2D43 +А
    ST B5                     ; 2D44 ↑В
    RET                       ; 2D45 ВВ

; Contract · Include the saved start position in the translation offset.
translation_add_saved_start:
    ADD [translation_selector] ; 2D46 +Я
    JMP store_format_nibble   ; 2D48 БП

; Contract · Test the first digit stage before continuing format processing.
test_first_digit_stage:
    ADD BF                    ; 2D4A +В
    XORI $01                  ; 2D4B ДС
    BW1 .advance_program ; 2D4D УП1
    JMP increase_a0_by_2      ; 2D4F БП

.advance_program:
    BANK                      ; 2D51 УСП
    CALL next_program_position ; 2D52 ПВ
    ST BF                     ; 2D54 ↑В
    RET                       ; 2D55 ВВ

; Contract · Check the format associated with the pending operator.
check_operator_format:
    ADD [operator_flag]       ; 2D56 +Я
    SUBK 1                    ; 2D58 −К
    BW2 .assemble_format_byte ; 2D59 УП2
    ADDK 1                    ; 2D5B +К
    JMP store_format_nibble   ; 2D5C БП

.assemble_format_byte:
    ADDK 1                    ; 2D5E +К
    ST.L A1                   ; 2D5F ↑МА
    ADD [format_nibble]       ; 2D60 +Я
    ST.H A1                   ; 2D62 ↑СА
    CALL commit_pair_and_clear_operator ; 2D63 ПВ
    RET                       ; 2D65 ВВ

; observed · Test the byte at $10 against one before updating A1
test_translation_count:
    ADD [operator_flag]       ; 2D66 +Я
    SUBK 1                    ; 2D68 −К
    BW2 .pack_format_byte     ; 2D69 УП2
    JMP store_format_nibble   ; 2D6B БП

.pack_format_byte:
    ST.L A1                   ; 2D6D ↑МА
    ADD [format_nibble]       ; 2D6E +Я
    ST.H A1                   ; 2D70 ↑СА
    CALL commit_pair_and_clear_operator ; 2D71 ПВ
    RET                       ; 2D73 ВВ

; Contract · Start digit collection at stage one with zero ACC.
start_argument_digits:
    ADDK 1                    ; 2D74 +К
    ST BF                     ; 2D75 ↑В
    RET                       ; 2D76 ВВ
    .byte $CF, $25, $07, $2F, $39 ; 2D77 unclassified

; Contract · BF chooses initialization, second digit or subsequent digit.
dispatch_argument_class:
    ADD BF                    ; 2D7C +В
    DISPATCH $2D              ; 2D7D ПК
    .byte lo(initialize_marker_digit) ; 2D7F dispatch offset
    .byte lo(append_second_argument_digit) ; 2D80 dispatch offset
    .byte lo(save_digit_mode) ; 2D81 dispatch offset
    .byte lo(finish_input_across_banks) ; 2D82 dispatch offset via $2D7D

; Dispatch $2D7D index $00
initialize_marker_digit:
    ST A1                     ; 2D83 ↑А
    ADD [translation_argument] ; 2D84 +Я
    ST.L A1                   ; 2D86 ↑МА
    ADDK 1                    ; 2D87 +К
    ST BF                     ; 2D88 ↑В
    ADDK 1                    ; 2D89 +К
    ST B1                     ; 2D8A ↑В
    RET                       ; 2D8B ВВ

; Contract · Shift the first digit into A1.H, append the argument in A1.L and set stage two.
append_second_argument_digit:
    ADD.L A1                  ; 2D8C +МА
    ST.H A1                   ; 2D8D ↑СА
    ADD [translation_argument] ; 2D8E +Я
    ST.L A1                   ; 2D90 ↑МА
    ADDK 2                    ; 2D91 +К
    ST BF                     ; 2D92 ↑В
    RET                       ; 2D93 ВВ

; Contract · Save the oldest digit, shift the pair, append the argument and set stage three.
save_digit_mode:
    ADD.H A1                  ; 2D94 +СА
    ST [digit_mode]           ; 2D95 ↑Я
    ADD.L A1                  ; 2D97 +МА
    ST.H A1                   ; 2D98 ↑СА
    ADD [translation_argument] ; 2D99 +Я
    ST.L A1                   ; 2D9B ↑МА
    ADDK 3                    ; 2D9C +К
    ST BF                     ; 2D9D ↑В
    BANK                      ; 2D9E УСП
    CALL unpack_decimal_pair  ; 2D9F ПВ
    BANK                      ; 2DA1 УСП
    CALL test_digit_mode_three ; 2DA2 ПВ
    RET                       ; 2DA4 ВВ

; Contract · Move to the next stored position across the bank boundary.
translation_next_program_position:
    BANK                      ; 2DA5 УСП
    CALL next_program_position ; 2DA6 ПВ
    RET                       ; 2DA8 ВВ

; Contract · Combine the workspace displacement with the current offset.
translation_add_workspace_offset:
    ADD [workspace_offset]    ; 2DA9 +Я
    ST A1                     ; 2DAB ↑А
    CALL save_workspace_cursor ; 2DAC ПВ
    SUBK 1                    ; 2DAE −К
    ST A7                     ; 2DAF ↑А
    ADD B2                    ; 2DB0 +В
    ST [saved_translation_b2] ; 2DB1 ↑Я
    ADD A1                    ; 2DB3 +А
    ST A2                     ; 2DB4 ↑А
    ADDK 1                    ; 2DB5 +К
    ST B3                     ; 2DB6 ↑В
    ADDK 1                    ; 2DB7 +К
    ST BD                     ; 2DB8 ↑В
    ADD [selected_output]     ; 2DB9 +Я
    ST [expression_cell]      ; 2DBB ↑Я
    ADDK 1                    ; 2DBD +К
    ST [transfer_flag]        ; 2DBE ↑Я
    ADD A0                    ; 2DC0 +А
    ST [saved_translation_a0] ; 2DC1 ↑Я
    ADD B5                    ; 2DC3 +В
    ST [saved_translation_b5] ; 2DC4 ↑Я
    ADD A4                    ; 2DC6 +А
    ST [translation_selector] ; 2DC7 ↑Я
    CALL prepare_transfer_fields ; 2DC9 ПВ
    CALL restore_cursor       ; 2DCB ПВ
    CALL prepare_scientific_output ; 2DCD ПВ
    ADD [saved_translation_b2] ; 2DCF +Я
    ST B2                     ; 2DD1 ↑В
    ADD [saved_translation_a0] ; 2DD2 +Я
    ST A0                     ; 2DD4 ↑А
    ADD [saved_translation_b5] ; 2DD5 +Я
    ST B5                     ; 2DD7 ↑В
    ADD [translation_selector] ; 2DD8 +Я
    ST A4                     ; 2DDA ↑А
    CALL return_after_transfer ; 2DDB ПВ
    RET                       ; 2DDD ВВ

; Contract · Use the $40 bit of B3 to select the next grammar path.
branch_on_translation_class:
    CALL test_translation_class_bit ; 2DDE ПВ
    BW1 compare_b5_with_b2    ; 2DE0 УП1
    SUB B2                    ; 2DE2 −В
    ANDI $3F                  ; 2DE3 ∧
    ST A1                     ; 2DE5 ↑А
    ADD B5                    ; 2DE6 +В
    SUB A1                    ; 2DE7 −А
    BW2 save_digit_and_complement ; 2DE8 УП2

; observed · Increase the high nibble selector by two then update B2
adjust_format_and_increment_b2:
    ADDK 2                    ; 2DEA +К
    ST.H A4                   ; 2DEB ↑СА
    CALL add_1_into_b2        ; 2DEC ПВ
    RET                       ; 2DEE ВВ

; Contract · Replace the upper half of the packed field in A4.
save_digit_and_complement:
    ST.H A4                   ; 2DEF ↑СА
    CALL complement_exponent  ; 2DF0 ПВ
    RET                       ; 2DF2 ВВ

compare_b5_with_b2:
    ADD B5                    ; 2DF3 +В
    SUB B2                    ; 2DF4 −В
    BW2 store_format_and_adjust_b2 ; 2DF5 УП2
    JMP adjust_format_and_increment_b2 ; 2DF7 БП

; observed · Save the format nibble and call the B2 adjustment
store_format_and_adjust_b2:
    ST.H A4                   ; 2DF9 ↑СА
    CALL store_adjusted_b2_in_b2 ; 2DFA ПВ
    RET                       ; 2DFC ВВ

; Audit · p7-1236
finish_input_across_banks:
    BANK                      ; 2DFD УСП
    CALL finish_input_translation ; 2DFE ПВ

; Focus · Power translation · Compare exponent two with the general exponent path.
.org $2E00
    .byte $83, $CE, $46, $83, $CF, $00 ; 2E00 lookup
    .byte $41                 ; 2E06 unclassified

; 9^2 and 9^3 both test the literal 2. Only the square reads $2E09–$2E13.
power_digit_test:
    .byte $8D, '2'            ; 2E07 lookup
square_rewrite:
    .byte $84, $83, $CF, $0F, $8B ; 2E09 lookup
    .byte $9C, $9C, $80, $30  ; 2E0E lookup
    .byte $CF, $2B            ; 2E12 lookup
general_power:
    .byte $83, $CE, $69       ; 2E14 lookup
    .byte $41                 ; 2E17 lookup via $2E39
    .byte $83, $D0, $00, $83, $D0, $4E, $04, $10 ; 2E18 lookup
    .byte $BB, $43            ; 2E20 lookup
    .byte $81                 ; 2E22 lookup via $2E39
    .byte $84, $D1, $B7, $A8  ; 2E23 lookup
    .byte $41                 ; 2E27 lookup via $2E39
; 9EXP reads just these five bytes on page $2E.
exponential_suffix:
    .byte $85                 ; 2E28 lookup
    .iskra7 "XP"              ; 2E29 grammar spelling
    .byte $80, $37            ; 2E2B lookup
    .byte $0A, $0F, $24       ; 2E2D lookup
    .byte $80, $2B, $CF, $5B, $CF, $64, $B0 ; 2E30 lookup
    .byte $41                 ; 2E37 unclassified

; observed · Use A0 as the offset on ROM page $2E
read_power_grammar:
    ADD A0                    ; 2E38 +А
    TABLE                     ; 2E39 ТАБ
    RET                       ; 2E3A ВВ

; Contract · Keep the adjusted position in B2 before the shared increment.
store_adjusted_b2_in_b2:
    ADD B2                    ; 2E3B +В

; Contract · Advance the current B2 position by one.
add_1_into_b2:
    ADDK 1                    ; 2E3C +К
    ST B2                     ; 2E3D ↑В
    CALL check_record_high_bit ; 2E3E ПВ
    ST.L A5                   ; 2E40 ↑МА
    JMP advance_digit_index   ; 2E41 БП

; observed · Replace B2 with $3F minus B2
complement_exponent:
    ADDK 1                    ; 2E43 +К
    ST.H A2                   ; 2E44 ↑СА
    ADDI $3F                  ; 2E45 +С
    SUB B2                    ; 2E47 −В
    ST B2                     ; 2E48 ↑В
    CALL check_record_high_bit ; 2E49 ПВ
    ST A1                     ; 2E4B ↑А
    SUB B4                    ; 2E4C −В
    BW2 check_decimal_point_output ; 2E4D УП2
    CALL tag_digit_high_nibble ; 2E4F ПВ

check_decimal_point_output:
    ADDK 1                    ; 2E51 +К
    ST B4                     ; 2E52 ↑В
    SUB.L A4                  ; 2E53 −МА
    BW2 finish_append_lower_digit ; 2E54 УП2
    ADDI $2E                  ; 2E56 +С
    CALL store_workspace_byte ; 2E58 ПВ
    SUB.H A2                  ; 2E5A −СА
    BNW1 check_exponent_output ; 2E5B УП0

consume_leading_digits:
    SUB B2                    ; 2E5D −В
    BW2 advance_digit_index   ; 2E5E УП2
    ADD B2                    ; 2E60 +В
    SUBK.ST 1                 ; 2E61 −К↑
    SUB.H A2                  ; 2E62 −СА
    BNW1 check_digit_tag      ; 2E63 УП0
    SUB B2                    ; 2E65 −В
    BW2 check_decimal_point_output ; 2E66 УП2

advance_digit_index:
    ADD A0                    ; 2E68 +А
    ADDK 1                    ; 2E69 +К
    BW2 check_digit_tag       ; 2E6A УП2
    ADD.L A2                  ; 2E6C +МА
    SUBK 1                    ; 2E6D −К
    ST.L A2                   ; 2E6E ↑МА
    BW2 .begin_load_via_a0_into_a5 ; 2E6F УП2
    ADDK 1                    ; 2E71 +К
    ST.L A2                   ; 2E72 ↑МА
    ADD.H [A0]                ; 2E73 +С(А)
    ST A5                     ; 2E74 ↑А
    JMP check_digit_tag       ; 2E75 БП

.begin_load_via_a0_into_a5:
    CALL load_via_a0_into_a5  ; 2E77 ПВ

check_digit_tag:
    SUB B4                    ; 2E79 −В
    BW2 check_exponent_output ; 2E7A УП2
    CALL tag_digit_high_nibble ; 2E7C ПВ

check_exponent_output:
    ADD B5                    ; 2E7E +В
    SUBK.ST 1                 ; 2E7F −К↑
    BW2 consume_leading_digits ; 2E80 УП2
    ADDK 1                    ; 2E82 +К
    SUB.H A4                  ; 2E83 −СА
    BW2 finish_append_lower_digit ; 2E84 УП2
    ADDI $45                  ; 2E86 +С
    CALL store_workspace_byte ; 2E88 ПВ
    ADD B3                    ; 2E8A +В
    ANDI $3F                  ; 2E8B ∧
    ST A2                     ; 2E8D ↑А
    CALL test_translation_class_bit ; 2E8E ПВ
    BNW1 .resume_select_cosine ; 2E90 УП0
    SUBK 2                    ; 2E92 −К

.resume_select_cosine:
    CALL select_cosine        ; 2E93 ПВ
    BW1 .mask_token_bits ; 2E95 УП1
    SUB A2                    ; 2E97 −А
    ANDI $3F                  ; 2E98 ∧
    ST A2                     ; 2E9A ↑А

.mask_token_bits:
    BANK                      ; 2E9B УСП
    CALL pack_decimal_digits  ; 2E9C ПВ

; Contract · Append the upper digit before processing the lower digit.
append_upper_digit:
    ADD.H A2                  ; 2E9E +СА
    CALL save_byte_for_digit_tag ; 2E9F ПВ

; Contract · Continue digit output from the lower half of the pair.
append_lower_digit:
    ADD.L A2                  ; 2EA1 +МА
    CALL save_byte_for_digit_tag ; 2EA2 ПВ

finish_append_lower_digit:
    RET                       ; 2EA4 ВВ

; Static call candidate. Bank selection and return path need a trace.
translation_store_expression_cell:
    ST [expression_cell]      ; 2EA5 ↑Я · p7-string-rewind
    ST [output_flags]         ; 2EA7 ↑Я · p7-string-rewind
    SUBK 1                    ; 2EA9 −К · p7-string-rewind
    ST [translation_byte]     ; 2EAA ↑Я · p7-string-rewind
    RET                       ; 2EAC ВВ · p7-string-rewind

; Static call candidate. Bank selection and return path need a trace.
advance_and_read_count:
    BANK                      ; 2EAD УСП ?
    CALL next_program_position ; 2EAE ПВ ?
    CALL read_count           ; 2EB0 ПВ ?
    ADDK 1                    ; 2EB2 +К ?
    ST A6                     ; 2EB3 ↑А ?
    BANK                      ; 2EB4 УСП ?
    CALL save_work_position   ; 2EB5 ПВ ?
    CALL test_doubled_count_for_fourteen ; 2EB7 ПВ ?
    ADD B5                    ; 2EB9 +В ?
    ST [grammar_page_code]    ; 2EBA ↑Я ?
    ADDK 1                    ; 2EBC +К ?
    ST [saved_acc]            ; 2EBD ↑Я ?
    ADD BE                    ; 2EBF +В ?
    ST BD                     ; 2EC0 ↑В ?
    RET                       ; 2EC1 ВВ ?

; inferred · Load the transfer limit into B3, set BE to one and subtract B3 from the workspace offset
compare_workspace_with_limit:
    ADD [transfer_limit]      ; 2EC2 +Я · p7-string-rewind
    ST B3                     ; 2EC4 ↑В · p7-string-rewind
    ADDK 1                    ; 2EC5 +К · p7-string-rewind
    ST BE                     ; 2EC6 ↑В · p7-string-rewind
    ADD [workspace_offset]    ; 2EC7 +Я · p7-string-rewind
    SUB B3                    ; 2EC9 −В · p7-string-rewind
    RET                       ; 2ECA ВВ · p7-string-rewind

; inferred · Read the program byte then store A6 at $3A
fetch_and_save_a6:
    CALL tape_program_previous_program_byte ; 2ECB ПВ · p7-string-rewind
    ADD A6                    ; 2ECD +А · p7-string-rewind
    ST [translation_argument] ; 2ECE ↑Я · p7-string-rewind
    PAGE                      ; 2ED0 УСМ · p7-string-rewind
    ADD A1                    ; 2ED1 +А · p7-string-rewind
    ST A6                     ; 2ED2 ↑А · p7-string-rewind
    ADD B4                    ; 2ED3 +В · p7-string-rewind
    ST [saved_token]          ; 2ED4 ↑Я · p7-string-rewind
    BANK                      ; 2ED6 УСП · p7-string-rewind
    CALL save_work_position   ; 2ED7 ПВ · p7-string-rewind
    ADD [workspace_offset]    ; 2ED9 +Я · p7-string-rewind
    ST A1                     ; 2EDB ↑А · p7-string-rewind
    RET                       ; 2EDC ВВ · p7-string-rewind

; Static call candidate. Bank selection and return path need a trace.
store_b5_and_clear_be:
    ST B5                     ; 2EDD ↑В · p7-string-rewind
    ST BE                     ; 2EDE ↑В · p7-string-rewind
    ADD A1                    ; 2EDF +А · p7-string-rewind
    ST A0                     ; 2EE0 ↑А · p7-string-rewind
    CALL scan_to_record_separator ; 2EE1 ПВ · p7-string-rewind
    RET                       ; 2EE3 ВВ · p7-string-rewind

; Static call candidate. Bank selection and return path need a trace.
read_saved_token:
    ADD [saved_token]         ; 2EE4 +Я · p7-string-rewind
    BANK                      ; 2EE6 УСП · p7-string-rewind
    CALL check_string_index_limit ; 2EE7 ПВ · p7-string-rewind
    ADD B4                    ; 2EE9 +В · p7-string-rewind
    ADDK 1                    ; 2EEA +К · p7-string-rewind
    ST [saved_token]          ; 2EEB ↑Я · p7-string-rewind
    RET                       ; 2EED ВВ · p7-string-rewind

; Contract · Copy the assembled pair into B5 and clear the pending operator flag.
commit_pair_and_clear_operator:
    ADD A1                    ; 2EEE +А
    ST B5                     ; 2EEF ↑В
    ST [operator_flag]        ; 2EF0 ↑Я
    RET                       ; 2EF2 ВВ
    .byte $25, $66, $31, $15, $1C ; 2EF3 unclassified

; Contract · Initialize B0 and advance the editor flag state by two.
load_1_into_b0:
    ADDK 1                    ; 2EF8 +К
    ST B0                     ; 2EF9 ↑В
    ADD [editor_flags]        ; 2EFA +Я
    ADDK.ST 2                 ; 2EFC +К↑
    ADDK 3                    ; 2EFD +К
    RET                       ; 2EFE ВВ
    .byte $00                 ; 2EFF unclassified

; Focus · Grammar classes · Follow the descriptor fetch selected by the class bits.
.org $2F00

; B3 holds bits 7..6. Distinguish $40 and $80 before fetching a descriptor.
route_grammar_class:
    SUB B3                    ; 2F00 −В
    BW2 load_grammar_offset   ; 2F01 УП2
    ADD B3                    ; 2F03 +В
    XORI $40                  ; 2F04 ДС
    BW1 resume_test_a3_low    ; 2F06 УП1
    ADD B3                    ; 2F08 +В
    XORI $80                  ; 2F09 ДС
    BW1 read_descriptor_and_test ; 2F0B УП1
    ADDK 1                    ; 2F0D +К
    ST.L A3                   ; 2F0E ↑МА

; observed · Fetch a descriptor then test the high nibble of A4
read_descriptor_and_test:
    CALL read_destination_descriptor ; 2F0F ПВ
    SUB.H A4                  ; 2F11 −СА
    BNW1 test_statement_marker ; 2F12 УП0
    SUB B2                    ; 2F14 −В
    BW2 check_state_nibble    ; 2F15 УП2
    SUB.L A3                  ; 2F17 −МА
    BW1 resume_token_translation ; 2F18 УП1

check_grammar_wrap:
    ADD.L A3                  ; 2F1A +МА
    ADDK 1                    ; 2F1B +К
    BW1 restore_grammar_position ; 2F1C УП1
    ADD B4                    ; 2F1E +В
    ST [saved_grammar_offset] ; 2F1F ↑Я
    ADD [grammar_page_code]   ; 2F21 +Я
    ST [saved_grammar_page]   ; 2F23 ↑Я

test_statement_marker:
    CALL set_statement_marker ; 2F25 ПВ
    SUB B9                    ; 2F27 −В
    BW2 check_grammar_marker  ; 2F28 УП2
    ADDK 1                    ; 2F2A +К
    ST B2                     ; 2F2B ↑В
    ADDK 1                    ; 2F2C +К

store_grammar_state:
    ST [grammar_state]        ; 2F2D ↑Я
    RET                       ; 2F2F ВВ

check_state_nibble:
    SUB.L A3                  ; 2F30 −МА
    BNW1 check_grammar_wrap   ; 2F31 УП0
    ADD B4                    ; 2F33 +В
    ST A0                     ; 2F34 ↑А
    JMP store_grammar_state   ; 2F35 БП

check_grammar_marker:
    ADD B3                    ; 2F37 +В
    XORI $80                  ; 2F38 ДС
    BNW1 route_grammar_class  ; 2F3A УП0
    ST.L A3                   ; 2F3C ↑МА
    JMP read_descriptor_and_test ; 2F3D БП

resume_test_a3_low:
    SUB.L A3                  ; 2F3F −МА
    BW1 resume_token_translation ; 2F40 УП1

restore_grammar_position:
    ST.L A3                   ; 2F42 ↑МА
    CALL load_grammar_position ; 2F43 ПВ
    RET                       ; 2F45 ВВ

load_grammar_offset:
    ADD [grammar_offset]      ; 2F46 +Я
    ST A0                     ; 2F48 ↑А
    ADD [position_page]       ; 2F49 +Я
    ST [grammar_page_code]    ; 2F4B ↑Я
    ST [grammar_state]        ; 2F4D ↑Я
    RET                       ; 2F4F ВВ

; Contract · Compare A2 with B6 before checking the alternate grammar nibble.
compare_grammar_positions:
    ADD A2                    ; 2F50 +А
    SUB B6                    ; 2F51 −В
    SUBK 1                    ; 2F52 −К
    BW2 compare_and_update_nibble ; 2F53 УП2
    ADD B0                    ; 2F55 +В
    SUB BB                    ; 2F56 −В
    SUBK 1                    ; 2F57 −К
    BNW1 update_grammar_nibble ; 2F58 УП0

; observed · Check the destination then update the low nibble of A3
compare_and_update_nibble:
    CALL save_and_compare_destination ; 2F5A ПВ

update_grammar_nibble:
    SUB.L A3                  ; 2F5C −МА
    ST.L A3                   ; 2F5D ↑МА
    CALL compare_cursor_and_destination ; 2F5E ПВ
    ADD BB                    ; 2F60 +В
    PAGE                      ; 2F61 УСМ
    ADD B4                    ; 2F62 +В
    CALL store_and_advance_destination ; 2F63 ПВ
    ADD A0                    ; 2F65 +А
    CALL store_and_advance_destination ; 2F66 ПВ
    ADD [grammar_page_code]   ; 2F68 +Я
    CALL store_and_advance_destination ; 2F6A ПВ
    ADD B9                    ; 2F6C +В
    CALL store_and_advance_destination ; 2F6D ПВ
    ADD B3                    ; 2F6F +В
    CALL store_and_advance_destination ; 2F70 ПВ
    ADD [grammar_offset]      ; 2F72 +Я
    CALL store_and_advance_destination ; 2F74 ПВ
    ADD [position_page]       ; 2F76 +Я
    CALL store_and_advance_destination ; 2F78 ПВ
    ADD B2                    ; 2F7A +В
    CALL store_and_advance_destination ; 2F7B ПВ
    ST [A2]                   ; 2F7D ↑(А)
    CALL advance_destination_pointer ; 2F7E ПВ
    ADD BE                    ; 2F80 +В
    ST A0                     ; 2F81 ↑А
    ADD [translation_byte]    ; 2F82 +Я
    ST [grammar_page_code]    ; 2F84 ↑Я
    ST [grammar_state]        ; 2F86 ↑Я
    ST B4                     ; 2F88 ↑В
    RET                       ; 2F89 ВВ

; Contract · Read the tape setting during program output.
read_tape_setting:
    ADD [tape_read_setting]   ; 2F8A +Я
    CALL select_tape_read     ; 2F8C ПВ

; observed · Set A1 to $FF and read backwards
; Contract · With ACC zero, read the byte at $FF of page one into A5 and leave A1 at $FE.
read_last_editor_byte:
    SUBK 1                    ; 2F8E −К
    ST A1                     ; 2F8F ↑А
    CALL read_editor_byte_and_step ; 2F90 ПВ
    RET                       ; 2F92 ВВ

; Contract · Emit the code and verify the editor boundary before continuing.
emit_code_and_check_boundary:
    CALL write_editor_code_17 ; 2F93 ПВ

.pad_next_column:
    ADD A1                    ; 2F95 +А
    ADDK 1                    ; 2F96 +К
    BW2 .done                 ; 2F97 УП2
    CALL append_editor_code   ; 2F99 ПВ
    JMP .pad_next_column      ; 2F9B БП

.done:
    RET                       ; 2F9D ВВ

; Contract · Preserve the low digit before supplying a tag in the upper half.
save_byte_for_digit_tag:
    ST A5                     ; 2F9E ↑А

; Contract · Form a $3x byte from A5.L with zero ACC, then write it to the workspace.
tag_digit_high_nibble:
    ADDK 3                    ; 2F9F +К
    ST.H A5                   ; 2FA0 ↑СА

; observed · Enter with ACC zero to write A5 at BE and workspace_offset, then retreat the workspace pointer.
append_workspace_character:
    ADD A5                    ; 2FA1 +А

; observed · Write ACC at the address formed from BE and $78
; Contract · Write ACC via A5 to page BE at workspace_offset. Retreat the workspace position after the store.
store_workspace_byte:
.scope
.reg output_byte, A5
.reg destination_offset, A1
.reg destination_page, BE
    ST output_byte            ; 2FA2 ↑А
    ADD [workspace_offset]    ; 2FA3 +Я
    ST destination_offset     ; 2FA5 ↑А
    ADD destination_page      ; 2FA6 +В
    PAGE                      ; 2FA7 УСМ
    ADD output_byte           ; 2FA8 +А
    ST [destination_offset]   ; 2FA9 ↑(А)
    CALL retreat_workspace_pointer ; 2FAA ПВ

; observed · Compare the limits set at $3A15 and $3A18 with A1 and BE
check_editor_bounds:
    ADD [editor_limit]        ; 2FAC +Я
    SUB destination_offset    ; 2FAE −А
.endscope
    SUBK 1                    ; 2FAF −К
    BW2 finish_argument_copy  ; 2FB0 УП2
    ADD [editor_minimum]      ; 2FB2 +Я
    SUB BE                    ; 2FB4 −В
    SUBK 1                    ; 2FB5 −К
    BW2 finish_argument_copy  ; 2FB6 УП2
    ADD [translation_byte]    ; 2FB8 +Я
    SUBK 1                    ; 2FBA −К
    BW2 .use_translation_byte ; 2FBB УП2
    CALL store_workspace_control ; 2FBD ПВ
    RET                       ; 2FBF ВВ

.use_translation_byte:
    ADD [translation_byte]    ; 2FC0 +Я · p7-1383
    ADDK 1                    ; 2FC2 +К · p7-1383
    BW2 finish_argument_copy  ; 2FC3 УП2 · p7-1383
    ADD.H A4                  ; 2FC5 +СА · p7-1383
    ANDI $08                  ; 2FC6 ∧ · p7-1383
    BW1 copy_translation_argument ; 2FC8 УП1 · p7-1383

; inferred · Initialize the long digit group through the lower bank
prepare_long_group_across_banks:
    BANK                      ; 2FCA УСП · p7-1383
    CALL initialize_long_group ; 2FCB ПВ · p7-1383

.repeat:
    CALL start_eight_byte_transfer ; 2FCD ПВ · p7-1383
    ADD BD                    ; 2FCF +В · p7-291
    ST B4                     ; 2FD0 ↑В · p7-291
    JMP .repeat               ; 2FD1 БП · p7-291

; Contract · Copy the active grammar argument before the indirect store.
copy_translation_argument:
    ADD [translation_argument] ; 2FD3 +Я
    ST A6                     ; 2FD5 ↑А
    CALL resume_after_tape_output ; 2FD6 ПВ

finish_argument_copy:
    RET                       ; 2FD8 ВВ

; Contract · Enter the indirect update with a packed low digit.
translation_store_low_via_a0:
    ST.L [A0]                 ; 2FD9 ↑М(А)

; Contract · Fetch the indexed workspace byte into A5.
load_via_a0_into_a5:
    ADD [A0]                  ; 2FDA +(А)
    ST A5                     ; 2FDB ↑А
    ADD A5                    ; 2FDC +А

; Contract · Store the byte before retreating the workspace offset.
store_and_retreat_offset:
    ST [A0]                   ; 2FDD ↑(А)
    ADD A0                    ; 2FDE +А
    SUBK.ST 1                 ; 2FDF −К↑
    RET                       ; 2FE0 ВВ

; Contract · Preserve BF while fetching the workspace value.
save_bf_then_read_workspace_byte:
    ST BF                     ; 2FE1 ↑В
    CALL read_workspace_byte  ; 2FE2 ПВ
    ADD A5                    ; 2FE4 +А
    ANDI sign_bit             ; 2FE5 ∧
    ST B3                     ; 2FE7 ↑В
    ADD A5                    ; 2FE8 +А
    SUB B3                    ; 2FE9 −В
    RET                       ; 2FEA ВВ

; Contract · Prepare A7 and BE for binary-to-packed conversion across banks.
prepare_decimal_conversion:
    ADD BE                    ; 2FEB +В
    ST A7                     ; 2FEC ↑А
    ADD A5                    ; 2FED +А
    ST BE                     ; 2FEE ↑В
    BANK                      ; 2FEF УСП
    CALL binary_to_packed_decimal ; 2FF0 ПВ
    ADD A0                    ; 2FF2 +А
    ST A1                     ; 2FF3 ↑А
    ADD A7                    ; 2FF4 +А
    ST BE                     ; 2FF5 ↑В
    BANK                      ; 2FF6 УСП
    CALL select_long_digit_group ; 2FF7 ПВ

; Contract · Seed BF with eight for the following operation.
load_08_into_bf:
    ADDI $08                  ; 2FF9 +С
    ST BF                     ; 2FFB ↑В
    RET                       ; 2FFC ВВ

resume_token_translation:
    BANK                      ; 2FFD УСП
    CALL finish_input_translation ; 2FFE ПВ
