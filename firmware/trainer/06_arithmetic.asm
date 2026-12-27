; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Digit normalization and arithmetic dispatch
; ===========================================

; Focus · Arithmetic routing · Follow the transfer to page $08 and the short operand path.
.org $0600

; Contract · Enter the page eight arithmetic table. The first entry tests the divisor.
dispatch_divisor_check:
    DISPATCH $08              ; 0600 ПК
    .byte lo(clear_and_test_divisor) ; 0602 dispatch offset
    .byte $38                 ; 0603 unclassified

; observed · Enter BCD subtraction before selecting the shorter digit group
subtract_then_prepare_short:
    CALL begin_decimal_subtraction ; 0604 ПВ
    ADD B4                    ; 0606 +В
    ST B4                     ; 0607 ↑В
    CALL select_second_group_start ; 0608 ПВ
    ADD A0                    ; 060A +А
    ST A2                     ; 060B ↑А
    ORI $10                   ; 060C ∨
    ST A1                     ; 060E ↑А
    CALL finish_shifted_digit_pair ; 060F ПВ
    SUB B4                    ; 0611 −В
    BNW1 .begin_digit_clear   ; 0612 УП0
    ADD B2                    ; 0614 +В
    SUBK.ST 1                 ; 0615 −К↑
    CALL begin_decimal_subtraction ; 0616 ПВ
    ADD B4                    ; 0618 +В
    ST B4                     ; 0619 ↑В
    CALL start_backward_nibble_shift ; 061A ПВ

.begin_digit_clear:
    CALL select_first_digit_group ; 061C ПВ
    ST A1                     ; 061E ↑А
    ADD A0                    ; 061F +А
    ADD A0                    ; 0620 +А
    ST A2                     ; 0621 ↑А
    JMP .extract_digit_pair   ; 0622 БП

.read_high_digit:
    ADD.H [A2]                ; 0624 +С(А)

.extract_digit_pair:
    CALL select_decimal_dividend ; 0625 ПВ
    ST.H [A0]                 ; 0627 ↑С(А)
    ADD A2                    ; 0628 +А
    ADDK.ST 1                 ; 0629 +К↑
    ADD.L [A2]                ; 062A +М(А)
    CALL select_decimal_dividend ; 062B ПВ
    ST.L [A0]                 ; 062D ↑М(А)
    ADD A0                    ; 062E +А
    SUBK.ST 1                 ; 062F −К↑
    ADD A1                    ; 0630 +А
    ADDK.ST 1                 ; 0631 +К↑
    ADD B1                    ; 0632 +В
    SUB A0                    ; 0633 −А
    BNW1 .read_high_digit     ; 0634 УП0
    CALL start_forward_nibble_shift ; 0636 ПВ
    ADD B4                    ; 0638 +В
    ST.H [A1]                 ; 0639 ↑С(А)
    ADD B4                    ; 063A +В
    ANDI sign_bit             ; 063B ∧
    ST B4                     ; 063D ↑В
    CALL select_first_digit_group ; 063E ПВ

; Dispatch $03F7 index $00
; observed · Scan packed digits from A0. Skip zero bytes in pairs and adjust B2 for a leading zero nibble.
; Contract · ACC zero. Scan [A0] from most significant digits. A zero byte costs two places in B2 and decrements A0. A zero high digit costs one. A1 tracks the destination.
normalize_decimal_digits:
.scope
.reg exponent, B2
.reg pair_index, A0
    SUB [pair_index]          ; 0640 −(А)
    BW2 .skip_zero_pair       ; 0641 УП2
    ADD.H [pair_index]        ; 0643 +С(А)
    SUBK 1                    ; 0644 −К
    BW1 .high_digit_present   ; 0645 УП1
    ADD exponent              ; 0647 +В
    SUBK.ST 1                 ; 0648 −К↑
    CALL shift_low_digit_in_place ; 0649 ПВ
    JMP .retreat_destination  ; 064B БП

.skip_zero_pair:
    ADD exponent              ; 064D +В
    SUBK.ST 2                 ; 064E −К↑
    ADD pair_index            ; 064F +А
    SUBK.ST 1                 ; 0650 −К↑
    BW2 normalize_decimal_digits ; 0651 УП2
    JMP mark_exponent_and_dispatch ; 0653 БП
.endscope

.high_digit_present:
    ORI $09                   ; 0655 ∨
    ADD A0                    ; 0657 +А
    BW1 test_a3_low           ; 0658 УП1
    CALL copy_digits_backward ; 065A ПВ

.write_digit:
    ST [A1]                   ; 065C ↑(А)

.retreat_destination:
    ADD A1                    ; 065D +А
    SUBK.ST 1                 ; 065E −К↑
    BW1 .write_digit          ; 065F УП1

; Contract · Compare the low mode digit in A3 before inspecting the leading exponent.
test_a3_low:
    SUB.L A3                  ; 0661 −МА
    BW1 .check_exponent       ; 0662 УП1
    CALL inspect_leading_digit ; 0664 ПВ

.check_exponent:
    ORI $C0                   ; 0666 ∨
    ADD B2                    ; 0668 +В
    ANDI $C0                  ; 0669 ∧
    ST A1                     ; 066B ↑А
    BW1 route_arithmetic_tail ; 066C УП1
    ADD A1                    ; 066E +А
    ADD A1                    ; 066F +А
; After masking at $0669, A1 can be $00, $40, $80 or $C0.
; $00 has already left at $066C. Doubling $80 or $C0 carries.
; Only $40 can fall through to the underflow dispatch. П7 $16CC
; checks the same carry and clears the group without a dispatch.
    BW2 route_exponent_adjustment ; 0670 УП2
    DISPATCH $09              ; 0672 ПК · tiny-product
    .byte lo(clear_underflow_result) ; 0674 dispatch offset from $0672
    .byte $25                 ; 0675 unclassified

mark_exponent_and_dispatch:
    ORI $40                   ; 0676 ∨

save_exponent_and_dispatch:
    ST B2                     ; 0678 ↑В
    DISPATCH $09              ; 0679 ПК
    .byte lo(check_mode_four) ; 067B dispatch offset

route_exponent_adjustment:
    DISPATCH $08              ; 067C ПК
    .byte lo(adjust_unsigned_exponent) ; 067E dispatch offset

route_arithmetic_tail:
    DISPATCH $08              ; 067F ПК · format-overflow
    .byte lo(route_arithmetic_error) ; 0681 dispatch offset via $067F

route_normalization_setup:
    DISPATCH $03              ; 0682 ПК
    .byte lo(clear_before_normalization) ; 0684 dispatch offset
    .byte $38                 ; 0685 unclassified

; Contract · Page and ACC zero. Use $07…00 over $0F…08 and the
;   signed scale difference B2 − B3. Count successful subtractions
;   into $17…10, high digit first. A2 starts at $17. Suppress one
;   leading zero by reusing the high digit. A0, A1, B3, B4, the divisor
;   and both flags are scratch. When A3.low is zero store the quotient
;   at page zero B7 and normalize the remainder. The copy back to $00…07
;   is observed at П7 $10A1 only. Compare П7 $105C.
split_quotient:
    CALL split_sign_and_mode  ; 0686 ПВ
    ORI $17                   ; 0688 ∨
    ST A0                     ; 068A ↑А
    ADD A0                    ; 068B +А
.scope
.reg quotient_pair, A2
.reg quotient_sign, B4
    ST quotient_pair          ; 068C ↑А
    CALL fill_digit_group     ; 068D ПВ
    ADD B2                    ; 068F +В
    SUB B3                    ; 0690 −В
    ST B2                     ; 0691 ↑В
    ADD B2                    ; 0692 +В
    ADD B2                    ; 0693 +В
; Doubling the signed difference shifts its sign into W2. A smaller
; scale leaves no units digit. The zero header is $40.
    BW2 .mark_empty_group     ; 0694 УП2
    CALL divide_saved_digit_group ; 0696 ПВ
    ST.H [quotient_pair]      ; 0698 ↑С(А)
    ADD A0                    ; 0699 +А
    ST B3                     ; 069A ↑В
    SUB B2                    ; 069B −В
    BW2 .test_first_digit     ; 069C УП2
; Shift the divisor one digit toward the low end once. Later digits
; multiply the remainder by ten instead. A first digit of zero leaves
; W1 clear after SUBK 1 and reuses the high half of $17.
    ORI $08                   ; 069E ∨
    CALL start_forward_nibble_shift ; 06A0 ПВ
    ADD.H [quotient_pair]     ; 06A2 +С(А)
    SUBK 1                    ; 06A3 −К
    BW1 .store_low_quotient_digit ; 06A4 УП1

.store_high_quotient_digit:
    CALL divide_saved_digit_group ; 06A6 ПВ
    ST.H [quotient_pair]      ; 06A8 ↑С(А)
    CALL save_quotient_digit_and_shift ; 06A9 ПВ
    SUB B2                    ; 06AB −В
    BW2 .calculate_digit_span ; 06AC УП2

.store_low_quotient_digit:
    CALL divide_saved_digit_group ; 06AE ПВ
    ST.L [quotient_pair]      ; 06B0 ↑М(А)
    CALL save_quotient_digit_and_shift ; 06B1 ПВ
    ADD quotient_pair         ; 06B3 +А
    SUBK.ST 1                 ; 06B4 −К↑
; The previous instruction decrements A2. A low-nibble borrow
; exhausts the digit positions. In large-exp this leads to the
; group clear before the eventual 0122 diagnostic.
    BNW1 .begin_digit_clear   ; 06B5 УП0
    SUB B2                    ; 06B7 −В
    BW2 .reduce_digit_bias    ; 06B8 УП2
    JMP .store_high_quotient_digit ; 06BA БП

; The low digit at $10 filled the last pair. Drop any remainder and
; add the places still owed in B2 to the sixteen-digit scale of 15.
.begin_digit_clear:
    CALL select_first_digit_group ; 06BC ПВ · large-exp
    CALL fill_digit_group     ; 06BE ПВ · large-exp
    ADD B2                    ; 06C0 +В · large-exp

.reduce_digit_bias:
    SUBK 1                    ; 06C1 −К

; $2E = twice $17. Each pair below $17 accounts for two positions.
; The low-digit path has already decremented A2 and subtracts one.
.calculate_digit_span:
    ADDI $2E                  ; 06C2 +С
    SUB quotient_pair         ; 06C4 −А
    SUB quotient_pair         ; 06C5 −А

.include_sign:
    ADD quotient_sign         ; 06C6 +В
.endscope

.save_digit_span:
.scope
.reg quotient_header, A2
.reg result_mode, A3
    ST quotient_header        ; 06C7 ↑А
    SUB.L result_mode         ; 06C8 −МА
; ST clears ACC, so zero minus A3.low sets W2 only in mode zero.
    BW2 .prepare_group_copy   ; 06C9 УП2
; Unobserved entry. A nonzero mode would set A1 to zero here.
; Compare the INT return at П7 $10A1. This copy uses the same page
; throughout and can keep the header in A2.
    ST A1                     ; 06CB ↑А ?
    ORI $10                   ; 06CC ∨ ?
    CALL select_digit_copy_source ; 06CE ПВ ?
    ADD quotient_header       ; 06D0 +А ?
    JMP save_exponent_and_dispatch ; 06D1 БП ?
.endscope

.test_first_digit:
.scope
.reg quotient_pair, A2
    ADD.H [quotient_pair]     ; 06D3 +С(А)
.endscope
    SUBK 1                    ; 06D4 −К
    BW1 .include_sign         ; 06D5 УП1

.mark_empty_group:
    ORI $40                   ; 06D7 ∨
    JMP .save_digit_span      ; 06D9 БП

; EXP(123.45) has integer quotient 53. Write header $01 at $98
; then pairs $11+B1 through $17. The last is $53 at $9C for
; B1 = 3 and at $9F for B1 = 0. Keep the remainder in group zero.
.prepare_group_copy:
.scope
.reg quotient_header, A2
.reg skipped_pairs, B1
.reg field_offset, B7
    ORI $10                   ; 06DB ∨
    ADD skipped_pairs         ; 06DD +В
    ST A0                     ; 06DE ↑А
    ADD field_offset          ; 06DF +В
    ST A1                     ; 06E0 ↑А
    ADD quotient_header       ; 06E1 +А
    CALL write_digit_and_advance ; 06E2 ПВ
.endscope
    ADD B2                    ; 06E4 +В
    ADD B3                    ; 06E5 +В
    ST B2                     ; 06E6 ↑В
    JMP route_normalization_setup ; 06E7 БП

; Contract · Save B2 in A2 and restore page zero. Exchange B2 and B3 before falling through to exchange all eight digit pairs.
exchange_decimal_operands:
    CALL save_active_exponent ; 06E9 ПВ
    ADD B3                    ; 06EB +В
    ST B2                     ; 06EC ↑В
    ADD A2                    ; 06ED +А
    ST B3                     ; 06EE ↑В

; Contract · ACC and page zero. Exchange $00…07 with $08…0F. Leave the headers unchanged at this entry. Stop on W1 from incrementing A1 to $10. A0 ends at eight, A2 holds the original $0F. Return ACC zero and W2 clear. Compare П7 $1B06.
exchange_digit_groups:
.scope
.reg left_pair, A0
.reg right_pair, A1
.reg saved_pair, A2
    ORI $08                   ; 06EF ∨
    ST right_pair             ; 06F1 ↑А
    ST left_pair              ; 06F2 ↑А

.exchange_pair:
    ADD [right_pair]          ; 06F3 +(А)
    ST saved_pair             ; 06F4 ↑А
    ADD [left_pair]           ; 06F5 +(А)
; In procedure-sine the last pair transfers the unassigned marker
; from $07 to $0F. Follow the split at $0310.
    ST [right_pair]           ; 06F6 ↑(А)
    ADD saved_pair            ; 06F7 +А
    ST [left_pair]            ; 06F8 ↑(А)
    ADD left_pair             ; 06F9 +А
    ADDK.ST 1                 ; 06FA +К↑
    ADD right_pair            ; 06FB +А
    ADDK.ST 1                 ; 06FC +К↑
; W1 belongs to the second increment. W2 stays clear.
    BNW1 .exchange_pair       ; 06FD УП0
    RET                       ; 06FF ВВ
.endscope

; Focus · Operand staging · Trace the register transfer into the A0 pointer.
.org $0700

; Contract · ACC zero. Copy the first discarded pair offset from B1 to A0.
;   Round at five using the high digit, filling down to an eight-byte
;   boundary. For 3.**12, $0304 retains eight digits with B1 = 3 and
;   $0664 retains six with B1 = 4. D-RUN uses zero and one. See П7 $17A4.
inspect_leading_digit:
    ADD B1                    ; 0700 +В
    ST A0                     ; 0701 ↑А

; Contract · ACC zero. Adding eleven to [A0].high carries in W1 for
;   digits at least five. On carry advance through $0707 to round up.
;   Otherwise clear through the group boundary. In fraction-nine $07D8
;   skips the load of B1 and A0 is $FF, clearing $FF…F8 on page zero.
test_leading_nibble:
    ORI $0B                   ; 0702 ∨
    ADD.H [A0]                ; 0704 +С(А)
    BNW1 continue_digit_fill  ; 0705 УП0

; Contract · Carry one from the preceding pair. Increment A0. If its
;   low digit doubles with carry, raise B2 and seed the leading pair
;   with $10. Otherwise $67 + pair sets W2 for $99 and W1 for units nine.
;   Skip each $99. To correct the next pair add seven for a units carry
;   or one otherwise. Write it and clear below it. Compare П7 $17AB.
round_pair_up:
    ADD A0                    ; 0707 +А
    ADDK.ST 1                 ; 0708 +К↑
    ADD A0                    ; 0709 +А
    ADD A0                    ; 070A +А
    BW1 .raise_scale  ; 070B УП1
    ORI $67                   ; 070D ∨
    ADD [A0]                  ; 070F +(А)
    BW2 round_pair_up    ; 0710 УП2
    BNW1 .add_unit ; 0712 УП0
    ORI $06                   ; 0714 ∨

.add_unit:
    ADDK 1                    ; 0716 +К
    ADD [A0]                  ; 0717 +(А)
    JMP continue_digit_fill   ; 0718 БП

.raise_scale:
    ADD B2                    ; 071A +В
    ADDK.ST 1                 ; 071B +К↑
    ADD A0                    ; 071C +А
    SUBK.ST 1                 ; 071D −К↑

; Contract · Set the leading unit digit before entering the common group fill.
seed_leading_one:
    ORI $10                   ; 071E ∨

continue_digit_fill:
    JMP fill_digit_group      ; 0720 БП
    .byte $22, $40, $C3       ; 0722 unclassified

; observed · Store through A0 down to the eight-byte boundary
; Contract · Write ACC at [A0] and descend to the group boundary. Later iterations store cleared ACC.
fill_digit_group:
.scope
.reg digit_offset, A0
    ST [digit_offset]         ; 0725 ↑(А)

; observed · Decrement A0 and test the next group boundary
step_digit_group:
    ADD digit_offset          ; 0726 +А
    SUBK.ST 1                 ; 0727 −К↑
    ADD digit_offset          ; 0728 +А
    ADDK 1                    ; 0729 +К
    ANDI $07                  ; 072A ∧
    BNW1 fill_digit_group     ; 072C УП0
    RET                       ; 072E ВВ
.endscope

; observed · Enter the BCDADD loop with a digit selector
add_decimal_digits:
    ADDK 3                    ; 072F +К
; Entry · From $07D8 mode fourteen, skip the bias of three.
;   With ACC zero and A1.low zero, XOR selects $08. Starting B3 at
;   $FF adds group eight to group zero 255 times. The final decrement
;   borrows, restoring B3 to $FF and returning to $0838.
add_shifted_group:
    ST.H A1                   ; 0730 ↑СА
    ADD A1                    ; 0731 +А
    XORI $08                  ; 0732 ДС
    ST A1                     ; 0734 ↑А
    JMP .count_remaining_groups ; 0735 БП

.add_next_group:
    ADD A1                    ; 0737 +А
    BCDADD                    ; 0738 ЦСЛ

.count_remaining_groups:
    ADD B3                    ; 0739 +В
    SUBK.ST 1                 ; 073A −К↑
    BW2 .add_next_group       ; 073B УП2
    RET                       ; 073D ВВ

; Contract · With ACC zero save A0 in B3 and decrement B2. Shift the first eight pairs one digit toward $07. A0, A1 and both flags change. The last low digit is cleared at $0753. Compare П7 $1100.
save_quotient_digit_and_shift:
    ADD A0                    ; 073E +А
    ST B3                     ; 073F ↑В
    ADD B2                    ; 0740 +В
    SUBK.ST 1                 ; 0741 −К↑

; observed · Point both offsets at the end of the eight-byte group. The first move is low to high.
start_backward_nibble_shift:
    ORI $07                   ; 0742 ∨
    ST A0                     ; 0744 ↑А
    ADD A0                    ; 0745 +А
    ST A1                     ; 0746 ↑А
    JMP shift_low_digit_in_place ; 0747 БП

shift_high_digit_backward:
    ADD.H [A0]                ; 0749 +С(А)
    ST.L [A1]                 ; 074A ↑М(А)
    ADD A1                    ; 074B +А
    SUBK.ST 1                 ; 074C −К↑

; Contract · Copy the low digit to the high half of the destination and walk backwards.
shift_low_digit_in_place:
    ADD.L [A0]                ; 074D +М(А)
    ST.H [A1]                 ; 074E ↑С(А)
    ADD A0                    ; 074F +А
    SUBK.ST 1                 ; 0750 −К↑
    BW1 shift_high_digit_backward ; 0751 УП1
    ST.L [A1]                 ; 0753 ↑М(А)
    RET                       ; 0754 ВВ

; Contract · ACC supplies the destination, B1 the source and B2 the first byte to copy.
start_copy_with_exponent:
    ST A1                     ; 0755 ↑А
    ADD B1                    ; 0756 +В
    ST A0                     ; 0757 ↑А
    ADD B2                    ; 0758 +В
    JMP write_digit_and_advance ; 0759 БП

; observed · Copy from A0 through A1 and stop when A0 reaches the next eight-byte boundary.
; Contract · Start with ACC zero, source in A0 and destination in A1. Copy ascending pairs to the next source boundary divisible by eight. Return both cursors past the last byte. The copy treats $FF like any pair.
copy_digit_group:
    ADD [A0]                  ; 075B +(А)

; Contract · Use ACC instead of reading the first pair. Write at A1, advance A0 and A1, then continue copying if the low three bits of A0 are nonzero. Return ACC zero.
write_digit_and_advance:
; In revisit-one the leading $FF travels through $A1 and back via
; $0595. The digit copy itself never checks the marker.
    ST [A1]                   ; 075C ↑(А)
    ADD A0                    ; 075D +А
    ADDK.ST 1                 ; 075E +К↑
    ADD A1                    ; 075F +А
    ADDK.ST 1                 ; 0760 +К↑
    ADD A0                    ; 0761 +А
    ANDI $07                  ; 0762 ∧
    BNW1 copy_digit_group     ; 0764 УП0
    RET                       ; 0766 ВВ

; Contract · Adopt the saved exponent and copy from the second digit group.
prepare_digit_group_copy:
    CALL restore_saved_exponent ; 0767 ПВ
    ST A1                     ; 0769 ↑А

; Contract · Begin the copy at offset eight in the digit area.
copy_second_digit_group_bytes:
    ADDI $08                  ; 076A +С

; Contract · Start the common digit copy at the source offset in ACC.
select_digit_copy_source:
    ST A0                     ; 076C ↑А
    JMP copy_digit_group      ; 076D БП

; Observed from $04EA. See a-error-5.
compare_arithmetic_limit:
    SUB B4                    ; 076F −В
    BW2 route_arithmetic_result ; 0770 УП2

; With the negative sign path and A4.low = 2, the sum is $14.
; The lookup at $041B then supplies $BE instead of $93.
select_negative_limit:
    ADD.L A4                  ; 0772 +МА · power-small
    JMP read_limit_selector   ; 0773 БП · power-small

; observed · Save ACC in A2, then multiply by eight to obtain the group offset.
scale_group_number:
    ST A2                     ; 0775 ↑А

; Contract · Eight bytes separate successive groups. Scale the group index before lookup.
scale_group_index_by_eight:
    ADD A2                    ; 0776 +А
    ADD A2                    ; 0777 +А
    ADD A2                    ; 0778 +А
    ADD A2                    ; 0779 +А
    ST A2                     ; 077A ↑А
    ADD A2                    ; 077B +А
    ADD A2                    ; 077C +А
    ST A2                     ; 077D ↑А
    RET                       ; 077E ВВ

; Contract · Start both cursors at the same offset for an in-place digit shift.
start_forward_nibble_shift:
    ST A0                     ; 077F ↑А
    ADD A0                    ; 0780 +А
    ST A1                     ; 0781 ↑А
    JMP shift_high_digit_in_place ; 0782 БП

shift_low_digit_forward:
    ADD.L [A0]                ; 0784 +М(А)
    ST.H [A1]                 ; 0785 ↑С(А)
    ADD A1                    ; 0786 +А
    ADDK.ST 1                 ; 0787 +К↑

; Contract · Move each high digit into a low half and walk the group forwards.
shift_high_digit_in_place:
    ADD.H [A0]                ; 0788 +С(А)
    ST.L [A1]                 ; 0789 ↑М(А)
    ADD A0                    ; 078A +А
    ADDK.ST 1                 ; 078B +К↑
    ADD A0                    ; 078C +А
    ANDI $07                  ; 078D ∧
    BNW1 shift_low_digit_forward ; 078F УП0
    ST.H [A1]                 ; 0791 ↑С(А)
    RET                       ; 0792 ВВ

; Contract · Toggle the group-select bit before using the pair as the dividend.
select_decimal_dividend:
    ADDK 3                    ; 0793 +К
    ST.H A1                   ; 0794 ↑СА
    ADD A1                    ; 0795 +А

; observed · Toggle bit three before entering the BCD subtraction loop
begin_decimal_subtraction:
    XORI $08                  ; 0796 ДС
    ST A1                     ; 0798 ↑А
    ST B3                     ; 0799 ↑В
    ADDI $06                  ; 079A +С

; observed · Flags study, BCD subtraction at 07A1
decimal_loop:
    ADD B3                    ; 079C +В
    ADDK.ST 1                 ; 079D +К↑
    BW1 .return_adjusted_quotient ; 079E УП1
    ADD A1                    ; 07A0 +А
; A successful subtraction takes the loop at $07A2. On borrow, $07A5 restores the remainder.
    BCDSUB                    ; 07A1 ЦВЧ
    BW2 decimal_loop          ; 07A2 УП2
    ADD A1                    ; 07A4 +А
    BCDADD                    ; 07A5 ЦСЛ

.return_adjusted_quotient:
    ORI $F9                   ; 07A6 ∨
    ADD B3                    ; 07A8 +В
    RET                       ; 07A9 ВВ

; Contract · With ACC zero convert the packed byte in A1 to a binary count. Subtract its high nibble six times, so 16t + u becomes 10t + u. Only A1 and flags change. ST clears ACC before returning to $048B. All nine bytes match П7 $1709.
unpack_scale_digits:
.scope
.reg packed_pair, A1
    SUB.H packed_pair         ; 07AA −СА · power-index
    SUB.H packed_pair         ; 07AB −СА · power-index
    SUB.H packed_pair         ; 07AC −СА · power-index
    SUB.H packed_pair         ; 07AD −СА · power-index
    SUB.H packed_pair         ; 07AE −СА · power-index
    SUB.H packed_pair         ; 07AF −СА · power-index
    ADD packed_pair           ; 07B0 +А · power-index
    ST packed_pair            ; 07B1 ↑А · power-index
    RET                       ; 07B2 ВВ · power-index
.endscope

; Contract · Start decimal subtraction at the saved offset in B3.
divide_saved_digit_group:
    ADD B3                    ; 07B3 +В
    ST A0                     ; 07B4 ↑А
    JMP begin_decimal_subtraction ; 07B5 БП

skip_zero_digit_pair:
    ADD A0                    ; 07B7 +А
    ADDK.ST 1                 ; 07B8 +К↑

; Contract · Scan for the first digit that requires complement carry handling.
find_complement_start:
    SUB [A0]                  ; 07B9 −(А)
    BNW1 .include_carry       ; 07BA УП0
    BW2 skip_zero_digit_pair  ; 07BC УП2
    ADDI $06                  ; 07BE +С

.include_carry:
    ADDK 1                    ; 07C0 +К

.complement_pairs:
    ADDI $99                  ; 07C1 +С
    SUB [A0]                  ; 07C3 −(А)
    ST [A0]                   ; 07C4 ↑(А)
    ADD A0                    ; 07C5 +А
    ADDK.ST 1                 ; 07C6 +К↑
    ADD A0                    ; 07C7 +А
    ANDI $07                  ; 07C8 ∧
    BNW1 .complement_pairs    ; 07CA УП0
    RET                       ; 07CC ВВ
    .byte $22, $C8, $C0, $64, $2C, $66, $2F, $67 ; 07CD unclassified
    .byte $C2                 ; 07D5 unclassified

; Contract · Preserve the incoming mode in B4 before selecting a low-nibble action.
save_digit_mode:
    ST B4                     ; 07D6 ↑В

; Contract · ACC zero. Use A3.low as the offset from $07DA.
;   Modes twelve and fourteen in the fraction examples cross the
;   ordinary entries. $07E6 and $07E8 supply $02 and $30, entering
;   $0702 and $0730. Dispatch clears ACC and keeps bank zero.
dispatch_arithmetic_mode:
    ADD.L A3                  ; 07D7 +МА
    DISPATCH $07              ; 07D8 ПК
    .byte lo(dispatch_decimal_continuation) ; 07DA dispatch offset
    .byte lo(resume_increment_check) ; 07DB dispatch offset
    .byte lo(resume_zero_sign_check) ; 07DC dispatch offset
    .byte $38                 ; 07DD unclassified
    .byte lo(return_decimal_result) ; 07DE dispatch offset
    .byte lo(return_decimal_result) ; 07DF possible offset for $07D8
    .byte lo(return_scientific_result) ; 07E0 dispatch offset
    .byte lo(return_scientific_result) ; 07E1 dispatch offset

; Dispatch $07D8 index $00
dispatch_decimal_continuation:
    DISPATCH $00              ; 07E2 ПК
    .byte lo(next_scientific_operation) ; 07E4 dispatch offset

; Contract · Resume the page two sign check for a zero B4.
resume_zero_sign_check:
    DISPATCH $02              ; 07E5 ПК · page byte doubles as offset $02 at $07E6
    .byte lo(clear_sign_if_b4_zero) ; 07E7 dispatch offset

; Contract · Resume the page zero check before incrementing the group.
resume_increment_check:
    DISPATCH $00              ; 07E8 ПК · also offset $30 from $07D8
    .byte lo(test_b4_before_increment) ; 07EA dispatch offset

; Contract · Modes six and seven at $07D8 arrive with ACC zero.
;   Store $C0 in B0, clear A3.low and PAGE. ORI leaves both flags
;   clear. Return with ACC zero. SH and TH resume through $0860.
;   At the corresponding П7 $3AB1 a CALL restarts the statement scan.
return_scientific_result:
    ORI $C0                   ; 07EB ∨
    ST B0                     ; 07ED ↑В
    ST.L A3                   ; 07EE ↑МА
    PAGE                      ; 07EF УСМ
    RET                       ; 07F0 ВВ

; Dispatch $07D8 index $04
return_decimal_result:
    RET                       ; 07F1 ВВ

; Entry · Add A4 to the low-digit contribution from $0772. Read ROM[$04:ACC] into B5 and join the shared A4.high clear.
read_limit_selector:
    ADD A4                    ; 07F2 +А · power-small
    CALL lookup_arithmetic_byte ; 07F3 ПВ · power-small
    ST B5                     ; 07F5 ↑В · power-small
    DISPATCH $02              ; 07F6 ПК · power-small
    .byte lo(clear_selector_high) ; 07F8 dispatch offset from $07F6

route_arithmetic_result:
    DISPATCH $02              ; 07F9 ПК
    .byte lo(select_scientific_continuation) ; 07FB dispatch offset from $07F9
    .byte $3B, $38, $26, $3B  ; 07FC unclassified

; Focus · Exponent handling · Follow the masked exponent through normalization.
.org $0800

; Contract · Integer power from $3AA6. Select page zero with empty ACC.
;   B2 and the first group hold the base. B3 and the second hold the
;   exponent. A nonzero scale or a leading pair at least $90 selects
;   sequence fourteen at $0842. Otherwise set mode four at $080A,
;   count products and take the reciprocal for a negative exponent.
;   Return the result in group zero with header B2. See trainer-power.md.
raise_to_integer_power:
    PAGE                      ; 0800 УСМ
    CALL read_arithmetic_limit ; 0801 ПВ
    ADD B3                    ; 0803 +В
    ANDI magnitude_mask       ; 0804 ∧
    SUBK 1                    ; 0806 −К
; From $0806, $42 selects $0842 on no borrow. From $0949, the same
; byte subtracts B2 from zero ($80 in entier-tail) before adding four.
    BW2 .general_power    ; 0807 УП2
; Contract · From $0949 with bank and ACC zero, subtract B2.
;   Store low(4 − B2) in A3. The next group controls BE. A zero count
;   wraps to 255 products. A one skips every product in operand-pair.
;   At $0835 return to $094B with the fill offset still in A0.
.overlap $0808
    SUB B2                    ; 0808 −В
    ADDK 4                    ; 0809 +К
    ST.L A3                   ; 080A ↑МА
    CALL select_long_digit_group ; 080B ПВ
    ADD [A0]                  ; 080D +(А)
; ALGOL 0**(-8) loads $80 here, 0**(-9) loads $90 and carries to $0842.
    ADDI $70                  ; 080E +С
    BW2 .general_power    ; 0810 УП2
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
    CALL copy_digit_group     ; 0820 ПВ

; Count down before testing. The second subtraction sets W2 without
; changing BE. A starting count of zero wraps to $FF and takes 255
; multiplication passes in ENTIER(-1.01). Return via $0835 to $094B.
.scope
.reg product_count, BE
.reg saved_exponent, A4
.count_products:
    ADD product_count         ; 0822 +В
    SUBK.ST 1                 ; 0823 −К↑
    ADD product_count         ; 0824 +В
    SUBK 1                    ; 0825 −К
    BW2 .multiply_digits      ; 0826 УП2
    ADD B5                    ; 0828 +В
    ANDI sign_bit             ; 0829 ∧
    BW1 .normalize_product    ; 082B УП1
    CALL initialize_long_digits ; 082D ПВ
    CALL combine_sign_and_exponent ; 082F ПВ

.normalize_product:
    ADD B1                    ; 0831 +В
    ADDK.ST 1                 ; 0832 +К↑
    CALL inspect_leading_digit ; 0833 ПВ
    RET                       ; 0835 ВВ

.multiply_digits:
    CALL multiply_decimal_operands ; 0836 ПВ
    CALL select_long_digit_group ; 0838 ПВ
    ADD A0                    ; 083A +А
    ST A1                     ; 083B ↑А
    CALL retreat_digit_source ; 083C ПВ
    ADD saved_exponent        ; 083E +А
    ST B3                     ; 083F ↑В
    JMP .count_products       ; 0840 БП

.endscope

; Entry · Both integer tests clear ACC. Select the general power sequence
;   and return its result to $3AA8. The real-exponent caller selects
;   fourteen separately through $3AAA.
.general_power:
    ADDI $0E                  ; 0842 +С
    CALL start_scientific_function    ; 0844 ПВ
    RET                       ; 0846 ВВ

; observed · Route the decimal selector to the digit directory or an arithmetic operation
; Contract · ACC selects the arithmetic operation. Save it in A0 and select page
;   zero. Values up to fourteen index the packed directory. For larger values put
;   four in A3.low for a direct return. Use the high digit in A3.high and at
;   $0854. Thus $40, $50 and $60 select the comparisons at $033E, $033C and $0370.
;   These routes return the result in B4. The selector $0F
;   reaches division. $10 uses ordinary addition, including
;   subtraction after $3D9F. $20 flips B3 before the sum and
;   $30 multiplies. These operations replace group zero and B2,
;   using both groups and the pointer registers as scratch.
;   A3.high survives into the error row at $004E. See $328F.
select_decimal_operation:
    ST A0                     ; 0847 ↑А
    CALL select_arithmetic_page ; 0848 ПВ
    ADDI $0E                  ; 084A +С
    SUB A0                    ; 084C −А
    BW2 .lookup_low_digit     ; 084D УП2
    ADDK 4                    ; 084F +К
    ST.L A3                   ; 0850 ↑МА
    ADD.H A0                  ; 0851 +СА
    ST.H A3                   ; 0852 ↑СА
    ADD.H A0                  ; 0853 +СА
    DISPATCH $03              ; 0854 ПК
    .byte lo(divide_decimal_operands) ; 0856 dispatch offset
    .byte lo(combine_signs)   ; 0857 dispatch offset
    .byte lo(negate_second_before_sum) ; 0858 dispatch offset
    .byte lo(multiply_decimal_operands) ; 0859 dispatch offset
    .byte lo(compare_first_greater) ; 085A dispatch offset
    .byte lo(compare_second_greater) ; 085B dispatch offset
    .byte lo(compare_packed_equality) ; 085C dispatch offset from $0854

.lookup_low_digit:
    ADD.L A0                  ; 085D +МА
    CALL start_scientific_function    ; 085E ПВ
    RET                       ; 0860 ВВ

; Observed from $09C2. See a-double-sign-0.
check_exponent_and_sign:
    CALL check_zero_exponent  ; 0861 ПВ
    BW1 return_from_sign_check ; 0863 УП1
    ADD B2                    ; 0865 +В
    ANDI $80                  ; 0866 ∧
    BW1 initialize_signed_unit ; 0868 УП1

add_80_into_b2:
    ADDI $80                  ; 086A +С

; Contract · Preserve the signed exponent in B2 before selecting the first digit group.
initialize_signed_unit:
    ST B2                     ; 086C ↑В
    PAGE                      ; 086D УСМ
    CALL select_first_digit_group ; 086E ПВ
    CALL seed_leading_one     ; 0870 ПВ

return_from_sign_check:
    RET                       ; 0872 ВВ

; Contract · Remove the sign bit while keeping all seven exponent bits.
clear_exponent_sign:
    ADD B2                    ; 0873 +В
    ANDI magnitude_mask       ; 0874 ∧
    ST B2                     ; 0876 ↑В
    RET                       ; 0877 ВВ

; INTEGER I and I:=3/2 enter here from $3FA3 with zero ACC and bank zero.
; Fall through both increments. Direct calls at $0879 skip the first.
; Contract · From $3FA3 select mode two in A3.low and page zero. Test the exponent in B2 before storing the assignment. The normal return resumes at $3FA5.
convert_algol_integer:
    ADDK 1                    ; 0878 +К

; Contract · $3FA7 and $3AEC enter with zero to truncate in mode one. ALGOL falls through with one in ACC for mode two. Preserve A3.high, set A3.low and select page zero.
truncate_fortran_integer:
    ADDK 1                    ; 0879 +К

; Entry · ENTIER reaches $087A through slot $09C6 with ACC zero. All three modes write A3.low and clear PAGE before reading the digits.
store_conversion_mode:
    ST.L A3                   ; 087A ↑МА
    PAGE                      ; 087B УСМ
    JMP split_exponent_sign   ; 087C БП
    .byte $2F, $B9, $B8, $C2  ; 087E unclassified

route_group_fill:
    DISPATCH $07              ; 0882 ПК
    .byte lo(fill_digit_group) ; 0884 dispatch offset

; Contract · Fetch the indexed byte into B3 for the group-fill path.
fetch_group_fill_byte:
    ADD [A0]                  ; 0885 +(А)
    ST B3                     ; 0886 ↑В
    JMP route_group_fill      ; 0887 БП

; Contract · Set B4 to one from zero ACC before the page seven continuation.
select_first_fill_mode:
    ADDK 1                    ; 0889 +К
    ST B4                     ; 088A ↑В
    DISPATCH $07              ; 088B ПК
    .byte lo(dispatch_arithmetic_mode) ; 088D dispatch offset

; Contract · Finish the digit group copy before selecting the next arithmetic action.
copy_digits_and_dispatch:
    CALL prepare_digit_group_copy ; 088E ПВ
    DISPATCH $00              ; 0890 ПК
    .byte lo(next_scientific_operation) ; 0892 dispatch offset

; Observed from $05E1. See a-arccos-0.
bias_digit_pointer:
    ADDI $0E                  ; 0893 +С
    ADDI $35                  ; 0895 +С
    ST A1                     ; 0897 ↑А
    DISPATCH $02              ; 0898 ПК
    .byte lo(select_long_column) ; 089A dispatch offset from $0898

.scope
.reg destination, A0
.reg column_index, A1
.reg row_stride, A2
.reg stop_bias, B4
retreat_math_destination:
    ADD destination           ; 089B +А
    SUBK.ST 1                 ; 089C −К↑
    ADD row_stride            ; 089D +А
    ADD column_index          ; 089E +А
    ST column_index           ; 089F ↑А
    DISPATCH $05              ; 08A0 ПК
    .byte lo(copy_math_table_byte) ; 08A2 dispatch offset
.endscope

; Dispatch $0600 index $00
clear_and_test_divisor:
    CALL select_long_digit_group ; 08A3 ПВ
    SUB [A0]                  ; 08A5 −(А)
    BW2 route_arithmetic_error ; 08A6 УП2
    DISPATCH $06              ; 08A8 ПК
    .byte lo(subtract_then_prepare_short) ; 08AA dispatch offset

; Contract · Strip the sign from B2 and apply the B4 exponent adjustment.
adjust_unsigned_exponent:
    ADD B2                    ; 08AB +В
    ANDI magnitude_mask       ; 08AC ∧
    ADD B4                    ; 08AE +В
    ST B2                     ; 08AF ↑В
    DISPATCH $07              ; 08B0 ПК
    .byte lo(save_digit_mode) ; 08B2 dispatch offset

route_arithmetic_error:
    DISPATCH $02              ; 08B3 ПК
    .byte lo(route_arithmetic_diagnostic) ; 08B5 dispatch offset from $08B3
    .byte $38, $38, $38       ; 08B6 unclassified

split_exponent_sign:
    ADD B2                    ; 08B9 +В
    ANDI $40                  ; 08BA ∧
    BW1 check_conversion_range ; 08BC УП1
    SUB.L A3                  ; 08BE −МА
    BW2 check_power_exponent_sign ; 08BF УП2
    ADD B2                    ; 08C1 +В
    ADDK 1                    ; 08C2 +К
    ANDI magnitude_mask       ; 08C3 ∧
    BW1 route_subunit_mode    ; 08C5 УП1

; observed · Select a page before filling the short group
; Contract · Select the page in ACC, clear the first group of digits and leave B2 at $40.
select_page_and_clear_digits:
    PAGE                      ; 08C7 УСМ

; observed · Fill the digit group and load $40 into B2
clear_digits_and_set_exponent:
    CALL select_first_digit_group ; 08C8 ПВ
    CALL fill_digit_group     ; 08CA ПВ
    ORI $40                   ; 08CC ∨
    ST B2                     ; 08CE ↑В
    RET                       ; 08CF ВВ

; Here (B2 + 1) & $7F was zero and mode was nonzero. An unchanged
; mode cannot borrow on subtracting one. The half case clears the group.
route_subunit_mode:
    ADD.L A3                  ; 08D0 +МА · integer-half
    SUBK 1                    ; 08D1 −К · integer-half
    BW2 select_page_and_clear_digits ; 08D2 УП2 · integer-half

; observed · Adjust the digit index and select a page nine handler
dispatch_adjusted_digit:
    CALL adjust_digit_index   ; 08D4 ПВ
    DISPATCH $09              ; 08D6 ПК
    .byte lo(route_conversion_mode) ; 08D8 dispatch offset

check_power_exponent_sign:
    ADD B2                    ; 08D9 +В
    ADDI $80                  ; 08DA +С
    BW2 add_80_into_b2        ; 08DC УП2
    JMP select_page_and_clear_digits ; 08DE БП

; With ACC zero, the low digit of limit − 1 must cover B2.low.
; Limit six admits low digits 0…5. On borrow, mode zero selects $58
; (octal 0130, ENTIER), modes one and two $44 (0104, INTEGER).
; Entry · ACC zero. W1 at $08E4 compares the low digits of precision minus one and B2. With precision six, exponents 6 and 16 take opposite routes.
check_conversion_range:
    ADD [precision_digits]    ; 08E0 +Я
    SUBK 1                    ; 08E2 −К
    SUB B2                    ; 08E3 −В
    BW1 dispatch_adjusted_digit ; 08E4 УП1

; The tests at $08E4 and $0926 share this diagnostic. The latter
; dispatch supplies ACC zero even though SUBK left $5F in count-limit.
; Entry · Subtract A3.low from zero. ENTIER selects 0130. The other modes select 0104. Cross into П9 at $214D and return via $08EE.
report_conversion_range:
    SUB.L A3                  ; 08E6 −МА · integer-limit
    BW2 .report_entier_limit  ; 08E7 УП2 · integer-limit
    ADDI integer_range_error  ; 08E9 +С · integer-limit

.send_range_error:
    BANK                      ; 08EB УСП · integer-limit
    CALL report_diagnostic_across_banks ; 08EC ПВ · integer-limit
    RET                       ; 08EE ВВ · integer-limit

.report_entier_limit:
    ADDI entier_range_error   ; 08EF +С · floor-limit
    JMP .send_range_error     ; 08F1 БП · floor-limit

; Contract · With ACC zero, place eight times (B2 + 1) modulo 256 in A2, then return the fractional pair offset in A0. The sign bit drops out.
adjust_digit_index:
    ADD B2                    ; 08F3 +В
    ADDK 1                    ; 08F4 +К

; Every two decimal digits occupy one byte. For d retained digits,
; byte(8d) has floor(d/2) modulo 16 in its high half and parity in
; bit three. The first pair is at 7. $00D1 selects it without writing it.
; Contract · ACC = d. Return A2 = byte(8d), A0 = byte(7 − A2.high), ACC zero and the flags of that subtraction. Leave the digit group intact.
locate_fraction_pair:
    CALL scale_group_number   ; 08F5 ПВ
    CALL select_first_digit_group ; 08F7 ПВ
    ADD A0                    ; 08F9 +А
    SUB.H A2                  ; 08FA −СА
    ST A0                     ; 08FB ↑А
    RET                       ; 08FC ВВ
    .byte $38, $26, $3B       ; 08FD unclassified

; Focus · Digit count · Track the remaining digits through the arithmetic loop.
.org $0900

; Contract · A3.low at least two enters the operand at $0950. Modes zero and one continue through the sign test at $0904.
route_conversion_mode:
    ADD.L A3                  ; 0900 +МА
    SUBK 2                    ; 0901 −К
    BW2 bias_integer_count    ; 0902 УП2
    ADD B2                    ; 0904 +В
    ADDI $80                  ; 0905 +С
    BW2 .check_rounding_mode  ; 0907 УП2

.check_digit_fill:
; Mode one discards the fraction for either sign. An odd digit
; count (A2.low = 8) carries at $090A. Clear just the low half first
; for −1.5. For 12.5 clear entire pairs starting at $06.
    ADD.L A2                  ; 0909 +МА
    ADDI $08                  ; 090A +С
    BNW1 .fill_remaining_digits ; 090C УП0
    CALL store_low_digit_and_step ; 090E ПВ
    RET                       ; 0910 ВВ

.fill_remaining_digits:
    CALL fill_digit_group     ; 0911 ПВ
    RET                       ; 0913 ВВ

.check_rounding_mode:
; The sign test sent negative values here. Mode one rejoins
; truncation. Only mode zero continues into the ENTIER scan.
    ADD.L A3                  ; 0914 +МА
    SUBK 1                    ; 0915 −К
    BW2 .check_digit_fill     ; 0916 УП2
    ADD.L A2                  ; 0918 +МА
    ADDI $08                  ; 0919 +С
    BW1 read_first_fraction_digit ; 091B УП1
    CALL find_fraction_tail   ; 091D ПВ
    SUB B9                    ; 091F −В
    CALL round_pair_up   ; 0920 ПВ

; Entry · Subtract the exponent and one from ACC plus precision. A low-digit borrow on that last subtraction dispatches to $08E6, otherwise return. See count-limit.
remaining_digit_count:
    ADD [precision_digits]    ; 0922 +Я
    SUB B2                    ; 0924 −В
    SUBK 1                    ; 0925 −К
    BW1 .done                 ; 0926 УП1
; The shared ORI contributes seven to the low digit. With D-RUN
; precision twelve, 7 + 12 − 3 ends in zero. Subtracting one
; borrows at $0925 even though the earlier range test passed.
    DISPATCH $08              ; 0928 ПК
    .byte lo(report_conversion_range) ; 092A dispatch offset · count-limit

.done:
    RET                       ; 092B ВВ

read_first_fraction_digit:
    ADD.L [A0]                ; 092C +М(А)
    JMP check_fractional_tail ; 092D БП
    .byte $38                 ; 092F unclassified

; Contract · ACC zero. Toggle bit 4 of A4. W1 from XOR tests whether
;   the new high digit is zero. Only 1 → 0 advances B5 and returns
;   A2.low. Otherwise return A2.high. In tail-zero both 8 → 9 and
;   9 → 8 repeat the high digit with B5 = $FF. Compare П7 $39F0.
select_math_nibble:
    ADD.H A4                  ; 0930 +СА
    XORI $01                  ; 0931 ДС
    ST.H A4                   ; 0933 ↑СА
    BNW1 .return_high_digit   ; 0934 УП0
    ADD B5                    ; 0936 +В
    ADDK.ST 1                 ; 0937 +К↑
    ADD.L A2                  ; 0938 +МА
    RET                       ; 0939 ВВ

.return_high_digit:
    ADD.H A2                  ; 093A +СА
    RET                       ; 093B ВВ
    .byte $26, $3B, $38, $38  ; 093C unclassified

; ENTIER of a negative real. In −1.5 the low digit is five, so adjust
; immediately. In −1.0 the scan crosses the group boundary with W1 set.
; In −1.01 the preceding pair is $10, so the scan clears W1 at $1FBA.
check_fractional_tail:
    XORI $00                  ; 0940 ДС
    BNW1 .clear_low_and_round ; 0942 УП0
    CALL retreat_scan_pointer ; 0944 ПВ
    BNW1 .adjust_nonzero_tail ; 0946 УП0
    RET                       ; 0948 ВВ

.adjust_nonzero_tail:
; The first fractional digit was zero but the backward scan found a
; later nonzero digit. Enter the operand of $0807 with bank zero.
    CALL enter_product_from_tail     ; 0949 ПВ

.clear_low_and_round:
    ST A3                     ; 094B ↑А
    ST.L [A0]                 ; 094C ↑М(А)
    CALL round_leading_digit  ; 094D ПВ
; From $094F the low byte $22 selects $0922. From $0902 the same byte
; is ORI. With ACC zero, limit six and B2 zero, $57 + 6 − 0 − 1
; gives $5C. W1 selects the return at $092B without rounding 3/2.
    JMP remaining_digit_count ; 094F БП
; Entry · From $0902 use the operand of the preceding jump as ORI $57. With zero ACC, pass $57 to $0922 with W1 and W2 clear. See integer-real for the resulting count test.
.overlap $0950
    ORI $57                   ; 0950 ∨ · integer-real
    JMP remaining_digit_count ; 0952 БП · integer-real
    .byte $69                 ; 0954 unclassified

; Contract · Align the group before examining the low rounding digit.
check_rounding_digit:
    CALL locate_fraction_pair ; 0955 ПВ
    ADD.L A2                  ; 0957 +МА
    ADDI $08                  ; 0958 +С
    BW1 .check_low_digit      ; 095A УП1
    CALL test_leading_nibble  ; 095C ПВ
    ADDI $07                  ; 095E +С
    ST A0                     ; 0960 ↑А
    SUB [A0]                  ; 0961 −(А)
    BW2 route_group_clear     ; 0962 УП2
    RET                       ; 0964 ВВ

.check_low_digit:
    ADD.L [A0]                ; 0965 +М(А)
    ADDI $0B                  ; 0966 +С
    BW1 round_leading_digit   ; 0968 УП1

; Contract · Update only the low digit at A0 before stepping the digit group.
store_low_digit_and_step:
    ST.L [A0]                 ; 096A ↑М(А)

advance_digit_fill:
    CALL step_digit_group     ; 096B ПВ
    RET                       ; 096D ВВ

; Contract · Round the high digit at [A0] upward by one. Adding seven
;   sets W1 for nine and for nondecimal digits A…F. Carry at $0979 or
;   write the incremented digit over a low zero and clear below it.
;   A0 = $FF in operand-one. The type $10 becomes Boolean $20.
round_leading_digit:
    ADD.H [A0]                ; 096E +С(А)
    ADDI $07                  ; 096F +С
    BW1 .scan_remaining_digits  ; 0971 УП1
    ADD.H [A0]                ; 0973 +С(А)
    ADDK 1                    ; 0974 +К
    ST.H [A0]                 ; 0975 ↑С(А)
    ST.L [A0]                 ; 0976 ↑М(А)
    JMP advance_digit_fill    ; 0977 БП

.scan_remaining_digits:
    CALL round_pair_up   ; 0979 ПВ
    RET                       ; 097B ВВ

route_group_clear:
; format-exp · A zero at the computed offset dispatches to the
; page and digit reset. Return from $08CF to $13F6.
    DISPATCH $08              ; 097C ПК
    .byte lo(select_page_and_clear_digits) ; 097E dispatch offset · format-exp

; Contract · Preserve the input in B0 and reset the page before checking for decimal zero.
save_b0_and_reset_page:
    ST B0                     ; 097F ↑В
    PAGE                      ; 0980 УСМ
    CALL check_zero_exponent  ; 0981 ПВ
    BNW1 .begin_adjust_digit_index ; 0983 УП0
    CALL initialize_signed_unit ; 0985 ПВ
    RET                       ; 0987 ВВ

.begin_adjust_digit_index:
    CALL adjust_digit_index   ; 0988 ПВ
    ADD.L A2                  ; 098A +МА
    ADDI $08                  ; 098B +С
    BW1 .round_digit          ; 098D УП1
    CALL round_pair_up   ; 098F ПВ
    RET                       ; 0991 ВВ

.round_digit:
    CALL round_leading_digit  ; 0992 ПВ
    RET                       ; 0994 ВВ

; Contract · Called from $2E6D with ACC and page zero. Return W1
;   set only for B2 = $40 and pair $07 zero. A different B2 skips
;   the read and returns ACC zero. For $40 return the leading pair
;   itself in ACC, e.g. $10 after error 0114. XORI clears W2.
;   No stores. $3293 uses W1 across both returns.
check_zero_exponent:
    ADD B2                    ; 0995 +В
    XORI $40                  ; 0996 ДС
    BNW1 .done                ; 0998 УП0
    ADD [leading_digits]      ; 099A +Я
    XORI $00                  ; 099C ДС

.done:
    RET                       ; 099E ВВ

; Contract · Scale the arithmetic limit to select a digit group.
read_arithmetic_limit:
    ADD [arithmetic_limit]    ; 099F +Я
    CALL scale_group_number   ; 09A1 ПВ
    ADDI $07                  ; 09A3 +С
    SUB.H A2                  ; 09A5 −СА
    ST B1                     ; 09A6 ↑В
    RET                       ; 09A7 ВВ

; Entry · After group clear, direct arithmetic (A3.low = 4) reports 0127. The internal product in EXP(1.0E−63) has mode zero and resumes via $07D6.
finish_underflow:
.scope
.reg arithmetic_mode, A3
    ADD.L arithmetic_mode     ; 09A8 +МА · tiny-product
    XORI $04                  ; 09A9 ДС · tiny-product
    BW1 report_underflow      ; 09AB УП1 · tiny-product
.endscope
    DISPATCH $07              ; 09AD ПК · tiny-exp
    .byte lo(save_digit_mode) ; 09AF dispatch offset from $09AD

report_underflow:
    ADDI underflow_error      ; 09B0 +С · tiny-product
    BANK                      ; 09B2 УСП · tiny-product
    CALL report_diagnostic_across_banks ; 09B3 ПВ · tiny-product
    RET                       ; 09B5 ВВ · tiny-product

; Contract · Space and exclamation mark have separate control paths from ordinary digits.
check_space_or_exclamation:
    ADD BF                    ; 09B6 +В
    XORI $20                  ; 09B7 ДС
    BW1 .done                 ; 09B9 УП1
    ADD BF                    ; 09BB +В
    XORI $21                  ; 09BC ДС

.done:
    RET                       ; 09BE ВВ

; Contract · Subtract twelve modulo 256 from A6 for the page eight dispatch.
dispatch_by_biased_a6:
    ADD A6                    ; 09BF +А
    ADDI $F4                  ; 09C0 +С
    DISPATCH $08              ; 09C2 ПК
    .byte lo(clear_exponent_sign) ; 09C4 dispatch offset
    .byte lo(check_exponent_and_sign) ; 09C5 dispatch offset from $09C2
    .byte lo(store_conversion_mode) ; 09C6 dispatch offset from $09C2

; observed · Select the page and set up the longer digit group
initialize_long_digits:
    PAGE                      ; 09C7 УСМ
    CALL select_long_digit_group ; 09C8 ПВ
    CALL seed_leading_one     ; 09CA ПВ
    ST B3                     ; 09CC ↑В
    RET                       ; 09CD ВВ

; Contract · After $0678 stores the header, compare A3.low with
;   four. Equality returns with ACC zero and W1 set through $09D6,
;   as in the first test of bound-one-f. Other modes dispatch to
;   $07D6 for the internal continuation. No stores in this check.
check_mode_four:
    ADD.L A3                  ; 09CE +МА
    XORI $04                  ; 09CF ДС
    BW1 .done                 ; 09D1 УП1
    DISPATCH $07              ; 09D3 ПК
    .byte lo(save_digit_mode) ; 09D5 dispatch offset from $09D3

.done:
    RET                       ; 09D6 ВВ

; Entry · The carry test at $0670 selects this dispatch when A1 = $40. Replace all eight packed pairs by zero, set B2 to $40 and keep the mode in A3.low.
clear_underflow_result:
    CALL select_first_digit_group ; 09D7 ПВ · tiny-product
    CALL fill_digit_group     ; 09D9 ПВ · tiny-product
    ORI $40                   ; 09DB ∨ · tiny-product
    ST B2                     ; 09DD ↑В · tiny-product
    JMP finish_underflow      ; 09DE БП · tiny-product

; Contract · Save the active exponent in A2 and restore page zero.
save_active_exponent:
    ADD B2                    ; 09E0 +В
    ST A2                     ; 09E1 ↑А
    PAGE                      ; 09E2 УСМ
    RET                       ; 09E3 ВВ

; Contract · Adopt the saved exponent in B3 and restore page zero.
restore_saved_exponent:
    ADD B3                    ; 09E4 +В
    ST B2                     ; 09E5 ↑В
    PAGE                      ; 09E6 УСМ
    RET                       ; 09E7 ВВ

; Entry · Put ACC on OUT. Discard old IN in B0 and send command nine to the selected drive. Return through $155B with ACC zero and W1 set on failure. Used for both data and the checksum.
send_next_record_byte:
    XCHG                      ; 09E8 Обмен
    ST B0                     ; 09E9 ↑В
    ADDI next_write_command   ; 09EA +С
    IO                        ; 09EC Вызов
    CALL poll_transfer_status ; 09ED ПВ
    RET                       ; 09EF ВВ
    .byte $38                 ; 09F0 unclassified

; Contract · Keep the character in B0 and check for device six before emission.
route_character_to_device:
    ST B0                     ; 09F1 ↑В
    ADD [device_code]         ; 09F2 +Я
    XORI $06                  ; 09F4 ДС
    BNW1 .emit_to_console     ; 09F6 УП0
    ADD B0                    ; 09F8 +В
    CALL select_printer       ; 09F9 ПВ
    RET                       ; 09FB ВВ

.emit_to_console:
    ADD B0                    ; 09FC +В
    CALL emit_encoded_character ; 09FD ПВ
    RET                       ; 09FF ВВ
