; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Decimal work areas, conversions and the shared error ladder
; ===========================================================

; Focus · Decimal workspace · Follow A0 and A1 through the byte transfer loop.
.org $1000

retreat_source_and_copy:
    ADD A0                    ; 1000 +А
    SUBK.ST 1                 ; 1001 −К↑

; Contract · Copy one byte between digit groups before retreating the destination.
copy_digit_backwards:
    ADD [A0]                  ; 1002 +(А)
    ST [A1]                   ; 1003 ↑(А)
    ADD A1                    ; 1004 +А
    SUBK.ST 1                 ; 1005 −К↑
    ADD A0                    ; 1006 +А
    ANDI $07                  ; 1007 ∧
    BNW1 retreat_source_and_copy ; 1009 УП0
    RET                       ; 100B ВВ

; Contract · Exchange the two decimal fields before combining the signs and adjusting B2.
exchange_division_operands:
    CALL exchange_decimal_bytes ; 100C ПВ

; observed · Division probe only among 9+3, 9-3, 9*3, 9/3 and 9
divide_path:
    CALL combine_operand_signs ; 100E ПВ
    ADD B2                    ; 1010 +В
    SUB B3                    ; 1011 −В
    ST B2                     ; 1012 ↑В
    CALL select_long_digit_group ; 1013 ПВ
    SUB [A0]                  ; 1015 −(А)
    BW2 reject_zero_divisor   ; 1016 УП2
    CALL prepare_bcd_subtraction ; 1018 ПВ
    ADD B4                    ; 101A +В
    ST B4                     ; 101B ↑В
    CALL select_second_group_start ; 101C ПВ
    ADD A0                    ; 101E +А
    ST A2                     ; 101F ↑А
    ORI $10                   ; 1020 ∨
    ST A1                     ; 1022 ↑А
    CALL finish_shifted_digit_pair ; 1023 ПВ
    SUB B4                    ; 1025 −В
    BNW1 .begin_digit_clear_into_a1 ; 1026 УП0
    ADD B2                    ; 1028 +В
    SUBK.ST 1                 ; 1029 −К↑
    CALL prepare_bcd_subtraction ; 102A ПВ
    ADD B4                    ; 102C +В
    ST B4                     ; 102D ↑В
    CALL start_backward_nibble_shift ; 102E ПВ

.begin_digit_clear_into_a1:
    CALL select_first_digit_group ; 1030 ПВ
    ST A1                     ; 1032 ↑А
    ADD A0                    ; 1033 +А
    ADD A0                    ; 1034 +А
    ST A2                     ; 1035 ↑А
    JMP .extract_digit_pair   ; 1036 БП

.read_high_dividend_digit:
    ADD.H [A2]                ; 1038 +С(А)

.extract_digit_pair:
    CALL select_decimal_dividend ; 1039 ПВ
    ST.H [A0]                 ; 103B ↑С(А)
    ADD A2                    ; 103C +А
    ADDK.ST 1                 ; 103D +К↑
    ADD.L [A2]                ; 103E +М(А)
    CALL select_decimal_dividend ; 103F ПВ
    ST.L [A0]                 ; 1041 ↑М(А)
    ADD A0                    ; 1042 +А
    SUBK.ST 1                 ; 1043 −К↑
    ADD A1                    ; 1044 +А
    ADDK.ST 1                 ; 1045 +К↑
    ADD B1                    ; 1046 +В
    SUB A0                    ; 1047 −А
    BNW1 .read_high_dividend_digit ; 1048 УП0
    CALL initialize_nibble_copy ; 104A ПВ
    ADD B4                    ; 104C +В
    ST.H [A1]                 ; 104D ↑С(А)
    ADD B4                    ; 104E +В
    ANDI sign_bit             ; 104F ∧
    ST B4                     ; 1051 ↑В
    CALL finish_arithmetic    ; 1052 ПВ
    RET                       ; 1054 ВВ

; Contract · ACC and page zero. Fill $0F with $10 and $0E…08 with
;   zeros. Clear scale B3 and add two to A3. INT changes $14 to $16
;   and falls into the division below. The dividend sign survives.
;   Slice arguments also arrive here through $0BCE. A3 is not cleared
;   between the items of one ПЕЧАТЬ. The eighth real argument makes it
;   $10. See slice-arguments.md.
prepare_unit_divisor:
    CALL select_long_digit_group ; 1055 ПВ
    CALL seed_leading_one     ; 1057 ПВ
    ST B3                     ; 1059 ↑В
    ADD A3                    ; 105A +А
    ADDK.ST 2                 ; 105B +К↑

; Contract · Page and ACC zero. Use $07…00 over $0F…08 and the
;   signed scale difference B2 − B3. Count successful subtractions
;   into $17…10, high digit first. A2 starts at $17. Suppress one
;   leading zero by reusing the high digit. A0, A1, B3, B4, the divisor
;   and both flags are scratch. When A3.low is zero store the quotient
;   at BB:B7 and normalize the remainder. Otherwise copy it back
;   to $00…07 and return its header in B2. Compare trainer $0686.
split_quotient:
    CALL extract_sign_and_extend ; 105C ПВ
    ORI $17                   ; 105E ∨
    ST A0                     ; 1060 ↑А
    ADD A0                    ; 1061 +А
.scope
.reg quotient_pair, A2
.reg quotient_sign, B4
    ST quotient_pair          ; 1062 ↑А
    CALL fill_digit_group     ; 1063 ПВ
    ADD B2                    ; 1065 +В
    SUB B3                    ; 1066 −В
    ST B2                     ; 1067 ↑В
    ADD B2                    ; 1068 +В
    ADD B2                    ; 1069 +В
; Doubling the signed difference shifts its sign into W2. A smaller
; scale leaves no units digit. The zero header is $40.
    BW2 .mark_empty_group     ; 106A УП2
    CALL divide_saved_digit_group ; 106C ПВ
    ST.H [quotient_pair]      ; 106E ↑С(А)
    ADD A0                    ; 106F +А
    ST B3                     ; 1070 ↑В
    SUB B2                    ; 1071 −В
    BW2 .test_first_digit     ; 1072 УП2
; Shift the divisor one digit toward the low end once. Later digits
; multiply the remainder by ten instead. A first digit of zero leaves
; W1 clear after SUBK 1 and reuses the high half of $17.
    ORI $08                   ; 1074 ∨
    CALL initialize_nibble_copy ; 1076 ПВ
    ADD.H [quotient_pair]     ; 1078 +С(А)
    SUBK 1                    ; 1079 −К
    BW1 .store_low_quotient_digit ; 107A УП1

.store_high_quotient_digit:
    CALL divide_saved_digit_group ; 107C ПВ
    ST.H [quotient_pair]      ; 107E ↑С(А)
    CALL save_digit_offset_and_shift ; 107F ПВ
    SUB B2                    ; 1081 −В
    BW2 .calculate_digit_span ; 1082 УП2

.store_low_quotient_digit:
    CALL divide_saved_digit_group ; 1084 ПВ
    ST.L [quotient_pair]      ; 1086 ↑М(А)
    CALL save_digit_offset_and_shift ; 1087 ПВ
    ADD quotient_pair         ; 1089 +А
    SUBK.ST 1                 ; 108A −К↑
    BNW1 .begin_digit_clear   ; 108B УП0
    SUB B2                    ; 108D −В
    BW2 .reduce_digit_bias    ; 108E УП2
    JMP .store_high_quotient_digit ; 1090 БП

; The low digit at $10 filled the last pair. Drop any remainder and
; add the places still owed in B2 to the sixteen-digit scale of 15.
.begin_digit_clear:
    CALL select_first_digit_group ; 1092 ПВ · p7-391
    CALL fill_digit_group     ; 1094 ПВ · p7-391
    ADD B2                    ; 1096 +В · p7-391

.reduce_digit_bias:
    SUBK 1                    ; 1097 −К

; $2E = twice $17. Each pair below $17 accounts for two positions.
; The low-digit path has already decremented A2 and subtracts one.
.calculate_digit_span:
    ADDI $2E                  ; 1098 +С
    SUB quotient_pair         ; 109A −А
    SUB quotient_pair         ; 109B −А

.include_sign:
    ADD quotient_sign         ; 109C +В
.endscope

.save_digit_span:
.scope
.reg quotient_header, A2
.reg result_mode, A3
    ST quotient_header        ; 109D ↑А
    SUB.L result_mode         ; 109E −МА
; ST clears ACC, so zero minus A3.low sets W2 only in mode zero.
    BW2 .prepare_paged_copy   ; 109F УП2
; INT truncates toward zero. A2 will be the transfer page, so save
; its quotient header in $5A and restore it to B2 after the copy.
    ST A1                     ; 10A1 ↑А
    ADD quotient_header       ; 10A2 +А
    ST [$5A]                  ; 10A3 ↑Я
    ORI $10                   ; 10A5 ∨
    CALL start_transfer_on_page_zero ; 10A7 ПВ
    ADD [$5A]                 ; 10A9 +Я
    ST B2                     ; 10AB ↑В
    RET                       ; 10AC ВВ
.endscope

.test_first_digit:
.scope
.reg quotient_pair, A2
    ADD.H [quotient_pair]     ; 10AD +С(А)
.endscope
    SUBK 1                    ; 10AE −К
    BW1 .include_sign         ; 10AF УП1

.mark_empty_group:
    ORI $40                   ; 10B1 ∨
    JMP .save_digit_span      ; 10B3 БП

; EXP puts its quotient in a separate field. The header goes to
; BB:B7. The following bytes run from $11+B1 through $17. The
; carry at $10C7 would advance the destination page after the header.
.prepare_paged_copy:
.scope
.reg quotient_header, A2
.reg skipped_pairs, B1
.reg field_offset, B7
.reg field_page, BB
    ORI $11                   ; 10B5 ∨
    ADD skipped_pairs         ; 10B7 +В
    ST A0                     ; 10B8 ↑А
    ADD quotient_header       ; 10B9 +А
    ST [transfer_byte]        ; 10BA ↑Я
    ADD field_offset          ; 10BC +В
    ST A1                     ; 10BD ↑А
    ADD field_page            ; 10BE +В
.endscope
.scope
.reg destination_page, A2
.reg field_cursor, A1
    ST destination_page       ; 10BF ↑А
    ADD destination_page      ; 10C0 +А
    PAGE                      ; 10C1 УСМ
    ADD [transfer_byte]       ; 10C2 +Я
    ST [field_cursor]         ; 10C4 ↑(А)
    ADD field_cursor          ; 10C5 +А
    ADDK.ST 1                 ; 10C6 +К↑
    BW2 .carry_page           ; 10C7 УП2
    JMP .copy_and_check_result ; 10C9 БП

.carry_page:
    ADD destination_page      ; 10CB +А ?
    ADDK.ST 1                 ; 10CC +К↑ ?
.endscope

.copy_and_check_result:
    CALL transfer_between_pages ; 10CD ПВ
    ADD B2                    ; 10CF +В
    ADD B3                    ; 10D0 +В
    ST B2                     ; 10D1 ↑В
    PAGE                      ; 10D2 УСМ
    CALL check_first_digit    ; 10D3 ПВ
    RET                       ; 10D5 ВВ

; Contract · Restore the work position and reload the saved statement and editor state.
restore_statement_context:
    CALL restore_work_position ; 10D6 ПВ
    ADD [saved_statement_b6]  ; 10D8 +Я
    ST B6                     ; 10DA ↑В
    ADD [workspace_offset]    ; 10DB +Я
    ST B0                     ; 10DD ↑В
    ADD [editor_flags]        ; 10DE +Я
    SUBK.ST 2                 ; 10E0 −К↑
    ADD B6                    ; 10E1 +В
    ST B7                     ; 10E2 ↑В
    ADD B0                    ; 10E3 +В
    ST BB                     ; 10E4 ↑В

; Contract · Recover BC and BA from their statement save slots.
restore_ba_bc:
    ADD [saved_bc]            ; 10E5 +Я
    ST BC                     ; 10E7 ↑В
    ADD [saved_ba]            ; 10E8 +Я
    ST BA                     ; 10EA ↑В
    RET                       ; 10EB ВВ

; Contract · Check BE for mode one before interpreting the index prefix in A5.
check_index_prefix_mode:
    ADD BE                    ; 10EC +В
    XORI $01                  ; 10ED ДС
    BNW1 .consume_digit_prefix ; 10EF УП0
    ADD.H A5                  ; 10F1 +СА
    XORI $02                  ; 10F2 ДС
    BW1 .consume_digit_prefix ; 10F4 УП1
    CALL decode_index_for_scan ; 10F6 ПВ
    RET                       ; 10F8 ВВ

.consume_digit_prefix:
    ADD BE                    ; 10F9 +В
    SUBK.ST 1                 ; 10FA −К↑
    CALL initialize_digit_scan ; 10FB ПВ
    RET                       ; 10FD ВВ

reject_zero_divisor:
    CALL report_division_by_zero ; 10FE ПВ

; Focus · Operand selection · Track the saved A0 value before changing its low bits.
.org $1100

; Contract · With ACC zero, save A0 in B3 and decrement B2. Shift eight pairs toward $07 and clear the low half at $00. A0 and A1 walk backward on the current page. Compare trainer $073E.
save_digit_offset_and_shift:
    ADD A0                    ; 1100 +А
    ST B3                     ; 1101 ↑В
    ADD B2                    ; 1102 +В
    SUBK.ST 1                 ; 1103 −К↑

; observed · Point both offsets at the end of the eight-byte group. The first move is low to high.
start_backward_nibble_shift:
    ORI $07                   ; 1104 ∨
    ST A0                     ; 1106 ↑А
    ADD A0                    ; 1107 +А
    ST A1                     ; 1108 ↑А
    JMP shift_low_digit_in_place ; 1109 БП

shift_high_digit_backward:
    ADD.H [A0]                ; 110B +С(А)
    ST.L [A1]                 ; 110C ↑М(А)
    ADD A1                    ; 110D +А
    SUBK.ST 1                 ; 110E −К↑

; Contract · Shift the low digit to a high position while walking backwards.
shift_low_digit_in_place:
    ADD.L [A0]                ; 110F +М(А)
    ST.H [A1]                 ; 1110 ↑С(А)
    ADD A0                    ; 1111 +А
    SUBK.ST 1                 ; 1112 −К↑
    BW1 shift_high_digit_backward ; 1113 УП1
    ST.L [A1]                 ; 1115 ↑М(А)
    RET                       ; 1116 ВВ

; Contract · Select the dividend by toggling the group bit in the packed index.
select_decimal_dividend:
    ADDK 3                    ; 1117 +К
    ST.H A1                   ; 1118 ↑СА
    ADD A1                    ; 1119 +А

; observed · Toggle bit three before the decimal subtraction loop
prepare_bcd_subtraction:
    XORI $08                  ; 111A ДС
    ST A1                     ; 111C ↑А
    ST B3                     ; 111D ↑В
    ADDI $06                  ; 111E +С

; observed · Flags study, BCD subtraction at 1125
decimal_loop:
    ADD B3                    ; 1120 +В
    ADDK.ST 1                 ; 1121 +К↑
    BW1 .return_adjusted_quotient ; 1122 УП1
    ADD A1                    ; 1124 +А
    BCDSUB                    ; 1125 ЦВЧ
    BW2 decimal_loop          ; 1126 УП2
    ADD A1                    ; 1128 +А
    BCDADD                    ; 1129 ЦСЛ

.return_adjusted_quotient:
    ORI $F9                   ; 112A ∨
    ADD B3                    ; 112C +В
    RET                       ; 112D ВВ

; Contract · Resume decimal subtraction at the saved group offset in B3.
divide_saved_digit_group:
    ADD B3                    ; 112E +В
    ST A0                     ; 112F ↑А
    JMP prepare_bcd_subtraction ; 1130 БП

; Contract · Compare the search key in A5 before rejecting a duplicate subroutine entry.
reject_empty_subroutine_key:
    SUB A5                    ; 1132 −А
    BW2 reject_duplicate_subroutine ; 1133 УП2

; Contract · Save the byte to match in sought_byte for the forward scan.
remember_search_byte:
    ADD A5                    ; 1135 +А
    ST [sought_byte]          ; 1136 ↑Я
    ADD BC                    ; 1138 +В
    ADDI $DF                  ; 1139 +С
    ST A7                     ; 113B ↑А
    BW2 .set_search_page      ; 113C УП2
    SUBK 1                    ; 113E −К

.set_search_page:
    ADD BA                    ; 113F +В
    ST BD                     ; 1140 ↑В
    JMP .check_window_page    ; 1141 БП

.retreat_search_record:
    ADD A7                    ; 1143 +А
    ADDI $DE                  ; 1144 +С
    ST A7                     ; 1146 ↑А
    BW2 .check_window_page    ; 1147 УП2
    ADD BD                    ; 1149 +В
    SUBK.ST 1                 ; 114A −К↑

.check_window_page:
    ADD [window_page]         ; 114B +Я
    SUB BD                    ; 114D −В
    BW2 .check_window_offset  ; 114E УП2
    JMP .compare_search_key   ; 1150 БП

.check_window_offset:
    ADD [window_low]          ; 1152 +Я
    SUB A7                    ; 1154 −А
    BW2 .save_search_result   ; 1155 УП2

.compare_search_key:
    CALL previous_program_byte ; 1157 ПВ
    ADD [sought_byte]         ; 1159 +Я
    SUB A5                    ; 115B −А
    SUBK 1                    ; 115C −К
    BW2 .retreat_search_record ; 115D УП2
    ADDK 1                    ; 115F +К

.save_search_result:
    ST [target_flag]          ; 1160 ↑Я
    RET                       ; 1162 ВВ

; Contract · With ACC and page zero exchange both headers and all eight pairs
;   before $1165. The left operand starts at zero in И00 < И02. With the operands
;   exchanged the test succeeds when И02 is greater. See library-03 and trainer
;   $033C.
compare_second_greater:
    CALL exchange_decimal_bytes ; 1163 ПВ

; Contract · With ACC and page zero test whether (B2, $00…07) exceeds (B3,
;   $08…0F). Separate signs, extend the scales and reverse the magnitudes for two
;   negatives. A0…A2, B2…B4 and both groups are scratch. Return zero on success or
;   one on failure. The interpreter saves ACC at $1510. The formatter also calls
;   directly at $3494. Compare trainer $033E.
compare_first_greater:
    CALL extract_sign         ; 1165 ПВ
.scope
.reg second_sign, A0
.reg first_sign, B4
    ADD second_sign           ; 1167 +А
    ADD first_sign            ; 1168 +В
    SUBK 1                    ; 1169 −К
    BW2 .test_order_bit       ; 116A УП2
    ADD first_sign            ; 116C +В
    ANDI high_nibble_mask     ; 116D ∧
.endscope
    BW1 .compare_exponents    ; 116F УП1
    CALL exchange_decimal_bytes ; 1171 ПВ

; Equal signs add to zero modulo 256. Two negative signs
; require the exchange above so that the smaller magnitude wins.
.compare_exponents:
.scope
.reg first_scale, B2
.reg second_scale, B3
.reg scale_difference, B4
    ADD first_scale           ; 1173 +В
    SUB second_scale          ; 1174 −В
    ST scale_difference       ; 1175 ↑В
    SUB scale_difference      ; 1176 −В
.endscope
    BW2 .compare_significands ; 1177 УП2

; If signs differ B4 still holds the first sign. Otherwise
; it holds a nonzero scale difference. Doubling copies its
; sign to W2. A set bit means the first field loses.
.test_order_bit:
    ADD B4                    ; 1179 +В
    ADD B4                    ; 117A +В
    BW2 return_comparison_failure ; 117B УП2
    RET                       ; 117D ВВ

.compare_significands:
    CALL select_first_digit_group ; 117E ПВ
    ORI $0F                   ; 1180 ∨
.scope
.reg first_pair, A0
.reg second_pair, A1
    ST second_pair            ; 1182 ↑А

; Starting at zero, subtract y and one, then add x. There is
; a carry precisely for x > y. The branch clears ACC, so the
; reverse test is independent. A tie advances towards pair zero.
.compare_pair:
    PAGE                      ; 1183 УСМ
    SUB [second_pair]         ; 1184 −(А)
    SUBK 1                    ; 1185 −К
    ADD [first_pair]          ; 1186 +(А)
    BW2 return_comparison_success ; 1187 УП2
    SUB [first_pair]          ; 1189 −(А)
    SUBK 1                    ; 118A −К
    ADD [second_pair]         ; 118B +(А)
    BW2 return_comparison_failure ; 118C УП2
    ADD second_pair           ; 118E +А
    SUBK.ST 1                 ; 118F −К↑
    ADD first_pair            ; 1190 +А
    SUBK.ST 1                 ; 1191 −К↑
    BW1 .compare_pair         ; 1192 УП1
.endscope

; Entry · Set ACC to one after a failed strict comparison or a mismatch in
;   equality. The incoming branch has cleared ACC.
return_comparison_failure:
    ADDK 1                    ; 1194 +К
    RET                       ; 1195 ВВ

; Contract · With ACC and page zero copy B2 to pair zero and B3 to pair eight.
;   Compare these headers before the other seven pairs. Increment A0 and A1 in
;   step. Return one on a difference or zero on low carry in A1. Compare trainer
;   $0370.
compare_packed_equality:
.scope
.reg first_pair, A0
.reg second_pair, A1
.reg first_header, B2
.reg second_header, B3
    ST first_pair             ; 1196 ↑А
    ORI $08                   ; 1197 ∨
    ST second_pair            ; 1199 ↑А
    ADD first_header          ; 119A +В
    ST [first_pair]           ; 119B ↑(А)
    ADD second_header         ; 119C +В
    ST [second_pair]          ; 119D ↑(А)

.compare_digit_pairs:
    ADD [first_pair]          ; 119E +(А)
    SUB [second_pair]         ; 119F −(А)
    SUBK 1                    ; 11A0 −К
    BW2 return_comparison_failure ; 11A1 УП2
    ADD first_pair            ; 11A3 +А
    ADDK.ST 1                 ; 11A4 +К↑
    ADD second_pair           ; 11A5 +А
    ADDK.ST 1                 ; 11A6 +К↑
    BNW1 .compare_digit_pairs ; 11A7 УП0
.endscope

; Entry · The last branch cleared ACC. Return zero for equal fields or a
;   successful strict comparison of digit pairs.
return_comparison_success:
    RET                       ; 11A9 ВВ

; observed · Send the device number through XCHG and test the IO reply
; Contract · Exchange the device selector and sample the I/O reply in A3.L. Reject a missing device.
select_io_device:
    XCHG                      ; 11AA Обмен
    ST.L A3                   ; 11AB ↑МА
    IO                        ; 11AC Вызов
    ST.L A3                   ; 11AD ↑МА
    BNW1 reject_device_missing ; 11AE УП0
    ADD.L A3                  ; 11B0 +МА
    XORI $02                  ; 11B1 ДС
    BNW1 reject_device_failure ; 11B3 УП0
    RET                       ; 11B5 ВВ

; Contract · Check return_stack_cursor before extending the software return stack.
check_return_stack_limit:
    ADD [return_stack_cursor] ; 11B6 +Я
    ADDK 1                    ; 11B8 +К
    ST A0                     ; 11B9 ↑А
    ADD A0                    ; 11BA +А
    XORI $F0                  ; 11BB ДС
    BW1 .save_offset          ; 11BD УП1
    PAGE                      ; 11BF УСМ
    ADD [A0]                  ; 11C0 +(А)
    ST BE                     ; 11C1 ↑В
    ADD A0                    ; 11C2 +А
    ADDK.ST 1                 ; 11C3 +К↑
    ADD [A0]                  ; 11C4 +(А)
    ST B4                     ; 11C5 ↑В
    ADD A0                    ; 11C6 +А
    ADDK.ST 1                 ; 11C7 +К↑
    ADD [A0]                  ; 11C8 +(А)
    ST A5                     ; 11C9 ↑А
    SUB A5                    ; 11CA −А
    BW2 .retreat_saved_offset ; 11CB УП2
    CALL remember_search_byte ; 11CD ПВ
    SUBK 1                    ; 11CF −К
    ADD [target_flag]         ; 11D0 +Я
    BNW1 abort_missing_target ; 11D2 УП0
    ADD A7                    ; 11D4 +А
    SUBK 2                    ; 11D5 −К
    ST [saved_position_low]   ; 11D6 ↑Я
    BW2 .save_cursor_page     ; 11D8 УП2
    SUBK 1                    ; 11DA −К ?

.save_cursor_page:
    ADD BD                    ; 11DB +В
    ST [saved_position_page]  ; 11DC ↑Я

.install_cursor:
    ADD BE                    ; 11DE +В
    ST BD                     ; 11DF ↑В
    ADD B4                    ; 11E0 +В
    ST A7                     ; 11E1 ↑А
    ST [expression_cell]      ; 11E2 ↑Я
    ADD A0                    ; 11E4 +А
    ST [return_stack_cursor]  ; 11E5 ↑Я
    CALL add_three_to_input_mode ; 11E7 ПВ

.save_offset:
    CALL save_input_offset    ; 11E9 ПВ

.retreat_saved_offset:
    ADD BC                    ; 11EB +В
    SUBK 1                    ; 11EC −К
    ST [saved_position_low]   ; 11ED ↑Я
    BW2 .save_page            ; 11EF УП2
    SUBK 1                    ; 11F1 −К ?

.save_page:
    ADD BA                    ; 11F2 +В
    ST [saved_position_page]  ; 11F3 ↑Я
    JMP .install_cursor       ; 11F5 БП

reject_duplicate_subroutine:
    CALL report_duplicate_subroutine ; 11F7 ПВ · p7-768

reject_device_missing:
    CALL report_device_missing ; 11F9 ПВ · p7-311

reject_device_failure:
    CALL report_device_failure ; 11FB ПВ ?

abort_missing_target:
    CALL report_missing_target ; 11FD ПВ · p7-1091
    .byte $00                 ; 11FF unclassified

; Focus · Decimal staging · Trace B7 into the working pointer A1.
.org $1200

; Contract · Restore A1 and A2 from B7 and BB for the pending transfer.
load_b7_into_a1:
    ADD B7                    ; 1200 +В
    ST A1                     ; 1201 ↑А
    ADD BB                    ; 1202 +В
    ST A2                     ; 1203 ↑А
    ORI $09                   ; 1204 ∨
    SUB B1                    ; 1206 −В
    ADD B7                    ; 1207 +В
    ST B7                     ; 1208 ↑В
    BW2 .carry_page           ; 1209 УП2
    JMP .compare_bb_with_a6   ; 120B БП

.carry_page:
    ADD BB                    ; 120D +В ?
    ADDK.ST 1                 ; 120E +К↑ ?

.compare_bb_with_a6:
    ADD BB                    ; 120F +В
    SUB A6                    ; 1210 −А
    BW2 .check_capacity       ; 1211 УП2
    JMP .write_paged_byte     ; 1213 БП

.check_capacity:
    ADD B8                    ; 1215 +В
    SUB B7                    ; 1216 −В
    BW2 .write_paged_byte     ; 1217 УП2
    CALL report_workspace_overflow ; 1219 ПВ ?

.write_paged_byte:
    ADD A2                    ; 121B +А
    PAGE                      ; 121C УСМ
    ADD A4                    ; 121D +А
    ST [A1]                   ; 121E ↑(А)
    ADD A1                    ; 121F +А
    ADDK 1                    ; 1220 +К

; Contract · Save the destination offset and carry into the page if necessary.
save_destination_offset:
    ST A1                     ; 1221 ↑А
    BW2 .advance_page         ; 1222 УП2
    JMP .select_page_from_a2  ; 1224 БП

.advance_page:
    ADD A2                    ; 1226 +А ?
    ADDK.ST 1                 ; 1227 +К↑ ?

.select_page_from_a2:
    ADD A2                    ; 1228 +А
    PAGE                      ; 1229 УСМ
    ADD B1                    ; 122A +В
    ST A0                     ; 122B ↑А
    ADD B2                    ; 122C +В
    JMP store_and_advance_offsets ; 122D БП

; Contract · Preserve B2 in B3 before selecting the second destination.
prepare_second_destination:
    ADD B2                    ; 122F +В
    ST B3                     ; 1230 ↑В
    ORI $08                   ; 1231 ∨
    ST A1                     ; 1233 ↑А
    JMP start_transfer_on_page_zero ; 1234 БП

; Contract · Combine the incoming selector with $C8 before checking transfer mode.
set_bits_c8_in_bf:
    ORI $C8                   ; 1236 ∨
    ST BF                     ; 1238 ↑В

; Contract · A nonzero high digit of A4 can bypass the second transfer.
check_transfer_mode:
    SUB.H A4                  ; 1239 −СА
    BNW1 finish_decimal_transfer ; 123A УП0

; observed · Copy B3 into B2 and clear A1
; Contract · Copy B3 into B2, clear A1 and fall through to the transfer from offset eight.
prepare_second_group_copy:
    ADD B3                    ; 123C +В
    ST B2                     ; 123D ↑В
    ST A1                     ; 123E ↑А

; Contract · Start the second group transfer with source offset eight.
transfer_second_digit_group:
    ADDI $08                  ; 123F +С

; Contract · Use the incoming source index and switch to page zero for the first read.
start_transfer_on_page_zero:
    ST A0                     ; 1241 ↑А
    ST A2                     ; 1242 ↑А

; observed · Stage the source byte in $55 and select the destination page
transfer_between_pages:
    PAGE                      ; 1243 УСМ
    ADD [A0]                  ; 1244 +(А)
    ST [transfer_byte]        ; 1245 ↑Я
    ADD A2                    ; 1247 +А
    PAGE                      ; 1248 УСМ
    ADD [transfer_byte]       ; 1249 +Я

; observed · Write through A1 and advance both offsets
store_and_advance_offsets:
    ST [A1]                   ; 124B ↑(А)
    ADD A0                    ; 124C +А
    ADDK.ST 1                 ; 124D +К↑
    ADD A1                    ; 124E +А
    ADDK.ST 1                 ; 124F +К↑
    BW2 .carry_page           ; 1250 УП2
    JMP .check_group_end      ; 1252 БП

.carry_page:
    ADD A2                    ; 1254 +А ?
    ADDK.ST 1                 ; 1255 +К↑ ?

.check_group_end:
    ADD A0                    ; 1256 +А
    ANDI $07                  ; 1257 ∧
    BNW1 transfer_between_pages ; 1259 УП0

; observed · Return from the common transfer helper
finish_decimal_transfer:
    RET                       ; 125B ВВ

; observed · Call $1E49 then $0809
; Contract · Select the output path for the current character and decrement the output count once.
emit_character:
    CALL choose_output        ; 125C ПВ
    CALL decrement_output_count ; 125E ПВ
    RET                       ; 1260 ВВ

output_with_bias_twelve_into_b4:
    CALL output_with_bias_twelve ; 1261 ПВ
    ST B4                     ; 1263 ↑В

; Contract · Compare against B5 before decrementing the remaining count.
check_output_remainder:
    SUB B5                    ; 1264 −В
    BW2 .done                 ; 1265 УП2
    ADD B5                    ; 1267 +В
    SUBK.ST 1                 ; 1268 −К↑
    CALL output_with_bias_eight ; 1269 ПВ
    ADD [display_columns]     ; 126B +Я
    SUBK 1                    ; 126D −К
    ST A4                     ; 126E ↑А
    ADD B4                    ; 126F +В
    SUB A4                    ; 1270 −А
    BW2 output_with_bias_twelve_into_b4 ; 1271 УП2
    ADD B4                    ; 1273 +В
    ADDK.ST 1                 ; 1274 +К↑
    JMP check_output_remainder ; 1275 БП

.done:
    RET                       ; 1277 ВВ

; Contract · Subtract one from display_columns for the last column index.
last_display_column:
    ADD [display_columns]     ; 1278 +Я
    SUBK 1                    ; 127A −К
    ST A4                     ; 127B ↑А
    ADD B4                    ; 127C +В
    SUB A4                    ; 127D −А
    BW2 .done                 ; 127E УП2
    CALL output_carriage_return ; 1280 ПВ
    CALL output_line_feed     ; 1282 ПВ
    ADD A4                    ; 1284 +А
    ST B4                     ; 1285 ↑В

.done:
    RET                       ; 1286 ВВ

; Contract · Read the preceding program byte and use A5.H to select a page $12 decimal handler.
dispatch_decimal_byte:
    CALL previous_program_byte ; 1287 ПВ
    ADD.H A5                  ; 1289 +СА
    DISPATCH $12              ; 128A ПК
    .byte $87                 ; 128C unclassified
    .byte lo(compare_a5_with_16) ; 128D dispatch offset
    .byte lo(skip_byte_before_decimal) ; 128E dispatch offset
    .byte lo(compare_a5_with_32_and_test_w1) ; 128F dispatch offset
    .byte lo(skip_pair_before_decimal) ; 1290 dispatch offset
    .byte lo(dispatch_decimal_byte) ; 1291 possible offset for $128A
    .byte lo(dispatch_decimal_byte) ; 1292 dispatch offset
    .byte lo(dispatch_decimal_byte) ; 1293 dispatch offset
    .byte lo(dispatch_decimal_byte) ; 1294 dispatch offset
    .byte lo(dispatch_decimal_byte) ; 1295 dispatch offset

; Contract · Test the current byte for the $16 marker before returning.
compare_a5_with_16:
    ADD A5                    ; 1296 +А
    XORI $16                  ; 1297 ДС
    BW1 return_to_caller      ; 1299 УП1
    ADD.L A5                  ; 129B +МА
    ADDI $F4                  ; 129C +С
    DISPATCH $12              ; 129E ПК
    .byte lo(return_to_caller) ; 12A0 dispatch offset
    .byte lo(scan_decimal_separators) ; 12A1 dispatch offset
    .byte lo(dispatch_decimal_byte) ; 12A2 possible offset for $129E
    .byte lo(adjust_cursor_before_decimal) ; 12A3 dispatch offset

; Contract · Match the preceding separator before continuing the scan.
scan_decimal_separators:
    CALL match_previous_separator ; 12A4 ПВ
    BW1 dispatch_decimal_byte ; 12A6 УП1
    JMP scan_decimal_separators ; 12A8 БП

; Dispatch $128A index $02
skip_byte_before_decimal:
    CALL retreat_program_cursor ; 12AA ПВ
    JMP dispatch_decimal_byte ; 12AC БП

; Contract · Check for marker $32 before advancing the separator scan.
compare_a5_with_32_and_test_w1:
    CALL test_marker_32       ; 12AE ПВ
    BW1 adjust_cursor_before_decimal ; 12B0 УП1
    CALL subtract_4_via_ladder ; 12B2 ПВ
    JMP dispatch_decimal_byte ; 12B4 БП

; Dispatch $129E index $03
adjust_cursor_before_decimal:
    CALL retreat_by_program_byte ; 12B6 ПВ
    JMP dispatch_decimal_byte ; 12B8 БП

; Dispatch $128A index $04
skip_pair_before_decimal:
    CALL retreat_cursor_two   ; 12BA ПВ
    JMP dispatch_decimal_byte ; 12BC БП

; Contract · Return directly through the shared separator exit.
return_to_caller:
    RET                       ; 12BE ВВ
    .byte $12, $EF, $2D, $D7, $B5, $20, $1F, $2C ; 12BF unclassified
    .byte $CE, $0D, $C3, $12, $EF, $2D, $D7, $B5 ; 12C7 unclassified
    .byte $20, $2C, $2C, $D5, $0B, $C2, $0B, $C2 ; 12CF unclassified
    .byte $3B                 ; 12D7 unclassified

; Contract · Retreat the program cursor before inspecting the preceding byte.
inspect_previous_program_byte:
    CALL retreat_program_cursor ; 12D8 ПВ
    CALL retreat_by_program_byte ; 12DA ПВ
    CALL retreat_by_program_byte ; 12DC ПВ
    ST A5                     ; 12DE ↑А
    ADDK.ST 2                 ; 12DF +К↑
    CALL retreat_cursor_by_byte_count ; 12E0 ПВ
    RET                       ; 12E2 ВВ

; Contract · Set W1 for marker $32 in A5.
test_marker_32:
    ADD A5                    ; 12E3 +А
    XORI $32                  ; 12E4 ДС
    RET                       ; 12E6 ВВ

; Contract · Set W1 for marker $33 in A5.
test_marker_33:
    ADD A5                    ; 12E7 +А
    XORI $33                  ; 12E8 ДС
    RET                       ; 12EA ВВ

; Contract · Set W1 for marker $2F in A5.
test_marker_2f:
    ADD A5                    ; 12EB +А
    XORI $2F                  ; 12EC ДС
    RET                       ; 12EE ВВ

; observed · Compare the preceding byte with $1C
match_previous_separator:
    CALL previous_program_byte ; 12EF ПВ
    ADD A5                    ; 12F1 +А
    XORI $1C                  ; 12F2 ДС
    RET                       ; 12F4 ВВ

; Contract · Keep B3 in A4 across the interpreter call.
load_b3_into_a4:
    ADD B3                    ; 12F5 +В
    ST A4                     ; 12F6 ↑А
    CALL interpreter_multiply_path ; 12F7 ПВ

; Contract · Restore B3 and clear A4 before assembling the tagged value.
load_a4_into_b3:
    ADD A4                    ; 12F9 +А
    ST B3                     ; 12FA ↑В
    ST A4                     ; 12FB ↑А
    ORI $E0                   ; 12FC ∨
    CALL store_statement_flags ; 12FE ПВ

; Focus · Packed copies · Compare high-to-low transfers with whole-byte moves.
.org $1300

; observed · Copy each source byte at A0 to A1 and repack its nibbles through A2 until A0 wraps.
; Contract · Loop body. ACC and page zero. Copy the next pair to A1 before changing either digit. Its low digit completes the byte at A2. Advance both destinations, then fall through with A0 unchanged.
copy_and_shift_digit_group:
.scope
.reg source_pair, A0
.reg whole_pair, A1
.reg split_pair, A2
    ADD [source_pair]         ; 1300 +(А)
    ST [whole_pair]           ; 1301 ↑(А)
    ADD whole_pair            ; 1302 +А
    ADDK.ST 1                 ; 1303 +К↑
    ADD.L [source_pair]       ; 1304 +М(А)
    ST.H [split_pair]         ; 1305 ↑С(А)
    ADD split_pair            ; 1306 +А
    ADDK.ST 1                 ; 1307 +К↑
.endscope

; Contract · Call with A0 = $08 and destinations $08 and $10. Multiply at $1610 uses A1 = $08. Divide at $1023 uses A2 = $08. Start with the high digit only. Stop on the low carry from $0F + 1 in A0. Clear the last whole byte and the last high digit. Return ACC zero, W1 set and W2 clear. Compare trainer $000F.
finish_shifted_digit_pair:
.scope
.reg source_pair, A0
.reg whole_pair, A1
.reg split_pair, A2
; If the source ends with $23 and $45, the last two shifted bytes
; are $52 and $04. Read the low digit before replacing it.
    ADD.H [source_pair]       ; 1308 +С(А)
    ST.L [split_pair]         ; 1309 ↑М(А)
    ADD source_pair           ; 130A +А
    ADDK.ST 1                 ; 130B +К↑
; Eight pairs in ascending address order. A1 and A2 end on
; $0F and $17 in one order or the other.
    BNW1 copy_and_shift_digit_group; 130C УП0
    ST [whole_pair]           ; 130E ↑(А)
    ST.H [split_pair]         ; 130F ↑С(А)
    RET                       ; 1310 ВВ
.endscope

bias_decimal_destination:
    ORI $9C                   ; 1311 ∨
    ADD A1                    ; 1313 +А
    ST A1                     ; 1314 ↑А
    ADD [decimal_carry]       ; 1315 +Я
    ADDK 1                    ; 1317 +К

; Contract · Preserve the decimal carry before forming the next group index.
store_decimal_carry:
    ST [decimal_carry]        ; 1318 ↑Я
    ORI $9C                   ; 131A ∨
    ADD A1                    ; 131C +А
    BW2 bias_decimal_destination ; 131D УП2
    ADD A1                    ; 131F +А
    ST A2                     ; 1320 ↑А

; For x = 8q + r the first store gives 16q + r. The same loop at
; trainer $00AF subtracts 2q and corrects each decimal borrow by six.
; Bit seven cancels when the masked part is doubled. $1331 needs
; (x & $7F) ≥ 96. At 100 the high digit becomes ten, as in the
; trainer wide-156 replay. П7 callers have different input limits.
; Contract · With ACC zero, pack a binary count from 0 to 99 into the two digits of A2. Return with zero ACC and unchanged page. See the display at $1C73, transfer at $220E, translation at $2E9C and long group at $3EDA.
pack_decimal_digits:
.scope
.reg packed_count, A2
    ADD packed_count          ; 1321 +А
    ANDI $F8                  ; 1322 ∧
    ADD packed_count          ; 1324 +А
    ST packed_count           ; 1325 ↑А
    SUB.H packed_count        ; 1326 −СА
    BW1 .done                 ; 1327 УП1
    ADD.H packed_count        ; 1329 +СА
    ADD.H packed_count        ; 132A +СА
    BNW1 .subtract_twice_high_digit ; 132B УП0
    ADD.H packed_count        ; 132D +СА
    ADDK 4                    ; 132E +К
    BNW1 .subtract_six        ; 132F УП0
    ADDI $FA                  ; 1331 +С

.subtract_six:
    ADDI $FA                  ; 1333 +С

.subtract_twice_high_digit:
    SUB.H packed_count        ; 1335 −СА
    SUB.H packed_count        ; 1336 −СА
    ADDI $06                  ; 1337 +С

.reduce_by_sixes:
    ADDI $FA                  ; 1339 +С
    ADD packed_count          ; 133B +А
    ST packed_count           ; 133C ↑А
    BNW1 .reduce_by_sixes     ; 133D УП0

.done:
    RET                       ; 133F ВВ
.endscope

; observed · Set the high digit selector and enter BCDADD
begin_bcd_addition:
    ADDK 3                    ; 1340 +К
    ST.H A1                   ; 1341 ↑СА
    ADD A1                    ; 1342 +А
    XORI $08                  ; 1343 ДС
    ST A1                     ; 1345 ↑А
    JMP .count_groups         ; 1346 БП

.add_digit_group:
    ADD A1                    ; 1348 +А
    BCDADD                    ; 1349 ЦСЛ

.count_groups:
    ADD B3                    ; 134A +В
    SUBK.ST 1                 ; 134B −К↑
    BW2 .add_digit_group      ; 134C УП2
    RET                       ; 134E ВВ

; Contract · Pass the saved value in BE to the program store via A1.
prepare_program_store:
    ADD BE                    ; 134F +В
    ST A1                     ; 1350 ↑А
    CALL program_store_decimal_carry ; 1351 ПВ

; Contract · Prepare the second group copy before reinitializing the index.
prepare_copy_and_reset_index:
    CALL prepare_second_group_copy ; 1353 ПВ
    ST BF                     ; 1355 ↑В
    RET                       ; 1356 ВВ

; observed · Read the previous program byte and copy A5 to A2
fetch_previous_into_a2:
    CALL previous_program_byte ; 1357 ПВ
    CALL classify_output_character ; 1359 ПВ
    RET                       ; 135B ВВ

; Contract · Send editor control $B7 through the common byte handler.
process_editor_byte_with_b7:
    ADDI $B7                  ; 135C +С
    CALL process_editor_byte  ; 135E ПВ
    ADD.L A2                  ; 1360 +МА
    ST A2                     ; 1361 ↑А
    CALL begin_mask_a2_with_f8 ; 1362 ПВ
    ADDI $2A                  ; 1364 +С
    CALL process_editor_byte  ; 1366 ПВ
    RET                       ; 1368 ВВ

; Contract · Encode the high digit of A2 by adding the $20 digit base.
emit_high_digit_as_text:
    ADD.H A2                  ; 1369 +СА

; Contract · Add the $20 digit base to ACC before calling the editor handler.
process_table_character_with_20:
    ADDI $20                  ; 136A +С
    CALL process_table_character ; 136C ПВ
    RET                       ; 136E ВВ
    .byte $09, $14, $B5, $F4, $B4, $58, $2E, $78 ; 136F unclassified
    .byte $3B, $13, $57, $2F, $73 ; 1377 unclassified

; Contract · Subtract twice the low digit of A5 and one before adjusting the position.
locate_scan_field:
    SUB.L A5                  ; 137C −МА
    SUB.L A5                  ; 137D −МА
    SUBK 1                    ; 137E −К
    ADD [scan_top_low]        ; 137F +Я
    ST A0                     ; 1381 ↑А
    BW2 .use_scan_top_page    ; 1382 УП2
    SUBK 1                    ; 1384 −К

.use_scan_top_page:
    ADD [scan_top_page]       ; 1385 +Я
    ST A1                     ; 1387 ↑А
    ADD A1                    ; 1388 +А
    PAGE                      ; 1389 УСМ
    ADD [A0]                  ; 138A +(А)
    SUBK 1                    ; 138B −К
    BW2 report_duplicate_label ; 138C УП2
    ADD BD                    ; 138E +В
    ST [A0]                   ; 138F ↑(А)
    CALL decrement_a0         ; 1390 ПВ
    ADD A7                    ; 1392 +А
    ST [A0]                   ; 1393 ↑(А)
    RET                       ; 1394 ВВ

; Contract · Restore BD:A7 from the saved line position and continue into the page comparison with BA.
restore_line_and_compare:
    ADD [line_position_low]   ; 1395 +Я
    ST A7                     ; 1397 ↑А
    ADD [line_position_page]  ; 1398 +Я
    ST BD                     ; 139A ↑В

; Contract · Compare BA with the page in BD before the following window test.
subtract_bd_from_ba:
    ADD BA                    ; 139B +В
    SUB BD                    ; 139C −В
    SUBK 1                    ; 139D −К
    BW2 .set_scan_tag         ; 139E УП2
    ADD BC                    ; 13A0 +В
    SUB A7                    ; 13A1 −А
    SUBK 1                    ; 13A2 −К
    BW2 .set_scan_tag         ; 13A3 УП2
    ADDK 1                    ; 13A5 +К

.set_scan_tag:
    ST [scan_tag]             ; 13A6 ↑Я
    RET                       ; 13A8 ВВ

; Contract · Compare window_page with B0 before choosing the next position.
compare_window_page_to_b0:
    ADD [window_page]         ; 13A9 +Я
    SUB B0                    ; 13AB −В
    SUBK 1                    ; 13AC −К
    BW2 .load_window_limit    ; 13AD УП2
    ADD [window_low]          ; 13AF +Я ?
    SUB B6                    ; 13B1 −В ?
    BW2 .load_window_limit    ; 13B2 УП2 ?
    JMP report_workspace_overflow ; 13B4 БП ?

.load_window_limit:
    ADD [window_low]          ; 13B6 +Я
    ST B8                     ; 13B8 ↑В
    ADD [window_page]         ; 13B9 +Я
    ST A6                     ; 13BB ↑А
    RET                       ; 13BC ВВ

; Table 16. Direct entry with ACC zero selects the named condition.
; Higher entries fall through with a partial sum. $13EC adds the last five.
; Example: 9/0 crosses $13DC with ACC=4 and reports 25, not 21.
; inferred · ОШИБКА 52 · tape load overflow with ACC zero. Table 16, pp. 145–146.
report_tape_load_overflow:
    ADDK 1                    ; 13BD +К ?

; inferred · ОШИБКА 51 · invalid tape statement with ACC zero. Table 16, pp. 145–146.
report_invalid_tape_statement:
    ADDK 1                    ; 13BE +К ?
    ADDK 1                    ; 13BF +К ?
    ADDK 1                    ; 13C0 +К ?
    ADDK 1                    ; 13C1 +К ?
    ADDK 1                    ; 13C2 +К ?
    ADDK 1                    ; 13C3 +К ?
    ADDK 1                    ; 13C4 +К ?

; inferred · ОШИБКА 44 · device failure with ACC zero. Table 16, pp. 145–146.
report_device_failure:
    ADDK 1                    ; 13C5 +К · fields-short

; inferred · ОШИБКА 43 · device missing with ACC zero. Table 16, pp. 145–146.
report_device_missing:
    ADDK 1                    ; 13C6 +К · p7-311

; inferred · ОШИБКА 42 · display failure with ACC zero. Table 16, pp. 145–146.
report_display_failure:
    ADDK 1                    ; 13C7 +К · p7-311

; inferred · ОШИБКА 41 · keyboard missing with ACC zero. Table 16, pp. 145–146.
report_keyboard_missing:
    ADDK 1                    ; 13C8 +К · p7-311
    ADDK 1                    ; 13C9 +К · p7-311

; inferred · ОШИБКА 39 · tab overflow with ACC zero. Table 16, pp. 145–146.
report_tab_overflow:
    ADDK 1                    ; 13CA +К · p7-311

; inferred · ОШИБКА 38 · negative tab with ACC zero. Table 16, pp. 145–146.
report_negative_tab:
    ADDK 1                    ; 13CB +К · p7-311

; observed · ОШИБКА 37 · transfer parameter mismatch with ACC zero. Table 16, pp. 145–146.
report_transfer_parameter_mismatch:
    ADDK 1                    ; 13CC +К

; inferred · ОШИБКА 36 · label range with ACC zero. Table 16, pp. 145–146.
report_label_range:
    ADDK 1                    ; 13CD +К
    ADDK 1                    ; 13CE +К

; inferred · ОШИБКА 34 · string length mismatch with ACC zero. Table 16, pp. 145–146.
report_string_length_mismatch:
    ADDK 1                    ; 13CF +К

; observed · ОШИБКА 33 · call depth limit with ACC zero. Table 16, pp. 145–146.
report_call_depth_limit:
    ADDK 1                    ; 13D0 +К

; observed · ОШИБКА 32 · empty string constant with ACC zero. Table 16, pp. 145–146.
report_empty_string_constant:
    ADDK 1                    ; 13D1 +К

; observed · ОШИБКА 31 · index value range with ACC zero. Table 16, pp. 145–146.
report_index_value_range:
    ADDK 1                    ; 13D2 +К
    ADDK 1                    ; 13D3 +К

; inferred · ОШИБКА 29 · invalid constant with ACC zero. Table 16, pp. 145–146.
report_invalid_constant:
    ADDK 1                    ; 13D4 +К

; Function failure · (3−9)SQR enters from $3AF7 with ACC zero and reports 28.
; The other incoming call at $1AC8 is static. Do not infer the cause from a later rung.
report_function_failure:
    ADDK 1                    ; 13D5 +К

; inferred · ОШИБКА 27 · parenthesis limit with ACC zero. Table 16, pp. 145–146.
report_parenthesis_limit:
    ADDK 1                    ; 13D6 +К

; inferred · ОШИБКА 26 · exponent overflow with ACC zero. Table 16, pp. 145–146.
report_exponent_overflow:
    ADDK 1                    ; 13D7 +К

; observed · ОШИБКА 25 · division by zero with ACC zero. Table 16, pp. 145–146.
; Contract · ACC + 25 → BE. The zero-divisor path bypasses normal arithmetic result dispatch.
report_division_by_zero:
    ADDK 1                    ; 13D8 +К
    ADDK 1                    ; 13D9 +К

; inferred · ОШИБКА 23 · variable count range with ACC zero. Table 16, pp. 145–146.
report_variable_count_range:
    ADDK 1                    ; 13DA +К

; inferred · ОШИБКА 22 · byte operand range with ACC zero. Table 16, pp. 145–146.
report_byte_operand_range:
    ADDK 1                    ; 13DB +К

; observed · ОШИБКА 21 · no program with ACC zero. Table 16, pp. 145–146.
; Contract · ACC + 21 → BE via $13EC and $0710. Empty ВЫВОД П enters with 0. Division by zero passes with 4.
report_no_program:
    ADDK 1                    ; 13DC +К

; inferred · ОШИБКА 20 · workspace overflow with ACC zero. Table 16, pp. 145–146.
report_workspace_overflow:
    ADDK 1                    ; 13DD +К

; inferred · ОШИБКА 19 · numeric index range with ACC zero. Table 16, pp. 145–146.
report_numeric_index_range:
    ADDK 1                    ; 13DE +К

; inferred · ОШИБКА 18 · string index range with ACC zero. Table 16, pp. 145–146.
report_string_index_range:
    ADDK 1                    ; 13DF +К

; inferred · ОШИБКА 17 · duplicate subroutine with ACC zero. Table 16, pp. 145–146.
report_duplicate_subroutine:
    ADDK 1                    ; 13E0 +К

; inferred · ОШИБКА 16 · duplicate label with ACC zero. Table 16, pp. 145–146.
report_duplicate_label:
    ADDK 1                    ; 13E1 +К

; inferred · ОШИБКА 15 · invalid binary format with ACC zero. Table 16, pp. 145–146.
report_invalid_binary_format:
    ADDK 1                    ; 13E2 +К

; inferred · ОШИБКА 14 · direct mode forbidden with ACC zero. Table 16, pp. 145–146.
report_direct_mode_forbidden:
    ADDK 1                    ; 13E3 +К

; inferred · ОШИБКА 13 · missing target with ACC zero. Table 16, pp. 145–146.
; Contract · ACC zero selects ОШИБКА 13. Fallthrough adds the incoming bias to the diagnostic number.
report_missing_target:
    ADDK 1                    ; 13E4 +К
    ADDK 1                    ; 13E5 +К
    ADDK 1                    ; 13E6 +К
    ADDK 1                    ; 13E7 +К

; observed · ОШИБКА 9 · unterminated loop with ACC zero. Table 16, pp. 145–146.
report_unterminated_loop:
    ADDK 1                    ; 13E8 +К

; observed · ОШИБКА 8 · unmatched loop end with ACC zero. Table 16, pp. 145–146.
report_unmatched_loop_end:
    ADDK 1                    ; 13E9 +К

; observed · ОШИБКА 7 · negative index step with ACC zero. Table 16, pp. 145–146.
report_negative_index_step:
    ADDK 1                    ; 13EA +К

; inferred · ОШИБКА 6 · loop nesting limit with ACC zero. Table 16, pp. 145–146.
report_loop_nesting_limit:
    ADDK 1                    ; 13EB +К
    CALL finish_error_code    ; 13EC ПВ

; Contract · Use the upper digit of A3 to decide whether to enter the program path.
test_a3_w1:
    SUB.H A3                  ; 13EE −СА
    BNW1 .begin_enter_prompt  ; 13EF УП0
    ADD [ram_limit]           ; 13F1 +Я
    SUB BA                    ; 13F3 −В
    SUBK 1                    ; 13F4 −К
    BW2 begin_reset_cursor_for_edit ; 13F5 УП2

.begin_enter_prompt:
    CALL enter_prompt         ; 13F7 ПВ

; Contract · Reset the program cursor before returning to editing.
begin_reset_cursor_for_edit:
    CALL reset_cursor_for_edit ; 13F9 ПВ
    CALL start_next_numbered_line ; 13FB ПВ
    CALL power_on             ; 13FD ПВ ?
    .byte $00                 ; 13FF unclassified
