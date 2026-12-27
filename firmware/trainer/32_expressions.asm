; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Expression evaluation and packed result storage
; ===============================================

; Focus · Expression scan · Build pair six and move it into the active pair four.
.org $3200

; The alternate entry at $3202 keeps B9 and BA. With zero bytes at
; RAM $0000 and $0001, a pointer to zero repeatedly rebuilds itself.
; See tools.computed_goto for the bounded FORTRAN comparison.
; BF with the next byte at pointer four identifies a record. A byte
; below $20 links to another address. For a tagged name, bit seven of
; the control byte links a formal to its actual. Save only the FIRST
; formal's class and count. A second link must not overwrite them.
; In call-abs follow $00C2 (84 91 00 EB) to $00EB (81 1C).
; Contract · ACC initializes B9 and BA clears. Follow addresses into pointer six. Return the final tag in BF, its control in $44, four at the payload and seven holding its first pair. W1 set and ACC zero on the $3222 return. A formal link sets BA and saves $51 and $4E. A cycle can prevent return.
follow_execution_reference:
    ST followed_link          ; 3200 ↑В
    ST linked_formal          ; 3201 ↑В

.build_scan_pointer:
    ADD BF                    ; 3202 +В
    ST [pointer_6_high]       ; 3203 ↑Я
    CALL read_pointer_four    ; 3205 ПВ
    ST [pointer_6_low]        ; 3207 ↑Я
    ADDI (6 << 4) | 4         ; 3209 +С
    CALL copy_pointer         ; 320B ПВ

.scan_control_byte:
    CALL consume_record_byte  ; 320D ПВ
    ADDI $1F                  ; 320F +С
    SUB BF                    ; 3211 −В
    BW2 .follow_address       ; 3212 УП2
    CALL read_pointer_four    ; 3214 ПВ
    ST [control_flags]        ; 3216 ↑Я
    CALL advance_pointer_four ; 3218 ПВ
    ADDI $74                  ; 321A +С
    CALL rewind_indirect_pointer ; 321C ПВ
    CALL test_control_bit_seven ; 321E ПВ
    BNW1 .copy_scan_pair      ; 3220 УП0
    RET                       ; 3222 ВВ

.copy_scan_pair:
    ADDI (7 << 4) | 4         ; 3223 +С
    CALL copy_pointer         ; 3225 ПВ
    ADD linked_formal         ; 3227 +В
    SUBK 1                    ; 3228 −К
    BW2 .scan_control_byte    ; 3229 УП2
    ADD BF                    ; 322B +В
    ANDI low_nibble_mask      ; 322C ∧
    ST [execution_mode]       ; 322E ↑Я
    ADD [control_flags]       ; 3230 +Я
    ANDI low_nibble_mask      ; 3232 ∧
    ST [argument_count]       ; 3234 ↑Я
    ADDI $01                  ; 3236 +С
    ST linked_formal          ; 3238 ↑В
    JMP .scan_control_byte    ; 3239 БП

.follow_address:
    ADDK 1                    ; 323B +К
    ST followed_link          ; 323C ↑В
    JMP .build_scan_pointer   ; 323D БП

; Contract · Save ACC in $3B. Copy the reference cursor to pointer four, advance two and follow name links through $3200. Keep the low digit of the final tag in B7 and $47. Compare the pointer order before returning to $3502. A zero link can prevent return. No upper bound of eight is applied to the digit.
store_expression_flag_b:
    ST [expression_flag_b]    ; 323F ↑Я
    CALL save_program_position ; 3241 ПВ
    CALL follow_execution_reference ; 3243 ПВ
    ADD BF                    ; 3245 +В
    ANDI low_nibble_mask      ; 3246 ∧
    ST B7                     ; 3248 ↑В
    ADD B7                    ; 3249 +В
    ST [current_byte]         ; 324A ↑Я
    ADDI $62                  ; 324C +С
    CALL compare_pointer_order ; 324E ПВ
    BW1 .check_mode           ; 3250 УП1
    SUB B9                    ; 3252 −В
    BW2 .done                 ; 3253 УП2

.check_mode:
    CALL test_numeric_mode_two ; 3255 ПВ

.done:
    RET                       ; 3257 ВВ

; Contract · Read the preceding field before retreating the operand cursor.
unwind_program_byte:
    CALL restore_program_byte ; 3258 ПВ
    CALL retreat_pointer_three_by_two ; 325A ПВ
    CALL restore_flags_and_pointer ; 325C ПВ
    ADDI $35                  ; 325E +С
    CALL advance_pointer_by_digit ; 3260 ПВ

; Contract · Use pointer seven to load the second digit group at $0F downwards and the header in B3. The starting offset is fifteen. Precision still comes from $5B. Return with the source page selected.
load_second_operand:
    ADDI pointer_7_high       ; 3262 +С
    CALL load_second_digit_group ; 3264 ПВ
    RET                       ; 3266 ВВ
    .byte $38, $38            ; 3267 unclassified

; Contract · Enter with the step in B2 and group zero and $42
;   marking the first candidate. Unwind pointer three and load
;   the counter through seven. Save the step sign at $30. On a
;   repeated pass add the step and store the result, even beyond
;   the limit. Mode two also prints the update between < and >.
;   Both exits return with ACC zero and $42 replaced by the sign.
;   The arithmetic can change both groups, B2…B4 and A0…A3.
prepare_loop_candidate:
    CALL unwind_program_byte  ; 3269 ПВ
    ADD B2                    ; 326B +В
    ANDI sign_bit             ; 326C ∧
    ST [saved_sign]           ; 326E ↑Я
    ADD [first_candidate]     ; 3270 +Я
    SUBK 1                    ; 3272 −К
    BW2 .use_saved_sign       ; 3273 initial pass skips update
    CALL arithmetic_common    ; 3275 ПВ
    CALL store_typed_value    ; 3277 ПВ · step update, including the terminal DO candidate
    ADD [numeric_mode]        ; 3279 +Я
    SUBK 2                    ; 327B −К
    BNW1 .use_saved_sign      ; 327C УП0
    ADDI $3C                  ; 327E +С
    CALL emit_doubled_marker  ; 3280 ПВ
    ST [expression_flag_b]    ; 3282 ↑Я
    CALL emit_percent_in_mode_two ; 3284 ПВ
    ADDI $3E                  ; 3286 +С
    CALL emit_doubled_marker  ; 3288 ПВ

; Entry · Use the saved sign even when adding changed B2.
.use_saved_sign:
    ADD [saved_sign]          ; 328A +Я
    ST [step_sign]            ; 328C ↑Я
    RET                       ; 328E ВВ

; Contract · $3DB5 (FOR) or $3C37 (DO) supplies the limit in
;   group zero, the subtrahend in group eight and step sign in
;   $42. Compute limit minus operand in П10. Accept equality or
;   a difference with the same sign as the step. The subtraction
;   uses both groups, A0…A3 and B2…B4. A scale overflow prints
;   0114 then continues here. Return ACC zero, decision in $42.
;   In bound-one-f the first operand subtracted is the step.
test_loop_limit:
    CALL subtract_second_group ; 328F ПВ
    CALL check_zero_exponent_code ; 3291 ПВ
    BW1 .accept_endpoint      ; 3293 W1 from $0996 or $099C
    ADD B2                    ; 3295 +В
    ADD [step_sign]           ; 3296 +Я
    ADDI sign_bit             ; 3298 carry iff signs differ
    BW2 .store_decision       ; 329A carry skips increment

; Entry · Zero difference or matching signs. Both branches clear ACC.
.accept_endpoint:
    ADDK 1                    ; 329C +К

; Entry · ACC is one to continue, zero to stop. W2 retains
;   the last addition's carry. Both callers read the byte again.
.store_decision:
    ST [continue_loop]        ; 329D ↑Я
    RET                       ; 329F ВВ

; Contract · Advance the byte stack before rewinding the operand.
begin_advance_stack_pointer:
    CALL advance_stack_pointer ; 32A0 ПВ
    CALL retreat_pointer_three_by_five ; 32A2 ПВ
    CALL pop_pointer_four     ; 32A4 ПВ

; Contract · Pop two bytes into the pair at $72.
pop_pair_with_72:
    ADDI $72                  ; 32A6 +С
    CALL pop_pair             ; 32A8 ПВ
    RET                       ; 32AA ВВ

; Contract · A zero expression mode skips the pair on this path.
read_expression_mode:
    ADD [expression_mode]     ; 32AB +Я
    XORI $00                  ; 32AD ДС
    BW1 .skip_pair            ; 32AF УП1
    SUB BA                    ; 32B1 −В
    BW2 .skip_pair            ; 32B2 УП2
; FORTRAN with nonzero BA reloads the argument tag through pointer
; six. Advance past the control byte, then join the two-byte skip.
    ADDI $64                  ; 32B4 +С · array-parameter
    CALL fetch_tag_and_advance ; 32B6 ПВ · array-parameter
    CALL advance_pointer_four ; 32B8 ПВ · array-parameter

.skip_pair:
    CALL scan_after_array_link ; 32BA ПВ
    RET                       ; 32BC ВВ

; $FF in the Boolean byte or leading packed pair marks an unset
; variable. Store zero for the Boolean before reporting $45 − 3.
; Contract · Read through seven. Control bit five selects one Boolean
;   byte in $42, otherwise load the numeric group. Only $FF in that byte
;   or the leading packed pair gives 0102. Clear the result before the
;   return through $32DE. In init-bool-triple even $F9 survives as true.
load_typed_value:
    CALL test_control_bit_five ; 32BD ПВ
    BW1 .short_pair      ; 32BF УП1
    ADDI pointer_7_high       ; 32C1 +С
    CALL read_pointed_byte    ; 32C3 ПВ
    ST [boolean_value]        ; 32C5 ↑Я
    ADD [boolean_value]       ; 32C7 +Я
    XORI $FF                  ; 32C9 ДС
    BNW1 .unpack              ; 32CB УП0
    ST [boolean_value]        ; 32CD ↑Я
    JMP .adjust_code          ; 32CF БП

.short_pair:
    ADDI pointer_7_high       ; 32D1 +С
    CALL load_first_digit_group ; 32D3 ПВ
    ADD [leading_digits]      ; 32D5 +Я
    XORI $FF                  ; 32D7 ДС
    BNW1 .unpack              ; 32D9 УП0

.adjust_code:
    SUBK 3                    ; 32DB −К
    CALL report_value_error   ; 32DC ПВ

.unpack:
    CALL unpack_expression_flags ; 32DE ПВ
    RET                       ; 32E0 ВВ

; Contract · Apply pointer copy selector $78 before reading the long operand.
copy_pointer_with_78:
    ADDI (7 << 4) | 8         ; 32E1 +С
    CALL copy_pointer         ; 32E3 ПВ

; Contract · Read the long operand before choosing the precision-dependent step.
bias_precision_index:
    CALL load_second_operand  ; 32E5 ПВ

; Contract · With ACC zero advance pointer seven by four at six digits,
;   seven at twelve. The high selector digit names pointer seven. The low
;   digit gives the stride. $3FC0 also uses this step for a Boolean list
;   even though $330C reserved one byte per element.
advance_numeric_record:
    ADD [precision_digits]    ; 32E7 +Я
    XORI $06                  ; 32E9 ДС
    BW1 .bias_pointer_step ; 32EB УП1
    ADDK 3                    ; 32ED +К

.bias_pointer_step:
    ADDK 4                    ; 32EE +К
    ADDI $70                  ; 32EF +С
    CALL advance_pointer_by_digit ; 32F1 ПВ
    RET                       ; 32F3 ВВ

; Contract · Enter with ACC zero and both numeric groups ready.
;   Fall through three additions of $10 to multiply across banks.
;   Return via $32FF after the same type merge as $32F8. In
;   addition to ordinary products the array stride uses $2CBA.
multiply_path:
    ADDI $10                  ; 32F4 +С

; Contract · From $328F, $34C0 or $3A7E with ACC zero, subtract
;   the second group from the first. Two additions select $20,
;   so $0386 flips B3 and $0049 supplies the error in bound-overflow.
;   Share the type merge and RET at $32FF with an ordinary sum.
subtract_second_group:
    ADDI $10                  ; 32F6 +С

; observed · Shared by plus, minus and multiplication in both languages
; Contract · Adding $10 here completes the selector for П10 $0847. The entries at $32F4, $32F6 and $32F8 send $30, $20 and $10. On return merge the operand type bits at $33DA, checking the exponent only for an INTEGER pair.
arithmetic_common:
    ADDI $10                  ; 32F8 +С
    BANK                      ; 32FA УСП
    CALL select_decimal_operation ; 32FB ПВ
    CALL merge_numeric_types  ; 32FD ПВ
    RET                       ; 32FF ВВ

; Focus · Expression flags · Follow bit five through the selector.
.org $3300

; Contract · Enter with ACC zero. Subtract one and put $FF in A4 and the leading pair at $07. Continue at $3305 to reserve the unassigned value through pointer three. Other digit pairs and the header are not cleared here.
append_unassigned_value:
    SUBK 1                    ; 3300 −К
    ST A4                     ; 3301 ↑А
    ADD A4                    ; 3302 +А
; Only the leading pair is marked. In the guarded SIN examples
; it remains here until exchange_digit_groups reads $07.
    ST [leading_digits]       ; 3303 ↑Я

; observed · Branch on bit five of the control flags
; Contract · For a Boolean control append only A4. Otherwise append the first digit group and B2 through three. A later numeric read tests the first byte for $FF at $32D9 before accepting the value.
append_typed_value:
    CALL test_control_bit_five ; 3305 ПВ
    BNW1 .append_selector     ; 3307 УП0
    CALL copy_first_digit_group ; 3309 ПВ
    RET                       ; 330B ВВ

.append_selector:
    ADD A4                    ; 330C +А
    CALL append_byte          ; 330D ПВ
    RET                       ; 330F ВВ

; observed · Fetch BF and compare it with $20 in the lower bank
check_operand_space:
    CALL begin_load_bf_from_pointer_two ; 3310 ПВ
    BANK                      ; 3312 УСП
    CALL check_space_or_exclamation ; 3313 ПВ
    BW1 check_operand_space   ; 3315 УП1
    RET                       ; 3317 ВВ

; For a translated $83 array, this binds tag+2 to the first element.
; Contract · Write pointer three, high byte first, through four as the address of a new value. The next call appends the $FF marker and the remaining field through three. This replaces the original scope link in a scalar declaration.
bind_unassigned_slot:
    ADDI (3 << 4) | 4         ; 3318 +С
    CALL store_pair_indirect  ; 331A ПВ
    CALL append_unassigned_value ; 331C ПВ · rt-unset resets Y on each entry.
    RET                       ; 331E ВВ

; Contract · Compare numeric_mode with two before deciding whether to emit BF or enable evaluation.
check_numeric_output_mode:
    ADD [numeric_mode]        ; 331F +Я
    SUBK 2                    ; 3321 −К
    BNW1 finish_enable_evaluation ; 3322 УП0
    ADD BF                    ; 3324 +В
    CALL emit_encoded_byte    ; 3325 ПВ

; Contract · With ACC zero store one in evaluation_flag and return with ACC zero. The caller at $3336 continues at $3338 for the space following the ampersand.
enable_evaluation:
    ADDK 1                    ; 3327 +К
    ST [evaluation_flag]      ; 3328 ↑Я

finish_enable_evaluation:
    RET                       ; 332A ВВ

; observed · Check $58 before passing $26 to the output helper
emit_ampersand_in_mode_two:
    ADD [numeric_mode]        ; 332B +Я
    SUBK 2                    ; 332D −К
    BNW1 finish_emit_expression_space ; 332E УП0
    CALL emit_expression_space ; 3330 ПВ
    ADDI $26                  ; 3332 +С
    CALL emit_encoded_byte    ; 3334 ПВ
    CALL enable_evaluation    ; 3336 ПВ

; Contract · Send an ASCII space through the banked token and character output path.
emit_expression_space:
    ADDI $20                  ; 3338 +С
    CALL emit_encoded_byte    ; 333A ПВ

finish_emit_expression_space:
    RET                       ; 333C ВВ

; Contract · The low nibble of control_flags initializes selector_count.
extract_selector_count:
    ADD [control_flags]       ; 333D +Я
    ANDI low_nibble_mask      ; 333F ∧
    ST [selector_count]       ; 3341 ↑Я

.count_selectors:
    ADD [selector_count]      ; 3343 +Я
    SUBK.ST 1                 ; 3345 −К↑
    ADD [selector_count]      ; 3346 +Я
    SUBK 1                    ; 3348 −К
    BNW1 .done                ; 3349 УП0
    CALL read_second_group_prefix ; 334B ПВ
    CALL multiply_path        ; 334D ПВ
    CALL read_second_group_prefix ; 334F ПВ
    ADD A5                    ; 3351 +А
    XORI $1D                  ; 3352 ДС
    BNW1 .count_selectors     ; 3354 УП0
    CALL arithmetic_common    ; 3356 ПВ
    JMP .count_selectors      ; 3358 БП

.done:
    RET                       ; 335A ВВ

; observed · Check $58 and $3B before passing $25 to the output helper
emit_percent_in_mode_two:
    ADD [numeric_mode]        ; 335B +Я
    SUBK 2                    ; 335D −К
    BNW1 .done                ; 335E УП0
    ADD [expression_flag_b]   ; 3360 +Я
    SUBK 1                    ; 3362 −К
    BW2 .done                 ; 3363 УП2
    CALL emit_expression_space ; 3365 ПВ
    ADDI $25                  ; 3367 +С
    CALL emit_encoded_byte    ; 3369 ПВ
    BANK                      ; 336B УСП
    CALL write_typed_field    ; 336C ПВ
    CALL emit_expression_space ; 336E ПВ

.done:
    RET                       ; 3370 ВВ

; Contract · Save ACC in BE. If numeric_mode is zero return without output. Otherwise emit a space, two copies of BE and a trailing space through the character path. Return at $3384.
emit_doubled_marker:
    ST BE                     ; 3371 ↑В
    ADD [numeric_mode]        ; 3372 +Я
    XORI $00                  ; 3374 ДС
    BW1 .done                 ; 3376 УП1
    CALL emit_expression_space ; 3378 ПВ
    ADD BE                    ; 337A +В
    CALL emit_encoded_byte    ; 337B ПВ
    ADD BE                    ; 337D +В
    CALL emit_encoded_byte    ; 337E ПВ
    ADDI $20                  ; 3380 +С
    CALL emit_encoded_byte    ; 3382 ПВ

.done:
    RET                       ; 3384 ВВ

; Contract · ACC zero. Save the operation from A5 in BE. Unless the low digit of numeric_mode is at least two, print the name through $2100 and a subscript for an indexed scalar. The delimiter is emitted in either mode. A5 = $25 selects the ALGOL assignment token $DD, otherwise emit $3D. A0, A1, A7 and B0 are scratch. The next field scan replaces BE with the interpreter state.
print_field_prompt:
    ADD A5                    ; 3385 +А
    ST BE                     ; 3386 ↑В
    ADD [numeric_mode]        ; 3387 +Я
    SUBK 2                    ; 3389 −К
    BW1 .check_percent        ; 338A УП1
    ADDI $20                  ; 338C +С
    CALL emit_encoded_byte    ; 338E ПВ
    CALL print_reference_name ; 3390 ПВ
    ADD [control_flags]       ; 3392 +Я
    ANDI low_nibble_mask      ; 3394 ∧
    BW1 .check_percent        ; 3396 УП1
    ADDI items_left_high      ; 3398 +С
    CALL test_pair_zero       ; 339A ПВ
    BNW1 .check_percent       ; 339C УП0
    ST B0                     ; 339E ↑В
    BANK                      ; 339F УСП
    CALL save_b0_and_reset_page ; 33A0 ПВ
; ALGOL prints the subscript inside square brackets. FORTRAN
; uses parentheses. Both call the same numeric formatter with ACC zero.
    ADD [language_mode]       ; 33A2 +Я
    SUBK 1                    ; 33A4 −К
    BW2 .emit_open_paren      ; 33A5 УП2
    ADDI $5B                  ; 33A7 +С
    CALL emit_encoded_byte    ; 33A9 ПВ
    BANK                      ; 33AB УСП
    CALL format_numeric_field ; 33AC ПВ
    ADDI $5D                  ; 33AE +С
    JMP .emit_character_across_banks ; 33B0 БП

.emit_open_paren:
    ADDI $28                  ; 33B2 +С
    CALL emit_encoded_byte    ; 33B4 ПВ
    BANK                      ; 33B6 УСП
    CALL format_numeric_field ; 33B7 ПВ
    ADDI $29                  ; 33B9 +С

.emit_character_across_banks:
    CALL emit_encoded_byte    ; 33BB ПВ

.check_percent:
    ADD BE                    ; 33BD +В
    XORI $25                  ; 33BE ДС
    BNW1 .emit_equals         ; 33C0 УП0
    ADDI $A0                  ; 33C2 +С

.emit_equals:
    ADDI $3D                  ; 33C4 +С
    CALL emit_encoded_byte    ; 33C6 ПВ
    RET                       ; 33C8 ВВ

; Contract · Test the low 12 bits of the remaining slot count at $7E:$7F. When nonzero, call store_typed_value and return at $33D9. At zero, increment the pair to one, enter $33D3 with ACC zero and signal $45 − 4 = $41 (0101). Return after clearing the digit group.
check_initializer_space:
    ADDI $7E                  ; 33C9 +С
    CALL test_pair_zero       ; 33CB ПВ
    BNW1 store_next_initializer ; 33CD УП0
    ADDI $7F                  ; 33CF +С · array-extra
    CALL increment_pointer    ; 33D1 ПВ · array-extra

; Contract · Subtract four from ACC and pass the offset to $34C6. In short-argument the preceding subtraction at $3B39 gives −1. Adding −5 to $45 selects 0100. Clear the digit group and return at $33D6.
report_adjusted_result:
    SUBK 4                    ; 33D3 −К · short-argument
    CALL report_value_error   ; 33D4 ПВ · short-argument
    RET                       ; 33D6 ВВ · short-argument

store_next_initializer:
    CALL store_typed_value    ; 33D7 ПВ
    RET                       ; 33D9 ВВ

; Contract · ACC zero. Keep the right operand’s nonzero $3D. Otherwise recover bit four of the left operand from $44. If both are clear, compare B2 masked to six bits with precision_digits. A full carry reports 0104 at $33F5. The ordinary exit preserves B2 and returns zero. B0 is scratch.
merge_numeric_types:
    ADD [pending_real]        ; 33DA +Я
    SUBK 1                    ; 33DC −К
; After P(R)+1.0, the right literal alone requests conversion.
; After 1.0+P(R), $39FB has restored the left control instead.
    BW2 .done                 ; 33DD УП2
    ADD [control_flags]       ; 33DF +Я
    ANDI $10                  ; 33E1 ∧
; The two INTEGER results in recover-sum-integer leave zero here.
; The later store to I takes $3F99 without a third conversion.
    ST [pending_real]         ; 33E3 ↑Я
    ADD [pending_real]        ; 33E5 +Я
    SUBK 1                    ; 33E7 −К
    BW2 .done                 ; 33E8 УП2
; Only the integer path with no cached real marker checks this
; result. In X[1.1] the subtraction for the lower bound leaves
; 0.1, so (B2 & $3F) is 63 and the six-digit test fails.
    ADD [precision_digits]    ; 33EA +Я
    ST B0                     ; 33EC ↑В
    ADD B2                    ; 33ED +В
    ANDI $3F                  ; 33EE ∧
    SUB B0                    ; 33F0 −В
    BW2 .reduce_code          ; 33F1 УП2

.done:
    RET                       ; 33F3 ВВ

.reduce_code:
    SUBK 1                    ; 33F4 −К
    CALL report_value_error   ; 33F5 ПВ
    RET                       ; 33F7 ВВ

; Contract · Only numeric mode two takes the following pointer path.
test_numeric_mode_two:
    ADD [numeric_mode]        ; 33F8 +Я
    SUBK 2                    ; 33FA −К
    BNW1 .done                ; 33FB УП0
    CALL print_reference_name ; 33FD ПВ

.done:
    RET                       ; 33FF ВВ

; Focus · Runtime mode · Compare the mode before reading through pair two.
.org $3400

; Contract · ACC zero. Called from $3D61 for each value and $3D7B to finish.
;   A low digit of at least two in runtime_mode spends a field repetition.
;   With one left, save pointer two in one and read FORMAT through eleven.
;   Otherwise RET at $34A1 with the type last written by the value loader.
;   The next descriptor can change BF, $3D, $3F, $48, $4B and $4C. A
;   parenthesized group has a separate count and saved cursor at $49 and ten.
advance_format_if_needed:
    ADD [runtime_mode]        ; 3400 +Я
    SUBK 2                    ; 3402 −К
    BNW1 return_from_format_scan ; 3403 УП0
    ADD [field_repetitions]   ; 3405 +Я
    SUBK.ST 1                 ; 3407 −К↑
    ADD [field_repetitions]   ; 3408 +Я
    SUBK 1                    ; 340A −К
    BW2 return_from_format_scan ; 340B УП2
    ADDI (2 << 4) | 1         ; 340D +С
    CALL copy_pointer         ; 340F ПВ
    ADDI (11 << 4) | 2        ; 3411 +С
    CALL copy_pointer         ; 3413 ПВ

; Entry · Fetch and advance pointer two. A literal, slash, blank or
;   Hollerith run can emit text before the next value. $345F and $3491
;   finish a numeric descriptor. At $3499 save the new position in pointer
;   eleven, restore the program cursor from one and return to the caller.
;   $3419 uses W2 for the full-byte comparison, inclusive of $7F.
;   Only equality with $ED fetches the link. The other high bytes
;   reach the table. On $C2 reenter here with ACC zero.
scan_format_codes:
    CALL begin_load_bf_from_pointer_two ; 3415 ПВ
.scope
.reg format_code, BF
    ADDI $7F                  ; 3417 +С
    SUB format_code           ; 3419 −В
    BW2 check_format_literal  ; 341A УП2
    ADD format_code           ; 341C +В
.endscope
    XORI $ED                  ; 341D ДС
    BNW1 .dispatch_format_code ; 341F УП0
    BANK                      ; 3421 УСП
    CALL advance_and_copy_pointer_two ; 3422 ПВ
    ST B0                     ; 3424 ↑В
    JMP scan_format_codes     ; 3425 БП

; Entry · ACC zero. Add $40 modulo 256 to index $C0…$C9
;   from zero. The ROM has no range check here. In p12-offset-slash
;   the $C2 at $D7 advances over the old slash without the CR LF.
;   $C2 read as an initializer has a different use at $3800.
.dispatch_format_code:
.scope
.reg format_code, BF
    ADD format_code           ; 3427 +В
.endscope
    ADDI $40                  ; 3428 +С
    DISPATCH $34              ; 342A ПК
    .byte lo(save_format_repeat) ; 342C dispatch offset · $C0 · open repeated group
    .byte lo(test_format_repeat) ; 342D dispatch offset · $C1 · close repeated group
    .byte lo(scan_format_codes) ; 342E dispatch offset · $C2 · no field change
    .byte lo(start_new_output_line) ; 342F dispatch offset · $C3 · line break
    .byte lo(read_fraction_places) ; 3430 dispatch offset · $C4 · places
    .byte lo(select_exponent_format) ; 3431 dispatch offset · $C5 · E
    .byte lo(select_real_format) ; 3432 dispatch offset · $C6 · F
    .byte lo(read_space_count) ; 3433 dispatch offset · $C7 · X
    .byte lo(consume_hollerith_field) ; 3434 dispatch offset · $C8 · H
    .byte lo(select_integer_format) ; 3435 dispatch offset · $C9 · I

; Entry · For r(...) consume r into $49. Back up the saved pointer
;   ten by two so $3451 can reenter at the first code inside the group.
save_format_repeat:
    ADDI format_repeat_count  ; 3436 +С
    CALL consume_pointed_byte ; 3438 ПВ
    ADDI $2A                  ; 343A +С
    CALL copy_pointer         ; 343C ПВ
    ADDI $A2                  ; 343E +С
    CALL retreat_pointer_by_digit ; 3440 ПВ
    JMP scan_format_codes     ; 3442 БП

; Entry · On closing the group decrement $49. At zero keep scanning.
;   Otherwise restore two from ten and step over the header. Each new
;   pass sees the field code again, even if the group contains just one E.
test_format_repeat:
    ADD [format_repeat_count] ; 3444 +Я
    SUBK.ST 1                 ; 3446 −К↑
    ADD [format_repeat_count] ; 3447 +Я
    XORI $00                  ; 3449 ДС
    BW1 scan_format_codes     ; 344B УП1
    ADDI $A2                  ; 344D +С
    CALL copy_pointer         ; 344F ПВ
    CALL advance_pointer_two_twice ; 3451 ПВ
    JMP scan_format_codes     ; 3453 БП

; Dispatch $342A index $03
; Contract · Enter with ACC zero from the slash or a list that
;   outlasted the format. Send CR and LF through $2138 to П10.
;   Both calls clear ACC. Keep pointer two after the slash or at
;   the restored list start. Resume scanning without consuming a value.
start_new_output_line:
    ADDI $0D                  ; 3455 +С
    CALL write_character_across_banks ; 3457 ПВ
    ADDI $0A                  ; 3459 +С
    CALL write_character_across_banks ; 345B ПВ
    JMP scan_format_codes     ; 345D БП

; Contract · Consume the next byte into $4C before copying the cursor.
read_fraction_places:
    ADDI fraction_places      ; 345F +С
    CALL consume_pointed_byte ; 3461 ПВ
    JMP resume_after_format_field ; 3463 БП

; Contract · E enters with zero ACC and adds one. F enters at $3466
;   with zero. Both force $3D to real, overriding the value just loaded by
;   $2CFA, then read the repetition count and width. A following $C4
;   supplies the fractional places. In 2E9.1 the second value skips this
;   code. In 2(E9.1) the group loop repeats it.
select_exponent_format:
    ADDK 1                    ; 3465 +К

; Dispatch $342A index $06
; Contract · F skips the increment used by E. Both consume a count and width.
select_real_format:
    ST [exponent_format]      ; 3466 ↑Я
    ADDI $10                  ; 3468 +С
    ST [real_field]           ; 346A ↑Я
    CALL consume_two_field_bytes ; 346C ПВ
    JMP scan_format_codes     ; 346E БП

; Entry · X reads a repeat count and sends that many spaces.
;   The decrement follows the write. A zero count would wrap to $FF.
read_space_count:
    CALL consume_first_field_byte ; 3470 ПВ

emit_format_spaces:
    ADDI $20                  ; 3472 +С
    CALL write_character_across_banks ; 3474 ПВ
    ADD [literal_count]       ; 3476 +Я
    SUBK.ST 1                 ; 3478 −К↑
    ADD [literal_count]       ; 3479 +Я
    SUBK 1                    ; 347B −К
    BW2 emit_format_spaces    ; 347C УП2
    JMP scan_format_codes     ; 347E БП

; Entry · H reads a length into $48 through pointer two.
consume_hollerith_field:
    CALL consume_first_field_byte ; 3480 ПВ

; Entry · Copy one character through BF, then decrement the length
;   at $48. Resume scanning FORMAT on the byte following the literal.
copy_hollerith_character:
    CALL begin_load_bf_from_pointer_two ; 3482 ПВ
    ADD BF                    ; 3484 +В
    CALL write_character_across_banks ; 3485 ПВ
    ADD [literal_count]       ; 3487 +Я
    SUBK.ST 1                 ; 3489 −К↑
    ADD [literal_count]       ; 348A +Я
    SUBK 1                    ; 348C −К
    BW2 copy_hollerith_character ; 348D УП2
    JMP scan_format_codes     ; 348F БП


; Entry · I clears both type flags and the fractional places, then
;   consumes the count and total width. Fall through to restore the list.
select_integer_format:
    ST [real_field]           ; 3491 ↑Я
    ST [exponent_format]      ; 3493 ↑Я
    ST [fraction_places]      ; 3495 ↑Я
    CALL consume_two_field_bytes ; 3497 ПВ

resume_after_format_field:
    ADDI (2 << 4) | 11        ; 3499 +С
    CALL copy_pointer         ; 349B ПВ
    ADDI (1 << 4) | 2         ; 349D +С
    CALL copy_pointer         ; 349F ПВ

return_from_format_scan:
    RET                       ; 34A1 ВВ

; Entry · BF below $80. Copy a quoted string, skip ordinary
;   separators or process the final right parenthesis. With the output
;   list finished, return at $34A1. More values need a new line.
check_format_literal:
    ADD BF                    ; 34A2 +В
    XORI $27                  ; 34A3 ДС
    BNW1 .check_close_paren   ; 34A5 УП0
    CALL stream_quoted_text   ; 34A7 ПВ
    JMP scan_format_codes     ; 34A9 БП

; Entry · BF below $80 excluding apostrophe. Any byte except $29
;   returns to $3415 with ACC zero. In p12-offset-second this
;   passes $01, $09 and $39 without storing a count or width.
;   $133B therefore reads six columns from the preceding field.
.check_close_paren:
    ADD BF                    ; 34AB +В
    XORI $29                  ; 34AC ДС
    BNW1 scan_format_codes    ; 34AE УП0
    ADD [output_list_done]    ; 34B0 +Я
    SUBK 1                    ; 34B2 −К
    BW2 resume_after_format_field ; 34B3 УП2
; format-reversion · WRITE(7,1)X,X needs another line after
; the first two fields. Restore pointer two from ten and start a line.
    ADDI (10 << 4) | 2        ; 34B5 +С
    CALL copy_pointer         ; 34B7 ПВ
    JMP start_new_output_line ; 34B9 БП

; Contract · Recover flags from the preceding byte before restoring the saved pointer.
restore_flags_and_pointer:
    CALL restore_control_flags ; 34BB ПВ
    CALL pop_pointer_seven    ; 34BD ПВ
    RET                       ; 34BF ВВ

; Contract · Enter mode $20 before inverting the arithmetic sign.
check_arithmetic_sign:
    CALL subtract_second_group ; 34C0 ПВ
    CALL invert_sign_mask     ; 34C2 ПВ
    BNW1 return_after_diagnostic ; 34C4 УП0

; Contract · Add $45 to ACC modulo 256 and report in the lower bank. The offsets −3 and −1 give 0102 and 0104. Call $08C7 to clear the result and set B2 to $40.
report_value_error:
    ADDI $45                  ; 34C6 +С
    CALL report_diagnostic_across_banks ; 34C8 ПВ
    BANK                      ; 34CA УСП
    CALL select_page_and_clear_digits ; 34CB ПВ

return_after_diagnostic:
    RET                       ; 34CD ВВ

; Contract · With ACC zero use $48 as the destination of the next byte from pointer two. $3805 reads an initializer repeat count. $34D8 also uses the cell for a field. A6 receives $48, pointer two advances once and ACC returns zero.
consume_first_field_byte:
    ADDI $48                  ; 34CE +С

; Contract · ACC selects the destination on page zero. Read through pointer two and advance.
consume_pointed_byte:
    ST A6                     ; 34D0 ↑А
    PAGE                      ; 34D1 УСМ
    CALL read_pointer_two     ; 34D2 ПВ
    ST [A6]                   ; 34D4 ↑(А)
    CALL advance_pointer_two  ; 34D5 ПВ
    RET                       ; 34D7 ВВ

; Contract · Consume the repetition count and total width in that order. Return with pointer two past both.
consume_two_field_bytes:
    CALL consume_first_field_byte ; 34D8 ПВ
    ADDI field_width          ; 34DA +С
    CALL consume_pointed_byte ; 34DC ПВ
    RET                       ; 34DE ВВ

; Contract · Read through pointer two into BF and advance past each byte. Send characters via $2138 until BF is a quote. Consume the delimiter and return without writing it.
stream_quoted_text:
    CALL begin_load_bf_from_pointer_two ; 34DF ПВ
    ADD BF                    ; 34E1 +В
    XORI $27                  ; 34E2 ДС
    BW1 .done                 ; 34E4 УП1
    ADD BF                    ; 34E6 +В
    CALL write_character_across_banks ; 34E7 ПВ
    JMP stream_quoted_text    ; 34E9 БП

.done:
    RET                       ; 34EB ВВ

; Contract · Read the pair ending at $6B backwards and retreat the cursor.
read_pair_backwards_with_6b:
    ADDI $6B                  ; 34EC +С
    CALL read_pair_backwards  ; 34EE ПВ
    CALL retreat_pointer_two  ; 34F0 ПВ
    ADDI $32                  ; 34F2 +С
    CALL advance_pointer_by_digit ; 34F4 ПВ
    ST [expression_flags]     ; 34F6 ↑Я
    RET                       ; 34F8 ВВ

; Contract · Save pointer two before advancing it.
push_pair_with_6b:
    ADDI $6B                  ; 34F9 +С
    CALL push_pair            ; 34FB ПВ
    CALL advance_pointer_two_twice ; 34FD ПВ
    RET                       ; 34FF ВВ

; Focus · Expression tokens · Save the current value before reading the next token.
.org $3500

; Dispatch $29C0 index $02
; letter-s and letter-l read $53 and $4C from the same address.
; The two offsets at $3509 and $3512 happen to agree.
; Contract · Take the reference at pointers four and two through $323F. On return add the saved tag digit to the cleared ACC. Index $3506 on this page and enter the selected handler with ACC zero. Digits nine through fifteen run into the argument check below.
dispatch_current_expression_byte:
    CALL store_expression_flag_b ; 3500 ПВ
; Entry · In scan-page, $3504 indexes $3515. Its $01 selects the operand of the CALL as PAGE. Load page zero from the cleared ACC. $0047 still contains $0F, so ADD and DISPATCH return here with the same page, flags and stack. This bounded loop never reaches a keyboard wait.
.overlap $3501
    PAGE                      ; 3501 УСМ · reload_zero_page
    ADD [current_byte]        ; 3502 +Я
    DISPATCH $35              ; 3504 ПК
    .byte lo(route_operand_evaluation) ; 3506 zero tag · scan-zero and buffer-p
    .byte lo(check_builtin_call) ; 3507 dispatch offset
    .byte lo(push_and_route_operand) ; 3508 dispatch offset
    .byte lo(push_adjusted_expression) ; 3509 dispatch offset
    .byte lo(distinguish_function_assignment) ; 350A dispatch offset from $3504
    .byte lo(save_call_context) ; 350B dispatch offset from $3504
    .byte lo(save_operand_context) ; 350C dispatch offset from $3504
    .byte lo(select_jump_target) ; 350D dispatch offset
    .byte lo(save_call_context) ; 350E dispatch offset · statement-id

; The instruction stream is also read one byte at a time by $3504.
; The digit selects $3506 plus that digit. Read the dispatch column
; as a destination within page $35, even at an operand.
;   digit    9     A     B     C     D     E     F
;   offset  4A    2E    1A    24    4E    20    01
; The bounded letter examples use J, K, M and O. I and L resume
; at the keyboard, as do the point and the nine in buffer-dot
; and buffer-nine. See the saved pointers at $249D.
; Dispatch $3504 index $01
; The second ABS in bound-double arrives with BA zero. The first
; reaches $351A through $3640. For T(-3) in P(ABS), use
; the argument count saved by $3234. The low nibble of $44 now
; identifies ABS ($C), so the general comparison at $3FAA would
; compare one with twelve. Both T and T(1,2) report 0063 here.
; Contract · With ACC zero and class one, accept a direct call or a formal with exactly one argument. Only the latter tests trace mode at $36ED. Success pushes $3A and the class through $351A. A mismatch restarts RUN via $3552.
check_builtin_call:
    SUB linked_formal         ; 350F −В · digit 9 reads the opcode
    BW2 push_expression_flag_a ; 3510 УП2 · digits A and B
    ADD [argument_count]      ; 3512 +Я · call-abs or digits C and D
    XORI $01                  ; 3514 ДС · digits E and F
    BNW1 report_call_arity    ; 3516 УП0 · call-abs-two
    CALL test_numeric_mode_one ; 3518 ПВ · call-abs

; Contract · Push the name flag $3A to the descending stack. Retreat pointer four by two, then push $47 at $3560 and resume evaluation via $3529. The earlier count check at $350F may have been bypassed.
push_expression_flag_a:
    ADD [expression_flag_a]   ; 351A +Я
    CALL push_byte            ; 351C ПВ
    ADDI (4 << 4) | 2         ; 351E +С
    CALL retreat_pointer_by_digit ; 3520 ПВ
    JMP push_and_route_operand ; 3522 БП

; Dispatch $3504 index $03
push_adjusted_expression:
    CALL read_expression_mode ; 3524 ПВ
    ADDK 2                    ; 3526 +К

push_byte_and_dispatch:
    CALL push_byte            ; 3527 ПВ

; Contract · Use ACC to dispatch to page $29. The first slot checks numeric execution mode.
route_operand_evaluation:
    DISPATCH $29              ; 3529 ПК
    .byte lo(list_execution_code) ; 352B dispatch offset

; Entry · A function name can stand on the left of an assignment. Read the next byte and restore pointer two. $DD (ALGOL) and $3D (FORTRAN) bypass the call setup. Every other delimiter continues at $353A.
distinguish_function_assignment:
    CALL check_operand_space  ; 352C ПВ
    CALL retreat_pointer_two  ; 352E ПВ
    ADD BF                    ; 3530 +В
    XORI algol_assignment     ; 3531 ДС
    BW1 route_operand_evaluation ; 3533 УП1
    ADD BF                    ; 3535 +В
    XORI assignment_token     ; 3536 ДС
    BW1 route_operand_evaluation ; 3538 УП1

; Entry · Prepare a procedure or statement function call. Optionally trace the name. Append pointer seven and $44 to the workspace, advance four by five and check arity. On success push $3A, pointer three and $47. A mismatch reports 0063 after the append.
save_call_context:
    CALL test_numeric_mode_one ; 353A ПВ
    CALL append_pointer_seven ; 353C ПВ
    CALL append_control_flags ; 353E ПВ
    ADDI (4 << 4) | 5         ; 3540 +С
    CALL advance_pointer_by_digit ; 3542 ПВ
    CALL check_argument_arity ; 3544 ПВ
    BW1 report_call_arity     ; 3546 УП1
    ADD [expression_flag_a]   ; 3548 +Я
    CALL push_byte            ; 354A ПВ

; Contract · Save the pair ending at $6D before routing the operand.
push_call_workspace:
    ADDI $6D                  ; 354C +С
    CALL push_pair            ; 354E ПВ
    JMP push_and_route_operand ; 3550 БП

; Entry · With ACC zero add one before the $32 bias for octal 0063. The dispatch restarts RUN at $28D9. This includes both extra arguments and missing ones. Compare call-abs-empty and call-abs-two.
report_call_arity:
    ADDK 1                    ; 3552 +К · argument-missing

; Entry · The second entry at $3553 receives zero from the array count test at $35CE on a mismatch. Report 0062, then share the restart with 0063.
report_array_arity:
    ADDI array_arity_error    ; 3553 +С · argument-missing
    CALL report_with_editor_switch ; 3555 ПВ · argument-missing
    DISPATCH $28              ; 3557 ПК · argument-missing
    .byte lo(report_and_reset_precision) ; 3559 dispatch offset from $3557

; Observed from $3504. See a-diagnostic-7.
save_operand_context:
    ADDI $6F                  ; 355A +С
    CALL push_pair            ; 355C ПВ

; Contract · Append $44 to the workspace, push the current byte on the stack and dispatch via $3529. In edit-cross this writes $10 at $00F5 in place of the old $A2 marker.
save_control_and_class:
    CALL append_control_flags ; 355E ПВ

; Contract · Push current_byte, then continue with the operand dispatch at $3529.
push_and_route_operand:
    CALL push_current_byte    ; 3560 ПВ
    JMP route_operand_evaluation ; 3562 БП

; Dispatch $3504 index $07
; Contract · ACC zero minus BA returns straight to $3529 if BA is zero. Otherwise copy pointer four to six and retreat six by two before dispatch. Compare the two visits in pass-label.
select_jump_target:
    SUB BA                    ; 3564 −В
    BW2 route_operand_evaluation ; 3565 УП2
    ADDI (4 << 4) | 6         ; 3567 +С · pass-label
    CALL copy_pointer         ; 3569 ПВ · pass-label
    ADDI $62                  ; 356B +С · pass-label
    CALL retreat_pointer_by_digit ; 356D ПВ · pass-label
    JMP route_operand_evaluation ; 356F БП · pass-label

; Contract · An execution field $20 through $2F supplies the low digit in A4. On entry ACC is zero. Use all sixteen positions on page $35. Code $24 stops the program and $27 opens a string. In scan-debug, $25 from pointer eleven prints % and returns to evaluation like a space.
dispatch_operand_action:
    ADD A4                    ; 3571 +А
    DISPATCH $35              ; 3572 ПК
    .byte lo(route_operand_evaluation) ; 3574 dispatch offset
    .byte lo(route_operand_evaluation) ; 3575 dispatch offset
    .byte lo(route_operand_evaluation) ; 3576 bounded · scan-action-2
    .byte lo(dispatch_saved_selector) ; 3577 dispatch offset from $3572
    .byte lo(announce_program_stop) ; 3578 dispatch offset
    .byte lo(route_operand_evaluation) ; 3579 dispatch offset · scan-percent
    .byte lo(route_operand_evaluation) ; 357A dispatch offset · buffer-six
    .byte lo(emit_quoted_field) ; 357B dispatch offset · quote selector seven
    .byte lo(push_expression_marker) ; 357C dispatch offset
    .byte lo(use_supplied_priority) ; 357D dispatch offset
    .byte lo(dispatch_saved_selector) ; 357E dispatch offset
    .byte lo(dispatch_saved_selector) ; 357F dispatch offset
    .byte lo(route_operand_evaluation) ; 3580 dispatch offset
    .byte lo(dispatch_saved_selector) ; 3581 dispatch offset
    .byte lo(route_operand_evaluation) ; 3582 dispatch offset · buffer-dot
    .byte lo(supply_division_selector) ; 3583 dispatch offset

; quoted-text and quoted-prompt enter with BF = $27 and A4 = 7.
; The two mode checks bracket the text. In mode zero the delimiters
; stay off the display. $34DF consumes the closing quote as well.
; Entry · Selector seven at $3572 brackets the character loop with two numeric mode checks. Advance the stack pointer once before resuming evaluation at $3529.
emit_quoted_field:
    CALL check_numeric_output_mode ; 3584 ПВ
    CALL stream_quoted_text   ; 3586 ПВ
    CALL advance_stack_pointer ; 3588 ПВ
    CALL check_numeric_output_mode ; 358A ПВ
    JMP route_operand_evaluation ; 358C БП

; Contract · Supply selector $0F to the current-byte path. The priority table uses this slot for division.
supply_division_selector:
    ADDI $0F                  ; 358E +С

dispatch_saved_byte:
    ST [current_byte]         ; 3590 ↑Я
    DISPATCH $39              ; 3592 ПК
    .byte lo(translate_expression_token) ; 3594 dispatch offset

; Contract · Pass the saved selector in BF through the current-byte dispatch.
dispatch_saved_selector:
    ADD BF                    ; 3595 +В
    JMP dispatch_saved_byte   ; 3596 БП

; Contract · Supply priority one at $43 and continuation two at $4D. Resume the precedence comparison. Explicit RETURN and FORTRAN END inside a subprogram both enter here with zero ACC. The following entry accepts a priority directly.
resume_at_priority_one:
    ADDK 1                    ; 3598 +К

; Dispatch $3572 index $09
; Contract · Store the supplied priority at $43. ST resets ACC, so $359B takes slot zero. The continuation at $3943 writes two to $4D.
use_supplied_priority:
    ST [token_priority]       ; 3599 ↑Я
    DISPATCH $39              ; 359B ПК
    .byte lo(schedule_execution_resume) ; 359D dispatch offset

; Contract · Push the opening-parenthesis marker $28 before resuming dispatch.
push_expression_marker:
    ADDI $28                  ; 359E +С
    JMP push_byte_and_dispatch ; 35A0 БП

; Contract · From ACC zero mark evaluation active and retreat pointer two by one. Issue STOP ($0F or octal 0017) through П10, clear console_mode and repoll. The saved position lets another DISPLAY encounter the same stop.
announce_program_stop:
    ADDK 1                    ; 35A2 +К
    ST [evaluation_flag]      ; 35A3 ↑Я
    CALL retreat_pointer_two  ; 35A5 ПВ
    ADDI $0F                  ; 35A7 +С
    BANK                      ; 35A9 УСП
    CALL select_diagnostic_token ; 35AA ПВ
    ST [console_mode]         ; 35AC ↑Я
    JMP route_operand_evaluation ; 35AE БП

; Dispatch $29C0 index $00
; Contract · For a $3x execution byte, W1 from ten minus A4 skips digits zero through ten. Otherwise subtract eleven modulo 256 to select the action at $35BA. Digit thirteen takes $384C for assignment through $35BF. Both exits clear ACC.
decode_expression_operator:
    ADDI $0A                  ; 35B0 +С
    SUB A4                    ; 35B2 −А
    BW1 route_operand_evaluation ; 35B3 УП1
    ADD A4                    ; 35B5 +А
    ADDI $F5                  ; 35B6 +С
    DISPATCH $35              ; 35B8 ПК
    .byte lo(resume_at_priority_one) ; 35BA dispatch offset
    .byte lo(dispatch_saved_selector) ; 35BB dispatch offset
    .byte lo(route_operand_class) ; 35BC dispatch offset
    .byte lo(dispatch_saved_selector) ; 35BD dispatch offset
    .byte lo(route_operand_evaluation) ; 35BE digit F minus eleven · scan-operator

; Dispatch $35B8 index $02
route_operand_class:
    DISPATCH $38              ; 35BF ПК
    .byte lo(tag_operand_class) ; 35C1 dispatch offset

; In scan-arity the execution cursor reads $5B from the end of
; pointer three. BA still holds three, so the count check is live.
; Supplied count zero minus expected count two gives $FE.
; Subtract one again. Low digit E has no borrow, so W1 is set.
; Contract · With ACC zero and A4 holding a digit, resume evaluation at ten or less. Above eleven use the supplied priority. Eleven checks the count through $3FAA. A mismatch selects 0062. A match pushes the operand pointers and flags.
test_operand_action_ten:
    ADDI $0A                  ; 35C2 +С
    SUB A4                    ; 35C4 −А
    BW1 route_operand_evaluation ; 35C5 УП1
    ADD A4                    ; 35C7 +А
    XORI $0B                  ; 35C8 ДС
    BNW1 use_supplied_priority ; 35CA УП0
    CALL check_argument_arity ; 35CC ПВ
    BW1 report_array_arity    ; 35CE УП1 · ACC clears before $3553

; Contract · Push pointers six and seven, then the control flags and marker $1D. Rewind pointer seven and fall through to append its pair. The stack grows downward.
save_reference_context:
    ADDI pointer_6_low        ; 35D0 +С
    CALL push_pair            ; 35D2 ПВ
    ADDI pointer_7_low        ; 35D4 +С
    CALL push_pair            ; 35D6 ПВ
    ADD [control_flags]       ; 35D8 +Я
    CALL push_byte            ; 35DA ПВ
    ADDI $1D                  ; 35DC +С
    CALL push_byte            ; 35DE ПВ
    ADDI pointer_7_high       ; 35E0 +С
    CALL rewind_indirect_pointer ; 35E2 ПВ

; Contract · Append the pair at $74 before stacking marker nine.
append_operand_reference:
    ADDI pointer_7_high       ; 35E4 +С
    CALL append_pair          ; 35E6 ПВ
    ADDI $09                  ; 35E8 +С
    CALL push_byte            ; 35EA ПВ

; Contract · Stack marker eleven before setting the expression sign flag.
push_reference_marker:
    ADDI $0B                  ; 35EC +С
    CALL push_byte            ; 35EE ПВ

; Contract · Set bit seven of flag B and return to operand evaluation.
set_expression_sign_flag:
    ADDI $80                  ; 35F0 +С
    ST [expression_flag_b]    ; 35F2 ↑Я
    JMP route_operand_evaluation ; 35F4 БП
    .byte $38, $38            ; 35F6 unclassified

; observed · Check output mode then set BF to $21
set_exclamation_after_mode_check:
    CALL emit_ampersand_in_mode_two ; 35F8 ПВ
    ADDI $21                  ; 35FA +С
    ST BF                     ; 35FC ↑В
    CALL check_numeric_output_mode ; 35FD ПВ
    RET                       ; 35FF ВВ

; Focus · Workspace pointers · Inspect the digit test and the pair transfers.
.org $3600

; Contract · A4 holds the low digit of a class-eight tag. W1 on nine minus A4 admits zero through nine. Save the digit at $47 and consume the next byte via pointer two into $44. Ten through fifteen dispatch directly. Index the sixteen offsets at $360F with A4.
dispatch_class_eight:
    ADDI $09                  ; 3600 +С
    SUB A4                    ; 3602 −А
; For $88 consume the following byte before $364F. For $8F
; leave it in place. The selector comes from RAM, even if the
; scan has reached a declaration link instead of a stored tag.
    BNW1 .dispatch_selector   ; 3603 УП0
    ADD A4                    ; 3605 +А
    ST [current_byte]         ; 3606 ↑Я
    ADDI $44                  ; 3608 +С
    CALL consume_pointed_byte ; 360A ПВ

.dispatch_selector:
    ADD A4                    ; 360C +А
    DISPATCH $36              ; 360D ПК
    .byte lo(save_expression_mode) ; 360F dispatch offset from $360D
    .byte lo(copy_workspace_pointers) ; 3610 dispatch offset
    .byte lo(check_workspace_before_copy) ; 3611 dispatch offset
    .byte lo(push_pair_with_6b_and_dispatch) ; 3612 dispatch offset
    .byte lo(select_operand_pointer) ; 3613 dispatch offset from $360D
    .byte lo(skip_operand_pair) ; 3614 dispatch offset from $360D
    .byte lo(apply_mode_to_skip) ; 3615 dispatch offset from $360D
    .byte lo(begin_copy_pointer_with_26) ; 3616 dispatch offset
    .byte lo(skip_operand_pair) ; 3617 dispatch offset · statement-id
    .byte lo(skip_operand_pair) ; 3618 dispatch offset · external-function
    .byte lo(fetch_pointer_four_low) ; 3619 dispatch offset
    .byte lo(save_block_context) ; 361A dispatch offset
    .byte lo(set_expression_flag_a) ; 361B dispatch offset
    .byte lo(read_inline_field) ; 361C dispatch offset
    .byte lo(read_comment_end) ; 361D dispatch offset from $360D
    .byte lo(advance_pointer_two_by_three) ; 361E selector fifteen · revisit-two

; Observed from $360D. See a-reference.
save_expression_mode:
    ADDI $71                  ; 361F +С
    CALL push_pair            ; 3621 ПВ
    ADD [expression_mode]     ; 3623 +Я
    CALL push_byte            ; 3625 ПВ
    CALL push_current_byte    ; 3627 ПВ
    ADD [control_flags]       ; 3629 +Я
    ST [expression_mode]      ; 362B ↑Я
    ADD [expression_mode]     ; 362D +Я
    XORI $00                  ; 362F ДС
    BW1 route_operand_mode    ; 3631 УП1
    ST B0                     ; 3633 ↑В
    ADD A5                    ; 3634 +А
    XORI $08                  ; 3635 ДС
    BW1 route_operand_mode    ; 3637 УП1
    DISPATCH $35              ; 3639 ПК
    .byte lo(push_expression_marker) ; 363B dispatch offset from $3639

; Dispatch $360D index $01
copy_workspace_pointers:
    CALL copy_pointer_with_26 ; 363C ПВ
    CALL copy_pointer_two_to_four ; 363E ПВ
    DISPATCH $35              ; 3640 ПК
    .byte lo(push_expression_flag_a) ; 3642 dispatch offset

; Dispatch $360D index $02
check_workspace_before_copy:
    ADD [expression_mode]     ; 3643 +Я
    XORI $00                  ; 3645 ДС
    BW1 save_expression_pointers ; 3647 УП1
    ADDI $72                  ; 3649 +С
    CALL rewind_indirect_pointer ; 364B ПВ
    CALL copy_pointer_with_26 ; 364D ПВ

; Entry · Pass ACC to the double advance of pointer two. Class nine in external-function skips two bytes. From $3673 the first low-byte add also includes the expression mode. Dispatch with ACC zero at $3651.
skip_operand_pair:
    CALL advance_pointer_two_twice ; 364F ПВ

route_operand_mode:
    DISPATCH $29              ; 3651 ПК
    .byte lo(list_execution_code) ; 3653 dispatch offset

; Contract · Save and advance pointer two before the next operand dispatch.
push_pair_with_6b_and_dispatch:
    CALL push_pair_with_6b    ; 3654 ПВ

route_operand_push:
    DISPATCH $35              ; 3656 ПК
    .byte lo(push_and_route_operand) ; 3658 dispatch offset

; In f-external the translated declaration starts at $00AD.
; P12 stores 84 D1 00 EA. Keep the unaltered recording as a control.
; Entry · Class four has consumed the control byte at pointer two minus one.
;   Bit six clear binds a slot directly through the next two bytes.
;   If set, test bit five before deciding whether to follow their address.
;   Both tests use $44 on page zero. The normal $D1 leaves the link alone.
select_operand_pointer:
    CALL test_control_bit_six ; 3659 ПВ
    BNW1 check_operand_control ; 365B УП0

begin_copy_pointer_two_to_four:
    CALL copy_pointer_two_to_four ; 365D ПВ

; Entry · Four names the word to overwrite with the current pointer three.
;   Call $3318 to bind it and append the unassigned marker. Bit five set
;   selects a single byte. Finish by advancing two past the original word.
bind_operand_slot:
    CALL bind_unassigned_slot ; 365F ПВ
    JMP skip_operand_pair     ; 3661 БП

; Entry · Bit six is set. ANDI $20 at $22BA sets W1 for a clear bit five.
;   Skip the two bytes in that case. The $F1 in p12-field-flag has both
;   bits set after a one-bit fault on the medium.
check_operand_control:
    CALL test_control_bit_five ; 3663 ПВ
    BW1 skip_operand_pair     ; 3665 УП1

; Entry · Load the high-first address at pointer two into four, restoring
;   two after reading the low byte. Advance four by two to the payload
;   word. In p12-field-flag this changes the binding at $00EC to $011D.
bind_linked_operand:
    ADDI (4 << 4) | 2         ; 3667 +С
    CALL rewind_indirect_pointer ; 3669 ПВ
    CALL advance_pointer_four_by_two ; 366B ПВ
    JMP bind_operand_slot     ; 366D БП

; Observed from $360D. See a-diagnostic-7.
; Entry · Class six from $360D. Load $38, set W1 by XOR with zero and jump unconditionally. ACC survives JMP and both calls into $2000. In index-one this redirects the read from the encoded program to $0040.
apply_mode_to_skip:
    ADD [expression_mode]     ; 366F +Я
    XORI $00                  ; 3671 ДС
    JMP skip_operand_pair     ; 3673 БП
    .byte $14, $F9, $01, $E1, $2F, $51 ; 3675 unclassified

; Contract · Copy pointers with selector $26 and then advance pointer two.
begin_copy_pointer_with_26:
    CALL copy_pointer_with_26 ; 367B ПВ
    CALL advance_pointer_two_twice ; 367D ПВ
    CALL test_numeric_mode_one ; 367F ПВ
    CALL test_control_bit_five ; 3681 ПВ
    BW1 route_operand_mode    ; 3683 УП1
    JMP route_operand_push    ; 3685 БП

; Dispatch $360D index $0A
fetch_pointer_four_low:
    CALL fetch_and_store_pointer_low ; 3687 ПВ
    ST [pointer_4_high]       ; 3689 ↑Я
    CALL copy_pointer_four_to_two ; 368B ПВ

; observed · Check for mode two before resuming the output path
check_mode_and_resume_output:
    CALL emit_ampersand_in_mode_two ; 368D ПВ
    JMP route_operand_mode    ; 368F БП
    .byte $38                 ; 3691 unclassified

; A translated BEGIN starts with $8B and its own link address.
; In edit-direct, entering the FOR body saves $0FF3 at $012E and
; replaces $00EB at $00EB with $0130. The SWITCH in edit-cross
; skips the matching save. See $38ED for the effect on the return.
; Contract · Class eleven. Append the current stack pointer to the workspace at pointer three. Save the new end in the two-byte link at pointer two, high byte first. Leave pointer three there and advance two past the link. ACC zero on the dispatch through $3651.
save_block_context:
    ADDI $66                  ; 3692 +С
    CALL append_pair          ; 3694 ПВ
    ADDI $32                  ; 3696 +С
    CALL store_pair_indirect  ; 3698 ПВ
    JMP skip_operand_pair     ; 369A БП

; Contract · Set flag A to $80 and clear the size workspace.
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
    JMP route_operand_mode    ; 36AF БП

.store_expression_flag_b:
    CALL store_expression_flag_b ; 36B1 ПВ
    ADD [current_byte]        ; 36B3 +Я
    XORI $03                  ; 36B5 ДС
    BNW1 route_operand_mode   ; 36B7 УП0
    CALL read_expression_mode ; 36B9 ПВ
    JMP route_operand_mode    ; 36BB БП

; Dispatch $360D index $0D
read_inline_field:
    CALL scan_stored_field_across_banks ; 36BD ПВ
    JMP route_operand_mode    ; 36BF БП

; $8E followed by the two-byte end address, then the comment body.
; For debug-comment the bytes BD 00 at $00B9 give $00BD. The first body byte
; is at $00BB. Skipping two bytes of text leaves the separator at $00BD.
; Entry · Read the end into pointer four and leave two on the body. DEBUG keeps that position. RUN and TRACE copy the end to two. Both paths return to the listing decision at $3651.
read_comment_end:
    CALL fetch_and_store_pointer_low ; 36C1 ПВ
    ST [pointer_4_high]       ; 36C3 ↑Я
    ADD [listing_mode]        ; 36C5 +Я
    SUBK debug_mode           ; 36C7 −К
; W1 from $36C7 means low(listing_mode) ≥ 2.
    BW1 compare_comment_cursors ; 36C8 УП1
    CALL copy_pointer_four_to_two ; 36CA ПВ
; The last arithmetic in the copy is $20AA. It adds the low
; byte to zero, clearing W1. The store and returns preserve it.
    BNW1 route_operand_mode   ; 36CC УП0

; Entry · Compare end (four) with the fixed start of the body (two).
;   Within 4 KiB, W1 clear includes equality and a later end page.
;   Unequal pages compare only their low digits for W1. A damaged end
;   of $10BD therefore continues at $36D4 until four reaches $1100.
compare_comment_cursors:
    ADDI (4 << 4) | 2         ; 36CE +С · debug-comment
    CALL compare_pointer_order ; 36D0 ПВ
    BNW1 route_operand_mode   ; 36D2 УП0

; Entry · If the comparison puts four before two, read BF through four
;   and advance it. Mode two sends BF through $2187 to П10 and sets
;   evaluation_flag. Test the updated address again. In p12-field-short
;   a changed end word makes DEBUG read that same word as two characters.
list_bytes_before_body:
    CALL consume_record_byte  ; 36D4 ПВ
    CALL check_numeric_output_mode ; 36D6 ПВ
    JMP compare_comment_cursors ; 36D8 БП

; Contract · Selector fifteen at $360D skips the control read. Enter with ACC zero. Add three to pointer two via packed selector $23 and continue at route_operand_mode. In revisit-two the low byte of a link has become $8F.
advance_pointer_two_by_three:
    ADDI $23                  ; 36DA +С
    CALL advance_pointer_by_digit ; 36DC ПВ
    JMP route_operand_mode    ; 36DE БП

; Contract · Apply pointer copy selector $26 before the cross-bank read.
copy_pointer_with_26:
    ADDI (2 << 4) | 6         ; 36E0 +С
    CALL copy_pointer         ; 36E2 ПВ
    BANK                      ; 36E4 УСП
    CALL retreat_and_save_current ; 36E5 ПВ
    RET                       ; 36E7 ВВ

save_expression_pointers:
    BANK                      ; 36E8 УСП
    CALL copy_pointer_three_to_seven ; 36E9 ПВ
    JMP begin_copy_pointer_two_to_four ; 36EB БП

; Contract · Inspect $58 with zero ACC. In mode one emit a space and the name via $2100. Other modes return at $36F7 with ACC clear. The control byte $44 and the caller’s argument count are distinct from this mode.
test_numeric_mode_one:
    ADD [numeric_mode]        ; 36ED +Я
    XORI $01                  ; 36EF ДС
    BNW1 .done                ; 36F1 УП0
    CALL emit_expression_space ; 36F3 ПВ
    CALL print_reference_name ; 36F5 ПВ

.done:
    RET                       ; 36F7 ВВ

; Contract · Set the low byte of pointer four from BF before fetching a source character.
load_bf_into_pointer_4_low:
    ADD BF                    ; 36F8 +В
    ST [pointer_4_low]        ; 36F9 ↑Я

; Contract · Fetch the source character before advancing the cursor.
begin_load_bf_from_pointer_two:
    CALL fetch_source_character ; 36FB ПВ · reads the low then high bytes when following an $8A patch
    CALL advance_pointer_two  ; 36FD ПВ
    RET                       ; 36FF ВВ

; Focus · Expression dispatch · Trace the A4 adjustment into the selector.
.org $3700

; Contract · Save A4 as the evaluation selector and its $10-tagged copy as the current byte.
tag_evaluation_selector:
    ADD A4                    ; 3700 +А
    ORI $10                   ; 3701 ∨
    ST [current_byte]         ; 3703 ↑Я
    ADD A4                    ; 3705 +А
    ST [evaluation_selector]  ; 3706 ↑Я
    ADDK 1                    ; 3708 +К
    ST [expression_state]     ; 3709 ↑Я
    DISPATCH $39              ; 370B ПК
    .byte lo(schedule_evaluation_action) ; 370D dispatch offset

; Dispatch $398C index $00
test_six_before_dispatch:
    CALL advance_array_item   ; 370E ПВ

; Observed from $3788. See a-expr-9.
route_operand_result:
    DISPATCH $35              ; 3710 ПК
    .byte lo(push_and_route_operand) ; 3712 dispatch offset

; Dispatch $398C index $01
copy_b2_and_check_workspace:
    CALL copy_first_digit_group ; 3713 ПВ
    ADD [expression_mode]     ; 3715 +Я
    XORI $00                  ; 3717 ДС
    BW1 .push_stack_marker    ; 3719 УП1
    CALL copy_long_operand    ; 371B ПВ

.push_stack_marker:
    ADDI $11                  ; 371D +С
    CALL push_byte            ; 371F ПВ
    DISPATCH $35              ; 3721 ПК
    .byte lo(append_operand_reference) ; 3723 dispatch offset

; Observed from $398C. See a-control-0.
check_expression_flags:
    ADD [expression_flags]    ; 3724 +Я
    SUBK 1                    ; 3726 −К
    BW2 route_operand_result  ; 3727 УП2
    CALL begin_advance_stack_pointer ; 3729 ПВ
    ADDI $23                  ; 372B +С
    CALL advance_pointer_by_digit ; 372D ПВ
    ADDI $6A                  ; 372F +С
; Entry · $AE selects the operand of ADDI through $3798. With ACC zero subtract three to get $FD. Pass this offset to append_pair, which reads $00FD and $00FE instead of pointer two.
.overlap $3730
    SUBK 3                    ; 3730 −К · use_pair_at_page_end
    CALL append_pair          ; 3731 ПВ

; Observed from $2377. See a-control-0.
reposition_operand_pointer:
    ADDI $62                  ; 3733 +С
    CALL copy_pointer         ; 3735 ПВ
    ADDI $02                  ; 3737 +С
    CALL retreat_pointer_by_digit ; 3739 ПВ
    ADDI $15                  ; 373B +С

repeat_push_byte:
    CALL push_byte            ; 373D ПВ

; Dispatch $398C index $05
route_expression_comparison:
    DISPATCH $29              ; 373F ПК
    .byte lo(list_execution_code) ; 3741 dispatch offset

; Contract · Enter the page $38 field-append dispatch.
route_field_append:
    DISPATCH $38              ; 3742 ПК
    .byte lo(begin_append_field_byte) ; 3744 dispatch offset

; Observed from $398C. See fortran-primes.
copy_first_operand_group:
    CALL begin_copy_first_digit_group ; 3745 ПВ
    JMP route_expression_comparison ; 3747 БП

; Dispatch $398C index $06
pop_and_resume_evaluation:
    CALL retreat_stack_pointer ; 3749 ПВ
    JMP route_operand_flags   ; 374B БП

; Contract · Read the pair backwards before checking numeric mode.
begin_read_pair_backwards_with_6b:
    CALL read_pair_backwards_with_6b ; 374D ПВ
    CALL check_numeric_output_mode ; 374F ПВ
    DISPATCH $36              ; 3751 ПК
    .byte lo(check_mode_and_resume_output) ; 3753 dispatch offset

; Observed from $398C. See f-arithmetic-if-2.
check_sign_before_advance:
    CALL invert_sign_mask     ; 3754 ПВ
    BNW1 route_expression_comparison ; 3756 УП0
    CALL advance_stack_pointer ; 3758 ПВ

; Contract · Restore the workspace and stack from the link at pointer seven. The low nibble of $44 counts compound levels to rebuild. Push pointer three and $21 per level on the descending stack, then copy pointer six to two. Test numeric mode before dispatch. Uses A6, B0 and the pointer helpers.
restore_jump_context:
    CALL restore_block_context ; 375A ПВ
.scope
.reg levels_left, A6
    ST levels_left            ; 375C ↑А
    ADD [control_flags]       ; 375D +Я
    ST.L levels_left          ; 375F ↑МА

.check_pair_count:
    SUB levels_left           ; 3760 −А
    BW1 .restore_pair         ; 3761 УП1
    ADD levels_left           ; 3763 +А · enter-compound
    SUBK.ST 1                 ; 3764 −К↑ · enter-compound
; Push the low byte at $6D, then the high byte at $6C, then $21.
; The stack grows down, so each new frame reads $21, high, low.
; enter-two builds two such frames for the jump to L.
; In buffer-dot the restored stack starts at zero. The same writes
; go to $FFFF, $FFFE and $FFFD, all outside the installed memory.
    ADDI $6D                  ; 3765 +С · enter-compound
    CALL push_pair            ; 3767 ПВ · enter-compound
    ADDI $21                  ; 3769 +С · enter-compound
    CALL push_byte            ; 376B ПВ · enter-compound
    JMP .check_pair_count     ; 376D БП · enter-compound
.endscope

.restore_pair:
; In buffer-dot this makes the period at $0501 the next character
; again. This time class two supplies action fourteen at $3572.
    ADDI (6 << 4) | 2         ; 376F +С
    CALL copy_pointer         ; 3771 ПВ
    CALL set_exclamation_after_mode_check ; 3773 ПВ
    CALL test_numeric_mode_two ; 3775 ПВ
    JMP route_expression_comparison ; 3777 БП

; Observed from $398C. See f-arithmetic-if-2.
advance_and_check_exponent:
    CALL advance_stack_pointer ; 3779 ПВ
    BANK                      ; 377B УСП
    CALL check_zero_exponent  ; 377C ПВ
    BW1 restore_jump_context  ; 377E УП1
    ADDI $29                  ; 3780 +С
    JMP repeat_push_byte      ; 3782 БП

; Contract · For class A, store the low digit in $47 and index page $37 with the same value. Compare class B at $37C2, which marks $47 but uses the plain digit. $AF consumes the page byte of the following DISPATCH as an offset.
dispatch_plain_operator:
    ADD A4                    ; 3784 +А
    ST [current_byte]         ; 3785 ↑Я
    ADD A4                    ; 3787 +А
    DISPATCH $37              ; 3788 ПК
    .byte lo(route_operand_state) ; 378A dispatch offset
    .byte lo(route_operand_state) ; 378B dispatch offset
    .byte lo(test_expression_count) ; 378C dispatch offset
    .byte lo(route_expression_comparison) ; 378D bounded dispatch offset via $3788
    .byte lo(route_expression_comparison) ; 378E bounded dispatch offset via $3788
    .byte lo(route_expression_comparison) ; 378F bounded dispatch offset via $3788
    .byte lo(route_expression_comparison) ; 3790 bounded dispatch offset via $3788
    .byte lo(route_expression_comparison) ; 3791 bounded dispatch offset via $3788
    .byte lo(stack_open_parenthesis) ; 3792 dispatch offset
    .byte lo(advance_expression_state) ; 3793 bounded dispatch offset via $3788
    .byte lo(resume_numeric_mode) ; 3794 dispatch offset
    .byte $3F                 ; 3795 dispatch offset via $3788
    .byte lo(advance_expression_state) ; 3796 dispatch offset from $3788
    .byte lo(route_operand_result) ; 3797 dispatch offset from $3788

; Contract · Resume operand processing through the page $35 state table.
route_operand_state:
    DISPATCH $35              ; 3798 ПК · $AE reads $30 here, $AF reads $35 at $3799
    .byte lo(resume_at_priority_one) ; 379A dispatch offset

; observed · Test $38 against one before the backward transfer
test_expression_count:
    ADD [expression_mode]     ; 379B +Я
    SUBK 1                    ; 379D −К
    BW2 route_operand_state   ; 379E УП2
    JMP route_expression_comparison ; 37A0 БП

; Contract · Push the opening-parenthesis marker before scanning the execution byte.
stack_open_parenthesis:
    ADDI $28                  ; 37A2 +С
    CALL push_byte            ; 37A4 ПВ

; Observed from $3975. See a-error-2.
save_operand_pointers:
    CALL find_declaration_tag ; 37A6 ПВ
    ADDI $6F                  ; 37A8 +С
    CALL push_pair            ; 37AA ПВ
    ADDI $0C                  ; 37AC +С
    CALL push_byte            ; 37AE ПВ

route_operand_flags:
    DISPATCH $38              ; 37B0 ПК
    .byte lo(store_expression_flag_a) ; 37B2 dispatch offset

; Observed from $3788. See triangle.
advance_expression_state:
    ADDK 1                    ; 37B3 +К
    ST [expression_state]     ; 37B4 ↑Я
    DISPATCH $39              ; 37B6 ПК
    .byte lo(schedule_operand_save) ; 37B8 dispatch offset from $37B6

; Contract · Check numeric output mode and operand state before continuing.
resume_numeric_mode:
    CALL check_numeric_output_mode ; 37B9 ПВ
    CALL check_operand_space  ; 37BB ПВ
    CALL check_numeric_output_mode ; 37BD ПВ

route_expression_result:
    DISPATCH $39              ; 37BF ПК
    .byte lo(translate_expression_token) ; 37C1 dispatch offset

; Contract · For class B enter with ACC zero, set bit five of the saved digit at $47 and index $37CA with A4 unchanged. Unlike class A the last digit reads an opcode, BANK at $37D9. All entries leave ACC zero.
dispatch_marked_expression:
    ADD A4                    ; 37C2 +А
    ORI $20                   ; 37C3 ∨
    ST [current_byte]         ; 37C5 ↑Я
    ADD A4                    ; 37C7 +А
    DISPATCH $37              ; 37C8 ПК
    .byte lo(clear_result_across_banks) ; 37CA dispatch offset
    .byte lo(expressions_save_b2_and_reset_page) ; 37CB dispatch offset
    .byte lo(initialize_leading_digits) ; 37CC dispatch offset
    .byte lo(route_expression_comparison) ; 37CD bounded dispatch offset via $37C8
    .byte lo(route_expression_comparison) ; 37CE bounded dispatch offset via $37C8
    .byte lo(save_expression_index) ; 37CF dispatch offset
    .byte lo(save_expression_index) ; 37D0 dispatch offset from $37C8
    .byte lo(save_expression_index) ; 37D1 dispatch offset
    .byte lo(route_expression_comparison) ; 37D2 bounded dispatch offset via $37C8
    .byte lo(route_expression_comparison) ; 37D3 bounded dispatch offset via $37C8
    .byte lo(select_colon_byte) ; 37D4 dispatch offset from $37C8
    .byte lo(route_expression_comparison) ; 37D5 bounded dispatch offset via $37C8
    .byte lo(resume_numeric_mode) ; 37D6 dispatch offset
    .byte lo(select_slash_byte) ; 37D7 dispatch offset from $37C8
    .byte lo(resume_numeric_mode) ; 37D8 dispatch offset from $37C8

; Contract · Clear the digit area across banks before updating expression state.
clear_result_across_banks:
    BANK                      ; 37D9 УСП · scan-bank reads $31 through $37C8
    CALL select_page_and_clear_digits ; 37DA ПВ

; Entry · Numeric paths enter with ACC zero. Clear the class bits
;   at $3C and $3D. A digit leaves the Boolean at $42 unchanged.
;   See the following store at $3F80 in p12-pause-reverse.
reset_expression_bits:
    ST [expression_bit_five]  ; 37DC ↑Я
    ST [expression_bit_four]  ; 37DE ↑Я
    JMP route_expression_comparison ; 37E0 БП

; Contract · Initialize a signed unit across banks before resetting expression state.
expressions_save_b2_and_reset_page:
    BANK                      ; 37E2 УСП
    CALL initialize_signed_unit ; 37E3 ПВ
    JMP reset_expression_bits ; 37E5 БП

; Contract · Initialize a signed unit and set the leading digit field to $20.
initialize_leading_digits:
    BANK                      ; 37E7 УСП
    CALL initialize_signed_unit ; 37E8 ПВ
    ADDI $20                  ; 37EA +С
    ST [leading_digits]       ; 37EC ↑Я
    JMP reset_expression_bits ; 37EE БП

; observed · Store A4 at $45 then add $18
save_expression_index:
    ADD A4                    ; 37F0 +А
    ST [device_code]          ; 37F1 ↑Я
    ADDI $18                  ; 37F3 +С
    JMP repeat_push_byte      ; 37F5 БП

; Observed from $37C8. See a-diagnostic-5.
select_colon_byte:
    ADDI $0B                  ; 37F7 +С

; Observed from $37C8. See a-diagnostic-5.
select_slash_byte:
    ADDI $2F                  ; 37F9 +С
    ST [current_byte]         ; 37FB ↑Я
    JMP route_expression_result ; 37FD БП
    .byte $38                 ; 37FF unclassified

; Focus · Stack bytes · Follow the A4 test and the byte push.
.org $3800

; The high nibble C selects this handler via $2919 and $29D2.
; Contract · ACC zero. A4 is the low nibble of the execution code. For $C2 read the binary count at pointer two into $48, advance two and push marker $17. Every other digit enters $380E with A4 unchanged. Continue in the expression evaluator.
decode_class_c_record:
    ADD execution_class       ; 3800 +А
    XORI $02                  ; 3801 ДС
    BNW1 dispatch_tagged_selector ; 3803 УП0
; In DIMENSION X(2)=2*3. the asterisk becomes $C2 and the following
; byte is $02. Multiplication uses a different code, $2A.
    CALL consume_first_field_byte ; 3805 ПВ · repeat-two
    ADDI repeat_initial_value ; 3807 +С · repeat-two

expressions_push_byte:
    CALL push_byte            ; 3809 ПВ

route_expression_mode:
    DISPATCH $29              ; 380B ПК
    .byte lo(list_execution_code) ; 380D dispatch offset
; Entry · Mark A4 with bit four at $47. Subtract ten from the original low digit. $CA–CF select the six offsets at $3818. Smaller digits index the code of this very reader. $C2 cannot reach this entry from $3803. DISPATCH clears ACC.
dispatch_tagged_selector:
    ADD A4                    ; 380E +А · $C0 reads $B4 → $38B4
    ORI $10                   ; 380F ∨ · scan-wrap reads $22 through $3816
    ST [current_byte]         ; 3811 ↑Я · $C3 reads $25, $C4 reads $47
    ADD A4                    ; 3813 +А · $C5 reads $B4 → $38B4
    ADDI $F6                  ; 3814 +С · $C6 reads $23, $C7 reads $F6
; In scan-wrap the low digit of $C1 is one. Adding $F6 gives
; $F7. The low byte $18 + $F7 wraps to $0F in the same page.
    DISPATCH $38              ; 3816 ПК · $C8 reads $30 here, $C9 reads $38 at $3817
    .byte lo(push_before_operation) ; 3818 dispatch offset from $3816
    .byte lo(begin_push_pair_with_6b) ; 3819 dispatch offset from $3816
    .byte lo(begin_push_pair_with_6b) ; 381A dispatch offset
    .byte lo(dispatch_expression_page) ; 381B dispatch offset
    .byte lo(begin_push_current_byte) ; 381C dispatch offset
    .byte lo(expressions_push_pointer_two) ; 381D dispatch offset

; Contract · Save pointer two before copying its advanced position.
begin_push_pair_with_6b:
    CALL push_pair_with_6b    ; 381E ПВ
    CALL copy_pointer_two_to_four ; 3820 ПВ
    CALL advance_pointer_two_twice ; 3822 ПВ
    ADDI $34                  ; 3824 +С
    CALL store_pair_indirect  ; 3826 ПВ · tag+7 points at lower/extent pairs in a-array-order
    ADD [control_flags]       ; 3828 +Я
    CALL push_byte            ; 382A ПВ

; Observed from $3816. See a-diagnostic-5.
push_before_operation:
    CALL push_current_byte    ; 382C ПВ
    ADDK 1                    ; 382E +К

; Contract · Bias the operand action by three before indexing page $35.
add_3_via_ladder:
    ADDK 1                    ; 382F +К

; Dispatch $397A index $0C
select_pair_push:
    ADDK 1                    ; 3830 +К

; Contract · Bias the operand action by one before indexing page $35.
advance_operand_selector:
    ADDK 1                    ; 3831 +К

; observed · Dispatch to expression handlers on page $35
dispatch_expression_page:
    DISPATCH $35              ; 3832 ПК
    .byte lo(save_reference_context) ; 3834 dispatch offset
    .byte lo(push_expression_marker) ; 3835 dispatch offset
    .byte lo(announce_program_stop) ; 3836 dispatch offset
    .byte lo(push_call_workspace) ; 3837 dispatch offset
; Entry · $C9 reaches the last offset of $3832 as an instruction. A4 is nine and the RAM page is zero. Clear the high digit at $0009 before checking the operation flag. As data $EC selects push_reference_marker.
clear_high_digit_before_flag:
    ST.H [A4]                 ; 3838 ↑С(А) · 4 → $35EC

; Observed from $397A. See a-control-8.
check_operation_flag:
    ADD [expression_flags]    ; 3839 +Я
    SUBK 1                    ; 383B −К
    BW2 begin_push_current_byte ; 383C УП2
    DISPATCH $23              ; 383E ПК
    .byte lo(append_stack_pair) ; 3840 dispatch offset from $383E

; Contract · Append the field before stacking the current byte and marker $0E.
begin_append_field_byte:
    CALL append_field_byte    ; 3841 ПВ

; Contract · Stack the current byte followed by marker $0E.
begin_push_current_byte:
    CALL push_current_byte    ; 3843 ПВ

push_byte_with_0e:
    ADDI $0E                  ; 3845 +С
    CALL push_byte            ; 3847 ПВ

route_expression_sign:
    DISPATCH $35              ; 3849 ПК
    .byte lo(set_expression_sign_flag) ; 384B dispatch offset

; Contract · With ACC zero save A4 in $34, form the precedence index $30 OR A4 at $47 and dispatch with continuation one. Thus $D4 (END) reads $3934 and $DD (ALGOL assignment) reads $393D. Both retain the original digit for $397A.
tag_operand_class:
    ADD A4                    ; 384C +А
    ST [evaluation_selector]  ; 384D ↑Я
    ADD A4                    ; 384F +А
    ORI $30                   ; 3850 ∨
    ST [current_byte]         ; 3852 ↑Я
    DISPATCH $39              ; 3854 ПК
    .byte lo(begin_priority_lookup) ; 3856 dispatch offset

; Dispatch $397A index $03
; Contract · Enter with ACC zero. For a nonzero expression mode
;   push at once via $3869. In mode zero compare $42 with one.
;   For an accepted FOR advance pointer two by three. Otherwise
;   adjust the stack through $32A0 and resume via $3863. Both
;   branches use the no-borrow flag from subtracting one.
check_workspace_before_push:
    ADD [expression_mode]     ; 3857 +Я
    SUBK 1                    ; 3859 −К
    BW2 dispatch_operand_push    ; 385A УП2
    ADD [continue_loop]       ; 385C +Я
    SUBK 1                    ; 385E −К
    BW2 .advance_pointer      ; 385F УП2
    CALL begin_advance_stack_pointer ; 3861 ПВ
    JMP route_expression_mode ; 3863 БП

.advance_pointer:
    ADDI $23                  ; 3865 +С
    CALL advance_pointer_by_digit ; 3867 ПВ

; Contract · Dispatch to the page $35 operand stack handler.
dispatch_operand_push:
    DISPATCH $35              ; 3869 ПК
    .byte lo(push_and_route_operand) ; 386B dispatch offset

; The $34 priority is zero. In implicit-algol, $39D1 took $39D4
; for marker $21, then popped a pair. In implicit-function, $39DB
; discarded $28. Restoring priority one now exposes the return at
; $3A00. Main-program END sees $20 instead and stops via $3D00.
; Contract · After the END marker has reduced a block, inspect $38 with ACC zero. ALGOL resumes via $380B. FORTRAN takes $3874 to the RETURN continuation at $3598. No stack or workspace store in this test.
finish_block_or_subprogram:
    ADD [language_mode]       ; 386C +Я
    XORI $00                  ; 386E ДС
    BW1 route_expression_mode ; 3870 УП1
    DISPATCH $35              ; 3872 ПК · implicit-function
    .byte lo(resume_at_priority_one) ; 3874 dispatch offset from $3872

; Observed from $397A. See a-and-0.
append_next_field_byte:
    CALL append_field_byte    ; 3875 ПВ
    JMP dispatch_operand_push    ; 3877 БП

; Entry · Offset $3987. Recover the previous byte in $3B. Test
;   the Boolean at $42 with XORI and let the branch clear ACC.
;   Zero takes the saved jump through $3869. A true condition
;   skips its three bytes via $36DA. Compare p12-pause-class and
;   p12-pause-reverse. Advance pointer zero and retreat three via A0 and A7.
select_conditional_arm:
    CALL advance_stack_pointer ; 3879 ПВ
    CALL read_previous_byte   ; 387B ПВ
    ST [expression_flag_b]    ; 387D ↑Я
    ADD [boolean_value]       ; 387F +Я
    XORI $00                  ; 3881 ДС
    BW1 dispatch_operand_push    ; 3883 УП1
    DISPATCH $36              ; 3885 ПК
    .byte lo(advance_pointer_two_by_three) ; 3887 dispatch offset from $3885

; Contract · Set flag B to $80 before appending the pointer.
set_expression_flag_b:
    ADDI $80                  ; 3888 +С
    ST [expression_flag_b]    ; 388A ↑Я
    CALL append_pointer_seven ; 388C ПВ
    DISPATCH $35              ; 388E ПК
    .byte lo(save_control_and_class) ; 3890 dispatch offset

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
    .byte lo(dispatch_operand_push) ; 389D dispatch offset
    .byte lo(set_device_code) ; 389E dispatch offset
    .byte lo(dispatch_operand_push) ; 389F dispatch offset
    .byte lo(set_device_code) ; 38A0 dispatch offset
    .byte lo(evaluate_true_literal) ; 38A1 dispatch offset · TRUE
    .byte lo(dispatch_operand_push) ; 38A2 dispatch offset
    .byte lo(save_boolean_literal) ; 38A3 dispatch offset · FALSE
    .byte lo(begin_explicit_return) ; 38A4 dispatch offset from $3897
    .byte lo(route_expression_mode) ; 38A5 dispatch offset from $3897
    .byte lo(advance_operand_selector) ; 38A6 dispatch offset
    .byte lo(route_expression_mode) ; 38A7 dispatch offset from $3897
    .byte lo(route_expression_mode) ; 38A8 dispatch offset from $3897

; Contract · Set the high bit of expression_mode and continue through the shared dispatch.
set_expression_mode_high_bit:
    ADDI $80                  ; 38A9 +С
    ST [expression_mode]      ; 38AB ↑Я
    JMP dispatch_operand_push    ; 38AD БП

; Contract · Preserve pointer two before stacking marker $16.
expressions_push_pointer_two:
    CALL push_pointer_two     ; 38AF ПВ · save $00C9 for the outer FOR in a-flow-list
    ADDI $16                  ; 38B1 +С
    JMP expressions_push_byte ; 38B3 БП
; Entry · $C0 and $C5 select $B4 at $3816. The JMP operand supplies $09 and the ADD below supplies $24. Bank one makes the destination clear_registers_in_class_table. Save $38B6 on the stack. No return observed.
.overlap $38B4
    CALL13 $0924              ; 38B4 ПВ · call_through_jump_operand

; Dispatch $3897 index $03
test_workspace_for_operand:
    ADD [expression_mode]     ; 38B5 +Я · also the low byte of CALL at $38B4
    SUBK 1                    ; 38B7 −К
    BW2 route_expression_mode ; 38B8 УП2
    ADD [expression_flag_b]   ; 38BA +Я
    CALL append_byte          ; 38BC ПВ
    ADDI $28                  ; 38BE +С
    CALL push_byte            ; 38C0 ПВ
    JMP push_byte_with_0e     ; 38C2 БП

; Contract · Save A4 as the device code and push the opening-parenthesis marker.
set_device_code:
    ADD A4                    ; 38C4 +А
    ST [device_code]          ; 38C5 ↑Я
    ADDI $28                  ; 38C7 +С
    CALL push_byte            ; 38C9 ПВ
    CALL push_current_byte    ; 38CB ПВ

; Dispatch $3C93 index $00
prepare_line_output:
    CALL check_numeric_output_mode ; 38CD ПВ
    BANK                      ; 38CF УСП
    CALL send_line_ending     ; 38D0 ПВ
    ST B0                     ; 38D2 ↑В

; Contract · Store ACC as flag A before routing the expression sign.
store_expression_flag_a:
    ST [expression_flag_a]    ; 38D3 ↑Я
    JMP route_expression_sign ; 38D5 БП

; Entry · TRUE. Index eight at $3897 leaves ACC zero. Increment
;   once and fall through to the store shared with FALSE.
evaluate_true_literal:
    ADDK 1                    ; 38D7 +К

; Entry · FALSE comes directly from $38A3 with zero. Save the
;   value in $42 and class $20 in $3C on page zero. The second
;   store clears ACC. Resume at $380B. See also $3D22 for computed
;   results and $3F80 for the one-byte assignment.
save_boolean_literal:
    ST [boolean_value]        ; 38D8 ↑Я
    ADDI $20                  ; 38DA +С
    ST [expression_bit_five]  ; 38DC ↑Я
    JMP route_expression_mode ; 38DE БП

; Entry · An explicit FORTRAN RETURN advances pointer two, rewinds six and restores the block. Priority zero removes marker $28. Selector five at $395F reaches $3999 directly. Both RETURN and END rejoin at $3598.
begin_explicit_return:
    CALL advance_pointer_two  ; 38E0 ПВ
    ADDI pointer_6_high       ; 38E2 +С
    CALL rewind_indirect_pointer ; 38E4 ПВ
    CALL restore_block_context ; 38E6 ПВ
    ST [token_priority]       ; 38E8 ↑Я
    DISPATCH $39              ; 38EA ПК
    .byte lo(schedule_explicit_return) ; 38EC dispatch offset from $38EA

; The word at pointer seven normally holds the end saved by $3698.
; edit-cross reaches L without executing its BEGIN. The link still
; points to itself at $00F3. Reading backwards treats the two preceding
; program bytes $01 $8B as a saved stack pointer. The writes through
; pointer three at $388C and $355E then overwrite the program.
; Contract · Enter with ACC zero. Read the word at pointer seven into pointer three. Leave seven unchanged. Fetch the preceding word backwards into pointer zero. Advance three by two to undo the retreat. A0–A2, A7 and B0 are scratch. Return with ACC and page zero. The $375A caller uses both restored pointers.
restore_block_context:
    ADDI $37                  ; 38ED +С
    CALL rewind_indirect_pointer ; 38EF ПВ
    ADDI $67                  ; 38F1 +С
    CALL read_pair_backwards  ; 38F3 ПВ
    ADDI $32                  ; 38F5 +С
    CALL advance_pointer_by_digit ; 38F7 ПВ
    RET                       ; 38F9 ВВ

; observed · FORTRAN and ALGOL division probes
divide_path:
    CALL unwind_control_flags ; 38FA ПВ
; COMMON calls directly here. The division entry first reads the previous operand.
swap_for_next_operand:
    BANK                      ; 38FC УСП
    CALL exchange_decimal_operands ; 38FD ПВ
    RET                       ; 38FF ВВ

; Focus · Expression selector · Follow the shared increment ladder to dispatch.
.org $3900
    .byte $01                 ; 3900 lookup via $3957
    .byte $0C, $0C, $0C       ; 3901 lookup
    .byte $0C, $01, $01       ; 3904 lookup via $3957
    .byte $01                 ; 3907 lookup
    .byte 12                  ; 3908 lookup · statement function, marker $08
    .byte $01, $0B, $01, $01  ; 3909 lookup
    .byte $0A                 ; 390D lookup via $3957
; Operator priority · $394D reads the input, $3957 the stack. Division uses selector $0F.
.scope
.equ sum_priority, 9
.equ product_priority, 10
    .byte $01, product_priority, $01, $01 ; 390E lookup
    .byte $01                 ; 3912 lookup via $3957
    .byte $01                 ; 3913 lookup
    .byte $01, $02            ; 3914 lookup via $3957
    .byte $02                 ; 3916 lookup
    .byte 1                   ; 3917 lookup · repeated initializer, marker $17
    .byte $00                 ; 3918 lookup
    .byte $00, $00, $00       ; 3919 lookup via $3957
    .byte $01, $00, $00, $00, $00, $00, $01 ; 391C lookup
    .byte $08                 ; 3923 lookup via $394D,$3957
    .byte $01, $01, $01, $01 ; 3924 lookup
    .byte $00, $01 ; 3928 lookup parentheses
    .byte product_priority, sum_priority ; 392A lookup * +
    .byte $08, sum_priority ; 392C lookup comma and minus
.endscope
    .byte $08, $08            ; 392E lookup via $394D,$3957
    .byte $01, $01            ; 3930 lookup
    .byte $01                 ; 3932 lookup via $394D,$3957
    .byte $01, $00            ; 3933 lookup
; Entry · Stacking $80 in operand-name selects priority $6C at
;   $3980 and class eight. $39A7 redirects execution here, with
;   bank one and ACC zero. The two priorities form a CALL.
call_through_priorities:
    CALL read_changed_reference ; 3935 ПВ · priorities 3, 4 via $394D,$3957
    .byte $05, $06, $07, $01, $01 ; 3937 priorities
    .byte $08, $02, $08       ; 393C lookup
    .byte $00                 ; 393F lookup · $DF → incoming priority zero at $394D

; Entry · With ACC zero, add five in all. After reducing the stack, resume the explicit RETURN through $3966.
schedule_explicit_return:
    ADDK 1                    ; 3940 +К

; Contract · With ACC zero, add four in all. After reducing the stack, use the saved digit at $34 to select a page $37 action via $398A.
schedule_evaluation_action:
    ADDK 1                    ; 3941 +К

; Entry · With ACC zero, add three in all. Continuation three saves operand pointers via $3975.
schedule_operand_save:
    ADDK 1                    ; 3942 +К

; Contract · Store ACC + 2 at $4D and pop the stack to compare priorities. Zero selects the execution-mode check at $3972 when the stack has lower priority.
schedule_execution_resume:
    ADDK 2                    ; 3943 +К
    ST [expression_selector]  ; 3944 ↑Я
    JMP compare_operator_precedence ; 3946 БП

; Contract · Supply continuation one with zero ACC and fetch the incoming priority.
begin_priority_lookup:
    ADDK 1                    ; 3948 +К

; Dispatch $3592 index $00
; Dispatch $37BF index $00
; Contract · Save ACC in $4D as the continuation. Index page $39 by $47 and store its priority at $43, then compare the top of stack. The preceding entry adds one to the continuation.
translate_expression_token:
    ST [expression_selector]  ; 3949 ↑Я
    ADD [current_byte]        ; 394B +Я
    TABLE                     ; 394D ТАБ
    ST [token_priority]       ; 394E ↑Я

; inferred · Use the stack byte as a table index and compare the result to expression_state before operator dispatch.
; Contract · Pop one byte from the descending stack into A5. Compare its priority at $3900 + A5 with the incoming priority $43 in A6. W2 means equal or greater. Dispatch by A5.high on that path. Otherwise restore the stack pointer before continuing at $395D.
compare_operator_precedence:
.scope
.reg stacked_operator, A5
.reg incoming_priority, A6
    CALL pop_stack_byte       ; 3950 ПВ
; Entry · A stacked $99 selects the low address byte of this CALL.
;   Negate A2.low in an empty ACC and reuse the result as an operator
;   without another pop. The preceding copy leaves A2 = $04 or $E6
;   so TABLE below reads $39FC or $39FA. Both select class fifteen.
.overlap $3951
    SUB.L A2                  ; 3951 −МА · negate_copy_offset
    ST stacked_operator       ; 3952 ↑А
    ADD [token_priority]      ; 3953 +Я
    ST incoming_priority      ; 3955 ↑А
    ADD stacked_operator      ; 3956 +А
    TABLE                     ; 3957 ТАБ
    SUB incoming_priority     ; 3958 −А
; A tie takes the stacked path too. A lower stack priority restores the pointer at $395B.
    BW2 route_stacked_operator_class ; 3959 УП2

; Contract · Undo one pop by decrementing pointer zero. The byte is still in RAM. A lower stack priority falls through here. With two assignments of equal priority, $3BFD reaches this same entry. Both dispatch through the pending $4D continuation.
restore_stacked_operator:
    CALL retreat_stack_pointer ; 395B ПВ

; Contract · Resume the continuation selected before the precedence comparison.
dispatch_expression_selector:
    ADD [expression_selector] ; 395D +Я
    DISPATCH $39              ; 395F ПК
.endscope
    .byte lo(prepare_current_token) ; 3961 dispatch offset
    .byte lo(dispatch_saved_operand_class) ; 3962 dispatch offset
    .byte lo(resume_numeric_execution) ; 3963 dispatch offset
    .byte lo(route_stack_operation) ; 3964 dispatch offset from $395F
    .byte lo(dispatch_evaluation_selector) ; 3965 dispatch offset
    .byte lo(complete_explicit_return) ; 3966 dispatch offset from $395F

; Dispatch $395F index $00
prepare_current_token:
    CALL begin_copy_first_digit_group ; 3967 ПВ
    ADD [current_byte]        ; 3969 +Я
    XORI $3A                  ; 396B ДС
    BNW1 resume_numeric_execution ; 396D УП0
    DISPATCH $35              ; 396F ПК
    .byte lo(push_reference_marker) ; 3971 dispatch offset from $396F

; Contract · Continue at the numeric execution mode check on page $29.
resume_numeric_execution:
    DISPATCH $29              ; 3972 ПК
    .byte lo(list_execution_code) ; 3974 dispatch offset

; Observed from $395F. See triangle.
route_stack_operation:
    DISPATCH $37              ; 3975 ПК
    .byte lo(save_operand_pointers) ; 3977 dispatch offset from $3975

; Dispatch $395F index $01
; Contract · Continuation one uses the low selector saved at $384D. With ACC zero, read $397C plus $34. END uses slot four, assignment slot thirteen. The example in chain-two visits slot thirteen twice before either store.
dispatch_saved_operand_class:
    ADD [evaluation_selector] ; 3978 +Я
    DISPATCH $38              ; 397A ПК
    .byte lo(begin_append_field_byte) ; 397C dispatch offset
    .byte lo(begin_append_field_byte) ; 397D dispatch offset
    .byte lo(check_operation_flag) ; 397E dispatch offset from $397A
    .byte lo(check_workspace_before_push) ; 397F dispatch offset
    .byte lo(finish_block_or_subprogram) ; 3980 dispatch offset
    .byte lo(append_next_field_byte) ; 3981 dispatch offset from $397A
    .byte lo(append_next_field_byte) ; 3982 dispatch offset from $397A
    .byte lo(append_next_field_byte) ; 3983 dispatch offset from $397A
    .byte lo(append_next_field_byte) ; 3984 dispatch offset from $397A
    .byte lo(dispatch_operand_push) ; 3985 dispatch offset from $397A
    .byte lo(route_expression_mode) ; 3986 dispatch offset from $397A
    .byte lo(select_conditional_arm) ; 3987 dispatch offset from $397A
    .byte lo(select_pair_push) ; 3988 dispatch offset
    .byte lo(set_expression_flag_b) ; 3989 dispatch offset

; Contract · Use the saved evaluation selector to choose a page $37 handler.
dispatch_evaluation_selector:
    ADD [evaluation_selector] ; 398A +Я · $397A also reads this opcode as $24 → $3824
    DISPATCH $37              ; 398C ПК
    .byte lo(test_six_before_dispatch) ; 398E dispatch offset
    .byte lo(copy_b2_and_check_workspace) ; 398F dispatch offset
    .byte lo(check_expression_flags) ; 3990 dispatch offset from $398C
    .byte lo(route_field_append) ; 3991 dispatch offset
    .byte lo(copy_first_operand_group) ; 3992 dispatch offset from $398C
    .byte lo(route_expression_comparison) ; 3993 dispatch offset
    .byte lo(pop_and_resume_evaluation) ; 3994 dispatch offset
    .byte lo(begin_read_pair_backwards_with_6b) ; 3995 dispatch offset
    .byte lo(check_sign_before_advance) ; 3996 dispatch offset from $398C
    .byte lo(advance_and_check_exponent) ; 3997 dispatch offset from $398C
    .byte $38                 ; 3998 unclassified

; Entry · After explicit RETURN has removed the marker, select priority one and execution continuation two through $3598. Compare implicit-function at $3872.
complete_explicit_return:
    DISPATCH $35              ; 3999 ПК
    .byte lo(resume_at_priority_one) ; 399B dispatch offset from $3999

route_stacked_operator_class:
    ADD.H A5                  ; 399C +СА
    DISPATCH $39              ; 399D ПК
    .byte lo(decode_low_operator_digit) ; 399F dispatch offset
    .byte lo(decode_low_operand_digit) ; 39A0 dispatch offset
    .byte lo(check_closing_marker) ; 39A1 dispatch offset
    .byte lo(route_stacked_operator_digit) ; 39A2 dispatch offset

; Dispatch $399D index $00
decode_low_operator_digit:
    ADD.L A5                  ; 39A3 +МА
    DISPATCH $3A              ; 39A4 ПК
    .byte lo(restore_stacked_mode) ; 39A6 dispatch offset from $39A4
    .byte lo(restore_expression_flag_a) ; 39A7 or $3935 via $399D
    .byte lo(load_scalar_unless_target) ; 39A8 or $3951 via $399D
    .byte lo(add_2_via_ladder) ; 39A9 dispatch offset
    .byte lo(enter_declared_body) ; 39AA dispatch offset from $39A4
    .byte lo(enter_declared_body) ; 39AB dispatch offset from $39A4
    .byte lo(advance_result_selector) ; 39AC dispatch offset from $39A4
    .byte lo(route_pointer_retreat) ; 39AD dispatch offset
    .byte lo(enter_declared_body) ; 39AE dispatch offset · statement-id
    .byte lo(check_subscript_bounds) ; 39AF dispatch offset
    .byte lo(choose_power_algorithm) ; 39B0 dispatch offset
    .byte lo(reset_expression_control) ; 39B1 dispatch offset
    .byte lo(route_expression_test) ; 39B2 dispatch offset
    .byte lo(negate_result_sign) ; 39B3 dispatch offset from $39A4
    .byte lo(finish_percent_output) ; 39B4 dispatch offset
    .byte lo(begin_divide_path) ; 39B5 dispatch offset

; Dispatch $399D index $01
decode_low_operand_digit:
    ADD.L A5                  ; 39B6 +МА
    DISPATCH $3C              ; 39B7 ПК
    .byte lo(store_single_initializer) ; 39B9 dispatch offset
    .byte lo(check_workspace_before_decode) ; 39BA dispatch offset
    .byte lo(begin_retreat_pointer_three_by_two) ; 39BB dispatch offset from $39B7
    .byte lo(compare_bf_with_94) ; 39BC dispatch offset
    .byte lo(prepare_explicit_do_step) ; 39BD dispatch offset from $39B7
    .byte lo(push_indirect_operand) ; 39BE dispatch offset from $39B7
    .byte lo(begin_push_pointer_two) ; 39BF dispatch offset
    .byte lo(store_repeated_initializer) ; 39C0 dispatch offset · repeat-two
    .byte lo(initialize_format_scan) ; 39C1 dispatch offset
    .byte lo(bind_formal_address) ; 39C2 dispatch offset from $39B7
    .byte lo(route_fortran_expression) ; 39C3 dispatch offset from $39B7
    .byte lo(fetch_pair_66_into_control_flags) ; 39C4 dispatch offset from $39B7
    .byte lo(advance_fortran_selector) ; 39C5 dispatch offset
    .byte lo(select_fortran_stack_action) ; 39C6 dispatch offset
    .byte lo(adjust_expression_workspace) ; 39C7 dispatch offset
    .byte lo(test_expression_flags) ; 39C8 dispatch offset

; Contract · Compare the stacked selector with $29 before dispatching its low digit.
check_closing_marker:
    ADDI $29                  ; 39C9 +С
    SUB A5                    ; 39CB −А
    BW2 .dispatch_operator_digit ; 39CC УП2
    CALL unwind_control_flags ; 39CE ПВ

.dispatch_operator_digit:
    ADD.L A5                  ; 39D0 +МА
    DISPATCH $3D              ; 39D1 ПК
    .byte $00                 ; 39D3 dispatch offset via $39D1
    .byte lo(restore_workspace_end) ; 39D4 dispatch offset
    .byte lo(save_expression_cursor) ; 39D5 dispatch offset
    .byte lo(evaluate_not_equal) ; 39D6 #
    .byte lo(read_named_fields) ; 39D7 READ
    .byte lo(read_named_fields) ; 39D8 ВВОД
    .byte lo(start_formatted_output) ; 39D9 dispatch offset
    .byte lo(select_output_source) ; 39DA dispatch offset
    .byte lo(route_expression_selection) ; 39DB dispatch offset
    .byte lo(route_pair_and_control) ; 39DC dispatch offset
    .byte lo(translator_multiply_path) ; 39DD multiply
    .byte lo(translator_arithmetic_common) ; 39DE add
    .byte lo(evaluate_less_or_equal) ; 39DF ≤
    .byte lo(subtract_right_operand) ; 39E0 subtract
    .byte lo(evaluate_greater_or_equal) ; 39E1 ≥
    .byte lo(evaluate_equal)  ; 39E2 =

; Contract · The low nibble of the stacked selector chooses a page $3D action.
route_stacked_operator_digit:
    ADD.L A5                  ; 39E3 +МА
    DISPATCH $3D              ; 39E4 ПК
    .byte lo(save_sign_and_resume_translation) ; 39E6 dispatch offset
    .byte lo(compare_for_counter) ; 39E7 dispatch offset
    .byte lo(route_translation_precedence) ; 39E8 dispatch offset from $39E4
    .byte lo(test_expression_mode_one) ; 39E9 dispatch offset
    .byte lo(route_translation_precedence) ; 39EA possible offset for $39E4
    .byte lo(fetch_before_parity_test) ; 39EB dispatch offset from $39E4
    .byte lo(test_previous_flag_one) ; 39EC dispatch offset from $39E4
    .byte lo(compare_previous_flag) ; 39ED dispatch offset from $39E4
    .byte lo(route_previous_flag) ; 39EE dispatch offset from $39E4
    .byte lo(isolate_expression_parity) ; 39EF dispatch offset from $39E4
    .byte lo(advance_translation_selector) ; 39F0 dispatch offset from $39E4
    .byte lo(route_translation_result) ; 39F1 dispatch offset from $39E4
    .byte lo(evaluate_less_than) ; 39F2 <
    .byte lo(route_assignment) ; 39F3 dispatch offset
    .byte lo(evaluate_greater_than) ; 39F4 >

; Contract · Read the long operand with a two-unit bias and copy the second digit group.
copy_long_operand:
    ADDK 2                    ; 39F5 +К
    CALL load_second_operand  ; 39F6 ПВ
    CALL copy_second_digit_group ; 39F8 ПВ
    RET                       ; 39FA ВВ

; Contract · Recover the preceding flags before reading the second digit group.
unwind_control_flags:
    CALL restore_control_flags ; 39FB ПВ
    CALL read_second_group_prefix ; 39FD ПВ
; In a-expressions-variables the * reduction has C in $0F…08 and D
; in $07…00. The next + restores B to the second group. Use A5 and
; the cursor to distinguish these reads from a dimension calculation.
    RET                       ; 39FF ВВ

; Focus · Stack pointer · Trace the copied byte into the expression-state tests.
.org $3A00

; Observed from $39A4. See a-reference.
; Entry · ACC zero. Recover mode, pointer two, the selector in A5, pointer three and the saved expression flag from the descending stack. Retreat the restored pointer two before testing the selector. Eight returns a statement function, four reloads the operand, and other selectors join at $3A23.
restore_stacked_mode:
    CALL pop_stack_byte       ; 3A00 ПВ
    ST [expression_mode]      ; 3A02 ↑Я
    ADDI $6A                  ; 3A04 +С
    CALL pop_pair             ; 3A06 ПВ
; The caller saved one byte past the delimiter. After retreat the
; main cursor reads the delimiter again. See a-computation-nested.
    CALL retreat_pointer_two  ; 3A08 ПВ
    CALL pop_stack_byte       ; 3A0A ПВ
    ST restored_selector      ; 3A0C ↑А
    ADDI $6C                  ; 3A0D +С
    CALL pop_pair             ; 3A0F ПВ · rt-values releases both copies. The links remain.
    CALL pop_stack_byte       ; 3A11 ПВ
    ST [expression_flag_a]    ; 3A13 ↑Я
    CALL restore_flags_and_pointer ; 3A15 ПВ
; The saved selector survives the calls at $3A0F–15. A statement
; function returns through $3A2E, skipping the operand reload at $3A21.
    ADD restored_selector     ; 3A17 +А
    XORI statement_function_tag ; 3A18 ДС
    BW1 finish_statement_function ; 3A1A УП1
    ADD restored_selector     ; 3A1C +А
    XORI function_class       ; 3A1D ДС
    BNW1 emit_numeric_delimiter ; 3A1F УП0
    CALL load_typed_value     ; 3A21 ПВ

emit_numeric_delimiter:
    CALL check_numeric_output_mode ; 3A23 ПВ
save_result_context:
    ST [expression_flag_b]    ; 3A25 ↑Я
    ADDI $3E                  ; 3A27 +С

output_and_resume_execution:
    CALL emit_doubled_marker  ; 3A29 ПВ
    DISPATCH $29              ; 3A2B ПК
    .byte lo(list_execution_code) ; 3A2D dispatch offset from $3A2B

; Entry · After restoring selector eight, apply any conversion required by the caller. Set $33 to one. The store clears ACC, so $3A25 clears $3B. Continue with $3E via the shared result path. statement-twice uses this exit twice.
finish_statement_function:
    CALL apply_pending_conversion ; 3A2E ПВ · statement-id
    ADDK 1                    ; 3A30 +К
    ST [evaluation_flag]      ; 3A31 ↑Я
    JMP save_result_context   ; 3A33 БП

; Contract · Pop the saved expression flag A before restoring the rest of the frame.
restore_expression_flag_a:
    CALL pop_stack_byte       ; 3A35 ПВ
    ST [expression_flag_a]    ; 3A37 ↑Я
    CALL unpack_expression_flags ; 3A39 ПВ
    ST [expression_flag_b]    ; 3A3B ↑Я
    ADD [selector_count]      ; 3A3D +Я
    ST A6                     ; 3A3F ↑А
    ADDI $0B                  ; 3A40 +С
    SUB A6                    ; 3A42 −А
    BW2 check_result_digit_bound ; 3A43 УП2
    BANK                      ; 3A45 УСП
    CALL dispatch_by_biased_a6 ; 3A46 ПВ

; observed · Dispatch to page $39
; Contract · Use ACC to select a page $39 expression action. The first slot compares precedence at $3950.
dispatch_expression_state:
    DISPATCH $39              ; 3A48 ПК
    .byte lo(compare_operator_precedence) ; 3A4A dispatch offset

check_result_digit_bound:
    ADD A6                    ; 3A4B +А

check_expression_digit_limit:
    BANK                      ; 3A4C УСП
    CALL select_decimal_operation ; 3A4D ПВ
    JMP dispatch_expression_state ; 3A4F БП

; Dispatch $39A4 index $02
; Contract · A scalar before an assignment is a destination. With priority two, preserve its address and skip the value read. Other priorities call $32BD, where a leading $FF reports 0102. Both resume the comparison at $3950.
load_scalar_unless_target:
    ADD [token_priority]      ; 3A51 +Я
    XORI assignment_priority  ; 3A53 ДС
    BW1 dispatch_expression_state ; 3A55 УП1
    CALL load_typed_value     ; 3A57 ПВ
    JMP dispatch_expression_state ; 3A59 БП

; Observed from $39A4. See a-reference.
; Entry · Markers four (f-external), five (a-reference) and eight (statement-id) share this entry. Save pointer two in five. Retreat the stack, scan for the declaration and copy its address from four to two. Set $33 to one and resume via $3A29 with $3C. Only eight takes $3A2E on return.
enter_declared_body:
    ADDI $25                  ; 3A5B +С
    CALL copy_pointer         ; 3A5D ПВ
    CALL retreat_stack_pointer ; 3A5F ПВ
    CALL find_declaration_tag ; 3A61 ПВ
    CALL copy_pointer_four_to_two ; 3A63 ПВ
    ADDK 1                    ; 3A65 +К
    ST [evaluation_flag]      ; 3A66 ↑Я
    ADDI $3C                  ; 3A68 +С
    JMP output_and_resume_execution ; 3A6A БП

; Contract · Route to the page $3C pointer-retreat path.
route_pointer_retreat:
    DISPATCH $3C              ; 3A6C ПК
    .byte lo(begin_retreat_pointer_three_by_two) ; 3A6E dispatch offset

; Dispatch $39A4 index $09
; For X(i), compare i − lower with zero, then i − lower + 1
; with the upper value stored in the following record. In repeat-common
; the first difference is two and the second is 3 − 2. A positive
; result reaches $3A89. See also common-row for a negative first result.
; At entry the index is in descending pairs from $07 with header $22.
; Pointer seven may still address the index variable until $3A71.
; Contract · Restore pointer seven, read the first bound and check the sign of the difference at $34C4. Save the adjusted index, then check the next bound. Negative or zero at $3A82–87 restores B2. A positive difference reports 0105 and copies the cleared value. Resume at $3A48.
check_subscript_bounds:
    ST [control_flags]        ; 3A6F ↑Я
    CALL pop_pointer_seven    ; 3A71 ПВ
    CALL bias_precision_index ; 3A73 ПВ
    CALL check_arithmetic_sign ; 3A75 ПВ
    CALL copy_to_decimal_workspace ; 3A77 ПВ
    BANK                      ; 3A79 УСП
    CALL save_b0_and_reset_page ; 3A7A ПВ
    CALL copy_pointer_with_78 ; 3A7C ПВ
    CALL subtract_second_group ; 3A7E ПВ
    CALL invert_sign_mask     ; 3A80 ПВ
    BW1 .restore_execution_b2 ; 3A82 УП1
    BANK                      ; 3A84 УСП
    CALL check_zero_exponent  ; 3A85 ПВ
    BW1 .restore_execution_b2 ; 3A87 УП1
    CALL report_value_error   ; 3A89 ПВ
    CALL copy_to_decimal_workspace ; 3A8B ПВ
    JMP dispatch_expression_state ; 3A8D БП

.restore_execution_b2:
    CALL restore_execution_b2 ; 3A8F ПВ
    JMP dispatch_expression_state ; 3A91 БП

; Dispatch $39A4 index $0A
; Contract · Load the second operand through $38FA. A real exponent
;   ($3D nonzero) skips the integer tests, using selector fourteen.
;   Otherwise use B3 bit seven for the sign. A nonnegative exponent
;   keeps the base type from $44. A negative one forces a real result
;   except for a FORTRAN integer base, which takes the zero path at
;   $08C7. Store the result mode in $3D before $3AA6. See docs/w2.md.
choose_power_algorithm:
    CALL divide_path          ; 3A93 ПВ
    ADD [expression_bit_four] ; 3A95 +Я
    SUBK 1                    ; 3A97 −К
    BW2 .real_exponent   ; 3A98 УП2
; With settled carry, XORI $80 sets W2 exactly when B3 bit 7 is set.
; Manual §1.6 leaves W2 unspecified. Both engines model the D10 carry sample.
    ADD B3                    ; 3A9A +В
    XORI $80                  ; 3A9B ДС
    BW2 .check_negative_exponent ; 3A9D УП2
    ADD [control_flags]       ; 3A9F +Я
    ANDI $10                  ; 3AA1 ∧

.store_power_mode:
    ST [expression_bit_four]  ; 3AA3 ↑Я
    BANK                      ; 3AA5 УСП
    CALL raise_to_integer_power ; 3AA6 ПВ
    JMP dispatch_expression_state ; 3AA8 БП

.real_exponent:
    ADDI $0E                  ; 3AAA +С
    JMP check_expression_digit_limit ; 3AAC БП

.check_negative_exponent:
    ADD [expression_mode]     ; 3AAE +Я
    SUBK 1                    ; 3AB0 −К
    BW2 .check_fortran_base   ; 3AB1 УП2

.use_real_result:
    ADDI $10                  ; 3AB3 +С
    JMP .store_power_mode     ; 3AB5 БП

.check_fortran_base:
    CALL test_control_bit_four ; 3AB7 ПВ
    BNW1 .use_real_result     ; 3AB9 УП0
; FORTRAN with bit 4 clear bypasses the reciprocal, even for ±1 and 0.
    BANK                      ; 3ABB УСП
    CALL select_page_and_clear_digits ; 3ABC ПВ
    JMP dispatch_expression_state ; 3ABE БП

; Dispatch $39A4 index $0B
reset_expression_control:
    ST [control_flags]        ; 3AC0 ↑Я
    CALL apply_pending_conversion ; 3AC2 ПВ

; observed · Check the mode before resuming translation
finish_percent_output:
    CALL emit_percent_in_mode_two ; 3AC4 ПВ
    JMP dispatch_expression_state ; 3AC6 БП

; Contract · Advance the selector by two before the page $3B dispatch.
add_2_via_ladder:
    ADDK 1                    ; 3AC8 +К

; Observed from $39A4. See a-diagnostic-7.
advance_result_selector:
    ADDK 1                    ; 3AC9 +К

; Dispatch $39A4 index $0C
route_expression_test:
    DISPATCH $3B              ; 3ACA ПК
    .byte lo(bind_actual_argument) ; 3ACC dispatch offset
    .byte lo(select_switch_entry) ; 3ACD dispatch offset from $3ACA
    .byte lo(begin_pop_pointer_four) ; 3ACE dispatch offset

; Observed from $39A4. See a-expr-9.
negate_result_sign:
    ADD B2                    ; 3ACF +В
    XORI $80                  ; 3AD0 ДС
    ST B2                     ; 3AD2 ↑В
    JMP dispatch_expression_state ; 3AD3 БП

; Contract · Divide, then check the fifteen-digit limit across banks.
begin_divide_path:
    CALL divide_path          ; 3AD5 ПВ
    ADDI $0F                  ; 3AD7 +С
    BANK                      ; 3AD9 УСП
    CALL select_decimal_operation ; 3ADA ПВ
    ADD [expression_mode]     ; 3ADC +Я
    XORI $00                  ; 3ADE ДС
    BW1 .use_real_mode        ; 3AE0 УП1
    CALL test_control_bit_four ; 3AE2 ПВ
    BNW1 .use_real_mode       ; 3AE4 УП0
    ADD [expression_bit_four] ; 3AE6 +Я
    SUBK 1                    ; 3AE8 −К
    BW2 .use_real_mode        ; 3AE9 УП2
    BANK                      ; 3AEB УСП
    CALL truncate_fortran_integer ; 3AEC ПВ
    JMP dispatch_expression_state ; 3AEE БП

.use_real_mode:
    ADDI $10                  ; 3AF0 +С
    ST [expression_bit_four]  ; 3AF2 ↑Я
    JMP dispatch_expression_state ; 3AF4 БП
    .byte $38                 ; 3AF6 unclassified

; Contract · Copy the first digit group before consulting the expression flags.
begin_copy_first_digit_group:
    CALL copy_first_digit_group ; 3AF7 ПВ
    ADD [expression_bit_four] ; 3AF9 +Я
    CALL append_byte          ; 3AFB ПВ · rt-edited-178 writes $09AD before 0013.
    CALL push_current_byte    ; 3AFD ПВ
    RET                       ; 3AFF ВВ

; Focus · Expression return · Restore pair four and follow the page $39 dispatch.
.org $3B00

; Contract · Recover pointer four before checking control bit six.
begin_pop_pointer_four:
    CALL pop_pointer_four     ; 3B00 ПВ
    CALL test_control_bit_six ; 3B02 ПВ
    BW1 compare_array_extent  ; 3B04 УП1
    ADDI $74                  ; 3B06 +С
    CALL rewind_indirect_pointer ; 3B08 ПВ

route_scan_precedence:
    DISPATCH $39              ; 3B0A ПК
    .byte lo(compare_operator_precedence) ; 3B0C dispatch offset

; Entry · Copy pointer twelve into thirteen. For a tagged parameter recover the supplied extent at $7E:$7F, add one, and compare with the required extent. An insufficient size reaches $3B39. Otherwise restore the pair and resume precedence handling.
compare_array_extent:
    ADDI (12 << 4) | 13       ; 3B0D +С
    CALL copy_pointer         ; 3B0F ПВ
    CALL test_control_bit_seven ; 3B11 ПВ
    BW1 .store_pair           ; 3B13 УП1
    CALL consume_record_byte  ; 3B15 ПВ · array-parameter
    CALL follow_execution_reference ; 3B17 ПВ · array-parameter
    CALL scan_after_array_link ; 3B19 ПВ · array-parameter
    ADDI $7F                  ; 3B1B +С · array-parameter
    CALL increment_pointer    ; 3B1D ПВ · array-parameter
    ADDI $DC                  ; 3B1F +С · array-parameter
; Compare pointer thirteen (required) with pointer twelve (supplied + 1).
; T(2) with X(2) compares 2 and 3. T(2) with X(1) compares 2 and 2.
; Follow W1 from the last low-byte comparison in these recordings.
; With unequal pages W1 compares only their low digits. In
; revisit-late, $20 minus zero gives ACC $20 and both carries.
; The copy below follows even though these are no longer sizes.
    CALL compare_pointer_order ; 3B21 ПВ · array-parameter
    BNW1 .adjust_result_count ; 3B23 УП0 · array-parameter

.copy_back:
    ADDI (13 << 4) | 12       ; 3B25 +С
    CALL copy_pointer         ; 3B27 ПВ
    JMP route_scan_precedence ; 3B29 БП

.store_pair:
    CALL bind_unassigned_slot ; 3B2B ПВ

.repeat:
    CALL decrement_item_count ; 3B2D ПВ
    ADDI $7E                  ; 3B2F +С
    CALL test_pair_zero       ; 3B31 ПВ
    BW1 .copy_back            ; 3B33 УП1
    CALL append_typed_value   ; 3B35 ПВ
    JMP .repeat               ; 3B37 БП

.adjust_result_count:
    SUBK 1                    ; 3B39 −К · short-argument
    CALL report_adjusted_result ; 3B3A ПВ · short-argument

resume_execution_after_result:
    DISPATCH $28              ; 3B3C ПК · array-constant
    .byte lo(report_and_reset_precision) ; 3B3E dispatch offset from $3B3C

; Entry · SWITCH at $3ACA index one. Pop the list length from pointer three
;   into A3. Reject a set sign or the zero code ($40 with $07 zero). Convert
;   the integer part into $7E:$7F, which also serves as pointer twelve.
;   A nonzero high byte or a low byte above the list length gives 0103.
;   On return from 0013 both bytes are stale. A zero there passes these tests.
select_switch_entry:
    CALL read_previous_byte   ; 3B3F ПВ
    ST switch_length          ; 3B41 ↑А
    CALL invert_sign_mask     ; 3B42 ПВ
    BW1 reject_switch_index ; 3B44 УП1
    CALL check_zero_exponent_code ; 3B46 ПВ
    BW1 reject_switch_index ; 3B48 УП1
    CALL decode_dimension     ; 3B4A ПВ
    ADD [dimension_high]      ; 3B4C +Я
    SUBK 1                    ; 3B4E −К
    BW2 reject_switch_index ; 3B4F УП2
    ADD [dimension_low]       ; 3B51 +Я
    ST entries_left           ; 3B53 ↑А
    ADD switch_length         ; 3B54 +А
    SUB entries_left          ; 3B55 −А
    BW2 restore_switch_list  ; 3B56 УП2

; Entry · Pass $43 to the diagnostic and display the name of the switch.
;   Advance pointer zero by three and resume precedence scanning. In
;   switchafter-carry a second DISPLAY starts at the statement after GO TO.
reject_switch_index:
    ADDI invalid_switch       ; 3B58 +С
    CALL report_with_editor_switch ; 3B5A ПВ
    ADDI $03                  ; 3B5C +С
    CALL advance_pointer_by_digit ; 3B5E ПВ
    JMP route_scan_precedence ; 3B60 БП

; Entry · The word at pointer zero identifies the list. Pop it into two
;   and advance five bytes past the header. A6 still counts references.
restore_switch_list:
    ADDI $6A                  ; 3B62 +С
    CALL pop_pair             ; 3B64 ПВ
    ADDI $25                  ; 3B66 +С
    CALL advance_pointer_by_digit ; 3B68 ПВ

; Entry · Read BF and advance two. W2 skips spelling and punctuation at
;   or above $20. A smaller byte begins an address. Count it once and skip
;   its low byte unless it is the target. SUBK.ST clears ACC, so $3B73 sets
;   W2 only for zero left. A stale zero takes 256 decrements in switchprev-zero.
scan_switch_references:
    CALL begin_load_bf_from_pointer_two ; 3B6A ПВ
    ADD reference_page        ; 3B6C +В
    ADDI $100 - reference_limit ; 3B6D +С
    BW2 scan_switch_references    ; 3B6F УП2
    ADD entries_left          ; 3B71 +А
    SUBK.ST 1                 ; 3B72 −К↑
    SUB entries_left          ; 3B73 −А
    BW2 follow_switch_reference ; 3B74 УП2
    CALL advance_pointer_two  ; 3B76 ПВ
    JMP scan_switch_references    ; 3B78 БП

; Entry · BF holds the page. Copy two to four at the offset byte, then
;   advance two past it. Build six from BF and the byte at four. Follow
;   the label record through $3200, returning to the precedence scan at $3B0A.
follow_switch_reference:
    CALL save_program_position ; 3B7A ПВ
    CALL follow_execution_reference ; 3B7C ПВ
    JMP route_scan_precedence ; 3B7E БП

; Contract · For a named actual ($3A nonzero) preserve six in five and unpack its class. Pop the formal record into four, retreat the stack by two and check for a null pointer. Match a reference through $3B9C or a VALUE through $3BC1. Errors return through $3B3C.
bind_actual_argument:
    ADD [named_actual]        ; 3B80 +Я
    XORI $00                  ; 3B82 ДС
    BW1 .pop_pointer          ; 3B84 УП1
    ADDI (6 << 4) | 5         ; 3B86 +С
    CALL copy_pointer         ; 3B88 ПВ
    CALL unpack_reference_class ; 3B8A ПВ

.pop_pointer:
    CALL check_saved_formal   ; 3B8C ПВ
    ADDI $02                  ; 3B8E +С
    CALL retreat_pointer_by_digit ; 3B90 ПВ
    ADDI $6E                  ; 3B92 +С
    CALL test_pair_zero       ; 3B94 ПВ
    BW1 resume_execution_after_result ; 3B96 УП1

; Entry · Read the definition’s control byte. Clearing bit seven in a
;   КОД heading alone does not force a local copy. Compare bridge-af-byval
;   and bridge-arg-byval before following the actual link to $3C96.
.select_passing_mode:
    CALL test_control_bit_seven ; 3B98 ПВ
    BW1 .check_argument       ; 3B9A УП1
    ADD [named_actual]        ; 3B9C +Я
    SUBK 1                    ; 3B9E −К
    BW2 .push_operand_pair    ; 3B9F УП2
    CALL check_mode_and_copy_pointer ; 3BA1 ПВ
    ADDI (3 << 4) | 5         ; 3BA3 +С
    CALL copy_pointer         ; 3BA5 ПВ
    ADD [tagged_code]         ; 3BA7 +Я
    CALL append_byte          ; 3BA9 ПВ
    ADD [expression_bit_four] ; 3BAB +Я
    CALL append_byte          ; 3BAD ПВ
    ADDI $76                  ; 3BAF +С
    CALL append_pair          ; 3BB1 ПВ

.push_operand_pair:
    ADDI $71                  ; 3BB3 +С
    CALL push_pair            ; 3BB5 ПВ

.advance_operand:
    ADDI $43                  ; 3BB7 +С
    CALL advance_pointer_by_digit ; 3BB9 ПВ
    ADDI $19                  ; 3BBB +С
    CALL push_byte            ; 3BBD ПВ
    JMP route_scan_precedence ; 3BBF БП

.check_argument:
    ADD [named_actual]        ; 3BC1 +Я
    XORI $00                  ; 3BC3 ДС
    BW1 .check_percent_mode   ; 3BC5 УП1
    ADD [actual_class]        ; 3BC7 +Я · value-integer
    XORI function_class       ; 3BC9 ДС · value-integer
    BW1 .evaluate_procedure   ; 3BCB УП1 · nullary-number
    CALL load_typed_value     ; 3BCD ПВ · value-integer

.check_percent_mode:
    ADD B7                    ; 3BCF +В
    XORI $01                  ; 3BD0 ДС
    BW1 resume_emit_percent_in_mode_two ; 3BD2 УП1
    CALL check_mode_and_copy_pointer ; 3BD4 ПВ
    ADDI $77                  ; 3BD6 +С
    CALL push_pair            ; 3BD8 ПВ
    JMP .advance_operand      ; 3BDA БП

.evaluate_procedure:
; The named VALUE argument denotes a function with no parameters.
; Restore marker $0C without rewriting it. Set $33 to one, then ST
; clears ACC, so $3A receives zero. Pointer four still addresses T.
; In nullary-number $3A61 finds P’s body. F remains uncalled. The class-four
; return reads F’s unset result. Parenthesizing F avoids this path.
    CALL retreat_stack_pointer ; 3BDC ПВ · nullary-number
    ADDK 1                    ; 3BDE +К
    ST [evaluation_flag]      ; 3BDF ↑Я
    ST [named_actual]         ; 3BE1 ↑Я
    DISPATCH $35              ; 3BE3 ПК
    .byte lo(save_call_context) ; 3BE5 dispatch offset from $3BE3

resume_emit_percent_in_mode_two:
    CALL emit_percent_in_mode_two ; 3BE6 ПВ
    ADDI $02                  ; 3BE8 +С
    CALL advance_pointer_by_digit ; 3BEA ПВ
    JMP route_scan_precedence ; 3BEC БП

; $3959 accepts a priority tie. The stacked operator here is $3D.
; Another assignment has priority two. Defer the older destination
; so that A:=B:=2 saves B first and then A. On a delimiter, restore
; each destination in turn. $3F9B can clear the pending conversion
; during the first store, as in chain-low.
; Contract · Test $43 with ACC zero. Priority two reinstates the popped assignment and continues with $4D. Otherwise recover $44 and pointer seven, write the Boolean or numeric value, unpack flags and resume through $3BFC.
reduce_assignment:
    ADD [token_priority]      ; 3BEE +Я
    XORI assignment_priority  ; 3BF0 ДС
    BW1 .defer_assignment     ; 3BF2 УП1 · chain-two
    CALL restore_flags_and_pointer ; 3BF4 ПВ
    CALL store_typed_value    ; 3BF6 ПВ · assignment path, also used to bind each ALGOL list value
    CALL unpack_expression_flags ; 3BF8 ПВ
    DISPATCH $3A              ; 3BFA ПК
    .byte lo(finish_percent_output) ; 3BFC dispatch offset

.defer_assignment:
    DISPATCH $39              ; 3BFD ПК · chain-two
    .byte lo(restore_stacked_operator) ; 3BFF dispatch offset from $3BFD
