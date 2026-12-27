; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Arithmetic selectors, decimal operations and shared constant bytes
; ==================================================================

; Focus · Math selectors · Compare the packed stream with П7 at $3900.
.org $0100

; observed · Trainer reset vector
; Contract · S108 resets AP and the call stack. With X1:30 high, ACC and bank zero, use the offset at $0102 to enter $0F00. RAM and the P2 page survive the switch pulse. Power takes $0000 instead.
reset_line:
    DISPATCH $0F              ; 0100 ПК · reset-rerun
    .byte lo(resume_after_reset) ; 0102 reset offset and $00 selector pair in tail-zero
; Two selectors per byte. B5 = 0 begins here. Compare П7 $3900, with a different middle segment.
math_selectors:
; SQRT starts here for 2 and 9. The next 61 selector reads follow the same slots as П7.
    .nibbles "697F0BE0E7937B17" ; 0103 packed selectors
    .nibbles "090A187467A28DEA" ; 010B packed selectors
    .byte $6B, $3C            ; 0113 lookup via $01F5

; Entry · From $1F5B on a clear input bit or $156A on status zero. Send stop playback and rewind to the current device. Reporting 0143 selects the CRT and leaves it selected. Set A3 to suppress retries. Return ACC zero with both flags set by one minus one.
report_tape_offline:
    ADDI stop_playback        ; 0115 +С
    CALL send_tape_motion     ; 0117 ПВ
    ADDI rewind_motion        ; 0119 +С
    CALL send_tape_motion     ; 011B ПВ
    ADDI error_tape_offline   ; 011D +С
    CALL report_diagnostic    ; 011F ПВ · $0C1F selects five, including for the final cursor home
    ADDK 1                    ; 0121 +К
    ST tape_offline           ; 0122 ↑А · $15BA tests this after the second 0143 in p12-end-poll
    ADDK 1                    ; 0123 +К
    SUBK 1                    ; 0124 −К
    RET                       ; 0125 ВВ
    .byte $CB, $60, $9F, $A2, $69 ; 0126 lookup via $01F5
    .nibbles "E97E12E709E99FE7" ; 012B packed selectors
    .nibbles "349E179D9FA2E73C" ; 0133 packed selectors
    .nibbles "9F179DDE7D371859" ; 013B packed selectors
    .nibbles "01BD588626119807" ; 0143 packed selectors
    .nibbles "8A01647C01746C01" ; 014B packed selectors
    .nibbles "647972701870746C" ; 0153 packed selectors
    .nibbles "BB62691178C63972" ; 015B packed selectors
    .nibbles "7811696F07B74B00" ; 0163 packed selectors
    .nibbles "B01E66ED14686D48" ; 016B packed selectors
    .nibbles "7260196180479BDF" ; 0173 packed selectors
    .nibbles "0888AE9F1E6CB76F" ; 017B packed selectors
    .nibbles "0EC7F0C06E08F761" ; 0183 packed selectors
    .nibbles "E0937BAE08F0B86B" ; 018B packed selectors
    .nibbles "97E094FE7B427487" ; 0193 packed selectors
    .nibbles "9107871146901BDF" ; 019B packed selectors
    .nibbles "89DB508877C69D86" ; 01A3 packed selectors
    .nibbles "E1AE9D7871197B26" ; 01AB packed selectors
    .nibbles "D16185A29BD58116" ; 01B3 packed selectors
    .nibbles "91747386B38A0C01" ; 01BB packed selectors
    .nibbles "1CBC79BC647C0114" ; 01C3 packed selectors
; Small SH and TH start with the low digit of $01CD. Compare П7 $39CA.
    .nibbles "67A2CA29BD597278" ; 01CB packed selectors
    .nibbles "AE0160C54E727864" ; 01D3 packed selectors
    .nibbles "4035602560157C72" ; 01DB packed selectors
    .nibbles "786A445045635035" ; 01E3 packed selectors
    .nibbles "6A30CDBE7E0BEC93" ; 01EB packed selectors

; observed · Index by B5 plus three and dispatch to page nine
; B5 is relative to $0103. A2 receives the packed byte. $0930 chooses a nibble.
; Contract · With ACC zero read ROM[$0100 + byte(B5 + 3)] into A2.
;   Dispatch to $0930 to select a digit. In tail-zero B5 = $FF
;   wraps to the reset offset at $0102 and stays there.
dispatch_decimal_lookup:
.scope
.reg selector_offset, B5
.reg selector_pair, A2
    ADD selector_offset       ; 01F3 +В
    ADDK 3                    ; 01F4 +К
    TABLE                     ; 01F5 ТАБ
    ST selector_pair          ; 01F6 ↑А
    DISPATCH $09              ; 01F7 ПК
.endscope
    .byte lo(select_math_nibble) ; 01F9 dispatch offset
    .byte $38, $38, $38, $38, $26, $3B ; 01FA unclassified

; Focus · Column setup · Distinguish the two-byte and eight-byte constant copies.
.org $0200
    .byte $00                 ; 0200 lookup via $0291
    .byte $08, $16            ; 0201 lookup
    .byte $0C, $1A            ; 0203 lookup via $0291
    .byte $32, $D5, $F9, $2B  ; 0205 lookup

increment_mode_and_clear:
    ADDK 1                    ; 0209 +К

; Dispatch $00F2 index $00
set_mode_and_clear_digits:
    ST.L A3                   ; 020A ↑МА

; Dispatch $020F index $0E
clear_before_decimal_lookup:
    CALL select_long_digit_group ; 020B ПВ
    CALL dispatch_decimal_lookup ; 020D ПВ
    DISPATCH $02              ; 020F ПК
    .byte lo(runtime_store_via_a0) ; 0211 dispatch offset
    .byte lo(set_high_digit_one) ; 0212 dispatch offset
    .byte lo(set_high_digit_three) ; 0213 dispatch offset
    .byte lo(set_high_digit_five) ; 0214 dispatch offset
    .byte lo(set_high_digit_seven) ; 0215 dispatch offset
    .byte lo(set_high_digit_nine) ; 0216 dispatch offset
    .byte lo(subtract_b1_from_08) ; 0217 dispatch offset
    .byte lo(check_b5_threshold) ; 0218 dispatch offset
    .byte lo(fetch_decimal_table_entry) ; 0219 dispatch offset
    .byte lo(select_math_column) ; 021A dispatch offset
    .byte lo(select_scientific_continuation) ; 021B dispatch offset
    .byte lo(advance_b5_and_copy_class) ; 021C dispatch offset
    .byte lo(begin_dispatch_decimal_lookup) ; 021D dispatch offset
    .byte lo(increment_a4)    ; 021E dispatch offset
    .byte lo(clear_before_decimal_lookup) ; 021F dispatch offset
    .byte lo(route_arithmetic_diagnostic) ; 0220 dispatch offset from $020F

runtime_store_via_a0:
    ST [A0]                   ; 0221 ↑(А)
    ORI $40                   ; 0222 ∨
    JMP finish_digit_group    ; 0224 БП

set_high_digit_nine:
    ADDK 2                    ; 0226 +К

set_high_digit_seven:
    ADDK 2                    ; 0227 +К

set_high_digit_five:
    ADDK 2                    ; 0228 +К

; Dispatch $020F index $02
set_high_digit_three:
    ADDK 2                    ; 0229 +К

; Dispatch $020F index $01
set_high_digit_one:
    ADDK 1                    ; 022A +К
    ST.H [A0]                 ; 022B ↑С(А)

; The $04FD dispatch reaches the same mode test with a leading 2.
test_mode_after_digit:
    SUB.L A3                  ; 022C −МА

finish_digit_group:
    ST B3                     ; 022D ↑В

write_low_digit_and_step:
    ST.L [A0]                 ; 022E ↑М(А)
    CALL step_digit_group     ; 022F ПВ

dispatch_arithmetic_digit:
    ADD.L A5                  ; 0231 +МА
    DISPATCH $03              ; 0232 ПК
    .byte lo(combine_signs)   ; 0234 dispatch offset
    .byte lo(negate_second_before_sum) ; 0235 dispatch offset
    .byte lo(multiply_decimal_operands) ; 0236 dispatch offset
    .byte lo(exchange_and_multiply) ; 0237 dispatch offset
    .byte lo(divide_decimal_operands) ; 0238 dispatch offset
    .byte lo(combine_sign_and_exponent) ; 0239 dispatch offset
    .byte lo(route_integer_quotient) ; 023A dispatch offset
    .byte lo(compare_first_greater) ; 023B dispatch offset
    .byte lo(compare_packed_equality) ; 023C dispatch offset
    .byte lo(dispatch_aligned_digits) ; 023D dispatch offset
    .byte lo(route_decimal_result) ; 023E dispatch offset from $0232
    .byte $E0, $E0            ; 023F unclassified

; Dispatch $020F index $07
check_b5_threshold:
    SUB B5                    ; 0241 −В
    ADDI $E8                  ; 0242 +С
    BW2 subtract_b1_from_07   ; 0244 УП2
    JMP bias_decimal_cursor   ; 0246 БП

decrement_arithmetic_counter:
    ADD [arithmetic_counter]  ; 0248 +Я
    SUBK.ST 1                 ; 024A −К↑
    ORI $12                   ; 024B ∨
    ST A4                     ; 024D ↑А
    ST A6                     ; 024E ↑А
    ADDK 2                    ; 024F +К
    ST.L A5                   ; 0250 ↑МА

bias_decimal_cursor:
    ORI $E8                   ; 0251 ∨
    ADD B1                    ; 0253 +В

subtract_b1_from_08:
    ADDI $08                  ; 0254 +С
    SUB B1                    ; 0256 −В

subtract_b1_from_07:
    ADDI $07                  ; 0257 +С
    SUB B1                    ; 0259 −В
    ADD B7                    ; 025A +В
    ST A1                     ; 025B ↑А
    CALL select_long_digit_group ; 025C ПВ
    CALL copy_group_backwards ; 025E ПВ
    JMP dispatch_arithmetic_digit ; 0260 БП

; Dispatch $020F index $0B
advance_b5_and_copy_class:
    ADD B5                    ; 0262 +В
    ADDK 1                    ; 0263 +К
    ST A7                     ; 0264 ↑А
    ADD.H A4                  ; 0265 +СА
    ST.H A5                   ; 0266 ↑СА

begin_dispatch_decimal_lookup:
    CALL dispatch_decimal_lookup ; 0267 ПВ
    ST.H A1                   ; 0269 ↑СА
    CALL dispatch_decimal_lookup ; 026A ПВ
    ST.L A1                   ; 026C ↑МА
    ADD A1                    ; 026D +А
    ST B5                     ; 026E ↑В
    ST.H A4                   ; 026F ↑СА
    SUB.L A3                  ; 0270 −МА
    BW1 clear_before_decimal_lookup ; 0271 УП1
    JMP select_decimal_mode   ; 0273 БП

increment_a4:
    ADD A4                    ; 0275 +А
    ADDK.ST 1                 ; 0276 +К↑
    JMP clear_before_decimal_lookup ; 0277 БП

; Contract · From $020F or $07F9 add the entire A4 to ACC.
;   Read page four at the wrapped offset and start B5 there in the
;   selector stream. Clear A4.high only. Pass ACC zero to $02DD.
;   SH(0.001) uses $19 → $D1, TH(0.001) $1A → $D2.
;   Compare П7 $3EB7 and the biased entry at $07F2.
select_scientific_continuation:
    ADD A4                    ; 0279 +А
    CALL lookup_arithmetic_byte ; 027A ПВ
    ST B5                     ; 027C ↑В

; The $07F6 dispatch also enters here, with B5 already loaded.
clear_selector_high:
    ST.H A4                   ; 027D ↑СА
    JMP select_decimal_mode   ; 027E БП

; Contract · With ACC zero compute $7E − B2 − B2. W2 belongs
;   to the second subtraction. Without a borrow select operation seven.
;   On borrow set A6 to $80 and select ten. Both paths set A3.low
;   to two before the lookup at $028F.
select_scale_operation:
    ORI $7E                   ; 0280 ∨
    SUB B2                    ; 0282 −В
    SUB B2                    ; 0283 −В
    BW2 mark_decimal_sign.set_group_mode ; 0284 УП2

; Observed from $04F0. See a-expr-5.
mark_decimal_sign:
    ORI sign_bit              ; 0286 ∨
    ST A6                     ; 0288 ↑А
    ADDK 3                    ; 0289 +К

.set_group_mode:
    ADDI $07                  ; 028A +С
    ST.L A5                   ; 028C ↑МА
    ADDK 2                    ; 028D +К
    ST.L A3                   ; 028E ↑МА

; Dispatch $020F index $08
fetch_decimal_table_entry:
    CALL dispatch_decimal_lookup ; 028F ПВ
    TABLE                     ; 0291 ТАБ
    JMP advance_math_selector ; 0292 БП

; Dispatch $07E5 index $00
clear_sign_if_b4_zero:
    SUB B4                    ; 0294 −В
    BNW1 select_decimal_mode  ; 0295 УП0
    ADD B2                    ; 0297 +В
    ANDI magnitude_mask       ; 0298 ∧
    ST B2                     ; 029A ↑В
    ADDK 1                    ; 029B +К

advance_math_selector:
    ADD A6                    ; 029C +А
    ST A6                     ; 029D ↑А
    ADD A6                    ; 029E +А
    ST A1                     ; 029F ↑А
    ADD A1                    ; 02A0 +А
    XORI $8F                  ; 02A1 ДС
    BW1 set_high_digit_one    ; 02A3 УП1
    ADD A1                    ; 02A5 +А
    ADD A1                    ; 02A6 +А
    BW2 runtime_store_via_a0  ; 02A7 УП2
    ORI $E0                   ; 02A9 ∨
    ADD A1                    ; 02AB +А
    BW2 select_long_column    ; 02AC УП2

; Select a two-byte column. A2 holds the distance between successive reads.
select_short_column:
    ORI short_row_width       ; 02AE ∨
    ST A2                     ; 02B0 ↑А

prepare_column_copy:
    ADDK 1                    ; 02B1 +К
    ST B4                     ; 02B2 ↑В
    CALL select_long_digit_group ; 02B3 ПВ
    DISPATCH $05              ; 02B5 ПК
    .byte lo(copy_math_table_byte)    ; 02B7 dispatch offset
    .byte $6E, $D5            ; 02B8 unclassified

select_math_column:
    CALL dispatch_decimal_lookup ; 02BA ПВ
    ST A1                     ; 02BC ↑А
    ADD A1                    ; 02BD +А
    ADDK 4                    ; 02BE +К
    BNW1 select_short_column  ; 02BF УП0
    ADD A1                    ; 02C1 +А
    ADDI long_selector_bias   ; 02C2 +С
    ST A1                     ; 02C4 ↑А

; Eight bytes descend through RAM. The common tail adds one to the bias.
select_long_column:
    ORI long_row_width        ; 02C5 ∨
    ST A2                     ; 02C7 ↑А
    ORI $06                   ; 02C8 ∨
    JMP prepare_column_copy   ; 02CA БП

; Dispatch $00A0 index $05
test_a7_before_copy:
    SUB A7                    ; 02CC −А
    BW2 route_counter_parity  ; 02CD УП2
    ADD A7                    ; 02CF +А
    ST B5                     ; 02D0 ↑В
    ST A7                     ; 02D1 ↑А
    ADD.H A5                  ; 02D2 +СА
    ST.H A4                   ; 02D3 ↑СА
    DISPATCH $00              ; 02D4 ПК
    .byte lo(next_scientific_operation) ; 02D6 dispatch offset

; Dispatch $00A0 index $01
adjust_digit_pointer:
    ORI $08                   ; 02D7 ∨
    SUB B1                    ; 02D9 −В

save_a1_and_copy_b1_to_a0_with_b7:
    ADD B7                    ; 02DA +В
    CALL start_copy_with_exponent ; 02DB ПВ

; Contract · Set bits zero and three in ACC before writing A5.L and entering the mode and digit clear.
select_decimal_mode:
    ORI $09                   ; 02DD ∨
    ST.L A5                   ; 02DF ↑МА
    JMP set_mode_and_clear_digits ; 02E0 БП

select_exponent_path:
    CALL dispatch_decimal_lookup ; 02E2 ПВ
    DISPATCH $04              ; 02E4 ПК
    .byte lo(strip_exponent_sign) ; 02E6 dispatch offset from $02E4
    .byte lo(prepare_exponent_group) ; 02E7 dispatch offset
    .byte lo(select_power_scale) ; 02E8 dispatch offset
    .byte lo(sum_b2_and_be)   ; 02E9 dispatch offset
    .byte lo(move_exponent_to_be) ; 02EA dispatch offset
    .byte lo(isolate_sign_from_be) ; 02EB dispatch offset
    .byte lo(mark_negative_exponent) ; 02EC dispatch offset from $02E4
    .byte lo(extract_sign_and_extend) ; 02ED dispatch offset
    .byte lo(clear_power_parity) ; 02EE dispatch offset from $02E4
    .byte lo(increment_arithmetic_counter) ; 02EF dispatch offset
    .byte lo(seed_power_two)  ; 02F0 dispatch offset from $02E4
    .byte lo(check_exponent_range) ; 02F1 dispatch offset from $02E4
; Entry · Dispatch from $020F, $0457 or $08B3 with ACC zero.
;   Subtract A3.low. W1 set selects the function row. A borrow
;   leaves W1 clear and selects the operation row. Both print,
;   then RET to the arithmetic caller. In bound-overflow the
;   saved return is $32FD in П9, where the type merge still runs.
route_arithmetic_diagnostic:
.scope
.reg return_mode, A3
    SUB.L return_mode         ; 02F2 −МА
.endscope
    BNW1 .operation           ; 02F3 УП0
    CALL select_function_diagnostic ; 02F5 ПВ
    RET                       ; 02F7 ВВ

; Entry · A3.low was nonzero. Pass A3.high through $004E.
.operation:
    CALL select_operation_diagnostic ; 02F8 ПВ
    RET                       ; 02FA ВВ

route_counter_parity:
    DISPATCH $05              ; 02FB ПК
    .byte lo(test_counter_parity) ; 02FD dispatch offset
    .byte $26, $3B            ; 02FE unclassified

; Focus · Multiplication · Follow both packed decimal operands through the runtime.
.org $0300

; Contract · With ACC and page zero, exchange only the digits. Multiplication combines the signs and exponents symmetrically. Fall through with A0 = $08 and A1 = $10.
exchange_and_multiply:
    CALL exchange_digit_groups; 0300 ПВ

; observed · Both languages route 9*3 here through $0854 with A0.H = 3.
; Contract · Combine the signs in B4. Round the first factor at B1 before
;   adding the two scales and one in B2. Prepare both shifts of the second
;   factor, process the first factor in pairs, units before tens, and put
;   each multiplier digit in B3. Normalize the resulting group. See П7 $1602.
multiply_decimal_operands:
    CALL combine_operand_signs      ; 0302 ПВ
    CALL inspect_leading_digit ; 0304 ПВ
; Combine operand exponents, allowing one extra digit before normalization.
    ADD B3                    ; 0306 +В
    ADD B2                    ; 0307 +В
    ADDK.ST 1                 ; 0308 +К↑
    CALL select_second_group_start ; 0309 ПВ
    ADD A0                    ; 030B +А
    ST A1                     ; 030C ↑А
    ORI $10                   ; 030D ∨
    ST A2                     ; 030F ↑А
; A1 receives the pairs starting at $09. A2 starts with the high
; digit at $08. Division exchanges the two destinations.
    CALL finish_shifted_digit_pair ; 0310 ПВ
    ADD B1                    ; 0312 +В
    ST A0                     ; 0313 ↑А
    ORI $06                   ; 0314 ∨
    SUB B1                    ; 0316 −В
    ST A1                     ; 0317 ↑А
    ORI $16                   ; 0318 ∨
    SUB B1                    ; 031A −В
    ST A2                     ; 031B ↑А

.exchange_low_digits:
    ADD A0                    ; 031C +А
    ADDK.ST 1                 ; 031D +К↑
    ADD.L [A0]                ; 031E +М(А)
    ST B3                     ; 031F ↑В
    ST.L [A0]                 ; 0320 ↑М(А)
    ADD.L [A2]                ; 0321 +М(А)
    CALL add_decimal_digits   ; 0322 ПВ
    ADD A2                    ; 0324 +А
    SUBK.ST 1                 ; 0325 −К↑
    ADD.H [A0]                ; 0326 +С(А)
    ST B3                     ; 0327 ↑В
    ST.H [A0]                 ; 0328 ↑С(А)
    ADD.H [A2]                ; 0329 +С(А)
    CALL add_decimal_digits   ; 032A ПВ
    ADD A1                    ; 032C +А
    SUBK.ST 1                 ; 032D −К↑
    BW1 .exchange_low_digits  ; 032E УП1
    JMP clear_before_normalization ; 0330 БП

; observed · Mask B3 and subtract it from B2
combine_sign_and_exponent:
    CALL exchange_decimal_operands ; 0332 ПВ

; observed · Both languages route 9/3 here through $0854 with A0.H = 0.
; Contract · A0.H = 0 at $0854 in both 9/3 runs. The divide path continues through $0600.
divide_decimal_operands:
    CALL combine_operand_signs      ; 0334 ПВ
    ADD B2                    ; 0336 +В
; Quotient exponent = dividend exponent minus divisor exponent before normalization.
    SUB B3                    ; 0337 −В
    ST B2                     ; 0338 ↑В
    DISPATCH $06              ; 0339 ПК
    .byte lo(dispatch_divisor_check) ; 033B dispatch offset

; Dispatch $0854 index $05
; Contract · ACC and page zero. Exchange B2 with B3 and the two eight-byte groups
;   before $033E. This selects the opposite strict inequality. At $3DFC the
;   trainer uses it for > because the right operand is already in group zero.
;   Compare П7 $1163.
compare_second_greater:
    CALL exchange_decimal_operands ; 033C ПВ

; Contract · ACC and page zero. Test whether (B2, $00…07) exceeds (B3, $08…0F).
;   Extract the two signs into A0 and B4. Extend both seven-bit scales in place.
;   Reverse the groups for two negatives. Clobber A0…A2 and the compared fields.
;   Set B4 to zero on success or one otherwise and use A3.low at $07D8. With mode
;   four, RET to $3FE7 restores П9. See trainer-order.md and П7 $1165.
compare_first_greater:
    CALL extract_sign         ; 033E ПВ
.scope
.reg second_sign, A0
.reg first_sign, B4
    ADD second_sign           ; 0340 +А
    ADD first_sign            ; 0341 +В
    SUBK 1                    ; 0342 −К
    BW2 .test_order_bit       ; 0343 УП2
    ADD first_sign            ; 0345 +В
    ANDI high_nibble_mask     ; 0346 ∧
.endscope
    BW1 .compare_exponents    ; 0348 УП1
    CALL exchange_decimal_operands ; 034A ПВ

; Equal signs add to zero modulo 256. Two negative signs
; require the exchange above so that the smaller magnitude wins.
.compare_exponents:
.scope
.reg first_scale, B2
.reg second_scale, B3
.reg scale_difference, B4
    ADD first_scale           ; 034C +В
    SUB second_scale          ; 034D −В
    ST scale_difference       ; 034E ↑В
    SUB scale_difference      ; 034F −В
.endscope
    BW2 .compare_significands ; 0350 УП2

; If signs differ B4 still holds the first sign. Otherwise
; it holds a nonzero scale difference. Doubling copies its
; sign to W2. A set bit means the first field loses.
.test_order_bit:
    ADD B4                    ; 0352 +В
    ADD B4                    ; 0353 +В
    BW2 comparison_failed     ; 0354 УП2
    JMP comparison_succeeded ; 0356 БП

.compare_significands:
    CALL select_first_digit_group ; 0358 ПВ
    ORI $0F                   ; 035A ∨
.scope
.reg first_pair, A0
.reg second_pair, A1
    ST second_pair            ; 035C ↑А

; Starting at zero, subtract y and one, then add x. There is
; a carry precisely for x > y. The branch clears ACC, so the
; reverse test is independent. A tie advances towards pair zero.
.compare_pair:
    SUB [second_pair]         ; 035D −(А)
    SUBK 1                    ; 035E −К
    ADD [first_pair]          ; 035F +(А)
    BW2 comparison_succeeded ; 0360 УП2
    SUB [first_pair]          ; 0362 −(А)
    SUBK 1                    ; 0363 −К
    ADD [second_pair]         ; 0364 +(А)
    BW2 comparison_failed     ; 0365 УП2
    ADD second_pair           ; 0367 +А
    SUBK.ST 1                 ; 0368 −К↑
    ADD first_pair            ; 0369 +А
    SUBK.ST 1                 ; 036A −К↑
    BW1 .compare_pair         ; 036B УП1
.endscope

; Entry · A failed strict comparison or unequal fields set B4 to one via $0889.
comparison_failed:
    DISPATCH $08              ; 036D ПК
    .byte lo(select_first_fill_mode) ; 036F dispatch offset

; Dispatch $0232 index $08
; Contract · ACC and page zero. Replace pair zero with B2 and pair eight with B3.
;   Compare headers first and pairs one to seven in ascending order. The first
;   nonzero difference yields B4 = 1. Equality gives B4 = 0. A0 and A1 advance
;   until a mismatch or low carry in A1. Resume by A3.low at $07D8. Compare П7
;   $1196.
compare_packed_equality:
.scope
.reg first_pair, A0
.reg second_pair, A1
.reg first_header, B2
.reg second_header, B3
    ST first_pair             ; 0370 ↑А
    ORI $08                   ; 0371 ∨
    ST second_pair            ; 0373 ↑А
    ADD first_header          ; 0374 +В
    ST [first_pair]           ; 0375 ↑(А)
    ADD second_header         ; 0376 +В
    ST [second_pair]          ; 0377 ↑(А)

.compare_digit_pairs:
    ADD [first_pair]          ; 0378 +(А)
    SUB [second_pair]         ; 0379 −(А)
    SUBK 1                    ; 037A −К
    BW2 comparison_failed     ; 037B УП2
    ADD first_pair            ; 037D +А
    ADDK.ST 1                 ; 037E +К↑
    ADD second_pair           ; 037F +А
    ADDK.ST 1                 ; 0380 +К↑
    BNW1 .compare_digit_pairs ; 0381 УП0
.endscope

; Entry · With ACC zero write B4 through $07D6, then use the same mode table.
comparison_succeeded:
    DISPATCH $07              ; 0383 ПК
    .byte lo(save_digit_mode) ; 0385 dispatch offset

; Contract · ACC zero. Toggle the second sign in B3 without changing its scale or
;   digits. Join $038A for signed addition. A subtraction from the keyboard
;   instead crosses $3D9F, which negates B2 and requests addition directly.
negate_second_before_sum:
    ADD B3                    ; 0386 +В
    XORI sign_bit             ; 0387 ДС
    ST B3                     ; 0389 ↑В

; observed · Both languages route addition and subtraction here through $0854.
; Contract · Shared signed arithmetic path from $0854 with A0.H = 1 for both 9+3 and 9−3. Follow $03D3 versus $03E6.
combine_signs:
    CALL extract_sign         ; 038A ПВ
    ADD B2                    ; 038C +В
    SUB B3                    ; 038D −В
    ST A2                     ; 038E ↑А
    ADD A0                    ; 038F +А
    ST B3                     ; 0390 ↑В
    SUB A2                    ; 0391 −А
    BW2 .choose_sign_path     ; 0392 УП2
    ADD A2                    ; 0394 +А
    ADD A2                    ; 0395 +А
    BW2 .adjust_exponent      ; 0396 УП2
    ORI $08                   ; 0398 ∨

.prepare_alignment:
    ST A1                     ; 039A ↑А
    ADD A1                    ; 039B +А
    ST A0                     ; 039C ↑А
    SUB.H A2                  ; 039D −СА
    BW1 .scale_digit_offset   ; 039E УП1
    CALL copy_second_digit_group_bytes ; 03A0 ПВ
    SUB.H A1                  ; 03A2 −СА
    BNW1 .route_digits        ; 03A3 УП0
    ADD B3                    ; 03A5 +В
    ST B4                     ; 03A6 ↑В

.route_digits:
    JMP .route_digit_test     ; 03A7 БП

.adjust_exponent:
    SUB A2                    ; 03A9 −А
    ST A2                     ; 03AA ↑А
    ADD A2                    ; 03AB +А
    ADD B2                    ; 03AC +В
    ST B2                     ; 03AD ↑В
    JMP .prepare_alignment    ; 03AE БП

.scale_digit_offset:
    CALL scale_group_index_by_eight ; 03B0 ПВ
    ADD A0                    ; 03B2 +А
    ADD.H A2                  ; 03B3 +СА
    ST A0                     ; 03B4 ↑А
    ADD.L A2                  ; 03B5 +МА
    ADD.L A2                  ; 03B6 +МА
    BNW1 .load_via_a0_into_via_a1 ; 03B7 УП0
    CALL shift_high_digit_in_place ; 03B9 ПВ
    JMP .advance_padding      ; 03BB БП

.load_via_a0_into_via_a1:
    CALL copy_digit_group     ; 03BD ПВ

.pad_group:
    ST [A1]                   ; 03BF ↑(А)

.advance_padding:
    ADD A1                    ; 03C0 +А
    ADDK.ST 1                 ; 03C1 +К↑
    ADD A1                    ; 03C2 +А
    ANDI $07                  ; 03C3 ∧
    BNW1 .pad_group           ; 03C5 УП0

.choose_sign_path:
    ADD B3                    ; 03C7 +В
    ADD B4                    ; 03C8 +В
    SUBK 1                    ; 03C9 −К
    BW2 compare_decimal_groups ; 03CA УП2
    ORI $08                   ; 03CC ∨
    BCDADD                    ; 03CE ЦСЛ
    BW2 .shift_result         ; 03CF УП2
    JMP .route_digit_test     ; 03D1 БП

.shift_result:
    CALL start_forward_nibble_shift ; 03D3 ПВ
    ADDK 1                    ; 03D5 +К
    ST.H [A1]                 ; 03D6 ↑С(А)
    ADD B2                    ; 03D7 +В
    ADDK.ST 1                 ; 03D8 +К↑

.route_digit_test:
    DISPATCH $06              ; 03D9 ПК
    .byte lo(test_a3_low)     ; 03DB dispatch offset

; Dispatch $0232 index $09
dispatch_aligned_digits:
    DISPATCH $08              ; 03DC ПК
    .byte lo(copy_digits_and_dispatch) ; 03DE dispatch offset
    .byte $38, $07, $CD, $38  ; 03DF unclassified

compare_decimal_groups:
    SUB B4                    ; 03E3 −В
    BW2 .subtract_groups      ; 03E4 УП2
    CALL exchange_digit_groups; 03E6 ПВ

.subtract_groups:
    ORI $08                   ; 03E8 ∨
    BCDSUB                    ; 03EA ЦВЧ
    BW2 .clear_result_digits  ; 03EB УП2
    ST A0                     ; 03ED ↑А
    CALL find_complement_start ; 03EE ПВ
    ORI sign_bit              ; 03F0 ∨

.clear_result_digits:
    ST B4                     ; 03F2 ↑В

; Dispatch $0682 index $00
clear_before_normalization:
    CALL select_first_digit_group ; 03F3 ПВ
    ADD A0                    ; 03F5 +А
    ST A1                     ; 03F6 ↑А
    DISPATCH $06              ; 03F7 ПК
    .byte lo(normalize_decimal_digits) ; 03F9 dispatch offset

; Contract · Selector six from $0232 enters with ACC zero. Read
;   $03FC and enter $0686 in bank zero. A3.low is zero in EXP,
;   SIN and the parity test during exponentiation. Compare П7 $15BE.
route_integer_quotient:
    DISPATCH $06              ; 03FA ПК
    .byte lo(split_quotient) ; 03FC dispatch offset

; Observed from $0232. See a-expr-5.
route_decimal_result:
    DISPATCH $02              ; 03FD ПК
    .byte lo(select_decimal_mode) ; 03FF dispatch offset from $03FD

; Focus · Arithmetic lookup · Track the selected byte and the saved exponent.
.org $0400
    .byte $C6, $C7            ; 0400 lookup via $041B
    .byte $7D                 ; 0402 lookup
    .byte $C1                 ; 0403 lookup via $041B
    .byte $0B, $0B, $0B, $10  ; 0404 lookup
    .byte $49, $4A, $4C, $4D, $4F, $50, $4F, $50 ; 0408 lookup via $041B
    .byte $93                 ; 0410 lookup via $041B · SH at −143 and 146
    .byte $93                 ; 0411 lookup via $041B · CH at 146
    .byte $93                 ; 0412 lookup via $041B · CH at −143 or 2 raised to 210
    .byte $C0                 ; 0413 lookup via $041B · TH at 146
    .byte $BE                 ; 0414 lookup via $041B · 0.5 raised to 210
    .byte $93                 ; 0415 unclassified
    .byte $BF                 ; 0416 lookup via $041B · TH at −143
    .byte $7D                 ; 0417 lookup via $041B
    .byte $7B                 ; 0418 lookup via $041B · ARCCOS(0.5)
    .byte $D1, $D2            ; 0419 lookup via $041B · small SH, TH

; observed · Read the byte indexed by ACC on page four
lookup_arithmetic_byte:
    TABLE                     ; 041B ТАБ
    RET                       ; 041C ВВ

; Dispatch $02E4 index $04
move_exponent_to_be:
    CALL split_sign_and_mode  ; 041D ПВ
    ADD B2                    ; 041F +В
    ST BE                     ; 0420 ↑В
    ST B2                     ; 0421 ↑В
    ADD B7                    ; 0422 +В
    ST A0                     ; 0423 ↑А
    ST [A0]                   ; 0424 ↑(А)
    CALL select_first_digit_group ; 0425 ПВ
    ORI $13                   ; 0427 ∨
    SUB [A0]                  ; 0429 −(А)
    BW2 route_sign_marker     ; 042A УП2
    DISPATCH $02              ; 042C ПК
    .byte lo(select_scale_operation) ; 042E dispatch offset
    .byte $38                 ; 042F unclassified

; Observed from $02E4. See a-error-3.
check_exponent_range:
    ADD B2                    ; 0430 +В
    ANDI $40                  ; 0431 ∧
    BNW1 strip_exponent_sign  ; 0433 УП0
    ADD B2                    ; 0435 +В
    ANDI $7F                  ; 0436 ∧
    BNW1 route_arcsin_range_error ; 0438 УП0

; Observed from $02E4. See a-error-3.
strip_exponent_sign:
    ADD B2                    ; 043A +В
    ANDI $7F                  ; 043B ∧
    ST B2                     ; 043D ↑В
    ADD B2                    ; 043E +В
    SUB B1                    ; 043F −В
    ANDI $7F                  ; 0440 ∧
    ADDI $87                  ; 0442 +С
    ADDI $39                  ; 0444 +С
    BW2 route_small_argument_parity ; 0446 УП2
    DISPATCH $02              ; 0448 ПК
    .byte lo(adjust_digit_pointer) ; 044A dispatch offset from $0448

retreat_digit_source:
    ADD A0                    ; 044B +А
    SUBK.ST 1                 ; 044C −К↑

copy_digits_backward:
    ADD [A0]                  ; 044D +(А)
    ST [A1]                   ; 044E ↑(А)
    ADD A1                    ; 044F +А
    SUBK.ST 1                 ; 0450 −К↑
    ADD A0                    ; 0451 +А
    ANDI $07                  ; 0452 ∧
    BNW1 retreat_digit_source ; 0454 УП0
    RET                       ; 0456 ВВ

; Entry · At $0438 a nonzero magnitude selects the diagnostic dispatch. See large-arcsin.
route_arcsin_range_error:
    DISPATCH $02              ; 0457 ПК · large-arcsin
    .byte lo(route_arithmetic_diagnostic) ; 0459 dispatch offset from $0457

; Observed from $02E4. See a-double-cos-0.
mark_negative_exponent:
    ADD B2                    ; 045A +В
    ORI $80                   ; 045B ∨
    JMP commit_exponent       ; 045D БП

prepare_exponent_group:
    CALL split_sign_and_mode  ; 045F ПВ
    ADD B2                    ; 0461 +В
    ST A0                     ; 0462 ↑А
    ADDK 3                    ; 0463 +К
    ST.L A4                   ; 0464 ↑МА
    ADD.H A0                  ; 0465 +СА
    CALL scale_group_number   ; 0466 ПВ
    ADD A2                    ; 0468 +А
    ST A1                     ; 0469 ↑А
    ADD.L A0                  ; 046A +МА
    CALL scale_group_number   ; 046B ПВ
    ADD.H A2                  ; 046D +СА
    ADD A1                    ; 046E +А
    ST BE                     ; 046F ↑В
    ADD B2                    ; 0470 +В
    ANDI $01                  ; 0471 ∧
    ST B2                     ; 0473 ↑В
    JMP route_group_copy      ; 0474 БП

; Contract · From $02E4 split the sign into B4. B2 bits 1…5 nonzero go to $04EA. Otherwise convert the leading one or two digits at $07 to a signed byte in BE, or take the limit path. A0 and A1 are scratch.
select_power_scale:
    CALL select_first_digit_group ; 0476 ПВ
    CALL split_sign_and_mode  ; 0478 ПВ
    ADD B2                    ; 047A +В
    ANDI $3E                  ; 047B ∧
    BNW1 route_limit_check    ; 047D УП0
    SUB B2                    ; 047F −В
    BW1 .read_high_digit      ; 0480 УП1
; A two-digit decimal order can use packed pairs through $62.
; $9D + $62 leaves $FF, but $9D + $63 carries to the limit check.
; Compare power-within and power-large. These are decimal scales,
; not the source exponents 209 and 210.
.scope
.reg scale_pair_offset, A0
.reg scale_magnitude, A1
.reg signed_scale, BE
.reg scale_sign, B4
    ORI $9D                   ; 0482 ∨ · power-index
    ADD [scale_pair_offset]   ; 0484 +(А) · power-index
    BW2 route_limit_check     ; 0485 УП2 · power-index
    ADD [scale_pair_offset]   ; 0487 +(А) · power-index
    ST scale_magnitude        ; 0488 ↑А · power-index
    CALL unpack_scale_digits  ; 0489 ПВ · power-index
    ADD scale_magnitude       ; 048B +А · power-index
    JMP .check_group_limit    ; 048C БП · power-index

.read_high_digit:
    ADD.H [scale_pair_offset] ; 048E +С(А)

.check_group_limit:
; With B4 zero the result is positive. A sign flag of $80 makes
; zero minus B4 borrow. In that case write the negated scale.
    ST signed_scale           ; 048F ↑В
    SUB scale_sign            ; 0490 −В
    BW2 route_decimal_mode_bits ; 0491 УП2
    SUB signed_scale          ; 0493 −В
    ST signed_scale           ; 0494 ↑В
    JMP route_decimal_mode_bits ; 0495 БП
.endscope

sum_b2_and_be:
    ADD B2                    ; 0497 +В
    ADD BE                    ; 0498 +В
    ANDI magnitude_mask       ; 0499 ∧
    ADD [arithmetic_counter]  ; 049B +Я

commit_exponent:
    ST B2                     ; 049D ↑В
    JMP return_to_decimal_lookup ; 049E БП

extract_sign_and_extend:
    ADD B2                    ; 04A0 +В
    ANDI sign_bit             ; 04A1 ∧
    ST [arithmetic_counter]   ; 04A3 ↑Я
    ORI $08                   ; 04A5 ∨
    SUB B1                    ; 04A7 −В
    ADD B7                    ; 04A8 +В
    CALL start_copy_with_exponent ; 04A9 ПВ
    CALL prepare_digit_group_copy ; 04AB ПВ
    JMP .prepare_signed_copy  ; 04AD БП
    .byte $26, $3B            ; 04AF unclassified

.prepare_signed_copy:
    ADDI $88                  ; 04B1 +С
    CALL start_copy_with_exponent ; 04B3 ПВ
    ST A6                     ; 04B5 ↑А
    JMP clear_arithmetic_sign ; 04B6 БП

; Entry · From slot $02EE, clear the parity counter at $37. Even-power then resumes decimal mode selection at $04ED.
clear_power_parity:
    ST [arithmetic_counter]   ; 04B8 ↑Я · even-power
    JMP route_decimal_mode_bits ; 04BA БП · even-power

increment_arithmetic_counter:
    ADD [arithmetic_counter]  ; 04BC +Я
    ADDK.ST 1                 ; 04BE +К↑

clear_arithmetic_sign:
    ADD B2                    ; 04BF +В
    ANDI magnitude_mask       ; 04C0 ∧
    ST B2                     ; 04C2 ↑В
    JMP route_group_copy      ; 04C3 БП

; Entry · From slot $02F0, advance A5 by two and write 2 in the high digit at $0F. The following dispatch shares the mode test after $022B.
seed_power_two:
    ADD A5                    ; 04C5 +А · odd-power
    ADDK.ST 2                 ; 04C6 +К↑ · odd-power
    CALL select_long_digit_group ; 04C7 ПВ · odd-power
    ADDK 2                    ; 04C9 +К · odd-power
    JMP write_power_two       ; 04CA БП · odd-power

; Dispatch $02E4 index $05
isolate_sign_from_be:
    ADD BE                    ; 04CC +В
    ANDI sign_bit             ; 04CD ∧
    ST B3                     ; 04CF ↑В
    BW1 .mask_group_index     ; 04D0 УП1
    SUB BE                    ; 04D2 −В
    ST BE                     ; 04D3 ↑В

.mask_group_index:
    ADD BE                    ; 04D4 +В
    ST A2                     ; 04D5 ↑А
; BE now holds the magnitude. Convert it to two decimal digits.
; For 63 the pair is $63, so $04DB falls through to add one to
; the sign and position byte in B3. A one-digit magnitude instead
; moves the low digit to the high half before filling.
    CALL pack_exponent_digits ; 04D6 ПВ
    CALL select_long_digit_group ; 04D8 ПВ
    SUB.H A2                  ; 04DA −СА
    BW2 .duplicate_digit      ; 04DB УП2
    ADD B3                    ; 04DD +В · tiny-log
    ADDK.ST 1                 ; 04DE +К↑ · tiny-log
    JMP .fill_digit_group     ; 04DF БП · tiny-log

.duplicate_digit:
    ADD.L A2                  ; 04E1 +МА
    ST.H A2                   ; 04E2 ↑СА
    ST.L A2                   ; 04E3 ↑МА

.fill_digit_group:
    ADD A2                    ; 04E4 +А
    CALL fill_digit_group     ; 04E5 ПВ
    DISPATCH $03              ; 04E7 ПК
    .byte lo(exchange_and_multiply) ; 04E9 dispatch offset

route_limit_check:
    DISPATCH $07              ; 04EA ПК
    .byte lo(compare_arithmetic_limit) ; 04EC dispatch offset from $04EA

route_decimal_mode_bits:
    DISPATCH $02              ; 04ED ПК
    .byte lo(select_decimal_mode) ; 04EF dispatch offset

route_sign_marker:
    DISPATCH $02              ; 04F0 ПК
    .byte lo(mark_decimal_sign) ; 04F2 dispatch offset from $04F0

route_group_copy:
    DISPATCH $02              ; 04F3 ПК
    .byte lo(save_a1_and_copy_b1_to_a0_with_b7) ; 04F5 dispatch offset

; Entry · In tiny-arcsin the last byte addition carries. Continue at the parity test on $37.
route_small_argument_parity:
    DISPATCH $05              ; 04F6 ПК · tiny-arcsin
    .byte lo(test_counter_parity) ; 04F8 dispatch offset from $04F6

return_to_decimal_lookup:
    DISPATCH $00              ; 04F9 ПК
    .byte lo(next_scientific_operation) ; 04FB dispatch offset

write_power_two:
    ST.H [A0]                 ; 04FC ↑С(А) · odd-power
    DISPATCH $02              ; 04FD ПК · odd-power
    .byte lo(test_mode_after_digit) ; 04FF dispatch offset from $04FD

; Focus · Math constants · Compare TABLE at $05E6 with П7 at $3DBB.
.org $0500
; Shared with П7 $3D00. A1 selects the first byte. A2 advances one row.
; Short form reads two bytes 29 apart. Their scale and signs remain open.
math_copy_table:
    .nibbles "10 12 50 40 16 60 10 10 58 11"     ; 0500 short row
    .nibbles "17 23 26 52 78 13 23 42 75 13"     ; 050A short row
    .nibbles "41 76 17 31 56 10 26 57 10"        ; 0514 short row
    .nibbles "09 07 07 08 09 09 0A 06 07 68"     ; 051D short row
    .nibbles "38 18 27 37 67 48 98 58 48 27"     ; 0527 short row
    .nibbles "47 77 98 88 38 09 87 77 08"        ; 0531 short row
; Long form reads DOWN one column. The last three columns match
; ln(10) 2.302585092994058, π 3.141592653589798, π/2 1.570796326794908.
; The first eight columns still need interpretation. Preserve the final D.
;             3A 3B 3C 3D 3E 3F 40 41 42 43 44  (starting offset)
    .bcd "29 87 14 20 13 39 65 20 23 31 15"      ; 053A long row
    .bcd "26 12 46 20 12 25 42 62 02 41 70"      ; 0545 long row
    .bcd "69 93 91 22 41 16 92 64 58 59 79"      ; 0550 long row
    .bcd "61 36 89 21 26 78 62 80 50 26 63"      ; 055B long row
    .bcd "39 59 82 82 05 10 76 62 92 53 26"      ; 0566 long row
    .bcd "62 43 93 01 09 48 45 47 99 58 79"      ; 0571 long row
    .bcd "82 41 63 98 81 34 88 09 40 97 49"      ; 057C long row
    .nibbles "07 97 38 78 77 77 67 6D 58 98 08"  ; 0587 long row

retreat_copy_destination:
    ADD A0                    ; 0592 +А
    SUBK.ST 1                 ; 0593 −К↑

; Contract · ACC zero. Copy [A1] to [A0], decrement A1 and
;   stop when A0 and B1 agree modulo eight. Otherwise retreat A0 too.
;   From $025E the first destination is $0F. The last is 8 + (B1 & 7).
;   Doubling it sets W1, so $05A0 takes $05AA. $05A2 has a separate
;   entry from the translator.
copy_group_backwards:
.scope
.reg pair_source, A1
.reg pair_destination, A0
.reg group_boundary, B1
    ADD [pair_source]         ; 0594 +(А)
; In revisit-one the last pair comes from $A1. Its $FF reaches $0F
; unchanged before multiplication.
    ST [pair_destination]     ; 0595 ↑(А)
    ADD pair_source           ; 0596 +А
    SUBK.ST 1                 ; 0597 −К↑
    ADD group_boundary        ; 0598 +В
    SUB pair_destination      ; 0599 −А
    ANDI $07                  ; 059A ∧
    BNW1 retreat_copy_destination ; 059C УП0
    ADD pair_destination      ; 059E +А
    ADD pair_destination      ; 059F +А
    BW1 route_digit_fetch     ; 05A0 УП1
.endscope

; Contract · Save the destination offset in B0 for the filler, then use the returned selector for page $3F.
fill_from_group_boundary:
    ADD A0                    ; 05A2 +А
    ST B0                     ; 05A3 ↑В
    CALL fill_digit_group     ; 05A4 ПВ
    DISPATCH $3F              ; 05A6 ПК
    .byte lo(pop_packed_pairs) ; 05A8 dispatch offset
    .byte $38                 ; 05A9 column via $05E6 in tail-columns

route_digit_fetch:
    DISPATCH $08              ; 05AA ПК
    .byte lo(fetch_group_fill_byte) ; 05AC dispatch offset

test_counter_parity:
    ADD [arithmetic_counter]  ; 05AD +Я
    ANDI $01                  ; 05AF ∧
    BNW1 route_counter_step   ; 05B1 УП0
    JMP .advance_group_count  ; 05B3 БП
    .byte $26, $3B            ; 05B5 columns via $05E6 in tail-columns

.advance_group_count:
    ADD B1                    ; 05B7 +В
    ADDK.ST 1                 ; 05B8 +К↑
    ADD [saved_mode_nibble]   ; 05B9 +Я
    ANDI low_nibble_mask      ; 05BB ∧
    XORI $0E                  ; 05BD ДС
    BNW1 .set_long_mode       ; 05BF УП0
    ADDK 1                    ; 05C1 +К

.set_long_mode:
    ADDI $06                  ; 05C2 +С
    ST.L A3                   ; 05C4 ↑МА
    CALL select_long_digit_group ; 05C5 ПВ
    ST.L A5                   ; 05C7 ↑МА
    ST A4                     ; 05C8 ↑А
    ADD [saved_mode_nibble]   ; 05C9 +Я
    SUBK 3                    ; 05CB −К
    BW1 dispatch_runtime_result ; 05CC УП1
    ADD [saved_mode_nibble]   ; 05CE +Я
    ANDI sign_bit             ; 05D0 ∧
    ADD B2                    ; 05D2 +В
    ST B2                     ; 05D3 ↑В
    ADD [saved_mode_nibble]   ; 05D4 +Я
    ANDI low_nibble_mask      ; 05D6 ∧
    XORI $01                  ; 05D8 ДС
    BNW1 dispatch_runtime_result ; 05DA УП0
    ADD B2                    ; 05DC +В
    ANDI sign_bit             ; 05DD ∧
    BW1 dispatch_runtime_result ; 05DF УП1
    DISPATCH $08              ; 05E1 ПК
    .byte lo(bias_digit_pointer) ; 05E3 dispatch offset from $05E1
    .byte $38                 ; 05E4 unclassified

; Copy the byte selected by A1 through A0. Compare П7 $3DBA.
.scope
.reg destination, A0
.reg column_index, A1
.reg row_stride, A2
.reg stop_bias, B4
; Contract · With ACC zero copy ROM[$0500 + A1] to PAGE:A0.
;   A carry in the low digits of A0 + B4 retreats A0, adds stride A2
;   to A1 modulo 256 and repeats. Otherwise build B3 at $05EC. No
;   table length is checked. In tail-columns this reads instructions
;   from $0592 through $05CC. Compare П7 $3DBA.
copy_math_table_byte:
    ADD column_index          ; 05E5 +А
    TABLE                     ; 05E6 ТАБ
    ST [destination]          ; 05E7 ↑(А)
    ADD destination           ; 05E8 +А
    ADD stop_bias             ; 05E9 +В
    BW1 .route_destination_step ; 05EA УП1
.endscope
    ORI $F8                   ; 05EC ∨
    ADD.L [A0]                ; 05EE +М(А)
    ANDI magnitude_mask       ; 05EF ∧
    ST B3                     ; 05F1 ↑В
    DISPATCH $02              ; 05F2 ПК
    .byte lo(write_low_digit_and_step) ; 05F4 dispatch offset

.route_destination_step:
    DISPATCH $08              ; 05F5 ПК
    .byte lo(retreat_math_destination)    ; 05F7 dispatch offset

route_counter_step:
    DISPATCH $02              ; 05F8 ПК
    .byte lo(decrement_arithmetic_counter) ; 05FA dispatch offset
    .byte $38                 ; 05FB unclassified

; observed · Transfer to page two through the inline table
dispatch_runtime_result:
    DISPATCH $02              ; 05FC ПК
    .byte lo(runtime_store_via_a0) ; 05FE dispatch offset
    .byte $81                 ; 05FF unclassified
