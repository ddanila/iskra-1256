; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; ПЕЧАТЬ, number formatting and register restoration
; ==================================================

; Focus · ПЕЧАТЬ · Restore the translation registers before selecting a format.
.org $3400

; Recover B2, B9 and B1 saved at $2126–$212E. Rebuild the editor position
; and decrement the nesting byte before returning.
; Contract · ACC zero. Restore B2, B9 and B1 from the saved translation context, set A1 from editor_offset + 1 and rebuild the window via the other bank. Decrement editor_flags modulo 256. In quote-limit return to $21DA with ACC zero.
restore_translation_registers:
    ADD [translation_b2]      ; 3400 +Я
    ST B2                     ; 3402 ↑В
    ADD [translation_b9]      ; 3403 +Я
    ST B9                     ; 3405 ↑В
    ADD [translation_b1]      ; 3406 +Я
    ST B1                     ; 3408 ↑В
    ADD [editor_offset]       ; 3409 +Я
    ADDK 1                    ; 340B +К
    ST A1                     ; 340C ↑А
    CALL load_tail_offset     ; 340D ПВ
    BANK                      ; 340F УСП
    CALL restore_window_address ; 3410 ПВ
    ADD [editor_flags]        ; 3412 +Я
    SUBK.ST 1                 ; 3414 −К↑
    RET                       ; 3415 ВВ

; observed · ПЕЧАТЬ formatting path
format_print:
    CALL prepare_scientific_output ; 3416 ПВ

; Contract · Fetch the preceding byte across banks and use A5.H to select the page $34 formatter.
dispatch_format_byte:
    CALL previous_byte_across_banks ; 3418 ПВ

dispatch_by_a5_high:
    ADD.H A5                  ; 341A +СА
    DISPATCH $34              ; 341B ПК
    .byte $18                 ; 341D unclassified
    .byte lo(test_a5_low_against_0c) ; 341E dispatch offset
    .byte lo(begin_test_a5_low_against_0a) ; 341F dispatch offset
    .byte lo(test_a5_low_against_02) ; 3420 dispatch offset
    .byte lo(fetch_low_nibble) ; 3421 dispatch offset
    .byte lo(dispatch_format_byte) ; 3422 possible offset for $341B
    .byte lo(decode_format_index) ; 3423 dispatch offset
    .byte lo(decode_format_index) ; 3424 dispatch offset
    .byte lo(decode_format_index) ; 3425 dispatch offset
    .byte lo(decode_format_index) ; 3426 dispatch offset

test_a5_low_against_0c:
    ADD.L A5                  ; 3427 +МА
    XORI $0C                  ; 3428 ДС
    BW1 .store_workspace_control ; 342A УП1
    ADD.L A5                  ; 342C +МА
    XORI $06                  ; 342D ДС
    BNW1 resume_previous_byte_across_banks ; 342F УП0
    CALL translation_add_workspace_offset ; 3431 ПВ
    JMP .loop                 ; 3433 БП

.store_workspace_control:
    CALL store_workspace_control ; 3435 ПВ

.loop:
    BANK                      ; 3437 УСП
    CALL load_inner_limit     ; 3438 ПВ
    CALL loop_body            ; 343A ПВ

test_a5_low_against_02:
    ADD.L A5                  ; 343C +МА
    XORI $02                  ; 343D ДС
    BNW1 begin_target_save    ; 343F УП0

resume_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3441 ПВ
    ADD A5                    ; 3443 +А
    ST A2                     ; 3444 ↑А

; observed · Read the previous byte then decrement A2
consume_format_repeat:
    CALL previous_byte_across_banks ; 3445 ПВ
    ADD A2                    ; 3447 +А
    SUBK.ST 1                 ; 3448 −К↑
    BW2 append_and_advance_format ; 3449 УП2
    JMP dispatch_by_a5_high   ; 344B БП

append_and_advance_format:
    CALL append_workspace_character ; 344D ПВ
    JMP consume_format_repeat ; 344F БП

; Dispatch $341B index $04
fetch_low_nibble:
    CALL previous_byte_across_banks ; 3451 ПВ
    SUB.L A5                  ; 3453 −МА
    BW2 .fetch_byte           ; 3454 УП2
    BANK                      ; 3456 УСП
    CALL read_index_from_program ; 3457 ПВ
    BW2 .prepare_math_copy ; 3459 УП2
    ADD A1                    ; 345B +А
    ST A5                     ; 345C ↑А
    JMP .measure_field_width  ; 345D БП

.fetch_byte:
    CALL previous_byte_across_banks ; 345F ПВ

.measure_field_width:
    ADD [workspace_offset]    ; 3461 +Я
    ST A1                     ; 3463 ↑А
    SUBK 1                    ; 3464 −К
    SUB A5                    ; 3465 −А
    SUB A1                    ; 3466 −А
    ST A0                     ; 3467 ↑А
    BW2 dispatch_format_byte  ; 3468 УП2
    ADD [output_setting]      ; 346A +Я
    SUB A5                    ; 346C −А
    BW2 .retreat_and_pad      ; 346D УП2
    CALL store_workspace_control ; 346F ПВ ?
    JMP dispatch_format_byte  ; 3471 БП ?

.retreat_and_pad:
    SUB A0                    ; 3473 −А
    SUBK.ST 1                 ; 3474 −К↑

.pad_with_spaces:
    ADDI $20                  ; 3475 +С
    CALL store_workspace_byte ; 3477 ПВ
    ADD A0                    ; 3479 +А
    SUBK.ST 1                 ; 347A −К↑
    BW2 .pad_with_spaces      ; 347B УП2
    JMP dispatch_format_byte  ; 347D БП

.prepare_math_copy:
    CALL prepare_math_copy    ; 347F ПВ
    ADD B2                    ; 3481 +В
    ANDI sign_bit             ; 3482 ∧
    BNW1 signal_negative_tab  ; 3484 УП0
    BANK                      ; 3486 УСП
    CALL prepare_unit_divisor ; 3487 ПВ
    ADDK 2                    ; 3489 +К
    ST B3                     ; 348A ↑В
    ADDI $25                  ; 348B +С
    ST [format_symbol]        ; 348D ↑Я
    ADDI $50                  ; 348F +С
    ST [$0E]                  ; 3491 ↑Я
    BANK                      ; 3493 УСП
    CALL compare_first_greater ; 3494 ПВ
    XORI $01                  ; 3496 ДС
    BNW1 signal_tab_overflow  ; 3498 УП0
    ADDK 2                    ; 349A +К
    SUB B2                    ; 349B −В
    ST B2                     ; 349C ↑В

.initialize_nibble_copy:
    BANK                      ; 349D УСП
    CALL initialize_nibble_copy ; 349E ПВ
    ADD B2                    ; 34A0 +В
    SUBK.ST 1                 ; 34A1 −К↑
    BW2 .initialize_nibble_copy ; 34A2 УП2
    BANK                      ; 34A4 УСП
    CALL load_end_marker_into_a1 ; 34A5 ПВ
    BANK                      ; 34A7 УСП
    CALL test_digit_mode_three ; 34A8 ПВ
    ADD B5                    ; 34AA +В
    ST A5                     ; 34AB ↑А
    JMP .measure_field_width  ; 34AC БП

begin_target_save:
    BANK                      ; 34AE УСП
    CALL save_target_a0       ; 34AF ПВ
    CALL test_program_marker  ; 34B1 ПВ

begin_prepare_math_copy:
    CALL prepare_math_copy    ; 34B3 ПВ
    CALL extract_grammar_count ; 34B5 ПВ
    CALL previous_byte_across_banks ; 34B7 ПВ
    ADD A5                    ; 34B9 +А
    XORI $1D                  ; 34BA ДС
    BW1 begin_format_field_store ; 34BC УП1
    ADD A5                    ; 34BE +А
    ST [format_field]         ; 34BF ↑Я
    CALL branch_on_translation_class ; 34C1 ПВ

read_format_field:
    ADD [format_field]        ; 34C3 +Я
    ST A5                     ; 34C5 ↑А
    JMP dispatch_by_a5_high   ; 34C6 БП

decode_format_index:
    BANK                      ; 34C8 УСП
    CALL decode_index_by_high_nibble ; 34C9 ПВ
    ; The call returns W2 from two paths. $0438 SUB B4 without a borrow
    ; repeats field setup. $076B ADD [A2] without carry falls into padding.
    ; These are the observed combinations. See firmware/reading-paths.md.
    BW2 begin_prepare_math_copy ; 34CB УП2
    BANK                      ; 34CD УСП
    CALL store_decimal_carry  ; 34CE ПВ
    ADD [decimal_carry]       ; 34D0 +Я
    ANDI low_nibble_mask      ; 34D2 ∧
    BW1 .pad_field            ; 34D4 УП1
    ADD [decimal_carry]       ; 34D6 +Я
    CALL save_byte_for_digit_tag ; 34D8 ПВ

.repeat:
    CALL append_upper_digit   ; 34DA ПВ

.again:
    CALL previous_byte_across_banks ; 34DC ПВ
    BANK                      ; 34DE УСП
    CALL compare_a5_with_1d   ; 34DF ПВ
    JMP dispatch_by_a5_high   ; 34E1 БП
    .byte $3F                 ; 34E3 unclassified

.pad_field:
    CALL store_workspace_byte_with_20 ; 34E4 ПВ
    ST A1                     ; 34E6 ↑А
    ADD.H A2                  ; 34E7 +СА
    ANDI low_nibble_mask      ; 34E8 ∧
    BNW1 .repeat              ; 34EA УП0
    CALL store_workspace_byte_with_20 ; 34EC ПВ
    ST A1                     ; 34EE ↑А
    CALL append_lower_digit   ; 34EF ПВ
    JMP .again                ; 34F1 БП

begin_test_a5_low_against_0a:
    CALL test_a5_low_against_0a ; 34F3 ПВ

signal_negative_tab:
    BANK                      ; 34F5 УСП ?
    CALL report_negative_tab  ; 34F6 ПВ ?

signal_tab_overflow:
    BANK                      ; 34F8 УСП ?
    CALL report_tab_overflow  ; 34F9 ПВ ?

begin_format_field_store:
    CALL store_format_field   ; 34FB ПВ
    CALL set_statement_marker ; 34FD ПВ ?
    .byte $00                 ; 34FF unclassified

; Focus · Format fields · Follow the advancing destination and shrinking field.
.org $3500
    ADD [$0C]                 ; 3500 +Я ?
    ST B0                     ; 3502 ↑В ?
    ADD [$05]                 ; 3503 +Я ?
    ST B6                     ; 3505 ↑В ?
    ADD [$08]                 ; 3506 +Я ?
    ST A1                     ; 3508 ↑А ?
    RET                       ; 3509 ВВ ?

; observed · Advance BB:A2 then compare it with the program cursor
; Contract · ACC zero. Advance BB:A2 modulo 65536. Without a low carry subtract one before adding BB and one, so the page stays put. Test the new address against BD:A7 at $2A00 and return on success. A collision during text copying uses the same comparison from $2C9A.
advance_destination_pointer:
    ADD destination_offset    ; 350A +А
    ADDK.ST 1                 ; 350B +К↑
    BW2 .apply_carry          ; 350C УП2
    SUBK 1                    ; 350E −К

.apply_carry:
    ADD destination_page      ; 350F +В
    ADDK.ST 1                 ; 3510 +К↑
    CALL compare_cursor_and_destination ; 3511 ПВ
    RET                       ; 3513 ВВ

decrement_format_field:
    ADD [format_field]        ; 3514 +Я
    SUBK.ST 1                 ; 3516 −К↑
    BW2 .write_space          ; 3517 УП2
    RET                       ; 3519 ВВ

.write_space:
    CALL store_workspace_byte_with_20 ; 351A ПВ
    ST A1                     ; 351C ↑А
    JMP decrement_format_field ; 351D БП

test_a5_low_against_0a:
    ADD.L A5                  ; 351F +МА
    XORI $0A                  ; 3520 ДС
    BW1 read_reverse_format_index ; 3522 УП1
    BANK                      ; 3524 УСП
    CALL decode_string_index  ; 3525 ПВ

; observed · Compare the previous byte with $1D
test_program_marker:
    CALL previous_byte_across_banks ; 3527 ПВ
    ADD A5                    ; 3529 +А
    XORI $1D                  ; 352A ДС
    BW1 match_program_code_32 ; 352C УП1
    ADD A5                    ; 352E +А
    ST [format_field]         ; 352F ↑Я

.copy_field_byte:
    ADD B3                    ; 3531 +В
    PAGE                      ; 3532 УСМ
    ADD [A2]                  ; 3533 +(А)
    CALL store_workspace_byte ; 3534 ПВ
    ADD B5                    ; 3536 +В
    SUBK.ST 1                 ; 3537 −К↑
    SUB B5                    ; 3538 −В
    BW2 resume_format_field_read ; 3539 УП2
    ADD A2                    ; 353B +А
    SUBK.ST 1                 ; 353C −К↑
    BW2 .copy_field_byte      ; 353D УП2
    ADD B3                    ; 353F +В
    SUBK.ST 1                 ; 3540 −К↑
    JMP .copy_field_byte      ; 3541 БП

read_reverse_format_index:
    CALL previous_byte_across_banks ; 3543 ПВ
    SUBK 1                    ; 3545 −К
    SUB.L A5                  ; 3546 −МА
    ST A2                     ; 3547 ↑А
    ST B3                     ; 3548 ↑В
    ADDK 1                    ; 3549 +К
    ST B5                     ; 354A ↑В
    JMP test_program_marker   ; 354B БП

; observed · Test the preceding byte against $32
match_program_code_32:
    CALL previous_byte_across_banks ; 354D ПВ
    ADD A5                    ; 354F +А
    XORI $32                  ; 3550 ДС
    BW1 resume_select_page_from_b3 ; 3552 УП1
    SUB A5                    ; 3554 −А
    BW2 fetch_format_marker   ; 3555 УП2
    ADD A5                    ; 3557 +А
    SUB B5                    ; 3558 −В
    BW2 fetch_format_marker   ; 3559 УП2
    ADD A5                    ; 355B +А
    ST B5                     ; 355C ↑В

fetch_format_marker:
    CALL previous_byte_across_banks ; 355D ПВ
    JMP test_program_marker   ; 355F БП

resume_select_page_from_b3:
    ADD B3                    ; 3561 +В ?
    PAGE                      ; 3562 УСМ ?
    ADD.H [A2]                ; 3563 +С(А) ?
    CALL classify_hex_digit   ; 3564 ПВ ?
    ADD B3                    ; 3566 +В ?
    PAGE                      ; 3567 УСМ ?
    ADD.L [A2]                ; 3568 +М(А) ?
    CALL classify_hex_digit   ; 3569 ПВ ?
    ADD B5                    ; 356B +В ?
    SUBK.ST 1                 ; 356C −К↑ ?
    SUB B5                    ; 356D −В ?
    BW2 fetch_previous_format_byte ; 356E УП2 ?
    ADD A2                    ; 3570 +А ?
    SUBK.ST 1                 ; 3571 −К↑ ?
    BW2 resume_select_page_from_b3 ; 3572 УП2 ?
    ADD B3                    ; 3574 +В ?
    SUBK.ST 1                 ; 3575 −К↑ ?
    JMP resume_select_page_from_b3 ; 3576 БП ?

repeat_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3578 ПВ ?
    SUB A5                    ; 357A −А ?
    BW2 fetch_previous_format_byte ; 357B УП2 ?
    ADD A5                    ; 357D +А ?

initialize_field_padding:
    SUBK 1                    ; 357E −К ?
    ST B5                     ; 357F ↑В ?
    CALL adjust_format_and_increment_b2 ; 3580 ПВ ?

fetch_previous_format_byte:
    CALL previous_byte_across_banks ; 3582 ПВ ?

decode_next_format_field:
    CALL dispatch_format_byte ; 3584 ПВ ?

store_format_field:
    ST [format_field]         ; 3586 ↑Я

.previous_byte_across_banks:
    CALL previous_byte_across_banks ; 3588 ПВ
    ADD A5                    ; 358A +А
    XORI $2B                  ; 358B ДС
    BW1 repeat_previous_byte_across_banks ; 358D УП1
    ADD A5                    ; 358F +А
    XORI $2A                  ; 3590 ДС
    BW1 .save_field_count     ; 3592 УП1
    ADD A5                    ; 3594 +А
    XORI $1C                  ; 3595 ДС
    BW1 .check_field_count    ; 3597 УП1
    ADD A5                    ; 3599 +А
    ST A4                     ; 359A ↑А
    JMP .previous_byte_across_banks ; 359B БП

.save_field_count:
    ADDK 1                    ; 359D +К
    ST BF                     ; 359E ↑В
    ADD A4                    ; 359F +А
    ST B4                     ; 35A0 ↑В
    JMP .previous_byte_across_banks ; 35A1 БП

.check_field_count:
    SUB BF                    ; 35A3 −В
    BW2 .check_field_width    ; 35A4 УП2
    CALL test_translation_class_bit ; 35A6 ПВ
    BW1 .check_remaining_width ; 35A8 УП1
    ADD B4                    ; 35AA +В
    SUBK 1                    ; 35AB −К
    ST [format_field]         ; 35AC ↑Я
    BW2 .reduce_field         ; 35AE УП2

.check_field_width:
    SUB A4                    ; 35B0 −А
    BW2 decode_next_format_field ; 35B1 УП2
    CALL test_translation_class_bit ; 35B3 ПВ
    BW1 .compare_width        ; 35B5 УП1
    SUB BF                    ; 35B7 −В ?
    BW2 .reduce_field_width   ; 35B8 УП2 ?
    JMP .load_a4_into_b5      ; 35BA БП ?

.reduce_field_width:
    SUBK 1                    ; 35BC −К ?
    JMP .load_a4_into_b5      ; 35BD БП ?

.compare_width:
    ADD A4                    ; 35BF +А
    SUBK 1                    ; 35C0 −К
    SUB B2                    ; 35C1 −В
    BW2 .subk                 ; 35C2 УП2
    BANK                      ; 35C4 УСП ?
    CALL next_program_position ; 35C5 ПВ ?
    ADD A4                    ; 35C7 +А ?
    JMP initialize_field_padding ; 35C8 БП ?

.subk:
    SUBK 1                    ; 35CA −К
    JMP .save_combined_width  ; 35CB БП

.reduce_field:
    CALL decrement_format_field ; 35CD ПВ
    SUB A4                    ; 35CF −А
    BW2 .save_field_width     ; 35D0 УП2

.load_a4_into_b5:
    ADD A4                    ; 35D2 +А

.save_field_width:
    ST B5                     ; 35D3 ↑В
    CALL save_digit_and_complement ; 35D4 ПВ
    CALL dispatch_format_byte ; 35D6 ПВ

.check_remaining_width:
    SUB B4                    ; 35D8 −В
    BW2 .check_width          ; 35D9 УП2
    ADD B2                    ; 35DB +В
    SUB B4                    ; 35DC −В
    ST BF                     ; 35DD ↑В
    BW2 .adjust_field_bound   ; 35DE УП2
    SUB BF                    ; 35E0 −В
    SUBK 1                    ; 35E1 −К
    ST [format_field]         ; 35E2 ↑Я
    CALL decrement_format_field ; 35E4 ПВ
    JMP .combine_widths       ; 35E6 БП

.adjust_field_bound:
    ADD B4                    ; 35E8 +В · p7-1674
    SUBK 1                    ; 35E9 −К · p7-1674
    ST B2                     ; 35EA ↑В · p7-1674
    ADD B2                    ; 35EB +В · p7-1674
    ADD A4                    ; 35EC +А · p7-1674
    ST B5                     ; 35ED ↑В · p7-1674
    BANK                      ; 35EE УСП · p7-1674
    CALL combine_sign_and_bf  ; 35EF ПВ · p7-1674
    ADDK 2                    ; 35F1 +К · p7-1674

.commit_format:
    CALL store_format_and_adjust_b2 ; 35F2 ПВ
    CALL dispatch_format_byte ; 35F4 ПВ

.check_width:
    SUB A4                    ; 35F6 −А ?
    BW2 decode_next_format_field ; 35F7 УП2 ?

.combine_widths:
    ADD B2                    ; 35F9 +В

.save_combined_width:
    ADD A4                    ; 35FA +А
    ST B5                     ; 35FB ↑В
    JMP .commit_format        ; 35FC БП

resume_format_field_read:
    CALL read_format_field    ; 35FE ПВ
