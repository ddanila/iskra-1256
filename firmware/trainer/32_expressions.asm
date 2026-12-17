; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Expression evaluation and packed result storage
; ===============================================

.org $3200

; Recorded calls · read before write BF · changed on return A1, A2, A7, BA, BF
store_b9_and_clear_ba:
    ST B9                     ; 3200 ↑В
    ST BA                     ; 3201 ↑В

.add_bf:
    ADD BF                    ; 3202 +В
    ST [pointer_6_high]       ; 3203 ↑Я
    CALL read_pointer_four    ; 3205 ПВ
    ST [pointer_6_low]        ; 3207 ↑Я
    ADDI $64                  ; 3209 +С
    CALL copy_pointer         ; 320B ПВ

.repeat:
    CALL begin_load_bf_from_pointer_four ; 320D ПВ
    ADDI $1F                  ; 320F +С
    SUB BF                    ; 3211 −В
    BW2 .addk_1               ; 3212 УП2
    CALL read_pointer_four    ; 3214 ПВ
    ST [control_flags]        ; 3216 ↑Я
    CALL advance_pointer_four ; 3218 ПВ
    ADDI $74                  ; 321A +С
    CALL load_pair_and_rewind ; 321C ПВ
    CALL test_control_bit_seven ; 321E ПВ
    BNW1 .addi_74             ; 3220 УП0
    RET                       ; 3222 ВВ

.addi_74:
    ADDI $74                  ; 3223 +С ?
    CALL copy_pointer         ; 3225 ПВ ?
    ADD BA                    ; 3227 +В ?
    SUBK 1                    ; 3228 −К ?
    BW2 .repeat               ; 3229 УП2 ?
    ADD BF                    ; 322B +В ?
    ANDI low_nibble_mask      ; 322C ∧ ?
    ST [execution_mode]       ; 322E ↑Я ?
    ADD [control_flags]       ; 3230 +Я ?
    ANDI low_nibble_mask      ; 3232 ∧ ?
    ST [selector_count]       ; 3234 ↑Я ?
    ADDI $01                  ; 3236 +С ?
    ST BA                     ; 3238 ↑В ?
    JMP .repeat               ; 3239 БП ?

.addk_1:
    ADDK 1                    ; 323B +К
    ST B9                     ; 323C ↑В
    JMP .add_bf               ; 323D БП

; Recorded calls · read before write BF
store_expression_flag_b:
    ST [expression_flag_b]    ; 323F ↑Я
    CALL copy_then_advance_pointer ; 3241 ПВ
    CALL store_b9_and_clear_ba ; 3243 ПВ
    ADD BF                    ; 3245 +В
    ANDI low_nibble_mask      ; 3246 ∧
    ST B7                     ; 3248 ↑В
    ADD B7                    ; 3249 +В
    ST [current_byte]         ; 324A ↑Я
    ADDI $62                  ; 324C +С
    CALL compare_pointer_order ; 324E ПВ
    BW1 .call                 ; 3250 УП1
    SUB B9                    ; 3252 −В
    BW2 .done                 ; 3253 УП2

.call:
    CALL test_numeric_mode_two ; 3255 ПВ

.done:
    RET                       ; 3257 ВВ

; catalog-dryer · from $3269 to RET $3266 · ACC $00 → $00
begin_read_previous_into_field:
    CALL read_previous_into_field ; 3258 ПВ
    CALL retreat_pointer_three_by_two ; 325A ПВ
    CALL expressions_read_previous_into_flags ; 325C ПВ
    ADDI $35                  ; 325E +С
    CALL add_low_digit        ; 3260 ПВ

; catalog-dryer · from $32E5 to RET $3266 · ACC $00 → $00
expressions_add_74:
    ADDI $74                  ; 3262 +С
    CALL save_a2_then_addi_0f ; 3264 ПВ
    RET                       ; 3266 ВВ
    .byte $38, $38            ; 3267 unclassified

; observed · Save the sign of B2 at $30 after reading the previous field
save_operand_sign:
    CALL begin_read_previous_into_field ; 3269 ПВ
    ADD B2                    ; 326B +В
    ANDI sign_bit             ; 326C ∧
    ST [saved_sign]           ; 326E ↑Я
    ADD [expression_flags]    ; 3270 +Я
    SUBK 1                    ; 3272 −К
    BW2 .use_saved_sign       ; 3273 УП2
    CALL arithmetic_common    ; 3275 ПВ
    CALL test_control_bit_five_and_test_w1 ; 3277 ПВ
    ADD [numeric_mode]        ; 3279 +Я
    SUBK 2                    ; 327B −К
    BNW1 .use_saved_sign      ; 327C УП0
    ADDI $3C                  ; 327E +С ?
    CALL save_be_then_add_numeric_mode ; 3280 ПВ ?
    ST [expression_flag_b]    ; 3282 ↑Я ?
    CALL emit_percent_in_mode_two ; 3284 ПВ ?
    ADDI $3E                  ; 3286 +С ?
    CALL save_be_then_add_numeric_mode ; 3288 ПВ ?

.use_saved_sign:
    ADD [saved_sign]          ; 328A +Я
    ST [expression_flags]     ; 328C ↑Я
    RET                       ; 328E ВВ

; catalog-dryer · from $3C37 to RET $329F · ACC $00 → $00
begin_expressions_add_10:
    CALL expressions_add_10   ; 328F ПВ
    CALL invoke_compare_b2_with_40 ; 3291 ПВ
    BW1 .addk_1               ; 3293 УП1
    ADD B2                    ; 3295 +В
    ADD [expression_flags]    ; 3296 +Я
    ADDI $80                  ; 3298 +С
    BW2 .st_expression_flags  ; 329A УП2

.addk_1:
    ADDK 1                    ; 329C +К

.st_expression_flags:
    ST [expression_flags]     ; 329D ↑Я
    RET                       ; 329F ВВ

; catalog-dryer · from $3CE3 to RET $32AA · ACC $00 → $00
begin_advance_stack_pointer:
    CALL advance_stack_pointer ; 32A0 ПВ
    CALL retreat_pointer_three_by_five ; 32A2 ПВ
    CALL pop_pointer_four     ; 32A4 ПВ

; catalog-dryer · from $3F53 to RET $32AA · ACC $00 → $00
pop_pair_with_72:
    ADDI $72                  ; 32A6 +С
    CALL pop_pair             ; 32A8 ПВ
    RET                       ; 32AA ВВ

; catalog-dryer · from $36B9 to RET $32BC · ACC $00 → $00
read_expression_mode:
    ADD [expression_mode]     ; 32AB +Я
    XORI $00                  ; 32AD ДС
    BW1 .call                 ; 32AF УП1
    SUB BA                    ; 32B1 −В
    BW2 .call                 ; 32B2 УП2
    ADDI $64                  ; 32B4 +С ?
    CALL copy_pointer_then_read_pointer_four ; 32B6 ПВ ?
    CALL advance_pointer_four ; 32B8 ПВ ?

.call:
    CALL begin_advance_pointer_four_by_two ; 32BA ПВ
    RET                       ; 32BC ВВ

; Recorded calls · see the register masks for this entry in DAC.
expressions_test_control_bit_five:
    CALL test_control_bit_five ; 32BD ПВ
    BW1 .addi_74              ; 32BF УП1
    ADDI $74                  ; 32C1 +С ?
    CALL read_pointed_byte    ; 32C3 ПВ ?
    ST [expression_flags]     ; 32C5 ↑Я ?
    ADD [expression_flags]    ; 32C7 +Я ?
    XORI $FF                  ; 32C9 ДС ?
    BNW1 .call                ; 32CB УП0 ?
    ST [expression_flags]     ; 32CD ↑Я ?
    JMP .subk_3               ; 32CF БП ?

.addi_74:
    ADDI $74                  ; 32D1 +С
    CALL save_a2_then_addi_07 ; 32D3 ПВ
    ADD [leading_digits]      ; 32D5 +Я
    XORI $FF                  ; 32D7 ДС
    BNW1 .call                ; 32D9 УП0

.subk_3:
    SUBK 3                    ; 32DB −К ?
    CALL expressions_add_45   ; 32DC ПВ ?

.call:
    CALL load_control_flags_into_a6 ; 32DE ПВ
    RET                       ; 32E0 ВВ

; catalog-dryer · from $3A7C to RET $32F3 · ACC $00 → $00
copy_pointer_with_78:
    ADDI $78                  ; 32E1 +С
    CALL copy_pointer         ; 32E3 ПВ

; catalog-dryer · from $3A73 to RET $32F3 · ACC $00 → $00
bias_precision_index:
    CALL expressions_add_74   ; 32E5 ПВ

; catalog-dryer · from $3FC0 to RET $32F3 · ACC $00 → $00
test_six_digit_precision:
    ADD [precision_digits]    ; 32E7 +Я
    XORI $06                  ; 32E9 ДС
    BW1 .addk_4               ; 32EB УП1
    ADDK 3                    ; 32ED +К ?

.addk_4:
    ADDK 4                    ; 32EE +К
    ADDI $70                  ; 32EF +С
    CALL add_low_digit        ; 32F1 ПВ
    RET                       ; 32F3 ВВ

; observed · FORTRAN and ALGOL multiplication probes
; Recorded calls · read before write B2, B3
multiply_path:
    ADDI $10                  ; 32F4 +С

; catalog-dryer · from $328F to RET $32FF · ACC $00 → $00
expressions_add_10:
    ADDI $10                  ; 32F6 +С

; observed · Shared by plus, minus and multiplication in both languages
; Recorded calls · read before write B2, B3
arithmetic_common:
    ADDI $10                  ; 32F8 +С
    BANK                      ; 32FA УСП
    CALL check_digit_bound    ; 32FB ПВ
    CALL compare_expression_bit_four_with_1 ; 32FD ПВ
    RET                       ; 32FF ВВ

.org $3300

; Recorded calls · read before write B2
expressions_subtract_1:
    SUBK 1                    ; 3300 −К
    ST A4                     ; 3301 ↑А
    ADD A4                    ; 3302 +А
    ST [leading_digits]       ; 3303 ↑Я

; observed · Branch on bit five of the control flags
select_by_control_bit_five:
    CALL test_control_bit_five ; 3305 ПВ
    BNW1 .add_a4              ; 3307 УП0
    CALL load_b2_into_b1      ; 3309 ПВ
    RET                       ; 330B ВВ

.add_a4:
    ADD A4                    ; 330C +А ?
    CALL append_byte          ; 330D ПВ ?
    RET                       ; 330F ВВ ?

; observed · Fetch BF and compare it with $20 in the lower bank
; Recorded calls · changed on return A0, A7, BF
check_operand_space:
    CALL begin_load_bf_from_pointer_two ; 3310 ПВ
    BANK                      ; 3312 УСП
    CALL compare_bf_with_20   ; 3313 ПВ
    BW1 check_operand_space   ; 3315 УП1
    RET                       ; 3317 ВВ

; Recorded calls · read before write B2
store_pair_indirect_with_34:
    ADDI $34                  ; 3318 +С
    CALL store_pair_indirect  ; 331A ПВ
    CALL expressions_subtract_1 ; 331C ПВ
    RET                       ; 331E ВВ

; catalog-product · from $38CD to RET $332A · ACC $00 → $00
read_numeric_mode:
    ADD [numeric_mode]        ; 331F +Я
    SUBK 2                    ; 3321 −К
    BNW1 finish_add_1_into_evaluation_flag ; 3322 УП0
    ADD BF                    ; 3324 +В ?
    CALL emit_character_across_banks ; 3325 ПВ ?

; Static call candidate. Bank selection and return path need a trace.
add_1_into_evaluation_flag:
    ADDK 1                    ; 3327 +К ?
    ST [evaluation_flag]      ; 3328 ↑Я ?

finish_add_1_into_evaluation_flag:
    RET                       ; 332A ВВ

; observed · Check $58 before passing $26 to the output helper
emit_ampersand_in_mode_two:
    ADD [numeric_mode]        ; 332B +Я
    SUBK 2                    ; 332D −К
    BNW1 finish_expressions_add_20 ; 332E УП0
    CALL expressions_add_20   ; 3330 ПВ ?
    ADDI $26                  ; 3332 +С ?
    CALL emit_character_across_banks ; 3334 ПВ ?
    CALL add_1_into_evaluation_flag ; 3336 ПВ ?

; Static call candidate. Bank selection and return path need a trace.
expressions_add_20:
    ADDI $20                  ; 3338 +С ?
    CALL emit_character_across_banks ; 333A ПВ ?

finish_expressions_add_20:
    RET                       ; 333C ВВ

; catalog-dryer · from $3CB4 to RET $335A · ACC $00 → $00
mask_control_flags_with_0f:
    ADD [control_flags]       ; 333D +Я
    ANDI low_nibble_mask      ; 333F ∧
    ST [selector_count]       ; 3341 ↑Я

.add_selector_count:
    ADD [selector_count]      ; 3343 +Я
    SUBK.ST 1                 ; 3345 −К↑
    ADD [selector_count]      ; 3346 +Я
    SUBK 1                    ; 3348 −К
    BNW1 .done                ; 3349 УП0
    CALL read_previous_byte_into_b3 ; 334B ПВ
    CALL multiply_path        ; 334D ПВ
    CALL read_previous_byte_into_b3 ; 334F ПВ
    ADD A5                    ; 3351 +А
    XORI $1D                  ; 3352 ДС
    BNW1 .add_selector_count  ; 3354 УП0
    CALL arithmetic_common    ; 3356 ПВ
    JMP .add_selector_count   ; 3358 БП

.done:
    RET                       ; 335A ВВ

; observed · Check $58 and $3B before passing $25 to the output helper
emit_percent_in_mode_two:
    ADD [numeric_mode]        ; 335B +Я
    SUBK 2                    ; 335D −К
    BNW1 .done                ; 335E УП0
    ADD [expression_flag_b]   ; 3360 +Я ?
    SUBK 1                    ; 3362 −К ?
    BW2 .done                 ; 3363 УП2 ?
    CALL expressions_add_20   ; 3365 ПВ ?
    ADDI $25                  ; 3367 +С ?
    CALL emit_character_across_banks ; 3369 ПВ ?
    BANK                      ; 336B УСП ?
    CALL read_translator_left ; 336C ПВ ?
    CALL expressions_add_20   ; 336E ПВ ?

.done:
    RET                       ; 3370 ВВ

; Static call candidate. Bank selection and return path need a trace.
save_be_then_add_numeric_mode:
    ST BE                     ; 3371 ↑В ?
    ADD [numeric_mode]        ; 3372 +Я ?
    XORI $00                  ; 3374 ДС ?
    BW1 .done                 ; 3376 УП1 ?
    CALL expressions_add_20   ; 3378 ПВ ?
    ADD BE                    ; 337A +В ?
    CALL emit_character_across_banks ; 337B ПВ ?
    ADD BE                    ; 337D +В ?
    CALL emit_character_across_banks ; 337E ПВ ?
    ADDI $20                  ; 3380 +С ?
    CALL emit_character_across_banks ; 3382 ПВ ?

.done:
    RET                       ; 3384 ВВ ?

; Recorded calls · read before write A5
load_a5_into_be:
    ADD A5                    ; 3385 +А
    ST BE                     ; 3386 ↑В
    ADD [numeric_mode]        ; 3387 +Я
    SUBK 2                    ; 3389 −К
    BW1 .add_be               ; 338A УП1
    ADDI $20                  ; 338C +С
    CALL emit_character_across_banks ; 338E ПВ
    CALL load_pointer_15_high_into_a3 ; 3390 ПВ
    ADD [control_flags]       ; 3392 +Я
    ANDI low_nibble_mask      ; 3394 ∧
    BW1 .add_be               ; 3396 УП1
    ADDI $7E                  ; 3398 +С
    CALL test_pair_zero       ; 339A ПВ
    BNW1 .add_be              ; 339C УП0
    ST B0                     ; 339E ↑В
    BANK                      ; 339F УСП
    CALL save_b0_and_reset_page ; 33A0 ПВ
    ADD [expression_mode]     ; 33A2 +Я
    SUBK 1                    ; 33A4 −К
    BW2 .addi_28              ; 33A5 УП2
    ADDI $5B                  ; 33A7 +С ?
    CALL emit_character_across_banks ; 33A9 ПВ ?
    BANK                      ; 33AB УСП ?
    CALL save_a5_and_copy_b2_to_a0 ; 33AC ПВ ?
    ADDI $5D                  ; 33AE +С ?
    JMP .emit_character_across_banks ; 33B0 БП ?

.addi_28:
    ADDI $28                  ; 33B2 +С
    CALL emit_character_across_banks ; 33B4 ПВ
    BANK                      ; 33B6 УСП
    CALL save_a5_and_copy_b2_to_a0 ; 33B7 ПВ
    ADDI $29                  ; 33B9 +С

.emit_character_across_banks:
    CALL emit_character_across_banks ; 33BB ПВ

.add_be:
    ADD BE                    ; 33BD +В
    XORI $25                  ; 33BE ДС
    BNW1 .addi_3d             ; 33C0 УП0
    ADDI $A0                  ; 33C2 +С

.addi_3d:
    ADDI $3D                  ; 33C4 +С
    CALL emit_character_across_banks ; 33C6 ПВ
    RET                       ; 33C8 ВВ

; catalog-calibration1 · from $3C00 to RET $33D9 · ACC $00 → $00
expressions_add_7e:
    ADDI $7E                  ; 33C9 +С
    CALL test_pair_zero       ; 33CB ПВ
    BNW1 resume_test_control_bit_five_and_test_w1 ; 33CD УП0
    ADDI $7F                  ; 33CF +С ?
    CALL increment_pointer    ; 33D1 ПВ ?

; Static call candidate. Bank selection and return path need a trace.
expressions_subtract_4:
    SUBK 4                    ; 33D3 −К ?
    CALL expressions_add_45   ; 33D4 ПВ ?
    RET                       ; 33D6 ВВ ?

resume_test_control_bit_five_and_test_w1:
    CALL test_control_bit_five_and_test_w1 ; 33D7 ПВ
    RET                       ; 33D9 ВВ

; Recorded calls · read before write B2 · changed on return B0
compare_expression_bit_four_with_1:
    ADD [expression_bit_four] ; 33DA +Я
    SUBK 1                    ; 33DC −К
    BW2 .done                 ; 33DD УП2
    ADD [control_flags]       ; 33DF +Я
    ANDI $10                  ; 33E1 ∧
    ST [expression_bit_four]  ; 33E3 ↑Я
    ADD [expression_bit_four] ; 33E5 +Я
    SUBK 1                    ; 33E7 −К
    BW2 .done                 ; 33E8 УП2
    ADD [precision_digits]    ; 33EA +Я
    ST B0                     ; 33EC ↑В
    ADD B2                    ; 33ED +В
    ANDI $3F                  ; 33EE ∧
    SUB B0                    ; 33F0 −В
    BW2 .subk_1               ; 33F1 УП2

.done:
    RET                       ; 33F3 ВВ

.subk_1:
    SUBK 1                    ; 33F4 −К ?
    CALL expressions_add_45   ; 33F5 ПВ ?
    RET                       ; 33F7 ВВ ?

; catalog-product · from $3255 to RET $33FF · ACC $00 → $00
test_numeric_mode_two:
    ADD [numeric_mode]        ; 33F8 +Я
    SUBK 2                    ; 33FA −К
    BNW1 .done                ; 33FB УП0
    CALL load_pointer_15_high_into_a3 ; 33FD ПВ ?

.done:
    RET                       ; 33FF ВВ

.org $3400

; catalog-product · from $3D61 to RET $34A1 · ACC $00 → $00
compare_runtime_mode_with_2:
    ADD [runtime_mode]        ; 3400 +Я
    SUBK 2                    ; 3402 −К
    BNW1 finish_initialize_expression_limit ; 3403 УП0
    ADD [expression_count]    ; 3405 +Я
    SUBK.ST 1                 ; 3407 −К↑
    ADD [expression_count]    ; 3408 +Я
    SUBK 1                    ; 340A −К
    BW2 finish_initialize_expression_limit ; 340B УП2
    ADDI $21                  ; 340D +С
    CALL copy_pointer         ; 340F ПВ
    ADDI $B2                  ; 3411 +С
    CALL copy_pointer         ; 3413 ПВ

repeat_begin_load_bf_from_pointer_two:
    CALL begin_load_bf_from_pointer_two ; 3415 ПВ
    ADDI $7F                  ; 3417 +С
    SUB BF                    ; 3419 −В
    BW2 compare_bf_with_27    ; 341A УП2
    ADD BF                    ; 341C +В
    XORI $ED                  ; 341D ДС
    BNW1 .add_bf              ; 341F УП0
    BANK                      ; 3421 УСП
    CALL advance_and_copy_pointer_two ; 3422 ПВ
    ST B0                     ; 3424 ↑В
    JMP repeat_begin_load_bf_from_pointer_two ; 3425 БП

.add_bf:
    ADD BF                    ; 3427 +В
    ADDI $40                  ; 3428 +С
    DISPATCH $34              ; 342A ПК
    .byte $36, $44, $15       ; 342C unclassified
    .byte lo(prepare_pointer_with_cr) ; 342F dispatch offset
    .byte lo(save_a6_and_reset_page_with_4c) ; 3430 dispatch offset
    .byte lo(load_1_into_translation_flag) ; 3431 dispatch offset
    .byte lo(initialize_expression_limit) ; 3432 dispatch offset
    .byte $70, $80, $91, $23, $49, $14, $D0, $23 ; 3433 unclassified
    .byte $2A, $00, $A2, $23, $A2, $00, $49, $2F ; 343B unclassified
    .byte $15, $24, $49, $58, $24, $49, $20, $00 ; 3443 unclassified
    .byte $2D, $15, $23, $A2, $00, $A2, $00, $2A ; 344B unclassified
    .byte $2F, $15            ; 3453 unclassified

; catalog-boiler · first entry from $342A with ACC $00
; Dispatch $342A index $03
prepare_pointer_with_cr:
    ADDI $0D                  ; 3455 +С
    CALL begin_device_read    ; 3457 ПВ
    ADDI $0A                  ; 3459 +С
    CALL begin_device_read    ; 345B ПВ
    JMP repeat_begin_load_bf_from_pointer_two ; 345D БП

; catalog-boiler · first entry from $342A with ACC $00
save_a6_and_reset_page_with_4c:
    ADDI $4C                  ; 345F +С
    CALL save_a6_and_reset_page ; 3461 ПВ
    JMP copy_pointer_with_2b  ; 3463 БП

; catalog-dryer · first entry from $342A with ACC $00
load_1_into_translation_flag:
    ADDK 1                    ; 3465 +К

; catalog-boiler · first entry from $342A with ACC $00
; Dispatch $342A index $06
initialize_expression_limit:
    ST [translation_flag]     ; 3466 ↑Я
    ADDI $10                  ; 3468 +С
    ST [expression_bit_four]  ; 346A ↑Я
    CALL begin_load_48_into_a6 ; 346C ПВ
    JMP repeat_begin_load_bf_from_pointer_two ; 346E БП
    .byte $14, $CE, $23, $20, $01, $38, $24, $48 ; 3470 unclassified
    .byte $58, $24, $48, $68, $2E, $72, $2F, $15 ; 3478 unclassified
    .byte $14, $CE, $16, $FB, $8F, $01, $38, $24 ; 3480 unclassified
    .byte $48, $58, $24, $48, $68, $2E, $82, $2F ; 3488 unclassified
    .byte $15, $25, $3D, $25, $3F, $25, $4C, $14 ; 3490 unclassified
    .byte $D8                 ; 3498 unclassified

copy_pointer_with_2b:
    ADDI $2B                  ; 3499 +С
    CALL copy_pointer         ; 349B ПВ
    ADDI $12                  ; 349D +С
    CALL copy_pointer         ; 349F ПВ

finish_initialize_expression_limit:
    RET                       ; 34A1 ВВ

compare_bf_with_27:
    ADD BF                    ; 34A2 +В
    XORI $27                  ; 34A3 ДС
    BNW1 .add_bf              ; 34A5 УП0
    CALL check_operand_quote  ; 34A7 ПВ
    JMP repeat_begin_load_bf_from_pointer_two ; 34A9 БП

.add_bf:
    ADD BF                    ; 34AB +В
    XORI $29                  ; 34AC ДС
    BNW1 repeat_begin_load_bf_from_pointer_two ; 34AE УП0
    ADD [expression_flag_b]   ; 34B0 +Я
    SUBK 1                    ; 34B2 −К
    BW2 copy_pointer_with_2b  ; 34B3 УП2
    ADDI $A2                  ; 34B5 +С ?
    CALL copy_pointer         ; 34B7 ПВ ?
    JMP prepare_pointer_with_cr ; 34B9 БП ?

; Recorded calls · changed on return A0, A1, A7
expressions_read_previous_into_flags:
    CALL read_previous_into_flags ; 34BB ПВ
    CALL pop_pointer_seven    ; 34BD ПВ
    RET                       ; 34BF ВВ

; catalog-dryer · from $3A75 to RET $34CD · ACC $00 → $00
expressions_expressions_add_10:
    CALL expressions_add_10   ; 34C0 ПВ
    CALL invert_sign_mask     ; 34C2 ПВ
    BNW1 finish_expressions_add_45 ; 34C4 УП0

; Static call candidate. Bank selection and return path need a trace.
expressions_add_45:
    ADDI $45                  ; 34C6 +С ?
    CALL invoke_editor_store_ba_and_clear_a2 ; 34C8 ПВ ?
    BANK                      ; 34CA УСП ?
    CALL select_page_and_clear_digits ; 34CB ПВ ?

finish_expressions_add_45:
    RET                       ; 34CD ВВ

; Recorded calls · changed on return A0, A6, A7
load_48_into_a6:
    ADDI $48                  ; 34CE +С

; Recorded calls · changed on return A0, A6, A7
save_a6_and_reset_page:
    ST A6                     ; 34D0 ↑А
    PAGE                      ; 34D1 УСМ
    CALL read_pointer_two     ; 34D2 ПВ
    ST [A6]                   ; 34D4 ↑(А)
    CALL advance_pointer_two  ; 34D5 ПВ
    RET                       ; 34D7 ВВ

; Recorded calls · changed on return A0, A6, A7
begin_load_48_into_a6:
    CALL load_48_into_a6      ; 34D8 ПВ
    ADDI $4B                  ; 34DA +С
    CALL save_a6_and_reset_page ; 34DC ПВ
    RET                       ; 34DE ВВ

; observed · Compare the fetched BF with $27
check_operand_quote:
    CALL begin_load_bf_from_pointer_two ; 34DF ПВ
    ADD BF                    ; 34E1 +В
    XORI $27                  ; 34E2 ДС
    BW1 .done                 ; 34E4 УП1
    ADD BF                    ; 34E6 +В
    CALL begin_device_read    ; 34E7 ПВ
    JMP check_operand_quote   ; 34E9 БП

.done:
    RET                       ; 34EB ВВ

; catalog-dryer · from $374D to RET $34F8 · ACC $00 → $00
read_pair_backwards_with_6b:
    ADDI $6B                  ; 34EC +С
    CALL read_pair_backwards  ; 34EE ПВ
    CALL retreat_pointer_two  ; 34F0 ПВ
    ADDI $32                  ; 34F2 +С
    CALL add_low_digit        ; 34F4 ПВ
    ST [expression_flags]     ; 34F6 ↑Я
    RET                       ; 34F8 ВВ

; catalog-dryer · from $3654 to RET $34FF · ACC $00 → $00
push_pair_with_6b:
    ADDI $6B                  ; 34F9 +С
    CALL push_pair            ; 34FB ПВ
    CALL advance_pointer_two_twice ; 34FD ПВ
    RET                       ; 34FF ВВ

.org $3500

; catalog-dryer · first entry from $29C0 with ACC $00
; Dispatch $29C0 index $02
save_expression_and_read_token:
    CALL store_expression_flag_b ; 3500 ПВ
    ADD [current_byte]        ; 3502 +Я
    DISPATCH $35              ; 3504 ПК
    .byte $29                 ; 3506 unclassified
    .byte lo(test_ba_before_push) ; 3507 dispatch offset
    .byte lo(expressions_push_current_byte) ; 3508 dispatch offset
    .byte lo(push_adjusted_expression) ; 3509 dispatch offset
    .byte $2C, $3A, $5A       ; 350A unclassified
    .byte lo(check_ba_before_dispatch) ; 350D dispatch offset
    .byte $3A                 ; 350E unclassified

; catalog-boiler · first entry from $3504 with ACC $00
; Dispatch $3504 index $01
test_ba_before_push:
    SUB BA                    ; 350F −В
    BW2 push_expression_flag_a ; 3510 УП2
    ADD [selector_count]      ; 3512 +Я ?
    XORI $01                  ; 3514 ДС ?
    BNW1 expressions_addk_1   ; 3516 УП0 ?
    CALL test_numeric_mode_one ; 3518 ПВ ?

; catalog-boiler · first entry from $3640 with ACC $00
push_expression_flag_a:
    ADD [expression_flag_a]   ; 351A +Я
    CALL push_byte            ; 351C ПВ
    ADDI $42                  ; 351E +С
    CALL subtract_low_digit   ; 3520 ПВ
    JMP expressions_push_current_byte ; 3522 БП

; catalog-dryer · first entry from $3504 with ACC $00
; Dispatch $3504 index $03
push_adjusted_expression:
    CALL read_expression_mode ; 3524 ПВ
    ADDK 2                    ; 3526 +К

push_byte_and_dispatch:
    CALL push_byte            ; 3527 ПВ

; catalog-dryer · first entry from $3562 with ACC $00
expressions_dispatch_page_29:
    DISPATCH $29              ; 3529 ПК
    .byte lo(compare_numeric_mode_two) ; 352B dispatch offset
    .byte $13, $10, $00, $69, $8F, $20, $DD, $2D ; 352C unclassified
    .byte $29, $8F, $20, $3D, $2D, $29, $16, $ED ; 3534 unclassified
    .byte $01, $D7, $01, $E1, $23, $45, $00, $38 ; 353C unclassified
    .byte $1F, $AA, $2D, $52, $24, $3A, $00, $BC ; 3544 unclassified

; catalog-sum · first entry from $3832 with ACC $00
push_pair_with_6d:
    ADDI $6D                  ; 354C +С
    CALL push_pair            ; 354E ПВ
    JMP expressions_push_current_byte ; 3550 БП

expressions_addk_1:
    ADDK 1                    ; 3552 +К ?

save_b0_then_addk_1_with_32:
    ADDI $32                  ; 3553 +С ?
    CALL save_b0_then_addk_1  ; 3555 ПВ ?
    DISPATCH $28              ; 3557 ПК ?
    .byte $D9, $23, $6F, $01, $5B ; 3559 unclassified

; catalog-dryer · first entry from $388E with ACC $00
begin_append_control_flags:
    CALL append_control_flags ; 355E ПВ

; catalog-dryer · first entry from $3869 with ACC $00
expressions_push_current_byte:
    CALL push_current_byte    ; 3560 ПВ
    JMP expressions_dispatch_page_29 ; 3562 БП

; catalog-boiler · first entry from $3504 with ACC $00
; Dispatch $3504 index $07
check_ba_before_dispatch:
    SUB BA                    ; 3564 −В
    BW2 expressions_dispatch_page_29 ; 3565 УП2
    ADDI $46                  ; 3567 +С ?
    CALL copy_pointer         ; 3569 ПВ ?
    ADDI $62                  ; 356B +С ?
    CALL subtract_low_digit   ; 356D ПВ ?
    JMP expressions_dispatch_page_29 ; 356F БП ?

; catalog-dryer · first entry from $29C0 with ACC $00
dispatch_by_a4:
    ADD A4                    ; 3571 +А
    DISPATCH $35              ; 3572 ПК
    .byte lo(expressions_dispatch_page_29) ; 3574 dispatch offset
    .byte lo(expressions_dispatch_page_29) ; 3575 dispatch offset
    .byte lo(expressions_dispatch_page_29) ; 3576 possible offset for $3572
    .byte lo(expressions_add_bf) ; 3577 possible offset for $3572
    .byte lo(load_1_into_evaluation_flag) ; 3578 dispatch offset
    .byte lo(expressions_dispatch_page_29) ; 3579 possible offset for $3572
    .byte lo(expressions_dispatch_page_29) ; 357A possible offset for $3572
    .byte $84                 ; 357B unclassified
    .byte lo(expressions_add_28) ; 357C dispatch offset
    .byte lo(clear_expression_selector) ; 357D dispatch offset
    .byte lo(expressions_add_bf) ; 357E dispatch offset
    .byte lo(expressions_add_bf) ; 357F dispatch offset
    .byte lo(expressions_dispatch_page_29) ; 3580 dispatch offset
    .byte lo(expressions_add_bf) ; 3581 dispatch offset
    .byte lo(expressions_dispatch_page_29) ; 3582 possible offset for $3572
    .byte lo(load_0f_into_current_byte) ; 3583 dispatch offset
    .byte $13, $1F, $14, $DF, $00, $25, $13, $1F ; 3584 unclassified
    .byte $2F, $29            ; 358C unclassified

; catalog-boiler · first entry from $3572 with ACC $00
load_0f_into_current_byte:
    ADDI $0F                  ; 358E +С

repeat_st_current_byte:
    ST [current_byte]         ; 3590 ↑Я
    DISPATCH $39              ; 3592 ПК
    .byte lo(translate_expression_token) ; 3594 dispatch offset

; catalog-dryer · first entry from $3572 with ACC $00
expressions_add_bf:
    ADD BF                    ; 3595 +В
    JMP repeat_st_current_byte ; 3596 БП

; catalog-dryer · first entry from $3798 with ACC $00
set_expression_state:
    ADDK 1                    ; 3598 +К

; catalog-dryer · first entry from $3572 with ACC $00
; Dispatch $3572 index $09
clear_expression_selector:
    ST [expression_state]     ; 3599 ↑Я
    DISPATCH $39              ; 359B ПК
    .byte lo(add_2_into_expression_selector) ; 359D dispatch offset

; catalog-dryer · first entry from $3572 with ACC $00
expressions_add_28:
    ADDI $28                  ; 359E +С
    JMP push_byte_and_dispatch ; 35A0 БП

; catalog-product · first entry from $3832 with ACC $00
load_1_into_evaluation_flag:
    ADDK 1                    ; 35A2 +К
    ST [evaluation_flag]      ; 35A3 ↑Я
    CALL retreat_pointer_two  ; 35A5 ПВ
    ADDI $0F                  ; 35A7 +С
    BANK                      ; 35A9 УСП
    CALL begin_store_ba_and_clear_a2 ; 35AA ПВ
    ST [console_mode]         ; 35AC ↑Я
    JMP expressions_dispatch_page_29 ; 35AE БП

; catalog-boiler · first entry from $29C0 with ACC $00
; Dispatch $29C0 index $00
compare_a4_with_ten:
    ADDI $0A                  ; 35B0 +С
    SUB A4                    ; 35B2 −А
    BW1 expressions_dispatch_page_29 ; 35B3 УП1
    ADD A4                    ; 35B5 +А
    ADDI $F5                  ; 35B6 +С
    DISPATCH $35              ; 35B8 ПК
    .byte lo(set_expression_state) ; 35BA dispatch offset
    .byte lo(expressions_add_bf) ; 35BB dispatch offset
    .byte lo(route_operand_class) ; 35BC dispatch offset
    .byte lo(expressions_add_bf) ; 35BD dispatch offset
    .byte $29                 ; 35BE unclassified

; catalog-dryer · first entry from $35B8 with ACC $00
; Dispatch $35B8 index $02
route_operand_class:
    DISPATCH $38              ; 35BF ПК
    .byte lo(load_a4_into_evaluation_selector) ; 35C1 dispatch offset

; catalog-boiler · first entry from $29C0 with ACC $00
compare_0a_with_a4:
    ADDI $0A                  ; 35C2 +С
    SUB A4                    ; 35C4 −А
    BW1 expressions_dispatch_page_29 ; 35C5 УП1
    ADD A4                    ; 35C7 +А ?
    XORI $0B                  ; 35C8 ДС ?
    BNW1 clear_expression_selector ; 35CA УП0 ?
    CALL compare_ba_with_1    ; 35CC ПВ ?
    BW1 save_b0_then_addk_1_with_32 ; 35CE УП1 ?

; catalog-dryer · first entry from $3832 with ACC $00
push_pair_with_73:
    ADDI $73                  ; 35D0 +С
    CALL push_pair            ; 35D2 ПВ
    ADDI $75                  ; 35D4 +С
    CALL push_pair            ; 35D6 ПВ
    ADD [control_flags]       ; 35D8 +Я
    CALL push_byte            ; 35DA ПВ
    ADDI $1D                  ; 35DC +С
    CALL push_byte            ; 35DE ПВ
    ADDI $74                  ; 35E0 +С
    CALL load_pair_and_rewind ; 35E2 ПВ

; catalog-dryer · first entry from $2968 with ACC $00
append_pair_with_74:
    ADDI $74                  ; 35E4 +С
    CALL append_pair          ; 35E6 ПВ
    ADDI $09                  ; 35E8 +С
    CALL push_byte            ; 35EA ПВ

; catalog-dryer · first entry from $3832 with ACC $00
push_byte_with_0b:
    ADDI $0B                  ; 35EC +С
    CALL push_byte            ; 35EE ПВ

; catalog-dryer · first entry from $20C7 with ACC $00
expressions_add_80:
    ADDI $80                  ; 35F0 +С
    ST [expression_flag_b]    ; 35F2 ↑Я
    JMP expressions_dispatch_page_29 ; 35F4 БП
    .byte $38, $38            ; 35F6 unclassified

; observed · Check output mode then set BF to $21
set_exclamation_after_mode_check:
    CALL emit_ampersand_in_mode_two ; 35F8 ПВ
    ADDI $21                  ; 35FA +С
    ST BF                     ; 35FC ↑В
    CALL read_numeric_mode    ; 35FD ПВ
    RET                       ; 35FF ВВ

.org $3600

; catalog-dryer · first entry from $29C6 with ACC $00
compare_09_with_a4:
    ADDI $09                  ; 3600 +С
    SUB A4                    ; 3602 −А
    BNW1 .add_a4              ; 3603 УП0
    ADD A4                    ; 3605 +А
    ST [current_byte]         ; 3606 ↑Я
    ADDI $44                  ; 3608 +С
    CALL save_a6_and_reset_page ; 360A ПВ

.add_a4:
    ADD A4                    ; 360C +А
    DISPATCH $36              ; 360D ПК
    .byte $1F                 ; 360F unclassified
    .byte lo(copy_workspace_pointers) ; 3610 dispatch offset
    .byte lo(check_workspace_before_copy) ; 3611 dispatch offset
    .byte lo(push_pair_with_6b_and_dispatch) ; 3612 dispatch offset
    .byte $59                 ; 3613 unclassified
    .byte lo(repeat_advance_pointer_two_twice) ; 3614 possible offset for $360D
    .byte $6F                 ; 3615 unclassified
    .byte lo(begin_copy_pointer_with_26) ; 3616 dispatch offset
    .byte lo(repeat_advance_pointer_two_twice) ; 3617 possible offset for $360D
    .byte lo(repeat_advance_pointer_two_twice) ; 3618 possible offset for $360D
    .byte lo(fetch_pointer_four_low) ; 3619 dispatch offset
    .byte lo(append_pair_with_66) ; 361A dispatch offset
    .byte lo(set_expression_flag_a) ; 361B dispatch offset
    .byte lo(reload_be_and_dispatch) ; 361C dispatch offset
    .byte $C1, $DA, $23, $71, $01, $5B, $24, $38 ; 361D unclassified
    .byte $00, $BC, $01, $CD, $24, $44, $25, $38 ; 3625 unclassified
    .byte $24, $38, $20, $00, $2D, $51, $C0, $B5 ; 362D unclassified
    .byte $20, $08, $2D, $51, $30, $35, $9E ; 3635 unclassified

; catalog-boiler · first entry from $360D with ACC $00
; Dispatch $360D index $01
copy_workspace_pointers:
    CALL copy_pointer_with_26 ; 363C ПВ
    CALL copy_pointer_two_to_four ; 363E ПВ
    DISPATCH $35              ; 3640 ПК
    .byte lo(push_expression_flag_a) ; 3642 dispatch offset

; catalog-boiler · first entry from $360D with ACC $00
; Dispatch $360D index $02
check_workspace_before_copy:
    ADD [expression_mode]     ; 3643 +Я
    XORI $00                  ; 3645 ДС
    BW1 invoke_copy_pointer_three_to_seven ; 3647 УП1
    ADDI $72                  ; 3649 +С
    CALL load_pair_and_rewind ; 364B ПВ
    CALL copy_pointer_with_26 ; 364D ПВ

repeat_advance_pointer_two_twice:
    CALL advance_pointer_two_twice ; 364F ПВ

repeat_dispatch_page_29:
    DISPATCH $29              ; 3651 ПК
    .byte lo(compare_numeric_mode_two) ; 3653 dispatch offset

; catalog-dryer · first entry from $360D with ACC $00
push_pair_with_6b_and_dispatch:
    CALL push_pair_with_6b    ; 3654 ПВ

repeat_dispatch_page_35:
    DISPATCH $35              ; 3656 ПК
    .byte lo(expressions_push_current_byte) ; 3658 dispatch offset
    .byte $02, $BD, $2C, $63  ; 3659 unclassified

begin_copy_pointer_two_to_four:
    CALL copy_pointer_two_to_four ; 365D ПВ
    CALL store_pair_indirect_with_34 ; 365F ПВ
    JMP repeat_advance_pointer_two_twice ; 3661 БП
    .byte $02, $B8, $2D, $4F, $23, $42, $09, $64 ; 3663 unclassified
    .byte $00, $44, $2F, $5F, $24, $38, $20, $00 ; 366B unclassified
    .byte $2F, $4F, $14, $F9, $01, $E1, $2F, $51 ; 3673 unclassified

; catalog-dryer · first entry from $360D with ACC $00
begin_copy_pointer_with_26:
    CALL copy_pointer_with_26 ; 367B ПВ
    CALL advance_pointer_two_twice ; 367D ПВ
    CALL test_numeric_mode_one ; 367F ПВ
    CALL test_control_bit_five ; 3681 ПВ
    BW1 repeat_dispatch_page_29 ; 3683 УП1
    JMP repeat_dispatch_page_35 ; 3685 БП

; catalog-boiler · first entry from $360D with ACC $00
; Dispatch $360D index $0A
fetch_pointer_four_low:
    CALL fetch_and_store_pointer_low ; 3687 ПВ
    ST [pointer_4_high]       ; 3689 ↑Я
    CALL copy_pointer_four_to_two ; 368B ПВ

; observed · Check for mode two before resuming the output path
check_mode_and_resume_output:
    CALL emit_ampersand_in_mode_two ; 368D ПВ
    JMP repeat_dispatch_page_29 ; 368F БП
    .byte $38                 ; 3691 unclassified

; catalog-dryer · first entry from $360D with ACC $00
append_pair_with_66:
    ADDI $66                  ; 3692 +С
    CALL append_pair          ; 3694 ПВ
    ADDI $32                  ; 3696 +С
    CALL store_pair_indirect  ; 3698 ПВ
    JMP repeat_advance_pointer_two_twice ; 369A БП

; catalog-dryer · first entry from $360D with ACC $00
set_expression_flag_a:
    ADDI $80                  ; 369C +С
    ST [expression_flag_a]    ; 369E ↑Я
    ST [size_high]            ; 36A0 ↑Я
    ST [size_low]             ; 36A2 ↑Я
    CALL check_operand_space  ; 36A4 ПВ
    ADDI $1F                  ; 36A6 +С
    SUB BF                    ; 36A8 −В
    BW2 .store_expression_flag_b ; 36A9 УП2
    ST [expression_flag_b]    ; 36AB ↑Я
    CALL retreat_pointer_two  ; 36AD ПВ
    JMP repeat_dispatch_page_29 ; 36AF БП

.store_expression_flag_b:
    CALL store_expression_flag_b ; 36B1 ПВ
    ADD [current_byte]        ; 36B3 +Я
    XORI $03                  ; 36B5 ДС
    BNW1 repeat_dispatch_page_29 ; 36B7 УП0
    CALL read_expression_mode ; 36B9 ПВ
    JMP repeat_dispatch_page_29 ; 36BB БП

; catalog-dryer · first entry from $360D with ACC $00
; Dispatch $360D index $0D
reload_be_and_dispatch:
    CALL fetch_interpreter_state ; 36BD ПВ
    JMP repeat_dispatch_page_29 ; 36BF БП
    .byte $0D, $DC, $25, $6E, $24, $58, $69, $2D ; 36C1 unclassified
    .byte $CE, $00, $B7, $2C, $51, $23, $42, $00 ; 36C9 unclassified
    .byte $82, $2C, $51, $0B, $FA, $13, $1F, $2F ; 36D1 unclassified
    .byte $CE                 ; 36D9 unclassified

; catalog-dryer · first entry from $3CDB with ACC $00
add_low_digit_with_23:
    ADDI $23                  ; 36DA +С
    CALL add_low_digit        ; 36DC ПВ
    JMP repeat_dispatch_page_29 ; 36DE БП

; Recorded calls · changed on return A0, A1
copy_pointer_with_26:
    ADDI $26                  ; 36E0 +С
    CALL copy_pointer         ; 36E2 ПВ
    BANK                      ; 36E4 УСП
    CALL retreat_and_save_current ; 36E5 ПВ
    RET                       ; 36E7 ВВ

invoke_copy_pointer_three_to_seven:
    BANK                      ; 36E8 УСП
    CALL copy_pointer_three_to_seven ; 36E9 ПВ
    JMP begin_copy_pointer_two_to_four ; 36EB БП

; catalog-product · from $367F to RET $36F7 · ACC $00 → $00
test_numeric_mode_one:
    ADD [numeric_mode]        ; 36ED +Я
    XORI $01                  ; 36EF ДС
    BNW1 .done                ; 36F1 УП0
    CALL expressions_add_20   ; 36F3 ПВ ?
    CALL load_pointer_15_high_into_a3 ; 36F5 ПВ ?

.done:
    RET                       ; 36F7 ВВ

; Recorded calls · read before write BF · changed on return A0, A7, BF
load_bf_into_pointer_4_low:
    ADD BF                    ; 36F8 +В
    ST [pointer_4_low]        ; 36F9 ↑Я

; Recorded calls · changed on return A0, A7, BF
begin_load_bf_from_pointer_two:
    CALL load_bf_from_pointer_two ; 36FB ПВ
    CALL advance_pointer_two  ; 36FD ПВ
    RET                       ; 36FF ВВ

.org $3700

; catalog-dryer · first entry from $29CB with ACC $00
expressions_add_a4:
    ADD A4                    ; 3700 +А
    ORI $10                   ; 3701 ∨
    ST [current_byte]         ; 3703 ↑Я
    ADD A4                    ; 3705 +А
    ST [evaluation_selector]  ; 3706 ↑Я
    ADDK 1                    ; 3708 +К
    ST [expression_state]     ; 3709 ↑Я
    DISPATCH $39              ; 370B ПК
    .byte lo(add_4_via_ladder) ; 370D dispatch offset

; catalog-calibration2 · first entry from $398C with ACC $00
; Dispatch $398C index $00
test_six_before_dispatch:
    CALL begin_precision_test ; 370E ПВ
    DISPATCH $35              ; 3710 ПК
    .byte lo(expressions_push_current_byte) ; 3712 dispatch offset

; catalog-dryer · first entry from $398C with ACC $00
; Dispatch $398C index $01
copy_b2_and_check_workspace:
    CALL load_b2_into_b1      ; 3713 ПВ
    ADD [expression_mode]     ; 3715 +Я
    XORI $00                  ; 3717 ДС
    BW1 .addi_11              ; 3719 УП1
    CALL expressions_add_2    ; 371B ПВ

.addi_11:
    ADDI $11                  ; 371D +С
    CALL push_byte            ; 371F ПВ
    DISPATCH $35              ; 3721 ПК
    .byte lo(append_pair_with_74) ; 3723 dispatch offset
    .byte $24, $42, $68, $2E, $10, $12, $A0, $23 ; 3724 unclassified
    .byte $23, $00, $38, $23, $6A, $02, $44, $23 ; 372C unclassified
    .byte $62, $00, $A2, $23, $02, $00, $49, $23 ; 3734 unclassified
    .byte $15                 ; 373C unclassified

repeat_push_byte:
    CALL push_byte            ; 373D ПВ

; catalog-dryer · first entry from $398C with ACC $00
; Dispatch $398C index $05
route_expression_comparison:
    DISPATCH $29              ; 373F ПК
    .byte lo(compare_numeric_mode_two) ; 3741 dispatch offset

; catalog-dryer · first entry from $398C with ACC $00
dispatch_to_page_38:
    DISPATCH $38              ; 3742 ПК
    .byte lo(begin_append_field_byte) ; 3744 dispatch offset
    .byte $1A, $F7, $2F, $3F  ; 3745 unclassified

; catalog-boiler · first entry from $398C with ACC $00
; Dispatch $398C index $06
retreat_stack_and_dispatch:
    CALL retreat_stack_pointer ; 3749 ПВ
    JMP resume_dispatch_page_38 ; 374B БП

; catalog-dryer · first entry from $398C with ACC $00
begin_read_pair_backwards_with_6b:
    CALL read_pair_backwards_with_6b ; 374D ПВ
    CALL read_numeric_mode    ; 374F ПВ
    DISPATCH $36              ; 3751 ПК
    .byte lo(check_mode_and_resume_output) ; 3753 dispatch offset
    .byte $02, $CC, $2C, $3F, $00, $25 ; 3754 unclassified

; catalog-boiler · first entry from $3D90 with ACC $00
load_pair_and_rewind_with_37_into_a6:
    CALL load_pair_and_rewind_with_37 ; 375A ПВ
    ST A6                     ; 375C ↑А
    ADD [control_flags]       ; 375D +Я
    ST.L A6                   ; 375F ↑МА

.sub_a6:
    SUB A6                    ; 3760 −А
    BW1 .addi_62              ; 3761 УП1
    ADD A6                    ; 3763 +А ?
    SUBK.ST 1                 ; 3764 −К↑ ?
    ADDI $6D                  ; 3765 +С ?
    CALL push_pair            ; 3767 ПВ ?
    ADDI $21                  ; 3769 +С ?
    CALL push_byte            ; 376B ПВ ?
    JMP .sub_a6               ; 376D БП ?

.addi_62:
    ADDI $62                  ; 376F +С
    CALL copy_pointer         ; 3771 ПВ
    CALL set_exclamation_after_mode_check ; 3773 ПВ
    CALL test_numeric_mode_two ; 3775 ПВ
    JMP route_expression_comparison ; 3777 БП
    .byte $00, $25, $31, $09, $95, $2D, $5A, $23 ; 3779 unclassified
    .byte $29, $2F, $3D       ; 3781 unclassified

; catalog-dryer · first entry from $29CB with ACC $00
load_a4_into_current_byte:
    ADD A4                    ; 3784 +А
    ST [current_byte]         ; 3785 ↑Я
    ADD A4                    ; 3787 +А
    DISPATCH $37              ; 3788 ПК
    .byte lo(expressions_dispatch_page_35) ; 378A dispatch offset
    .byte lo(expressions_dispatch_page_35) ; 378B dispatch offset
    .byte lo(test_expression_count) ; 378C dispatch offset
    .byte lo(route_expression_comparison) ; 378D possible offset for $3788
    .byte lo(route_expression_comparison) ; 378E possible offset for $3788
    .byte lo(route_expression_comparison) ; 378F possible offset for $3788
    .byte lo(route_expression_comparison) ; 3790 possible offset for $3788
    .byte lo(route_expression_comparison) ; 3791 possible offset for $3788
    .byte lo(push_byte_with_28) ; 3792 dispatch offset
    .byte $B3                 ; 3793 unclassified
    .byte lo(resume_numeric_mode) ; 3794 dispatch offset
    .byte $3F, $B3, $10       ; 3795 unclassified

; catalog-dryer · first entry from $3788 with ACC $00
expressions_dispatch_page_35:
    DISPATCH $35              ; 3798 ПК
    .byte lo(set_expression_state) ; 379A dispatch offset

; observed · Test $38 against one before the backward transfer
test_expression_count:
    ADD [expression_mode]     ; 379B +Я
    SUBK 1                    ; 379D −К
    BW2 expressions_dispatch_page_35 ; 379E УП2
    JMP route_expression_comparison ; 37A0 БП

; catalog-boiler · first entry from $3788 with ACC $00
push_byte_with_28:
    ADDI $28                  ; 37A2 +С
    CALL push_byte            ; 37A4 ПВ
    CALL execution_load_bf_from_pointer_four ; 37A6 ПВ
    ADDI $6F                  ; 37A8 +С
    CALL push_pair            ; 37AA ПВ
    ADDI $0C                  ; 37AC +С
    CALL push_byte            ; 37AE ПВ

resume_dispatch_page_38:
    DISPATCH $38              ; 37B0 ПК
    .byte lo(store_expression_flag_a) ; 37B2 dispatch offset
    .byte $6C, $25, $43, $30, $39, $42 ; 37B3 unclassified

; catalog-boiler · first entry from $3788 with ACC $00
resume_numeric_mode:
    CALL read_numeric_mode    ; 37B9 ПВ
    CALL check_operand_space  ; 37BB ПВ
    CALL read_numeric_mode    ; 37BD ПВ
    DISPATCH $39              ; 37BF ПК
    .byte lo(translate_expression_token) ; 37C1 dispatch offset

; observed · Set bit five in the byte stored at $47 and dispatch on A4
dispatch_marked_expression:
    ADD A4                    ; 37C2 +А
    ORI $20                   ; 37C3 ∨
    ST [current_byte]         ; 37C5 ↑Я
    ADD A4                    ; 37C7 +А
    DISPATCH $37              ; 37C8 ПК
    .byte lo(invoke_select_page_and_clear_digits) ; 37CA dispatch offset
    .byte lo(expressions_save_b2_and_reset_page) ; 37CB dispatch offset
    .byte lo(invoke_save_b2_and_reset_page) ; 37CC dispatch offset
    .byte lo(route_expression_comparison) ; 37CD possible offset for $37C8
    .byte lo(route_expression_comparison) ; 37CE possible offset for $37C8
    .byte lo(save_expression_index) ; 37CF dispatch offset
    .byte lo(save_expression_index) ; 37D0 possible offset for $37C8
    .byte lo(save_expression_index) ; 37D1 dispatch offset
    .byte lo(route_expression_comparison) ; 37D2 possible offset for $37C8
    .byte lo(route_expression_comparison) ; 37D3 possible offset for $37C8
    .byte $F7                 ; 37D4 unclassified
    .byte lo(route_expression_comparison) ; 37D5 possible offset for $37C8
    .byte lo(resume_numeric_mode) ; 37D6 dispatch offset
    .byte $F9, $B9            ; 37D7 unclassified

; catalog-dryer · first entry from $37C8 with ACC $00
invoke_select_page_and_clear_digits:
    BANK                      ; 37D9 УСП
    CALL select_page_and_clear_digits ; 37DA ПВ

reset_expression_bits:
    ST [expression_bit_five]  ; 37DC ↑Я
    ST [expression_bit_four]  ; 37DE ↑Я
    JMP route_expression_comparison ; 37E0 БП

; catalog-dryer · first entry from $37C8 with ACC $00
expressions_save_b2_and_reset_page:
    BANK                      ; 37E2 УСП
    CALL save_b2_and_reset_page ; 37E3 ПВ
    JMP reset_expression_bits ; 37E5 БП

; catalog-dryer · first entry from $37C8 with ACC $00
invoke_save_b2_and_reset_page:
    BANK                      ; 37E7 УСП
    CALL save_b2_and_reset_page ; 37E8 ПВ
    ADDI $20                  ; 37EA +С
    ST [leading_digits]       ; 37EC ↑Я
    JMP reset_expression_bits ; 37EE БП

; observed · Store A4 at $45 then add $18
save_expression_index:
    ADD A4                    ; 37F0 +А
    ST [device_code]          ; 37F1 ↑Я
    ADDI $18                  ; 37F3 +С
    JMP repeat_push_byte      ; 37F5 БП
    .byte $23, $0B, $23, $2F, $25, $47, $2F, $BF ; 37F7 unclassified
    .byte $38                 ; 37FF unclassified

.org $3800

; catalog-dryer · first entry from $29D2 with ACC $00
compare_a4_with_02:
    ADD A4                    ; 3800 +А
    XORI $02                  ; 3801 ДС
    BNW1 add_a4               ; 3803 УП0
    CALL load_48_into_a6      ; 3805 ПВ ?
    ADDI $17                  ; 3807 +С ?

expressions_push_byte:
    CALL push_byte            ; 3809 ПВ

expressions_repeat_dispatch_page_29:
    DISPATCH $29              ; 380B ПК
    .byte lo(compare_numeric_mode_two) ; 380D dispatch offset

add_a4:
    ADD A4                    ; 380E +А
    ORI $10                   ; 380F ∨
    ST [current_byte]         ; 3811 ↑Я
    ADD A4                    ; 3813 +А
    ADDI $F6                  ; 3814 +С
    DISPATCH $38              ; 3816 ПК
    .byte $2C, $1E            ; 3818 unclassified
    .byte lo(begin_push_pair_with_6b) ; 381A dispatch offset
    .byte lo(dispatch_expression_page) ; 381B dispatch offset
    .byte lo(begin_push_current_byte) ; 381C dispatch offset
    .byte lo(expressions_push_pointer_two) ; 381D dispatch offset

; catalog-dryer · first entry from $3816 with ACC $00
begin_push_pair_with_6b:
    CALL push_pair_with_6b    ; 381E ПВ
    CALL copy_pointer_two_to_four ; 3820 ПВ
    CALL advance_pointer_two_twice ; 3822 ПВ
    ADDI $34                  ; 3824 +С
    CALL store_pair_indirect  ; 3826 ПВ
    ADD [control_flags]       ; 3828 +Я
    CALL push_byte            ; 382A ПВ
    CALL push_current_byte    ; 382C ПВ
    ADDK 1                    ; 382E +К

; catalog-dryer · first entry from $382E with ACC $01
add_3_via_ladder:
    ADDK 1                    ; 382F +К

; catalog-dryer · first entry from $382F with ACC $02
; Dispatch $397A index $0C
select_pair_push:
    ADDK 1                    ; 3830 +К

; catalog-dryer · first entry from $3830 with ACC $03
expressions_add_1:
    ADDK 1                    ; 3831 +К

; observed · Dispatch to expression handlers on page $35
dispatch_expression_page:
    DISPATCH $35              ; 3832 ПК
    .byte lo(push_pair_with_73) ; 3834 dispatch offset
    .byte lo(expressions_add_28) ; 3835 dispatch offset
    .byte lo(load_1_into_evaluation_flag) ; 3836 dispatch offset
    .byte lo(push_pair_with_6d) ; 3837 dispatch offset
    .byte lo(push_byte_with_0b) ; 3838 dispatch offset
    .byte $24, $42, $68, $2E, $43, $30, $23, $6E ; 3839 unclassified

; catalog-dryer · first entry from $3742 with ACC $00
begin_append_field_byte:
    CALL append_field_byte    ; 3841 ПВ

; catalog-dryer · first entry from $21E0 with ACC $00
begin_push_current_byte:
    CALL push_current_byte    ; 3843 ПВ

push_byte_with_0e:
    ADDI $0E                  ; 3845 +С
    CALL push_byte            ; 3847 ПВ

expressions_repeat_dispatch_page_35:
    DISPATCH $35              ; 3849 ПК
    .byte lo(expressions_add_80) ; 384B dispatch offset

; catalog-dryer · first entry from $35BF with ACC $00
load_a4_into_evaluation_selector:
    ADD A4                    ; 384C +А
    ST [evaluation_selector]  ; 384D ↑Я
    ADD A4                    ; 384F +А
    ORI $30                   ; 3850 ∨
    ST [current_byte]         ; 3852 ↑Я
    DISPATCH $39              ; 3854 ПК
    .byte lo(load_1_into_expression_selector) ; 3856 dispatch offset

; catalog-sum · first entry from $397A with ACC $00
; Dispatch $397A index $03
check_workspace_before_push:
    ADD [expression_mode]     ; 3857 +Я
    SUBK 1                    ; 3859 −К
    BW2 dispatch_to_page_35   ; 385A УП2
    ADD [expression_flags]    ; 385C +Я
    SUBK 1                    ; 385E −К
    BW2 .addi_23              ; 385F УП2
    CALL begin_advance_stack_pointer ; 3861 ПВ
    JMP expressions_repeat_dispatch_page_29 ; 3863 БП

.addi_23:
    ADDI $23                  ; 3865 +С
    CALL add_low_digit        ; 3867 ПВ

; catalog-boiler · first entry from $38AD with ACC $00
dispatch_to_page_35:
    DISPATCH $35              ; 3869 ПК
    .byte lo(expressions_push_current_byte) ; 386B dispatch offset

; catalog-sum · first entry from $397A with ACC $00
test_expression_mode_zero:
    ADD [expression_mode]     ; 386C +Я
    XORI $00                  ; 386E ДС
    BW1 expressions_repeat_dispatch_page_29 ; 3870 УП1
    DISPATCH $35              ; 3872 ПК ?
    .byte $98, $01, $DC, $2F, $69, $00, $25, $01 ; 3874 unclassified
    .byte $95, $25, $3B, $24, $42, $20, $00, $2D ; 387C unclassified
    .byte $69, $30, $36, $DA  ; 3884 unclassified

; catalog-dryer · first entry from $397A with ACC $00
set_expression_flag_b:
    ADDI $80                  ; 3888 +С
    ST [expression_flag_b]    ; 388A ↑Я
    CALL append_pointer_seven ; 388C ПВ
    DISPATCH $35              ; 388E ПК
    .byte lo(begin_append_control_flags) ; 3890 dispatch offset

; observed · Set bit five in the byte stored at $47 and dispatch to page $38
dispatch_marked_operand:
    ADD A4                    ; 3891 +А
    ORI $20                   ; 3892 ∨
    ST [current_byte]         ; 3894 ↑Я
    ADD A4                    ; 3896 +А
    DISPATCH $38              ; 3897 ПК
    .byte lo(set_expression_mode_high_bit) ; 3899 dispatch offset
    .byte lo(add_3_via_ladder) ; 389A dispatch offset
    .byte lo(expressions_push_pointer_two) ; 389B dispatch offset
    .byte lo(test_workspace_for_operand) ; 389C dispatch offset
    .byte lo(dispatch_to_page_35) ; 389D dispatch offset
    .byte lo(set_device_code) ; 389E dispatch offset
    .byte lo(dispatch_to_page_35) ; 389F dispatch offset
    .byte lo(set_device_code) ; 38A0 dispatch offset
    .byte $D7                 ; 38A1 unclassified
    .byte lo(dispatch_to_page_35) ; 38A2 dispatch offset
    .byte $D8                 ; 38A3 unclassified
    .byte $E0                 ; 38A4 unclassified
    .byte lo(expressions_repeat_dispatch_page_29) ; 38A5 possible offset for $3897
    .byte lo(expressions_add_1) ; 38A6 dispatch offset
    .byte $0B, $0B            ; 38A7 unclassified

; catalog-product · first entry from $3897 with ACC $00
set_expression_mode_high_bit:
    ADDI $80                  ; 38A9 +С
    ST [expression_mode]      ; 38AB ↑Я
    JMP dispatch_to_page_35   ; 38AD БП

; catalog-dryer · first entry from $3816 with ACC $00
expressions_push_pointer_two:
    CALL push_pointer_two     ; 38AF ПВ
    ADDI $16                  ; 38B1 +С
    JMP expressions_push_byte ; 38B3 БП

; catalog-boiler · first entry from $3897 with ACC $00
; Dispatch $3897 index $03
test_workspace_for_operand:
    ADD [expression_mode]     ; 38B5 +Я
    SUBK 1                    ; 38B7 −К
    BW2 expressions_repeat_dispatch_page_29 ; 38B8 УП2
    ADD [expression_flag_b]   ; 38BA +Я ?
    CALL append_byte          ; 38BC ПВ ?
    ADDI $28                  ; 38BE +С ?
    CALL push_byte            ; 38C0 ПВ ?
    JMP push_byte_with_0e     ; 38C2 БП ?

; catalog-double · first entry from $3897 with ACC $00
set_device_code:
    ADD A4                    ; 38C4 +А
    ST [device_code]          ; 38C5 ↑Я
    ADDI $28                  ; 38C7 +С
    CALL push_byte            ; 38C9 ПВ
    CALL push_current_byte    ; 38CB ПВ

; catalog-boiler · first entry from $3C93 with ACC $00
; Dispatch $3C93 index $00
prepare_line_output:
    CALL read_numeric_mode    ; 38CD ПВ
    BANK                      ; 38CF УСП
    CALL send_line_ending     ; 38D0 ПВ
    ST B0                     ; 38D2 ↑В

; catalog-boiler · first entry from $38D2 with ACC $00
store_expression_flag_a:
    ST [expression_flag_a]    ; 38D3 ↑Я
    JMP expressions_repeat_dispatch_page_35 ; 38D5 БП
    .byte $6C, $25, $42, $23, $20, $25, $3C, $2F ; 38D7 unclassified
    .byte $0B, $00, $00, $23, $72, $09, $64, $18 ; 38DF unclassified
    .byte $ED, $25, $43, $30, $39, $40 ; 38E7 unclassified

; catalog-boiler · from $375A to RET $38F9 · ACC $00 → $00
load_pair_and_rewind_with_37:
    ADDI $37                  ; 38ED +С
    CALL load_pair_and_rewind ; 38EF ПВ
    ADDI $67                  ; 38F1 +С
    CALL read_pair_backwards  ; 38F3 ПВ
    ADDI $32                  ; 38F5 +С
    CALL add_low_digit        ; 38F7 ПВ
    RET                       ; 38F9 ВВ

; observed · FORTRAN and ALGOL division probes
; Recorded calls · read before write B2
divide_path:
    CALL begin_read_previous_into_flags ; 38FA ПВ
    BANK                      ; 38FC УСП
    CALL begin_load_b2_into_a2 ; 38FD ПВ
    RET                       ; 38FF ВВ

.org $3900
    .byte $01                 ; 3900 unclassified
    .byte $0C, $0C, $0C       ; 3901 lookup
    .byte $0C, $01, $01       ; 3904 unclassified
    .byte $01                 ; 3907 lookup
    .byte $0C                 ; 3908 unclassified
    .byte $01, $0B, $01, $01  ; 3909 lookup
    .byte $0A                 ; 390D unclassified
    .byte $01, $0A, $01, $01  ; 390E lookup
    .byte $01                 ; 3912 unclassified
    .byte $01                 ; 3913 lookup
    .byte $01, $02            ; 3914 unclassified
    .byte $02                 ; 3916 lookup
    .byte $01                 ; 3917 unclassified
    .byte $00                 ; 3918 lookup
    .byte $00, $00, $00       ; 3919 unclassified
    .byte $01, $00, $00, $00, $00, $00, $01 ; 391C lookup
    .byte $08                 ; 3923 unclassified
    .byte $01, $01, $01, $01, $00, $01, $0A, $09 ; 3924 lookup
    .byte $08, $09            ; 392C lookup
    .byte $08, $08            ; 392E unclassified
    .byte $01, $01            ; 3930 lookup
    .byte $01                 ; 3932 unclassified
    .byte $01, $00            ; 3933 lookup
    .byte $03, $04, $05, $06, $07, $01, $01 ; 3935 unclassified
    .byte $08, $02, $08       ; 393C lookup
    .byte $00, $6C            ; 393F unclassified

; catalog-dryer · first entry from $370B with ACC $00
add_4_via_ladder:
    ADDK 1                    ; 3941 +К
    ADDK 1                    ; 3942 +К

; catalog-dryer · first entry from $359B with ACC $00
add_2_into_expression_selector:
    ADDK 2                    ; 3943 +К
    ST [expression_selector]  ; 3944 ↑Я
    JMP fetch_pair_66_into_a5 ; 3946 БП

; catalog-dryer · first entry from $3854 with ACC $00
load_1_into_expression_selector:
    ADDK 1                    ; 3948 +К

; catalog-dryer · first entry from $3948 with ACC $01
; Dispatch $3592 index $00
; Dispatch $37BF index $00
translate_expression_token:
    ST [expression_selector]  ; 3949 ↑Я
    ADD [current_byte]        ; 394B +Я
    TABLE                     ; 394D ТАБ
    ST [expression_state]     ; 394E ↑Я

; catalog-dryer · first entry from $3946 with ACC $00
fetch_pair_66_into_a5:
    CALL fetch_stack_pointer  ; 3950 ПВ
    ST A5                     ; 3952 ↑А
    ADD [expression_state]    ; 3953 +Я
    ST A6                     ; 3955 ↑А
    ADD A5                    ; 3956 +А
    TABLE                     ; 3957 ТАБ
    SUB A6                    ; 3958 −А
    BW2 dispatch_by_a5_high   ; 3959 УП2

; catalog-dryer · first entry from $3959 with ACC $00
begin_decrement_pair_66:
    CALL retreat_stack_pointer ; 395B ПВ

; catalog-dryer · first entry from $3CD1 with ACC $00
dispatch_expression_selector:
    ADD [expression_selector] ; 395D +Я
    DISPATCH $39              ; 395F ПК
    .byte lo(prepare_current_token) ; 3961 dispatch offset
    .byte lo(dispatch_saved_operand_class) ; 3962 dispatch offset
    .byte lo(dispatch_to_page_29) ; 3963 dispatch offset
    .byte $75                 ; 3964 unclassified
    .byte lo(dispatch_evaluation_selector) ; 3965 dispatch offset
    .byte $99                 ; 3966 unclassified

; catalog-dryer · first entry from $395F with ACC $00
; Dispatch $395F index $00
prepare_current_token:
    CALL begin_load_b2_into_b1 ; 3967 ПВ
    ADD [current_byte]        ; 3969 +Я
    XORI $3A                  ; 396B ДС
    BNW1 dispatch_to_page_29  ; 396D УП0
    DISPATCH $35              ; 396F ПК ?
    .byte $EC                 ; 3971 unclassified

; catalog-dryer · first entry from $395F with ACC $00
dispatch_to_page_29:
    DISPATCH $29              ; 3972 ПК
    .byte lo(compare_numeric_mode_two) ; 3974 dispatch offset
    .byte $30, $37, $A6       ; 3975 unclassified

; catalog-dryer · first entry from $395F with ACC $00
; Dispatch $395F index $01
dispatch_saved_operand_class:
    ADD [evaluation_selector] ; 3978 +Я
    DISPATCH $38              ; 397A ПК
    .byte lo(begin_append_field_byte) ; 397C dispatch offset
    .byte lo(begin_append_field_byte) ; 397D dispatch offset
    .byte $39                 ; 397E unclassified
    .byte lo(check_workspace_before_push) ; 397F dispatch offset
    .byte lo(test_expression_mode_zero) ; 3980 dispatch offset
    .byte $75                 ; 3981 unclassified
    .byte $75                 ; 3982 unclassified
    .byte $75                 ; 3983 unclassified
    .byte $75                 ; 3984 unclassified
    .byte lo(dispatch_to_page_35) ; 3985 possible offset for $397A
    .byte lo(expressions_repeat_dispatch_page_29) ; 3986 possible offset for $397A
    .byte $79                 ; 3987 unclassified
    .byte lo(select_pair_push) ; 3988 dispatch offset
    .byte lo(set_expression_flag_b) ; 3989 dispatch offset

; catalog-dryer · first entry from $395F with ACC $00
dispatch_evaluation_selector:
    ADD [evaluation_selector] ; 398A +Я
    DISPATCH $37              ; 398C ПК
    .byte lo(test_six_before_dispatch) ; 398E dispatch offset
    .byte lo(copy_b2_and_check_workspace) ; 398F dispatch offset
    .byte $24                 ; 3990 unclassified
    .byte lo(dispatch_to_page_38) ; 3991 dispatch offset
    .byte $45                 ; 3992 unclassified
    .byte lo(route_expression_comparison) ; 3993 dispatch offset
    .byte lo(retreat_stack_and_dispatch) ; 3994 dispatch offset
    .byte lo(begin_read_pair_backwards_with_6b) ; 3995 dispatch offset
    .byte $54, $79, $38, $30, $35, $98 ; 3996 unclassified

dispatch_by_a5_high:
    ADD.H A5                  ; 399C +СА
    DISPATCH $39              ; 399D ПК
    .byte lo(decode_low_operator_digit) ; 399F dispatch offset
    .byte lo(decode_low_operand_digit) ; 39A0 dispatch offset
    .byte lo(compare_29_with_a5) ; 39A1 dispatch offset
    .byte lo(dispatch_by_a5_low) ; 39A2 dispatch offset

; catalog-dryer · first entry from $399D with ACC $00
; Dispatch $399D index $00
decode_low_operator_digit:
    ADD.L A5                  ; 39A3 +МА
    DISPATCH $3A              ; 39A4 ПК
    .byte $00                 ; 39A6 unclassified
    .byte lo(copy_stack_pointer_byte) ; 39A7 dispatch offset
    .byte lo(test_expression_selector_two) ; 39A8 dispatch offset
    .byte lo(add_2_via_ladder) ; 39A9 dispatch offset
    .byte $5B, $5B, $C9       ; 39AA unclassified
    .byte lo(dispatch_to_page_3c) ; 39AD dispatch offset
    .byte $5B                 ; 39AE unclassified
    .byte lo(reset_and_pop_pointer) ; 39AF dispatch offset
    .byte lo(divide_and_check_remaining) ; 39B0 dispatch offset
    .byte lo(reset_expression_control) ; 39B1 dispatch offset
    .byte lo(route_expression_test) ; 39B2 dispatch offset
    .byte $CF                 ; 39B3 unclassified
    .byte lo(check_mode_and_resume_translation) ; 39B4 dispatch offset
    .byte lo(begin_divide_path) ; 39B5 dispatch offset

; catalog-dryer · first entry from $399D with ACC $00
; Dispatch $399D index $01
decode_low_operand_digit:
    ADD.L A5                  ; 39B6 +МА
    DISPATCH $3C              ; 39B7 ПК
    .byte lo(bias_expression_and_dispatch) ; 39B9 dispatch offset
    .byte lo(check_workspace_before_decode) ; 39BA dispatch offset
    .byte lo(begin_retreat_pointer_three_by_two) ; 39BB possible offset for $39B7
    .byte lo(compare_bf_with_94) ; 39BC dispatch offset
    .byte $26, $65            ; 39BD unclassified
    .byte lo(begin_push_pointer_two) ; 39BF dispatch offset
    .byte $73                 ; 39C0 unclassified
    .byte lo(copy_pointer_with_4b) ; 39C1 dispatch offset
    .byte $96                 ; 39C2 unclassified
    .byte lo(fortran_repeat_dispatch_page_39) ; 39C3 possible offset for $39B7
    .byte lo(fetch_pair_66_into_control_flags) ; 39C4 possible offset for $39B7
    .byte lo(fortran_add_1)   ; 39C5 dispatch offset
    .byte lo(dispatch_to_page_3f) ; 39C6 dispatch offset
    .byte lo(adjust_expression_workspace) ; 39C7 dispatch offset
    .byte lo(test_expression_flags) ; 39C8 dispatch offset

; catalog-dryer · first entry from $399D with ACC $00
compare_29_with_a5:
    ADDI $29                  ; 39C9 +С
    SUB A5                    ; 39CB −А
    BW2 .add_l_a5             ; 39CC УП2
    CALL begin_read_previous_into_flags ; 39CE ПВ

.add_l_a5:
    ADD.L A5                  ; 39D0 +МА
    DISPATCH $3D              ; 39D1 ПК
    .byte $00                 ; 39D3 unclassified
    .byte lo(pop_pair_with_6c) ; 39D4 dispatch offset
    .byte lo(add_low_digit_with_33) ; 39D5 dispatch offset
    .byte $1B                 ; 39D6 unclassified
    .byte lo(begin_load_a5_into_be) ; 39D7 dispatch offset
    .byte lo(begin_load_a5_into_be) ; 39D8 dispatch offset
    .byte lo(begin_runtime_mode_high) ; 39D9 dispatch offset
    .byte lo(save_and_check_expression) ; 39DA dispatch offset
    .byte lo(dispatch_to_page_39) ; 39DB dispatch offset
    .byte lo(dispatch_to_page_37) ; 39DC dispatch offset
    .byte lo(translator_multiply_path) ; 39DD dispatch offset
    .byte lo(translator_arithmetic_common) ; 39DE dispatch offset
    .byte lo(translator_translator_add_10) ; 39DF dispatch offset
    .byte lo(compare_b2_with_80) ; 39E0 dispatch offset
    .byte $A5, $A9            ; 39E1 unclassified

; catalog-dryer · first entry from $399D with ACC $00
dispatch_by_a5_low:
    ADD.L A5                  ; 39E3 +МА
    DISPATCH $3D              ; 39E4 ПК
    .byte lo(save_sign_and_resume_translation) ; 39E6 dispatch offset
    .byte lo(read_field_and_adjust) ; 39E7 dispatch offset
    .byte lo(translator_dispatch_page_39) ; 39E8 possible offset for $39E4
    .byte lo(test_expression_mode_one) ; 39E9 dispatch offset
    .byte lo(translator_dispatch_page_39) ; 39EA possible offset for $39E4
    .byte $C9                 ; 39EB unclassified
    .byte $D1                 ; 39EC unclassified
    .byte $DB                 ; 39ED unclassified
    .byte $E5                 ; 39EE unclassified
    .byte $CB                 ; 39EF unclassified
    .byte $EC                 ; 39F0 unclassified
    .byte $ED                 ; 39F1 unclassified
    .byte lo(read_flags_and_add_forty) ; 39F2 dispatch offset
    .byte lo(dispatch_to_page_3b) ; 39F3 dispatch offset
    .byte lo(read_flags_and_add_sixteen) ; 39F4 dispatch offset

; catalog-dryer · from $371B to RET $39FA · ACC $00 → $00
expressions_add_2:
    ADDK 2                    ; 39F5 +К
    CALL expressions_add_74   ; 39F6 ПВ
    CALL load_b3_into_b1      ; 39F8 ПВ
    RET                       ; 39FA ВВ

; catalog-product · from $39CE to RET $39FF · ACC $00 → $00
begin_read_previous_into_flags:
    CALL read_previous_into_flags ; 39FB ПВ
    CALL read_previous_byte_into_b3 ; 39FD ПВ
    RET                       ; 39FF ВВ

.org $3A00
    .byte $01, $52, $25, $38, $23, $6A, $01, $75 ; 3A00 unclassified
    .byte $00, $69, $01, $52, $F5, $23, $6C, $01 ; 3A08 unclassified
    .byte $75, $01, $52, $25, $3A, $14, $BB, $B5 ; 3A10 unclassified
    .byte $20, $08, $2D, $2E, $B5, $20, $04, $2C ; 3A18 unclassified
    .byte $23, $12, $BD, $13, $1F, $25, $3B, $23 ; 3A20 unclassified
    .byte $3E, $13, $71, $30, $29, $2B, $1F, $91 ; 3A28 unclassified
    .byte $6C, $25, $33, $2F, $25 ; 3A30 unclassified

; catalog-boiler · first entry from $39A4 with ACC $00
copy_stack_pointer_byte:
    CALL fetch_stack_pointer  ; 3A35 ПВ
    ST [expression_flag_a]    ; 3A37 ↑Я
    CALL load_control_flags_into_a6 ; 3A39 ПВ
    ST [expression_flag_b]    ; 3A3B ↑Я
    ADD [selector_count]      ; 3A3D +Я
    ST A6                     ; 3A3F ↑А
    ADDI $0B                  ; 3A40 +С
    SUB A6                    ; 3A42 −А
    BW2 add_a6                ; 3A43 УП2
    BANK                      ; 3A45 УСП
    CALL dispatch_by_biased_a6 ; 3A46 ПВ

; observed · Dispatch to page $39
dispatch_expression_state:
    DISPATCH $39              ; 3A48 ПК
    .byte lo(fetch_pair_66_into_a5) ; 3A4A dispatch offset

add_a6:
    ADD A6                    ; 3A4B +А

invoke_check_digit_bound:
    BANK                      ; 3A4C УСП
    CALL check_digit_bound    ; 3A4D ПВ
    JMP dispatch_expression_state ; 3A4F БП

; catalog-dryer · first entry from $39A4 with ACC $00
; Dispatch $39A4 index $02
test_expression_selector_two:
    ADD [expression_state]    ; 3A51 +Я
    XORI $02                  ; 3A53 ДС
    BW1 dispatch_expression_state ; 3A55 УП1
    CALL expressions_test_control_bit_five ; 3A57 ПВ
    JMP dispatch_expression_state ; 3A59 БП
    .byte $23, $25, $00, $A2, $00, $64, $0A, $92 ; 3A5B unclassified
    .byte $00, $B7, $6C, $25, $33, $23, $3C, $2F ; 3A63 unclassified
    .byte $29                 ; 3A6B unclassified

; catalog-dryer · first entry from $39A4 with ACC $00
dispatch_to_page_3c:
    DISPATCH $3C              ; 3A6C ПК
    .byte lo(begin_retreat_pointer_three_by_two) ; 3A6E dispatch offset

; catalog-dryer · first entry from $39A4 with ACC $00
; Dispatch $39A4 index $09
reset_and_pop_pointer:
    ST [control_flags]        ; 3A6F ↑Я
    CALL pop_pointer_seven    ; 3A71 ПВ
    CALL bias_precision_index ; 3A73 ПВ
    CALL expressions_expressions_add_10 ; 3A75 ПВ
    CALL copy_to_decimal_workspace ; 3A77 ПВ
    BANK                      ; 3A79 УСП
    CALL save_b0_and_reset_page ; 3A7A ПВ
    CALL copy_pointer_with_78 ; 3A7C ПВ
    CALL expressions_add_10   ; 3A7E ПВ
    CALL invert_sign_mask     ; 3A80 ПВ
    BW1 .restore_execution_b2 ; 3A82 УП1
    BANK                      ; 3A84 УСП
    CALL compare_b2_with_40   ; 3A85 ПВ
    BW1 .restore_execution_b2 ; 3A87 УП1
    CALL expressions_add_45   ; 3A89 ПВ ?
    CALL copy_to_decimal_workspace ; 3A8B ПВ ?
    JMP dispatch_expression_state ; 3A8D БП ?

.restore_execution_b2:
    CALL restore_execution_b2 ; 3A8F ПВ
    JMP dispatch_expression_state ; 3A91 БП

; catalog-dryer · first entry from $39A4 with ACC $00
; Dispatch $39A4 index $0A
divide_and_check_remaining:
    CALL divide_path          ; 3A93 ПВ
    ADD [expression_bit_four] ; 3A95 +Я
    SUBK 1                    ; 3A97 −К
    BW2 .addi_0e              ; 3A98 УП2
    ADD B3                    ; 3A9A +В
    XORI $80                  ; 3A9B ДС
    BW2 .add_expression_mode  ; 3A9D УП2
    ADD [control_flags]       ; 3A9F +Я
    ANDI $10                  ; 3AA1 ∧

.store_bit_four:
    ST [expression_bit_four]  ; 3AA3 ↑Я
    BANK                      ; 3AA5 УСП
    CALL select_page_and_mask_exponent ; 3AA6 ПВ
    JMP dispatch_expression_state ; 3AA8 БП

.addi_0e:
    ADDI $0E                  ; 3AAA +С
    JMP invoke_check_digit_bound ; 3AAC БП

.add_expression_mode:
    ADD [expression_mode]     ; 3AAE +Я ?
    SUBK 1                    ; 3AB0 −К ?
    BW2 .call                 ; 3AB1 УП2 ?

.addi_10:
    ADDI $10                  ; 3AB3 +С ?
    JMP .store_bit_four       ; 3AB5 БП ?

.call:
    CALL test_control_bit_four ; 3AB7 ПВ ?
    BNW1 .addi_10             ; 3AB9 УП0 ?
    BANK                      ; 3ABB УСП ?
    CALL select_page_and_clear_digits ; 3ABC ПВ ?
    JMP dispatch_expression_state ; 3ABE БП ?

; catalog-dryer · first entry from $39A4 with ACC $00
; Dispatch $39A4 index $0B
reset_expression_control:
    ST [control_flags]        ; 3AC0 ↑Я
    CALL test_control_bit_four_and_test_w1 ; 3AC2 ПВ

; observed · Check the mode before resuming translation
check_mode_and_resume_translation:
    CALL emit_percent_in_mode_two ; 3AC4 ПВ
    JMP dispatch_expression_state ; 3AC6 БП

; catalog-dryer · first entry from $39A4 with ACC $00
add_2_via_ladder:
    ADDK 1                    ; 3AC8 +К
    ADDK 1                    ; 3AC9 +К

; catalog-boiler · first entry from $39A4 with ACC $00
; Dispatch $39A4 index $0C
route_expression_test:
    DISPATCH $3B              ; 3ACA ПК
    .byte lo(test_expression_flag_a) ; 3ACC dispatch offset
    .byte $3F                 ; 3ACD unclassified
    .byte lo(begin_pop_pointer_four) ; 3ACE dispatch offset
    .byte $82, $20, $80, $C2, $2F, $48 ; 3ACF unclassified

; catalog-boiler · first entry from $39A4 with ACC $00
begin_divide_path:
    CALL divide_path          ; 3AD5 ПВ
    ADDI $0F                  ; 3AD7 +С
    BANK                      ; 3AD9 УСП
    CALL check_digit_bound    ; 3ADA ПВ
    ADD [expression_mode]     ; 3ADC +Я
    XORI $00                  ; 3ADE ДС
    BW1 .addi_10              ; 3AE0 УП1
    CALL test_control_bit_four ; 3AE2 ПВ
    BNW1 .addi_10             ; 3AE4 УП0
    ADD [expression_bit_four] ; 3AE6 +Я
    SUBK 1                    ; 3AE8 −К
    BW2 .addi_10              ; 3AE9 УП2
    BANK                      ; 3AEB УСП
    CALL set_division_selector ; 3AEC ПВ
    JMP dispatch_expression_state ; 3AEE БП

.addi_10:
    ADDI $10                  ; 3AF0 +С
    ST [expression_bit_four]  ; 3AF2 ↑Я
    JMP dispatch_expression_state ; 3AF4 БП
    .byte $38                 ; 3AF6 unclassified

; Recorded calls · read before write B2
begin_load_b2_into_b1:
    CALL load_b2_into_b1      ; 3AF7 ПВ
    ADD [expression_bit_four] ; 3AF9 +Я
    CALL append_byte          ; 3AFB ПВ
    CALL push_current_byte    ; 3AFD ПВ
    RET                       ; 3AFF ВВ

.org $3B00

; catalog-dryer · first entry from $3ACA with ACC $00
begin_pop_pointer_four:
    CALL pop_pointer_four     ; 3B00 ПВ
    CALL test_control_bit_six ; 3B02 ПВ
    BW1 addi_cd               ; 3B04 УП1
    ADDI $74                  ; 3B06 +С ?
    CALL load_pair_and_rewind ; 3B08 ПВ ?

expressions_dispatch_page_39:
    DISPATCH $39              ; 3B0A ПК
    .byte lo(fetch_pair_66_into_a5) ; 3B0C dispatch offset

addi_cd:
    ADDI $CD                  ; 3B0D +С
    CALL copy_pointer         ; 3B0F ПВ
    CALL test_control_bit_seven ; 3B11 ПВ
    BW1 .call                 ; 3B13 УП1
    CALL begin_load_bf_from_pointer_four ; 3B15 ПВ ?
    CALL store_b9_and_clear_ba ; 3B17 ПВ ?
    CALL begin_advance_pointer_four_by_two ; 3B19 ПВ ?
    ADDI $7F                  ; 3B1B +С ?
    CALL increment_pointer    ; 3B1D ПВ ?
    ADDI $DC                  ; 3B1F +С ?
    CALL compare_pointer_order ; 3B21 ПВ ?
    BNW1 .subk_1              ; 3B23 УП0 ?

.addi_dc:
    ADDI $DC                  ; 3B25 +С
    CALL copy_pointer         ; 3B27 ПВ
    JMP expressions_dispatch_page_39 ; 3B29 БП

.call:
    CALL store_pair_indirect_with_34 ; 3B2B ПВ

.repeat:
    CALL decrement_pointer_with_7f ; 3B2D ПВ
    ADDI $7E                  ; 3B2F +С
    CALL test_pair_zero       ; 3B31 ПВ
    BW1 .addi_dc              ; 3B33 УП1
    CALL select_by_control_bit_five ; 3B35 ПВ
    JMP .repeat               ; 3B37 БП

.subk_1:
    SUBK 1                    ; 3B39 −К ?
    CALL expressions_subtract_4 ; 3B3A ПВ ?

dispatch_to_page_28:
    DISPATCH $28              ; 3B3C ПК ?
    .byte $D9, $01, $95, $F3, $02, $CC, $2D, $58 ; 3B3E unclassified
    .byte $0E, $6C, $2D, $58, $03, $12, $24, $7E ; 3B46 unclassified
    .byte $68, $2E, $58, $24, $7F, $F6, $B3, $76 ; 3B4E unclassified
    .byte $2E, $62, $23, $43, $01, $48, $23, $03 ; 3B56 unclassified
    .byte $00, $38, $2F, $0A, $23, $6A, $01, $75 ; 3B5E unclassified
    .byte $23, $25, $00, $38, $16, $FB, $8F, $23 ; 3B66 unclassified
    .byte $E0, $2E, $6A, $B6, $58, $76, $2E, $7A ; 3B6E unclassified
    .byte $00, $00, $2F, $6A, $02, $D2, $12, $00 ; 3B76 unclassified
    .byte $2F, $0A            ; 3B7E unclassified

; catalog-boiler · first entry from $3ACA with ACC $00
test_expression_flag_a:
    ADD [expression_flag_a]   ; 3B80 +Я
    XORI $00                  ; 3B82 ДС
    BW1 .call                 ; 3B84 УП1
    ADDI $65                  ; 3B86 +С ?
    CALL copy_pointer         ; 3B88 ПВ ?
    CALL begin_load_control_flags_into_a6 ; 3B8A ПВ ?

.call:
    CALL execution_pop_pointer_four ; 3B8C ПВ
    ADDI $02                  ; 3B8E +С
    CALL subtract_low_digit   ; 3B90 ПВ
    ADDI $6E                  ; 3B92 +С
    CALL test_pair_zero       ; 3B94 ПВ
    BW1 dispatch_to_page_28   ; 3B96 УП1
    CALL test_control_bit_seven ; 3B98 ПВ
    BW1 .check_argument       ; 3B9A УП1
    ADD [expression_flag_a]   ; 3B9C +Я ?
    SUBK 1                    ; 3B9E −К ?
    BW2 .addi_71              ; 3B9F УП2 ?
    CALL check_mode_and_copy_pointer ; 3BA1 ПВ ?
    ADDI $35                  ; 3BA3 +С ?
    CALL copy_pointer         ; 3BA5 ПВ ?
    ADD [tagged_code]         ; 3BA7 +Я ?
    CALL append_byte          ; 3BA9 ПВ ?
    ADD [expression_bit_four] ; 3BAB +Я ?
    CALL append_byte          ; 3BAD ПВ ?
    ADDI $76                  ; 3BAF +С ?
    CALL append_pair          ; 3BB1 ПВ ?

.addi_71:
    ADDI $71                  ; 3BB3 +С ?
    CALL push_pair            ; 3BB5 ПВ ?

.addi_43:
    ADDI $43                  ; 3BB7 +С ?
    CALL add_low_digit        ; 3BB9 ПВ ?
    ADDI $19                  ; 3BBB +С ?
    CALL push_byte            ; 3BBD ПВ ?
    JMP expressions_dispatch_page_39 ; 3BBF БП ?

.check_argument:
    ADD [expression_flag_a]   ; 3BC1 +Я
    XORI $00                  ; 3BC3 ДС
    BW1 .add_b7               ; 3BC5 УП1
    ADD [execution_mode]      ; 3BC7 +Я ?
    XORI $04                  ; 3BC9 ДС ?
    BW1 .begin_decrement_pair_66 ; 3BCB УП1 ?
    CALL expressions_test_control_bit_five ; 3BCD ПВ ?

.add_b7:
    ADD B7                    ; 3BCF +В
    XORI $01                  ; 3BD0 ДС
    BW1 resume_emit_percent_in_mode_two ; 3BD2 УП1
    CALL check_mode_and_copy_pointer ; 3BD4 ПВ ?
    ADDI $77                  ; 3BD6 +С ?
    CALL push_pair            ; 3BD8 ПВ ?
    JMP .addi_43              ; 3BDA БП ?

.begin_decrement_pair_66:
    CALL retreat_stack_pointer ; 3BDC ПВ ?
    ADDK 1                    ; 3BDE +К ?
    ST [evaluation_flag]      ; 3BDF ↑Я ?
    ST [expression_flag_a]    ; 3BE1 ↑Я ?
    DISPATCH $35              ; 3BE3 ПК ?
    .byte $3A                 ; 3BE5 unclassified

resume_emit_percent_in_mode_two:
    CALL emit_percent_in_mode_two ; 3BE6 ПВ
    ADDI $02                  ; 3BE8 +С
    CALL add_low_digit        ; 3BEA ПВ
    JMP expressions_dispatch_page_39 ; 3BEC БП

; catalog-dryer · first entry from $3DF7 with ACC $00
test_expression_state_two:
    ADD [expression_state]    ; 3BEE +Я
    XORI $02                  ; 3BF0 ДС
    BW1 .dispatch_to_page_39  ; 3BF2 УП1
    CALL expressions_read_previous_into_flags ; 3BF4 ПВ
    CALL test_control_bit_five_and_test_w1 ; 3BF6 ПВ
    CALL load_control_flags_into_a6 ; 3BF8 ПВ
    DISPATCH $3A              ; 3BFA ПК
    .byte lo(check_mode_and_resume_translation) ; 3BFC dispatch offset

.dispatch_to_page_39:
    DISPATCH $39              ; 3BFD ПК ?
    .byte $5B                 ; 3BFF unclassified
