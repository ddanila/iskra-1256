; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Execution, mathematical names and runtime dispatch
; ==================================================

.org $2800

; observed · Read two consecutive bytes via the low selector into the high selector pair
; Recorded calls · changed on return A0, A1, A2, A7
load_pair_indirect:
    CALL split_pair_offsets   ; 2800 ПВ
    ADD A0                    ; 2802 +А
    ST A2                     ; 2803 ↑А
    ADD A2                    ; 2804 +А
    CALL read_pointed_byte    ; 2805 ПВ
    ST [A1]                   ; 2807 ↑(А)
    ADD A1                    ; 2808 +А
    ADDK.ST 1                 ; 2809 +К↑
    ADD A2                    ; 280A +А
    ADDK 1                    ; 280B +К
    CALL increment_pointer    ; 280C ПВ
    ADD A2                    ; 280E +А
    CALL read_pointed_byte    ; 280F ПВ
    ST [A1]                   ; 2811 ↑(А)
    ADD A2                    ; 2812 +А
    ADDK 1                    ; 2813 +К
    RET                       ; 2814 ВВ
    .byte $38, $38            ; 2815 unclassified

; observed · Write a pair through the low selector pointer
; Recorded calls · changed on return A0, A1, A2, A7, B0
store_pair_indirect:
    CALL split_pair_offsets   ; 2817 ПВ
    ADD A0                    ; 2819 +А
    ST A2                     ; 281A ↑А
    ADD [A1]                  ; 281B +(А)
    ST B0                     ; 281C ↑В
    ADD A2                    ; 281D +А
    CALL write_pointed_byte   ; 281E ПВ
    ADD A1                    ; 2820 +А
    ADDK.ST 1                 ; 2821 +К↑
    ADD A2                    ; 2822 +А
    ADDK 1                    ; 2823 +К
    CALL increment_pointer    ; 2824 ПВ
    ADD [A1]                  ; 2826 +(А)
    ST B0                     ; 2827 ↑В
    ADD A2                    ; 2828 +А
    CALL write_pointed_byte   ; 2829 ПВ
    ADD A2                    ; 282B +А
    ADDK 1                    ; 282C +К
    CALL decrement_pointer    ; 282D ПВ
    RET                       ; 282F ВВ
    .byte $23, $34, $26, $3B, $02, $02, $04, $04 ; 2830 unclassified
    .byte $04, $04, $04, $04, $04, $04, $03, $03 ; 2838 unclassified
    .byte $01, $01, $03, $04, $02, $01, $02, $01 ; 2840 unclassified
    .byte $02, $03, $03, $02, $02, $03, $01, $05 ; 2848 unclassified
    .byte $05, $01, $01, $01  ; 2850 unclassified

; Static call candidate. Bank selection and return path need a trace.
begin_add_size_high_into_a1:
    CALL add_size_high        ; 2854 ПВ ?
    ADD [pointer_8_high]      ; 2856 +Я ?
    ST A1                     ; 2858 ↑А ?
    ADD [pointer_8_low]       ; 2859 +Я ?
    ST A2                     ; 285B ↑А ?
    CALL add_register_pairs   ; 285C ПВ ?
    ADD A3                    ; 285E +А ?
    ST [pointer_8_high]       ; 285F ↑Я ?
    ADD A4                    ; 2861 +А ?
    ST [pointer_8_low]        ; 2862 ↑Я ?
    RET                       ; 2864 ВВ ?
    .byte $23, $0E, $25, $7A, $25, $7B, $23, $A3 ; 2865 unclassified
    .byte $00, $96, $2D, $81, $23, $8A, $09, $69 ; 286D unclassified
    .byte $23, $78, $00, $96, $2D, $89, $23, $A2 ; 2875 unclassified
    .byte $00, $38, $2F, $6B, $07, $0D, $00, $2A ; 287D unclassified
    .byte $C0, $30, $27, $98, $23, $4A, $09, $69 ; 2885 unclassified
    .byte $C4, $C5, $02, $36, $C0, $8F, $00, $D5 ; 288D unclassified
    .byte $2E, $99, $2F, $83, $8F, $00, $CA, $2E ; 2895 unclassified
    .byte $B2, $85, $68, $2D, $83, $6C, $C4, $8F ; 289D unclassified
    .byte $C0, $23, $78, $02, $3B, $23, $79, $00 ; 28A5 unclassified
    .byte $14, $00, $20, $2F, $8F, $84, $68, $2D ; 28AD unclassified
    .byte $A2, $6C, $C5, $2F, $A2, $B0, $20, $8F ; 28B5 unclassified
    .byte $2D, $CB, $23, $89, $70, $2E, $C6, $2F ; 28BD unclassified
    .byte $CD, $B0, $20, $80, $2D, $CD, $07, $0D ; 28C5 unclassified
    .byte $C0, $8F, $21, $0F, $08, $30, $23, $20 ; 28CD unclassified
    .byte $00, $38, $2F, $86  ; 28D5 unclassified

; catalog-product · first entry from $2E05 with ACC $00
begin_store_ba_and_clear_a2_with_3:
    ADDK 3                    ; 28D9 +К
    BANK                      ; 28DA УСП
    CALL begin_store_ba_and_clear_a2 ; 28DB ПВ
    ADDI $06                  ; 28DD +С
    ST [precision_digits]     ; 28DF ↑Я
    JMP .call                 ; 28E1 БП
    .byte $23, $0C, $25, $5B  ; 28E3 unclassified

.call:
    CALL initialize_workspace_pointers ; 28E7 ПВ
    ST [pointer_flag]         ; 28E9 ↑Я
    ADDK 2                    ; 28EB +К
    ST [interpreter_state]    ; 28EC ↑Я
    ST [numeric_mode]         ; 28EE ↑Я
    ST [runtime_mode]         ; 28F0 ↑Я
    CALL set_stack_top        ; 28F2 ПВ
    ST [console_mode]         ; 28F4 ↑Я
    ST [expression_mode]      ; 28F6 ↑Я
    ST [evaluation_flag]      ; 28F8 ↑Я
    CALL copy_pointer_with_e3 ; 28FA ПВ
    DISPATCH $29              ; 28FC ПК
    .byte lo(begin_poll_keyboard_across_banks) ; 28FE dispatch offset
    .byte $38                 ; 28FF unclassified

.org $2900

; observed · Set the descending stack pointer to $0FFC
set_stack_top:
    ADDI $0F                  ; 2900 +С
    ST [pointer_0_high]       ; 2902 ↑Я
    SUBK 4                    ; 2904 −К
    ST [pointer_0_low]        ; 2905 ↑Я
    RET                       ; 2907 ВВ

; catalog-dryer · first entry from $28FC with ACC $00
begin_poll_keyboard_across_banks:
    CALL poll_keyboard_across_banks ; 2908 ПВ

; catalog-dryer · first entry from $15FD with ACC $00
read_pointer_two_then_copy_acc_to_bf:
    CALL read_pointer_two     ; 290A ПВ
    CALL copy_acc_to_bf       ; 290C ПВ
    ST [execution_code]       ; 290E ↑Я
    ADD.L A0                  ; 2910 +МА
    ST A4                     ; 2911 ↑А
    ST B0                     ; 2912 ↑В
    ADD.H A0                  ; 2913 +СА
    ST [code_high]            ; 2914 ↑Я
    CALL advance_pointer_two  ; 2916 ПВ
    ADD.H A0                  ; 2918 +СА
    DISPATCH $29              ; 2919 ПК
    .byte lo(select_push_expression) ; 291B dispatch offset
    .byte lo(select_push_expression) ; 291C possible offset for $2919
    .byte lo(select_dispatch_by_a4) ; 291D dispatch offset
    .byte lo(route_expression_action) ; 291E dispatch offset
    .byte lo(compare_numeric_mode_two) ; 291F dispatch offset
    .byte lo(select_compare_a4_with_ten) ; 2920 dispatch offset
    .byte lo(compare_numeric_mode_two) ; 2921 possible offset for $2919
    .byte lo(compare_numeric_mode_two) ; 2922 possible offset for $2919
    .byte lo(dispatch_to_page_36) ; 2923 dispatch offset
    .byte lo(select_add_a4)   ; 2924 dispatch offset
    .byte lo(select_store_current_byte) ; 2925 dispatch offset
    .byte lo(route_marked_expression) ; 2926 dispatch offset
    .byte lo(select_compare_a4_with_two) ; 2927 dispatch offset
    .byte lo(select_save_operand_class) ; 2928 dispatch offset
    .byte lo(route_marked_operand) ; 2929 dispatch offset
    .byte lo(compare_numeric_mode_two) ; 292A dispatch offset

; catalog-dryer · first entry from $3529 with ACC $00
compare_numeric_mode_two:
    ADD [numeric_mode]        ; 292B +Я
    XORI $02                  ; 292D ДС
    BNW1 begin_poll_keyboard_across_banks ; 292F УП0
    ADD [evaluation_flag]     ; 2931 +Я ?
    SUBK 1                    ; 2933 −К ?
    BNW1 .use_code  ; 2934 УП0 ?
    ST [evaluation_flag]      ; 2936 ↑Я ?
    JMP begin_poll_keyboard_across_banks ; 2938 БП ?

.use_code:
    ADD [execution_code]      ; 293A +Я ?
    ST A0                     ; 293C ↑А ?
    ADD [code_high]           ; 293D +Я ?
    DISPATCH $29              ; 293F ПК ?
    .byte $08, $08, $51, $51, $51, $51, $51, $51 ; 2941 unclassified
    .byte $08, $56, $93, $93, $5A, $51, $51, $51 ; 2949 unclassified
    .byte $B0, $01, $87, $2F, $08, $23, $2C, $2F ; 2951 unclassified
    .byte $52, $90, $09, $7D, $2F, $52 ; 2959 unclassified

; observed · Copy ACC into A0 and BF then return its value
; Recorded calls · changed on return BF
copy_acc_to_bf:
    ST A0                     ; 295F ↑А
    ADD A0                    ; 2960 +А
    ST BF                     ; 2961 ↑В
    ADD A0                    ; 2962 +А
    RET                       ; 2963 ВВ

; observed · Undo the intermediate pointer increment after reading a pair
; Recorded calls · changed on return A0, A1, A2, A7
load_pair_and_rewind:
    CALL load_pair_indirect   ; 2964 ПВ
    CALL decrement_pointer    ; 2966 ПВ
    RET                       ; 2968 ВВ

; observed · Advance past both bytes of the pair
; Recorded calls · changed on return A1, A2, A7
load_pair_and_advance:
    CALL load_pair_indirect   ; 2969 ПВ
    CALL increment_pointer    ; 296B ПВ
    RET                       ; 296D ВВ

; Recorded calls · read before write A6, A7 · changed on return A6, A7, B0
load_08_into_b0:
    ADDI $08                  ; 296E +С
    ST B0                     ; 2970 ↑В
    PAGE                      ; 2971 УСМ

.add_via_a6:
    ADD [A6]                  ; 2972 +(А)
    ST [A7]                   ; 2973 ↑(А)
    ADD A6                    ; 2974 +А
    ADDK.ST 1                 ; 2975 +К↑
    ADD A7                    ; 2976 +А
    ADDK.ST 1                 ; 2977 +К↑
    ADD B0                    ; 2978 +В
    ADDK.ST 1                 ; 2979 +К↑
    BNW1 .add_via_a6          ; 297A УП0
    RET                       ; 297C ВВ
    .byte $21, $0F, $23, $83, $26, $3B, $28, $29 ; 297D unclassified
    .byte $2A, $2F, $2E, $45, $46, $58, $48, $49 ; 2985 unclassified
    .byte $5B, $5B, $28, $28, $28, $28, $B0, $21 ; 298D unclassified
    .byte $7F, $F0, $B0, $20, $22, $2D, $08, $2F ; 2995 unclassified
    .byte $51                 ; 299D unclassified

; observed · Copy through A6 into the block at $90 and save B2
copy_to_decimal_workspace:
    ST A6                     ; 299E ↑А
    ADDI $90                  ; 299F +С
    ST A7                     ; 29A1 ↑А
    CALL load_08_into_b0      ; 29A2 ПВ
    ADD B2                    ; 29A4 +В
    ST [saved_execution_b2]   ; 29A5 ↑Я
    RET                       ; 29A7 ВВ

; Static candidate | writes $1E,$1F
; Static call candidate. Bank selection and return path need a trace.
add_saved_execution_b2_into_b3:
    ADD [saved_execution_b2]  ; 29A8 +Я ?
    ST B3                     ; 29AA ↑В ?
    ST [$90]                  ; 29AB ↑Я ?
    ADDI $08                  ; 29AD +С ?
    JMP execution_st_a7       ; 29AF БП ?

; catalog-dryer · from $3C31 to RET $29BC · ACC $00 → $00
restore_execution_b2:
    ADD [saved_execution_b2]  ; 29B1 +Я
    ST B2                     ; 29B3 ↑В
    ST [$90]                  ; 29B4 ↑Я

execution_st_a7:
    ST A7                     ; 29B6 ↑А
    ADDI $90                  ; 29B7 +С
    ST A6                     ; 29B9 ↑А
    CALL load_08_into_b0      ; 29BA ПВ
    RET                       ; 29BC ВВ

; catalog-boiler · first entry from $2919 with ACC $00
; Dispatch $2919 index $05
select_compare_a4_with_ten:
    ADDK 1                    ; 29BD +К

; catalog-dryer · first entry from $29BD with ACC $01
; Dispatch $2919 index $00
select_push_expression:
    ADDK 1                    ; 29BE +К

; catalog-dryer · first entry from $2919 with ACC $00
; Dispatch $2919 index $02
select_dispatch_by_a4:
    ADDK 1                    ; 29BF +К

; catalog-dryer · first entry from $29BF with ACC $01
; Dispatch $2919 index $03
route_expression_action:
    DISPATCH $35              ; 29C0 ПК
    .byte lo(compare_a4_with_ten) ; 29C2 dispatch offset
    .byte lo(dispatch_by_a4)  ; 29C3 dispatch offset
    .byte lo(save_expression_and_read_token) ; 29C4 dispatch offset
    .byte lo(compare_0a_with_a4) ; 29C5 dispatch offset

; catalog-dryer · first entry from $2919 with ACC $00
dispatch_to_page_36:
    DISPATCH $36              ; 29C6 ПК
    .byte lo(compare_09_with_a4) ; 29C8 dispatch offset

; catalog-dryer · first entry from $2919 with ACC $00
; Dispatch $2919 index $09
select_add_a4:
    ADDK 1                    ; 29C9 +К

; catalog-dryer · first entry from $29C9 with ACC $01
; Dispatch $2919 index $0A
select_store_current_byte:
    ADDK 1                    ; 29CA +К

; catalog-dryer · first entry from $29CA with ACC $02
; Dispatch $2919 index $0B
route_marked_expression:
    DISPATCH $37              ; 29CB ПК
    .byte lo(dispatch_marked_expression) ; 29CD dispatch offset
    .byte lo(load_a4_into_current_byte) ; 29CE dispatch offset
    .byte lo(expressions_add_a4) ; 29CF dispatch offset

; catalog-dryer · first entry from $2919 with ACC $00
; Dispatch $2919 index $0C
select_compare_a4_with_two:
    ADDK 1                    ; 29D0 +К

; catalog-dryer · first entry from $29D0 with ACC $01
; Dispatch $2919 index $0D
select_save_operand_class:
    ADDK 1                    ; 29D1 +К

; catalog-dryer · first entry from $2919 with ACC $00
; Dispatch $2919 index $0E
route_marked_operand:
    DISPATCH $38              ; 29D2 ПК
    .byte lo(dispatch_marked_operand) ; 29D4 dispatch offset
    .byte lo(load_a4_into_evaluation_selector) ; 29D5 dispatch offset
    .byte lo(compare_a4_with_02) ; 29D6 dispatch offset

; catalog-dryer · from $3192 to RET $29E1 · ACC $00 → $00
pop_pair_with_68:
    ADDI $68                  ; 29D7 +С
    CALL pop_pair             ; 29D9 ПВ
    ADDK 1                    ; 29DB +К
    ST [workspace_mode]       ; 29DC ↑Я
    ADDK 1                    ; 29DE +К
    ST [workspace_flag]       ; 29DF ↑Я
    RET                       ; 29E1 ВВ

; Recorded calls · changed on return A0, A1, A2, A7, B0
add_low_digit_with_52:
    ADDI $52                  ; 29E2 +С
    CALL add_low_digit        ; 29E4 ПВ
    ADDI $85                  ; 29E6 +С
    CALL store_pair_indirect  ; 29E8 ПВ
    RET                       ; 29EA ВВ

; Recorded calls · changed on return A0, A1, A7, B0, BE
add_expression_state_into_be:
    ADD [expression_state]    ; 29EB +Я
    ST BE                     ; 29ED ↑В

; observed · Copy a pointer, append BE and pass the next pair to the writer
; Recorded calls · read before write BE · changed on return A0, A1, A7, B0
append_be_and_pair:
    CALL copy_pointer_three_to_eight ; 29EE ПВ
    ADD BE                    ; 29F0 +В
    CALL append_byte          ; 29F1 ПВ
    ADDI $72                  ; 29F3 +С
    CALL append_pair          ; 29F5 ПВ
    RET                       ; 29F7 ВВ

; catalog-dryer · from $2C8D to RET $29FF · ACC $00 → $FF
execution_add_control_flags:
    ADD [control_flags]       ; 29F8 +Я
    ST A6                     ; 29FA ↑А
    ADD [selector_count]      ; 29FB +Я
    SUB.L A6                  ; 29FD −МА
    SUBK 1                    ; 29FE −К
    RET                       ; 29FF ВВ

.org $2A00

; catalog-dryer · first entry from $2581 with ACC $00
read_expression_mode_into_b6:
    ADD [expression_mode]     ; 2A00 +Я
    ST B6                     ; 2A02 ↑В
    ADD [workspace_offset]    ; 2A03 +Я
    ADDI $60                  ; 2A05 +С
    DISPATCH $2C              ; 2A07 ПК
    .byte lo(push_stacked_code) ; 2A09 dispatch offset
    .byte lo(append_marker_8d) ; 2A0A dispatch offset
    .byte lo(execution_add_expression_state) ; 2A0B dispatch offset
    .byte lo(prepare_selector_8a) ; 2A0C dispatch offset
    .byte $23                 ; 2A0D unclassified
    .byte lo(copy_pointer_nine_to_ten) ; 2A0E dispatch offset
    .byte lo(decrement_before_translation) ; 2A0F dispatch offset
    .byte $41                 ; 2A10 unclassified
    .byte lo(restore_stacked_code) ; 2A11 dispatch offset
    .byte lo(retreat_workspace_pointer) ; 2A12 dispatch offset
    .byte lo(test_workspace_ready) ; 2A13 dispatch offset
    .byte lo(store_selector_count_and_clear_workspace_mode) ; 2A14 dispatch offset
    .byte lo(increment_unless_wrapped) ; 2A15 dispatch offset
    .byte lo(pop_pair_with_76) ; 2A16 dispatch offset
    .byte lo(push_byte_with_selector_count) ; 2A17 dispatch offset
    .byte lo(fetch_pair_66_into_selector_count) ; 2A18 dispatch offset
    .byte lo(select_next_token_action) ; 2A19 dispatch offset
    .byte lo(select_append_be_and_pair) ; 2A1A dispatch offset
    .byte lo(select_reset_workspace) ; 2A1B dispatch offset
    .byte lo(route_by_current_token) ; 2A1C dispatch offset
    .byte lo(dispatch_to_page_2d) ; 2A1D dispatch offset
    .byte lo(decrement_pointer_with_79) ; 2A1E dispatch offset
    .byte lo(load_current_byte_into_execution_mode) ; 2A1F dispatch offset
    .byte lo(select_saved_byte_into_a6) ; 2A20 dispatch offset
    .byte lo(select_current_byte_into_a6) ; 2A21 dispatch offset

; catalog-boiler · from $3186 to RET $2A2F · ACC $00 → $00
test_bc_w2:
    SUB BC                    ; 2A22 −В
    BW2 .invoke_mask_be_with_7f ; 2A23 УП2
    CALL test_control_bit_four ; 2A25 ПВ ?
    BNW1 .invoke_mask_be_with_7f ; 2A27 УП0 ?
    ADDI $39                  ; 2A29 +С ?
    CALL save_b0_then_addk_1  ; 2A2B ПВ ?

.invoke_mask_be_with_7f:
    CALL mask_be_with_7f      ; 2A2D ПВ
    RET                       ; 2A2F ВВ

; catalog-dryer · from $32BA to RET $2A48 · ACC $00 → $00
begin_advance_pointer_four_by_two:
    CALL advance_pointer_four_by_two ; 2A30 ПВ

repeat_begin_load_bf_from_pointer_four:
    CALL begin_load_bf_from_pointer_four ; 2A32 ПВ
    ADDI $7F                  ; 2A34 +С
    SUB BF                    ; 2A36 −В
    BW2 repeat_begin_load_bf_from_pointer_four ; 2A37 УП2
    ADD BF                    ; 2A39 +В
    XORI $83                  ; 2A3A ДС
    BNW1 load_pair_and_advance_with_c4 ; 2A3C УП0

; Static candidate | reads $2F
; Static call candidate. Bank selection and return path need a trace.
add_low_digit_with_43:
    ADDI $43                  ; 2A3E +С ?
    CALL add_low_digit        ; 2A40 ПВ ?
    JMP repeat_begin_load_bf_from_pointer_four ; 2A42 БП ?

load_pair_and_advance_with_c4:
    ADDI $C4                  ; 2A44 +С
    CALL load_pair_and_advance ; 2A46 ПВ
    RET                       ; 2A48 ВВ

; catalog-dryer · from $3F4D to RET $2A4D · ACC $00 → $00
execution_fetch_pair_66:
    CALL fetch_stack_pointer  ; 2A49 ПВ
    ST [control_flags]        ; 2A4B ↑Я
    RET                       ; 2A4D ВВ

; catalog-dryer · from $2AFB to RET $2A56 · ACC $00 → $00
execution_add_be:
    ADD BE                    ; 2A4E +В
    ORI $20                   ; 2A4F ∨

repeat_st_b0:
    ST B0                     ; 2A51 ↑В

; Recorded calls · read before write B0 · changed on return A0, A7
write_pointed_byte_with_76:
    ADDI $76                  ; 2A52 +С
    CALL write_pointed_byte   ; 2A54 ПВ
    RET                       ; 2A56 ВВ

; inferred · Set bit six of BE in ACC and rejoin the control path
set_be_control_bit:
    ADD BE                    ; 2A57 +В ?
    ORI $40                   ; 2A58 ∨ ?
    JMP repeat_st_b0          ; 2A5A БП ?

; Recorded calls · read before write B7 · changed on return A6
begin_load_control_flags_into_a6:
    CALL load_control_flags_into_a6 ; 2A5C ПВ
    ADD B7                    ; 2A5E +В
    ST [execution_mode]       ; 2A5F ↑Я
    RET                       ; 2A61 ВВ

; Recorded calls · changed on return A0, A7, B7
copy_pointer_with_46:
    ADDI $46                  ; 2A62 +С

; catalog-dryer · first entry from $2A62 with ACC $46
copy_pointer_then_read_pointer_four:
    CALL copy_pointer         ; 2A64 ПВ
    CALL read_pointer_four    ; 2A66 ПВ
    ST [tagged_code]          ; 2A68 ↑Я
    CALL advance_pointer_four ; 2A6A ПВ
    CALL read_pointer_four    ; 2A6C ПВ
    ST [control_flags]        ; 2A6E ↑Я
    ADD [tagged_code]         ; 2A70 +Я
    ANDI low_nibble_mask      ; 2A72 ∧
    ST B7                     ; 2A74 ↑В
    RET                       ; 2A75 ВВ

; Static call candidate. Bank selection and return path need a trace.
subtract_b7_from_execution_mode:
    ADD [execution_mode]      ; 2A76 +Я ?
    SUB B7                    ; 2A78 −В ?
    SUBK 1                    ; 2A79 −К ?
    BW1 save_b0_then_addk_1_with_30 ; 2A7A УП1 ?
    CALL sum_expression_bit_five_and_control_flags ; 2A7C ПВ ?
    RET                       ; 2A7E ВВ ?

save_b0_then_addk_1_with_30:
    ADDI $30                  ; 2A7F +С ?

begin_save_b0_then_addk_1:
    CALL save_b0_then_addk_1  ; 2A81 ПВ ?
    CALL set_pointer_four     ; 2A83 ПВ ?
    RET                       ; 2A85 ВВ ?

; catalog-boiler · from $2AEE to RET $2A91 · ACC $00 → $00
sum_expression_bit_five_and_control_flags:
    ADD [expression_bit_five] ; 2A86 +Я
    ADD [control_flags]       ; 2A88 +Я
    ANDI $20                  ; 2A8A ∧
    BW1 .done                 ; 2A8C УП1
    ADDK 1                    ; 2A8E +К ?
    JMP save_b0_then_addk_1_with_30 ; 2A8F БП ?

.done:
    RET                       ; 2A91 ВВ

; catalog-boiler · from $37A6 to RET $2AB1 · ACC $00 → $00
execution_load_bf_from_pointer_four:
    CALL load_bf_from_pointer_four ; 2A92 ПВ
    ADDI $7F                  ; 2A94 +С
    SUB BF                    ; 2A96 −В
    BW2 .call                 ; 2A97 УП2
    ADD BF                    ; 2A99 +В
    ADDI $70                  ; 2A9A +С
    BW2 .call                 ; 2A9C УП2
    ADD BF                    ; 2A9E +В
    ANDI low_nibble_mask      ; 2A9F ∧
    ST B7                     ; 2AA1 ↑В
    ADD B7                    ; 2AA2 +В
    XORI $0E                  ; 2AA3 ДС
    BNW1 .done                ; 2AA5 УП0
    ADDI $43                  ; 2AA7 +С ?
    CALL add_low_digit        ; 2AA9 ПВ ?
    JMP execution_load_bf_from_pointer_four ; 2AAB БП ?

.call:
    CALL advance_pointer_four ; 2AAD ПВ ?
    JMP execution_load_bf_from_pointer_four ; 2AAF БП ?

.done:
    RET                       ; 2AB1 ВВ

; catalog-boiler · from $3B8C to RET $2AF0 · ACC $00 → $00
execution_pop_pointer_four:
    CALL pop_pointer_four     ; 2AB2 ПВ
    ADDI $6E                  ; 2AB4 +С
    CALL test_pair_zero       ; 2AB6 ПВ
    BW1 .done                 ; 2AB8 УП1
    CALL copy_pointer_with_46 ; 2ABA ПВ
    CALL test_control_bit_seven ; 2ABC ПВ
    BW1 .check_argument       ; 2ABE УП1
    ADD [expression_flag_a]   ; 2AC0 +Я ?
    SUBK 1                    ; 2AC2 −К ?
    BW2 .add_execution_mode   ; 2AC3 УП2 ?
    SUB B6                    ; 2AC5 −В ?
    BW2 .addi_3b              ; 2AC6 УП2 ?
    ADD B7                    ; 2AC8 +В ?
    XORI $02                  ; 2AC9 ДС ?
    BW1 .call                 ; 2ACB УП1 ?

.addi_3b:
    ADDI $3B                  ; 2ACD +С ?
    JMP begin_save_b0_then_addk_1 ; 2ACF БП ?

.add_execution_mode:
    ADD [execution_mode]      ; 2AD1 +Я ?
    XORI $01                  ; 2AD3 ДС ?
    BNW1 .repeat              ; 2AD5 УП0 ?
    ADDK 4                    ; 2AD7 +К ?
    ST [execution_mode]       ; 2AD8 ↑Я ?

.repeat:
    CALL subtract_b7_from_execution_mode ; 2ADA ПВ ?

.done:
    RET                       ; 2ADC ВВ ?

.check_argument:
    ADD [expression_flag_a]   ; 2ADD +Я
    XORI $00                  ; 2ADF ДС
    BW1 .call                 ; 2AE1 УП1
    ADD [execution_mode]      ; 2AE3 +Я ?
    XORI $04                  ; 2AE5 ДС ?
    BNW1 .repeat              ; 2AE7 УП0 ?
    ADD [selector_count]      ; 2AE9 +Я ?
    SUBK 1                    ; 2AEB −К ?
    BW1 .repeat               ; 2AEC УП1 ?

.call:
    CALL sum_expression_bit_five_and_control_flags ; 2AEE ПВ
    RET                       ; 2AF0 ВВ

; catalog-dryer · from $2C95 to RET $2AFD · ACC $00 → $00
sum_control_flags_and_selector_count:
    ADD [control_flags]       ; 2AF1 +Я
    ADD [selector_count]      ; 2AF3 +Я
    ST [control_flags]        ; 2AF5 ↑Я
    ADD [control_flags]       ; 2AF7 +Я
    CALL write_pointer_four   ; 2AF9 ПВ
    CALL execution_add_be     ; 2AFB ПВ
    RET                       ; 2AFD ВВ
    .byte $38, $38            ; 2AFE unclassified

.org $2B00
; Function names are contiguous. $2BA0 fetches letters and $2B90 reads
; the length in the low nibble. Bit four distinguishes the first 13 entries.
function_arcsin:
    .iskra "ARCSIN"           ; 2B00
function_arccos:
    .iskra "ARCCOS"           ; 2B06
function_arctan:
    .iskra "ARCTAN"           ; 2B0C
function_sh:
    .iskra "SH"               ; 2B12
function_ch:
    .iskra "CH"               ; 2B14
function_th:
    .iskra "TH"               ; 2B16
function_sqrt:
    .iskra "SQRT"             ; 2B18
function_exp:
    .iskra "EXP"              ; 2B1C
function_sin:
    .iskra "SIN"              ; 2B1F
function_cos:
    .iskra "COS"              ; 2B22
function_tan:
    .iskra "TAN"              ; 2B25
function_ln:
    .iskra "LN"               ; 2B28
function_abs:
    .iskra "ABS"              ; 2B2A
function_sign:
    .iskra "SIGN"             ; 2B2D
function_entier:
    .iskra "ENTIER"           ; 2B31
function_lengths:
    .byte $16                 ; 2B37 ARCSIN
    .byte $16                 ; 2B38 ARCCOS
    .byte $16                 ; 2B39 ARCTAN
    .byte $12                 ; 2B3A SH
    .byte $12                 ; 2B3B CH
    .byte $12                 ; 2B3C TH
    .byte $14                 ; 2B3D SQRT
    .byte $13                 ; 2B3E EXP
    .byte $13                 ; 2B3F SIN
    .byte $13                 ; 2B40 COS
    .byte $13                 ; 2B41 TAN
    .byte $12                 ; 2B42 LN
    .byte $13                 ; 2B43 ABS
    .byte $04                 ; 2B44 SIGN
    .byte $06                 ; 2B45 ENTIER

; catalog-product · from $2E85 to RET $2B56 · ACC $00 → $00
store_bb_and_clear_bd:
    ST BB                     ; 2B46 ↑В
    ST BD                     ; 2B47 ↑В

.repeat:
    CALL subtract_low_digit_with_82 ; 2B48 ПВ
    SUB A3                    ; 2B4A −А
    BNW1 .add_expression_state ; 2B4B УП0
    ADD BE                    ; 2B4D +В
    ANDI $20                  ; 2B4E ∧
    ST BD                     ; 2B50 ↑В
    ADD BE                    ; 2B51 +В
    ANDI $40                  ; 2B52 ∧
    BNW1 .add_bc              ; 2B54 УП0
    RET                       ; 2B56 ВВ

.add_bc:
    ADD BC                    ; 2B57 +В
    ADDK.ST 1                 ; 2B58 +К↑
    JMP .repeat               ; 2B59 БП

.add_expression_state:
    ADD [expression_state]    ; 2B5B +Я
    SUB A3                    ; 2B5D −А
    SUBK 1                    ; 2B5E −К
    BW1 .repeat               ; 2B5F УП1
    ADDI $AC                  ; 2B61 +С
    CALL copy_pointer         ; 2B63 ПВ
    ADD [expression_state]    ; 2B65 +Я
    ORI $40                   ; 2B67 ∨
    CALL subtract_low_digit   ; 2B69 ПВ

.retry_read_pointer_four:
    CALL read_pointer_four    ; 2B6B ПВ
    ST A4                     ; 2B6D ↑А
    ADDI $7E                  ; 2B6E +С
    CALL read_pointed_byte    ; 2B70 ПВ
    SUB A4                    ; 2B72 −А
    SUBK 1                    ; 2B73 −К
    BW2 .repeat               ; 2B74 УП2
    CALL advance_pointer_four ; 2B76 ПВ
    ADDI $7F                  ; 2B78 +С
    CALL increment_pointer    ; 2B7A ПВ
    ADD A3                    ; 2B7C +А
    SUBK.ST 1                 ; 2B7D −К↑
    SUB A3                    ; 2B7E −А
    BNW1 .retry_read_pointer_four ; 2B7F УП0
    CALL mask_be_with_80      ; 2B81 ПВ
    ADDI $80                  ; 2B83 +С
    ST BB                     ; 2B85 ↑В
    RET                       ; 2B86 ВВ

; Recorded calls · changed on return A3, B3, B5, BE
store_b3_and_clear_b5:
    ST B3                     ; 2B87 ↑В
    ST B5                     ; 2B88 ↑В

.add_b3:
    ADD B3                    ; 2B89 +В
    ADDK 1                    ; 2B8A +К
    BW1 .done                 ; 2B8B УП1
    ADDI $37                  ; 2B8D +С
    ADD B3                    ; 2B8F +В
    TABLE                     ; 2B90 ТАБ
    ST BE                     ; 2B91 ↑В
    ST A3                     ; 2B92 ↑А
    ADD BE                    ; 2B93 +В
    ST.L A3                   ; 2B94 ↑МА
    ADD [expression_state]    ; 2B95 +Я
    SUB A3                    ; 2B97 −А
    SUBK 1                    ; 2B98 −К
    BW1 .increment_b3         ; 2B99 УП1
    ADDI $AC                  ; 2B9B +С
    CALL copy_pointer         ; 2B9D ПВ

.add_b5:
    ADD B5                    ; 2B9F +В
    TABLE                     ; 2BA0 ТАБ
    ST A4                     ; 2BA1 ↑А
    ADDI $7E                  ; 2BA2 +С
    CALL read_pointed_byte    ; 2BA4 ПВ
    SUB A4                    ; 2BA6 −А
    SUBK 1                    ; 2BA7 −К
    BW2 .increment_b3         ; 2BA8 УП2
    ADDI $7F                  ; 2BAA +С
    CALL increment_pointer    ; 2BAC ПВ
    ADD B5                    ; 2BAE +В
    ADDK.ST 1                 ; 2BAF +К↑
    ADD A3                    ; 2BB0 +А
    SUBK.ST 1                 ; 2BB1 −К↑
    SUB A3                    ; 2BB2 −А
    BNW1 .add_b5              ; 2BB3 УП0
    ST [expression_bit_five]  ; 2BB5 ↑Я
    ADD BE                    ; 2BB7 +В
    ANDI $10                  ; 2BB8 ∧
    ST [expression_bit_four]  ; 2BBA ↑Я
    ADD [expression_bit_four] ; 2BBC +Я
    ADD B3                    ; 2BBE +В
    ST [control_flags]        ; 2BBF ↑Я
    ADDK 1                    ; 2BC1 +К
    ST [execution_mode]       ; 2BC2 ↑Я

.done:
    RET                       ; 2BC4 ВВ

.increment_b3:
    ADD B3                    ; 2BC5 +В
    ADDK.ST 1                 ; 2BC6 +К↑
    ADD B5                    ; 2BC7 +В
    ADD A3                    ; 2BC8 +А
    ST B5                     ; 2BC9 ↑В
    JMP .add_b3               ; 2BCA БП

; catalog-product · from $2B48 to RET $2BE5 · ACC $00 → $00
subtract_low_digit_with_82:
    ADDI $82                  ; 2BCC +С
    CALL subtract_low_digit   ; 2BCE ПВ
    ADDI $48                  ; 2BD0 +С
    CALL load_pair_and_rewind ; 2BD2 ПВ
    ADDI $77                  ; 2BD4 +С
    CALL decrement_pointer    ; 2BD6 ПВ
    ADDI $76                  ; 2BD8 +С
    CALL read_pointed_byte    ; 2BDA ПВ
    ST BE                     ; 2BDC ↑В
    ADD BE                    ; 2BDD +В
    XORI $80                  ; 2BDE ДС
    BW1 subtract_low_digit_with_82 ; 2BE0 УП1
    ST A3                     ; 2BE2 ↑А
    ADD BE                    ; 2BE3 +В
    ST.L A3                   ; 2BE4 ↑МА
    RET                       ; 2BE5 ВВ

; Recorded calls · read before write BE · changed on return A0, A7, B7, B8, BA
mask_be_with_80:
    ADD BE                    ; 2BE6 +В
    ANDI sign_bit             ; 2BE7 ∧
    ST B8                     ; 2BE9 ↑В
    ADD BE                    ; 2BEA +В
    ANDI $40                  ; 2BEB ∧
    ST B9                     ; 2BED ↑В
    ADD BE                    ; 2BEE +В
    ANDI $20                  ; 2BEF ∧
    ST BA                     ; 2BF1 ↑В
    ADD BE                    ; 2BF2 +В
    ANDI $10                  ; 2BF3 ∧
    ST [$3E]                  ; 2BF5 ↑Я
    CALL copy_pointer_with_46 ; 2BF7 ПВ
    RET                       ; 2BF9 ВВ

; Recorded calls · changed on return A0, A7, BF
begin_load_bf_from_pointer_four:
    CALL load_bf_from_pointer_four ; 2BFA ПВ
    CALL advance_pointer_four ; 2BFC ПВ
    RET                       ; 2BFE ВВ
    .byte $38                 ; 2BFF unclassified

.org $2C00
    .byte $26, $3B            ; 2C00 unclassified

; catalog-dryer · first entry from $2A07 with ACC $00
push_stacked_code:
    ADD [stacked_code]        ; 2C02 +Я
    CALL push_byte            ; 2C04 ПВ
    ST [stacked_code]         ; 2C06 ↑Я
    ADDI $8B                  ; 2C08 +С
    CALL append_byte_at_pointer_nine ; 2C0A ПВ
    ADDI $9D                  ; 2C0C +С
    CALL copy_pointer         ; 2C0E ПВ
    CALL append_pair_from_workspace ; 2C10 ПВ
    JMP resume_addi_a2        ; 2C12 БП

; catalog-calibration1 · first entry from $300E with ACC $00
execution_append_pair_from_workspace:
    CALL append_pair_from_workspace ; 2C14 ПВ

execution_dispatch_page_23:
    DISPATCH $23              ; 2C16 ПК
    .byte lo(advance_and_dispatch) ; 2C18 dispatch offset

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $01
append_marker_8d:
    ADDI $8D                  ; 2C19 +С

repeat_append_byte_at_pointer_nine:
    CALL append_byte_at_pointer_nine ; 2C1B ПВ
    JMP execution_dispatch_page_23 ; 2C1D БП

; catalog-boiler · first entry from $2A07 with ACC $00
execution_add_expression_state:
    ADD [expression_state]    ; 2C1F +Я
    JMP repeat_append_byte_at_pointer_nine ; 2C21 БП
    .byte $6F                 ; 2C23 unclassified

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $03
prepare_selector_8a:
    CALL translator_add_8a    ; 2C24 ПВ
    ST B0                     ; 2C26 ↑В
    BANK                      ; 2C27 УСП
    CALL selectors_add_79     ; 2C28 ПВ
    JMP execution_append_pair_from_workspace ; 2C2A БП

; catalog-calibration1 · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $05
copy_pointer_nine_to_ten:
    ADDI $9A                  ; 2C2C +С
    CALL copy_pointer         ; 2C2E ПВ

; catalog-dryer · first entry from $20AC with ACC $00
pop_four_then_read_ten_low:
    CALL pop_pointer_four     ; 2C30 ПВ
    ADD [pointer_10_low]      ; 2C32 +Я
    CALL write_pointer_four   ; 2C34 ПВ
    CALL advance_pointer_four ; 2C36 ПВ
    ADD [pointer_10_high]     ; 2C38 +Я
    CALL write_pointer_four   ; 2C3A ПВ
    JMP execution_dispatch_page_23 ; 2C3C БП

; catalog-boiler · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $06
decrement_before_translation:
    SUBK 1                    ; 2C3E −К
    JMP append_marker_8d      ; 2C3F БП
    .byte $0A, $4E, $8E, $22, $10, $CE, $09, $EE ; 2C41 unclassified
    .byte $2F, $16            ; 2C49 unclassified

; catalog-dryer · first entry from $2A07 with ACC $00
restore_stacked_code:
    CALL fetch_stack_pointer  ; 2C4B ПВ
    ST [stacked_code]         ; 2C4D ↑Я
    JMP execution_dispatch_page_23 ; 2C4F БП

; catalog-dryer · first entry from $2C60 with ACC $00
; Dispatch $2A07 index $09
retreat_workspace_pointer:
    ADDI $79                  ; 2C51 +С
    CALL decrement_pointer    ; 2C53 ПВ
    ADDI $78                  ; 2C55 +С
    CALL read_pointed_byte    ; 2C57 ПВ
    ORI sign_bit              ; 2C59 ∨
    JMP repeat_append_byte_at_pointer_nine ; 2C5B БП

; catalog-calibration1 · first entry from $2A07 with ACC $00
test_workspace_ready:
    ADD [workspace_ready]     ; 2C5D +Я
    SUBK 1                    ; 2C5F −К
    BW2 retreat_workspace_pointer ; 2C60 УП2

resume_addi_a2:
    ADDI $A2                  ; 2C62 +С
    JMP repeat_append_byte_at_pointer_nine ; 2C64 БП

; catalog-dryer · first entry from $2A07 with ACC $00
store_selector_count_and_clear_workspace_mode:
    ST [selector_count]       ; 2C66 ↑Я
    ST [workspace_mode]       ; 2C68 ↑Я
    ADDI $83                  ; 2C6A +С
    CALL add_low_digit        ; 2C6C ПВ
    ADDI $77                  ; 2C6E +С
    CALL push_pair            ; 2C70 ПВ
    JMP execution_dispatch_page_23 ; 2C72 БП

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $0C
increment_unless_wrapped:
    ADD [selector_count]      ; 2C74 +Я
    ADDK 1                    ; 2C76 +К
    BW1 .call                 ; 2C77 УП1
    ADD [selector_count]      ; 2C79 +Я
    ADDK.ST 1                 ; 2C7B +К↑
    JMP execution_dispatch_page_23 ; 2C7C БП

.call:
    CALL invoke_add_pointer_1_low_into_ba ; 2C7E ПВ ?
    JMP execution_dispatch_page_23 ; 2C80 БП ?

; catalog-dryer · first entry from $2A07 with ACC $00
pop_pair_with_76:
    ADDI $76                  ; 2C82 +С
    CALL pop_pair             ; 2C84 ПВ
    CALL subtract_low_digit_with_82 ; 2C86 ПВ
    CALL mask_be_with_80      ; 2C88 ПВ
    SUB BA                    ; 2C8A −В
    BW2 .combine_flags        ; 2C8B УП2
    CALL execution_add_control_flags ; 2C8D ПВ
    BW1 dispatch_to_page_2e   ; 2C8F УП1

.repeat:
    CALL begin_load_control_flags_into_a6 ; 2C91 ПВ
    JMP execution_dispatch_page_23 ; 2C93 БП

.combine_flags:
    CALL sum_control_flags_and_selector_count ; 2C95 ПВ
    JMP .repeat               ; 2C97 БП

; catalog-dryer · first entry from $2A07 with ACC $00
push_byte_with_selector_count:
    ADD [selector_count]      ; 2C99 +Я
    CALL push_byte            ; 2C9B ПВ
    JMP execution_dispatch_page_23 ; 2C9D БП

; catalog-dryer · first entry from $2A07 with ACC $00
fetch_pair_66_into_selector_count:
    CALL fetch_stack_pointer  ; 2C9F ПВ
    ST [selector_count]       ; 2CA1 ↑Я
    JMP execution_dispatch_page_23 ; 2CA3 БП

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $13
route_by_current_token:
    ADD [current_byte]        ; 2CA5 +Я
    DISPATCH $2C              ; 2CA7 ПК
    .byte lo(copy_pointer_with_95) ; 2CA9 dispatch offset
    .byte $B6, $BA, $BE, $C6  ; 2CAA unclassified

; catalog-dryer · first entry from $2CA7 with ACC $00
copy_pointer_with_95:
    ADDI $95                  ; 2CAE +С
    CALL copy_pointer         ; 2CB0 ПВ
    CALL append_pair_from_workspace ; 2CB2 ПВ
    JMP execution_append_pair_from_workspace ; 2CB4 БП
    .byte $18, $FC, $2F, $16, $12, $F4, $2F, $16 ; 2CB6 unclassified
    .byte $03, $12, $23, $C5, $08, $17, $2F, $16 ; 2CBE unclassified
    .byte $23, $A2, $00, $A2, $23, $06, $31, $11 ; 2CC6 unclassified
    .byte $F8, $2F, $74       ; 2CCE unclassified

; catalog-dryer · first entry from $2A07 with ACC $00
decrement_pointer_with_79:
    ADDI $79                  ; 2CD1 +С
    CALL decrement_pointer    ; 2CD3 ПВ
    ADD [current_byte]        ; 2CD5 +Я
    JMP repeat_append_byte_at_pointer_nine ; 2CD7 БП

; catalog-dryer · first entry from $2A07 with ACC $00
load_current_byte_into_execution_mode:
    ADD [current_byte]        ; 2CD9 +Я
    ST [execution_mode]       ; 2CDB ↑Я
    JMP execution_dispatch_page_23 ; 2CDD БП

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $10
select_next_token_action:
    ADDK 1                    ; 2CDF +К

; catalog-dryer · first entry from $2CDF with ACC $01
dispatch_to_page_2d:
    DISPATCH $2D              ; 2CE0 ПК
    .byte lo(dispatch_by_current_byte) ; 2CE2 dispatch offset
    .byte lo(append_byte_with_current_byte) ; 2CE3 dispatch offset

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $11
select_append_be_and_pair:
    ADDK 1                    ; 2CE4 +К

; catalog-dryer · first entry from $2A07 with ACC $00
; Dispatch $2A07 index $12
select_reset_workspace:
    ADDK 1                    ; 2CE5 +К

; catalog-dryer · first entry from $2CE5 with ACC $01
; Dispatch $2A07 index $17
select_saved_byte_into_a6:
    ADDK 1                    ; 2CE6 +К

; catalog-dryer · first entry from $2CE6 with ACC $02
; Dispatch $2A07 index $18
select_current_byte_into_a6:
    ADDK 1                    ; 2CE7 +К

dispatch_to_page_2e:
    DISPATCH $2E              ; 2CE8 ПК
    .byte $F5                 ; 2CEA unclassified
    .byte lo(load_current_byte_into_a6) ; 2CEB dispatch offset
    .byte lo(load_execution_mode_into_a6) ; 2CEC dispatch offset
    .byte lo(copy_and_reset_workspace) ; 2CED dispatch offset
    .byte lo(save_be_then_append_be_and_pair) ; 2CEE dispatch offset

; Recorded calls · changed on return A6
load_control_flags_into_a6:
    ADD [control_flags]       ; 2CEF +Я
    ST A6                     ; 2CF1 ↑А
    ADD A6                    ; 2CF2 +А
    ANDI $20                  ; 2CF3 ∧
    ST [expression_bit_five]  ; 2CF5 ↑Я
    ADD A6                    ; 2CF7 +А
    ANDI $10                  ; 2CF8 ∧
    ST [expression_bit_four]  ; 2CFA ↑Я
    ADD.L A6                  ; 2CFC +МА
    ST [selector_count]       ; 2CFD ↑Я
    RET                       ; 2CFF ВВ

.org $2D00

; catalog-boiler · first entry from $2CE0 with ACC $00
dispatch_by_current_byte:
    ADD [current_byte]        ; 2D00 +Я
    DISPATCH $2D              ; 2D02 ПК
    .byte $14, $1F, $3D, $4E, $53 ; 2D04 unclassified
    .byte lo(compare_selector_count_with_1) ; 2D09 dispatch offset
    .byte $6A                 ; 2D0A unclassified
    .byte lo(push_pair_with_79) ; 2D0B dispatch offset
    .byte lo(restore_pointer_and_write) ; 2D0C dispatch offset
    .byte lo(copy_pointer_with_9a) ; 2D0D dispatch offset
    .byte $94, $B8, $CE       ; 2D0E unclassified
    .byte lo(compare_expression_bit_five_with_00) ; 2D11 dispatch offset
    .byte $EE, $F2, $23, $80, $01, $EB, $24, $38 ; 2D12 unclassified
    .byte $01, $EB            ; 2D1A unclassified

execution_repeat_dispatch_page_23:
    DISPATCH $23              ; 2D1C ПК
    .byte lo(advance_and_dispatch) ; 2D1E dispatch offset
    .byte $23, $6E, $01, $A4, $2D, $2B, $C0, $30 ; 2D1F unclassified
    .byte $1F, $82, $0A, $92, $23, $6F, $01, $5B ; 2D27 unclassified
    .byte $23, $71, $01, $5B, $23, $46, $00, $A2 ; 2D2F unclassified
    .byte $23, $65, $00, $A2, $2F, $1C, $23, $70 ; 2D37 unclassified
    .byte $01, $75, $23, $56, $00, $96, $2C, $4A ; 2D3F unclassified
    .byte $30, $2E, $F5, $0A, $B2, $2F, $1C, $24 ; 2D47 unclassified
    .byte $45, $5C, $2F, $1C, $24, $45, $58, $2F ; 2D4F unclassified
    .byte $1C                 ; 2D57 unclassified

; catalog-dryer · first entry from $2D02 with ACC $00
compare_selector_count_with_1:
    ADD [selector_count]      ; 2D58 +Я
    SUBK 1                    ; 2D5A −К
    BNW1 execution_repeat_dispatch_page_23 ; 2D5B УП0
    ADDI $08                  ; 2D5D +С
    CALL add_low_digit        ; 2D5F ПВ
    ADD [selector_count]      ; 2D61 +Я
    SUBK.ST 1                 ; 2D63 −К↑
    ADDI $68                  ; 2D64 +С
    CALL pop_pair             ; 2D66 ПВ
    JMP execution_repeat_dispatch_page_23 ; 2D68 БП
    .byte $23, $9A, $00, $A2, $23, $A4, $00, $38 ; 2D6A unclassified

dispatch_to_page_2c:
    DISPATCH $2C              ; 2D72 ПК
    .byte lo(pop_four_then_read_ten_low) ; 2D74 dispatch offset

; catalog-boiler · first entry from $2D02 with ACC $00
push_pair_with_79:
    ADDI $79                  ; 2D75 +С
    CALL push_pair            ; 2D77 ПВ
    DISPATCH $2C              ; 2D79 ПК
    .byte lo(execution_add_expression_state) ; 2D7B dispatch offset

; catalog-boiler · first entry from $2D02 with ACC $00
; Dispatch $2D02 index $08
restore_pointer_and_write:
    CALL pop_pointer_four     ; 2D7C ПВ
    ADD [expression_state]    ; 2D7E +Я
    CALL write_pointer_four   ; 2D80 ПВ
    JMP execution_repeat_dispatch_page_23 ; 2D82 БП

; catalog-dryer · first entry from $2D02 with ACC $00
copy_pointer_with_9a:
    ADDI $9A                  ; 2D84 +С
    CALL copy_pointer         ; 2D86 ПВ
    ADD [workspace_ready]     ; 2D88 +Я
    XORI $00                  ; 2D8A ДС
    BW1 dispatch_to_page_2c   ; 2D8C УП1
    ADDI $7B                  ; 2D8E +С
    CALL decrement_pointer    ; 2D90 ПВ
    JMP dispatch_to_page_2c   ; 2D92 БП
    .byte $1F, $BB, $23, $D6, $00, $A2, $00, $B2 ; 2D94 unclassified
    .byte $0B, $CC, $73, $2C, $9C, $8E, $21, $40 ; 2D9C unclassified
    .byte $2C, $AA, $02, $70, $2F, $1C, $23, $46 ; 2DA4 unclassified
    .byte $00, $A2, $2F, $A0, $38 ; 2DAC unclassified

; inferred · Store the helper result at $7E and clear $7F
store_workspace_pair:
    CALL begin_device_read    ; 2DB1 ПВ ?
    ST [size_high]            ; 2DB3 ↑Я ?
    ST [size_low]             ; 2DB5 ↑Я ?
    RET                       ; 2DB7 ВВ ?
    .byte $86, $68, $2E, $CA, $24, $44, $21, $C0 ; 2DB8 unclassified
    .byte $20, $80, $2D, $CA, $23, $43, $00, $38 ; 2DC0 unclassified
    .byte $2F, $37, $02, $97, $2F, $37, $23, $9D ; 2DC8 unclassified
    .byte $00, $A2, $24, $51, $20, $04, $2C, $F8 ; 2DD0 unclassified
    .byte $23, $10, $2F, $F8  ; 2DD8 unclassified

; observed · Fetch through pointer two then save the low byte of pointer four
; Recorded calls · changed on return A0, A7, BF
fetch_and_store_pointer_low:
    CALL begin_load_bf_from_pointer_two ; 2DDC ПВ
    CALL load_bf_into_pointer_4_low ; 2DDE ПВ
    ADD BF                    ; 2DE0 +В
    RET                       ; 2DE1 ВВ

; catalog-boiler · first entry from $2D02 with ACC $00
compare_expression_bit_five_with_00:
    ADD [expression_bit_five] ; 2DE2 +Я
    XORI $00                  ; 2DE4 ДС
    BW1 execution_repeat_dispatch_page_23 ; 2DE6 УП1
    ADDI $80                  ; 2DE8 +С ?
    ST [expression_flag_b]    ; 2DEA ↑Я ?
    JMP execution_repeat_dispatch_page_23 ; 2DEC БП ?
    .byte $0A, $57, $2F, $1C, $23, $24, $2F, $1A ; 2DEE unclassified

; catalog-dryer · first entry from $2CE0 with ACC $00
append_byte_with_current_byte:
    ADD [current_byte]        ; 2DF6 +Я
    CALL append_byte          ; 2DF8 ПВ
    ADDI $80                  ; 2DFA +С
    CALL append_pair          ; 2DFC ПВ
    JMP execution_repeat_dispatch_page_23 ; 2DFE БП

.org $2E00

check_pointer_flag:
    ADD [pointer_flag]        ; 2E00 +Я
    SUBK 1                    ; 2E02 −К
    BW1 invoke_compare_b2_with_40_retry ; 2E03 УП1
    DISPATCH $28              ; 2E05 ПК
    .byte lo(begin_store_ba_and_clear_a2_with_3) ; 2E07 dispatch offset

; catalog-dryer · first entry from $2CE8 with ACC $00
save_be_then_append_be_and_pair:
    ST BE                     ; 2E08 ↑В
    CALL append_be_and_pair   ; 2E09 ПВ

.repeat:
    CALL subtract_low_digit_with_82 ; 2E0B ПВ
    SUB A3                    ; 2E0D −А
    BNW1 .repeat              ; 2E0E УП0
    ADDI $83                  ; 2E10 +С
    CALL copy_pointer         ; 2E12 ПВ
    ADDI $4D                  ; 2E14 +С
    CALL copy_pointer         ; 2E16 ПВ
    ADDI $37                  ; 2E18 +С
    CALL copy_pointer         ; 2E1A ПВ
    ADDI $73                  ; 2E1C +С
    CALL add_low_digit        ; 2E1E ПВ
    ADD [current_byte]        ; 2E20 +Я
    SUBK 1                    ; 2E22 −К
    BW2 read_pointed_byte_with_74 ; 2E23 УП2
    ADDI $98                  ; 2E25 +С
    CALL copy_pointer         ; 2E27 ПВ
    ADDI $9E                  ; 2E29 +С
    CALL copy_pointer         ; 2E2B ПВ

; catalog-calibration1 · first entry from $2E23 with ACC $00
read_pointed_byte_with_74:
    ADDI $74                  ; 2E2D +С
    CALL read_pointed_byte    ; 2E2F ПВ
    ST BE                     ; 2E31 ↑В
    ADDI $75                  ; 2E32 +С
    CALL increment_pointer    ; 2E34 ПВ
    SUB BE                    ; 2E36 −В
    BW2 .add_current_byte     ; 2E37 УП2
    ADDI $47                  ; 2E39 +С
    CALL load_pair_and_advance ; 2E3B ПВ
    CALL mask_be_with_80      ; 2E3D ПВ
    ADD BE                    ; 2E3F +В
    ST B2                     ; 2E40 ↑В
    ADDI $65                  ; 2E41 +С
    CALL copy_pointer         ; 2E43 ПВ
    ADD [current_byte]        ; 2E45 +Я
    DISPATCH $2F              ; 2E47 ПК
    .byte lo(compare_be_with_80) ; 2E49 dispatch offset
    .byte lo(dispatch_execution_state) ; 2E4A possible offset for $2E47
    .byte $44                 ; 2E4B unclassified
    .byte lo(check_both_state_bytes) ; 2E4C dispatch offset
    .byte $44                 ; 2E4D unclassified
    .byte lo(test_b8_before_control_flag) ; 2E4E dispatch offset
    .byte lo(compare_b8_with_1) ; 2E4F dispatch offset

.add_current_byte:
    ADD [current_byte]        ; 2E50 +Я
    SUBK 1                    ; 2E52 −К
    BW2 invoke_compare_b2_with_40_retry ; 2E53 УП2
    ADDI $98                  ; 2E55 +С
    CALL copy_pointer         ; 2E57 ПВ

compare_pointer_3_low_with_01:
    ADD [pointer_3_low]       ; 2E59 +Я
    XORI $01                  ; 2E5B ДС
    BNW1 read_pair_backwards_with_71 ; 2E5D УП0
    ADD [pointer_3_high]      ; 2E5F +Я
    XORI $0E                  ; 2E61 ДС
    BNW1 read_pair_backwards_with_71 ; 2E63 УП0
    ADDI $89                  ; 2E65 +С
    CALL copy_pointer         ; 2E67 ПВ
    JMP check_pointer_flag    ; 2E69 БП
    .byte $38                 ; 2E6B unclassified

; catalog-dryer · from $3291 to RET $2E6F · ACC $00 → $00
invoke_compare_b2_with_40:
    BANK                      ; 2E6C УСП
    CALL compare_b2_with_40   ; 2E6D ПВ
    RET                       ; 2E6F ВВ

read_pair_backwards_with_71:
    ADDI $71                  ; 2E70 +С
    CALL read_pair_backwards  ; 2E72 ПВ
    CALL add_low_digit_with_52 ; 2E74 ПВ
    ADDI $87                  ; 2E76 +С
    CALL add_low_digit        ; 2E78 ПВ
    JMP compare_pointer_3_low_with_01 ; 2E7A БП

invoke_compare_b2_with_40_retry:
    DISPATCH $23              ; 2E7C ПК
    .byte lo(advance_and_dispatch) ; 2E7E dispatch offset
    .byte $38                 ; 2E7F unclassified

; observed · Copy pointer three to eight before resetting workspace cells
copy_and_reset_workspace:
    CALL copy_pointer_three_to_eight ; 2E80 ПВ
    ST [translation_flag]     ; 2E82 ↑Я
    ST BC                     ; 2E84 ↑В
    CALL store_bb_and_clear_bd ; 2E85 ПВ
    SUB BB                    ; 2E87 −В
    BW2 .test_bit_five        ; 2E88 УП2
    ADD [current_byte]        ; 2E8A +Я
    DISPATCH $31              ; 2E8C ПК
    .byte lo(test_b8_then_b6) ; 2E8E dispatch offset
    .byte $1C, $34, $3B       ; 2E8F unclassified
    .byte lo(route_array_pointers) ; 2E92 dispatch offset
    .byte $40, $46            ; 2E93 unclassified
    .byte lo(test_flag_before_bias) ; 2E95 dispatch offset
    .byte $69                 ; 2E96 unclassified
    .byte lo(test_b8_before_bias) ; 2E97 dispatch offset
    .byte $34                 ; 2E98 unclassified
    .byte lo(route_on_control_bit_four) ; 2E99 dispatch offset
    .byte $B0                 ; 2E9A unclassified
    .byte $C4                 ; 2E9B unclassified
    .byte $CE                 ; 2E9C unclassified
    .byte lo(test_b8_then_b6) ; 2E9D possible offset for $2E8C
    .byte $EA                 ; 2E9E unclassified
    .byte lo(invoke_mask_control_bit_four) ; 2E9F dispatch offset

.test_bit_five:
    ADD [expression_bit_five] ; 2EA0 +Я
    ADD [expression_bit_four] ; 2EA2 +Я
    ST [control_flags]        ; 2EA4 ↑Я
    ST B8                     ; 2EA6 ↑В
    ST B9                     ; 2EA7 ↑В
    ST BA                     ; 2EA8 ↑В
    ST [$3E]                  ; 2EA9 ↑Я

; catalog-calibration1 · first entry from $2EA9 with ACC $00
copy_pointer_with_96:
    ADDI $96                  ; 2EAB +С
    CALL copy_pointer         ; 2EAD ПВ
    ADD [current_byte]        ; 2EAF +Я
    DISPATCH $30              ; 2EB1 ПК
    .byte lo(save_b2_then_add_pointer_4_high) ; 2EB3 dispatch offset
    .byte $04                 ; 2EB4 unclassified
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EB5 dispatch offset
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EB6 dispatch offset
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EB7 possible offset for $2EB1
    .byte $06                 ; 2EB8 unclassified
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EB9 possible offset for $2EB1
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EBA dispatch offset
    .byte $11                 ; 2EBB unclassified
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EBC dispatch offset
    .byte $02                 ; 2EBD unclassified
    .byte lo(load_80_into_b8) ; 2EBE dispatch offset
    .byte lo(load_80_into_b8) ; 2EBF possible offset for $2EB1
    .byte $49                 ; 2EC0 unclassified
    .byte $49                 ; 2EC1 unclassified
    .byte $15                 ; 2EC2 unclassified
    .byte lo(load_80_into_b8) ; 2EC3 dispatch offset
    .byte lo(compare_bb_with_1_and_dispatch) ; 2EC4 dispatch offset

; catalog-dryer · first entry from $2CE8 with ACC $00
load_execution_mode_into_a6:
    ADD [execution_mode]      ; 2EC5 +Я
    ST A6                     ; 2EC7 ↑А
    ADD [current_byte]        ; 2EC8 +Я
    SUB A6                    ; 2ECA −А
    SUBK 1                    ; 2ECB −К
    BNW1 invoke_compare_b2_with_40_retry ; 2ECC УП0
    ADD [workspace_mode]      ; 2ECE +Я
    SUBK 1                    ; 2ED0 −К
    BW2 execution_addk_1      ; 2ED1 УП2
    ADD [execution_mode]      ; 2ED3 +Я
    ADDK 1                    ; 2ED5 +К
    BNW1 resume_add_1_into_editor_switch ; 2ED6 УП0
    ADD [current_byte]        ; 2ED8 +Я
    ST [execution_mode]       ; 2EDA ↑Я
    CALL extract_tagged_class ; 2EDC ПВ
    JMP invoke_compare_b2_with_40_retry ; 2EDE БП

; catalog-calibration1 · first entry from $2CE8 with ACC $00
load_current_byte_into_a6:
    ADD [current_byte]        ; 2EE0 +Я
    ST A6                     ; 2EE2 ↑А
    ADD A6                    ; 2EE3 +А
    ANDI low_nibble_mask      ; 2EE4 ∧
    ADDI $38                  ; 2EE6 +С
    ST A5                     ; 2EE8 ↑А
    PAGE                      ; 2EE9 УСМ
    ADD.H [A5]                ; 2EEA +С(А)
    SUB.H A6                  ; 2EEB −СА
    XORI $00                  ; 2EEC ДС
    BW1 invoke_compare_b2_with_40_retry ; 2EEE УП1
    ADD [workspace_mode]      ; 2EF0 +Я ?
    SUBK 1                    ; 2EF2 −К ?
    BW2 execution_addk_1      ; 2EF3 УП2 ?

resume_add_1_into_editor_switch:
    CALL add_1_into_editor_switch ; 2EF5 ПВ ?
    JMP invoke_compare_b2_with_40_retry ; 2EF7 БП ?

execution_addk_1:
    ADDK 1                    ; 2EF9 +К
    ST [workspace_flag]       ; 2EFA ↑Я
    JMP invoke_compare_b2_with_40_retry ; 2EFC БП
    .byte $38, $38            ; 2EFE unclassified

.org $2F00

; catalog-calibration1 · first entry from $2E47 with ACC $00
compare_be_with_80:
    ADD BE                    ; 2F00 +В
    XORI $80                  ; 2F01 ДС
    BW1 resume_resume_test_control_bit_six ; 2F03 УП1
    ADD B8                    ; 2F05 +В ?
    SUBK 1                    ; 2F06 −К ?
    BW2 save_b0_then_addk_1_with_3c ; 2F07 УП2 ?
    CALL test_control_bit_seven ; 2F09 ПВ ?
    BW1 addi_98               ; 2F0B УП1 ?

save_b0_then_addk_1_with_3c:
    ADDI $3C                  ; 2F0D +С ?
    CALL save_b0_then_addk_1  ; 2F0F ПВ ?

; observed · Dispatch to page $2E
dispatch_execution_state:
    DISPATCH $2E              ; 2F11 ПК
    .byte lo(read_pointed_byte_with_74) ; 2F13 dispatch offset

addi_98:
    ADDI $98                  ; 2F14 +С ?
    CALL compare_pointer_order ; 2F16 ПВ ?
    BNW1 .addi_e8             ; 2F18 УП0 ?
    ADDI $89                  ; 2F1A +С ?
    CALL copy_pointer         ; 2F1C ПВ ?

.addi_e8:
    ADDI $E8                  ; 2F1E +С ?
    CALL copy_pointer         ; 2F20 ПВ ?
    ADD B7                    ; 2F22 +В ?
    XORI $04                  ; 2F23 ДС ?
    BNW1 dispatch_execution_state ; 2F25 УП0 ?
    CALL test_control_bit_five ; 2F27 ПВ ?
    BNW1 dispatch_execution_state ; 2F29 УП0 ?
    JMP append_pair_with_70   ; 2F2B БП ?

resume_resume_test_control_bit_six:
    CALL test_control_bit_six ; 2F2D ПВ
    BW1 append_pair_with_70   ; 2F2F УП1
    CALL add_low_digit_with_52 ; 2F31 ПВ ?
    ADD B7                    ; 2F33 +В ?
    XORI $03                  ; 2F34 ДС ?
    BW1 begin_add_low_digit_with_43 ; 2F36 УП1 ?
    ADDI $87                  ; 2F38 +С ?
    CALL add_low_digit        ; 2F3A ПВ ?
    JMP dispatch_execution_state ; 2F3C БП ?

begin_add_low_digit_with_43:
    CALL add_low_digit_with_43 ; 2F3E ПВ ?
    CALL begin_add_size_high_into_a1 ; 2F40 ПВ ?
    JMP dispatch_execution_state ; 2F42 БП ?
    .byte $24, $47, $5C, $87, $20, $05, $2D, $11 ; 2F44 unclassified
    .byte $89, $68, $2E, $11, $6C, $2F, $0D ; 2F4C unclassified

; catalog-sum · first entry from $2E47 with ACC $00
; Dispatch $2E47 index $03
check_both_state_bytes:
    SUB B8                    ; 2F53 −В
    BW2 dispatch_execution_state ; 2F54 УП2
    SUB B9                    ; 2F56 −В ?
    BW2 call                  ; 2F57 УП2 ?
    CALL copy_pointer_three_to_eight ; 2F59 ПВ ?

.repeat:
    CALL subtract_low_digit_with_82 ; 2F5B ПВ ?
    ADDI $45                  ; 2F5D +С ?
    CALL compare_pointer_equality ; 2F5F ПВ ?
    BW1 sub_ba                ; 2F61 УП1 ?
    SUB A3                    ; 2F63 −А ?
    BNW1 .repeat              ; 2F64 УП0 ?

append_byte_with_b2:
    ADD B2                    ; 2F66 +В ?

begin_append_byte:
    CALL append_byte          ; 2F67 ПВ

append_pair_with_70:
    ADDI $70                  ; 2F69 +С
    CALL append_pair          ; 2F6B ПВ
    JMP dispatch_execution_state ; 2F6D БП

sub_ba:
    SUB BA                    ; 2F6F −В ?
    BW2 dispatch_execution_state ; 2F70 УП2 ?
    CALL execution_add_be     ; 2F72 ПВ ?
    JMP dispatch_execution_state ; 2F74 БП ?

call:
    CALL save_low_control_nibble ; 2F76 ПВ ?
    SUB BB                    ; 2F78 −В ?
    BW2 append_byte_with_b2   ; 2F79 УП2 ?
    ADD [execution_mode]      ; 2F7B +Я ?
    SUB B7                    ; 2F7D −В ?
    SUBK 1                    ; 2F7E −К ?
    BNW1 add_b8               ; 2F7F УП0 ?

execution_repeat_addk_1:
    ADDK 1                    ; 2F81 +К ?
    ADDK 1                    ; 2F82 +К ?
    JMP save_b0_then_addk_1_with_3c ; 2F83 БП ?

add_b8:
    ADD B8                    ; 2F85 +В ?
    SUBK 1                    ; 2F86 −К ?
    BW2 append_byte_with_b2   ; 2F87 УП2 ?
    BANK                      ; 2F89 УСП ?
    CALL copy_pointer_with_a4 ; 2F8A ПВ ?

.addi_a2:
    ADDI $A2                  ; 2F8C +С ?
    CALL write_pointer_four   ; 2F8E ПВ ?
    CALL advance_pointer_four ; 2F90 ПВ ?
    ADD A3                    ; 2F92 +А ?
    SUBK.ST 1                 ; 2F93 −К↑ ?
    SUB A3                    ; 2F94 −А ?
    BNW1 .addi_a2             ; 2F95 УП0 ?

store_pair_indirect_with_65:
    ADDI $65                  ; 2F97 +С ?
    CALL store_pair_indirect  ; 2F99 ПВ ?
    JMP dispatch_execution_state ; 2F9B БП ?

; catalog-calibration1 · first entry from $2E47 with ACC $00
; Dispatch $2E47 index $05
test_b8_before_control_flag:
    SUB B8                    ; 2F9D −В
    BW2 resume_test_control_bit_six ; 2F9E УП2
    ADD B7                    ; 2FA0 +В ?
    XORI $04                  ; 2FA1 ДС ?
    BW1 .call                 ; 2FA3 УП1 ?
    ADD B7                    ; 2FA5 +В ?
    XORI $05                  ; 2FA6 ДС ?
    BNW1 execution_repeat_addk_1 ; 2FA8 УП0 ?

.call:
    CALL save_low_control_nibble ; 2FAA ПВ ?
    SUB BB                    ; 2FAC −В ?
    BW2 append_byte_with_b2   ; 2FAD УП2 ?

add_b7:
    ADD B7                    ; 2FAF +В ?
    XORI $09                  ; 2FB0 ДС ?
    BW1 resume_tagged_class   ; 2FB2 УП1 ?
    CALL subtract_b7_from_execution_mode ; 2FB4 ПВ ?
    CALL execution_add_control_flags ; 2FB6 ПВ ?
    BNW1 store_pair_indirect_with_65 ; 2FB8 УП0 ?
    ADDK 3                    ; 2FBA +К ?
    JMP save_b0_then_addk_1_with_3c ; 2FBB БП ?

resume_tagged_class:
    CALL extract_tagged_class ; 2FBD ПВ ?
    CALL sum_control_flags_and_selector_count ; 2FBF ПВ ?
    JMP store_pair_indirect_with_65 ; 2FC1 БП ?

resume_test_control_bit_six:
    CALL test_control_bit_six ; 2FC3 ПВ
    BNW1 resume_test_control_bit_seven ; 2FC5 УП0
    SUB B6                    ; 2FC7 −В
    BW2 dispatch_execution_state ; 2FC8 УП2
    ADD B7                    ; 2FCA +В
    XORI $02                  ; 2FCB ДС
    BNW1 dispatch_execution_state ; 2FCD УП0
    CALL test_control_bit_seven ; 2FCF ПВ
    BNW1 dispatch_execution_state ; 2FD1 УП0

addi_80:
    ADDI $80                  ; 2FD3 +С
    JMP begin_append_byte     ; 2FD5 БП

resume_test_control_bit_seven:
    CALL test_control_bit_seven ; 2FD7 ПВ ?
    BW1 addi_80               ; 2FD9 УП1 ?
    CALL save_low_control_nibble ; 2FDB ПВ ?
    SUB BB                    ; 2FDD −В ?
    BW2 append_byte_with_b2   ; 2FDE УП2 ?
    ADDI $52                  ; 2FE0 +С ?
    CALL add_low_digit        ; 2FE2 ПВ ?
    ADD [execution_mode]      ; 2FE4 +Я ?
    XORI $09                  ; 2FE6 ДС ?
    BW1 append_byte_with_b2   ; 2FE8 УП1 ?
    JMP add_b7                ; 2FEA БП ?

; catalog-dryer · first entry from $2E47 with ACC $00
compare_b8_with_1:
    ADD B8                    ; 2FEC +В
    SUBK 1                    ; 2FED −К
    BW2 append_byte_with_b2   ; 2FEE УП2
    ADD B7                    ; 2FF0 +В
    XORI $07                  ; 2FF1 ДС
    BNW1 append_byte_with_b2  ; 2FF3 УП0
    ADD B2                    ; 2FF5 +В
    ORI $10                   ; 2FF6 ∨
    JMP begin_append_byte     ; 2FF8 БП

; Static call candidate. Bank selection and return path need a trace.
execution_add_2:
    ADDK 2                    ; 2FFA +К ?
    CALL expressions_add_74   ; 2FFB ПВ ?
    CALL multiply_path        ; 2FFD ПВ ?
    RET                       ; 2FFF ВВ ?

.org $3000
    .byte $26, $3B, $23, $40, $23, $40, $23, $40 ; 3000 unclassified
    .byte $24, $44, $25, $44  ; 3008 unclassified

; catalog-calibration1 · first entry from $2EB1 with ACC $00
compare_bb_with_1_and_dispatch:
    CALL compare_bb_with_1    ; 300C ПВ
    DISPATCH $2C              ; 300E ПК
    .byte lo(execution_append_pair_from_workspace) ; 3010 dispatch offset
    .byte $24, $45, $2F, $08, $23, $70, $01, $A4 ; 3011 unclassified
    .byte $2D, $26, $87, $20, $07, $2C, $26, $23 ; 3019 unclassified
    .byte $07, $25, $51, $2F, $41 ; 3021 unclassified

; catalog-calibration1 · first entry from $2EB1 with ACC $00
save_b2_then_add_pointer_4_high:
    ST B2                     ; 3026 ↑В
    ADD [pointer_4_high]      ; 3027 +Я
    XORI $00                  ; 3029 ДС
    BNW1 mask_be_with_10      ; 302B УП0
    ADD [pointer_4_low]       ; 302D +Я
    XORI $00                  ; 302F ДС
    BNW1 mask_be_with_10      ; 3031 УП0
    CALL store_b3_and_clear_b5 ; 3033 ПВ
    ADD B3                    ; 3035 +В
    ADDK 1                    ; 3036 +К
    BNW1 resume_compare_bb_with_1 ; 3037 УП0
    SUB B6                    ; 3039 −В
    BW2 save_b0_then_addk_1_with_28 ; 303A УП2
    ADD [expression_flag_a]   ; 303C +Я
    SUBK 1                    ; 303E −К
    BW2 compare_bb_with_1_and_dispatch ; 303F УП2

; catalog-dryer · first entry from $303F with ACC $00
load_80_into_b8:
    ADDI $80                  ; 3041 +С
    ST B8                     ; 3043 ↑В

resume_compare_bb_with_1:
    CALL compare_bb_with_1    ; 3044 ПВ
    JMP return_to_workspace_dispatch ; 3046 БП
    .byte $6C, $6C            ; 3048 unclassified

save_b0_then_addk_1_with_28:
    ADDI $28                  ; 304A +С ?
    CALL save_b0_then_addk_1  ; 304C ПВ ?

return_to_workspace_dispatch:
    DISPATCH $23              ; 304E ПК
    .byte lo(advance_and_dispatch) ; 3050 dispatch offset

mask_be_with_10:
    ADD BE                    ; 3051 +В ?
    ANDI $10                  ; 3052 ∧ ?
    BW1 .begin_store_bb_and_clear_bd ; 3054 УП1 ?
    ADDI $10                  ; 3056 +С ?
    ST B2                     ; 3058 ↑В ?
    ADD B2                    ; 3059 +В ?
    ST [translation_flag]     ; 305A ↑Я ?

.begin_store_bb_and_clear_bd:
    CALL store_bb_and_clear_bd ; 305C ПВ ?
    SUB BB                    ; 305E −В ?
    BW2 save_b2_then_add_pointer_4_high ; 305F УП2 ?
    SUB B2                    ; 3061 −В ?
    BW2 .begin_set_be_control_bit ; 3062 УП2 ?
    CALL test_control_bit_seven ; 3064 ПВ ?
    BNW1 .begin_set_be_control_bit ; 3066 УП0 ?
    ST [translation_flag]     ; 3068 ↑Я ?

.begin_set_be_control_bit:
    CALL set_be_control_bit   ; 306A ПВ ?
    ADD BE                    ; 306C +В ?
    ORI $C0                   ; 306D ∨ ?
    ST BE                     ; 306F ↑В ?
    CALL append_be_and_pair   ; 3070 ПВ ?

; observed · Pass packed selector $B9 to the pointer copier
copy_pointer_eleven_to_nine:
    CALL begin_load_control_flags_into_a6 ; 3072 ПВ

; catalog-dryer · first entry from $2A61 with ACC $00
copy_pointer_with_b9:
    ADDI $B9                  ; 3074 +С
    CALL copy_pointer         ; 3076 ПВ
    ADDI $72                  ; 3078 +С
    CALL append_pair_at_pointer_nine ; 307A ПВ
    JMP return_to_workspace_dispatch ; 307C БП
    .byte $87, $6C, $2C, $48, $10, $F1, $23, $65 ; 307E unclassified
    .byte $00, $A2, $00, $44, $10, $B9, $10, $A0 ; 3086 unclassified
    .byte $23, $70, $02, $60, $2F, $4E ; 308E unclassified

; Pop pointer one, copy pair ten to two and eleven to nine.
; Dispatch $313C index $00
restore_array_pointers:
.bank 1
    CALL pop_pair_with_68     ; 3094 ПВ
    ADDI copy_ten_to_two      ; 3096 +С
    CALL copy_pointer         ; 3098 ПВ
    ADDI copy_eleven_to_nine  ; 309A +С
    CALL copy_pointer         ; 309C ПВ
    JMP return_to_workspace_dispatch ; 309E БП

; Recorded calls · read before write B8, BB · changed on return A0, A1, A7, B0, BE
compare_bb_with_1:
    ADD BB                    ; 30A0 +В
    SUBK 1                    ; 30A1 −К
    BW2 .add_b8               ; 30A2 УП2
    ADD B8                    ; 30A4 +В
    CALL add_expression_state_into_be ; 30A5 ПВ

.add_b8:
    ADD B8                    ; 30A7 +В
    XORI $80                  ; 30A8 ДС
    ADD [execution_mode]      ; 30AA +Я
    ST [tagged_code]          ; 30AC ↑Я
    ADD [tagged_code]         ; 30AE +Я
    CALL append_byte_at_pointer_nine ; 30B0 ПВ
    ADD [control_flags]       ; 30B2 +Я
    CALL append_byte_at_pointer_nine ; 30B4 ПВ
    RET                       ; 30B6 ВВ
    .byte $38, $38            ; 30B7 unclassified

; Recorded calls · read before write BE
mask_be_with_7f:
    ADD BE                    ; 30B9 +В
    ANDI magnitude_mask       ; 30BA ∧
    ST BE                     ; 30BC ↑В
    ADD BE                    ; 30BD +В
    ST B0                     ; 30BE ↑В
    CALL write_pointed_byte_with_76 ; 30BF ПВ
    ADDI $96                  ; 30C1 +С
    CALL copy_pointer         ; 30C3 ПВ
    ST B8                     ; 30C5 ↑В
    ADDI $6F                  ; 30C6 +С
    CALL decrement_pointer    ; 30C8 ПВ
    ADDI $64                  ; 30CA +С
    CALL store_pair_indirect  ; 30CC ПВ
    ADDI $87                  ; 30CE +С
    CALL copy_pointer         ; 30D0 ПВ
    ADDI $75                  ; 30D2 +С
    CALL increment_pointer    ; 30D4 ПВ
    ADDI $67                  ; 30D6 +С
    CALL store_pair_indirect  ; 30D8 ПВ
    RET                       ; 30DA ВВ

; inferred · Store the low four bits of BE at $43
save_low_control_nibble:
    CALL begin_load_control_flags_into_a6 ; 30DB ПВ ?
    ADD BE                    ; 30DD +В ?
    ANDI low_nibble_mask      ; 30DE ∧ ?
    ST [expression_state]     ; 30E0 ↑Я ?
    CALL copy_pointer_three_to_eight ; 30E2 ПВ ?
    ADDI $6A                  ; 30E4 +С ?
    CALL copy_pointer         ; 30E6 ПВ ?
    ADD [expression_state]    ; 30E8 +Я ?
    ORI $A0                   ; 30EA ∨ ?
    CALL subtract_low_digit   ; 30EC ПВ ?
    CALL store_bb_and_clear_bd ; 30EE ПВ ?
    RET                       ; 30F0 ВВ ?

; catalog-dryer · from $2EDC to RET $30FC · ACC $00 → $00
extract_tagged_class:
    ADD [tagged_code]         ; 30F1 +Я
    ANDI high_nibble_mask     ; 30F3 ∧
    ADD [execution_mode]      ; 30F5 +Я
    ST B0                     ; 30F7 ↑В
    ADDI $72                  ; 30F8 +С
    CALL write_pointed_byte   ; 30FA ПВ
    RET                       ; 30FC ВВ
    .byte $38, $38, $38       ; 30FD unclassified

.org $3100

; catalog-dryer · first entry from $2E8C with ACC $00
; Dispatch $2E8C index $00
test_b8_then_b6:
    SUB B8                    ; 3100 −В
    BW2 .sub_bd               ; 3101 УП2
    SUB B6                    ; 3103 −В
    BW2 .dispatch_page_30     ; 3104 УП2
    ADD [expression_flag_a]   ; 3106 +Я
    XORI $00                  ; 3108 ДС
    BW1 .dispatch_page_30     ; 310A УП1
    CALL mask_be_with_7f      ; 310C ПВ
    DISPATCH $30              ; 310E ПК
    .byte lo(compare_bb_with_1_and_dispatch) ; 3110 dispatch offset

.sub_bd:
    SUB BD                    ; 3111 −В
    BW2 .dispatch_page_30     ; 3112 УП2
    ADD B7                    ; 3114 +В ?
    XORI $01                  ; 3115 ДС ?
    BNW1 addk_1               ; 3117 УП0 ?

.dispatch_page_30:
    DISPATCH $30              ; 3119 ПК
    .byte lo(copy_pointer_eleven_to_nine) ; 311B dispatch offset
    .byte $24, $3E, $20, $00, $2D, $33 ; 311C unclassified

store_control_flags_and_clear_bb:
    ST [control_flags]        ; 3122 ↑Я ?

repeat_st_bb:
    ST BB                     ; 3124 ↑В

execution_dispatch_page_2e:
    DISPATCH $2E              ; 3125 ПК
    .byte lo(copy_pointer_with_96) ; 3127 dispatch offset

add_13_via_ladder:
    ADDK 1                    ; 3128 +К ?

repeat_addk_2:
    ADDK 2                    ; 3129 +К ?

add_12_via_ladder:
    ADDK 1                    ; 312A +К ?

test_b8_then_b6_retry:
    ADDK 1                    ; 312B +К ?

add_11_via_ladder:
    ADDK 1                    ; 312C +К ?

add_10_via_ladder:
    ADDK 4                    ; 312D +К ?
    ADDK 1                    ; 312E +К ?

addk_1:
    ADDK 1                    ; 312F +К ?
    ADDK 1                    ; 3130 +К ?
    ADDK 1                    ; 3131 +К ?
    ADDK 1                    ; 3132 +К ?
    ADDK 1                    ; 3133 +К ?
    ADDI $2A                  ; 3134 +С ?
    CALL save_b0_then_addk_1  ; 3136 ПВ ?

; observed · Select a handler on page $23
resume_workspace_dispatch:
    DISPATCH $23              ; 3138 ПК
    .byte lo(advance_and_dispatch) ; 313A dispatch offset
    .byte $6C                 ; 313B unclassified

; DIMENSION probes reach this second table with ACC zero.
; Dispatch $2E8C index $04
route_array_pointers:
    DISPATCH $30              ; 313C ПК
    .byte lo(restore_array_pointers) ; 313E dispatch offset
    .byte $7E, $87, $6C, $2D  ; 313F unclassified
    .byte $31, $2F, $34, $88, $68, $2E, $50, $02 ; 3143 unclassified
    .byte $BD, $2D, $34, $00, $44, $10, $B9, $87 ; 314B unclassified
    .byte $20, $09, $2D, $59, $0A, $76, $24, $44 ; 3153 unclassified
    .byte $21, $3F, $25, $44, $2F, $25 ; 315B unclassified

; catalog-boiler · first entry from $2E8C with ACC $00
; Dispatch $2E8C index $07
test_flag_before_bias:
    CALL test_control_bit_four ; 3161 ПВ
    BW1 add_11_via_ladder     ; 3163 УП1

repeat_mask_be_with_7f:
    CALL mask_be_with_7f      ; 3165 ПВ
    JMP execution_dispatch_page_2e ; 3167 БП
    .byte $87, $20, $07, $2C, $2E, $48, $2E, $2D ; 3169 unclassified
    .byte $0A, $22, $0B, $46, $8B, $68, $2E, $71 ; 3171 unclassified
    .byte $2F, $8E            ; 3179 unclassified

; catalog-dryer · first entry from $2E8C with ACC $00
; Dispatch $2E8C index $09
test_b8_before_bias:
    SUB B8                    ; 317B −В
    BW2 add_10_via_ladder     ; 317C УП2
    CALL test_control_bit_four ; 317E ПВ
    BNW1 test_b8_then_b6_retry ; 3180 УП0

.repeat:
    CALL test_control_bit_five ; 3182 ПВ
    BNW1 .pop_pair_with_68    ; 3184 УП0
    CALL test_bc_w2           ; 3186 ПВ
    CALL store_bb_and_clear_bd ; 3188 ПВ
    ADD BB                    ; 318A +В
    SUBK 1                    ; 318B −К
    BW2 .repeat               ; 318C УП2
    ADDI $80                  ; 318E +С
    JMP repeat_st_bb          ; 3190 БП

.pop_pair_with_68:
    CALL pop_pair_with_68     ; 3192 ПВ
    ADD BC                    ; 3194 +В
    ST [selector_count]       ; 3195 ↑Я
    JMP repeat_mask_be_with_7f ; 3197 БП

compare_expression_bit_five_with_1:
    ADD [expression_bit_five] ; 3199 +Я
    SUBK 1                    ; 319B −К
    BW2 .sub_b8               ; 319C УП2
    SUB B8                    ; 319E −В
    BW2 .check_mode           ; 319F УП2
    CALL test_control_bit_five ; 31A1 ПВ ?
    BW1 dispatch_page_30      ; 31A3 УП1 ?
    JMP store_control_flags_and_clear_bb ; 31A5 БП ?

.sub_b8:
    SUB B8                    ; 31A7 −В
    BW2 add_12_via_ladder     ; 31A8 УП2
    CALL test_control_bit_five ; 31AA ПВ
    BW1 repeat_addk_2         ; 31AC УП1
    JMP dispatch_page_30      ; 31AE БП
    .byte $87, $20, $07, $2C, $2E, $48, $2E, $BD ; 31B0 unclassified
    .byte $C0, $24, $3D, $2F, $22 ; 31B8 unclassified

.check_mode:
    ADD [$3E]                 ; 31BD +Я
    SUBK 1                    ; 31BF −К
    BW2 add_13_via_ladder     ; 31C0 УП2
    JMP dispatch_page_30      ; 31C2 БП
    .byte $02, $B3, $2D, $32, $24, $44, $21, $7F ; 31C4 unclassified
    .byte $2F, $E6, $24, $4E, $5C, $87, $6C, $2C ; 31CC unclassified
    .byte $32, $02, $B3, $2C, $DE, $24, $51, $6A ; 31D4 unclassified
    .byte $2D, $30, $10, $F1, $24, $44, $24, $3C ; 31DC unclassified

write_pointer_four_with_expression_bit_four:
    ADD [expression_bit_four] ; 31E4 +Я
    CALL write_pointer_four   ; 31E6 ПВ
    JMP resume_workspace_dispatch ; 31E8 БП
    .byte $02, $C2, $2D, $2C  ; 31EA unclassified

dispatch_page_30:
    DISPATCH $30              ; 31EE ПК
    .byte lo(copy_pointer_with_b9) ; 31F0 dispatch offset

; catalog-dryer · first entry from $2E8C with ACC $00
invoke_mask_control_bit_four:
    BANK                      ; 31F1 УСП
    CALL mask_control_bit_four ; 31F2 ПВ
    JMP write_pointer_four_with_expression_bit_four ; 31F4 БП

; Static call candidate. Bank selection and return path need a trace.
invoke_compare_runtime_mode_with_1:
    BANK                      ; 31F6 УСП ?
    CALL compare_runtime_mode_with_1 ; 31F7 ПВ ?
    RET                       ; 31F9 ВВ ?

; catalog-dryer · first entry from $2E8C with ACC $00
; Dispatch $2E8C index $0B
route_on_control_bit_four:
    CALL test_control_bit_four ; 31FA ПВ
    BNW1 test_b8_then_b6_retry ; 31FC УП0
    JMP compare_expression_bit_five_with_1 ; 31FE БП
