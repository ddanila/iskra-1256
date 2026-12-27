; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Operator selection and precedence
; =================================

; Focus · Operator selection · Compare the arithmetic tokens at the dispatch ladder.
.org $3800

set_operator_mode:
    ADDK 1                    ; 3800 +К
    ST [operator_mode]        ; 3801 ↑Я
    RET                       ; 3803 ВВ

select_operator_class:
    ADDK 3                    ; 3804 +К
    ST.H A3                   ; 3805 ↑СА
    RET                       ; 3806 ВВ

load_1_into_operator_flag:
    ADDK 1                    ; 3807 +К
    ST [operator_flag]        ; 3808 ↑Я
    RET                       ; 380A ВВ

dispatch_by_bf:
    ADD BF                    ; 380B +В
    DISPATCH $38              ; 380C ПК
    .byte lo(save_operator_cursor) ; 380E dispatch offset
    .byte lo(copy_a7_low_to_a7_high) ; 380F dispatch offset
    .byte lo(save_operator_a1) ; 3810 dispatch offset via $380C
    .byte lo(shift_operator_digit) ; 3811 dispatch offset via $380C

save_operator_cursor:
    ADD A7                    ; 3812 +А
    ST [saved_operator_a7]    ; 3813 ↑Я
    ST A7                     ; 3815 ↑А
    ST A1                     ; 3816 ↑А
    ADD [operator_digit]      ; 3817 +Я
    ST.L A7                   ; 3819 ↑МА
    ADDK 1                    ; 381A +К
    ST BF                     ; 381B ↑В
; Enter directly from $3655 with A5 in ACC or fall through with zero.
; Return immediately if ACC + high(A5) equals three.
check_operator_sum:
    ADD.H A5                  ; 381C +СА
    XORI $03                  ; 381D ДС
    BNW1 begin_copy_a7_low_to_saved_start ; 381F УП0
    RET                       ; 3821 ВВ

copy_a7_low_to_a7_high:
    ADD.L A7                  ; 3822 +МА
    ST.H A7                   ; 3823 ↑СА
    ADD [operator_digit]      ; 3824 +Я
    ST.L A7                   ; 3826 ↑МА
    ADDK 2                    ; 3827 +К
    ST BF                     ; 3828 ↑В
    ADD.H A5                  ; 3829 +СА
    XORI $03                  ; 382A ДС
    BNW1 begin_copy_a7_low_to_saved_start ; 382C УП0
    RET                       ; 382E ВВ · p7-942

; Audit · p7-942
save_operator_a1:
    ADD A1                    ; 382F +А
    ST [saved_operator_a1]    ; 3830 ↑Я
    ST A1                     ; 3832 ↑А
    ADD.H A7                  ; 3833 +СА
    ST.L A1                   ; 3834 ↑МА
    ADD.L A7                  ; 3835 +МА
    ST.H A7                   ; 3836 ↑СА
    ADD [operator_digit]      ; 3837 +Я
    ST.L A7                   ; 3839 ↑МА
    ADDK 3                    ; 383A +К
    ST BF                     ; 383B ↑В
    ADD.H A5                  ; 383C +СА
    XORI $03                  ; 383D ДС
    BW1 restore_operator_a1   ; 383F УП1

begin_copy_a7_low_to_saved_start:
    CALL copy_a7_low_to_saved_start ; 3841 ПВ
    ADD [saved_operator_a7]   ; 3843 +Я
    ST A7                     ; 3845 ↑А
    ST BF                     ; 3846 ↑В
    RET                       ; 3847 ВВ

; Audit · p7-942
restore_operator_a1:
    ADD.L A1                  ; 3848 +МА
    ST B1                     ; 3849 ↑В
    ADD [saved_operator_a1]   ; 384A +Я
    ST A1                     ; 384C ↑А
    RET                       ; 384D ВВ

; Audit · p7-942
shift_operator_digit:
    ADD B1                    ; 384E +В
    ST.H A1                   ; 384F ↑СА
    ADD.H A7                  ; 3850 +СА
    ST.L A1                   ; 3851 ↑МА
    ADD.L A7                  ; 3852 +МА
    ST.H A7                   ; 3853 ↑СА
    ADD [operator_digit]      ; 3854 +Я
    ST.L A7                   ; 3856 ↑МА
    ADDK 4                    ; 3857 +К
    ST BF                     ; 3858 ↑В
    JMP begin_copy_a7_low_to_saved_start ; 3859 БП

compare_operator_flag_with_1:
    ADD [operator_flag]       ; 385B +Я
    SUBK 1                    ; 385D −К
    BNW1 .save_comparison     ; 385E УП0
    CALL skip_square_tokens   ; 3860 ПВ

.save_comparison:
    ST BF                     ; 3862 ↑В
    RET                       ; 3863 ВВ

bias_operator_selector:
    ADDK 1                    ; 3864 +К

; observed · 9+3 enters here, also reached during editing
plus_selector:
    ADDK 1                    ; 3865 +К

; observed · 9-3 enters one step later
minus_selector:
    ADDK 1                    ; 3866 +К

; observed · 9*3 enters two steps later
product_selector:
    ADDK 1                    ; 3867 +К

; observed · 9/3 enters last increment
quotient_selector:
    ADDK 1                    ; 3868 +К

; observed · Save accumulated selector at $06
store_selector:
    ST [end_marker]           ; 3869 ↑Я
    ST BF                     ; 386B ↑В
    RET                       ; 386C ВВ

; inferred · Copy the program pair B5:B4 to $38 and $37 and compare
restore_encoded_line_position:
    CALL fetch_program_pair   ; 386D ПВ ?
    ADD B4                    ; 386F +В ?
    ST [$37]                  ; 3870 ↑Я ?
    ADD B5                    ; 3872 +В ?
    ST [$38]                  ; 3873 ↑Я ?
    BANK                      ; 3875 УСП ?
    CALL compare_line_position ; 3876 ПВ ?
    RET                       ; 3878 ВВ ?

save_and_switch_cursor:
    BANK                      ; 3879 УСП
    CALL save_work_position   ; 387A ПВ
    ADD A2                    ; 387C +А
    ST A7                     ; 387D ↑А
    ADD B3                    ; 387E +В
    ST BD                     ; 387F ↑В

.reduce_buffer_count:
    ADD A2                    ; 3880 +А
    SUB B5                    ; 3881 −В
    ST A2                     ; 3882 ↑А
    CALL decrement_buffer_high_if_needed ; 3883 ПВ
    CALL subtract_1_from_b5   ; 3885 ПВ
    ADD A1                    ; 3887 +А
    SUBK.ST 1                 ; 3888 −К↑
    BW2 .reduce_buffer_count  ; 3889 УП2
    CALL save_workspace_cursor ; 388B ПВ
    RET                       ; 388D ВВ

move_workspace_bytes:
    ADD [workspace_offset]    ; 388E +Я
    SUB A4                    ; 3890 −А
    SUBK 1                    ; 3891 −К
    BW2 .load_destination     ; 3892 УП2
    ADD [$39]                 ; 3894 +Я
    SUB BE                    ; 3896 −В
    ORI $00                   ; 3897 ∨
    BW1 adjust_operator_cursor ; 3899 УП1

.load_destination:
    ADD [workspace_offset]    ; 389B +Я ?
    ST A0                     ; 389D ↑А ?

.copy_between_pages:
    ADD BE                    ; 389E +В ?
    PAGE                      ; 389F УСМ ?
    ADD [A4]                  ; 38A0 +(А) ?
    ST A1                     ; 38A1 ↑А ?
    ADD [$39]                 ; 38A2 +Я ?
    PAGE                      ; 38A4 УСМ ?
    ADD A1                    ; 38A5 +А ?
    ST [A0]                   ; 38A6 ↑(А) ?
    ADD A4                    ; 38A7 +А ?
    SUB A7                    ; 38A8 −А ?
    SUBK 1                    ; 38A9 −К ?
    BW2 .retreat_destination  ; 38AA УП2 ?
    ADD BE                    ; 38AC +В ?
    SUB BD                    ; 38AD −В ?
    ORI $00                   ; 38AE ∨ ?
    BW1 restore_operator_cursor ; 38B0 УП1 ?

.retreat_destination:
    ADD A0                    ; 38B2 +А ?
    SUBK.ST 1                 ; 38B3 −К↑ ?
    BW2 .retreat_source       ; 38B4 УП2 ?
    ADD [$39]                 ; 38B6 +Я ?
    SUBK.ST 1                 ; 38B8 −К↑ ?

.retreat_source:
    ADD A4                    ; 38B9 +А ?
    SUBK.ST 1                 ; 38BA −К↑ ?
    BW2 .copy_between_pages   ; 38BB УП2 ?
    ADD BE                    ; 38BD +В ?
    SUBK.ST 1                 ; 38BE −К↑ ?
    JMP .copy_between_pages   ; 38BF БП ?

restore_operator_cursor:
    ADD A0                    ; 38C1 +А ?
    ST A7                     ; 38C2 ↑А ?
    ADD [$39]                 ; 38C3 +Я ?
    ST BD                     ; 38C5 ↑В ?

; observed · Switch banks and adjust BD:A7
adjust_operator_cursor:
    BANK                      ; 38C6 УСП
    CALL retreat_program_cursor ; 38C7 ПВ
    ADD A7                    ; 38C9 +А
    SUB A2                    ; 38CA −А
    SUBK 1                    ; 38CB −К
    BW2 .write_padding_space  ; 38CC УП2
    ADD BD                    ; 38CE +В
    SUB B3                    ; 38CF −В
    ORI $00                   ; 38D0 ∨
    BW1 resume_finish_tape_transfer ; 38D2 УП1

.write_padding_space:
    ADD BD                    ; 38D4 +В · p7-318
    PAGE                      ; 38D5 УСМ · p7-318
    ADDI $20                  ; 38D6 +С · p7-318
    ST [A7]                   ; 38D8 ↑(А) · p7-318
    JMP adjust_operator_cursor ; 38D9 БП · p7-318

; Static call candidate. Bank selection and return path need a trace.
subtract_a4_from_a7:
    ADD A7                    ; 38DB +А ?
    SUB A4                    ; 38DC −А ?
    SUBK 1                    ; 38DD −К ?
    BW2 .retreat_cursor       ; 38DE УП2 ?
    ADD BD                    ; 38E0 +В ?
    SUB BE                    ; 38E1 −В ?
    ORI $00                   ; 38E2 ∨ ?
    BW1 .read_default         ; 38E4 УП1 ?

.retreat_cursor:
    ADD A7                    ; 38E6 +А ?
    SUBK 1                    ; 38E7 −К ?
    ST A2                     ; 38E8 ↑А ?
    BW2 .switch_cursors       ; 38E9 УП2 ?
    ADD BD                    ; 38EB +В ?
    SUBK.ST 1                 ; 38EC −К↑ ?

.switch_cursors:
    ADD BD                    ; 38ED +В ?
    ST B3                     ; 38EE ↑В ?
    ADD A4                    ; 38EF +А ?
    ST A7                     ; 38F0 ↑А ?
    ADD BE                    ; 38F1 +В ?
    ST BD                     ; 38F2 ↑В ?

.read_default:
    ADD [$65]                 ; 38F3 +Я ?
    ST [expression_cell]      ; 38F5 ↑Я ?
    ADDK 1                    ; 38F7 +К ?
    ST [transfer_flag]        ; 38F8 ↑Я ?
    CALL prepare_transfer_fields ; 38FA ПВ ?

resume_finish_tape_transfer:
    CALL finish_tape_transfer ; 38FC ПВ
    CALL begin_read_count     ; 38FE ПВ ?
