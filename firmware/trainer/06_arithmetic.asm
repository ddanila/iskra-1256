; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Digit normalization and arithmetic dispatch
; ===========================================

.org $0600

; catalog-boiler · first entry from $0339 with ACC $00
dispatch_to_page_08:
    DISPATCH $08              ; 0600 ПК
    .byte lo(clear_and_test_divisor) ; 0602 dispatch offset
    .byte $38                 ; 0603 unclassified

; observed · Enter BCD subtraction before selecting the shorter digit group
subtract_then_prepare_short:
    CALL begin_decimal_subtraction ; 0604 ПВ
    ADD B4                    ; 0606 +В
    ST B4                     ; 0607 ↑В
    CALL begin_short_clear    ; 0608 ПВ
    ADD A0                    ; 060A +А
    ST A2                     ; 060B ↑А
    ORI $10                   ; 060C ∨
    ST A1                     ; 060E ↑А
    CALL copy_via_a0_high_to_via_a2_low ; 060F ПВ
    SUB B4                    ; 0611 −В
    BNW1 .begin_digit_clear   ; 0612 УП0
    ADD B2                    ; 0614 +В
    SUBK.ST 1                 ; 0615 −К↑
    CALL begin_decimal_subtraction ; 0616 ПВ
    ADD B4                    ; 0618 +В
    ST B4                     ; 0619 ↑В
    CALL set_bits_07_in_a0    ; 061A ПВ

.begin_digit_clear:
    CALL begin_digit_clear    ; 061C ПВ
    ST A1                     ; 061E ↑А
    ADD A0                    ; 061F +А
    ADD A0                    ; 0620 +А
    ST A2                     ; 0621 ↑А
    JMP .arithmetic_add_3     ; 0622 БП

.add_h_via_a2:
    ADD.H [A2]                ; 0624 +С(А)

.arithmetic_add_3:
    CALL arithmetic_add_3     ; 0625 ПВ
    ST.H [A0]                 ; 0627 ↑С(А)
    ADD A2                    ; 0628 +А
    ADDK.ST 1                 ; 0629 +К↑
    ADD.L [A2]                ; 062A +М(А)
    CALL arithmetic_add_3     ; 062B ПВ
    ST.L [A0]                 ; 062D ↑М(А)
    ADD A0                    ; 062E +А
    SUBK.ST 1                 ; 062F −К↑
    ADD A1                    ; 0630 +А
    ADDK.ST 1                 ; 0631 +К↑
    ADD B1                    ; 0632 +В
    SUB A0                    ; 0633 −А
    BNW1 .add_h_via_a2        ; 0634 УП0
    CALL save_a0_and_copy_a0_to_a1 ; 0636 ПВ
    ADD B4                    ; 0638 +В
    ST.H [A1]                 ; 0639 ↑С(А)
    ADD B4                    ; 063A +В
    ANDI sign_bit             ; 063B ∧
    ST B4                     ; 063D ↑В
    CALL begin_digit_clear    ; 063E ПВ

; Dispatch $03F7 index $00
; observed · Scan packed digits from A0. Skip zero bytes in pairs and adjust B2 for a leading zero nibble.
; ACC zero. Scan [A0] from most significant digits. A zero byte costs two places in B2 and decrements A0. A zero high digit costs one. A1 tracks the destination.
normalize_decimal_digits:
    SUB [A0]                  ; 0640 −(А)
    BW2 .skip_zero_pair       ; 0641 УП2
    ADD.H [A0]                ; 0643 +С(А)
    SUBK 1                    ; 0644 −К
    BW1 .high_digit_present   ; 0645 УП1
    ADD B2                    ; 0647 +В
    SUBK.ST 1                 ; 0648 −К↑
    CALL copy_via_a0_low_to_via_a1_high ; 0649 ПВ
    JMP .retreat_destination  ; 064B БП

.skip_zero_pair:
    ADD B2                    ; 064D +В
    SUBK.ST 2                 ; 064E −К↑
    ADD A0                    ; 064F +А
    SUBK.ST 1                 ; 0650 −К↑
    BW2 normalize_decimal_digits ; 0651 УП2
    JMP resume_ori_40         ; 0653 БП

.high_digit_present:
    ORI $09                   ; 0655 ∨
    ADD A0                    ; 0657 +А
    BW1 test_a3_low           ; 0658 УП1
    CALL runtime_add_via_a0   ; 065A ПВ

.write_digit:
    ST [A1]                   ; 065C ↑(А)

.retreat_destination:
    ADD A1                    ; 065D +А
    SUBK.ST 1                 ; 065E −К↑
    BW1 .write_digit          ; 065F УП1

; catalog-dryer · first entry from $0658 with ACC $00
test_a3_low:
    SUB.L A3                  ; 0661 −МА
    BW1 .ori_c0               ; 0662 УП1
    CALL load_b1_into_a0      ; 0664 ПВ

.ori_c0:
    ORI $C0                   ; 0666 ∨
    ADD B2                    ; 0668 +В
    ANDI $C0                  ; 0669 ∧
    ST A1                     ; 066B ↑А
    BW1 dispatch_page_08      ; 066C УП1
    ADD A1                    ; 066E +А
    ADD A1                    ; 066F +А
    BW2 resume_dispatch_to_page_08 ; 0670 УП2
    DISPATCH $09              ; 0672 ПК ?
    .byte $D7, $25            ; 0674 unclassified

resume_ori_40:
    ORI $40                   ; 0676 ∨

repeat_st_b2:
    ST B2                     ; 0678 ↑В
    DISPATCH $09              ; 0679 ПК
    .byte lo(test_a3_low_against_04) ; 067B dispatch offset

resume_dispatch_to_page_08:
    DISPATCH $08              ; 067C ПК
    .byte lo(mask_b2_with_7f) ; 067E dispatch offset

dispatch_page_08:
    DISPATCH $08              ; 067F ПК ?
    .byte $B3                 ; 0681 unclassified

dispatch_to_page_03:
    DISPATCH $03              ; 0682 ПК
    .byte lo(clear_before_normalization) ; 0684 dispatch offset
    .byte $38                 ; 0685 unclassified

; observed · Prefix shared with П7 $105C
decimal_sequence:
    CALL decimal_add_b2       ; 0686 ПВ
    ORI $17                   ; 0688 ∨
    ST A0                     ; 068A ↑А
    ADD A0                    ; 068B +А
    ST A2                     ; 068C ↑А
    CALL fill_digit_group     ; 068D ПВ
    ADD B2                    ; 068F +В
    SUB B3                    ; 0690 −В
    ST B2                     ; 0691 ↑В
    ADD B2                    ; 0692 +В
    ADD B2                    ; 0693 +В
    BW2 .ori_40               ; 0694 УП2
    CALL load_b3_into_a0      ; 0696 ПВ
    ST.H [A2]                 ; 0698 ↑С(А)
    ADD A0                    ; 0699 +А
    ST B3                     ; 069A ↑В
    SUB B2                    ; 069B −В
    BW2 .add_h_via_a2         ; 069C УП2
    ORI $08                   ; 069E ∨ ?
    CALL save_a0_and_copy_a0_to_a1 ; 06A0 ПВ ?
    ADD.H [A2]                ; 06A2 +С(А) ?
    SUBK 1                    ; 06A3 −К ?
    BW1 .begin_load_b3_into_a0 ; 06A4 УП1 ?

.retry_load_b3_into_a0:
    CALL load_b3_into_a0      ; 06A6 ПВ ?
    ST.H [A2]                 ; 06A8 ↑С(А) ?
    CALL add_a0_into_b3       ; 06A9 ПВ ?
    SUB B2                    ; 06AB −В ?
    BW2 .addi_2e              ; 06AC УП2 ?

.begin_load_b3_into_a0:
    CALL load_b3_into_a0      ; 06AE ПВ ?
    ST.L [A2]                 ; 06B0 ↑М(А) ?
    CALL add_a0_into_b3       ; 06B1 ПВ ?
    ADD A2                    ; 06B3 +А ?
    SUBK.ST 1                 ; 06B4 −К↑ ?
    BNW1 .begin_digit_clear   ; 06B5 УП0 ?
    SUB B2                    ; 06B7 −В ?
    BW2 .subk_1               ; 06B8 УП2 ?
    JMP .retry_load_b3_into_a0 ; 06BA БП ?

.begin_digit_clear:
    CALL begin_digit_clear    ; 06BC ПВ ?
    CALL fill_digit_group     ; 06BE ПВ ?
    ADD B2                    ; 06C0 +В ?

.subk_1:
    SUBK 1                    ; 06C1 −К ?

.addi_2e:
    ADDI $2E                  ; 06C2 +С ?
    SUB A2                    ; 06C4 −А ?
    SUB A2                    ; 06C5 −А ?

.add_b4:
    ADD B4                    ; 06C6 +В

.st_a2:
    ST A2                     ; 06C7 ↑А
    SUB.L A3                  ; 06C8 −МА
    BW2 .ori_10               ; 06C9 УП2
    ST A1                     ; 06CB ↑А ?
    ORI $10                   ; 06CC ∨ ?
    CALL arithmetic_store_a0  ; 06CE ПВ ?
    ADD A2                    ; 06D0 +А ?
    JMP repeat_st_b2          ; 06D1 БП ?

.add_h_via_a2:
    ADD.H [A2]                ; 06D3 +С(А)
    SUBK 1                    ; 06D4 −К
    BW1 .add_b4               ; 06D5 УП1

.ori_40:
    ORI $40                   ; 06D7 ∨ ?
    JMP .st_a2                ; 06D9 БП ?

.ori_10:
    ORI $10                   ; 06DB ∨
    ADD B1                    ; 06DD +В
    ST A0                     ; 06DE ↑А
    ADD B7                    ; 06DF +В
    ST A1                     ; 06E0 ↑А
    ADD A2                    ; 06E1 +А
    CALL save_via_a1_then_add_a0 ; 06E2 ПВ
    ADD B2                    ; 06E4 +В
    ADD B3                    ; 06E5 +В
    ST B2                     ; 06E6 ↑В
    JMP dispatch_to_page_03   ; 06E7 БП

; Recorded calls · read before write B2, B3 · changed on return A0, A1, A2
begin_load_b2_into_a2:
    CALL load_b2_into_a2      ; 06E9 ПВ
    ADD B3                    ; 06EB +В
    ST B2                     ; 06EC ↑В
    ADD A2                    ; 06ED +А
    ST B3                     ; 06EE ↑В

; Recorded calls · changed on return A0, A1, A2
set_bits_08_in_a1:
    ORI $08                   ; 06EF ∨
    ST A1                     ; 06F1 ↑А
    ST A0                     ; 06F2 ↑А

.add_via_a1:
    ADD [A1]                  ; 06F3 +(А)
    ST A2                     ; 06F4 ↑А
    ADD [A0]                  ; 06F5 +(А)
    ST [A1]                   ; 06F6 ↑(А)
    ADD A2                    ; 06F7 +А
    ST [A0]                   ; 06F8 ↑(А)
    ADD A0                    ; 06F9 +А
    ADDK.ST 1                 ; 06FA +К↑
    ADD A1                    ; 06FB +А
    ADDK.ST 1                 ; 06FC +К↑
    BNW1 .add_via_a1          ; 06FD УП0
    RET                       ; 06FF ВВ

.org $0700

; Recorded calls · read before write B1 · changed on return A0
load_b1_into_a0:
    ADD B1                    ; 0700 +В
    ST A0                     ; 0701 ↑А

; Recorded calls · read before write A0 · changed on return A0
arithmetic_set_bits_0b:
    ORI $0B                   ; 0702 ∨
    ADD.H [A0]                ; 0704 +С(А)
    BNW1 resume_fill_digit_group ; 0705 УП0

; catalog-dryer · from $0979 to RET $072E · ACC $00 → $00
increment_a0:
    ADD A0                    ; 0707 +А
    ADDK.ST 1                 ; 0708 +К↑
    ADD A0                    ; 0709 +А
    ADD A0                    ; 070A +А
    BW1 .add_b2               ; 070B УП1
    ORI $67                   ; 070D ∨
    ADD [A0]                  ; 070F +(А)
    BW2 increment_a0          ; 0710 УП2
    BNW1 .addk_1              ; 0712 УП0
    ORI $06                   ; 0714 ∨

.addk_1:
    ADDK 1                    ; 0716 +К
    ADD [A0]                  ; 0717 +(А)
    JMP resume_fill_digit_group ; 0718 БП

.add_b2:
    ADD B2                    ; 071A +В
    ADDK.ST 1                 ; 071B +К↑
    ADD A0                    ; 071C +А
    SUBK.ST 1                 ; 071D −К↑

; Recorded calls · read before write A0 · changed on return A0
arithmetic_set_bits_10:
    ORI $10                   ; 071E ∨

resume_fill_digit_group:
    JMP fill_digit_group      ; 0720 БП
    .byte $22, $40, $C3       ; 0722 unclassified

; observed · Store through A0 down to the eight-byte boundary
; Recorded calls · read before write A0 · changed on return A0
fill_digit_group:
    ST [A0]                   ; 0725 ↑(А)

; observed · Decrement A0 and test the next group boundary
; Recorded calls · read before write A0 · changed on return A0
step_digit_group:
    ADD A0                    ; 0726 +А
    SUBK.ST 1                 ; 0727 −К↑
    ADD A0                    ; 0728 +А
    ADDK 1                    ; 0729 +К
    ANDI $07                  ; 072A ∧
    BNW1 fill_digit_group     ; 072C УП0
    RET                       ; 072E ВВ

; observed · Enter the BCDADD loop with a digit selector
; Recorded calls · read before write A1, B3 · changed on return A1, B3
add_decimal_digits:
    ADDK 3                    ; 072F +К
    ST.H A1                   ; 0730 ↑СА
    ADD A1                    ; 0731 +А
    XORI $08                  ; 0732 ДС
    ST A1                     ; 0734 ↑А
    JMP .add_b3               ; 0735 БП

.add_a1:
    ADD A1                    ; 0737 +А
    BCDADD                    ; 0738 ЦСЛ

.add_b3:
    ADD B3                    ; 0739 +В
    SUBK.ST 1                 ; 073A −К↑
    BW2 .add_a1               ; 073B УП2
    RET                       ; 073D ВВ

; Static call candidate. Bank selection and return path need a trace.
add_a0_into_b3:
    ADD A0                    ; 073E +А ?
    ST B3                     ; 073F ↑В ?
    ADD B2                    ; 0740 +В ?
    SUBK.ST 1                 ; 0741 −К↑ ?

; catalog-boiler · from $061A to RET $0754 · ACC $00 → $00
set_bits_07_in_a0:
    ORI $07                   ; 0742 ∨
    ST A0                     ; 0744 ↑А
    ADD A0                    ; 0745 +А
    ST A1                     ; 0746 ↑А
    JMP copy_via_a0_low_to_via_a1_high ; 0747 БП

repeat_add_h_via_a0:
    ADD.H [A0]                ; 0749 +С(А)
    ST.L [A1]                 ; 074A ↑М(А)
    ADD A1                    ; 074B +А
    SUBK.ST 1                 ; 074C −К↑

; Recorded calls · read before write A0, A1 · changed on return A0, A1
copy_via_a0_low_to_via_a1_high:
    ADD.L [A0]                ; 074D +М(А)
    ST.H [A1]                 ; 074E ↑С(А)
    ADD A0                    ; 074F +А
    SUBK.ST 1                 ; 0750 −К↑
    BW1 repeat_add_h_via_a0   ; 0751 УП1
    ST.L [A1]                 ; 0753 ↑М(А)
    RET                       ; 0754 ВВ

; catalog-boiler · from $02DB to RET $0766 · ACC $98 → $00
save_a1_and_copy_b1_to_a0:
    ST A1                     ; 0755 ↑А
    ADD B1                    ; 0756 +В
    ST A0                     ; 0757 ↑А
    ADD B2                    ; 0758 +В
    JMP save_via_a1_then_add_a0 ; 0759 БП

; catalog-boiler · from $0820 to RET $0766 · ACC $00 → $00
load_via_a0_into_via_a1:
    ADD [A0]                  ; 075B +(А)

; catalog-boiler · from $06E2 to RET $0766 · ACC $00 → $00
save_via_a1_then_add_a0:
    ST [A1]                   ; 075C ↑(А)
    ADD A0                    ; 075D +А
    ADDK.ST 1                 ; 075E +К↑
    ADD A1                    ; 075F +А
    ADDK.ST 1                 ; 0760 +К↑
    ADD A0                    ; 0761 +А
    ANDI $07                  ; 0762 ∧
    BNW1 load_via_a0_into_via_a1 ; 0764 УП0
    RET                       ; 0766 ВВ

; catalog-boiler · from $088E to RET $0766 · ACC $00 → $00
load_b3_into_b2_into_a1:
    CALL load_b3_into_b2      ; 0767 ПВ
    ST A1                     ; 0769 ↑А

; catalog-boiler · from $03A0 to RET $0766 · ACC $00 → $00
load_08_into_a0:
    ADDI $08                  ; 076A +С

; catalog-boiler · first entry from $076A with ACC $08
arithmetic_store_a0:
    ST A0                     ; 076C ↑А
    JMP load_via_a0_into_via_a1 ; 076D БП
    .byte $44, $2E, $F9, $94, $2F, $F2 ; 076F unclassified

; Recorded calls · changed on return A2
save_a2_then_add_a2:
    ST A2                     ; 0775 ↑А

; catalog-boiler · from $03B0 to RET $077E · ACC $00 → $00
sum_a2_and_a2:
    ADD A2                    ; 0776 +А
    ADD A2                    ; 0777 +А
    ADD A2                    ; 0778 +А
    ADD A2                    ; 0779 +А
    ST A2                     ; 077A ↑А
    ADD A2                    ; 077B +А
    ADD A2                    ; 077C +А
    ST A2                     ; 077D ↑А
    RET                       ; 077E ВВ

; Recorded calls · changed on return A0, A1
save_a0_and_copy_a0_to_a1:
    ST A0                     ; 077F ↑А
    ADD A0                    ; 0780 +А
    ST A1                     ; 0781 ↑А
    JMP copy_via_a0_high_to_via_a1_low ; 0782 БП

repeat_add_l_via_a0:
    ADD.L [A0]                ; 0784 +М(А)
    ST.H [A1]                 ; 0785 ↑С(А)
    ADD A1                    ; 0786 +А
    ADDK.ST 1                 ; 0787 +К↑

; catalog-boiler · from $03B9 to RET $0792 · ACC $00 → $00
copy_via_a0_high_to_via_a1_low:
    ADD.H [A0]                ; 0788 +С(А)
    ST.L [A1]                 ; 0789 ↑М(А)
    ADD A0                    ; 078A +А
    ADDK.ST 1                 ; 078B +К↑
    ADD A0                    ; 078C +А
    ANDI $07                  ; 078D ∧
    BNW1 repeat_add_l_via_a0  ; 078F УП0
    ST.H [A1]                 ; 0791 ↑С(А)
    RET                       ; 0792 ВВ

; Recorded calls · read before write A1 · changed on return A1, B3
arithmetic_add_3:
    ADDK 3                    ; 0793 +К
    ST.H A1                   ; 0794 ↑СА
    ADD A1                    ; 0795 +А

; observed · Toggle bit three before entering the BCD subtraction loop
; Recorded calls · changed on return A1, B3
begin_decimal_subtraction:
    XORI $08                  ; 0796 ДС
    ST A1                     ; 0798 ↑А
    ST B3                     ; 0799 ↑В
    ADDI $06                  ; 079A +С

; observed · Flags study, BCD subtraction at 07A1
decimal_loop:
    ADD B3                    ; 079C +В
    ADDK.ST 1                 ; 079D +К↑
    BW1 .ori_f9               ; 079E УП1
    ADD A1                    ; 07A0 +А
    BCDSUB                    ; 07A1 ЦВЧ
    BW2 decimal_loop          ; 07A2 УП2
    ADD A1                    ; 07A4 +А
    BCDADD                    ; 07A5 ЦСЛ

.ori_f9:
    ORI $F9                   ; 07A6 ∨
    ADD B3                    ; 07A8 +В
    RET                       ; 07A9 ВВ

; Static call candidate. Bank selection and return path need a trace.
arithmetic_subtract_high_a1:
    SUB.H A1                  ; 07AA −СА ?
    SUB.H A1                  ; 07AB −СА ?
    SUB.H A1                  ; 07AC −СА ?
    SUB.H A1                  ; 07AD −СА ?
    SUB.H A1                  ; 07AE −СА ?
    SUB.H A1                  ; 07AF −СА ?
    ADD A1                    ; 07B0 +А ?
    ST A1                     ; 07B1 ↑А ?
    RET                       ; 07B2 ВВ ?

; catalog-boiler · from $0696 to RET $07A9 · ACC $00 → $02
load_b3_into_a0:
    ADD B3                    ; 07B3 +В
    ST A0                     ; 07B4 ↑А
    JMP begin_decimal_subtraction ; 07B5 БП

arithmetic_add_a0:
    ADD A0                    ; 07B7 +А
    ADDK.ST 1                 ; 07B8 +К↑

; catalog-boiler · from $03EE to RET $07CC · ACC $00 → $00
test_via_a0_w1:
    SUB [A0]                  ; 07B9 −(А)
    BNW1 .addk_1              ; 07BA УП0
    BW2 arithmetic_add_a0     ; 07BC УП2
    ADDI $06                  ; 07BE +С

.addk_1:
    ADDK 1                    ; 07C0 +К

.addi_99:
    ADDI $99                  ; 07C1 +С
    SUB [A0]                  ; 07C3 −(А)
    ST [A0]                   ; 07C4 ↑(А)
    ADD A0                    ; 07C5 +А
    ADDK.ST 1                 ; 07C6 +К↑
    ADD A0                    ; 07C7 +А
    ANDI $07                  ; 07C8 ∧
    BNW1 .addi_99             ; 07CA УП0
    RET                       ; 07CC ВВ
    .byte $22, $C8, $C0, $64, $2C, $66, $2F, $67 ; 07CD unclassified
    .byte $C2                 ; 07D5 unclassified

; catalog-dryer · first entry from $08B0 with ACC $00
save_b4_then_add_l_a3:
    ST B4                     ; 07D6 ↑В

; catalog-dryer · first entry from $07D6 with ACC $00
dispatch_by_a3_low:
    ADD.L A3                  ; 07D7 +МА
    DISPATCH $07              ; 07D8 ПК
    .byte lo(dispatch_decimal_continuation) ; 07DA dispatch offset
    .byte lo(dispatch_to_page_00) ; 07DB dispatch offset
    .byte lo(dispatch_to_page_02) ; 07DC dispatch offset
    .byte $38                 ; 07DD unclassified
    .byte lo(return_decimal_result) ; 07DE dispatch offset
    .byte lo(return_decimal_result) ; 07DF possible offset for $07D8
    .byte lo(set_bits_c0_in_b0) ; 07E0 dispatch offset
    .byte lo(set_bits_c0_in_b0) ; 07E1 dispatch offset

; catalog-boiler · first entry from $07D8 with ACC $00
; Dispatch $07D8 index $00
dispatch_decimal_continuation:
    DISPATCH $00              ; 07E2 ПК
    .byte lo(decimal_dispatch_decimal_lookup) ; 07E4 dispatch offset

; catalog-boiler · first entry from $07D8 with ACC $00
dispatch_to_page_02:
    DISPATCH $02              ; 07E5 ПК
    .byte lo(clear_sign_if_b4_zero) ; 07E7 dispatch offset

; catalog-boiler · first entry from $07D8 with ACC $00
dispatch_to_page_00:
    DISPATCH $00              ; 07E8 ПК
    .byte lo(test_b4_before_increment) ; 07EA dispatch offset

; catalog-boiler · first entry from $07D8 with ACC $00
set_bits_c0_in_b0:
    ORI $C0                   ; 07EB ∨
    ST B0                     ; 07ED ↑В
    ST.L A3                   ; 07EE ↑МА
    PAGE                      ; 07EF УСМ
    RET                       ; 07F0 ВВ

; catalog-dryer · first entry from $07D8 with ACC $00
; Dispatch $07D8 index $04
return_decimal_result:
    RET                       ; 07F1 ВВ
    .byte $B4, $04, $1B, $C5, $30, $02, $7D, $30 ; 07F2 unclassified
    .byte $02, $79, $3B, $38, $26, $3B ; 07FA unclassified

.org $0800

; observed · Select a page and isolate the magnitude of B3
select_page_and_mask_exponent:
    PAGE                      ; 0800 УСМ
    CALL read_arithmetic_limit ; 0801 ПВ
    ADD B3                    ; 0803 +В
    ANDI magnitude_mask       ; 0804 ∧
    SUBK 1                    ; 0806 −К
    .byte $2E                 ; 0807 overlap

; Static call at 0949 lands on the operand of BW2 at 0807. Keep both bytes literal.
; Static call candidate. Bank selection and return path need a trace.
entry_0808:
    .byte $42                 ; 0808 overlap
    ADDK 4                    ; 0809 +К
    ST.L A3                   ; 080A ↑МА
    CALL begin_long_clear     ; 080B ПВ
    ADD [A0]                  ; 080D +(А)
    ADDI $70                  ; 080E +С
    BW2 .addi_0e              ; 0810 УП2
    ADD.H [A0]                ; 0812 +С(А)
    ST BE                     ; 0813 ↑В
    ADD B1                    ; 0814 +В
    SUBK.ST 1                 ; 0815 −К↑
    ADD B3                    ; 0816 +В
    ST B5                     ; 0817 ↑В
    ADD B2                    ; 0818 +В
    ST A4                     ; 0819 ↑А
    ADD B2                    ; 081A +В
    ST B3                     ; 081B ↑В
    ORI $08                   ; 081C ∨
    ST A1                     ; 081E ↑А
    ST A0                     ; 081F ↑А
    CALL load_via_a0_into_via_a1 ; 0820 ПВ

.add_be:
    ADD BE                    ; 0822 +В
    SUBK.ST 1                 ; 0823 −К↑
    ADD BE                    ; 0824 +В
    SUBK 1                    ; 0825 −К
    BW2 .multiply_decimal_operands ; 0826 УП2
    ADD B5                    ; 0828 +В
    ANDI sign_bit             ; 0829 ∧
    BW1 .add_b1               ; 082B УП1
    CALL initialize_long_digits ; 082D ПВ ?
    CALL combine_sign_and_exponent ; 082F ПВ ?

.add_b1:
    ADD B1                    ; 0831 +В
    ADDK.ST 1                 ; 0832 +К↑
    CALL load_b1_into_a0      ; 0833 ПВ
    RET                       ; 0835 ВВ

.multiply_decimal_operands:
    CALL multiply_decimal_operands ; 0836 ПВ
    CALL begin_long_clear     ; 0838 ПВ
    ADD A0                    ; 083A +А
    ST A1                     ; 083B ↑А
    CALL runtime_add_a0       ; 083C ПВ
    ADD A4                    ; 083E +А
    ST B3                     ; 083F ↑В
    JMP .add_be               ; 0840 БП

.addi_0e:
    ADDI $0E                  ; 0842 +С ?
    CALL lookup_digit_pair    ; 0844 ПВ ?
    RET                       ; 0846 ВВ ?

; observed · Save ACC in A0 and compare it with fourteen
; Recorded calls · read before write B2, B3
check_digit_bound:
    ST A0                     ; 0847 ↑А
    CALL select_arithmetic_page ; 0848 ПВ
    ADDI $0E                  ; 084A +С
    SUB A0                    ; 084C −А
    BW2 .add_l_a0             ; 084D УП2
    ADDK 4                    ; 084F +К
    ST.L A3                   ; 0850 ↑МА
    ADD.H A0                  ; 0851 +СА
    ST.H A3                   ; 0852 ↑СА
    ADD.H A0                  ; 0853 +СА
    DISPATCH $03              ; 0854 ПК
    .byte lo(divide_decimal_operands) ; 0856 dispatch offset
    .byte lo(combine_signs)   ; 0857 dispatch offset
    .byte lo(compare_b3_with_80) ; 0858 dispatch offset
    .byte lo(multiply_decimal_operands) ; 0859 dispatch offset
    .byte lo(extract_sign_then_add_a0) ; 085A dispatch offset
    .byte lo(prepare_sign_and_digit_index) ; 085B dispatch offset
    .byte $70                 ; 085C unclassified

.add_l_a0:
    ADD.L A0                  ; 085D +МА
    CALL lookup_digit_pair    ; 085E ПВ
    RET                       ; 0860 ВВ
    .byte $09, $95, $2D, $72, $82, $21, $80, $2D ; 0861 unclassified
    .byte $6C                 ; 0869 unclassified

add_80_into_b2:
    ADDI $80                  ; 086A +С ?

; Recorded calls · changed on return A0, B2
save_b2_and_reset_page:
    ST B2                     ; 086C ↑В
    PAGE                      ; 086D УСМ
    CALL begin_digit_clear    ; 086E ПВ
    CALL arithmetic_set_bits_10 ; 0870 ПВ
    RET                       ; 0872 ВВ

; catalog-boiler · first entry from $09C2 with ACC $00
arithmetic_add_b2:
    ADD B2                    ; 0873 +В
    ANDI magnitude_mask       ; 0874 ∧
    ST B2                     ; 0876 ↑В
    RET                       ; 0877 ВВ

; Static call candidate. Bank selection and return path need a trace.
arithmetic_add_1:
    ADDK 1                    ; 0878 +К ?

; observed · Set the low nibble of A3 before the division continuation
; Recorded calls · read before write B2 · changed on return A2, A3
set_division_selector:
    ADDK 1                    ; 0879 +К
    ST.L A3                   ; 087A ↑МА
    PAGE                      ; 087B УСМ
    JMP mask_b2_with_40       ; 087C БП
    .byte $2F, $B9, $B8, $C2  ; 087E unclassified

repeat_dispatch_page_07:
    DISPATCH $07              ; 0882 ПК
    .byte lo(fill_digit_group) ; 0884 dispatch offset

; catalog-boiler · first entry from $05AA with ACC $00
load_via_a0_into_b3:
    ADD [A0]                  ; 0885 +(А)
    ST B3                     ; 0886 ↑В
    JMP repeat_dispatch_page_07 ; 0887 БП

; catalog-boiler · first entry from $036D with ACC $00
load_1_into_b4:
    ADDK 1                    ; 0889 +К
    ST B4                     ; 088A ↑В
    DISPATCH $07              ; 088B ПК
    .byte lo(dispatch_by_a3_low) ; 088D dispatch offset

; catalog-boiler · first entry from $03DC with ACC $00
load_b3_into_b2_into_a1_and_dispatch:
    CALL load_b3_into_b2_into_a1 ; 088E ПВ
    DISPATCH $00              ; 0890 ПК
    .byte lo(decimal_dispatch_decimal_lookup) ; 0892 dispatch offset
    .byte $23, $0E, $23, $35, $F1, $30, $02, $C5 ; 0893 unclassified

; catalog-boiler · first entry from $05F5 with ACC $00
decrement_a0:
    ADD A0                    ; 089B +А
    SUBK.ST 1                 ; 089C −К↑
    ADD A2                    ; 089D +А
    ADD A1                    ; 089E +А
    ST A1                     ; 089F ↑А
    DISPATCH $05              ; 08A0 ПК
    .byte lo(lookup_by_a1)    ; 08A2 dispatch offset

; catalog-boiler · first entry from $0600 with ACC $00
; Dispatch $0600 index $00
clear_and_test_divisor:
    CALL begin_long_clear     ; 08A3 ПВ
    SUB [A0]                  ; 08A5 −(А)
    BW2 arithmetic_dispatch_page_02 ; 08A6 УП2
    DISPATCH $06              ; 08A8 ПК
    .byte lo(subtract_then_prepare_short) ; 08AA dispatch offset

; catalog-dryer · first entry from $067C with ACC $00
mask_b2_with_7f:
    ADD B2                    ; 08AB +В
    ANDI magnitude_mask       ; 08AC ∧
    ADD B4                    ; 08AE +В
    ST B2                     ; 08AF ↑В
    DISPATCH $07              ; 08B0 ПК
    .byte lo(save_b4_then_add_l_a3) ; 08B2 dispatch offset

arithmetic_dispatch_page_02:
    DISPATCH $02              ; 08B3 ПК ?
    .byte $F2, $38, $38, $38  ; 08B5 unclassified

mask_b2_with_40:
    ADD B2                    ; 08B9 +В
    ANDI $40                  ; 08BA ∧
    BW1 compute_arithmetic_limit_minus_one ; 08BC УП1
    SUB.L A3                  ; 08BE −МА ?
    BW2 add_b2_then_addi_80   ; 08BF УП2 ?
    ADD B2                    ; 08C1 +В ?
    ADDK 1                    ; 08C2 +К ?
    ANDI magnitude_mask       ; 08C3 ∧ ?
    BW1 resume_add_l_a3       ; 08C5 УП1 ?

; observed · Select a page before filling the short group
select_page_and_clear_digits:
    PAGE                      ; 08C7 УСМ

; observed · Fill the digit group and load $40 into B2
; Recorded calls · changed on return A0, B2
clear_digits_and_set_exponent:
    CALL begin_digit_clear    ; 08C8 ПВ
    CALL fill_digit_group     ; 08CA ПВ
    ORI $40                   ; 08CC ∨
    ST B2                     ; 08CE ↑В
    RET                       ; 08CF ВВ

resume_add_l_a3:
    ADD.L A3                  ; 08D0 +МА ?
    SUBK 1                    ; 08D1 −К ?
    BW2 select_page_and_clear_digits ; 08D2 УП2 ?

; observed · Adjust the digit index and select a page nine handler
dispatch_adjusted_digit:
    CALL adjust_digit_index   ; 08D4 ПВ
    DISPATCH $09              ; 08D6 ПК
    .byte lo(arithmetic_add_low_a3) ; 08D8 dispatch offset

add_b2_then_addi_80:
    ADD B2                    ; 08D9 +В ?
    ADDI $80                  ; 08DA +С ?
    BW2 add_80_into_b2        ; 08DC УП2 ?
    JMP select_page_and_clear_digits ; 08DE БП ?

compute_arithmetic_limit_minus_one:
    ADD [arithmetic_limit]    ; 08E0 +Я
    SUBK 1                    ; 08E2 −К
    SUB B2                    ; 08E3 −В
    BW1 dispatch_adjusted_digit ; 08E4 УП1
    SUB.L A3                  ; 08E6 −МА ?
    BW2 .addi_58              ; 08E7 УП2 ?
    ADDI $44                  ; 08E9 +С ?

.repeat:
    BANK                      ; 08EB УСП ?
    CALL invoke_editor_store_ba_and_clear_a2 ; 08EC ПВ ?
    RET                       ; 08EE ВВ ?

.addi_58:
    ADDI $58                  ; 08EF +С ?
    JMP .repeat               ; 08F1 БП ?

; observed · Start the digit helper with B2 plus one
; Recorded calls · read before write B2 · changed on return A0, A2
adjust_digit_index:
    ADD B2                    ; 08F3 +В
    ADDK 1                    ; 08F4 +К

; Recorded calls · changed on return A0, A2
arithmetic_save_a2_then_add_a2:
    CALL save_a2_then_add_a2  ; 08F5 ПВ
    CALL begin_digit_clear    ; 08F7 ПВ
    ADD A0                    ; 08F9 +А
    SUB.H A2                  ; 08FA −СА
    ST A0                     ; 08FB ↑А
    RET                       ; 08FC ВВ
    .byte $38, $26, $3B       ; 08FD unclassified

.org $0900

; catalog-calibration1 · first entry from $08D6 with ACC $00
arithmetic_add_low_a3:
    ADD.L A3                  ; 0900 +МА
    SUBK 2                    ; 0901 −К
    BW2 branch_0950           ; 0902 УП2
    ADD B2                    ; 0904 +В
    ADDI $80                  ; 0905 +С
    BW2 .add_l_a3             ; 0907 УП2

.add_l_a2:
    ADD.L A2                  ; 0909 +МА
    ADDI $08                  ; 090A +С
    BNW1 .invoke_fill_digit_group ; 090C УП0
    CALL arithmetic_store_low_via_a0 ; 090E ПВ
    RET                       ; 0910 ВВ

.invoke_fill_digit_group:
    CALL fill_digit_group     ; 0911 ПВ ?
    RET                       ; 0913 ВВ ?

.add_l_a3:
    ADD.L A3                  ; 0914 +МА ?
    SUBK 1                    ; 0915 −К ?
    BW2 .add_l_a2             ; 0916 УП2 ?
    ADD.L A2                  ; 0918 +МА ?
    ADDI $08                  ; 0919 +С ?
    BW1 add_l_via_a0          ; 091B УП1 ?
    CALL scan_for_nonzero_and_test_w1 ; 091D ПВ ?
    SUB B9                    ; 091F −В ?
    CALL increment_a0         ; 0920 ПВ ?

remaining_digit_count:
    ADD [arithmetic_limit]    ; 0922 +Я ?
    SUB B2                    ; 0924 −В ?
    SUBK 1                    ; 0925 −К ?
    BW1 .done                 ; 0926 УП1 ?
    DISPATCH $08              ; 0928 ПК ?
    .byte $E6                 ; 092A unclassified

.done:
    RET                       ; 092B ВВ ?

add_l_via_a0:
    ADD.L [A0]                ; 092C +М(А) ?
    JMP test_against_00       ; 092D БП ?
    .byte $38                 ; 092F unclassified

; Toggle A4.H. Return the high nibble of A2 on 0 → 1 or the low nibble
; on 1 → 0. Only the low path advances B5. Compare П7 $39F0.
select_math_nibble:
    ADD.H A4                  ; 0930 +СА
    XORI $01                  ; 0931 ДС
    ST.H A4                   ; 0933 ↑СА
    BNW1 .add_h_a2            ; 0934 УП0
    ADD B5                    ; 0936 +В
    ADDK.ST 1                 ; 0937 +К↑
    ADD.L A2                  ; 0938 +МА
    RET                       ; 0939 ВВ

.add_h_a2:
    ADD.H A2                  ; 093A +СА
    RET                       ; 093B ВВ
    .byte $26, $3B, $38, $38  ; 093C unclassified

test_against_00:
    XORI $00                  ; 0940 ДС ?
    BNW1 .st_a3               ; 0942 УП0 ?
    CALL retreat_scan_pointer ; 0944 ПВ ?
    BNW1 .call                ; 0946 УП0 ?
    RET                       ; 0948 ВВ ?

.call:
    CALL entry_0808           ; 0949 ПВ ?

.st_a3:
    ST A3                     ; 094B ↑А ?
    ST.L [A0]                 ; 094C ↑М(А) ?
    CALL arithmetic_add_high_via_a0 ; 094D ПВ ?
    .byte $2F                 ; 094F unclassified

branch_0950:
    .byte $22, $57            ; 0950 unclassified
    JMP remaining_digit_count ; 0952 БП ?
    .byte $69                 ; 0954 unclassified

; Recorded calls · changed on return A0, A2
begin_arithmetic_save_a2_then_add_a2:
    CALL arithmetic_save_a2_then_add_a2 ; 0955 ПВ
    ADD.L A2                  ; 0957 +МА
    ADDI $08                  ; 0958 +С
    BW1 .add_l                ; 095A УП1
    CALL arithmetic_set_bits_0b ; 095C ПВ
    ADDI $07                  ; 095E +С
    ST A0                     ; 0960 ↑А
    SUB [A0]                  ; 0961 −(А)
    BW2 arithmetic_dispatch_page_08 ; 0962 УП2
    RET                       ; 0964 ВВ

.add_l:
    ADD.L [A0]                ; 0965 +М(А)
    ADDI $0B                  ; 0966 +С
    BW1 arithmetic_add_high_via_a0 ; 0968 УП1

; Recorded calls · read before write A0 · changed on return A0
arithmetic_store_low_via_a0:
    ST.L [A0]                 ; 096A ↑М(А)

invoke_step_digit_group:
    CALL step_digit_group     ; 096B ПВ
    RET                       ; 096D ВВ

; catalog-dryer · from $0992 to RET $096D · ACC $00 → $00
arithmetic_add_high_via_a0:
    ADD.H [A0]                ; 096E +С(А)
    ADDI $07                  ; 096F +С
    BW1 .invoke_increment_a0  ; 0971 УП1
    ADD.H [A0]                ; 0973 +С(А)
    ADDK 1                    ; 0974 +К
    ST.H [A0]                 ; 0975 ↑С(А)
    ST.L [A0]                 ; 0976 ↑М(А)
    JMP invoke_step_digit_group ; 0977 БП

.invoke_increment_a0:
    CALL increment_a0         ; 0979 ПВ
    RET                       ; 097B ВВ

arithmetic_dispatch_page_08:
    DISPATCH $08              ; 097C ПК ?
    .byte $C7                 ; 097E unclassified

; catalog-dryer · from $3A7A to RET $0987 · ACC $00 → $00
save_b0_and_reset_page:
    ST B0                     ; 097F ↑В
    PAGE                      ; 0980 УСМ
    CALL compare_b2_with_40   ; 0981 ПВ
    BNW1 .begin_adjust_digit_index ; 0983 УП0
    CALL save_b2_and_reset_page ; 0985 ПВ
    RET                       ; 0987 ВВ

.begin_adjust_digit_index:
    CALL adjust_digit_index   ; 0988 ПВ
    ADD.L A2                  ; 098A +МА
    ADDI $08                  ; 098B +С
    BW1 .call                 ; 098D УП1
    CALL increment_a0         ; 098F ПВ
    RET                       ; 0991 ВВ

.call:
    CALL arithmetic_add_high_via_a0 ; 0992 ПВ
    RET                       ; 0994 ВВ

; Recorded calls · read before write B2
compare_b2_with_40:
    ADD B2                    ; 0995 +В
    XORI $40                  ; 0996 ДС
    BNW1 .done                ; 0998 УП0
    ADD [leading_digits]      ; 099A +Я
    XORI $00                  ; 099C ДС

.done:
    RET                       ; 099E ВВ

; Recorded calls · changed on return A2, B1
read_arithmetic_limit:
    ADD [arithmetic_limit]    ; 099F +Я
    CALL save_a2_then_add_a2  ; 09A1 ПВ
    ADDI $07                  ; 09A3 +С
    SUB.H A2                  ; 09A5 −СА
    ST B1                     ; 09A6 ↑В
    RET                       ; 09A7 ВВ
    .byte $93, $20, $04, $2D, $B0, $30, $07, $D6 ; 09A8 unclassified
    .byte $23, $57, $31, $01, $4D, $3B ; 09B0 unclassified

; Recorded calls · read before write BF
compare_bf_with_20:
    ADD BF                    ; 09B6 +В
    XORI $20                  ; 09B7 ДС
    BW1 .done                 ; 09B9 УП1
    ADD BF                    ; 09BB +В
    XORI $21                  ; 09BC ДС

.done:
    RET                       ; 09BE ВВ

; catalog-boiler · from $3A46 to RET $0877 · ACC $00 → $00
dispatch_by_biased_a6:
    ADD A6                    ; 09BF +А
    ADDI $F4                  ; 09C0 +С
    DISPATCH $08              ; 09C2 ПК
    .byte lo(arithmetic_add_b2) ; 09C4 dispatch offset
    .byte $61, $7A            ; 09C5 unclassified

; observed · Select the page and set up the longer digit group
initialize_long_digits:
    PAGE                      ; 09C7 УСМ
    CALL begin_long_clear     ; 09C8 ПВ
    CALL arithmetic_set_bits_10 ; 09CA ПВ
    ST B3                     ; 09CC ↑В
    RET                       ; 09CD ВВ

; catalog-dryer · first entry from $0679 with ACC $00
test_a3_low_against_04:
    ADD.L A3                  ; 09CE +МА
    XORI $04                  ; 09CF ДС
    BW1 .done                 ; 09D1 УП1
    DISPATCH $07              ; 09D3 ПК ?
    .byte $D6                 ; 09D5 unclassified

.done:
    RET                       ; 09D6 ВВ
    .byte $00, $D1, $07, $25, $22, $40, $C2, $2F ; 09D7 unclassified
    .byte $A8                 ; 09DF unclassified

; Recorded calls · read before write B2 · changed on return A2
load_b2_into_a2:
    ADD B2                    ; 09E0 +В
    ST A2                     ; 09E1 ↑А
    PAGE                      ; 09E2 УСМ
    RET                       ; 09E3 ВВ

; catalog-boiler · from $0767 to RET $09E7 · ACC $00 → $00
load_b3_into_b2:
    ADD B3                    ; 09E4 +В
    ST B2                     ; 09E5 ↑В
    PAGE                      ; 09E6 УСМ
    RET                       ; 09E7 ВВ
    .byte $27, $C0, $23, $09, $29, $15, $5B, $3B ; 09E8 unclassified
    .byte $38                 ; 09F0 unclassified

; Recorded calls · changed on return B0, B1, B5, B6
save_b0_and_read_device:
    ST B0                     ; 09F1 ↑В
    ADD [device_code]         ; 09F2 +Я
    XORI $06                  ; 09F4 ДС
    BNW1 .add_b0              ; 09F6 УП0
    ADD B0                    ; 09F8 +В ?
    CALL select_printer       ; 09F9 ПВ ?
    RET                       ; 09FB ВВ ?

.add_b0:
    ADD B0                    ; 09FC +В
    CALL emit_encoded_character ; 09FD ПВ
    RET                       ; 09FF ВВ
