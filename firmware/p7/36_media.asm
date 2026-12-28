; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Variable and program transfers on cassette
; ==========================================

; Focus · ВВОД А · Follow the first variable read through the transfer loop.
.org $3600

; observed · ВВОД А through reconstructed $20DE. The rewind example
; reads device 8, saves the setting and selects string input on token $2F.
; Contract · With ACC zero, select the input device from $41 and transfer $4D to $30. For tag $2F, read a page-one field into B3:A2 via the editor copy. The count in A6 exits on borrow.
read_tape_variables:
.equ variable_read_setting, $4D
.equ string_operand_tag, $2F
.equ tape_end_marker, $17
.equ saved_read_bias, $5F
    ADD [variable_input_device] ; 3600 +Я
    CALL translation_store_expression_cell ; 3602 ПВ
    ADD [variable_read_setting] ; 3604 +Я
    CALL media_store_tape_read_setting ; 3606 ПВ
    ADDK 2                    ; 3608 +К
    ST [saved_read_bias]       ; 3609 ↑Я
    ADD A5                    ; 360B +А
    XORI string_operand_tag   ; 360C ДС
    BW1 read_tape_string      ; 360E УП1
    .byte $0E, $AD, $25, $72, $3F, $16, $DE, $24 ; 3610 unclassified
    .byte $78, $F1            ; 3618 unclassified

check_loaded_marker:
    ADDK 1                    ; 361A +К ?
    PAGE                      ; 361B УСМ ?
    ADD [A1]                  ; 361C +(А) ?
    XORI $17                  ; 361D ДС ?
    BW1 save_media_page       ; 361F УП1 ?
    CALL store_b5_and_clear_be ; 3621 ПВ ?
    ADD B5                    ; 3623 +В ?
    ADDI $F9                  ; 3624 +С ?
    ST [$37]                  ; 3626 ↑Я ?
    ADD A0                    ; 3628 +А ?
    ST [workspace_offset]     ; 3629 ↑Я ?
    ADDK 1                    ; 362B +К ?
    ST BE                     ; 362C ↑В ?
    ADDI $0B                  ; 362D +С ?
    ST.H A4                   ; 362F ↑СА ?

transfer_media_variable:
    CALL stage_variable_index ; 3630 ПВ ?

save_media_page:
    ADD BD                    ; 3632 +В ?
    ST [$31]                  ; 3633 ↑Я ?
    CALL read_last_editor_byte ; 3635 ПВ ?
    ADD A5                    ; 3637 +А ?
    XORI $1C                  ; 3638 ДС ?
    BNW1 .read_setting        ; 363A УП0 ?
    ADD A6                    ; 363C +А ?
    SUBK.ST 1                 ; 363D −К↑ ?
    CALL prepare_long_group_across_banks ; 363E ПВ ?

.read_setting:
    CALL read_tape_setting    ; 3640 ПВ ?
    CALL isolate_output_mode  ; 3642 ПВ ?
    ADD [$31]                 ; 3644 +Я ?
    ST BD                     ; 3646 ↑В ?
    JMP check_loaded_marker   ; 3647 БП ?

; Page 1 holds the input zone. $17 ends a record. In the rewind
; example the first payload byte is $54 (T), so copy the field.
read_tape_string:
    CALL fetch_and_save_a6    ; 3649 ПВ

.scope
.reg zone_cursor, A1
.reg field_width, B5
.reg source_length, BE
.reg source_page, B2
.reg fields_after_current, A6
read_next_tape_field:
    ADDK 1                    ; 364B +К
    PAGE                      ; 364C УСМ
    ADD [zone_cursor]         ; 364D +(А)
    XORI tape_end_marker      ; 364E ДС
    BNW1 copy_tape_field      ; 3650 УП0

; End marker before all requested fields. The short read takes the
; W1-clear exit from the A5 check and retries with offset $FE.
retry_short_record:
    CALL read_last_editor_byte ; 3652 ПВ
    ADD A5                    ; 3654 +А
    CALL check_operator_sum   ; 3655 ПВ
    BW1 set_tape_copy_width   ; 3657 УП1
    CALL reset_zone_offset    ; 3659 ПВ
    CALL read_tape_setting    ; 365B ПВ
    CALL isolate_output_mode  ; 365D ПВ
    JMP read_next_tape_field  ; 365F БП

; BE takes the width in B5. B2 supplies source page 1. BANK selects
; the shared editor copy at $03F2. Its return restores the upper bank.
; Restore the saved offset, then repeat only when A6 did not borrow.
copy_tape_field:
    CALL store_b5_and_clear_be ; 3661 ПВ
    ADD field_width           ; 3663 +В
set_tape_copy_width:
    ST source_length          ; 3664 ↑В
    ADDK 1                    ; 3665 +К
    ST source_page            ; 3666 ↑В
    CALL read_saved_token     ; 3667 ПВ
    BANK                      ; 3669 УСП
    CALL copy_or_pad_text     ; 366A ПВ
    ADD [workspace_offset]    ; 366C +Я
    ST zone_cursor            ; 366E ↑А
    ADD fields_after_current  ; 366F +А
    SUBK.ST 1                 ; 3670 −К↑
    BW2 read_next_tape_field  ; 3671 УП2

.endscope

begin_scan_to_separator:
    CALL scan_to_separator    ; 3673 ПВ
    CALL copy_translation_argument ; 3675 ПВ

; observed · ВЫВОД А through reconstructed $20E4 in the rewind example
; Contract · With ACC zero and tag $2F, select output via $42. Copy B5 bytes from B3:A2 into the page-one buffer and append $1F. Update workspace_offset and repeat until decrementing A6 borrows.
write_tape_variables:
    ADD [variable_output_device] ; 3677 +Я
    CALL translation_store_expression_cell ; 3679 ПВ
    CALL reduce_pending_value ; 367B ПВ
    ADD A1                    ; 367D +А
    ST [workspace_offset]     ; 367E ↑Я
    BANK                      ; 3680 УСП
    CALL previous_program_byte ; 3681 ПВ
    ADD A5                    ; 3683 +А
    XORI string_operand_tag   ; 3684 ДС
    BW1 .begin_fetch_and_save_a6 ; 3686 УП1
    CALL advance_and_read_count ; 3688 ПВ ?
    ADD B5                    ; 368A +В ?
    ADDI $09                  ; 368B +С ?
    ST [transfer_limit]       ; 368D ↑Я ?

.set_media_type:
    ADDK 3                    ; 368F +К ?
    ST.H A4                   ; 3690 ↑СА ?
    CALL compare_workspace_with_limit ; 3691 ПВ ?
    BW2 transfer_media_variable ; 3693 УП2 ?
    ADD BD                    ; 3695 +В ?
    ST [$31]                  ; 3696 ↑Я ?
    SUB A6                    ; 3698 −А ?
    BW2 .check_argument       ; 3699 УП2 ?
    CALL emit_code_and_check_boundary ; 369B ПВ ?
    CALL begin_select_tape_write ; 369D ПВ ?
    ADD A1                    ; 369F +А ?
    ST [workspace_offset]     ; 36A0 ↑Я ?
    ADD [$31]                 ; 36A2 +Я ?
    ST BD                     ; 36A4 ↑В ?
    JMP .set_media_type       ; 36A5 БП ?

.begin_fetch_and_save_a6:
    CALL fetch_and_save_a6    ; 36A7 ПВ
    ; Reserve the field width plus two bytes before testing free space.
    ADD B5                    ; 36A9 +В
    ADDK 2                    ; 36AA +К
    ST [transfer_limit]       ; 36AB ↑Я

.retry_limit:
    CALL compare_workspace_with_limit ; 36AD ПВ
    BW2 .read_saved_token     ; 36AF УП2
    CALL emit_code_and_check_boundary ; 36B1 ПВ ?
    CALL begin_select_tape_write ; 36B3 ПВ ?
    ADD A1                    ; 36B5 +А ?
    ST [workspace_offset]     ; 36B6 ↑Я ?

.read_saved_token:
    ; Save the original B3:A2 as B2:A0 before reusing B3:A2 for the
    ; descending destination on page 1. BE and B5 both start at eight.
    CALL read_saved_token     ; 36B8 ПВ
    ADD A2                    ; 36BA +А
    ST A0                     ; 36BB ↑А
    ADD B3                    ; 36BC +В
    ST B2                     ; 36BD ↑В
    ADD B5                    ; 36BE +В
    ST BE                     ; 36BF ↑В
    ADD [workspace_offset]    ; 36C0 +Я
    ST A2                     ; 36C2 ↑А
    ADDK 1                    ; 36C3 +К
    ST B3                     ; 36C4 ↑В
    BANK                      ; 36C5 УСП
    CALL select_page_from_b2  ; 36C6 ПВ
    ADD A2                    ; 36C8 +А
    ST A1                     ; 36C9 ↑А
    CALL write_editor_code_1f ; 36CA ПВ
    ADD A1                    ; 36CC +А
    ST [workspace_offset]     ; 36CD ↑Я
    ADD A6                    ; 36CF +А
    SUBK.ST 1                 ; 36D0 −К↑
    BW2 .retry_limit          ; 36D1 УП2

.check_argument:
    ADD [$3A]                 ; 36D3 +Я
    ST A6                     ; 36D5 ↑А
    CALL write_program_records ; 36D6 ПВ
    CALL begin_read_last_editor_byte ; 36D8 ПВ ?
    CALL decrement_b2         ; 36DA ПВ ?
    CALL skip_pair_and_read_marker ; 36DC ПВ ?

; Static call candidate from $3615, on the untaken side of the string test at $360E. No session has run it.
copy_41_to_expression_cell:
    ADD [$41]                 ; 36DE +Я ?
    ST [expression_cell]      ; 36E0 ↑Я ?
    SUB A6                    ; 36E2 −А ?
    BW2 begin_scan_to_separator ; 36E3 УП2 ?
    RET                       ; 36E5 ВВ ?

; From $3659 with ACC zero, save −2 modulo 256 in the current page.
reset_zone_offset:
    SUBK 2                    ; 36E6 −К
    ST [workspace_offset]     ; 36E7 ↑Я
    RET                       ; 36E9 ВВ

; Contract · $04BF supplies $A6 or $35. Add A5 modulo 256 and save the operator number at $10. S92 gives one ($5B + $A6) or sixteen ($DB + $35). ST clears ACC before subtracting one. Return $FF with both carry flags clear to $04C1.
save_keyboard_operator:
    ADD contact_byte          ; 36EA +А · p7-91
    ST [operator_number]      ; 36EB ↑Я · p7-91
    SUBK 1                    ; 36ED −К · p7-91
    RET                       ; 36EE ВВ · p7-91
    .byte $31, $09, $14, $95, $31, $13, $6A, $3B ; 36EF unclassified

; inferred · Read the program position and workspace offset for transfer
restore_media_workspace:
    CALL restore_encoded_line_position ; 36F7 ПВ ?
    CALL resume_at_workspace_offset ; 36F9 ПВ ?

subtract_1_from_b5:
    ADD B5                    ; 36FB +В
    SUBK 1                    ; 36FC −К
    CALL decrement_buffer_high_if_needed ; 36FD ПВ
    RET                       ; 36FF ВВ

; Focus · Media settings · Track the saved page and read setting across a transfer.
.org $3700

; observed · Write through A2 then select the page in BB
; Contract · Write ACC through A2, advance the destination pointer and select its new page from BB.
store_and_advance_destination:
    ST [A2]                   ; 3700 ↑(А)
    CALL advance_destination_pointer ; 3701 ПВ
    ADD BB                    ; 3703 +В
    PAGE                      ; 3704 УСМ
    RET                       ; 3705 ВВ

media_store_tape_read_setting:
    ST [tape_read_setting]    ; 3706 ↑Я
    BANK                      ; 3708 УСП
    CALL save_work_position   ; 3709 ПВ

begin_read_tape_setting:
    CALL read_tape_setting    ; 370B ПВ
    CALL isolate_output_mode  ; 370D ПВ
    ADD A5                    ; 370F +А
    SUBK 2                    ; 3710 −К
    BW2 begin_read_tape_setting ; 3711 УП2
    ST [$77]                  ; 3713 ↑Я
    ST B5                     ; 3715 ↑В
    BANK                      ; 3716 УСП
    CALL restore_work_position ; 3717 ПВ
    CALL previous_byte_across_banks ; 3719 ПВ
    ADD A5                    ; 371B +А
    XORI $1F                  ; 371C ДС
    BNW1 .save_media_cursor   ; 371E УП0
    CALL previous_byte_across_banks ; 3720 ПВ · fields-pair
    ADD A5                    ; 3722 +А · fields-pair

.save_media_cursor:
    ST BE                     ; 3723 ↑В
    ADD A7                    ; 3724 +А
    ST A0                     ; 3725 ↑А
    ADD BD                    ; 3726 +В
    ST B2                     ; 3727 ↑В

scan_to_record_separator:
    CALL read_editor_byte_and_step ; 3728 ПВ
    ADD A5                    ; 372A +А
    XORI $1F                  ; 372B ДС
    BW1 .save_workspace_offset ; 372D УП1
    ADD B5                    ; 372F +В
    ADDK.ST 1                 ; 3730 +К↑
    JMP scan_to_record_separator ; 3731 БП

.save_workspace_offset:
    ADD A1                    ; 3733 +А
    ST [workspace_offset]     ; 3734 ↑Я
    SUBK 1                    ; 3736 −К
    ST A2                     ; 3737 ↑А
    ADDK 1                    ; 3738 +К
    ST B3                     ; 3739 ↑В
    SUB BE                    ; 373A −В
    BW2 .read_cursor          ; 373B УП2
    BANK                      ; 373D УСП · fields-pair
    CALL check_first_text_length ; 373E ПВ · fields-pair
    ADDK 1                    ; 3740 +К · fields-pair
    SUB A1                    ; 3741 −А · fields-pair
    BW2 begin_read_tape_setting ; 3742 УП2 · fields-pair
    ADD A0                    ; 3744 +А · fields-pair
    ST A7                     ; 3745 ↑А · fields-pair
    CALL restore_tape_page_and_offset ; 3746 ПВ · fields-pair
    BANK                      ; 3748 УСП · fields-pair
    CALL retreat_program_cursor ; 3749 ПВ · fields-pair

.read_cursor:
    CALL read_cursor_across_banks ; 374B ПВ
    RET                       ; 374D ВВ

test_a3_high:
    SUB.H A3                  ; 374E −СА
    BW2 .done                 ; 374F УП2
    CALL copy_tail            ; 3751 ПВ
    BANK                      ; 3753 УСП
    CALL initialize_statement_scan ; 3754 ПВ

.done:
    RET                       ; 3756 ВВ

; observed · ВВОД М path
read_tape_array:
    ADDI $10                  ; 3757 +С
    ST A1                     ; 3759 ↑А
    CALL previous_byte_across_banks ; 375A ПВ
    ADD A5                    ; 375C +А
    ST.L A1                   ; 375D ↑МА
    ADD A1                    ; 375E +А
    ANDI $01                  ; 375F ∧
    BW1 .check_skip_bit       ; 3761 УП1
    CALL previous_byte_across_banks ; 3763 ПВ
    ADD A5                    ; 3765 +А
    SUBK 1                    ; 3766 −К
    ST [media_count]          ; 3767 ↑Я

.check_skip_bit:
    ADD A1                    ; 3769 +А
    ANDI $02                  ; 376A ∧
    BW1 .mask_a1_with_04      ; 376C УП1
    CALL previous_byte_across_banks ; 376E ПВ ?
    ADD A5                    ; 3770 +А ?
    ST [position_low]         ; 3771 ↑Я ?

.mask_a1_with_04:
    ADD A1                    ; 3773 +А
    ANDI $04                  ; 3774 ∧
    BW1 .load_a1_into_scan_mode ; 3776 УП1
    CALL previous_byte_across_banks ; 3778 ПВ
    ADD A5                    ; 377A +А
    ST [position_page]        ; 377B ↑Я

.load_a1_into_scan_mode:
    ADD A1                    ; 377D +А
    ST [saved_media_a1]       ; 377E ↑Я
    CALL tape_program_previous_program_byte ; 3780 ПВ
    CALL save_and_switch_cursor ; 3782 ПВ
    ADD [saved_media_a1]      ; 3784 +Я
    ST A1                     ; 3786 ↑А
    ADD A1                    ; 3787 +А
    ANDI $10                  ; 3788 ∧
    BW1 .restore_cursor_and_registers ; 378A УП1
    ADD [media_setting]       ; 378C +Я
    ST [expression_cell]      ; 378E ↑Я
    ST [transfer_flag]        ; 3790 ↑Я
    CALL prepare_transfer_fields ; 3792 ПВ
    CALL return_after_transfer ; 3794 ПВ
    ADD [saved_media_a1]      ; 3796 +Я
    ST A1                     ; 3798 ↑А

.restore_cursor_and_registers:
    CALL restore_workspace_cursor ; 3799 ПВ
    ADD [position_page]       ; 379B +Я
    ST B5                     ; 379D ↑В
    ADD [position_low]        ; 379E +Я
    ST B4                     ; 37A0 ↑В
    CALL read_cursor_across_banks ; 37A1 ПВ
    ADD.L A1                  ; 37A3 +МА
    ANDI $02                  ; 37A4 ∧
    BW1 .use_media_count      ; 37A6 УП1

.compare_array_count:
    ADD A5                    ; 37A8 +А ?
    SUB B4                    ; 37A9 −В ?
    ORI $00                   ; 37AA ∨ ?
    BW1 .use_media_count      ; 37AC УП1 ?
    CALL tape_previous_byte_across_banks ; 37AE ПВ ?
    JMP .compare_array_count  ; 37B0 БП ?

.use_media_count:
    ADD [media_count]         ; 37B2 +Я
    ST B4                     ; 37B4 ↑В
    ADD A7                    ; 37B5 +А
    ST A4                     ; 37B6 ↑А
    ADD BD                    ; 37B7 +В
    ST BE                     ; 37B8 ↑В
    ADD.L A1                  ; 37B9 +МА
    DISPATCH $37              ; 37BA ПК
    .byte lo(store_adjusted_a2_in_a7) ; 37BC dispatch offset
    .byte $FA                 ; 37BD unclassified
    .byte lo(store_adjusted_a2_in_a7) ; 37BE possible offset for $37BA
    .byte $FA                 ; 37BF unclassified
    .byte $D6                 ; 37C0 unclassified
    .byte lo(subtract_b5_from_a5) ; 37C1 dispatch offset
    .byte $DC, $CA            ; 37C2 unclassified

subtract_b5_from_a5:
    ADD A5                    ; 37C4 +А
    SUB B5                    ; 37C5 −В
    ORI $00                   ; 37C6 ∨
    BW1 mask_a1_with_10       ; 37C8 УП1 · p7-318 also reads $37C9 as a dispatch offset
    CALL previous_byte_across_banks ; 37CA ПВ
    ADD B4                    ; 37CC +В
    SUBK.ST 1                 ; 37CD −К↑
    BW2 .resume_subtract_a2_from_a7 ; 37CE УП2
    CALL reject_transfer_mismatch ; 37D0 ПВ

.resume_subtract_a2_from_a7:
    CALL subtract_a2_from_a7  ; 37D2 ПВ
    JMP subtract_b5_from_a5   ; 37D4 БП
    .byte $B5, $45, $22, $00, $2D, $EA, $13, $F1 ; 37D6 unclassified
    .byte $2F, $D6            ; 37DE unclassified

store_adjusted_a2_in_a7:
    ADD A2                    ; 37E0 +А
    ADDK 1                    ; 37E1 +К
    ST A7                     ; 37E2 ↑А
    BW2 .carry_page           ; 37E3 УП2
    JMP .select_page          ; 37E5 БП ?

.carry_page:
    ADDK 1                    ; 37E7 +К

.select_page:
    ADD B3                    ; 37E8 +В
    ST BD                     ; 37E9 ↑В

mask_a1_with_10:
    ADD A1                    ; 37EA +А
    ANDI $10                  ; 37EB ∧
    BW1 begin_subtract_a4_from_a7 ; 37ED УП1
    CALL move_workspace_bytes ; 37EF ПВ

; Static call candidate. Bank selection and return path need a trace.
save_media_b4:
    ST [saved_b4]             ; 37F1 ↑Я ?
    BANK                      ; 37F3 УСП ?
    CALL retreat_program_cursor ; 37F4 ПВ ?
    RET                       ; 37F6 ВВ ?
    .byte $3F, $3F, $3F, $1D, $E9 ; 37F7 unclassified

begin_subtract_a4_from_a7:
    CALL subtract_a4_from_a7  ; 37FC ПВ ?
    CALL set_statement_marker ; 37FE ПВ ?
