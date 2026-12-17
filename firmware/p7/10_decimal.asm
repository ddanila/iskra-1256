; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Decimal work areas, conversions and the shared error ladder
; ===========================================================

.org $1000

repeat_add_a0:
    ADD A0                    ; 1000 +А
    SUBK.ST 1                 ; 1001 −К↑

; catalog-library-05 · from $16B6 to RET $100B · ACC $00 → $00
load_via_a0_into_via_a1:
    ADD [A0]                  ; 1002 +(А)
    ST [A1]                   ; 1003 ↑(А)
    ADD A1                    ; 1004 +А
    SUBK.ST 1                 ; 1005 −К↑
    ADD A0                    ; 1006 +А
    ANDI $07                  ; 1007 ∧
    BNW1 repeat_add_a0        ; 1009 УП0
    RET                       ; 100B ВВ

; catalog-library-04 · from $15BA to RET $1054 · ACC $00 → $00
decimal_exchange_decimal_bytes:
    CALL exchange_decimal_bytes ; 100C ПВ

; observed · Division probe only among 9+3, 9-3, 9*3, 9/3 and 9
; Recorded calls · read before write A3, B1, B2, B3
divide_path:
    CALL prompts_math_add_b3  ; 100E ПВ
    ADD B2                    ; 1010 +В
    SUB B3                    ; 1011 −В
    ST B2                     ; 1012 ↑В
    CALL begin_long_clear     ; 1013 ПВ
    SUB [A0]                  ; 1015 −(А)
    BW2 begin_report_division_by_zero ; 1016 УП2
    CALL prepare_bcd_subtraction ; 1018 ПВ
    ADD B4                    ; 101A +В
    ST B4                     ; 101B ↑В
    CALL begin_short_clear    ; 101C ПВ
    ADD A0                    ; 101E +А
    ST A2                     ; 101F ↑А
    ORI $10                   ; 1020 ∨
    ST A1                     ; 1022 ↑А
    CALL copy_via_a0_high_to_via_a2_low ; 1023 ПВ
    SUB B4                    ; 1025 −В
    BNW1 .begin_digit_clear_into_a1 ; 1026 УП0
    ADD B2                    ; 1028 +В
    SUBK.ST 1                 ; 1029 −К↑
    CALL prepare_bcd_subtraction ; 102A ПВ
    ADD B4                    ; 102C +В
    ST B4                     ; 102D ↑В
    CALL set_bits_07_in_a0    ; 102E ПВ

.begin_digit_clear_into_a1:
    CALL begin_digit_clear    ; 1030 ПВ
    ST A1                     ; 1032 ↑А
    ADD A0                    ; 1033 +А
    ADD A0                    ; 1034 +А
    ST A2                     ; 1035 ↑А
    JMP .begin_decimal_add_3  ; 1036 БП

.add_h_via_a2:
    ADD.H [A2]                ; 1038 +С(А)

.begin_decimal_add_3:
    CALL decimal_add_3        ; 1039 ПВ
    ST.H [A0]                 ; 103B ↑С(А)
    ADD A2                    ; 103C +А
    ADDK.ST 1                 ; 103D +К↑
    ADD.L [A2]                ; 103E +М(А)
    CALL decimal_add_3        ; 103F ПВ
    ST.L [A0]                 ; 1041 ↑М(А)
    ADD A0                    ; 1042 +А
    SUBK.ST 1                 ; 1043 −К↑
    ADD A1                    ; 1044 +А
    ADDK.ST 1                 ; 1045 +К↑
    ADD B1                    ; 1046 +В
    SUB A0                    ; 1047 −А
    BNW1 .add_h_via_a2        ; 1048 УП0
    CALL initialize_nibble_copy ; 104A ПВ
    ADD B4                    ; 104C +В
    ST.H [A1]                 ; 104D ↑С(А)
    ADD B4                    ; 104E +В
    ANDI sign_bit             ; 104F ∧
    ST B4                     ; 1051 ↑В
    CALL finish_arithmetic    ; 1052 ПВ
    RET                       ; 1054 ВВ

; observed · Select A0 and fill the group before adjusting A3
; Recorded calls · read before write A3, B2 · changed on return A0, A3, B4
initialize_long_digits:
    CALL begin_long_clear     ; 1055 ПВ
    CALL set_bits_10_in_via_a0 ; 1057 ПВ
    ST B3                     ; 1059 ↑В
    ADD A3                    ; 105A +А
    ADDK.ST 2                 ; 105B +К↑

; observed · Prefix shared with trainer $0686
decimal_sequence:
    CALL mask_b2_with_80      ; 105C ПВ
    ORI $17                   ; 105E ∨
    ST A0                     ; 1060 ↑А
    ADD A0                    ; 1061 +А
    ST A2                     ; 1062 ↑А
    CALL fill_digit_group     ; 1063 ПВ
    ADD B2                    ; 1065 +В
    SUB B3                    ; 1066 −В
    ST B2                     ; 1067 ↑В
    ADD B2                    ; 1068 +В
    ADD B2                    ; 1069 +В
    BW2 .ori_40               ; 106A УП2
    CALL load_b3_into_a0      ; 106C ПВ
    ST.H [A2]                 ; 106E ↑С(А)
    ADD A0                    ; 106F +А
    ST B3                     ; 1070 ↑В
    SUB B2                    ; 1071 −В
    BW2 .add_h_via_a2         ; 1072 УП2
    ORI $08                   ; 1074 ∨
    CALL initialize_nibble_copy ; 1076 ПВ
    ADD.H [A2]                ; 1078 +С(А)
    SUBK 1                    ; 1079 −К
    BW1 .begin_load_b3_into_a0 ; 107A УП1

.retry_load_b3_into_a0:
    CALL load_b3_into_a0      ; 107C ПВ
    ST.H [A2]                 ; 107E ↑С(А)
    CALL load_a0_into_b3      ; 107F ПВ
    SUB B2                    ; 1081 −В
    BW2 .addi_2e              ; 1082 УП2

.begin_load_b3_into_a0:
    CALL load_b3_into_a0      ; 1084 ПВ
    ST.L [A2]                 ; 1086 ↑М(А)
    CALL load_a0_into_b3      ; 1087 ПВ
    ADD A2                    ; 1089 +А
    SUBK.ST 1                 ; 108A −К↑
    BNW1 .begin_digit_clear   ; 108B УП0
    SUB B2                    ; 108D −В
    BW2 .subk_1               ; 108E УП2
    JMP .retry_load_b3_into_a0 ; 1090 БП

.begin_digit_clear:
    CALL begin_digit_clear    ; 1092 ПВ ?
    CALL fill_digit_group     ; 1094 ПВ ?
    ADD B2                    ; 1096 +В ?

.subk_1:
    SUBK 1                    ; 1097 −К

.addi_2e:
    ADDI $2E                  ; 1098 +С
    SUB A2                    ; 109A −А
    SUB A2                    ; 109B −А

.add_b4:
    ADD B4                    ; 109C +В

.st_a2:
    ST A2                     ; 109D ↑А
    SUB.L A3                  ; 109E −МА
    BW2 .ori_11               ; 109F УП2
    ST A1                     ; 10A1 ↑А
    ADD A2                    ; 10A2 +А
    ST [$5A]                  ; 10A3 ↑Я
    ORI $10                   ; 10A5 ∨
    CALL store_a0_and_clear_a2 ; 10A7 ПВ
    ADD [$5A]                 ; 10A9 +Я
    ST B2                     ; 10AB ↑В
    RET                       ; 10AC ВВ

.add_h_via_a2:
    ADD.H [A2]                ; 10AD +С(А)
    SUBK 1                    ; 10AE −К
    BW1 .add_b4               ; 10AF УП1

.ori_40:
    ORI $40                   ; 10B1 ∨
    JMP .st_a2                ; 10B3 БП

.ori_11:
    ORI $11                   ; 10B5 ∨
    ADD B1                    ; 10B7 +В
    ST A0                     ; 10B8 ↑А
    ADD A2                    ; 10B9 +А
    ST [transfer_byte]        ; 10BA ↑Я
    ADD B7                    ; 10BC +В
    ST A1                     ; 10BD ↑А
    ADD BB                    ; 10BE +В
    ST A2                     ; 10BF ↑А
    ADD A2                    ; 10C0 +А
    PAGE                      ; 10C1 УСМ
    ADD [transfer_byte]       ; 10C2 +Я
    ST [A1]                   ; 10C4 ↑(А)
    ADD A1                    ; 10C5 +А
    ADDK.ST 1                 ; 10C6 +К↑
    BW2 .add_a2               ; 10C7 УП2
    JMP .begin_transfer_between_pages ; 10C9 БП

.add_a2:
    ADD A2                    ; 10CB +А ?
    ADDK.ST 1                 ; 10CC +К↑ ?

.begin_transfer_between_pages:
    CALL transfer_between_pages ; 10CD ПВ
    ADD B2                    ; 10CF +В
    ADD B3                    ; 10D0 +В
    ST B2                     ; 10D1 ↑В
    PAGE                      ; 10D2 УСМ
    CALL check_first_digit    ; 10D3 ПВ
    RET                       ; 10D5 ВВ

; catalog-library-01 · from $015A to RET $10EB · ACC $00 → $00
begin_restore_work_position:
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

; catalog-factory-04 · from $01B8 to RET $10EB · ACC $00 → $00
restore_ba_bc:
    ADD [saved_bc]            ; 10E5 +Я
    ST BC                     ; 10E7 ↑В
    ADD [saved_ba]            ; 10E8 +Я
    ST BA                     ; 10EA ↑В
    RET                       ; 10EB ВВ

; Recorded calls · read before write A4, A5, A7, BD, BE · changed on return A0, A5, A7, B3, BE
compare_be_with_01:
    ADD BE                    ; 10EC +В
    XORI $01                  ; 10ED ДС
    BNW1 .add_be              ; 10EF УП0
    ADD.H A5                  ; 10F1 +СА
    XORI $02                  ; 10F2 ДС
    BW1 .add_be               ; 10F4 УП1
    CALL program_editor_add_high_a5 ; 10F6 ПВ
    RET                       ; 10F8 ВВ

.add_be:
    ADD BE                    ; 10F9 +В
    SUBK.ST 1                 ; 10FA −К↑
    CALL load_10_into_a0      ; 10FB ПВ
    RET                       ; 10FD ВВ

begin_report_division_by_zero:
    CALL report_division_by_zero ; 10FE ПВ

.org $1100

; catalog-library-01 · from $1087 to RET $1116 · ACC $00 → $00
load_a0_into_b3:
    ADD A0                    ; 1100 +А
    ST B3                     ; 1101 ↑В
    ADD B2                    ; 1102 +В
    SUBK.ST 1                 ; 1103 −К↑

; catalog-library-01 · from $102E to RET $1116 · ACC $00 → $00
set_bits_07_in_a0:
    ORI $07                   ; 1104 ∨
    ST A0                     ; 1106 ↑А
    ADD A0                    ; 1107 +А
    ST A1                     ; 1108 ↑А
    JMP copy_via_a0_low_to_via_a1_high ; 1109 БП

copy_via_a0_high_to_via_a1_low:
    ADD.H [A0]                ; 110B +С(А)
    ST.L [A1]                 ; 110C ↑М(А)
    ADD A1                    ; 110D +А
    SUBK.ST 1                 ; 110E −К↑

; Recorded calls · read before write A0, A1 · changed on return A0, A1
copy_via_a0_low_to_via_a1_high:
    ADD.L [A0]                ; 110F +М(А)
    ST.H [A1]                 ; 1110 ↑С(А)
    ADD A0                    ; 1111 +А
    SUBK.ST 1                 ; 1112 −К↑
    BW1 copy_via_a0_high_to_via_a1_low ; 1113 УП1
    ST.L [A1]                 ; 1115 ↑М(А)
    RET                       ; 1116 ВВ

; Recorded calls · read before write A1 · changed on return A1, B3
decimal_add_3:
    ADDK 3                    ; 1117 +К
    ST.H A1                   ; 1118 ↑СА
    ADD A1                    ; 1119 +А

; observed · Toggle bit three before the decimal subtraction loop
; Recorded calls · changed on return A1, B3
prepare_bcd_subtraction:
    XORI $08                  ; 111A ДС
    ST A1                     ; 111C ↑А
    ST B3                     ; 111D ↑В
    ADDI $06                  ; 111E +С

; observed · Flags study, BCD subtraction at 1125
decimal_loop:
    ADD B3                    ; 1120 +В
    ADDK.ST 1                 ; 1121 +К↑
    BW1 .ori_f9               ; 1122 УП1
    ADD A1                    ; 1124 +А
    BCDSUB                    ; 1125 ЦВЧ
    BW2 decimal_loop          ; 1126 УП2
    ADD A1                    ; 1128 +А
    BCDADD                    ; 1129 ЦСЛ

.ori_f9:
    ORI $F9                   ; 112A ∨
    ADD B3                    ; 112C +В
    RET                       ; 112D ВВ

; Recorded calls · read before write B3 · changed on return A0, A1, B3
load_b3_into_a0:
    ADD B3                    ; 112E +В
    ST A0                     ; 112F ↑А
    JMP prepare_bcd_subtraction ; 1130 БП

; catalog-factory-01 · from $14A7 to RET $1162 · ACC $00 → $00
test_a5_w2:
    SUB A5                    ; 1132 −А
    BW2 reject_duplicate_subroutine ; 1133 УП2

; catalog-manual-calls · from $11CD to RET $1162 · ACC $00 → $00
remember_search_byte:
    ADD A5                    ; 1135 +А
    ST [sought_byte]          ; 1136 ↑Я
    ADD BC                    ; 1138 +В
    ADDI $DF                  ; 1139 +С
    ST A7                     ; 113B ↑А
    BW2 .add_ba               ; 113C УП2
    SUBK 1                    ; 113E −К

.add_ba:
    ADD BA                    ; 113F +В
    ST BD                     ; 1140 ↑В
    JMP .add_window_page      ; 1141 БП

.add_a7:
    ADD A7                    ; 1143 +А
    ADDI $DE                  ; 1144 +С
    ST A7                     ; 1146 ↑А
    BW2 .add_window_page      ; 1147 УП2
    ADD BD                    ; 1149 +В
    SUBK.ST 1                 ; 114A −К↑

.add_window_page:
    ADD [window_page]         ; 114B +Я
    SUB BD                    ; 114D −В
    BW2 .add_window_low       ; 114E УП2
    JMP .previous_program_byte ; 1150 БП

.add_window_low:
    ADD [window_low]          ; 1152 +Я
    SUB A7                    ; 1154 −А
    BW2 .st_target_flag       ; 1155 УП2

.previous_program_byte:
    CALL previous_program_byte ; 1157 ПВ
    ADD [sought_byte]         ; 1159 +Я
    SUB A5                    ; 115B −А
    SUBK 1                    ; 115C −К
    BW2 .add_a7               ; 115D УП2
    ADDK 1                    ; 115F +К

.st_target_flag:
    ST [target_flag]          ; 1160 ↑Я
    RET                       ; 1162 ВВ

; catalog-library-02 · from $15AE to RET $11A9 · ACC $00 → $00
begin_exchange_decimal_bytes:
    CALL exchange_decimal_bytes ; 1163 ПВ

; Recorded calls · read before write B2, B3 · changed on return A0, A1, B2, B3, B4
begin_extract_sign:
    CALL extract_sign         ; 1165 ПВ
    ADD A0                    ; 1167 +А
    ADD B4                    ; 1168 +В
    SUBK 1                    ; 1169 −К
    BW2 .add_b4               ; 116A УП2
    ADD B4                    ; 116C +В
    ANDI high_nibble_mask     ; 116D ∧
    BW1 .add_b2               ; 116F УП1
    CALL exchange_decimal_bytes ; 1171 ПВ

.add_b2:
    ADD B2                    ; 1173 +В
    SUB B3                    ; 1174 −В
    ST B4                     ; 1175 ↑В
    SUB B4                    ; 1176 −В
    BW2 .begin_digit_clear    ; 1177 УП2

.add_b4:
    ADD B4                    ; 1179 +В
    ADD B4                    ; 117A +В
    BW2 return_1              ; 117B УП2
    RET                       ; 117D ВВ

.begin_digit_clear:
    CALL begin_digit_clear    ; 117E ПВ
    ORI $0F                   ; 1180 ∨
    ST A1                     ; 1182 ↑А

.select_page:
    PAGE                      ; 1183 УСМ
    SUB [A1]                  ; 1184 −(А)
    SUBK 1                    ; 1185 −К
    ADD [A0]                  ; 1186 +(А)
    BW2 finish_decimal_store_a0 ; 1187 УП2
    SUB [A0]                  ; 1189 −(А)
    SUBK 1                    ; 118A −К
    ADD [A1]                  ; 118B +(А)
    BW2 return_1              ; 118C УП2
    ADD A1                    ; 118E +А
    SUBK.ST 1                 ; 118F −К↑
    ADD A0                    ; 1190 +А
    SUBK.ST 1                 ; 1191 −К↑
    BW1 .select_page          ; 1192 УП1

return_1:
    ADDK 1                    ; 1194 +К
    RET                       ; 1195 ВВ

; Recorded calls · read before write B2, B3 · changed on return A0
decimal_store_a0:
    ST A0                     ; 1196 ↑А
    ORI $08                   ; 1197 ∨
    ST A1                     ; 1199 ↑А
    ADD B2                    ; 119A +В
    ST [A0]                   ; 119B ↑(А)
    ADD B3                    ; 119C +В
    ST [A1]                   ; 119D ↑(А)

.add_via_a0:
    ADD [A0]                  ; 119E +(А)
    SUB [A1]                  ; 119F −(А)
    SUBK 1                    ; 11A0 −К
    BW2 return_1              ; 11A1 УП2
    ADD A0                    ; 11A3 +А
    ADDK.ST 1                 ; 11A4 +К↑
    ADD A1                    ; 11A5 +А
    ADDK.ST 1                 ; 11A6 +К↑
    BNW1 .add_via_a0          ; 11A7 УП0

finish_decimal_store_a0:
    RET                       ; 11A9 ВВ

; observed · Send the device number through XCHG and test the IO reply
; Recorded calls · changed on return A3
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

; catalog-life · first entry from $21CF with ACC $00
decimal_add_return_stack_cursor:
    ADD [return_stack_cursor] ; 11B6 +Я
    ADDK 1                    ; 11B8 +К
    ST A0                     ; 11B9 ↑А
    ADD A0                    ; 11BA +А
    XORI $F0                  ; 11BB ДС
    BW1 .call                 ; 11BD УП1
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
    BW2 .add_bc               ; 11CB УП2
    CALL remember_search_byte ; 11CD ПВ
    SUBK 1                    ; 11CF −К
    ADD [target_flag]         ; 11D0 +Я
    BNW1 abort_missing_target ; 11D2 УП0
    ADD A7                    ; 11D4 +А
    SUBK 2                    ; 11D5 −К
    ST [saved_position_low]   ; 11D6 ↑Я
    BW2 .add_bd               ; 11D8 УП2
    SUBK 1                    ; 11DA −К ?

.add_bd:
    ADD BD                    ; 11DB +В
    ST [saved_position_page]  ; 11DC ↑Я

.add_be:
    ADD BE                    ; 11DE +В
    ST BD                     ; 11DF ↑В
    ADD B4                    ; 11E0 +В
    ST A7                     ; 11E1 ↑А
    ST [expression_cell]      ; 11E2 ↑Я
    ADD A0                    ; 11E4 +А
    ST [return_stack_cursor]  ; 11E5 ↑Я
    CALL add_three_to_input_mode ; 11E7 ПВ

.call:
    CALL save_input_offset    ; 11E9 ПВ

.add_bc:
    ADD BC                    ; 11EB +В
    SUBK 1                    ; 11EC −К
    ST [saved_position_low]   ; 11ED ↑Я
    BW2 .add_ba               ; 11EF УП2
    SUBK 1                    ; 11F1 −К ?

.add_ba:
    ADD BA                    ; 11F2 +В
    ST [saved_position_page]  ; 11F3 ↑Я
    JMP .add_be               ; 11F5 БП

reject_duplicate_subroutine:
    CALL report_duplicate_subroutine ; 11F7 ПВ ?

reject_device_missing:
    CALL report_device_missing ; 11F9 ПВ ?

reject_device_failure:
    CALL report_device_failure ; 11FB ПВ ?

abort_missing_target:
    CALL report_missing_target ; 11FD ПВ ?
    .byte $00                 ; 11FF unclassified

.org $1200

; catalog-library-02 · from $1E9D to RET $125B · ACC $00 → $00
load_b7_into_a1:
    ADD B7                    ; 1200 +В
    ST A1                     ; 1201 ↑А
    ADD BB                    ; 1202 +В
    ST A2                     ; 1203 ↑А
    ORI $09                   ; 1204 ∨
    SUB B1                    ; 1206 −В
    ADD B7                    ; 1207 +В
    ST B7                     ; 1208 ↑В
    BW2 .add_bb               ; 1209 УП2
    JMP .compare_bb_with_a6   ; 120B БП

.add_bb:
    ADD BB                    ; 120D +В ?
    ADDK.ST 1                 ; 120E +К↑ ?

.compare_bb_with_a6:
    ADD BB                    ; 120F +В
    SUB A6                    ; 1210 −А
    BW2 .add_b8               ; 1211 УП2
    JMP .add_a2               ; 1213 БП

.add_b8:
    ADD B8                    ; 1215 +В
    SUB B7                    ; 1216 −В
    BW2 .add_a2               ; 1217 УП2
    CALL report_workspace_overflow ; 1219 ПВ ?

.add_a2:
    ADD A2                    ; 121B +А
    PAGE                      ; 121C УСМ
    ADD A4                    ; 121D +А
    ST [A1]                   ; 121E ↑(А)
    ADD A1                    ; 121F +А
    ADDK 1                    ; 1220 +К

; Recorded calls · read before write A2, B1, B2 · changed on return A0, A1
decimal_store_a1:
    ST A1                     ; 1221 ↑А
    BW2 .add_a2               ; 1222 УП2
    JMP .select_page_from_a2  ; 1224 БП

.add_a2:
    ADD A2                    ; 1226 +А ?
    ADDK.ST 1                 ; 1227 +К↑ ?

.select_page_from_a2:
    ADD A2                    ; 1228 +А
    PAGE                      ; 1229 УСМ
    ADD B1                    ; 122A +В
    ST A0                     ; 122B ↑А
    ADD B2                    ; 122C +В
    JMP store_and_advance_offsets ; 122D БП

; Recorded calls · read before write B2 · changed on return A0, A1, A2, B3
decimal_add_b2:
    ADD B2                    ; 122F +В
    ST B3                     ; 1230 ↑В
    ORI $08                   ; 1231 ∨
    ST A1                     ; 1233 ↑А
    JMP store_a0_and_clear_a2 ; 1234 БП

; Recorded calls · read before write A4, B3 · changed on return A0, A1, A2, B2, BF
set_bits_c8_in_bf:
    ORI $C8                   ; 1236 ∨
    ST BF                     ; 1238 ↑В

; Recorded calls · read before write A4, B3 · changed on return A0, A1, A2
test_a4_w1:
    SUB.H A4                  ; 1239 −СА
    BNW1 finish_decimal_transfer ; 123A УП0

; observed · Copy B3 into B2 and clear A1
; Recorded calls · read before write B3 · changed on return A0, A1, A2, B2
copy_b3_and_reset_index:
    ADD B3                    ; 123C +В
    ST B2                     ; 123D ↑В
    ST A1                     ; 123E ↑А

; catalog-library-02 · from $164C to RET $125B · ACC $00 → $00
load_08_into_a0:
    ADDI $08                  ; 123F +С

; Recorded calls · read before write A1 · changed on return A0, A1
store_a0_and_clear_a2:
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
    BW2 .add_a2               ; 1250 УП2
    JMP .check_group_end      ; 1252 БП

.add_a2:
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
; Recorded calls · read before write A5, B4 · changed on return A2, A3, B4
emit_character:
    CALL choose_output        ; 125C ПВ
    CALL decrement_output_count ; 125E ПВ
    RET                       ; 1260 ВВ

output_with_bias_twelve_into_b4:
    CALL output_with_bias_twelve ; 1261 ПВ
    ST B4                     ; 1263 ↑В

; catalog-factory-04 · from $0A3A to RET $1277 · ACC $00 → $00
decimal_test_b5:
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
    JMP decimal_test_b5       ; 1275 БП

.done:
    RET                       ; 1277 ВВ

; Recorded calls · read before write B4 · changed on return A4, A5, B4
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

; Recorded calls · read before write A7, BD · changed on return A5, A7
decimal_previous_program_byte:
    CALL previous_program_byte ; 1287 ПВ
    ADD.H A5                  ; 1289 +СА
    DISPATCH $12              ; 128A ПК
    .byte $87                 ; 128C unclassified
    .byte lo(compare_a5_with_16) ; 128D dispatch offset
    .byte lo(skip_byte_before_decimal) ; 128E dispatch offset
    .byte lo(compare_a5_with_32_and_test_w1) ; 128F dispatch offset
    .byte lo(skip_pair_before_decimal) ; 1290 dispatch offset
    .byte lo(decimal_previous_program_byte) ; 1291 possible offset for $128A
    .byte lo(decimal_previous_program_byte) ; 1292 dispatch offset
    .byte lo(decimal_previous_program_byte) ; 1293 dispatch offset
    .byte lo(decimal_previous_program_byte) ; 1294 dispatch offset
    .byte lo(decimal_previous_program_byte) ; 1295 dispatch offset

; catalog-survey1 · first entry from $128A with ACC $00
compare_a5_with_16:
    ADD A5                    ; 1296 +А
    XORI $16                  ; 1297 ДС
    BW1 return_to_caller      ; 1299 УП1
    ADD.L A5                  ; 129B +МА
    ADDI $F4                  ; 129C +С
    DISPATCH $12              ; 129E ПК
    .byte lo(return_to_caller) ; 12A0 dispatch offset
    .byte lo(match_previous_separator_and_test_w1) ; 12A1 dispatch offset
    .byte lo(decimal_previous_program_byte) ; 12A2 possible offset for $129E
    .byte lo(adjust_cursor_before_decimal) ; 12A3 dispatch offset

; catalog-survey1 · first entry from $129E with ACC $00
match_previous_separator_and_test_w1:
    CALL match_previous_separator ; 12A4 ПВ
    BW1 decimal_previous_program_byte ; 12A6 УП1
    JMP match_previous_separator_and_test_w1 ; 12A8 БП

; catalog-factory-06 · first entry from $128A with ACC $00
; Dispatch $128A index $02
skip_byte_before_decimal:
    CALL bias_cursor_by_minus_one ; 12AA ПВ
    JMP decimal_previous_program_byte ; 12AC БП

; catalog-piton · first entry from $128A with ACC $00
compare_a5_with_32_and_test_w1:
    CALL compare_a5_with_32   ; 12AE ПВ
    BW1 adjust_cursor_before_decimal ; 12B0 УП1
    CALL subtract_4_via_ladder ; 12B2 ПВ
    JMP decimal_previous_program_byte ; 12B4 БП

; catalog-survey1 · first entry from $12B0 with ACC $00
; Dispatch $129E index $03
adjust_cursor_before_decimal:
    CALL previous_program_byte_then_add_a7 ; 12B6 ПВ
    JMP decimal_previous_program_byte ; 12B8 БП

; catalog-life · first entry from $128A with ACC $00
; Dispatch $128A index $04
skip_pair_before_decimal:
    CALL retreat_cursor_two   ; 12BA ПВ
    JMP decimal_previous_program_byte ; 12BC БП

; catalog-life · first entry from $129E with ACC $00
return_to_caller:
    RET                       ; 12BE ВВ
    .byte $12, $EF, $2D, $D7, $B5, $20, $1F, $2C ; 12BF unclassified
    .byte $CE, $0D, $C3, $12, $EF, $2D, $D7, $B5 ; 12C7 unclassified
    .byte $20, $2C, $2C, $D5, $0B, $C2, $0B, $C2 ; 12CF unclassified
    .byte $3B                 ; 12D7 unclassified

; Recorded calls · read before write A7, BD · changed on return A5, A7
begin_bias_cursor_by_minus_one:
    CALL bias_cursor_by_minus_one ; 12D8 ПВ
    CALL previous_program_byte_then_add_a7 ; 12DA ПВ
    CALL previous_program_byte_then_add_a7 ; 12DC ПВ
    ST A5                     ; 12DE ↑А
    ADDK.ST 2                 ; 12DF +К↑
    CALL subtract_a5_from_a7  ; 12E0 ПВ
    RET                       ; 12E2 ВВ

; Recorded calls · read before write A5
compare_a5_with_32:
    ADD A5                    ; 12E3 +А
    XORI $32                  ; 12E4 ДС
    RET                       ; 12E6 ВВ

; Recorded calls · read before write A5
compare_a5_with_33:
    ADD A5                    ; 12E7 +А
    XORI $33                  ; 12E8 ДС
    RET                       ; 12EA ВВ

; Recorded calls · read before write A5
compare_a5_with_2f:
    ADD A5                    ; 12EB +А
    XORI $2F                  ; 12EC ДС
    RET                       ; 12EE ВВ

; observed · Compare the preceding byte with $1C
match_previous_separator:
    CALL previous_program_byte ; 12EF ПВ
    ADD A5                    ; 12F1 +А
    XORI $1C                  ; 12F2 ДС
    RET                       ; 12F4 ВВ

; catalog-workbook-fit · first entry from $04FC with ACC $00
load_b3_into_a4:
    ADD B3                    ; 12F5 +В
    ST A4                     ; 12F6 ↑А
    CALL interpreter_multiply_path ; 12F7 ПВ

; catalog-workbook-fit · first entry from $3BDE with ACC $00
load_a4_into_b3:
    ADD A4                    ; 12F9 +А
    ST B3                     ; 12FA ↑В
    ST A4                     ; 12FB ↑А
    ORI $E0                   ; 12FC ∨
    CALL store_statement_flags ; 12FE ПВ

.org $1300

repeat_add_via_a0:
    ADD [A0]                  ; 1300 +(А)
    ST [A1]                   ; 1301 ↑(А)
    ADD A1                    ; 1302 +А
    ADDK.ST 1                 ; 1303 +К↑
    ADD.L [A0]                ; 1304 +М(А)
    ST.H [A2]                 ; 1305 ↑С(А)
    ADD A2                    ; 1306 +А
    ADDK.ST 1                 ; 1307 +К↑

; Recorded calls · read before write A0, A1, A2 · changed on return A0, A1, A2
copy_via_a0_high_to_via_a2_low:
    ADD.H [A0]                ; 1308 +С(А)
    ST.L [A2]                 ; 1309 ↑М(А)
    ADD A0                    ; 130A +А
    ADDK.ST 1                 ; 130B +К↑
    BNW1 repeat_add_via_a0    ; 130C УП0
    ST [A1]                   ; 130E ↑(А)
    ST.H [A2]                 ; 130F ↑С(А)
    RET                       ; 1310 ВВ

repeat_ori_9c:
    ORI $9C                   ; 1311 ∨
    ADD A1                    ; 1313 +А
    ST A1                     ; 1314 ↑А
    ADD [decimal_carry]       ; 1315 +Я
    ADDK 1                    ; 1317 +К

; Recorded calls · read before write A1 · changed on return A2
store_decimal_carry:
    ST [decimal_carry]        ; 1318 ↑Я
    ORI $9C                   ; 131A ∨
    ADD A1                    ; 131C +А
    BW2 repeat_ori_9c         ; 131D УП2
    ADD A1                    ; 131F +А
    ST A2                     ; 1320 ↑А

; Recorded calls · read before write A2
mask_a2_with_f8:
    ADD A2                    ; 1321 +А
    ANDI $F8                  ; 1322 ∧
    ADD A2                    ; 1324 +А
    ST A2                     ; 1325 ↑А
    SUB.H A2                  ; 1326 −СА
    BW1 .done                 ; 1327 УП1
    ADD.H A2                  ; 1329 +СА
    ADD.H A2                  ; 132A +СА
    BNW1 .sub_h_a2            ; 132B УП0
    ADD.H A2                  ; 132D +СА
    ADDK 4                    ; 132E +К
    BNW1 .addi_fa             ; 132F УП0
    ADDI $FA                  ; 1331 +С

.addi_fa:
    ADDI $FA                  ; 1333 +С

.sub_h_a2:
    SUB.H A2                  ; 1335 −СА
    SUB.H A2                  ; 1336 −СА
    ADDI $06                  ; 1337 +С

.sum_fa_and_a2:
    ADDI $FA                  ; 1339 +С
    ADD A2                    ; 133B +А
    ST A2                     ; 133C ↑А
    BNW1 .sum_fa_and_a2       ; 133D УП0

.done:
    RET                       ; 133F ВВ

; observed · Set the high digit selector and enter BCDADD
; Recorded calls · read before write A1, B3 · changed on return A1, B3
begin_bcd_addition:
    ADDK 3                    ; 1340 +К
    ST.H A1                   ; 1341 ↑СА
    ADD A1                    ; 1342 +А
    XORI $08                  ; 1343 ДС
    ST A1                     ; 1345 ↑А
    JMP .add_b3               ; 1346 БП

.add_a1:
    ADD A1                    ; 1348 +А
    BCDADD                    ; 1349 ЦСЛ

.add_b3:
    ADD B3                    ; 134A +В
    SUBK.ST 1                 ; 134B −К↑
    BW2 .add_a1               ; 134C УП2
    RET                       ; 134E ВВ

; catalog-manual-find · from $18D6 to RET $1356 · ACC $00 → $00
load_be_into_a1:
    ADD BE                    ; 134F +В
    ST A1                     ; 1350 ↑А
    CALL program_store_decimal_carry ; 1351 ПВ

; catalog-manual-find · first entry from $093F with ACC $00
copy_b3_and_reset_index_into_bf:
    CALL copy_b3_and_reset_index ; 1353 ПВ
    ST BF                     ; 1355 ↑В
    RET                       ; 1356 ВВ

; observed · Read the previous program byte and copy A5 to A2
fetch_previous_into_a2:
    CALL previous_program_byte ; 1357 ПВ
    CALL load_a5_into_a2      ; 1359 ПВ
    RET                       ; 135B ВВ

; catalog-factory-04 · from $08EA to RET $1368 · ACC $00 → $00
process_editor_byte_with_b7:
    ADDI $B7                  ; 135C +С
    CALL process_editor_byte  ; 135E ПВ
    ADD.L A2                  ; 1360 +МА
    ST A2                     ; 1361 ↑А
    CALL begin_mask_a2_with_f8 ; 1362 ПВ
    ADDI $2A                  ; 1364 +С
    CALL process_editor_byte  ; 1366 ПВ
    RET                       ; 1368 ВВ

; Recorded calls · read before write A1, A2, B2 · changed on return A0, A1, A5, B4
decimal_add_high_a2:
    ADD.H A2                  ; 1369 +СА

; Recorded calls · read before write A1, B2 · changed on return A1
process_table_character_with_20:
    ADDI $20                  ; 136A +С
    CALL process_table_character ; 136C ПВ
    RET                       ; 136E ВВ
    .byte $09, $14, $B5, $F4, $B4, $58, $2E, $78 ; 136F unclassified
    .byte $3B, $13, $57, $2F, $73 ; 1377 unclassified

; Recorded calls · read before write A5, A7, BD · changed on return A0, A1
decimal_subtract_low_a5:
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

; Recorded calls · read before write BA, BC · changed on return A7, BD
load_pending_lines_into_a7:
    ADD [line_position_low]   ; 1395 +Я
    ST A7                     ; 1397 ↑А
    ADD [line_position_page]  ; 1398 +Я
    ST BD                     ; 139A ↑В

; Recorded calls · read before write A7, BA, BC, BD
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

; Recorded calls · read before write B0 · changed on return A6, B8
compare_window_page_to_b0:
    ADD [window_page]         ; 13A9 +Я
    SUB B0                    ; 13AB −В
    SUBK 1                    ; 13AC −К
    BW2 .add_window_low       ; 13AD УП2
    ADD [window_low]          ; 13AF +Я ?
    SUB B6                    ; 13B1 −В ?
    BW2 .add_window_low       ; 13B2 УП2 ?
    JMP report_workspace_overflow ; 13B4 БП ?

.add_window_low:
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
    ADDK 1                    ; 13C5 +К ?

; inferred · ОШИБКА 43 · device missing with ACC zero. Table 16, pp. 145–146.
report_device_missing:
    ADDK 1                    ; 13C6 +К ?

; inferred · ОШИБКА 42 · display failure with ACC zero. Table 16, pp. 145–146.
report_display_failure:
    ADDK 1                    ; 13C7 +К ?

; inferred · ОШИБКА 41 · keyboard missing with ACC zero. Table 16, pp. 145–146.
report_keyboard_missing:
    ADDK 1                    ; 13C8 +К ?
    ADDK 1                    ; 13C9 +К ?

; inferred · ОШИБКА 39 · tab overflow with ACC zero. Table 16, pp. 145–146.
report_tab_overflow:
    ADDK 1                    ; 13CA +К ?

; inferred · ОШИБКА 38 · negative tab with ACC zero. Table 16, pp. 145–146.
report_negative_tab:
    ADDK 1                    ; 13CB +К ?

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
; ACC + 25 → BE. The zero-divisor path bypasses normal arithmetic result dispatch.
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
; ACC + 21 → BE via $13EC and $0710. Empty ВЫВОД П enters with 0. Division by zero passes with 4.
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

; catalog-manual-boundaries · first entry from $07FE with ACC $00
test_a3_w1:
    SUB.H A3                  ; 13EE −СА
    BNW1 .begin_enter_prompt  ; 13EF УП0
    ADD [ram_limit]           ; 13F1 +Я
    SUB BA                    ; 13F3 −В
    SUBK 1                    ; 13F4 −К
    BW2 begin_reset_cursor_for_edit ; 13F5 УП2

.begin_enter_prompt:
    CALL enter_prompt         ; 13F7 ПВ

; catalog-manual-boundaries · first entry from $13F5 with ACC $00
begin_reset_cursor_for_edit:
    CALL reset_cursor_for_edit ; 13F9 ПВ
    CALL initialize_program_and_prompt ; 13FB ПВ
    CALL power_on             ; 13FD ПВ ?
    .byte $00                 ; 13FF unclassified
