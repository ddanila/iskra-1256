; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Variable and program transfers on cassette
; ==========================================

.org $3600

; inferred · ВВОД А dispatch destination
read_tape_variables:
    .byte $24, $41, $0E, $A5, $24, $4D, $17, $06 ; 3600 unclassified
    .byte $6D, $25, $5F, $B5, $20, $2F, $2D, $49 ; 3608 unclassified
    .byte $0E, $AD, $25, $72, $3F, $16, $DE, $24 ; 3610 unclassified
    .byte $78, $F1            ; 3618 unclassified

addk_1:
    ADDK 1                    ; 361A +К ?
    PAGE                      ; 361B УСМ ?
    ADD [A1]                  ; 361C +(А) ?
    XORI $17                  ; 361D ДС ?
    BW1 add_bd                ; 361F УП1 ?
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

begin_load_bd_into_b4:
    CALL load_bd_into_b4      ; 3630 ПВ ?

add_bd:
    ADD BD                    ; 3632 +В ?
    ST [$31]                  ; 3633 ↑Я ?
    CALL read_last_editor_byte ; 3635 ПВ ?
    ADD A5                    ; 3637 +А ?
    XORI $1C                  ; 3638 ДС ?
    BNW1 .call                ; 363A УП0 ?
    ADD A6                    ; 363C +А ?
    SUBK.ST 1                 ; 363D −К↑ ?
    CALL prepare_long_group_across_banks ; 363E ПВ ?

.call:
    CALL read_tape_setting    ; 3640 ПВ ?
    CALL isolate_output_mode  ; 3642 ПВ ?
    ADD [$31]                 ; 3644 +Я ?
    ST BD                     ; 3646 ↑В ?
    JMP addk_1                ; 3647 БП ?
    .byte $0E, $CB, $6C, $3F, $B9, $20, $17, $2C ; 3649 unclassified
    .byte $61, $0F, $8E, $B5, $18, $1C, $2D, $64 ; 3651 unclassified
    .byte $16, $E6, $0F, $8A, $10, $00, $2F, $4B ; 3659 unclassified
    .byte $0E, $DD, $85, $CE, $6C, $C2, $0E, $E4 ; 3661 unclassified
    .byte $31, $03, $F2, $24, $78, $F1, $B6, $58 ; 3669 unclassified
    .byte $2E, $4B            ; 3671 unclassified

begin_scan_to_separator:
    CALL scan_to_separator    ; 3673 ПВ ?
    CALL copy_translation_argument ; 3675 ПВ ?

; inferred · ВЫВОД А dispatch destination
write_tape_variables:
    ADD [$42]                 ; 3677 +Я ?
    CALL translation_store_expression_cell ; 3679 ПВ ?
    CALL translation_subtract_1 ; 367B ПВ ?
    ADD A1                    ; 367D +А ?
    ST [workspace_offset]     ; 367E ↑Я ?
    BANK                      ; 3680 УСП ?
    CALL previous_program_byte ; 3681 ПВ ?
    ADD A5                    ; 3683 +А ?
    XORI $2F                  ; 3684 ДС ?
    BW1 .begin_fetch_and_save_a6 ; 3686 УП1 ?
    CALL invoke_next_program_position ; 3688 ПВ ?
    ADD B5                    ; 368A +В ?
    ADDI $09                  ; 368B +С ?
    ST [transfer_limit]       ; 368D ↑Я ?

.addk_3:
    ADDK 3                    ; 368F +К ?
    ST.H A4                   ; 3690 ↑СА ?
    CALL compare_workspace_with_limit ; 3691 ПВ ?
    BW2 begin_load_bd_into_b4 ; 3693 УП2 ?
    ADD BD                    ; 3695 +В ?
    ST [$31]                  ; 3696 ↑Я ?
    SUB A6                    ; 3698 −А ?
    BW2 .check_argument       ; 3699 УП2 ?
    CALL grammar_add_16_then_add_a1 ; 369B ПВ ?
    CALL begin_select_tape_write ; 369D ПВ ?
    ADD A1                    ; 369F +А ?
    ST [workspace_offset]     ; 36A0 ↑Я ?
    ADD [$31]                 ; 36A2 +Я ?
    ST BD                     ; 36A4 ↑В ?
    JMP .addk_3               ; 36A5 БП ?

.begin_fetch_and_save_a6:
    CALL fetch_and_save_a6    ; 36A7 ПВ ?
    ADD B5                    ; 36A9 +В ?
    ADDK 2                    ; 36AA +К ?
    ST [transfer_limit]       ; 36AB ↑Я ?

.retry_limit:
    CALL compare_workspace_with_limit ; 36AD ПВ ?
    BW2 .read_saved_token     ; 36AF УП2 ?
    CALL grammar_add_16_then_add_a1 ; 36B1 ПВ ?
    CALL begin_select_tape_write ; 36B3 ПВ ?
    ADD A1                    ; 36B5 +А ?
    ST [workspace_offset]     ; 36B6 ↑Я ?

.read_saved_token:
    CALL read_saved_token     ; 36B8 ПВ ?
    ADD A2                    ; 36BA +А ?
    ST A0                     ; 36BB ↑А ?
    ADD B3                    ; 36BC +В ?
    ST B2                     ; 36BD ↑В ?
    ADD B5                    ; 36BE +В ?
    ST BE                     ; 36BF ↑В ?
    ADD [workspace_offset]    ; 36C0 +Я ?
    ST A2                     ; 36C2 ↑А ?
    ADDK 1                    ; 36C3 +К ?
    ST B3                     ; 36C4 ↑В ?
    BANK                      ; 36C5 УСП ?
    CALL select_page_from_b2  ; 36C6 ПВ ?
    ADD A2                    ; 36C8 +А ?
    ST A1                     ; 36C9 ↑А ?
    CALL grammar_add_3        ; 36CA ПВ ?
    ADD A1                    ; 36CC +А ?
    ST [workspace_offset]     ; 36CD ↑Я ?
    ADD A6                    ; 36CF +А ?
    SUBK.ST 1                 ; 36D0 −К↑ ?
    BW2 .retry_limit          ; 36D1 УП2 ?

.check_argument:
    ADD [$3A]                 ; 36D3 +Я ?
    ST A6                     ; 36D5 ↑А ?
    CALL cassette_grammar_add_16_then_add_a1 ; 36D6 ПВ ?
    CALL begin_read_last_editor_byte ; 36D8 ПВ ?
    CALL decrement_b2         ; 36DA ПВ ?
    CALL advance_and_check_marker ; 36DC ПВ ?
    ADD [$41]                 ; 36DE +Я ?
    ST [expression_cell]      ; 36E0 ↑Я ?
    SUB A6                    ; 36E2 −А ?
    BW2 begin_scan_to_separator ; 36E3 УП2 ?
    RET                       ; 36E5 ВВ ?
    .byte $69, $25, $78, $3B  ; 36E6 unclassified

; Static call candidate. Bank selection and return path need a trace.
add_a5_into_operator_flag:
    ADD A5                    ; 36EA +А ?
    ST [$10]                  ; 36EB ↑Я ?
    SUBK 1                    ; 36ED −К ?
    RET                       ; 36EE ВВ ?
    .byte $31, $09, $14, $95, $31, $13, $6A, $3B ; 36EF unclassified

; inferred · Read the program position and workspace offset for transfer
load_line_and_workspace_offset:
    CALL restore_encoded_line_position ; 36F7 ПВ ?
    CALL load_workspace_offset_into_a1 ; 36F9 ПВ ?

; Recorded calls · read before write B5
subtract_1_from_b5:
    ADD B5                    ; 36FB +В
    SUBK 1                    ; 36FC −К
    CALL decrement_buffer_high_if_needed ; 36FD ПВ
    RET                       ; 36FF ВВ

.org $3700

; observed · Write through A2 then select the page in BB
; Recorded calls · read before write A2, BB, BD · changed on return A2
store_and_restore_page:
    ST [A2]                   ; 3700 ↑(А)
    CALL advance_destination_pointer ; 3701 ПВ
    ADD BB                    ; 3703 +В
    PAGE                      ; 3704 УСМ
    RET                       ; 3705 ВВ

; Recorded calls · read before write A7, BD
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
    BNW1 .st_be               ; 371E УП0
    CALL previous_byte_across_banks ; 3720 ПВ ?
    ADD A5                    ; 3722 +А ?

.st_be:
    ST BE                     ; 3723 ↑В
    ADD A7                    ; 3724 +А
    ST A0                     ; 3725 ↑А
    ADD BD                    ; 3726 +В
    ST B2                     ; 3727 ↑В

; probe-tape-load · first entry from $3727 with ACC $00
begin_read_editor_byte_and_retreat:
    CALL read_editor_byte_and_retreat ; 3728 ПВ
    ADD A5                    ; 372A +А
    XORI $1F                  ; 372B ДС
    BW1 .add_a1               ; 372D УП1
    ADD B5                    ; 372F +В ?
    ADDK.ST 1                 ; 3730 +К↑ ?
    JMP begin_read_editor_byte_and_retreat ; 3731 БП ?

.add_a1:
    ADD A1                    ; 3733 +А
    ST [workspace_offset]     ; 3734 ↑Я
    SUBK 1                    ; 3736 −К
    ST A2                     ; 3737 ↑А
    ADDK 1                    ; 3738 +К
    ST B3                     ; 3739 ↑В
    SUB BE                    ; 373A −В
    BW2 .call                 ; 373B УП2
    BANK                      ; 373D УСП ?
    CALL test_be_w2           ; 373E ПВ ?
    ADDK 1                    ; 3740 +К ?
    SUB A1                    ; 3741 −А ?
    BW2 begin_read_tape_setting ; 3742 УП2 ?
    ADD A0                    ; 3744 +А ?
    ST A7                     ; 3745 ↑А ?
    CALL add_b2_into_bd       ; 3746 ПВ ?
    BANK                      ; 3748 УСП ?
    CALL bias_cursor_by_minus_one ; 3749 ПВ ?

.call:
    CALL read_cursor_across_banks ; 374B ПВ
    RET                       ; 374D ВВ

; Recorded calls · read before write A3, B0, B6, BA, BC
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
    BW1 .add_a1               ; 3761 УП1
    CALL previous_byte_across_banks ; 3763 ПВ
    ADD A5                    ; 3765 +А
    SUBK 1                    ; 3766 −К
    ST [media_count]          ; 3767 ↑Я

.add_a1:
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
    CALL invoke_save_work_position ; 3782 ПВ
    ADD [saved_media_a1]      ; 3784 +Я
    ST A1                     ; 3786 ↑А
    ADD A1                    ; 3787 +А
    ANDI $10                  ; 3788 ∧
    BW1 .restore_cursor_and_registers ; 378A УП1
    ADD [media_setting]       ; 378C +Я
    ST [expression_cell]      ; 378E ↑Я
    ST [transfer_flag]        ; 3790 ↑Я
    CALL save_a0_then_add_expression_cell ; 3792 ПВ
    CALL return_after_transfer ; 3794 ПВ
    ADD [saved_media_a1]      ; 3796 +Я
    ST A1                     ; 3798 ↑А

.restore_cursor_and_registers:
    CALL restore_cursor_and_registers ; 3799 ПВ
    ADD [position_page]       ; 379B +Я
    ST B5                     ; 379D ↑В
    ADD [position_low]        ; 379E +Я
    ST B4                     ; 37A0 ↑В
    CALL read_cursor_across_banks ; 37A1 ПВ
    ADD.L A1                  ; 37A3 +МА
    ANDI $02                  ; 37A4 ∧
    BW1 .use_media_count      ; 37A6 УП1

.add_a5:
    ADD A5                    ; 37A8 +А ?
    SUB B4                    ; 37A9 −В ?
    ORI $00                   ; 37AA ∨ ?
    BW1 .use_media_count      ; 37AC УП1 ?
    CALL tape_previous_byte_across_banks ; 37AE ПВ ?
    JMP .add_a5               ; 37B0 БП ?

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

; catalog-manual-delimiter · first entry from $37BA with ACC $00
subtract_b5_from_a5:
    ADD A5                    ; 37C4 +А
    SUB B5                    ; 37C5 −В
    ORI $00                   ; 37C6 ∨
    BW1 mask_a1_with_10       ; 37C8 УП1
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

; catalog-factory-keyboard · first entry from $37BA with ACC $00
store_adjusted_a2_in_a7:
    ADD A2                    ; 37E0 +А
    ADDK 1                    ; 37E1 +К
    ST A7                     ; 37E2 ↑А
    BW2 .addk_1               ; 37E3 УП2
    JMP .add_b3               ; 37E5 БП ?

.addk_1:
    ADDK 1                    ; 37E7 +К

.add_b3:
    ADD B3                    ; 37E8 +В
    ST BD                     ; 37E9 ↑В

; catalog-factory-keyboard · first entry from $37E9 with ACC $00
mask_a1_with_10:
    ADD A1                    ; 37EA +А
    ANDI $10                  ; 37EB ∧
    BW1 begin_subtract_a4_from_a7 ; 37ED УП1
    CALL subtract_a4_from_workspace_offset ; 37EF ПВ

; Static call candidate. Bank selection and return path need a trace.
save_media_b4:
    ST [saved_b4]             ; 37F1 ↑Я ?
    BANK                      ; 37F3 УСП ?
    CALL bias_cursor_by_minus_one ; 37F4 ПВ ?
    RET                       ; 37F6 ВВ ?
    .byte $3F, $3F, $3F, $1D, $E9 ; 37F7 unclassified

begin_subtract_a4_from_a7:
    CALL subtract_a4_from_a7  ; 37FC ПВ ?
    CALL set_statement_marker ; 37FE ПВ ?
