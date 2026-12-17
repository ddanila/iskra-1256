; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Token translation, quoted strings and program emission
; ======================================================

.org $2A00

; observed · Compare BD:A7 and BB:A2
; Recorded calls · read before write BB, BD
compare_cursor_and_destination:
    ADD BD                    ; 2A00 +В
    SUB BB                    ; 2A01 −В
    BW2 .compare_pages        ; 2A02 УП2
    CALL compiler_cleanup     ; 2A04 ПВ ?

.compare_pages:
    ADD BD                    ; 2A06 +В
    SUB BB                    ; 2A07 −В
    SUBK 1                    ; 2A08 −К
    BW2 .done                 ; 2A09 УП2
    ADD A7                    ; 2A0B +А
    SUB A2                    ; 2A0C −А
    BW2 .done                 ; 2A0D УП2
    CALL compiler_cleanup     ; 2A0F ПВ ?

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
    CALL read_editor_byte_and_retreat ; 2A18 ПВ
    ADD A1                    ; 2A1A +А
    ST [editor_offset]        ; 2A1B ↑Я
    ADD [saved_editor_a1]     ; 2A1D +Я
    ST A1                     ; 2A1F ↑А

; observed · Bias the page selector by $F2 before dispatch
; Subtract the first page code modulo 256. A0 is the offset within the selected page.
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

; observed · Save the table result in BE and advance A0
accept_grammar_byte:
    ST BE                     ; 2A48 ↑В
    ADD A0                    ; 2A49 +А
    ADDK.ST 1                 ; 2A4A +К↑
    ADD [grammar_state]       ; 2A4B +Я
    SUBK 1                    ; 2A4D −К
    BW2 .decrement_count      ; 2A4E УП2
    ST B2                     ; 2A50 ↑В
    ADD BE                    ; 2A51 +В
    ANDI $3F                  ; 2A52 ∧
    ST B9                     ; 2A54 ↑В
    ADD BE                    ; 2A55 +В
    ANDI $C0                  ; 2A56 ∧
    ST B3                     ; 2A58 ↑В
    ADD B9                    ; 2A59 +В
    SUBK.ST 1                 ; 2A5A −К↑
    SUB B9                    ; 2A5B −В
    BW2 .retry_test_b3_w2     ; 2A5C УП2
    ADD A0                    ; 2A5E +А
    ADD B9                    ; 2A5F +В
    ST B4                     ; 2A60 ↑В
    ADDK 1                    ; 2A61 +К
    ST [grammar_state]        ; 2A62 ↑Я
    SUBK 1                    ; 2A64 −К
    ADD B3                    ; 2A65 +В
    BW2 dispatch_grammar_page ; 2A66 УП2
    ADDK 2                    ; 2A68 +К
    JMP dispatch_grammar_page ; 2A69 БП

.retry_test_b3_w2:
    CALL test_b3_w2           ; 2A6B ПВ
    JMP dispatch_grammar_page ; 2A6D БП

.decrement_count:
    ADD B9                    ; 2A6F +В
    SUBK.ST 1                 ; 2A70 −К↑
    SUB.H A4                  ; 2A71 −СА
    BW2 .sub_l_a4             ; 2A72 УП2
    ADD.H A4                  ; 2A74 +СА
    SUBK 2                    ; 2A75 −К
    BNW1 .add_be              ; 2A76 УП0
    ADD BE                    ; 2A78 +В
    ST [position_page]        ; 2A79 ↑Я
    ADDK 1                    ; 2A7B +К
    JMP dispatch_grammar_page ; 2A7C БП

.add_be:
    ADD BE                    ; 2A7E +В
    ST [grammar_offset]       ; 2A7F ↑Я
    SUB B9                    ; 2A81 −В
    BW2 .retry_test_b3_w2     ; 2A82 УП2
    JMP dispatch_grammar_page ; 2A84 БП

.sub_l_a4:
    SUB.L A4                  ; 2A86 −МА
    BW1 .isolate_top_bit      ; 2A87 УП1
    ADD.L A4                  ; 2A89 +МА
    ADDK 1                    ; 2A8A +К
    BW1 .st_l_a4              ; 2A8B УП1
    ST.L A4                   ; 2A8D ↑МА
    ADD [$56]                 ; 2A8E +Я
    SUBK 1                    ; 2A90 −К
    BW2 .begin_load_be_into_b7 ; 2A91 УП2
    CALL load_be_into_b5      ; 2A93 ПВ
    SUB B9                    ; 2A95 −В
    BW2 .test_b3_w2           ; 2A96 УП2
    JMP dispatch_grammar_page ; 2A98 БП

.begin_load_be_into_b7:
    CALL load_be_into_b7      ; 2A9A ПВ
    SUB B9                    ; 2A9C −В
    BW2 .test_b3_w2           ; 2A9D УП2
    JMP dispatch_grammar_page ; 2A9F БП

.st_l_a4:
    ST.L A4                   ; 2AA1 ↑МА
    CALL subtract_b6_from_a2  ; 2AA2 ПВ
    JMP dispatch_grammar_page ; 2AA4 БП

.isolate_top_bit:
    ADD BE                    ; 2AA6 +В
    ANDI sign_bit             ; 2AA7 ∧
    ST B7                     ; 2AA9 ↑В
    SUB B7                    ; 2AAA −В
    BW2 .strip_high_bit       ; 2AAB УП2
    CALL mask_be_with_40      ; 2AAD ПВ
    ADD [operator_mode]       ; 2AAF +Я
    XORI $01                  ; 2AB1 ДС
    BNW1 .sub_b9              ; 2AB3 УП0
    ADD A5                    ; 2AB5 +А
    XORI $1F                  ; 2AB6 ДС
    BNW1 finish_token_translation ; 2AB8 УП0
    BANK                      ; 2ABA УСП
    CALL next_program_position ; 2ABB ПВ
    CALL restore_translation_registers ; 2ABD ПВ
    RET                       ; 2ABF ВВ

.sub_b9:
    SUB B9                    ; 2AC0 −В
    BW2 .test_b3_w2           ; 2AC1 УП2
    JMP dispatch_grammar_page ; 2AC3 БП

.strip_high_bit:
    ADD A5                    ; 2AC5 +А
    ST [translation_argument] ; 2AC6 ↑Я
    ADD A5                    ; 2AC8 +А
    ANDI magnitude_mask       ; 2AC9 ∧
    ST A5                     ; 2ACB ↑А
    ADD BE                    ; 2ACC +В
    SUB A5                    ; 2ACD −А
    SUBK 1                    ; 2ACE −К
    BW2 .sub_b2               ; 2ACF УП2
    ADDK 1                    ; 2AD1 +К
    ST B2                     ; 2AD2 ↑В
    CALL set_statement_marker ; 2AD3 ПВ
    ST.L A3                   ; 2AD5 ↑МА
    SUB B9                    ; 2AD6 −В
    BW2 .resume_test_b3_w2    ; 2AD7 УП2
    JMP read_editor_preserving_a1 ; 2AD9 БП

.resume_test_b3_w2:
    CALL test_b3_w2           ; 2ADB ПВ
    JMP read_editor_preserving_a1 ; 2ADD БП

.test_b3_w2:
    CALL test_b3_w2           ; 2ADF ПВ
    JMP dispatch_grammar_page ; 2AE1 БП

.sub_b2:
    SUB B2                    ; 2AE3 −В
    BW2 .restart_lookup       ; 2AE4 УП2
    SUB.L A3                  ; 2AE6 −МА ?
    BW1 finish_token_translation ; 2AE7 УП1 ?
    ST.L A3                   ; 2AE9 ↑МА ?
    CALL load_grammar_position ; 2AEA ПВ ?
    JMP dispatch_grammar_page ; 2AEC БП ?

.restart_lookup:
    ADD B4                    ; 2AEE +В
    ST A0                     ; 2AEF ↑А
    ST [grammar_state]        ; 2AF0 ↑Я
    JMP dispatch_grammar_page ; 2AF2 БП

; probe-tape-save · from $3FBC to RET $2AFC · ACC $00 → $00
begin_select_tape_write:
    CALL select_tape_write    ; 2AF4 ПВ
    CALL return_after_transfer ; 2AF6 ПВ
    SUBK 1                    ; 2AF8 −К
    ST A1                     ; 2AF9 ↑А
    CALL grammar_add_3        ; 2AFA ПВ
    RET                       ; 2AFC ВВ

finish_token_translation:
    BANK                      ; 2AFD УСП ?
    CALL finish_input_translation ; 2AFE ПВ ?

.org $2B00

; catalog-library-01 · from $2AAD to RET $2B0E · ACC $00 → $00
mask_be_with_40:
    ADD BE                    ; 2B00 +В
    ANDI $40                  ; 2B01 ∧
    ST B7                     ; 2B03 ↑В
    SUB B7                    ; 2B04 −В
    BW2 .add_be               ; 2B05 УП2
    ADD BE                    ; 2B07 +В
    ANDI $3F                  ; 2B08 ∧
    ST [translation_byte]     ; 2B0A ↑Я
    SUBK 1                    ; 2B0C −К
    ST.L A4                   ; 2B0D ↑МА
    RET                       ; 2B0E ВВ

.add_be:
    ADD BE                    ; 2B0F +В
    ANDI $3F                  ; 2B10 ∧
    ST BE                     ; 2B12 ↑В
    ADD BE                    ; 2B13 +В
    SUBK 2                    ; 2B14 −К
    BW2 .subtract_2_from_be   ; 2B15 УП2
    ADDK 1                    ; 2B17 +К
    ST.L A4                   ; 2B18 ↑МА
    ADD BE                    ; 2B19 +В
    ST [translation_byte]     ; 2B1A ↑Я
    RET                       ; 2B1C ВВ

.subtract_2_from_be:
    ADD BE                    ; 2B1D +В
    SUBK 2                    ; 2B1E −К
    DISPATCH $2B              ; 2B1F ПК
    .byte lo(grammar_store_cursor_page) ; 2B21 dispatch offset
    .byte lo(grammar_emit_token) ; 2B22 dispatch offset
    .byte lo(fetch_translation_argument) ; 2B23 dispatch offset
    .byte lo(grammar_store_low_digit) ; 2B24 dispatch offset
    .byte lo(remember_translation_byte) ; 2B25 dispatch offset
    .byte $5F                 ; 2B26 unclassified
    .byte lo(invoke_add_five_to_saved_start) ; 2B27 dispatch offset
    .byte lo(invoke_add_6_via_ladder) ; 2B28 dispatch offset
    .byte lo(invoke_add_seven_to_saved_start) ; 2B29 dispatch offset
    .byte lo(invoke_compare_operator_flag_with_1) ; 2B2A dispatch offset
    .byte lo(grammar_increment_by_two) ; 2B2B dispatch offset
    .byte lo(invoke_add_10_via_ladder) ; 2B2C dispatch offset
    .byte $74                 ; 2B2D unclassified
    .byte lo(invoke_add_12_via_ladder) ; 2B2E dispatch offset
    .byte lo(invoke_add_13_via_ladder) ; 2B2F dispatch offset
    .byte lo(invoke_add_fourteen_to_saved_start) ; 2B30 dispatch offset
    .byte lo(grammar_increment_by_one) ; 2B31 dispatch offset
    .byte lo(begin_translation_save) ; 2B32 dispatch offset
    .byte lo(invoke_compare_bf_with_1) ; 2B33 dispatch offset
    .byte lo(invoke_load_1_into_bf) ; 2B34 dispatch offset
    .byte lo(invoke_compare_end_marker_with_1) ; 2B35 dispatch offset
    .byte lo(grammar_add_a1)  ; 2B36 dispatch offset
    .byte lo(grammar_add_line_marker) ; 2B37 dispatch offset
    .byte lo(grammar_set_high_digit) ; 2B38 dispatch offset
    .byte lo(grammar_add_saved_start) ; 2B39 dispatch offset
    .byte lo(grammar_add_saved_digit) ; 2B3A dispatch offset
    .byte lo(grammar_advance_position) ; 2B3B dispatch offset
    .byte lo(grammar_add_workspace_byte) ; 2B3C dispatch offset
    .byte lo(invoke_test_translation_count) ; 2B3D dispatch offset
    .byte lo(invoke_compare_bf_with_01) ; 2B3E dispatch offset
    .byte lo(invoke_store_selector) ; 2B3F dispatch offset
    .byte lo(grammar_add_b1)  ; 2B40 dispatch offset
    .byte lo(grammar_add_bf)  ; 2B41 dispatch offset
    .byte lo(invoke_dispatch_by_end_marker) ; 2B42 dispatch offset
    .byte lo(grammar_select_operator_three) ; 2B43 dispatch offset
    .byte lo(invoke_dispatch_by_bf) ; 2B44 dispatch offset
    .byte lo(translate_string_literal) ; 2B45 dispatch offset
    .byte lo(enable_operator_mode) ; 2B46 dispatch offset
    .byte lo(invoke_compare_bf_with_03) ; 2B47 dispatch offset
    .byte lo(parse_slash)     ; 2B48 dispatch offset
    .byte lo(parse_asterisk)  ; 2B49 dispatch offset
    .byte lo(parse_minus)     ; 2B4A dispatch offset
    .byte lo(parse_plus)      ; 2B4B dispatch offset
    .byte lo(grammar_select_operator_one) ; 2B4C dispatch offset
    .byte lo(invoke_encode_delimiters) ; 2B4D dispatch offset
    .byte lo(invoke_compare_end_marker_with_02) ; 2B4E dispatch offset
    .byte lo(invoke_load_1_into_operator_flag) ; 2B4F dispatch offset

; catalog-workbook-acid · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $00
grammar_store_cursor_page:
    CALL select_page_and_copy_bd_to_via_a6 ; 2B50 ПВ
    RET                       ; 2B52 ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $01
grammar_emit_token:
    CALL store_token_and_retreat ; 2B53 ПВ
    RET                       ; 2B55 ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
fetch_translation_argument:
    CALL load_translation_argument ; 2B56 ПВ
    RET                       ; 2B58 ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $03
grammar_store_low_digit:
    CALL translation_store_low_a3 ; 2B59 ПВ
    RET                       ; 2B5B ВВ

; catalog-piton · first entry from $2B1F with ACC $00
remember_translation_byte:
    CALL save_translation_byte ; 2B5C ПВ
    RET                       ; 2B5E ВВ
    .byte $0C, $7D, $3B       ; 2B5F unclassified

; catalog-ochko · first entry from $2B1F with ACC $00
invoke_add_five_to_saved_start:
    CALL add_five_to_saved_start ; 2B62 ПВ
    RET                       ; 2B64 ВВ

; catalog-piton · first entry from $2B1F with ACC $00
invoke_add_6_via_ladder:
    CALL add_6_via_ladder     ; 2B65 ПВ
    RET                       ; 2B67 ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
invoke_add_seven_to_saved_start:
    CALL add_seven_to_saved_start ; 2B68 ПВ
    RET                       ; 2B6A ВВ

; catalog-library-04 · first entry from $2B1F with ACC $00
invoke_compare_operator_flag_with_1:
    CALL compare_operator_flag_with_1 ; 2B6B ПВ
    RET                       ; 2B6D ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $0A
grammar_increment_by_two:
    CALL translation_add_2    ; 2B6E ПВ
    RET                       ; 2B70 ВВ

; catalog-piton · first entry from $2B1F with ACC $00
invoke_add_10_via_ladder:
    CALL add_10_via_ladder    ; 2B71 ПВ
    RET                       ; 2B73 ВВ
    .byte $0C, $77, $3B       ; 2B74 unclassified

; catalog-workbook-acid · first entry from $2B1F with ACC $00
invoke_add_12_via_ladder:
    CALL add_12_via_ladder    ; 2B77 ПВ
    RET                       ; 2B79 ВВ

; catalog-pong · first entry from $2B1F with ACC $00
invoke_add_13_via_ladder:
    CALL add_13_via_ladder    ; 2B7A ПВ
    RET                       ; 2B7C ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
invoke_add_fourteen_to_saved_start:
    CALL add_fourteen_to_saved_start ; 2B7D ПВ
    RET                       ; 2B7F ВВ

; catalog-factory-01 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $10
grammar_increment_by_one:
    CALL translation_add_1    ; 2B80 ПВ
    RET                       ; 2B82 ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
begin_translation_save:
    CALL save_translation_a5  ; 2B83 ПВ
    RET                       ; 2B85 ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
invoke_compare_bf_with_1:
    CALL compare_bf_with_1    ; 2B86 ПВ
    RET                       ; 2B88 ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
invoke_load_1_into_bf:
    CALL load_1_into_bf       ; 2B89 ПВ
    RET                       ; 2B8B ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
invoke_compare_end_marker_with_1:
    CALL compare_end_marker_with_1 ; 2B8C ПВ
    RET                       ; 2B8E ВВ

; catalog-piton · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $15
grammar_add_a1:
    CALL translation_add_a1   ; 2B8F ПВ
    RET                       ; 2B91 ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $16
grammar_add_line_marker:
    CALL add_translation_argument ; 2B92 ПВ
    RET                       ; 2B94 ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $17
grammar_set_high_digit:
    CALL restore_format_nibble ; 2B95 ПВ
    RET                       ; 2B97 ВВ

; catalog-factory-01 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $18
grammar_add_saved_start:
    CALL translation_add_saved_start ; 2B98 ПВ
    RET                       ; 2B9A ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $19
grammar_add_saved_digit:
    CALL read_format_nibble   ; 2B9B ПВ
    RET                       ; 2B9D ВВ

; catalog-library-04 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $1A
grammar_advance_position:
    CALL translation_next_program_position ; 2B9E ПВ
    RET                       ; 2BA0 ВВ

; catalog-piton · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $1B
grammar_add_workspace_byte:
    CALL translation_add_operator_flag ; 2BA1 ПВ
    RET                       ; 2BA3 ВВ

; catalog-piton · first entry from $2B1F with ACC $00
invoke_test_translation_count:
    CALL test_translation_count ; 2BA4 ПВ
    RET                       ; 2BA6 ВВ

; catalog-adc · first entry from $2B1F with ACC $00
invoke_compare_bf_with_01:
    CALL compare_bf_with_01   ; 2BA7 ПВ
    RET                       ; 2BA9 ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
invoke_store_selector:
    CALL store_selector       ; 2BAA ПВ
    RET                       ; 2BAC ВВ

; catalog-adc · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $1F
grammar_add_b1:
    CALL statements_add_b1    ; 2BAD ПВ
    RET                       ; 2BAF ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $20
grammar_add_bf:
    CALL translation_add_bf   ; 2BB0 ПВ
    RET                       ; 2BB2 ВВ

; catalog-treasure-island · first entry from $2B1F with ACC $00
invoke_dispatch_by_end_marker:
    CALL dispatch_by_end_marker ; 2BB3 ПВ
    RET                       ; 2BB5 ВВ

; catalog-manual-boundaries · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $22
grammar_select_operator_three:
    CALL operators_add_3      ; 2BB6 ПВ
    RET                       ; 2BB8 ВВ

; catalog-factory-04 · first entry from $2B1F with ACC $00
invoke_dispatch_by_bf:
    CALL dispatch_by_bf       ; 2BB9 ПВ
    RET                       ; 2BBB ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
translate_string_literal:
    CALL copy_quoted_characters ; 2BBC ПВ
    RET                       ; 2BBE ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
enable_operator_mode:
    CALL set_operator_mode    ; 2BBF ПВ
    RET                       ; 2BC1 ВВ

; catalog-workbook-acid · first entry from $2B1F with ACC $00
invoke_compare_bf_with_03:
    CALL compare_bf_with_03   ; 2BC2 ПВ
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

; catalog-adc · first entry from $2B1F with ACC $00
invoke_encode_delimiters:
    CALL encode_delimiters    ; 2BD1 ПВ
    RET                       ; 2BD3 ВВ

; catalog-piton · first entry from $2B1F with ACC $00
invoke_compare_end_marker_with_02:
    CALL compare_end_marker_with_02 ; 2BD4 ПВ
    RET                       ; 2BD6 ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
invoke_load_1_into_operator_flag:
    CALL load_1_into_operator_flag ; 2BD7 ПВ
    RET                       ; 2BD9 ВВ

; catalog-survey1 · first entry from $2B1F with ACC $00
; Dispatch $2B1F index $2B
grammar_select_operator_one:
    CALL operators_add_1      ; 2BDA ПВ
    RET                       ; 2BDC ВВ

; probe-empty-tape · from $3F8B to RET $2BE5 · ACC $00 → $00
translation_save_work_position:
    BANK                      ; 2BDD УСП
    CALL save_work_position   ; 2BDE ПВ
    ADD A1                    ; 2BE0 +А
    ST [workspace_offset]     ; 2BE1 ↑Я
    CALL test_a3_high         ; 2BE3 ПВ
    RET                       ; 2BE5 ВВ

; observed · Write on page one and decrement A1
; Recorded calls · read before write A1, A5 · changed on return A1
write_editor_byte_and_retreat:
    BANK                      ; 2BE6 УСП
    CALL write_editor_byte    ; 2BE7 ПВ
    JMP resume_add_a1         ; 2BE9 БП

; observed · Read from page one and decrement A1
; Recorded calls · read before write A1 · changed on return A1, A5
read_editor_byte_and_retreat:
    BANK                      ; 2BEB УСП
    CALL read_editor_byte     ; 2BEC ПВ

resume_add_a1:
    ADD A1                    ; 2BEE +А
    SUBK.ST 1                 ; 2BEF −К↑
    RET                       ; 2BF0 ВВ

; Recorded calls · read before write B3, BE · changed on return A1, A5
mask_b3_with_80:
    ADD B3                    ; 2BF1 +В
    ANDI sign_bit             ; 2BF2 ∧
    BW1 store_workspace_byte_with_20 ; 2BF4 УП1

; observed · Add selector thirteen on the COS probe
select_cosine:
    ADDI $0D                  ; 2BF6 +С

; catalog-factory-06 · from $34E4 to RET $2BFF · ACC $00 → $00
store_workspace_byte_with_20:
    ADDI $20                  ; 2BF8 +С
    CALL store_workspace_byte ; 2BFA ПВ

; observed · Return the bit selected by mask $40
; Recorded calls · read before write B3
test_b3_bit_six:
    ADD B3                    ; 2BFC +В
    ANDI $40                  ; 2BFD ∧
    RET                       ; 2BFF ВВ

.org $2C00

; Recorded calls · read before write A6, A7, BD · changed on return A6
select_page_and_copy_bd_to_via_a6:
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

; catalog-library-04 · from $2BB3 to RET $2C2F · ACC $00 → $00
dispatch_by_end_marker:
    ADD [end_marker]          ; 2C0A +Я
    DISPATCH $2C              ; 2C0C ПК
    .byte lo(select_token_1d) ; 2C0E dispatch offset
    .byte lo(emit_token_0f)   ; 2C0F dispatch offset
    .byte lo(add_2_via_ladder) ; 2C10 dispatch offset
    .byte lo(emit_token_0d)   ; 2C11 dispatch offset
    .byte lo(add_0c_into_b5)  ; 2C12 dispatch offset

; catalog-survey1 · first entry from $2C0C with ACC $00
; Dispatch $2C0C index $01
emit_token_0f:
    ADDK 1                    ; 2C13 +К

; catalog-workbook-redox · first entry from $2C0C with ACC $00
add_2_via_ladder:
    ADDK 1                    ; 2C14 +К

; catalog-treasure-island · first entry from $2C14 with ACC $01
; Dispatch $2C0C index $03
emit_token_0d:
    ADDK 1                    ; 2C15 +К

; catalog-treasure-island · first entry from $2C0C with ACC $00
add_0c_into_b5:
    ADDI $0C                  ; 2C16 +С
    ST B5                     ; 2C18 ↑В
    BANK                      ; 2C19 УСП
    CALL next_program_position ; 2C1A ПВ
    ST [end_marker]           ; 2C1C ↑Я
    JMP store_token_and_retreat ; 2C1E БП

; catalog-treasure-island · first entry from $2C0C with ACC $00
; Dispatch $2C0C index $00
select_token_1d:
    ADDI $1D                  ; 2C20 +С
    JMP resume_st_b5          ; 2C22 БП

; Recorded calls · read before write A7, BB, BD, BE · changed on return A7, B5
load_be_into_b5:
    ADD BE                    ; 2C24 +В

resume_st_b5:
    ST B5                     ; 2C25 ↑В

; observed · Check the destination, write B5 at BD:A7 and retreat. In 9+3 the first bytes are $29 $14 $23.
; Store B5 through BD:A7 and retreat. With 4 KiB, $0FFE distinguishes + ($14), − ($15), × ($16) and / ($17).
store_token_and_retreat:
    CALL compare_cursor_and_destination ; 2C26 ПВ
    ADD BD                    ; 2C28 +В
    PAGE                      ; 2C29 УСМ
    ADD B5                    ; 2C2A +В
    ST [A7]                   ; 2C2B ↑(А)
    BANK                      ; 2C2C УСП
    CALL bias_cursor_by_minus_one ; 2C2D ПВ
    RET                       ; 2C2F ВВ

; Recorded calls · read before write A7, BD, BE · changed on return A7, B7
load_be_into_b7:
    ADD BE                    ; 2C30 +В
    ST B7                     ; 2C31 ↑В
    ADD A7                    ; 2C32 +А
    SUB B7                    ; 2C33 −В
    ST A7                     ; 2C34 ↑А
    BW2 .add_bd               ; 2C35 УП2
    SUBK 1                    ; 2C37 −К

.add_bd:
    ADD BD                    ; 2C38 +В
    ST BD                     ; 2C39 ↑В
    RET                       ; 2C3A ВВ

; Recorded calls · changed on return A1, B5
load_translation_argument:
    ADD [translation_argument] ; 2C3B +Я
    ST A1                     ; 2C3D ↑А
    ADDK 2                    ; 2C3E +К
    ST.H A1                   ; 2C3F ↑СА

; Recorded calls · read before write A1 · changed on return B5
translation_add_a1:
    ADD A1                    ; 2C40 +А
    ST B5                     ; 2C41 ↑В
    RET                       ; 2C42 ВВ

begin_check_next_offset:
    CALL check_next_offset    ; 2C43 ПВ
    ADD A1                    ; 2C45 +А
    ST [editor_offset]        ; 2C46 ↑Я

; Recorded calls · read before write A2, A6, A7 · changed on return A6, B7
translation_store_low_a3:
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

; Recorded calls · read before write A2, A6, B5 · changed on return A6, B7
save_translation_byte:
    ADD B5                    ; 2C6B +В
    ST [translation_byte]     ; 2C6C ↑Я
    ST [end_marker]           ; 2C6E ↑Я
    ADDK 1                    ; 2C70 +К
    JMP translation_store_low_a3 ; 2C71 БП

; catalog-factory-01 · from $2B80 to RET $2C80 · ACC $00 → $00
translation_add_1:
    ADDK 1                    ; 2C73 +К

; observed · Add fourteen through the selector ladder ending at $58
add_fourteen_to_saved_start:
    ADDK 1                    ; 2C74 +К

; catalog-pong · from $2B7A to RET $2C80 · ACC $00 → $00
add_13_via_ladder:
    ADDK 1                    ; 2C75 +К

; catalog-factory-06 · from $2B77 to RET $2C80 · ACC $00 → $00
add_12_via_ladder:
    ADDK 1                    ; 2C76 +К

; catalog-survey1 · first entry from $2C76 with ACC $02
add_11_via_ladder:
    ADDK 1                    ; 2C77 +К

; catalog-library-01 · from $2B71 to RET $2C80 · ACC $00 → $00
add_10_via_ladder:
    ADDK 1                    ; 2C78 +К

; catalog-library-02 · from $2B6E to RET $2C80 · ACC $00 → $00
translation_add_2:
    ADDK 2                    ; 2C79 +К

; observed · Add seven before storing at $58
add_seven_to_saved_start:
    ADDK 1                    ; 2C7A +К

; catalog-library-02 · from $2B65 to RET $2C80 · ACC $00 → $00
add_6_via_ladder:
    ADDK 1                    ; 2C7B +К

; observed · Add five before storing at $58
add_five_to_saved_start:
    ADDK 1                    ; 2C7C +К
    ADDK 4                    ; 2C7D +К
    ST [translation_selector] ; 2C7E ↑Я
    RET                       ; 2C80 ВВ

; Recorded calls · read before write A7 · changed on return A7
compare_end_marker_with_1:
    ADD [end_marker]          ; 2C81 +Я
    SUBK 1                    ; 2C83 −К
    BNW1 .done                ; 2C84 УП0
    BANK                      ; 2C86 УСП
    CALL next_program_position ; 2C87 ПВ
    ADD [end_marker]          ; 2C89 +Я
    DISPATCH $2C              ; 2C8B ПК
    .byte $94                 ; 2C8D unclassified
    .byte lo(translation_add_1) ; 2C8E dispatch offset
    .byte lo(add_fourteen_to_saved_start) ; 2C8F dispatch offset
    .byte lo(add_13_via_ladder) ; 2C90 dispatch offset
    .byte lo(add_12_via_ladder) ; 2C91 dispatch offset
    .byte lo(add_11_via_ladder) ; 2C92 dispatch offset
    .byte $94                 ; 2C93 unclassified

.done:
    RET                       ; 2C94 ВВ

; observed · Copy A5 into the descending program buffer until a closing quote. See ИСКРА in manual-strings.
; A5 supplies a character. A double quote terminates the copy. Follow the ИСКРА bytes at $2C9F.
copy_quoted_characters:
    ADD A5                    ; 2C95 +А
    XORI '"'                  ; 2C96 ДС
    BW1 begin_check_next_offset ; 2C98 УП1
    CALL compare_cursor_and_destination ; 2C9A ПВ
    ADD BD                    ; 2C9C +В
    PAGE                      ; 2C9D УСМ
    ADD A5                    ; 2C9E +А
    ST [A7]                   ; 2C9F ↑(А)
    BANK                      ; 2CA0 УСП
    CALL bias_cursor_by_minus_one ; 2CA1 ПВ
    ADD [editor_offset]       ; 2CA3 +Я
    ST A1                     ; 2CA5 ↑А
    CALL read_editor_byte_and_retreat ; 2CA6 ПВ
    ADD A1                    ; 2CA8 +А
    ST [editor_offset]        ; 2CA9 ↑Я
    JMP copy_quoted_characters ; 2CAB БП

; Recorded calls · changed on return A1, A7, B5, BF
compare_bf_with_03:
    ADD BF                    ; 2CAD +В
    XORI $03                  ; 2CAE ДС
    BW1 .st_bf                ; 2CB0 УП1
    BANK                      ; 2CB2 УСП
    CALL arithmetic_subtract_high_a1 ; 2CB3 ПВ
    ADD A1                    ; 2CB5 +А
    ST B5                     ; 2CB6 ↑В

.st_bf:
    ST BF                     ; 2CB7 ↑В
    JMP store_token_and_retreat ; 2CB8 БП

; Recorded calls · read before write A1, BF · changed on return A1, BF
compare_bf_with_1:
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
    CALL arithmetic_subtract_high_a1 ; 2CC6 ПВ
    ST BF                     ; 2CC8 ↑В
    RET                       ; 2CC9 ВВ

; Recorded calls · read before write B1, B2
load_b2_into_b3:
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
    CALL begin_digit_clear    ; 2CD7 ПВ

; catalog-manual-binary · from $2215 to RET $2CDF · ACC $00 → $00
sum_b1_and_b1:
    ADD B1                    ; 2CD9 +В
    ADD B1                    ; 2CDA +В
    XORI $0E                  ; 2CDB ДС
    SUBK 1                    ; 2CDD −К
    ST B5                     ; 2CDE ↑В
    RET                       ; 2CDF ВВ

; Recorded calls · read before write A7, BD · changed on return A1, A5
translation_subtract_1:
    SUBK 1                    ; 2CE0 −К
    ST A1                     ; 2CE1 ↑А
    CALL add_1_into_a5        ; 2CE2 ПВ
    CALL previous_byte_across_banks ; 2CE4 ПВ
    ADD A5                    ; 2CE6 +А
    XORI $1F                  ; 2CE7 ДС
    BNW1 .next_program_position ; 2CE9 УП0
    CALL previous_byte_across_banks ; 2CEB ПВ ?
    ADD A5                    ; 2CED +А ?
    ST B4                     ; 2CEE ↑В ?

.sub_b4:
    SUB B4                    ; 2CEF −В ?
    BW2 .invoke_grammar_add_3 ; 2CF0 УП2 ?
    CALL previous_byte_across_banks ; 2CF2 ПВ ?
    CALL write_editor_byte_and_retreat ; 2CF4 ПВ ?
    ADD B4                    ; 2CF6 +В ?
    SUBK.ST 1                 ; 2CF7 −К↑ ?
    JMP .sub_b4               ; 2CF8 БП ?

.next_program_position:
    BANK                      ; 2CFA УСП
    CALL next_program_position ; 2CFB ПВ

.invoke_grammar_add_3:
    CALL grammar_add_3        ; 2CFD ПВ
    RET                       ; 2CFF ВВ

.org $2D00
    .byte $10, $E8, $64       ; 2D00 unclassified
    .byte $0A                 ; 2D03 lookup

; catalog-factory-04 · from $201C to RET $2D19 · ACC $00 → $00
save_b4_then_sub_b4:
    ST B4                     ; 2D04 ↑В

.sub_b4:
    SUB B4                    ; 2D05 −В
    BW2 .done                 ; 2D06 УП2
    ADD B5                    ; 2D08 +В
    TABLE                     ; 2D09 ТАБ
    ADD [translation_selector] ; 2D0A +Я
    ST [translation_selector] ; 2D0C ↑Я
    BW2 .add_format_nibble    ; 2D0E УП2
    JMP .add_b4               ; 2D10 БП

.add_format_nibble:
    ADD [format_nibble]       ; 2D12 +Я ?
    ADDK.ST 1                 ; 2D14 +К↑ ?

.add_b4:
    ADD B4                    ; 2D15 +В
    SUBK.ST 1                 ; 2D16 −К↑
    JMP .sub_b4               ; 2D17 БП

.done:
    RET                       ; 2D19 ВВ

; Recorded calls · read before write A0, B9 · changed on return A0, B9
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

; Recorded calls · read before write A1, A5 · changed on return B5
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

; catalog-factory-01 · from $2B92 to RET $2D3B · ACC $00 → $00
add_translation_argument:
    ADD [translation_argument] ; 2D35 +Я
    ST.L A1                   ; 2D37 ↑МА
    ADD.L A1                  ; 2D38 +МА

store_format_nibble:
    ST [format_nibble]        ; 2D39 ↑Я
    RET                       ; 2D3B ВВ

; catalog-factory-01 · from $2B95 to RET $2D3F · ACC $00 → $00
restore_format_nibble:
    ADD [format_nibble]       ; 2D3C +Я
    ST.H A1                   ; 2D3E ↑СА
    RET                       ; 2D3F ВВ

; catalog-factory-01 · from $2B9B to RET $2D45 · ACC $00 → $00
read_format_nibble:
    ADD [format_nibble]       ; 2D40 +Я
    ST.L A1                   ; 2D42 ↑МА
    ADD A1                    ; 2D43 +А
    ST B5                     ; 2D44 ↑В
    RET                       ; 2D45 ВВ

; catalog-factory-01 · from $2B98 to RET $2D3B · ACC $00 → $00
translation_add_saved_start:
    ADD [translation_selector] ; 2D46 +Я
    JMP store_format_nibble   ; 2D48 БП

; Recorded calls · read before write A0, A7, B9, BF · changed on return A0, A7, B9, BF
compare_bf_with_01:
    ADD BF                    ; 2D4A +В
    XORI $01                  ; 2D4B ДС
    BW1 .invoke_next_program_position ; 2D4D УП1
    JMP increase_a0_by_2      ; 2D4F БП

.invoke_next_program_position:
    BANK                      ; 2D51 УСП
    CALL next_program_position ; 2D52 ПВ
    ST BF                     ; 2D54 ↑В
    RET                       ; 2D55 ВВ

; catalog-factory-01 · from $2BA1 to RET $2D3B · ACC $00 → $00
translation_add_operator_flag:
    ADD [operator_flag]       ; 2D56 +Я
    SUBK 1                    ; 2D58 −К
    BW2 .addk_1               ; 2D59 УП2
    ADDK 1                    ; 2D5B +К
    JMP store_format_nibble   ; 2D5C БП

.addk_1:
    ADDK 1                    ; 2D5E +К
    ST.L A1                   ; 2D5F ↑МА
    ADD [format_nibble]       ; 2D60 +Я
    ST.H A1                   ; 2D62 ↑СА
    CALL load_a1_into_b5      ; 2D63 ПВ
    RET                       ; 2D65 ВВ

; observed · Test the byte at $10 against one before updating A1
test_translation_count:
    ADD [operator_flag]       ; 2D66 +Я
    SUBK 1                    ; 2D68 −К
    BW2 .st_l_a1              ; 2D69 УП2
    JMP store_format_nibble   ; 2D6B БП

.st_l_a1:
    ST.L A1                   ; 2D6D ↑МА
    ADD [format_nibble]       ; 2D6E +Я
    ST.H A1                   ; 2D70 ↑СА
    CALL load_a1_into_b5      ; 2D71 ПВ
    RET                       ; 2D73 ВВ

; Recorded calls · changed on return BF
load_1_into_bf:
    ADDK 1                    ; 2D74 +К
    ST BF                     ; 2D75 ↑В
    RET                       ; 2D76 ВВ
    .byte $CF, $25, $07, $2F, $39 ; 2D77 unclassified

; Recorded calls · read before write A1, BF · changed on return A1, B1, B5, BF
translation_add_bf:
    ADD BF                    ; 2D7C +В
    DISPATCH $2D              ; 2D7D ПК
    .byte lo(initialize_marker_digit) ; 2D7F dispatch offset
    .byte lo(copy_a1_low_to_a1_high) ; 2D80 dispatch offset
    .byte lo(save_digit_mode) ; 2D81 dispatch offset
    .byte $FD                 ; 2D82 unclassified

; catalog-workbook-acid · first entry from $2D7D with ACC $00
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

; catalog-treasure-island · first entry from $2D7D with ACC $00
copy_a1_low_to_a1_high:
    ADD.L A1                  ; 2D8C +МА
    ST.H A1                   ; 2D8D ↑СА
    ADD [translation_argument] ; 2D8E +Я
    ST.L A1                   ; 2D90 ↑МА
    ADDK 2                    ; 2D91 +К
    ST BF                     ; 2D92 ↑В
    RET                       ; 2D93 ВВ

; catalog-factory-01 · first entry from $2D7D with ACC $00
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
    CALL arithmetic_subtract_high_a1 ; 2D9F ПВ
    BANK                      ; 2DA1 УСП
    CALL test_digit_mode_three ; 2DA2 ПВ
    RET                       ; 2DA4 ВВ

; catalog-library-04 · from $2B9E to RET $2DA8 · ACC $00 → $00
translation_next_program_position:
    BANK                      ; 2DA5 УСП
    CALL next_program_position ; 2DA6 ПВ
    RET                       ; 2DA8 ВВ

; Recorded calls · changed on return A1, A3, A5, B4
translation_add_workspace_offset:
    ADD [workspace_offset]    ; 2DA9 +Я
    ST A1                     ; 2DAB ↑А
    CALL save_cursor_and_registers ; 2DAC ПВ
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
    CALL save_a0_then_add_expression_cell ; 2DC9 ПВ
    CALL restore_cursor       ; 2DCB ПВ
    CALL load_output_setting  ; 2DCD ПВ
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

; catalog-library-01 · from $34C1 to RET $2DFC · ACC $00 → $00
test_b3_bit_six_and_test_w1:
    CALL test_b3_bit_six      ; 2DDE ПВ
    BW1 compare_b5_with_b2    ; 2DE0 УП1
    SUB B2                    ; 2DE2 −В
    ANDI $3F                  ; 2DE3 ∧
    ST A1                     ; 2DE5 ↑А
    ADD B5                    ; 2DE6 +В
    SUB A1                    ; 2DE7 −А
    BW2 translation_store_high_a4 ; 2DE8 УП2

; observed · Increase the high nibble selector by two then update B2
adjust_format_and_increment_b2:
    ADDK 2                    ; 2DEA +К
    ST.H A4                   ; 2DEB ↑СА
    CALL add_1_into_b2        ; 2DEC ПВ
    RET                       ; 2DEE ВВ

; catalog-adc · from $35D4 to RET $2DF2 · ACC $00 → $00
translation_store_high_a4:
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
    .byte $31, $18, $00       ; 2DFD unclassified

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
    .byte $41                 ; 2E17 unclassified
    .byte $83, $D0, $00, $83, $D0, $4E, $04, $10 ; 2E18 lookup
    .byte $BB, $43            ; 2E20 lookup
    .byte $81                 ; 2E22 unclassified
    .byte $84, $D1, $B7, $A8  ; 2E23 lookup
    .byte $41                 ; 2E27 unclassified
; 9EXP reads just these five bytes on page $2E.
exponential_suffix:
    .byte $85                 ; 2E28 lookup
    .iskra7 "XP"              ; 2E29 grammar spelling
    .byte $80, $37            ; 2E2B lookup
    .byte $0A, $0F, $24       ; 2E2D lookup
    .byte $80, $2B, $CF, $5B, $CF, $64, $B0 ; 2E30 lookup
    .byte $41                 ; 2E37 unclassified

; observed · Use A0 as the offset on ROM page $2E
; Recorded calls · read before write A0
read_power_grammar:
    ADD A0                    ; 2E38 +А
    TABLE                     ; 2E39 ТАБ
    RET                       ; 2E3A ВВ

; Recorded calls · changed on return A0, A1, A5, B2, B5
store_adjusted_b2_in_b2:
    ADD B2                    ; 2E3B +В

; Recorded calls · changed on return A0, A1, A5, B2, B5
add_1_into_b2:
    ADDK 1                    ; 2E3C +К
    ST B2                     ; 2E3D ↑В
    CALL mask_b3_with_80      ; 2E3E ПВ
    ST.L A5                   ; 2E40 ↑МА
    JMP add_a0_then_addk_1    ; 2E41 БП

; observed · Replace B2 with $3F minus B2
complement_exponent:
    ADDK 1                    ; 2E43 +К
    ST.H A2                   ; 2E44 ↑СА
    ADDI $3F                  ; 2E45 +С
    SUB B2                    ; 2E47 −В
    ST B2                     ; 2E48 ↑В
    CALL mask_b3_with_80      ; 2E49 ПВ
    ST A1                     ; 2E4B ↑А
    SUB B4                    ; 2E4C −В
    BW2 resume_addk_1         ; 2E4D УП2
    CALL translation_add_3    ; 2E4F ПВ

resume_addk_1:
    ADDK 1                    ; 2E51 +К
    ST B4                     ; 2E52 ↑В
    SUB.L A4                  ; 2E53 −МА
    BW2 finish_translation_add_low_a2 ; 2E54 УП2
    ADDI $2E                  ; 2E56 +С
    CALL store_workspace_byte ; 2E58 ПВ
    SUB.H A2                  ; 2E5A −СА
    BNW1 resume_add_b5        ; 2E5B УП0

sub_b2:
    SUB B2                    ; 2E5D −В
    BW2 add_a0_then_addk_1    ; 2E5E УП2
    ADD B2                    ; 2E60 +В
    SUBK.ST 1                 ; 2E61 −К↑
    SUB.H A2                  ; 2E62 −СА
    BNW1 sub_b4               ; 2E63 УП0
    SUB B2                    ; 2E65 −В
    BW2 resume_addk_1         ; 2E66 УП2

add_a0_then_addk_1:
    ADD A0                    ; 2E68 +А
    ADDK 1                    ; 2E69 +К
    BW2 sub_b4                ; 2E6A УП2
    ADD.L A2                  ; 2E6C +МА
    SUBK 1                    ; 2E6D −К
    ST.L A2                   ; 2E6E ↑МА
    BW2 .begin_load_via_a0_into_a5 ; 2E6F УП2
    ADDK 1                    ; 2E71 +К
    ST.L A2                   ; 2E72 ↑МА
    ADD.H [A0]                ; 2E73 +С(А)
    ST A5                     ; 2E74 ↑А
    JMP sub_b4                ; 2E75 БП

.begin_load_via_a0_into_a5:
    CALL load_via_a0_into_a5  ; 2E77 ПВ

sub_b4:
    SUB B4                    ; 2E79 −В
    BW2 resume_add_b5         ; 2E7A УП2
    CALL translation_add_3    ; 2E7C ПВ

resume_add_b5:
    ADD B5                    ; 2E7E +В
    SUBK.ST 1                 ; 2E7F −К↑
    BW2 sub_b2                ; 2E80 УП2
    ADDK 1                    ; 2E82 +К
    SUB.H A4                  ; 2E83 −СА
    BW2 finish_translation_add_low_a2 ; 2E84 УП2
    ADDI $45                  ; 2E86 +С
    CALL store_workspace_byte ; 2E88 ПВ
    ADD B3                    ; 2E8A +В
    ANDI $3F                  ; 2E8B ∧
    ST A2                     ; 2E8D ↑А
    CALL test_b3_bit_six      ; 2E8E ПВ
    BNW1 .resume_select_cosine ; 2E90 УП0
    SUBK 2                    ; 2E92 −К

.resume_select_cosine:
    CALL select_cosine        ; 2E93 ПВ
    BW1 .invoke_mask_a2_with_f8 ; 2E95 УП1
    SUB A2                    ; 2E97 −А
    ANDI $3F                  ; 2E98 ∧
    ST A2                     ; 2E9A ↑А

.invoke_mask_a2_with_f8:
    BANK                      ; 2E9B УСП
    CALL mask_a2_with_f8      ; 2E9C ПВ

; catalog-factory-06 · from $34DA to RET $2EA4 · ACC $00 → $00
translation_add_high_a2:
    ADD.H A2                  ; 2E9E +СА
    CALL save_a5_then_addk_3  ; 2E9F ПВ

; catalog-factory-06 · from $34EF to RET $2EA4 · ACC $00 → $00
translation_add_low_a2:
    ADD.L A2                  ; 2EA1 +МА
    CALL save_a5_then_addk_3  ; 2EA2 ПВ

finish_translation_add_low_a2:
    RET                       ; 2EA4 ВВ

; Static call candidate. Bank selection and return path need a trace.
translation_store_expression_cell:
    ST [expression_cell]      ; 2EA5 ↑Я ?
    ST [output_flags]         ; 2EA7 ↑Я ?
    SUBK 1                    ; 2EA9 −К ?
    ST [translation_byte]     ; 2EAA ↑Я ?
    RET                       ; 2EAC ВВ ?

; Static call candidate. Bank selection and return path need a trace.
invoke_next_program_position:
    BANK                      ; 2EAD УСП ?
    CALL next_program_position ; 2EAE ПВ ?
    CALL read_count           ; 2EB0 ПВ ?
    ADDK 1                    ; 2EB2 +К ?
    ST A6                     ; 2EB3 ↑А ?
    BANK                      ; 2EB4 УСП ?
    CALL save_work_position   ; 2EB5 ПВ ?
    CALL sum_b1_and_b1        ; 2EB7 ПВ ?
    ADD B5                    ; 2EB9 +В ?
    ST [grammar_page_code]    ; 2EBA ↑Я ?
    ADDK 1                    ; 2EBC +К ?
    ST [saved_acc]            ; 2EBD ↑Я ?
    ADD BE                    ; 2EBF +В ?
    ST BD                     ; 2EC0 ↑В ?
    RET                       ; 2EC1 ВВ ?

; inferred · Load the transfer limit into B3, set BE to one and subtract B3 from the workspace offset
compare_workspace_with_limit:
    ADD [transfer_limit]      ; 2EC2 +Я ?
    ST B3                     ; 2EC4 ↑В ?
    ADDK 1                    ; 2EC5 +К ?
    ST BE                     ; 2EC6 ↑В ?
    ADD [workspace_offset]    ; 2EC7 +Я ?
    SUB B3                    ; 2EC9 −В ?
    RET                       ; 2ECA ВВ ?

; inferred · Read the program byte then store A6 at $3A
fetch_and_save_a6:
    CALL tape_program_previous_program_byte ; 2ECB ПВ ?
    ADD A6                    ; 2ECD +А ?
    ST [translation_argument] ; 2ECE ↑Я ?
    PAGE                      ; 2ED0 УСМ ?
    ADD A1                    ; 2ED1 +А ?
    ST A6                     ; 2ED2 ↑А ?
    ADD B4                    ; 2ED3 +В ?
    ST [saved_token]          ; 2ED4 ↑Я ?
    BANK                      ; 2ED6 УСП ?
    CALL save_work_position   ; 2ED7 ПВ ?
    ADD [workspace_offset]    ; 2ED9 +Я ?
    ST A1                     ; 2EDB ↑А ?
    RET                       ; 2EDC ВВ ?

; Static call candidate. Bank selection and return path need a trace.
store_b5_and_clear_be:
    ST B5                     ; 2EDD ↑В ?
    ST BE                     ; 2EDE ↑В ?
    ADD A1                    ; 2EDF +А ?
    ST A0                     ; 2EE0 ↑А ?
    CALL begin_read_editor_byte_and_retreat ; 2EE1 ПВ ?
    RET                       ; 2EE3 ВВ ?

; Static call candidate. Bank selection and return path need a trace.
read_saved_token:
    ADD [saved_token]         ; 2EE4 +Я ?
    BANK                      ; 2EE6 УСП ?
    CALL save_b4_then_subk_1  ; 2EE7 ПВ ?
    ADD B4                    ; 2EE9 +В ?
    ADDK 1                    ; 2EEA +К ?
    ST [saved_token]          ; 2EEB ↑Я ?
    RET                       ; 2EED ВВ ?

; catalog-library-02 · from $2D71 to RET $2EF2 · ACC $00 → $00
load_a1_into_b5:
    ADD A1                    ; 2EEE +А
    ST B5                     ; 2EEF ↑В
    ST [operator_flag]        ; 2EF0 ↑Я
    RET                       ; 2EF2 ВВ
    .byte $25, $66, $31, $15, $1C ; 2EF3 unclassified

; catalog-library-01 · from $1FD6 to RET $2EFE · ACC $00 → $03
load_1_into_b0:
    ADDK 1                    ; 2EF8 +К
    ST B0                     ; 2EF9 ↑В
    ADD [editor_flags]        ; 2EFA +Я
    ADDK.ST 2                 ; 2EFC +К↑
    ADDK 3                    ; 2EFD +К
    RET                       ; 2EFE ВВ
    .byte $00                 ; 2EFF unclassified

.org $2F00

; catalog-library-01 · from $2ADB to RET $2F4F · ACC $00 → $00
test_b3_w2:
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
    BNW1 begin_statement_marker ; 2F12 УП0
    SUB B2                    ; 2F14 −В
    BW2 resume_sub_l_a3       ; 2F15 УП2
    SUB.L A3                  ; 2F17 −МА
    BW1 resume_token_translation ; 2F18 УП1

add_l_a3:
    ADD.L A3                  ; 2F1A +МА
    ADDK 1                    ; 2F1B +К
    BW1 st_l_a3               ; 2F1C УП1
    ADD B4                    ; 2F1E +В
    ST [saved_grammar_offset] ; 2F1F ↑Я
    ADD [grammar_page_code]   ; 2F21 +Я
    ST [saved_grammar_page]   ; 2F23 ↑Я

begin_statement_marker:
    CALL set_statement_marker ; 2F25 ПВ
    SUB B9                    ; 2F27 −В
    BW2 add_b3                ; 2F28 УП2
    ADDK 1                    ; 2F2A +К
    ST B2                     ; 2F2B ↑В
    ADDK 1                    ; 2F2C +К

store_grammar_state:
    ST [grammar_state]        ; 2F2D ↑Я
    RET                       ; 2F2F ВВ

resume_sub_l_a3:
    SUB.L A3                  ; 2F30 −МА
    BNW1 add_l_a3             ; 2F31 УП0
    ADD B4                    ; 2F33 +В
    ST A0                     ; 2F34 ↑А
    JMP store_grammar_state   ; 2F35 БП

add_b3:
    ADD B3                    ; 2F37 +В
    XORI $80                  ; 2F38 ДС
    BNW1 test_b3_w2           ; 2F3A УП0
    ST.L A3                   ; 2F3C ↑МА
    JMP read_descriptor_and_test ; 2F3D БП

resume_test_a3_low:
    SUB.L A3                  ; 2F3F −МА
    BW1 resume_token_translation ; 2F40 УП1

st_l_a3:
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

; Recorded calls · changed on return A0, A2, A3, B4, BB
subtract_b6_from_a2:
    ADD A2                    ; 2F50 +А
    SUB B6                    ; 2F51 −В
    SUBK 1                    ; 2F52 −К
    BW2 compare_and_update_nibble ; 2F53 УП2
    ADD B0                    ; 2F55 +В
    SUB BB                    ; 2F56 −В
    SUBK 1                    ; 2F57 −К
    BNW1 sub_l_a3             ; 2F58 УП0

; observed · Check the destination then update the low nibble of A3
compare_and_update_nibble:
    CALL save_and_compare_destination ; 2F5A ПВ

sub_l_a3:
    SUB.L A3                  ; 2F5C −МА
    ST.L A3                   ; 2F5D ↑МА
    CALL compare_cursor_and_destination ; 2F5E ПВ
    ADD BB                    ; 2F60 +В
    PAGE                      ; 2F61 УСМ
    ADD B4                    ; 2F62 +В
    CALL store_and_restore_page ; 2F63 ПВ
    ADD A0                    ; 2F65 +А
    CALL store_and_restore_page ; 2F66 ПВ
    ADD [grammar_page_code]   ; 2F68 +Я
    CALL store_and_restore_page ; 2F6A ПВ
    ADD B9                    ; 2F6C +В
    CALL store_and_restore_page ; 2F6D ПВ
    ADD B3                    ; 2F6F +В
    CALL store_and_restore_page ; 2F70 ПВ
    ADD [grammar_offset]      ; 2F72 +Я
    CALL store_and_restore_page ; 2F74 ПВ
    ADD [position_page]       ; 2F76 +Я
    CALL store_and_restore_page ; 2F78 ПВ
    ADD B2                    ; 2F7A +В
    CALL store_and_restore_page ; 2F7B ПВ
    ST [A2]                   ; 2F7D ↑(А)
    CALL advance_destination_pointer ; 2F7E ПВ
    ADD BE                    ; 2F80 +В
    ST A0                     ; 2F81 ↑А
    ADD [translation_byte]    ; 2F82 +Я
    ST [grammar_page_code]    ; 2F84 ↑Я
    ST [grammar_state]        ; 2F86 ↑Я
    ST B4                     ; 2F88 ↑В
    RET                       ; 2F89 ВВ

; probe-tape-load · from $370B to RET $2F92 · ACC $00 → $00
read_tape_setting:
    ADD [tape_read_setting]   ; 2F8A +Я
    CALL select_tape_read     ; 2F8C ПВ

; observed · Set A1 to $FF and read backwards
; Recorded calls · changed on return A1, A5
read_last_editor_byte:
    SUBK 1                    ; 2F8E −К
    ST A1                     ; 2F8F ↑А
    CALL read_editor_byte_and_retreat ; 2F90 ПВ
    RET                       ; 2F92 ВВ

; Recorded calls · read before write A1 · changed on return A1, A5
grammar_add_16_then_add_a1:
    CALL grammar_add_16       ; 2F93 ПВ

.add_a1:
    ADD A1                    ; 2F95 +А
    ADDK 1                    ; 2F96 +К
    BW2 .done                 ; 2F97 УП2
    CALL grammar_store_a5     ; 2F99 ПВ
    JMP .add_a1               ; 2F9B БП

.done:
    RET                       ; 2F9D ВВ

; catalog-factory-06 · from $2E9F to RET $2FD8 · ACC $05 → $00
save_a5_then_addk_3:
    ST A5                     ; 2F9E ↑А

; Recorded calls · read before write A5, BE · changed on return A1, A5
translation_add_3:
    ADDK 3                    ; 2F9F +К
    ST.H A5                   ; 2FA0 ↑СА

; catalog-library-01 · from $344D to RET $2FD8 · ACC $00 → $00
load_a5_into_a5:
    ADD A5                    ; 2FA1 +А

; observed · Write ACC at the address formed from BE and $78
; Recorded calls · read before write BE · changed on return A1, A5
store_workspace_byte:
    ST A5                     ; 2FA2 ↑А
    ADD [workspace_offset]    ; 2FA3 +Я
    ST A1                     ; 2FA5 ↑А
    ADD BE                    ; 2FA6 +В
    PAGE                      ; 2FA7 УСМ
    ADD A5                    ; 2FA8 +А
    ST [A1]                   ; 2FA9 ↑(А)
    CALL retreat_workspace_pointer ; 2FAA ПВ

; observed · Compare the limits set at $3A15 and $3A18 with A1 and BE
; Recorded calls · read before write A1
check_editor_bounds:
    ADD [editor_limit]        ; 2FAC +Я
    SUB A1                    ; 2FAE −А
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
    ADD [translation_byte]    ; 2FC0 +Я ?
    ADDK 1                    ; 2FC2 +К ?
    BW2 finish_argument_copy  ; 2FC3 УП2 ?
    ADD.H A4                  ; 2FC5 +СА ?
    ANDI $08                  ; 2FC6 ∧ ?
    BW1 copy_translation_argument ; 2FC8 УП1 ?

; inferred · Initialize the long digit group through the lower bank
prepare_long_group_across_banks:
    BANK                      ; 2FCA УСП ?
    CALL initialize_long_group ; 2FCB ПВ ?

.repeat:
    CALL begin_load_08_into_bf ; 2FCD ПВ ?
    ADD BD                    ; 2FCF +В ?
    ST B4                     ; 2FD0 ↑В ?
    JMP .repeat               ; 2FD1 БП ?

; catalog-adc · first entry from $3A55 with ACC $00
copy_translation_argument:
    ADD [translation_argument] ; 2FD3 +Я
    ST A6                     ; 2FD5 ↑А
    CALL invoke_restore_work_position ; 2FD6 ПВ

finish_argument_copy:
    RET                       ; 2FD8 ВВ

; Recorded calls · read before write A0 · changed on return A0, A5
translation_store_low_via_a0:
    ST.L [A0]                 ; 2FD9 ↑М(А)

; Recorded calls · read before write A0 · changed on return A0, A5
load_via_a0_into_a5:
    ADD [A0]                  ; 2FDA +(А)
    ST A5                     ; 2FDB ↑А
    ADD A5                    ; 2FDC +А

; Recorded calls · read before write A0 · changed on return A0
save_via_a0_then_add_a0:
    ST [A0]                   ; 2FDD ↑(А)
    ADD A0                    ; 2FDE +А
    SUBK.ST 1                 ; 2FDF −К↑
    RET                       ; 2FE0 ВВ

; catalog-manual-binary · from $2381 to RET $2FEA · ACC $00 → $41
save_bf_then_read_workspace_byte:
    ST BF                     ; 2FE1 ↑В
    CALL read_workspace_byte  ; 2FE2 ПВ
    ADD A5                    ; 2FE4 +А
    ANDI sign_bit             ; 2FE5 ∧
    ST B3                     ; 2FE7 ↑В
    ADD A5                    ; 2FE8 +А
    SUB B3                    ; 2FE9 −В
    RET                       ; 2FEA ВВ

; catalog-manual-binary · from $2384 to RET $2FFC · ACC $00 → $00
load_be_into_a7:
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
    CALL begin_long_clear     ; 2FF7 ПВ

; Recorded calls · changed on return BF
load_08_into_bf:
    ADDI $08                  ; 2FF9 +С
    ST BF                     ; 2FFB ↑В
    RET                       ; 2FFC ВВ

resume_token_translation:
    BANK                      ; 2FFD УСП
    CALL finish_input_translation ; 2FFE ПВ
