; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Packed arithmetic selectors, function evaluation and saved registers
; ====================================================================

; Focus · Math selectors · Read high and low nibbles in the order selected by B5.
.org $3900
; Two selectors per byte. Bytes $3923–$39EF match trainer $0126–$01F2.
math_selectors:
; SQR(9) and SQR(2) each take 61 nibble selections from this entry.
    .nibbles "697F0BE0E7937B17" ; 3900 packed selectors
    .nibbles "090A187467A28DEA" ; 3908 packed selectors
    .nibbles "6B3C6B186B1849CC" ; 3910 packed selectors
    .nibbles "1A687A57CAC6B206" ; 3918 packed selectors
; COS(9) begins at $3923 and SIN(9) at $3926. Their selector paths overlap.
    .nibbles "95A707CB609FA269" ; 3920 packed selectors
    .nibbles "E97E12E709E99FE7" ; 3928 packed selectors
    .nibbles "349E179D9FA2E73C" ; 3930 packed selectors
    .nibbles "9F179DDE7D371859" ; 3938 packed selectors
    .nibbles "01BD588626119807" ; 3940 packed selectors
    .nibbles "8A01647C01746C01" ; 3948 packed selectors
    .nibbles "647972701870746C" ; 3950 packed selectors
    .nibbles "BB62691178C63972" ; 3958 packed selectors
    .nibbles "7811696F07B74B00" ; 3960 packed selectors
    .nibbles "B01E66ED14686D48" ; 3968 packed selectors
    .nibbles "7260196180479BDF" ; 3970 packed selectors
    .nibbles "0888AE9F1E6CB76F" ; 3978 packed selectors
    .nibbles "0EC7F0C06E08F761" ; 3980 packed selectors
    .nibbles "E0937BAE08F0B86B" ; 3988 packed selectors
; LN(9) starts here. Compare the trainer at $0193.
    .nibbles "97E094FE7B427487" ; 3990 packed selectors
    .nibbles "9107871146901BDF" ; 3998 packed selectors
; EXP(1) first reads $39A5. The trainer reads the corresponding byte at $01A8.
    .nibbles "89DB508877C69D86" ; 39A0 packed selectors
    .nibbles "E1AE9D7871197B26" ; 39A8 packed selectors
    .nibbles "D16185A29BD58116" ; 39B0 packed selectors
    .nibbles "91747386B38A0C01" ; 39B8 packed selectors
    .nibbles "1CBC79BC647C0114" ; 39C0 packed selectors
; Small HIP SIN and HIP TAN start at $39CA.low. Compare П10 $01CD.
    .nibbles "67A2CA29BD597278" ; 39C8 packed selectors
    .nibbles "AE0160C54E727864" ; 39D0 packed selectors
    .nibbles "4035602560157C72" ; 39D8 packed selectors
    .nibbles "786A445045635035" ; 39E0 packed selectors
    .nibbles "6A30CDBE7E0BEC93" ; 39E8 packed selectors

; B5 selects a packed byte. Toggle A4.H between 0 and 1. Return the high
; nibble for 0 → 1. Return the low nibble and advance B5 for 1 → 0. A2 holds the byte.
; Contract · Bank one. Add B5 to ACC modulo 256 and read $39:offset
;   into A2. Toggle bit four of A4. If the high digit becomes zero,
;   increment B5 and take A2.low. Otherwise take A2.high. Return the
;   digit in ACC with both flags clear. PAGE survives. Compare П10 $01F3.
read_math_nibble:
.scope
.reg selector_offset, B5
.reg selector_pair, A2
.reg nibble_phase, A4
    ADD selector_offset       ; 39F0 +В
    TABLE                     ; 39F1 ТАБ
    ST selector_pair          ; 39F2 ↑А
    ADD.H nibble_phase        ; 39F3 +СА
    XORI $01                  ; 39F4 ДС
    ST.H nibble_phase         ; 39F6 ↑СА
    BNW1 .read_high_nibble    ; 39F7 УП0
    ADD selector_offset       ; 39F9 +В
    ADDK.ST 1                 ; 39FA +К↑
    ADD.L selector_pair       ; 39FB +МА
    RET                       ; 39FC ВВ

.read_high_nibble:
    ADD.H selector_pair       ; 39FD +СА
    RET                       ; 39FE ВВ
.endscope
    .byte $00                 ; 39FF unclassified

; Focus · Math workspace · Trace output settings across the helper calls.
.org $3A00
; Column order matches П10 $0018, including the two angular conversions.
; B5 counts bytes from $3900. See the matching control column at $3B00.
    .byte $58, $5E, $68       ; 3A00 lookup · ARC SIN, COS, TAN
    .byte $A5, $A5, $A5       ; 3A03 lookup · HIP SIN, COS, TAN
    .byte $00, $A5            ; 3A06 lookup · SQR, EXP
    .byte $26, $23, $27, $90  ; 3A08 lookup · SIN, COS, TAN, LN
    .byte $12, $1C, $7E       ; 3A0C lookup · ГР, РГ, power
    .byte $00                 ; 3A0F unclassified

; Contract · Use output_setting to establish the editor limit and minimum before filling the field.
prepare_scientific_output:
    ADD [output_setting]      ; 3A10 +Я
    ST B4                     ; 3A12 ↑В
    SUBK 1                    ; 3A13 −К
    SUB B4                    ; 3A14 −В
    ST [editor_limit]         ; 3A15 ↑Я
    ADDK 1                    ; 3A17 +К
    ST [editor_minimum]       ; 3A18 ↑Я
    BANK                      ; 3A1A УСП
    CALL fill_editor_with_spaces ; 3A1B ПВ
    PAGE                      ; 3A1D УСМ
    ADD A1                    ; 3A1E +А
    ST [workspace_offset]     ; 3A1F ↑Я
    ADDK 1                    ; 3A21 +К
    ST BE                     ; 3A22 ↑В
    ST [$56]                  ; 3A23 ↑Я
    RET                       ; 3A25 ВВ

; Contract · Select the $88 transfer setup across banks and prepare the second group copy.
prepare_math_copy:
    BANK                      ; 3A26 УСП
    CALL load_88_into_bf      ; 3A27 ПВ
    BANK                      ; 3A29 УСП
    CALL prepare_second_group_copy ; 3A2A ПВ
    RET                       ; 3A2C ВВ

; Static call candidate. Bank selection and return path need a trace.
classify_hex_digit:
    ST B4                     ; 3A2D ↑В ?
    ADD B4                    ; 3A2E +В ?
    ADDI $F6                  ; 3A2F +С ?
    BW2 .adjust_hex_letter    ; 3A31 УП2 ?

.emit_digit:
    ADD B4                    ; 3A33 +В ?
    ADDI $30                  ; 3A34 +С ?
    CALL store_workspace_byte ; 3A36 ПВ ?
    RET                       ; 3A38 ВВ ?

.adjust_hex_letter:
    ADDI $07                  ; 3A39 +С ?
    JMP .emit_digit           ; 3A3B БП ?

; observed · Add mask $0A before writing the workspace byte
store_workspace_control:
    CALL translation_add_workspace_offset ; 3A3D ПВ
    ORI $0A                   ; 3A3F ∨
    CALL store_workspace_byte ; 3A41 ПВ
    ORI $0D                   ; 3A43 ∨
    CALL store_workspace_byte ; 3A45 ПВ
    CALL translation_add_workspace_offset ; 3A47 ПВ
    RET                       ; 3A49 ВВ

; Contract · Initialize the eight-byte group transfer before stepping the workspace.
start_eight_byte_transfer:
    CALL load_08_into_bf      ; 3A4A ПВ
    BANK                      ; 3A4C УСП
    CALL load_1_into_b5       ; 3A4D ПВ
    ADD BD                    ; 3A4F +В
    ADDK.ST 1                 ; 3A50 +К↑
    ADD A6                    ; 3A51 +А
    SUBK.ST 1                 ; 3A52 −К↑
    BW2 finish_retreat_workspace_pointer ; 3A53 УП2
    CALL copy_translation_argument ; 3A55 ПВ

; observed · Read through BE and the offset at $78
; Contract · Load A1 from workspace_offset and check its bounds before selecting page BE for the read.
read_workspace_byte:
    ADD [workspace_offset]    ; 3A57 +Я
    ST A1                     ; 3A59 ↑А
    CALL check_editor_bounds  ; 3A5A ПВ
    ADD BE                    ; 3A5C +В
    PAGE                      ; 3A5D УСМ
    ADD [A1]                  ; 3A5E +(А)

; observed · Save A5 and decrement BE:A1 with borrow
retreat_workspace_pointer:
    ST A5                     ; 3A5F ↑А
    PAGE                      ; 3A60 УСМ
    ADD A1                    ; 3A61 +А
    SUBK.ST 1                 ; 3A62 −К↑
    BW2 .save_workspace_offset ; 3A63 УП2
    ADD BE                    ; 3A65 +В
    SUBK.ST 1                 ; 3A66 −К↑

.save_workspace_offset:
    ADD A1                    ; 3A67 +А
    ST [workspace_offset]     ; 3A68 ↑Я

finish_retreat_workspace_pointer:
    RET                       ; 3A6A ВВ

; Contract · Enter bank one via $1BF1 or $1D5A. A5.low receives
;   low(ACC + A5.low − A3.low), e.g. 8 − 5 = 3 for HIP SIN.
;   Clear A3.low and load B5 from the first row. $3B1E takes the
;   second row. Compare П10 $005F, where the index arrives in ACC.
;   HIP SIN does not pop back to $1BF3. Follow $3AB1 to the scan.
start_scientific_function:
.scope
.reg function_digit, A5
.reg function_bias, A3
.reg selector_offset, B5
    ADD.L function_digit      ; 3A6B +МА
    SUB.L function_bias       ; 3A6C −МА
    ST.L function_digit       ; 3A6D ↑МА
    ST.L function_bias        ; 3A6E ↑МА
    ADD.L function_digit      ; 3A6F +МА
    TABLE                     ; 3A70 ТАБ
    ST selector_offset        ; 3A71 ↑В
    CALL select_scientific_control ; 3A72 ПВ
.endscope

; Contract · Isolate the low bit of pending_lines before deciding whether to decrement.
test_pending_parity:
    ADD [pending_lines]       ; 3A74 +Я
    ANDI $01                  ; 3A76 ∧
    BNW1 begin_decrement_pending_lines ; 3A78 УП0
    BANK                      ; 3A7A УСП
    CALL subtract_b1_from_10  ; 3A7B ПВ
    ADD [math_page]           ; 3A7D +Я
    PAGE                      ; 3A7F УСМ
    ADD [A1]                  ; 3A80 +(А)
    ST A7                     ; 3A81 ↑А
    ADD B1                    ; 3A82 +В
    ADDK.ST 1                 ; 3A83 +К↑
    ADD [position_low]        ; 3A84 +Я
    ANDI low_nibble_mask      ; 3A86 ∧
    XORI $0E                  ; 3A88 ДС
    BNW1 .set_long_mode       ; 3A8A УП0
    ADDK 1                    ; 3A8C +К

.set_long_mode:
    ADDI $06                  ; 3A8D +С
    ST.L A3                   ; 3A8F ↑МА
    BANK                      ; 3A90 УСП
    CALL select_long_digit_group ; 3A91 ПВ
    ST.L A5                   ; 3A93 ↑МА
    ST A4                     ; 3A94 ↑А
    ADD [position_low]        ; 3A95 +Я
    SUBK 3                    ; 3A97 −К
    BW1 begin_store_and_finish_math_group ; 3A98 УП1
    ADD [position_low]        ; 3A9A +Я
    ANDI sign_bit             ; 3A9C ∧
    ADD B2                    ; 3A9E +В
    ST B2                     ; 3A9F ↑В
    ADD [position_low]        ; 3AA0 +Я
    ANDI low_nibble_mask      ; 3AA2 ∧
    XORI $01                  ; 3AA4 ДС
    BNW1 begin_store_and_finish_math_group ; 3AA6 УП0
    ADD B2                    ; 3AA8 +В
    ANDI sign_bit             ; 3AA9 ∧
    BW1 begin_store_and_finish_math_group ; 3AAB УП1
    ADDI $0E                  ; 3AAD +С ?
    CALL bias_long_column_index ; 3AAF ПВ ?

; Contract · From $3BE0 with ACC zero, pass $C0 to $151F in bank
;   zero. That stores BF and clears A3.low and PAGE. With a single
;   HIP SIN assignment $152A dispatches to $1B56, retaining the group
;   at zero and the B2 header for $1791. Compare П10 $07EB.
;   The power entry at $3AB6 is a separate path.
deliver_scientific_result:
    ORI $C0                   ; 3AB1 ∨
    BANK                      ; 3AB3 УСП
    CALL store_statement_flags ; 3AB4 ПВ

; Contract · With ACC zero, save the base sign from B2 in $0037.
;   Set up the second digit group and both offsets across the bank.
;   A2 and A6 change. Enter clear_math_sign to strip the working sign.
;   For (−3)^12 the saved $80 survives the divisions by one and two.
save_power_sign:
    ADD B2                    ; 3AB6 +В
    ANDI sign_bit             ; 3AB7 ∧
    ST [power_sign_state]     ; 3AB9 ↑Я
    ADD BB                    ; 3ABB +В
    ST A2                     ; 3ABC ↑А
    ORI $08                   ; 3ABD ∨
    SUB B1                    ; 3ABF −В
    ADD B7                    ; 3AC0 +В
    BANK                      ; 3AC1 УСП
    CALL save_destination_offset ; 3AC2 ПВ
    BANK                      ; 3AC4 УСП
    CALL prepare_second_group_copy ; 3AC5 ПВ
    BANK                      ; 3AC7 УСП
    CALL prompts_math_set_bits_08 ; 3AC8 ПВ
    BANK                      ; 3ACA УСП
    CALL subtract_b1_from_10  ; 3ACB ПВ
    ADD BB                    ; 3ACD +В
    ST A2                     ; 3ACE ↑А
    ADD A1                    ; 3ACF +А
    ADDK 1                    ; 3AD0 +К
    BANK                      ; 3AD1 УСП
    CALL save_destination_offset ; 3AD2 ПВ
    ST A6                     ; 3AD4 ↑А
    JMP clear_math_sign       ; 3AD5 БП

; Contract · Selector eight leaves ACC zero. Replace the saved $80 at
;   $0037 with zero after the even exponent test. The next CALL sets
;   A5.low to nine. In (−3)^12 selector nine reaches $3ADB via $3EFC.
clear_even_power_sign:
    ST [power_sign_state]     ; 3AD7 ↑Я
    CALL select_math_digit    ; 3AD9 ПВ

; Contract · Selector nine advances $0037 before masking B2. With the
;   zero from selector eight, ADDK.ST makes the stored byte one and
;   leaves ACC zero. Continue through the shared group setup at $3AE2.
clear_power_sign:
    ADD [power_sign_state]    ; 3ADB +Я
    ADDK.ST 1                 ; 3ADD +К↑

clear_math_sign:
    ADD B2                    ; 3ADE +В
    ANDI magnitude_mask       ; 3ADF ∧
    ST B2                     ; 3AE1 ↑В
    CALL load_bb_into_a2      ; 3AE2 ПВ

; Static call candidate. Bank selection and return path need a trace.
increase_a5_by_2:
    ADD A5                    ; 3AE4 +А · p7-514
    ADDK.ST 2                 ; 3AE5 +К↑ · p7-514
    BANK                      ; 3AE6 УСП · p7-514
    CALL select_long_digit_group ; 3AE7 ПВ · p7-514
    ADDK 1                    ; 3AE9 +К · p7-514
    CALL increment_high_digit_and_step ; 3AEA ПВ · p7-514

; Contract · Derive the operand offset from B1 before reading the selected page.
fetch_paged_math_operand:
    BANK                      ; 3AEC УСП
    CALL subtract_b1_from_10  ; 3AED ПВ
    ADD [math_page]           ; 3AEF +Я
    PAGE                      ; 3AF1 УСМ
    ADD [A1]                  ; 3AF2 +(А)
    ST A7                     ; 3AF3 ↑А
    ADD B1                    ; 3AF4 +В
    ADDK.ST 1                 ; 3AF5 +К↑
    BANK                      ; 3AF6 УСП
    CALL report_function_failure ; 3AF7 ПВ

begin_decrement_pending_lines:
    CALL decrement_pending_lines ; 3AF9 ПВ

begin_store_and_finish_math_group:
    CALL store_and_finish_math_group ; 3AFB ПВ
    CALL set_statement_marker ; 3AFD ПВ ?
    .byte $00                 ; 3AFF unclassified

; Focus · Math control · Follow the digit lookup through the selected continuation.
.org $3B00
; Same column order as $3A00. A4.high selects the first half, A4.low
; participates in the later continuation index at $3EB7. Compare П10 $0028.
    .byte $07, $17, $07, $10, $11, $13, $13, $12 ; 3B00 lookup
    .byte $0C, $1C, $08, $00, $00, $10, $00 ; 3B08 lookup
    .byte $13                 ; 3B0F unclassified

; Static call candidate. Bank selection and return path need a trace.
begin_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3B10 ПВ ?
    ADD A5                    ; 3B12 +А ?
    CALL save_media_b4        ; 3B13 ПВ ?
    CALL translation_save_work_position ; 3B15 ПВ ?
    ADD [saved_b4]            ; 3B17 +Я ?
    ST A5                     ; 3B19 ↑А ?
    BANK                      ; 3B1A УСП ?
    CALL reject_empty_subroutine_key ; 3B1B ПВ ?
    RET                       ; 3B1D ВВ ?

; observed · Select the initial half and continuation for a scientific function
; Contract · From $3A72 with ACC zero, bank one. Use A5.low to
;   fetch A4. Decrement B1, then examine the scale in B2. With the
;   sign masked away, byte(e + $C0) + $C1 carries for e = 0…63 or
;   127. Otherwise test for HIP SIN and HIP TAN as at П10 $0074.
;   The selector loop uses all three groups, A0…A7, B0…B5 and flags.
;   A normal HIP result continues through $3AB1. A range failure
;   can report error 28 via $13DC instead of assigning the variable.
select_scientific_control:
.scope
.reg function_digit, A5
.reg guard_boundary, B1
.reg scale_header, B2
.reg selector_control, A4
    ADD.L function_digit      ; 3B1E +МА
    TABLE                     ; 3B1F ТАБ
    ST selector_control       ; 3B20 ↑А
    ADD guard_boundary        ; 3B21 +В
    SUBK.ST 1                 ; 3B22 −К↑
    ADD scale_header          ; 3B23 +В
    ANDI magnitude_mask       ; 3B24 ∧
    ADDI $C0                  ; 3B26 +С
    ADDI $C1                  ; 3B28 +С
    BW2 .save_position_page   ; 3B2A УП2
    ADD.L function_digit      ; 3B2C +МА
    XORI $03                  ; 3B2D ДС
    BW1 .small_hyperbolic     ; 3B2F УП1
    ADD.L function_digit      ; 3B31 +МА
    XORI $05                  ; 3B32 ДС
    BNW1 .save_position_page  ; 3B34 УП0
    ADDK 1                    ; 3B36 +К
.endscope

; Entry · HIP SIN leaves ACC zero at $3B2F. HIP TAN supplies one
;   at $3B36. Start at $39CA.low in either case. The A4 store
;   clears ACC before ORI, so only A4 distinguishes $19 from $1A.
.small_hyperbolic:
.scope
.reg selector_control, A4
.reg selector_offset, B5
    ADDI $19                  ; 3B37 +С
    ST selector_control       ; 3B39 ↑А
    ORI $CA                   ; 3B3A ∨
    ST selector_offset        ; 3B3C ↑В
.endscope

; Entry · Save A6 at position_page and A7 on math_page at
;   the offset computed by $1A9F. Zero both registers. Save sign
;   plus function at position_low and clear pending_lines for the
;   stream. These offsets have different uses outside arithmetic.
.save_position_page:
    ADD A6                    ; 3B3D +А
    ST [position_page]        ; 3B3E ↑Я
    BANK                      ; 3B40 УСП
    CALL subtract_b1_from_10  ; 3B41 ПВ
    ADD [math_page]           ; 3B43 +Я
    PAGE                      ; 3B45 УСМ
    ADD A7                    ; 3B46 +А
    ST [A1]                   ; 3B47 ↑(А)
    ST A6                     ; 3B48 ↑А
    ST A7                     ; 3B49 ↑А
    ADD B2                    ; 3B4A +В
    ANDI sign_bit             ; 3B4B ∧
    ADD.L A5                  ; 3B4D +МА
    ST [position_low]         ; 3B4E ↑Я
    ST [pending_lines]        ; 3B50 ↑Я

; Contract · ACC zero. Read through B5 and A4.high, reset PAGE,
;   and keep the returned digit in A5.low. W1 at $3B5A comes from
;   adding nine before the store. Digits below seven pass unchanged
;   through $3B6B in mode zero. Otherwise set A5.low and A2.low to
;   digit − 7 for the nine-way dispatch. Compare П10 $0094.
next_scientific_operation:
    CALL read_math_nibble     ; 3B52 ПВ
    ST.L A5                   ; 3B54 ↑МА
    PAGE                      ; 3B55 УСМ
    ORI $09                   ; 3B56 ∨
    ADD.L A5                  ; 3B58 +МА
    ST.L A2                   ; 3B59 ↑МА
    BNW1 test_a3_low          ; 3B5A УП0
    ADD.L A2                  ; 3B5C +МА
    ST.L A5                   ; 3B5D ↑МА
    ADD.L A2                  ; 3B5E +МА
    DISPATCH $3B              ; 3B5F ПК
    .byte lo(remaining_group_digits) ; 3B61 dispatch offset
    .byte lo(adjust_and_lookup_result) ; 3B62 dispatch offset
    .byte lo(restore_math_position) ; 3B63 dispatch offset
    .byte lo(select_and_run_math_column) ; 3B64 dispatch offset
    .byte lo(run_math_action) ; 3B65 dispatch offset
    .byte lo(test_a7_before_translation) ; 3B66 dispatch offset
    .byte lo(translate_result_twice) ; 3B67 dispatch offset
    .byte lo(advance_math_mode) ; 3B68 dispatch offset
    .byte lo(advance_math_mode) ; 3B69 dispatch offset

; Contract · Advance the mode digit before selecting the long digit group.
advance_math_mode:
    ADDK 1                    ; 3B6A +К

; Contract · Set the low mode digit in A3 before the long-group setup.
test_a3_low:
    ST.L A3                   ; 3B6B ↑МА

; Contract · Select the long digit group before reading the next math selector.
clear_and_read_math_selector:
    BANK                      ; 3B6C УСП
    CALL select_long_digit_group ; 3B6D ПВ
    CALL read_math_nibble     ; 3B6F ПВ
    DISPATCH $3B              ; 3B71 ПК
    .byte lo(store_and_finish_math_group) ; 3B73 dispatch offset
    .byte lo(increment_high_digit_and_step) ; 3B74 dispatch offset
    .byte lo(write_high_digit_three) ; 3B75 dispatch offset
    .byte lo(write_high_digit_five) ; 3B76 dispatch offset
    .byte lo(write_high_digit_seven) ; 3B77 dispatch offset
    .byte lo(write_high_digit_nine) ; 3B78 dispatch offset
    .byte lo(remaining_group_digits) ; 3B79 dispatch offset
    .byte lo(check_b5_threshold) ; 3B7A dispatch offset
    .byte lo(translate_digit_pair) ; 3B7B dispatch offset
    .byte lo(select_and_run_math_column) ; 3B7C dispatch offset
    .byte lo(lookup_and_store_math_pair) ; 3B7D dispatch offset
    .byte lo(prepare_result_table_index) ; 3B7E dispatch offset
    .byte lo(advance_math_lookup) ; 3B7F dispatch offset
    .byte lo(step_to_math_operand) ; 3B80 dispatch offset
    .byte lo(clear_and_read_math_selector) ; 3B81 dispatch offset
    .byte lo(read_math_operand) ; 3B82 dispatch offset

; Contract · Store the group byte through A0 and pass the zero exponent code $40 to the finish path.
store_and_finish_math_group:
    PAGE                      ; 3B83 УСМ
    ST [A0]                   ; 3B84 ↑(А)
    ADDI $40                  ; 3B85 +С
    JMP finish_math_digit_group ; 3B87 БП

; Entries at $3B89–$3B8D add 9, 7, 5, 3 or 1 to incoming ACC before the high-nibble write.
; Contract · Enter the odd-digit ladder at nine with zero ACC.
write_high_digit_nine:
    ADDK 2                    ; 3B89 +К

; Contract · Enter the odd-digit ladder at seven with zero ACC.
write_high_digit_seven:
    ADDK 2                    ; 3B8A +К

; Contract · Enter the odd-digit ladder at five with zero ACC.
write_high_digit_five:
    ADDK 2                    ; 3B8B +К

; Contract · Enter the odd-digit ladder at three with zero ACC.
write_high_digit_three:
    ADDK 2                    ; 3B8C +К

; observed · Write through A0 and resume the digit loop
increment_high_digit_and_step:
    ADDK 1                    ; 3B8D +К
    ST.H [A0]                 ; 3B8E ↑С(А)
    SUB.L A3                  ; 3B8F −МА

; Contract · Save the incoming byte in B3 and clear the low digit before stepping the group.
finish_math_digit_group:
    ST B3                     ; 3B90 ↑В
    ST.L [A0]                 ; 3B91 ↑М(А)
    BANK                      ; 3B92 УСП
    CALL step_digit_group     ; 3B93 ПВ

dispatch_math_result:
    ADD.L A5                  ; 3B95 +МА
    DISPATCH $15              ; 3B96 ПК
    .byte lo(add_and_dispatch_result) ; 3B98 dispatch offset
    .byte lo(subtract_and_dispatch_result) ; 3B99 dispatch offset
    .byte lo(interpreter_multiply_path) ; 3B9A dispatch offset
    .byte lo(run_digit_selector) ; 3B9B dispatch offset
    .byte lo(execute_division) ; 3B9C dispatch offset
    .byte lo(swap_decimal_result) ; 3B9D dispatch offset
    .byte lo(dispatch_integer_quotient) ; 3B9E dispatch offset
    .byte lo(evaluate_greater_than) ; 3B9F dispatch offset
    .byte lo(evaluate_equal)  ; 3BA0 dispatch offset
    .byte lo(reset_index_and_select_digit) ; 3BA1 dispatch offset
    .byte lo(select_math_digit_across_banks) ; 3BA2 dispatch offset
    .byte lo(set_decimal_control_flags) ; 3BA3 possible offset for $3B96
    .byte lo(set_decimal_control_flags) ; 3BA4 dispatch offset

; Contract · Prepare a second group copy across banks before restoring the arguments.
reload_math_arguments:
    BANK                      ; 3BA5 УСП
    CALL prepare_second_group_copy ; 3BA6 ПВ
    JMP next_scientific_operation ; 3BA8 БП

; Dispatch $3B71 index $07
check_b5_threshold:
    SUB B5                    ; 3BAA −В
    ADDI $E8                  ; 3BAB +С
    BW2 subtract_b1_from_07   ; 3BAD УП2
    JMP bias_math_position    ; 3BAF БП · p7-940

; Contract · Decrement the pending count before the next scientific operation.
decrement_pending_lines:
    ADD [pending_lines]       ; 3BB1 +Я
    SUBK.ST 1                 ; 3BB3 −К↑
    ORI $12                   ; 3BB4 ∨
    ST A4                     ; 3BB6 ↑А
    ST A6                     ; 3BB7 ↑А
    ADDK 2                    ; 3BB8 +К
    ST.L A5                   ; 3BB9 ↑МА

bias_math_position:
    ORI $09                   ; 3BBA ∨
    SUB B1                    ; 3BBC −В

; Contract · Form eight minus B1 before the next digit-position adjustment.
remaining_group_digits:
    ADDI $08                  ; 3BBD +С
    SUB B1                    ; 3BBF −В

subtract_b1_from_07:
    ADDI $07                  ; 3BC0 +С
    SUB B1                    ; 3BC2 −В
    ADD B7                    ; 3BC3 +В
    ST A1                     ; 3BC4 ↑А
    BW2 .carry_math_page      ; 3BC5 УП2
    JMP .save_math_page       ; 3BC7 БП

.carry_math_page:
    ADDK 1                    ; 3BC9 +К ?

.save_math_page:
    ADD BB                    ; 3BCA +В
    ST [math_page]            ; 3BCB ↑Я
    BANK                      ; 3BCD УСП
    CALL select_long_digit_group ; 3BCE ПВ
    BANK                      ; 3BD0 УСП
    CALL copy_digit_from_source_page ; 3BD1 ПВ
    PAGE                      ; 3BD3 УСМ
    JMP dispatch_math_result  ; 3BD4 БП

; Dispatch $1512 index $01
subtract_b4_from_result:
    CALL check_math_index_limit ; 3BD6 ПВ

; Dispatch $1512 index $02
test_result_b4:
    CALL check_math_digit_sign ; 3BD8 ПВ

; observed · All four 9 op 3 runs reach this via $1512 with selector three. Division by zero exits earlier.
process_binary_result:
    BANK                      ; 3BDA УСП
    CALL check_operand_index_match ; 3BDB ПВ

; Contract · Restore the saved group state across banks before selecting the next group.
select_math_group_across_banks:
    BANK                      ; 3BDD УСП
    CALL load_a4_into_b3      ; 3BDE ПВ

; Dispatch $1512 index $06
set_result_control_bits:
    CALL deliver_scientific_result ; 3BE0 ПВ

; Contract · Restore the power operands across banks before continuing the shared sequence.
reload_power_across_banks:
    BANK                      ; 3BE2 УСП
    CALL reload_power_operand ; 3BE3 ПВ

; Dispatch $3B5F index $01
adjust_and_lookup_result:
    CALL prepare_math_position ; 3BE5 ПВ

; Contract · Recover the saved position before selecting the math column.
restore_math_position:
    CALL load_bb_into_a2      ; 3BE7 ПВ

; Contract · Select the math column before dispatching its packed selector.
select_and_run_math_column:
    CALL select_math_column   ; 3BE9 ПВ

; Contract · Run the packed selector operation before continuing the math sequence.
run_math_action:
    CALL dispatch_math_nibble ; 3BEB ПВ

; Dispatch $3B5F index $05
test_a7_before_translation:
    CALL compare_math_selector ; 3BED ПВ

; Dispatch $3B5F index $06
translate_result_twice:
    CALL subtract_twice_exponent ; 3BEF ПВ

; Contract · Translate B5 twice before looking up the next digit pair.
translate_digit_pair:
    CALL translate_b5_twice   ; 3BF1 ПВ

; Contract · Fetch the A4-indexed byte before storing the result.
lookup_and_store_math_pair:
    CALL select_scientific_continuation         ; 3BF3 ПВ

; Dispatch $3B71 index $0B
prepare_result_table_index:
    CALL store_adjusted_b5_in_a7 ; 3BF5 ПВ

; Contract · Read the next math selector and advance the index.
advance_math_lookup:
    CALL read_upper_selector  ; 3BF7 ПВ

; Contract · Advance the table index before fetching the paged operand.
step_to_math_operand:
    CALL advance_math_index   ; 3BF9 ПВ

; Contract · Fetch the paged operand before resuming the sequence.
read_math_operand:
    CALL fetch_paged_math_operand ; 3BFB ПВ
    CALL set_statement_marker ; 3BFD ПВ ?
    .byte $00                 ; 3BFF unclassified

; Focus · Column setup · Choose a row stride and a starting offset for the math copy.
.org $3C00
    .byte $00, $08, $16, $0C, $1A, $32, $D5, $F9 ; 3C00 lookup
    .byte $2B                 ; 3C08 lookup

; observed · Read successive bytes backwards through BB:A2
read_destination_descriptor:
    CALL retreat_destination_pointer ; 3C09 ПВ
    ADD [A2]                  ; 3C0B +(А)
    ST.H A4                   ; 3C0C ↑СА
    CALL retreat_destination_pointer ; 3C0D ПВ
    ADD [A2]                  ; 3C0F +(А)
    ST B2                     ; 3C10 ↑В
    CALL retreat_destination_pointer ; 3C11 ПВ
    ADD [A2]                  ; 3C13 +(А)
    ST [position_page]        ; 3C14 ↑Я
    CALL retreat_destination_pointer ; 3C16 ПВ
    ADD [A2]                  ; 3C18 +(А)
    ST [grammar_offset]       ; 3C19 ↑Я
    CALL retreat_destination_pointer ; 3C1B ПВ
    ADD [A2]                  ; 3C1D +(А)
    ST B3                     ; 3C1E ↑В
    CALL retreat_destination_pointer ; 3C1F ПВ
    ADD [A2]                  ; 3C21 +(А)
    ST B9                     ; 3C22 ↑В
    CALL retreat_destination_pointer ; 3C23 ПВ
    ADD [A2]                  ; 3C25 +(А)
    ST [pending_lines]        ; 3C26 ↑Я
    CALL retreat_destination_pointer ; 3C28 ПВ
    ADD [A2]                  ; 3C2A +(А)
    ST A0                     ; 3C2B ↑А
    CALL retreat_destination_pointer ; 3C2C ПВ
    ADD [A2]                  ; 3C2E +(А)
    ST B4                     ; 3C2F ↑В
    RET                       ; 3C30 ВВ

; Contract · Extract the sign across banks before operating on the unsigned exponent.
save_and_clear_math_sign:
    BANK                      ; 3C31 УСП
    CALL extract_sign_and_extend ; 3C32 ПВ
    ADD B2                    ; 3C34 +В
    ST BE                     ; 3C35 ↑В
    ST B2                     ; 3C36 ↑В
    ADD B7                    ; 3C37 +В
    ST A0                     ; 3C38 ↑А
    ADD [math_page]           ; 3C39 +Я
    PAGE                      ; 3C3B УСМ
    ST [A0]                   ; 3C3C ↑(А)
    BANK                      ; 3C3D УСП
    CALL select_first_digit_group ; 3C3E ПВ
    PAGE                      ; 3C40 УСМ
    ORI $13                   ; 3C41 ∨
    SUB [A0]                  ; 3C43 −(А)
    BW2 tag_negative_argument ; 3C44 УП2

; Contract · Subtract twice the exponent from the value combined with $7E and test for borrow.
subtract_twice_exponent:
    ORI $7E                   ; 3C46 ∨
    SUB B2                    ; 3C48 −В
    SUB B2                    ; 3C49 −В
    BW2 set_digit_group_mode  ; 3C4A УП2

tag_negative_argument:
    ORI sign_bit              ; 3C4C ∨
    ST A6                     ; 3C4E ↑А
    ADDK 3                    ; 3C4F +К

set_digit_group_mode:
    ADDI $07                  ; 3C50 +С
    ST.L A5                   ; 3C52 ↑МА
    ADDK 2                    ; 3C53 +К
    ST.L A3                   ; 3C54 ↑МА

; observed · Use the B5 lookup result as a second index
translate_b5_twice:
    CALL read_math_nibble     ; 3C55 ПВ
    TABLE                     ; 3C57 ТАБ
    JMP advance_math_selector ; 3C58 БП

; Contract · Compare the pending value with B4 before selecting a math group.
check_math_digit_sign:
    SUB B4                    ; 3C5A −В
    BNW1 begin_select_math_digit ; 3C5B УП0
    ADD B2                    ; 3C5D +В
    ANDI magnitude_mask       ; 3C5E ∧
    ST B2                     ; 3C60 ↑В
    ADDK 1                    ; 3C61 +К

advance_math_selector:
    ADD A6                    ; 3C62 +А
    ST A6                     ; 3C63 ↑А
    ADD A6                    ; 3C64 +А
    ST A1                     ; 3C65 ↑А
    ADD A1                    ; 3C66 +А
    XORI $8F                  ; 3C67 ДС
    BW1 complete_high_digit   ; 3C69 УП1
    ADD A1                    ; 3C6B +А
    ADD A1                    ; 3C6C +А
    BW2 resume_store_and_finish_math_group ; 3C6D УП2
    ADDI $E0                  ; 3C6F +С
    ADD A1                    ; 3C71 +А
    BW2 select_long_column    ; 3C72 УП2

; Select a two-byte column. A2 holds the distance between successive reads.
select_short_column:
    ORI short_row_width       ; 3C74 ∨
    ST A2                     ; 3C76 ↑А

prepare_column_copy:
    ADDK 1                    ; 3C77 +К
    ST B4                     ; 3C78 ↑В
    BANK                      ; 3C79 УСП
    CALL select_long_digit_group ; 3C7A ПВ
    CALL copy_math_table_byte ; 3C7C ПВ
    ADDK 3                    ; 3C7E +К ?
    ST.L A5                   ; 3C7F ↑МА ?

select_math_column:
    CALL read_math_nibble     ; 3C80 ПВ
    ST A1                     ; 3C82 ↑А
    ADD A1                    ; 3C83 +А
    ADDK 4                    ; 3C84 +К
    BNW1 select_short_column  ; 3C85 УП0
    ADD A1                    ; 3C87 +А

bias_long_column_index:
    ADDI long_selector_bias   ; 3C88 +С
    ST A1                     ; 3C8A ↑А

; Eight bytes descend through RAM. The common tail adds one to the bias.
select_long_column:
    ORI long_row_width        ; 3C8B ∨
    ST A2                     ; 3C8D ↑А
    ORI $06                   ; 3C8E ∨
    JMP prepare_column_copy   ; 3C90 БП

; Contract · Use the saved default to restore the expression setting.
reset_expression_default:
    ADD [expression_default]  ; 3C92 +Я
    ST [expression_cell]      ; 3C94 ↑Я
    CALL previous_byte_across_banks ; 3C96 ПВ
    ADD.L A5                  ; 3C98 +МА
    ST [operand_selector]     ; 3C99 ↑Я
    SUBK 3                    ; 3C9B −К
    ADD A5                    ; 3C9C +А
    BNW1 .st_transfer_flag    ; 3C9D УП0
    ADDK 2                    ; 3C9F +К ?

.st_transfer_flag:
    ST [transfer_flag]        ; 3CA0 ↑Я
    CALL previous_byte_across_banks ; 3CA2 ПВ
    SUB A5                    ; 3CA4 −А
    BW2 fetch_math_operand    ; 3CA5 УП2
    BANK                      ; 3CA7 УСП ?
    CALL read_index_from_program ; 3CA8 ПВ ?
    BW2 save_math_mode_and_copy ; 3CAA УП2 ?

add_a1_into_b2:
    ADD A1                    ; 3CAC +А ?

save_and_check_operand:
    ST B2                     ; 3CAD ↑В
    BANK                      ; 3CAE УСП
    CALL test_operand_selector ; 3CAF ПВ

load_static_operand:
    ADD [static_operand]      ; 3CB1 +Я ?
    ST A2                     ; 3CB3 ↑А ?
    CALL prepare_grammar_offset ; 3CB4 ПВ ?
    ADD [operand_selector]    ; 3CB6 +Я ?
    DISPATCH $36              ; 3CB8 ПК ?
    .byte $D8, $D8, $DA, $DC, $DA ; 3CBA unclassified

; Static call candidate. Bank selection and return path need a trace.
begin_read_last_editor_byte:
    CALL read_last_editor_byte ; 3CBF ПВ ?
    ADD A5                    ; 3CC1 +А ?
    XORI $1C                  ; 3CC2 ДС ?
    BNW1 load_static_operand  ; 3CC4 УП0 ?
    JMP decrement_b2          ; 3CC6 БП ?

; inferred · Advance the cursor twice, fetch backwards and test for one
skip_pair_and_read_marker:
    BANK                      ; 3CC8 УСП ?
    CALL advance_cursor_twice ; 3CC9 ПВ ?
    CALL previous_byte_across_banks ; 3CCB ПВ ?
    ADD A5                    ; 3CCD +А ?
    XORI $01                  ; 3CCE ДС ?
    BNW1 load_static_operand  ; 3CD0 УП0 ?

; Static candidate | reads $1D | writes $22
; Static call candidate. Bank selection and return path need a trace.
decrement_b2:
    ADD B2                    ; 3CD2 +В ?
    SUBK.ST 1                 ; 3CD3 −К↑ ?
    SUB B2                    ; 3CD4 −В ?
    BW2 .recover_work_position ; 3CD5 УП2 ?
    JMP load_static_operand   ; 3CD7 БП ?

.recover_work_position:
    BANK                      ; 3CD9 УСП ?
    CALL restore_work_position ; 3CDA ПВ ?
    CALL loop_body            ; 3CDC ПВ ?

fetch_math_operand:
    CALL previous_byte_across_banks ; 3CDE ПВ
    ADD A5                    ; 3CE0 +А
    JMP save_and_check_operand ; 3CE1 БП

save_math_mode_and_copy:
    BANK                      ; 3CE3 УСП ?
    CALL position_digits_at_tail ; 3CE4 ПВ ?
    BANK                      ; 3CE6 УСП ?
    CALL begin_copy_b3_and_reset_index ; 3CE7 ПВ ?
    JMP add_a1_into_b2        ; 3CE9 БП ?

begin_select_math_digit:
    CALL select_math_digit    ; 3CEB ПВ

complete_high_digit:
    CALL increment_high_digit_and_step ; 3CED ПВ

resume_store_and_finish_math_group:
    CALL store_and_finish_math_group ; 3CEF ПВ

; observed · Set the high nibble of A3 and clear $66 before reading input
select_prompt_input:
    ADDK 1                    ; 3CF1 +К
    ST.H A3                   ; 3CF2 ↑СА
    ST [statement_flag]       ; 3CF3 ↑Я
    BANK                      ; 3CF5 УСП
    CALL acknowledge_and_count_keys ; 3CF6 ПВ
    RET                       ; 3CF8 ВВ

; Contract · Initialize editor_setting from the current offset in A0.
initialize_editor_setting:
    ADD A0                    ; 3CF9 +А
    ST [editor_setting]       ; 3CFA ↑Я
    SUBK 1                    ; 3CFC −К
    ST [input_counter]        ; 3CFD ↑Я
    RET                       ; 3CFF ВВ

; Focus · Math constants · Advance A1 by A2 while the destination A0 retreats.
.org $3D00
; Shared with trainer $0500. A1 selects the first byte. A2 advances one row.
; Short form reads two bytes 29 apart. Their scale and signs remain open.
math_copy_table:
    .nibbles "10 12 50 40 16 60 10 10 58 11"     ; 3D00 short row
    .nibbles "17 23 26 52 78 13 23 42 75 13"     ; 3D0A short row
    .nibbles "41 76 17 31 56 10 26 57 10"        ; 3D14 short row
    .nibbles "09 07 07 08 09 09 0A 06 07 68"     ; 3D1D short row
    .nibbles "38 18 27 37 67 48 98 58 48 27"     ; 3D27 short row
    .nibbles "47 77 98 88 38 09 87 77 08"        ; 3D31 short row
; Long form reads DOWN one column. The last three columns match
; ln(10) 2.302585092994058, π 3.141592653589798, π/2 1.570796326794908.
; The first eight columns still need interpretation. Preserve the final D.
;             3A 3B 3C 3D 3E 3F 40 41 42 43 44  (starting offset)
    .bcd "29 87 14 20 13 39 65 20 23 31 15"      ; 3D3A long row
    .bcd "26 12 46 20 12 25 42 62 02 41 70"      ; 3D45 long row
    .bcd "69 93 91 22 41 16 92 64 58 59 79"      ; 3D50 long row
    .bcd "61 36 89 21 26 78 62 80 50 26 63"      ; 3D5B long row
    .bcd "39 59 82 82 05 10 76 62 92 53 26"      ; 3D66 long row
    .bcd "62 43 93 01 09 48 45 47 99 58 79"      ; 3D71 long row
    .bcd "82 41 63 98 81 34 88 09 40 97 49"      ; 3D7C long row
    .nibbles "07 97 38 78 77 77 67 6D 58 98 08"  ; 3D87 long row

; Contract · Restore BC and BA into cursor A7 and page BD before fetching the operand.
reload_cursor_before_operand:
    ADD BC                    ; 3D92 +В
    ST A7                     ; 3D93 ↑А
    ADD BA                    ; 3D94 +В
    ST BD                     ; 3D95 ↑В
    BANK                      ; 3D96 УСП
    CALL retreat_program_cursor ; 3D97 ПВ
    RET                       ; 3D99 ВВ

; observed · Save A7 and BD before falling through to save A2 and B3
save_workspace_cursor:
    ADD A7                    ; 3D9A +А
    ST [workspace_offset]     ; 3D9B ↑Я
    ADD BD                    ; 3D9D +В
    ST [saved_cursor_page]    ; 3D9E ↑Я

; observed · Save A2 and B3 for the duration of a nested operation
; Contract · ACC zero → $72 ← A2, $73 ← B3. Also reached by fallthrough after saving the cursor.
save_a2_b3:
    ADD A2                    ; 3DA0 +А
    ST [saved_a2]             ; 3DA1 ↑Я
    ADD B3                    ; 3DA3 +В
    ST [saved_b3]             ; 3DA4 ↑Я
    RET                       ; 3DA6 ВВ

; observed · Restore A7 and BD before falling through to restore A2 and B3
restore_workspace_cursor:
    ADD [workspace_offset]    ; 3DA7 +Я
    ST A7                     ; 3DA9 ↑А
    ADD [saved_cursor_page]   ; 3DAA +Я
    ST BD                     ; 3DAC ↑В

; observed · Recover A2 and B3 from the same scratch pair
; Contract · ACC zero → A2 ← $72, B3 ← $73. The cursor restore at $3DA7 shares this tail.
restore_a2_b3:
    ADD [saved_a2]            ; 3DAD +Я
    ST A2                     ; 3DAF ↑А
    ADD [saved_b3]            ; 3DB0 +Я
    ST B3                     ; 3DB2 ↑В
    RET                       ; 3DB3 ВВ

; Step down through RAM. Advance the table index by A2 before the next copy.
.scope
.reg destination, A0
.reg column_index, A1
.reg row_stride, A2
.reg stop_bias, B4
retreat_math_destination:
    ADD destination           ; 3DB4 +А
    SUBK.ST 1                 ; 3DB5 −К↑
    ADD row_stride            ; 3DB6 +А
    ADD column_index          ; 3DB7 +А
    ST column_index           ; 3DB8 ↑А

; A1 indexes the shared arithmetic bytes on page $3D. Store through A0.
; Repeat when the sum sets W1. See trainer $05E5 for the matching transfer.
copy_math_table_byte:
    PAGE                      ; 3DB9 УСМ
    ADD column_index          ; 3DBA +А
    TABLE                     ; 3DBB ТАБ
    ST [destination]          ; 3DBC ↑(А)
    ADD destination           ; 3DBD +А
    ADD stop_bias             ; 3DBE +В
    BW1 retreat_math_destination ; 3DBF УП1
.endscope
    ORI $F8                   ; 3DC1 ∨
    ADD.L [A0]                ; 3DC3 +М(А)
    ANDI magnitude_mask       ; 3DC4 ∧
    CALL finish_math_digit_group ; 3DC6 ПВ

; Contract · Select the byte after B5 and inspect the upper index digit.
store_adjusted_b5_in_a7:
    ADD B5                    ; 3DC8 +В
    ADDK 1                    ; 3DC9 +К
    ST A7                     ; 3DCA ↑А
    ADD.H A4                  ; 3DCB +СА
    ST.H A5                   ; 3DCC ↑СА

; Contract · Read the math selector into the high half of A1.
read_upper_selector:
    CALL read_math_nibble     ; 3DCD ПВ
    ST.H A1                   ; 3DCF ↑СА
    CALL read_math_nibble     ; 3DD0 ПВ
    ST.L A1                   ; 3DD2 ↑МА
    ADD A1                    ; 3DD3 +А
    ST B5                     ; 3DD4 ↑В
    ST.H A4                   ; 3DD5 ↑СА
    SUB.L A3                  ; 3DD6 −МА
    BW1 begin_clear_and_read_math_selector ; 3DD7 УП1
    CALL select_math_digit    ; 3DD9 ПВ

; Contract · Advance the A4 table index before the next group operation.
advance_math_index:
    ADD A4                    ; 3DDB +А
    ADDK.ST 1                 ; 3DDC +К↑

begin_clear_and_read_math_selector:
    CALL clear_and_read_math_selector ; 3DDD ПВ

; Contract · Use the borrow from subtracting A7 to choose the pending-count path.
compare_math_selector:
    SUB A7                    ; 3DDF −А
    BW2 .check_line_parity ; 3DE0 УП2
    ADD A7                    ; 3DE2 +А
    ST B5                     ; 3DE3 ↑В
    ST A7                     ; 3DE4 ↑А
    ADD.H A5                  ; 3DE5 +СА
    ST.H A4                   ; 3DE6 ↑СА
    CALL next_scientific_operation ; 3DE7 ПВ

.count_cursor_steps:
    ADD B4                    ; 3DE9 +В ?
    SUBK.ST 1                 ; 3DEA −К↑ ?
    BW2 .bias_cursor_by_minus_one ; 3DEB УП2 ?
    CALL mask_a1_with_10      ; 3DED ПВ ?

.bias_cursor_by_minus_one:
    BANK                      ; 3DEF УСП ?
    CALL retreat_program_cursor ; 3DF0 ПВ ?
    ADD A7                    ; 3DF2 +А ?
    SUB A2                    ; 3DF3 −А ?
    SUBK 1                    ; 3DF4 −К ?
    BW2 .count_cursor_steps   ; 3DF5 УП2 ?
    ADD BD                    ; 3DF7 +В ?
    SUB B3                    ; 3DF8 −В ?
    SUBK 1                    ; 3DF9 −К ?
    BW2 .count_cursor_steps   ; 3DFA УП2 ?
    CALL store_adjusted_a2_in_a7 ; 3DFC ПВ ?

.check_line_parity:
    CALL test_pending_parity  ; 3DFE ПВ

; Focus · Window comparison · Check the adjusted cursor against the window page.
.org $3E00
    .byte $C6, $C7, $7D, $C1, $0B, $0B, $0B, $10 ; 3E00 lookup
    .byte $49                 ; 3E08 lookup
    .byte $4A                 ; 3E09 lookup via $3EB8
    .byte $4C                 ; 3E0A lookup via $3EB8
    .byte $4D                 ; 3E0B lookup via $3EB8
    .byte $4F, $50, $4F       ; 3E0C lookup
    .byte $50                 ; 3E0F lookup via $3EB8
    .byte $93, $93            ; 3E10 lookup · HIP SIN and HIP COS at 146
    .byte $93                 ; 3E12 lookup
    .byte $C0                 ; 3E13 lookup · HIP TAN at 146
    .byte $BE                 ; 3E14 lookup via $3EB8
    .byte $93                 ; 3E15 unclassified
    .byte $BF                 ; 3E16 lookup · HIP TAN at −143
    .byte $7D, $7B            ; 3E17 lookup
    .byte $D1, $D2            ; 3E19 lookup · small HIP SIN, HIP TAN

; Contract · Apply a displacement of minus 34 to BC and preserve the carry for page selection.
retreat_cursor_by_record:
    ADD BC                    ; 3E1B +В
    ADDI $DE                  ; 3E1C +С
    ST A7                     ; 3E1E ↑А
    BW2 .select_cursor_page   ; 3E1F УП2
    SUBK 1                    ; 3E21 −К

.select_cursor_page:
    ADD BA                    ; 3E22 +В
    ST BD                     ; 3E23 ↑В

; Contract · Compare the cursor page with window_page before testing offsets.
check_cursor_bounds:
    ADD [window_page]         ; 3E24 +Я
    SUB BD                    ; 3E26 −В
    BW2 .check_window_limit   ; 3E27 УП2
    JMP .reduce_bound         ; 3E29 БП ?

.check_window_limit:
    ADD [window_low]          ; 3E2B +Я
    SUB A7                    ; 3E2D −А
    BW2 .done                 ; 3E2E УП2

.reduce_bound:
    SUBK 1                    ; 3E30 −К ?

.done:
    RET                       ; 3E31 ВВ

; Contract · Branch on bit six of B2 before stripping its sign.
test_exponent_bit_six:
    ADD B2                    ; 3E32 +В
    ANDI $40                  ; 3E33 ∧
    BNW1 clear_exponent_sign  ; 3E35 УП0
    ADD B2                    ; 3E37 +В · p7-349
    ANDI magnitude_mask       ; 3E38 ∧ · p7-349
    BNW1 resume_fetch_paged_math_operand ; 3E3A УП0 · p7-349

; Contract · Preserve the seven exponent bits in B2 while clearing its sign.
clear_exponent_sign:
    ADD B2                    ; 3E3C +В
    ANDI magnitude_mask       ; 3E3D ∧
    ST B2                     ; 3E3F ↑В
    ADD B2                    ; 3E40 +В
    SUB B1                    ; 3E41 −В
    ANDI magnitude_mask       ; 3E42 ∧
    ADDI $87                  ; 3E44 +С
    ADDI $39                  ; 3E46 +С
    BW2 begin_mask_pending_lines_with_01 ; 3E48 УП2

; Contract · Restore the position from BB and form a displacement from B1.
prepare_math_position:
    ADD BB                    ; 3E4A +В
    ST A2                     ; 3E4B ↑А
    ORI $08                   ; 3E4C ∨
    SUB B1                    ; 3E4E −В
    ADD B7                    ; 3E4F +В
    BANK                      ; 3E50 УСП
    CALL save_destination_offset ; 3E51 ПВ
    JMP select_math_digit     ; 3E53 БП

; Contract · Recover the saved offset from BB before using B7 across banks.
load_bb_into_a2:
    ADD BB                    ; 3E55 +В
    ST A2                     ; 3E56 ↑А
    ADD B7                    ; 3E57 +В
    BANK                      ; 3E58 УСП
    CALL save_destination_offset ; 3E59 ПВ

; observed · Select a page and put nine in the low nibble of A5
; Contract · Select the page supplied in ACC. Set the digit mode in A5.L and use the A3 test to choose a lookup.
select_math_digit:
    PAGE                      ; 3E5B УСМ
    ORI $09                   ; 3E5C ∨
    ST.L A5                   ; 3E5E ↑МА
    CALL test_a3_low          ; 3E5F ПВ

; Contract · Compare against B4 before returning to the lookup sequence.
check_math_index_limit:
    SUB B4                    ; 3E61 −В
    BW2 resume_begin_lookup_by_b5 ; 3E62 УП2
    ADD B5                    ; 3E64 +В
    ADDK.ST 1                 ; 3E65 +К↑
    JMP select_math_digit     ; 3E66 БП

; Contract · Read a packed selector and dispatch its value through the math action table.
dispatch_math_nibble:
    CALL read_math_nibble     ; 3E68 ПВ
    DISPATCH $3E              ; 3E6A ПК
    .byte lo(clear_exponent_sign) ; 3E6C dispatch offset
    .byte lo(square_root_path) ; 3E6D dispatch offset
    .byte lo(prepare_math_magnitude) ; 3E6E dispatch offset
    .byte lo(combine_exponents) ; 3E6F dispatch offset
    .byte lo(begin_save_and_clear_math_sign) ; 3E70 dispatch offset
    .byte lo(extract_operand_sign) ; 3E71 dispatch offset
    .byte lo(cosine_path)     ; 3E72 dispatch offset
    .byte lo(power_path)      ; 3E73 dispatch offset
    .byte lo(even_power_path) ; 3E74 dispatch offset
    .byte lo(begin_clear_power_sign) ; 3E75 dispatch offset
    .byte $FE                 ; 3E76 dispatch offset via $3E6A
    .byte lo(test_exponent_bit_six) ; 3E77 dispatch offset

; observed · COS sets bit seven before branching
cosine_path:
    ADD B2                    ; 3E78 +В
    ORI sign_bit              ; 3E79 ∨
    JMP save_math_lookup_input ; 3E7B БП

; observed · SQR enters the lower bank and splits B2
square_root_path:
    BANK                      ; 3E7D УСП
    CALL extract_sign_and_extend ; 3E7E ПВ
    ADD B2                    ; 3E80 +В
    ST A0                     ; 3E81 ↑А
    ADDK 3                    ; 3E82 +К
    ST.L A4                   ; 3E83 ↑МА
    ADD.H A0                  ; 3E84 +СА
    BANK                      ; 3E85 УСП
    CALL scale_group_number   ; 3E86 ПВ
    ADD A2                    ; 3E88 +А
    ST A1                     ; 3E89 ↑А
    ADD.L A0                  ; 3E8A +МА
    BANK                      ; 3E8B УСП
    CALL scale_group_number   ; 3E8C ПВ
    ADD.H A2                  ; 3E8E +СА
    ADD A1                    ; 3E8F +А
    ST BE                     ; 3E90 ↑В
    ADD B2                    ; 3E91 +В
    ANDI $01                  ; 3E92 ∧
    ST B2                     ; 3E94 ↑В
    JMP load_bb_into_a2       ; 3E95 БП

; Contract · Select the first group across banks before preparing its magnitude.
prepare_math_magnitude:
    BANK                      ; 3E97 УСП
    CALL select_first_digit_group ; 3E98 ПВ
    BANK                      ; 3E9A УСП
    CALL extract_sign_and_extend ; 3E9B ПВ
    ADD B2                    ; 3E9D +В
    ANDI $3E                  ; 3E9E ∧
    BNW1 .compare_index       ; 3EA0 УП0
    SUB B2                    ; 3EA2 −В
    BW1 copy_via_a0_high_to_be ; 3EA3 УП1
    PAGE                      ; 3EA5 УСМ
    ADDI $9D                  ; 3EA6 +С
    ADD [A0]                  ; 3EA8 +(А)
    BW2 .compare_index        ; 3EA9 УП2
    ADD [A0]                  ; 3EAB +(А)
    ST A1                     ; 3EAC ↑А
    BANK                      ; 3EAD УСП
    CALL unpack_decimal_pair  ; 3EAE ПВ
    ADD A1                    ; 3EB0 +А
    JMP save_and_select_math_digit ; 3EB1 БП

.compare_index:
    SUB B4                    ; 3EB3 −В
    BW2 select_scientific_continuation          ; 3EB4 УП2
    ADD.L A4                  ; 3EB6 +МА · p7-370

; Contract · Read $3E:byte(ACC + A4) into B5 and clear A4.high.
;   $3EB6 adds the low digit a second time on the biased path.
;   $3E5B resets PAGE and enters the next action with A5.low = 9.
;   Compare П10 $0279 and $07F2. HIP TAN(0.001) uses $1A → $D2.
select_scientific_continuation:
    ADD A4                    ; 3EB7 +А
    TABLE                     ; 3EB8 ТАБ
    ST B5                     ; 3EB9 ↑В
    ST.H A4                   ; 3EBA ↑СА
    JMP select_math_digit     ; 3EBB БП

copy_via_a0_high_to_be:
    ADD.H [A0]                ; 3EBD +С(А)

save_and_select_math_digit:
    ST BE                     ; 3EBE ↑В
    SUB B4                    ; 3EBF −В
    BW2 select_math_digit     ; 3EC0 УП2
    SUB BE                    ; 3EC2 −В
    ST BE                     ; 3EC3 ↑В
    JMP select_math_digit     ; 3EC4 БП

; Contract · Combine B2 and BE before retaining the seven exponent bits.
combine_exponents:
    ADD B2                    ; 3EC6 +В
    ADD BE                    ; 3EC7 +В
    ANDI magnitude_mask       ; 3EC8 ∧
    ADD [pending_lines]       ; 3ECA +Я

save_math_lookup_input:
    ST B2                     ; 3ECC ↑В
    CALL next_scientific_operation ; 3ECD ПВ

; Contract · Extract the sign of BE into B3 for the next branch.
extract_operand_sign:
    ADD BE                    ; 3ECF +В
    ANDI sign_bit             ; 3ED0 ∧
    ST B3                     ; 3ED2 ↑В
    BW1 .mask_math_operand    ; 3ED3 УП1
    SUB BE                    ; 3ED5 −В
    ST BE                     ; 3ED6 ↑В

.mask_math_operand:
    ADD BE                    ; 3ED7 +В
    ST A2                     ; 3ED8 ↑А
    BANK                      ; 3ED9 УСП
    CALL pack_decimal_digits  ; 3EDA ПВ
    BANK                      ; 3EDC УСП
    CALL select_long_digit_group ; 3EDD ПВ
    SUB.H A2                  ; 3EDF −СА
    BW2 .duplicate_digit      ; 3EE0 УП2
    ADD B3                    ; 3EE2 +В · p7-631
    ADDK.ST 1                 ; 3EE3 +К↑ · p7-631
    JMP .fill_digit_group     ; 3EE4 БП · p7-631

.duplicate_digit:
    ADD.L A2                  ; 3EE6 +МА
    ST.H A2                   ; 3EE7 ↑СА
    ST.L A2                   ; 3EE8 ↑МА

.fill_digit_group:
    ADD A2                    ; 3EE9 +А
    BANK                      ; 3EEA УСП
    CALL fill_digit_group     ; 3EEB ПВ
    BANK                      ; 3EED УСП
    CALL run_digit_selector   ; 3EEE ПВ

resume_fetch_paged_math_operand:
    CALL fetch_paged_math_operand ; 3EF0 ПВ · p7-1765

begin_mask_pending_lines_with_01:
    CALL test_pending_parity  ; 3EF2 ПВ · p7-625

resume_begin_lookup_by_b5:
    CALL read_upper_selector  ; 3EF4 ПВ

; Contract · Save the sign and prepare the magnitude before proceeding.
begin_save_and_clear_math_sign:
    CALL save_and_clear_math_sign ; 3EF6 ПВ

; Contract · The general power sequence calls $3AB6 to save the base
;   sign before processing the exponent. The 3^8 and 3^12 recordings
;   both multiply a logarithm at $1602 and divide by ln(10) at $105C.
;   Compare the trainer shortcut at $0800 and the square rewrite at $2E09.
power_path:
    CALL save_power_sign      ; 3EF8 ПВ

; Entry · Selector eight takes this CALL after the second zero remainder
;   in (−3)^12. Compare the direct entry for selector seven above.
even_power_path:
    CALL clear_even_power_sign ; 3EFA ПВ

; Contract · Clear the saved power sign before the next initialization.
begin_clear_power_sign:
    CALL clear_power_sign     ; 3EFC ПВ
    CALL increase_a5_by_2     ; 3EFE ПВ · p7-514
