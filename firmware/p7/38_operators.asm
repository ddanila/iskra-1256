; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3800

; Traced | writes $71
load_1_into_cell_71:
    ADDK 1                    ; 3800 +К
    ST [$71]                  ; 3801 ↑Я
    RET                       ; 3803 ВВ

; Traced | writes $1B
operators_add_3:
    ADDK 3                    ; 3804 +К
    ST.H A3                   ; 3805 ↑СА
    RET                       ; 3806 ВВ

; Traced | writes $10
load_1_into_cell_10:
    ADDK 1                    ; 3807 +К
    ST [$10]                  ; 3808 ↑Я
    RET                       ; 380A ВВ

; Traced | reads $2F
dispatch_by_bf:
    ADD BF                    ; 380B +В
    DISPATCH $38              ; 380C ПК
    .byte lo(load_a7_into_cell_17) ; 380E dispatch offset
    .byte lo(copy_a7_low_to_a7_high) ; 380F dispatch offset
    .byte $2F, $4E            ; 3810 unclassified

; Traced | reads $17,$1D,$1F,$3A | writes $17,$19,$1F,$2F
load_a7_into_cell_17:
    ADD A7                    ; 3812 +А
    ST [$17]                  ; 3813 ↑Я
    ST A7                     ; 3815 ↑А
    ST A1                     ; 3816 ↑А
    ADD [$3A]                 ; 3817 +Я
    ST.L A7                   ; 3819 ↑МА
    ADDK 1                    ; 381A +К
    ST BF                     ; 381B ↑В
    ADD.H A5                  ; 381C +СА
    XORI $03                  ; 381D ДС
    BNW1 begin_copy_a7_low_to_saved_start ; 381F УП0
    RET                       ; 3821 ВВ

; Traced | reads $17,$1D,$1F,$3A | writes $1F,$2F
copy_a7_low_to_a7_high:
    ADD.L A7                  ; 3822 +МА
    ST.H A7                   ; 3823 ↑СА
    ADD [$3A]                 ; 3824 +Я
    ST.L A7                   ; 3826 ↑МА
    ADDK 2                    ; 3827 +К
    ST BF                     ; 3828 ↑В
    ADD.H A5                  ; 3829 +СА
    XORI $03                  ; 382A ДС
    BNW1 begin_copy_a7_low_to_saved_start ; 382C УП0
    RET                       ; 382E ВВ ?
    .byte $B1, $25, $12, $F1, $A7, $D1, $97, $E7 ; 382F unclassified
    .byte $24, $3A, $D7, $6E, $CF, $A5, $20, $03 ; 3837 unclassified
    .byte $2D, $48            ; 383F unclassified

begin_copy_a7_low_to_saved_start:
    CALL copy_a7_low_to_saved_start ; 3841 ПВ
    ADD [$17]                 ; 3843 +Я
    ST A7                     ; 3845 ↑А
    ST BF                     ; 3846 ↑В
    RET                       ; 3847 ВВ
    .byte $91, $C1, $24, $12, $F1, $3B, $81, $E1 ; 3848 unclassified
    .byte $A7, $D1, $97, $E7, $24, $3A, $D7, $6F ; 3850 unclassified
    .byte $CF, $2F, $41       ; 3858 unclassified

; Traced | reads $10 | writes $2F
compare_cell_10_with_1:
    ADD [$10]                 ; 385B +Я
    SUBK 1                    ; 385D −К
    BNW1 .st_bf               ; 385E УП0
    CALL skip_square_tokens   ; 3860 ПВ

.st_bf:
    ST BF                     ; 3862 ↑В
    RET                       ; 3863 ВВ

; Traced
operators_add_1:
    ADDK 1                    ; 3864 +К

; observed · 9+3 enters here, also reached during editing
; Traced
plus_selector:
    ADDK 1                    ; 3865 +К

; observed · 9-3 enters one step later
; Traced
minus_selector:
    ADDK 1                    ; 3866 +К

; observed · 9*3 enters two steps later
; Traced
product_selector:
    ADDK 1                    ; 3867 +К

; observed · 9/3 enters last increment
; Traced
quotient_selector:
    ADDK 1                    ; 3868 +К

; observed · Save accumulated selector at $06
; Traced | writes $06,$2F
store_selector:
    ST [$06]                  ; 3869 ↑Я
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

; Traced | reads $19,$1A,$23,$25 | writes $19,$1A,$1F,$2D
invoke_save_work_position:
    BANK                      ; 3879 УСП
    CALL save_work_position   ; 387A ПВ
    ADD A2                    ; 387C +А
    ST A7                     ; 387D ↑А
    ADD B3                    ; 387E +В
    ST BD                     ; 387F ↑В

.add_a2:
    ADD A2                    ; 3880 +А
    SUB B5                    ; 3881 −В
    ST A2                     ; 3882 ↑А
    CALL decrement_buffer_high_if_needed ; 3883 ПВ
    CALL subtract_1_from_b5   ; 3885 ПВ
    ADD A1                    ; 3887 +А
    SUBK.ST 1                 ; 3888 −К↑
    BW2 .add_a2               ; 3889 УП2
    CALL load_a7_into_workspace_offset ; 388B ПВ
    RET                       ; 388D ВВ

; Traced | reads 8 addresses
subtract_a4_from_workspace_offset:
    ADD [workspace_offset]    ; 388E +Я
    SUB A4                    ; 3890 −А
    SUBK 1                    ; 3891 −К
    BW2 .add                  ; 3892 УП2
    ADD [$39]                 ; 3894 +Я
    SUB BE                    ; 3896 −В
    ORI $00                   ; 3897 ∨
    BW1 adjust_operator_cursor ; 3899 УП1

.add:
    ADD [workspace_offset]    ; 389B +Я ?
    ST A0                     ; 389D ↑А ?

.add_be:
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
    BW2 .add_a0               ; 38AA УП2 ?
    ADD BE                    ; 38AC +В ?
    SUB BD                    ; 38AD −В ?
    ORI $00                   ; 38AE ∨ ?
    BW1 resume_add_a0         ; 38B0 УП1 ?

.add_a0:
    ADD A0                    ; 38B2 +А ?
    SUBK.ST 1                 ; 38B3 −К↑ ?
    BW2 .add_a4               ; 38B4 УП2 ?
    ADD [$39]                 ; 38B6 +Я ?
    SUBK.ST 1                 ; 38B8 −К↑ ?

.add_a4:
    ADD A4                    ; 38B9 +А ?
    SUBK.ST 1                 ; 38BA −К↑ ?
    BW2 .add_be               ; 38BB УП2 ?
    ADD BE                    ; 38BD +В ?
    SUBK.ST 1                 ; 38BE −К↑ ?
    JMP .add_be               ; 38BF БП ?

resume_add_a0:
    ADD A0                    ; 38C1 +А ?
    ST A7                     ; 38C2 ↑А ?
    ADD [$39]                 ; 38C3 +Я ?
    ST BD                     ; 38C5 ↑В ?

; observed · Switch banks and adjust BD:A7
adjust_operator_cursor:
    BANK                      ; 38C6 УСП
    CALL bias_cursor_by_minus_one ; 38C7 ПВ
    ADD A7                    ; 38C9 +А
    SUB A2                    ; 38CA −А
    SUBK 1                    ; 38CB −К
    BW2 .add_bd               ; 38CC УП2
    ADD BD                    ; 38CE +В
    SUB B3                    ; 38CF −В
    ORI $00                   ; 38D0 ∨
    BW1 resume_begin_return_after_transfer ; 38D2 УП1

.add_bd:
    ADD BD                    ; 38D4 +В ?
    PAGE                      ; 38D5 УСМ ?
    ADDI $20                  ; 38D6 +С ?
    ST [A7]                   ; 38D8 ↑(А) ?
    JMP adjust_operator_cursor ; 38D9 БП ?

; Static candidate
subtract_a4_from_a7:
    ADD A7                    ; 38DB +А ?
    SUB A4                    ; 38DC −А ?
    SUBK 1                    ; 38DD −К ?
    BW2 .add_a7               ; 38DE УП2 ?
    ADD BD                    ; 38E0 +В ?
    SUB BE                    ; 38E1 −В ?
    ORI $00                   ; 38E2 ∨ ?
    BW1 .add_cell_65          ; 38E4 УП1 ?

.add_a7:
    ADD A7                    ; 38E6 +А ?
    SUBK 1                    ; 38E7 −К ?
    ST A2                     ; 38E8 ↑А ?
    BW2 .add_bd               ; 38E9 УП2 ?
    ADD BD                    ; 38EB +В ?
    SUBK.ST 1                 ; 38EC −К↑ ?

.add_bd:
    ADD BD                    ; 38ED +В ?
    ST B3                     ; 38EE ↑В ?
    ADD A4                    ; 38EF +А ?
    ST A7                     ; 38F0 ↑А ?
    ADD BE                    ; 38F1 +В ?
    ST BD                     ; 38F2 ↑В ?

.add_cell_65:
    ADD [$65]                 ; 38F3 +Я ?
    ST [$60]                  ; 38F5 ↑Я ?
    ADDK 1                    ; 38F7 +К ?
    ST [$6B]                  ; 38F8 ↑Я ?
    CALL save_a0_then_add_expression_cell ; 38FA ПВ ?

resume_begin_return_after_transfer:
    CALL begin_return_after_transfer ; 38FC ПВ
    CALL begin_read_count     ; 38FE ПВ ?
