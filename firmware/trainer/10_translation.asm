; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Input translation, console states and token processing
; ======================================================

; Focus · Input dispatch · Compare key offsets with the console state selector.
.org $1000

; Observed from $0FF7. See cold-recall.
; RECALL copies $88:$89 into $84:$85 without moving the source.
; Entry · ACC zero. Copy the high and low bytes at $88:$89 into $84:$85. Preserve the saved pair, page and bank. Return zero with flags from adding pointer_17_low to zero.
restore_line_start:
    ADD [pointer_17_high]     ; 1000 +Я
    ST [pointer_15_high]      ; 1002 ↑Я
    ADD [pointer_17_low]      ; 1004 +Я
    ST [pointer_15_low]       ; 1006 ↑Я
    RET                       ; 1008 ВВ

; observed · Add $F4 to BF and use the result as dispatch index
; Contract · On entry ACC is zero. Subtract twelve from the translated key in BF modulo 256. Index zero selects DELETE, one and two derive a mode from BF, three selects DISPLAY. The last two observed slots share a state test.
dispatch_key_offset:
    ADD translated_key        ; 1009 +В
    ADDI $100 - delete_command ; 100A +С
    DISPATCH $10              ; 100C ПК
    .byte lo(check_edit_state) ; 100E dispatch offset from $100C
    .byte lo(decode_console_mode) ; 100F dispatch offset from $100C
    .byte lo(decode_console_mode) ; 1010 dispatch offset from $100C
    .byte lo(set_console_mode_three) ; 1011 dispatch offset
    .byte lo(check_tape_command_during_input) ; 1012 dispatch offset from $100C
    .byte lo(check_tape_command_during_input) ; 1013 dispatch offset from $100C

; Entry · TAPE or RECORD during numeric input. Enter with ACC zero. Add four before the 0031 ladder. Report 0035 without consuming the field or starting a cassette operation. Return to command dispatch at $101D.
report_editor_code_35:
    ADDK 4                    ; 1014 +К

; Observed from $10CD. See a-input-error-2.
; With ACC zero, the following entry labels give the octal diagnostic.
; Earlier callers can supply another bias before entering the ladder.
report_editor_code_31:
    ADDK 3                    ; 1015 +К

report_editor_code_26:
    ADDK 1                    ; 1016 +К

report_editor_code_25:
    ADDK 1                    ; 1017 +К

report_editor_code_24:
    ADDK 1                    ; 1018 +К

report_editor_code_23:
    ADDI editor_diagnostic_base ; 1019 +С
    CALL report_diagnostic    ; 101B ПВ

resume_console_dispatch:
    DISPATCH $0F              ; 101D ПК
    .byte lo(resume_console_poll) ; 101F dispatch offset from $101D

; Observed from $100C. See cold-editor-1.
; Entry · DELETE rejects a low state nibble of at least two with 0026. Test the $88:$89 boundary against $84:$85 before retreating. Error 0024 prevents reading through an equal boundary. See delete-empty for the older saved address that permits a wrap.
check_edit_state:
    ADD [interpreter_state]   ; 1020 +Я
    SUBK 2                    ; 1022 −К
    BW1 report_editor_code_26 ; 1023 УП1
    ADD [pointer_15_high]     ; 1025 +Я
    ST B0                     ; 1027 ↑В
    ADD [pointer_17_high]     ; 1028 +Я
    SUB B0                    ; 102A −В
    SUBK 1                    ; 102B −К
    BW2 retreat_and_read_editor_byte ; 102C УП2
    ADD [pointer_15_low]      ; 102E +Я
    ST B0                     ; 1030 ↑В
    ADD [pointer_17_low]      ; 1031 +Я
    SUB B0                    ; 1033 −В
    XORI $00                  ; 1034 ДС
    BW1 report_editor_code_24 ; 1036 УП1

; Entry · Decrement pointer fifteen in П9 and read through it into BF. XOR $21 sets W1 for a newline. Otherwise test the whole output column. At zero, borrow one row and start at column 64 before measuring the character.
retreat_and_read_editor_byte:
    ADDI $85                  ; 1038 +С
    BANK                      ; 103A УСП
    CALL decrement_pointer    ; 103B ПВ
    ADDI $84                  ; 103D +С
    CALL fetch_across_banks   ; 103F ПВ
    ST listing_code           ; 1041 ↑В
    ADD listing_code          ; 1042 +В
    XORI source_newline       ; 1043 ДС
    BW1 undo_source_newline   ; 1045 УП1
    ADD [output_column]       ; 1047 +Я
    SUBK 1                    ; 1049 −К
    BW2 compute_erasure_width ; 104A УП2
    ADDI display_columns      ; 104C +С
    ST [output_column]        ; 104E ↑Я
    ADD [output_row]          ; 1050 +Я
    SUBK.ST 1                 ; 1052 −К↑

; Entry · BF holds one source byte. Below $D0 blank a single column. At or above $D0 use the dictionary length. Both paths set B6 without consuming another byte.
compute_erasure_width:
    ADD listing_code          ; 1053 +В
    ADDI token_width_bias     ; 1054 +С
    BW2 measure_deleted_token ; 1056 УП2
    ADDK 1                    ; 1058 +К
    ST columns_to_blank       ; 1059 ↑В
    JMP retreat_output_column ; 105A БП

; Entry · The full carry of BF + $30 means BF ≥ $D0. Look up the spelling length. Token $DD for := reads two at $0B92. ST clears ACC before subtraction.
measure_deleted_token:
    ADD listing_code          ; 105C +В · delete-assign
    CALL read_token_length    ; 105D ПВ
    ST columns_to_blank       ; 105F ↑В

; Entry · Subtract B6 from the column modulo 256, move the CRT there and leave B6 intact for the space loop. The row adjustment, if any, has already happened.
retreat_output_column:
    ADD [output_column]       ; 1060 +Я
    SUB columns_to_blank      ; 1062 −В
    ST [output_column]        ; 1063 ↑Я
    CALL restore_crt_position ; 1065 ПВ

; Entry · With ACC zero, SUB B6 gives zero only when all spaces have been sent. The CRT advances for each $20. The saved coordinates stay fixed so $1079 can reposition the cursor.
erase_columns:
    SUB columns_to_blank      ; 1067 −В
    BW1 finish_column_erasure ; 1068 УП1
    ADDI $20                  ; 106A +С
    CALL select_crt           ; 106C ПВ
    ADD columns_to_blank      ; 106E +В
    SUBK.ST 1                 ; 106F −К↑
    JMP erase_columns         ; 1070 БП

; Entry · The source newline occupies no printable cells. Recover the previous column and decrement the row modulo 256. In delete-break the cursor moves from (8,0) to (7,8).
undo_source_newline:
    ADD [saved_column]        ; 1072 +Я · delete-break
    ST [output_column]        ; 1074 ↑Я
    ADD [output_row]          ; 1076 +Я
    SUBK.ST 1                 ; 1078 −К↑

; Entry · Restore the cursor. The printer path can add a newline, !D and a newline. With a nonzero low state nibble retreat pointer two in П9. Otherwise rebuild the workspace before updating the editor boundaries.
finish_column_erasure:
    CALL restore_crt_position ; 1079 ПВ
    CALL print_newline        ; 107B ПВ
    ADDI $21                  ; 107D +С
    CALL print_if_enabled     ; 107F ПВ
    ADDI $44                  ; 1081 +С
    CALL print_if_enabled     ; 1083 ПВ
    CALL print_newline        ; 1085 ПВ
    ADD [interpreter_state]   ; 1087 +Я
    SUBK 1                    ; 1089 −К
    BW1 retreat_before_edit   ; 108A УП1
    BANK                      ; 108C УСП
    CALL relocate_edit_buffer ; 108D ПВ
    JMP copy_editor_pointers  ; 108F БП

retreat_before_edit:
    BANK                      ; 1091 УСП
    CALL retreat_pointer_two  ; 1092 ПВ

copy_editor_pointers:
    BANK                      ; 1094 УСП
    ADDI $F4                  ; 1095 +С
    CALL copy_pointer         ; 1097 ПВ
    BANK                      ; 1099 УСП
    ADDI $F3                  ; 109A +С
    CALL copy_pointer         ; 109C ПВ

compare_edit_boundary:
    BANK                      ; 109E УСП
    ADDI $4E                  ; 109F +С
    CALL compare_pointer_equality ; 10A1 ПВ
    BW1 retreat_after_edit    ; 10A3 УП1
    BANK                      ; 10A5 УСП
    CALL advance_pointer_four ; 10A6 ПВ
    BANK                      ; 10A8 УСП
    CALL read_pointer_four    ; 10A9 ПВ
    BANK                      ; 10AB УСП
    CALL write_through_pair_three ; 10AC ПВ
    BANK                      ; 10AE УСП
    ADDI $43                  ; 10AF +С
    CALL copy_pointer         ; 10B1 ПВ
    JMP compare_edit_boundary ; 10B3 БП

retreat_after_edit:
    BANK                      ; 10B5 УСП
    ADDI $83                  ; 10B6 +С
    CALL decrement_pointer    ; 10B8 ПВ
    ADD [interpreter_state]   ; 10BA +Я
    SUBK 1                    ; 10BC −К
    BW1 commit_edit_flag      ; 10BD УП1
    DISPATCH $23              ; 10BF ПК
    .byte lo(select_workspace_mode) ; 10C1 dispatch offset from $10BF

commit_edit_flag:
    ST [pointer_flag]         ; 10C2 ↑Я
    JMP resume_console_dispatch ; 10C4 БП

; Observed from $100C. See cold-editor-2.
decode_console_mode:
    ADD BF                    ; 10C6 +В
    ADDI $F4                  ; 10C7 +С
    ST [console_mode]         ; 10C9 ↑Я

; observed · Dispatch using the byte at $31
; Contract · ACC zero. States zero and one test pointer_flag and the end address. State two resumes input directly. State three reports 0031. DISPATCH clears ACC on all four exits.
dispatch_console_state:
    ADD [interpreter_state]   ; 10CB +Я
    DISPATCH $10              ; 10CD ПК
    .byte lo(require_pointer_flag) ; 10CF dispatch offset from $10CD
    .byte lo(require_pointer_flag) ; 10D0 dispatch offset from $10CD
    .byte lo(route_keyboard_input) ; 10D1 dispatch offset
    .byte lo(report_editor_code_31) ; 10D2 dispatch offset from $10CD

; Observed from $10CD. See cold-editor-2.
; Entry · Reject a nonzero low pointer_flag nibble with 0025. П9 compares pointers two and fourteen. W1 set here means the end has already been reached, so report 0023. Otherwise continue with input.
require_pointer_flag:
    ADD [pointer_flag]        ; 10D3 +Я
    SUBK 1                    ; 10D5 −К
    BW1 report_editor_code_25 ; 10D6 УП1
    BANK                      ; 10D8 УСП
    ADDI $2E                  ; 10D9 +С
    CALL compare_pointer_equality ; 10DB ПВ
    BW1 report_editor_code_23 ; 10DD УП1

; Contract · Enter with ACC zero and dispatch back through $0F18. LINE and DISPLAY can now fetch stored source via $25AD.
route_keyboard_input:
    DISPATCH $0F              ; 10DF ПК
    .byte lo(route_keyboard_state) ; 10E1 dispatch offset

; Contract · DISPLAY sets mode three. Row fifteen and a clear low printer_echo nibble send control three through the console before state dispatch. Other rows bypass that test.
set_console_mode_three:
    ADDK 3                    ; 10E2 +К
    ST [console_mode]         ; 10E3 ↑Я
    ADD [output_row]          ; 10E5 +Я
    XORI $0F                  ; 10E7 ДС
    BNW1 dispatch_console_state ; 10E9 УП0
    ADD [printer_echo]        ; 10EB +Я
    SUBK 1                    ; 10ED −К
; Unlike $0CE1 this uses W1. A nonzero low nibble resumes
; without clearing the screen. See echo-during-busy.
    BW1 dispatch_console_state ; 10EE УП1
    ADDK 3                    ; 10F0 +К
    CALL output_control_or_character ; 10F1 ПВ
    JMP dispatch_console_state ; 10F3 БП

; Observed from $100C. See cold-record.
; Entry · TAPE and RECORD supply BF $10 and $11 through $100C. State three reports 0035 and keeps the numeric field open. Other states use the offset at $10FD to announce the command.
check_tape_command_during_input:
    ADD [interpreter_state]   ; 10F5 +Я
    XORI $03                  ; 10F7 ДС
    BW1 report_editor_code_35 ; 10F9 УП1
    DISPATCH $16              ; 10FB ПК
    .byte lo(select_tape_device) ; 10FD dispatch offset from $10FB
    .byte $38, $38            ; 10FE unclassified

; Focus · Translator cursor · Follow BE through the offset adjustment.
.org $1100

; Contract · Enter П10 with ACC zero and the saved state in BE. State three clears console_mode and polls for BF, also copying the accepted code to key_code. Other states use pointer two on page zero, holding A7 in B0 across the read, then increment the pointer with carry. A0 and flags are scratch. Both routes return with ACC zero.
fetch_translation_character:
    ADD BE                    ; 1100 +В
    XORI $03                  ; 1101 ДС
    BW1 .poll_for_field       ; 1103 УП1
    ADD A7                    ; 1105 +А
    ST B0                     ; 1106 ↑В
    BANK                      ; 1107 УСП
    CALL fetch_source_character ; 1108 ПВ · DISPLAY reads the digit through $2133 at $00C2 (ALGOL) or $00B8 (FORTRAN) in 9+3
    ADD B0                    ; 110A +В
    ST A7                     ; 110B ↑А
    BANK                      ; 110C УСП
    CALL advance_pointer_two  ; 110D ПВ
    RET                       ; 110F ВВ

.poll_for_field:
    ST [console_mode]         ; 1110 ↑Я
; On the second request in wait-trace the pending $1114 survives TRACE.
; In wait-restart, RUN leaves it pending until $222E reuses the slot.
; $15F9 returns here. This second RET resumes the caller of $1100,
; e.g. $1173 for the first digit, $11CF for another or $1144 for Boolean.
    CALL keyboard_poll        ; 1112 ПВ
    RET                       ; 1114 ВВ

; Contract · With ACC zero set A2 to one, then copy pointer one high to editor_control. Preserve BA for the low byte. ACC returns zero and the flags come from the ADD at $1117.
mark_diagnostic_position:
    ADDK 1                    ; 1115 +К
    ST A2                     ; 1116 ↑А
    ADD [pointer_1_high]      ; 1117 +Я
    ST [editor_control]       ; 1119 ↑Я
    RET                       ; 111B ВВ
    .byte $00                 ; 111C unclassified

; observed · State three echoes BF directly. Other states gate output on interpreter_state and numeric_mode.
; Contract · BE equal to three echoes the current character directly. Other states check the echo mode.
echo_translation_character:
    ADD BE                    ; 111D +В
    XORI $03                  ; 111E ДС
    BW1 .echo_current_byte    ; 1120 УП1
    ADD BE                    ; 1122 +В
    SUBK 2                    ; 1123 −К
    BW2 .check_echo_mode      ; 1124 УП2
    RET                       ; 1126 ВВ

.check_echo_mode:
    ADD [numeric_mode]        ; 1127 +Я
    XORI $02                  ; 1129 ДС
    BNW1 .done                ; 112B УП0

.echo_current_byte:
    ADD BF                    ; 112D +В
    CALL emit_encoded_character ; 112E ПВ

.done:
    RET                       ; 1130 ВВ

; Contract · Enter with ACC zero. Copy interpreter_state to BE. In state 3 with control bit five set, read a Boolean into $42. All other paths initialize a decimal scan.
read_typed_field:
    ADD [interpreter_state]   ; 1131 +Я
    ST BE                     ; 1133 ↑В
    ADD BE                    ; 1134 +В
    XORI $03                  ; 1135 ДС
    BNW1 .reset_mantissa      ; 1137 УП0
    BANK                      ; 1139 УСП
    CALL test_control_bit_five ; 113A ПВ
    BW1 .reset_mantissa       ; 113C УП1
    ADDI $20                  ; 113E +С
    ST [boolean_field]        ; 1140 ↑Я

.read_boolean_token:
; BF holds the keyboard token after echo. The conditional jumps clear
; ACC. FALSE therefore stores zero, TRUE supplies one at $1155.
; Any other token reports 0137 and retries without leaving the field.
    CALL fetch_translation_character ; 1142 ПВ
    CALL echo_translation_character ; 1144 ПВ
    ADD BF                    ; 1146 +В
    XORI false_token          ; 1147 ДС
    BNW1 .check_true          ; 1149 УП0

.store_boolean:
    ST [boolean_value]        ; 114B ↑Я
    CALL emit_space           ; 114D ПВ
    RET                       ; 114F ВВ

.check_true:
    ADD BF                    ; 1150 +В
    XORI true_token           ; 1151 ДС
    BNW1 .retry_boolean       ; 1153 УП0
    ADDK 1                    ; 1155 +К
    JMP .store_boolean        ; 1156 БП

.retry_boolean:
    ADDI invalid_boolean      ; 1158 +С
    CALL report_diagnostic    ; 115A ПВ
    JMP .read_boolean_token   ; 115C БП

.reset_mantissa:
    CALL clear_digits_and_set_exponent ; 115E ПВ
    ST [$63]                  ; 1160 ↑Я · zero at each numeric restart, no identified field reader
    ST B2                     ; 1162 ↑В
    ADDI $87                  ; 1163 +С
    ST [digit_cursor]         ; 1165 ↑Я
    ST [translator_left]      ; 1167 ↑Я
    ST A7                     ; 1169 ↑А
    ST A6                     ; 116A ↑А
    ADD [precision_digits]    ; 116B +Я
    ST.L A6                   ; 116D ↑МА
    ST BB                     ; 116E ↑В
    ST BC                     ; 116F ↑В
    ST BD                     ; 1170 ↑В

.skip_separators:
    CALL fetch_translation_character ; 1171 ПВ
    CALL check_space_or_exclamation ; 1173 ПВ
    BNW1 .check_leading_sign  ; 1175 УП0
    CALL echo_translation_character ; 1177 ПВ
    JMP .skip_separators      ; 1179 БП

.check_leading_sign:
    ADD BF                    ; 117B +В
    XORI plus_sign            ; 117C ДС
    BW1 .consume_sign         ; 117E УП1
    ADD BF                    ; 1180 +В
    XORI minus_sign           ; 1181 ДС
    BNW1 .check_initial_exponent ; 1183 УП0
    ADDI $80                  ; 1185 +С
    ST B2                     ; 1187 ↑В

.consume_sign:
    CALL echo_translation_character ; 1188 ПВ
    CALL fetch_translation_character ; 118A ПВ

.check_initial_exponent:
    ADD BF                    ; 118C +В
    XORI exponent_marker      ; 118D ДС
    BNW1 scan_decimal_point   ; 118F УП0
    CALL echo_translation_character ; 1191 ПВ
    DISPATCH $12              ; 1193 ПК
    .byte lo(report_initial_exponent) ; 1195 dispatch offset · input-e

; observed · A dot sets BD to $FF before consuming the next character. Decimal digits enter the packing loop.
scan_decimal_point:
    ADD source_character      ; 1196 +В
    XORI decimal_point        ; 1197 ДС
    BNW1 .decode_next_digit   ; 1199 УП0
    SUBK 1                    ; 119B −К
    ST BD                     ; 119C ↑В
    CALL echo_translation_character ; 119D ПВ
    CALL fetch_translation_character ; 119F ПВ

.decode_next_digit:
    ADD source_character      ; 11A1 +В
    BANK                      ; 11A2 УСП
    CALL decode_digit         ; 11A3 ПВ
    BW2 .mark_digit_seen      ; 11A5 УП2
    ADD BD                    ; 11A7 +В
    ADDK 1                    ; 11A8 +К
    BNW1 .finish_mantissa     ; 11A9 УП0
    SUB.L A7                  ; 11AB −МА
    BNW1 .finish_mantissa     ; 11AC УП0
    CALL echo_translation_character ; 11AE ПВ
    DISPATCH $12              ; 11B0 ПК
    .byte lo(report_number_scan_error) ; 11B2 dispatch offset from $11B0

.mark_digit_seen:
    ADDK 1                    ; 11B3 +К
    ST.L A7                   ; 11B4 ↑МА

.check_significance:
    CALL echo_translation_character ; 11B5 ПВ
    SUB.H A6                  ; 11B7 −СА
    BNW1 .check_digit_capacity ; 11B8 УП0
    ADD source_character      ; 11BA +В
    XORI digit_zero           ; 11BB ДС
    BW1 .adjust_decimal_scale ; 11BD УП1
    ADDK 1                    ; 11BF +К
    ST.H A6                   ; 11C0 ↑СА

.check_digit_capacity:
    SUB.L A6                  ; 11C1 −МА
    BNW1 .pack_mantissa_digit ; 11C2 УП0
    ADD BD                    ; 11C4 +В
    ADDK 1                    ; 11C5 +К
    BW1 .fetch_next_digit     ; 11C6 УП1
    ADDK 1                    ; 11C8 +К
    ST BD                     ; 11C9 ↑В

.adjust_decimal_scale:
    ADD BD                    ; 11CA +В
    ADD BB                    ; 11CB +В
    ST BB                     ; 11CC ↑В

.fetch_next_digit:
    CALL fetch_translation_character ; 11CD ПВ
    ADD source_character      ; 11CF +В
    BANK                      ; 11D0 УСП
    CALL decode_digit         ; 11D1 ПВ
    BW2 .check_significance   ; 11D3 УП2

.finish_mantissa:
    DISPATCH $12              ; 11D5 ПК
    .byte lo(scan_exponent_marker) ; 11D7 dispatch offset

.pack_mantissa_digit:
    ADD BB                    ; 11D8 +В
    ADDK.ST 1                 ; 11D9 +К↑
    ADD [digit_cursor]        ; 11DA +Я
    ST A0                     ; 11DC ↑А
    ADD A0                    ; 11DD +А
    ADDI $80                  ; 11DE +С
    ST A1                     ; 11E0 ↑А
    BW2 .write_high_digit     ; 11E1 УП2
    ADD source_character      ; 11E3 +В
    ADDI $D0                  ; 11E4 +С
    ST.L [A0]                 ; 11E6 ↑М(А)
    ADD A1                    ; 11E7 +А
    SUBK 1                    ; 11E8 −К
    ST [digit_cursor]         ; 11E9 ↑Я
    JMP .consume_digit_slot   ; 11EB БП

.write_high_digit:
    ADD source_character      ; 11ED +В
    ADDI $D0                  ; 11EE +С
    ST.H [A1]                 ; 11F0 ↑С(А)
    ADD A1                    ; 11F1 +А
    ST [digit_cursor]         ; 11F2 ↑Я

.consume_digit_slot:
    ADD A6                    ; 11F4 +А
    SUBK.ST 1                 ; 11F5 −К↑
    JMP .adjust_decimal_scale ; 11F6 БП

; Observed from $2CCD. See f-common-integer.
set_precision_and_scan:
    ST [arithmetic_limit]     ; 11F8 ↑Я
    CALL read_typed_field     ; 11FA ПВ
    RET                       ; 11FC ВВ
    .byte $38, $26, $3B       ; 11FD unclassified

; Focus · Character tests · Compare the incoming byte with the translator markers.
.org $1200

; observed · BF contains the first non-digit. E starts the exponent, a dot may resume the mantissa.
scan_exponent_marker:
    ADD source_character      ; 1200 +В
    XORI exponent_marker      ; 1201 ДС
    BW1 scan_exponent_sign    ; 1203 УП1
    ADD BD                    ; 1205 +В
    ADDK 1                    ; 1206 +К
    BW1 finish_numeric_input  ; 1207 УП1
    ADD source_character      ; 1209 +В
    XORI decimal_point        ; 120A ДС
    BNW1 finish_numeric_input ; 120C УП0
    DISPATCH $11              ; 120E ПК
    .byte lo(scan_decimal_point) ; 1210 dispatch offset

finish_numeric_input:
    ADD BE                    ; 1211 +В
    XORI $03                  ; 1212 ДС
    BW1 validate_number_terminator ; 1214 УП1
    BANK                      ; 1216 УСП
    CALL retreat_pointer_two  ; 1217 ПВ
    JMP finalize_decimal_exponent ; 1219 БП

validate_number_terminator:
    CALL echo_translation_character ; 121B ПВ
    CALL check_space_or_exclamation ; 121D ПВ
    BW1 finalize_decimal_exponent ; 121F УП1
    JMP reject_number_terminator ; 1221 БП

reject_missing_exponent_digit:
    ADDK 1                    ; 1223 +К

reject_number_terminator:
    ADDK 1                    ; 1224 +К

; Observed from $11B0. See a-input-error-0.
report_number_scan_error:
    ADDK 1                    ; 1225 +К
; With no leading digit, $1193 sends E here with zero ACC (0107).
report_initial_exponent:
    ADDI $47                  ; 1226 +С
    CALL report_diagnostic    ; 1228 ПВ

report_translation_status:
    ADDI $0A                  ; 122A +С
    CALL select_diagnostic_token ; 122C ПВ
    DISPATCH $11              ; 122E ПК
    .byte lo(read_typed_field.reset_mantissa) ; 1230 dispatch offset from $122E

; observed · Consume E and accept an optional plus or minus before the required decimal digit.
scan_exponent_sign:
    CALL echo_translation_character ; 1231 ПВ
    SUBK 1                    ; 1233 −К
    ST BD                     ; 1234 ↑В
    CALL fetch_translation_character ; 1235 ПВ
    ADD source_character      ; 1237 +В
    XORI plus_sign            ; 1238 ДС
    BW1 consume_exponent_sign ; 123A УП1
    ADD source_character      ; 123C +В
    XORI minus_sign           ; 123D ДС
    BNW1 require_exponent_digit ; 123F УП0
    ADDK 1                    ; 1241 +К
    ST.H A7                   ; 1242 ↑СА

consume_exponent_sign:
    CALL echo_translation_character ; 1243 ПВ
    CALL fetch_translation_character ; 1245 ПВ

require_exponent_digit:
    CALL echo_translation_character ; 1247 ПВ
    ADD source_character      ; 1249 +В
    BANK                      ; 124A УСП
    CALL decode_digit         ; 124B ПВ
    BW2 .accumulate_first_digit ; 124D УП2
    JMP reject_missing_exponent_digit ; 124F БП

.accumulate_first_digit:
    ADD literal_exponent      ; 1251 +В
    ADD source_character      ; 1252 +В
    ADDI $D0                  ; 1253 +С
    ST literal_exponent       ; 1255 ↑В
    CALL fetch_translation_character ; 1256 ПВ
    ADD source_character      ; 1258 +В
    BANK                      ; 1259 УСП
    CALL decode_digit         ; 125A ПВ
    BW2 .append_second_digit  ; 125C УП2
    JMP finish_numeric_input  ; 125E БП

.append_second_digit:
    CALL echo_translation_character ; 1260 ПВ
    ADD literal_exponent      ; 1262 +В
    ADD literal_exponent      ; 1263 +В
    ST literal_exponent       ; 1264 ↑В
    ADD literal_exponent      ; 1265 +В
    ADD literal_exponent      ; 1266 +В
    ADD literal_exponent      ; 1267 +В
    ADD literal_exponent      ; 1268 +В
    ADD literal_exponent      ; 1269 +В
    ADD source_character      ; 126A +В
    ADDI $D0                  ; 126B +С
    ST literal_exponent       ; 126D ↑В
    ADD BE                    ; 126E +В
    XORI $03                  ; 126F ДС
    BNW1 finalize_decimal_exponent ; 1271 УП0
    CALL fetch_translation_character ; 1273 ПВ
    JMP validate_number_terminator ; 1275 БП

; observed · Zero significand takes $12A3. Otherwise combine the signed exponent in BC with decimal adjustment BB.
finalize_decimal_exponent:
    SUB.H A6                  ; 1277 −СА
    BW1 normalize_zero_literal ; 1278 УП1
    ADD.H A7                  ; 127A +СА
    SUBK 1                    ; 127B −К
    BNW1 .add_decimal_scale   ; 127C УП0
    SUB literal_exponent      ; 127E −В
    ST literal_exponent       ; 127F ↑В

.add_decimal_scale:
    ADD BB                    ; 1280 +В
    ADD literal_exponent      ; 1281 +В
    SUBK.ST 1                 ; 1282 −К↑
    ADD BD                    ; 1283 +В
    XORI $01                  ; 1284 ДС
    BW1 report_exponent_error ; 1286 УП1
    ADD literal_exponent      ; 1288 +В
    ANDI $C0                  ; 1289 ∧
    XORI $40                  ; 128B ДС
    BW1 bias_diagnostic_by_one ; 128D УП1
    ADD literal_exponent      ; 128F +В
    ANDI $C0                  ; 1290 ∧
    XORI $80                  ; 1292 ДС
    BW1 bias_diagnostic_by_twelve ; 1294 УП1
    SUB BD                    ; 1296 −В
    BW2 .merge_exponent_field ; 1297 УП2
    ADDI $10                  ; 1299 +С

.merge_exponent_field:
    ST [translator_right]     ; 129B ↑Я
    ADD BC                    ; 129D +В
    ANDI magnitude_mask       ; 129E ∧
    ADD B2                    ; 12A0 +В
    ST B2                     ; 12A1 ↑В

; observed · Shared return in the translation loop
finish_translation_step:
    RET                       ; 12A2 ВВ

normalize_zero_literal:
    CALL clear_digits_and_set_exponent ; 12A3 ПВ
    ST [translator_right]     ; 12A5 ↑Я
    JMP finish_translation_step ; 12A7 БП

; From ACC zero these entries reach the shared $4B addition with 12, 1 or 0. No recorded caller here.
bias_diagnostic_by_twelve:
    ADDI $0B                  ; 12A9 +С

bias_diagnostic_by_one:
    ADDK 1                    ; 12AB +К

report_exponent_error:
    ADDI $4B                  ; 12AC +С
    BANK                      ; 12AE УСП
    CALL report_diagnostic_across_banks ; 12AF ПВ
    ADD BE                    ; 12B1 +В
    XORI $03                  ; 12B2 ДС
    BW1 report_translation_status ; 12B4 УП1
    RET                       ; 12B6 ВВ

select_high_digit:
    PAGE                      ; 12B7 УСМ
    ADDK 1                    ; 12B8 +К
    JMP unpack_high_digit     ; 12B9 БП

emit_space:
    ADDI $20                  ; 12BB +С
    CALL output_control_or_character ; 12BD ПВ
    RET                       ; 12BF ВВ

; observed · Save B0 and check $31 and $45 before selecting the printer
; Contract · Stage the character in B0. State four performs an additional position check before output.
gate_printer_character:
    ST B0                     ; 12C0 ↑В
    ADD [interpreter_state]   ; 12C1 +Я
    XORI $04                  ; 12C3 ДС
    BNW1 .emit_gated_byte     ; 12C5 УП0
    SUB A1                    ; 12C7 −А
    BW1 .emit_gated_byte      ; 12C8 УП1
    ADD [device_code]         ; 12CA +Я
    XORI $06                  ; 12CC ДС
    BNW1 .emit_gated_byte     ; 12CE УП0
    ADD B0                    ; 12D0 +В
    CALL select_printer       ; 12D1 ПВ
    RET                       ; 12D3 ВВ

.emit_gated_byte:
    ADD B0                    ; 12D4 +В
    CALL emit_encoded_character ; 12D5 ПВ
    RET                       ; 12D7 ВВ

; Contract · ACC zero. With BD.low zero select page zero, set BD to one and read the high half at A4. Otherwise read the low half, decrement A4 modulo 256 and clear BD twice. Return through $12FD after sending the nibble plus $30 via $12C0. Pair zero can be followed by $FF.
emit_packed_digit:
    SUB digit_half            ; 12D8 −В
    BW1 select_high_digit     ; 12D9 УП1
    ADD.L [digit_pair_index]  ; 12DB +М(А)
    ST B0                     ; 12DC ↑В
    ADD digit_pair_index      ; 12DD +А
    SUBK.ST 1                 ; 12DE −К↑
    ST digit_half             ; 12DF ↑В
    ST digit_half             ; 12E0 ↑В
    ADD B0                    ; 12E1 +В
    JMP emit_decimal_digit    ; 12E2 БП

; Contract · Save the repetition count in BB and select a space for the common repeat loop.
repeat_spaces:
    ST BB                     ; 12E4 ↑В
    JMP select_space          ; 12E5 БП

; Contract · ACC is the repeat count, including zero. Set BC to $24 and count BB down to zero, routing one currency sign through $12F0 per iteration. $12E4 skips the bias of four and emits spaces instead.
repeat_currency_sign:
    ST BB                     ; 12E7 ↑В
    ADDK 4                    ; 12E8 +К

select_space:
    ADDI $20                  ; 12E9 +С

repeat_output_byte:
    ST BC                     ; 12EB ↑В

.emit_remaining_copies:
    SUB BB                    ; 12EC −В
    BW2 .done                 ; 12ED УП2
    ADD BC                    ; 12EF +В
    CALL gate_printer_character ; 12F0 ПВ
    ADD BB                    ; 12F2 +В
    SUBK.ST 1                 ; 12F3 −К↑
    JMP .emit_remaining_copies ; 12F4 БП

.done:
    RET                       ; 12F6 ВВ

unpack_high_digit:
    ST digit_half             ; 12F7 ↑В
    ADD.H [digit_pair_index]  ; 12F8 +С(А)

; observed · Add the character code for zero to the digit in ACC and pass it to the printer gate.
emit_decimal_digit:
    ADDI digit_zero           ; 12F9 +С
    CALL gate_printer_character ; 12FB ПВ
    RET                       ; 12FD ВВ
    .byte $26, $3B            ; 12FE unclassified

; Focus · Number display · Convert a packed value to a typed field and restore the original after rounding.
.org $1300

; Contract · Start with ACC zero. W1 set and ACC zero when the point belongs
;   before the first digit (A0 zero or negative). Otherwise return A0.
test_point_before_digits:
    ADD point_distance        ; 1300 +А
    ANDI sign_bit             ; 1301 ∧
    XORI $80                  ; 1303 ДС
    BNW1 .check_zero          ; 1305 УП0
    RET                       ; 1307 ВВ

.check_zero:
    ADD point_distance        ; 1308 +А
    XORI $00                  ; 1309 ДС
    RET                       ; 130B ВВ

; Contract · If A3 is one send a minus through $12C0. BA counts
;   digit positions. If they cover precision, A2 receives the available
;   digits. A shorter field sends A0 in A6 and BA in ACC to $13F2.
sign_and_precision:
    SUB needs_minus           ; 130C −А
    BW1 .use_precision        ; 130D УП1
    ADDI $2D                  ; 130F +С
    CALL gate_printer_character ; 1311 ПВ

.use_precision:
    ADD [precision_digits]    ; 1313 +Я
    SUBK 1                    ; 1315 −К
    SUB digits_to_emit        ; 1316 −В
    BW2 .round                ; 1317 УП2
    ADD [precision_digits]    ; 1319 +Я
    ST available_digits       ; 131B ↑А
    RET                       ; 131C ВВ

.round:
    ADD point_distance        ; 131D +А
    ST A6                     ; 131E ↑А
    ADD digits_to_emit        ; 131F +В
    JMP save_offset_and_round ; 1320 БП

; Contract · ACC zero. Nonzero $3C selects the Boolean in $42. Emit TRUE for a nonzero byte or FALSE for zero. Otherwise load A5 from $3D for numeric formatting.
write_typed_field:
    ADD [boolean_field]       ; 1322 +Я
    XORI $00                  ; 1324 ДС
    BW1 .read_numeric_type    ; 1326 УП1
; Zero borrows at $132A, so it adds two to $E8. With a nonzero
; value the branch skips that increment and sends $E8 unchanged.
    ADD [boolean_value]       ; 1328 +Я
    SUBK 1                    ; 132A −К
    BW2 .emit_biased_character ; 132B УП2
    ADDK 2                    ; 132D +К

.emit_biased_character:
    ADDI true_token           ; 132E +С
    CALL emit_encoded_character ; 1330 ПВ
    RET                       ; 1332 ВВ

.read_numeric_type:
    ADD [real_field]          ; 1333 +Я

; Contract · $1333 supplies the type. $33AC and $33B7 enter here
;   with ACC zero for a subscript. A5 zero requests integer digits.
;   A1 zero omits the width check. Otherwise E requires seven columns
;   and F three. Signs count later. Both short paths send A2 marks.
;   Digit pairs occupy page zero $00…07. Real output backs them up at
;   $10…17 and B2 at $65. Treat A0…A7, B0, BA…BD and flags as scratch.
;   Calls to $12C0 send characters. Integer and short paths RET at
;   $135A or $1378. Prepared real fields restore B2 and RET at $148C.
format_numeric_field:
    ST field_is_real          ; 1335 ↑А
    ADD B2                    ; 1336 +В
    ST A0                     ; 1337 ↑А
    ADD [runtime_mode]        ; 1338 +Я
    ST field_mode             ; 133A ↑А
    ADD [field_width]         ; 133B +Я
    ST field_columns          ; 133D ↑А
    SUB field_mode            ; 133E −А
    BW2 classify_numeric_field ; 133F УП2
    SUB field_is_real         ; 1341 −А
    BW2 classify_numeric_field ; 1342 УП2
    ADD [exponent_format]     ; 1344 +Я
    SUBK 1                    ; 1346 −К
    BNW1 .test_fixed_minimum  ; 1347 УП0
    ADDI e_fixed_columns      ; 1349 +С
    SUB field_columns         ; 134B −А
    BW2 repeat_currency_marker ; 134C УП2 · 6 ≥ width, including E6.1

.test_fixed_minimum:
    ADD [exponent_format]     ; 134E +Я
    SUBK 1                    ; 1350 −К
    BW1 classify_numeric_field ; 1351 УП1
    ADD field_columns         ; 1353 +А
    SUBK 3                    ; 1354 −К
    BW2 classify_numeric_field ; 1355 УП2

repeat_currency_marker:
    ADD field_columns         ; 1357 +А

emit_overflow_markers:
    CALL repeat_currency_sign ; 1358 ПВ

; Contract · Short or integer exit. Return after sending the last character.
return_after_field:
    RET                       ; 135A ВВ

; Entry · B2 = $40 with zero leading pair prints zero. A nonzero
;   leading pair with that header is a scale of −64. For a real value
;   split off the sign and extend bit six, then advance by one to get
;   the point distance. An integer with a negative scale prints zero.
classify_numeric_field:
    CALL check_zero_exponent  ; 135B ПВ
    BW1 .check_leading_field  ; 135D УП1
    ADD A0                    ; 135F +А
    ANDI $40                  ; 1360 ∧
    BW1 .test_sign            ; 1362 УП1
    ADD field_is_real         ; 1364 +А
    SUBK 1                    ; 1365 −К
    BW2 .test_sign            ; 1366 УП2

.check_leading_field:
    SUB field_is_real         ; 1368 −А
    BW2 .check_padding        ; 1369 УП2
    SUB field_mode            ; 136B −А
    BW2 .emit_leading_zero    ; 136C УП2
    ADD field_columns         ; 136E +А
    SUBK 3                    ; 136F −К
    CALL repeat_spaces        ; 1370 ПВ

.emit_leading_zero:
    CALL emit_zero_before_point ; 1372 ПВ

.emit_zero:
    ADDI $30                  ; 1374 +С
    CALL gate_printer_character ; 1376 ПВ
    RET                       ; 1378 ВВ

.check_padding:
; The zero integer needs one column. Unformatted mode skips padding.
; For I8 the field width in A2 requests seven spaces and a single 0.
    SUB field_mode            ; 1379 −А
    BW2 .emit_zero            ; 137A УП2
    ADD field_columns         ; 137C +А
    SUBK 1                    ; 137D −К
    CALL repeat_spaces        ; 137E ПВ
    JMP .emit_zero            ; 1380 БП

.test_sign:
    ADD A0                    ; 1382 +А
    ANDI sign_bit             ; 1383 ∧
    BW1 .split_sign           ; 1385 УП1
    ADDK 1                    ; 1387 +К

.split_sign:
    ST needs_minus            ; 1388 ↑А
    ADD A0                    ; 1389 +А
    ANDI magnitude_mask       ; 138A ∧
    ST A0                     ; 138C ↑А
    ADD A0                    ; 138D +А
    ANDI $40                  ; 138E ∧
    BW1 .count_integer_digits ; 1390 УП1
    ADD A0                    ; 1392 +А
    ORI sign_bit              ; 1393 ∨
    ST A0                     ; 1395 ↑А

.count_integer_digits:
    ADD A0                    ; 1396 +А
    ADDK.ST 1                 ; 1397 +К↑
    SUB field_mode            ; 1398 −А
    BW2 .check_precision_limit ; 1399 УП2
    ADD [exponent_format]     ; 139B +Я
    SUBK 1                    ; 139D −К
    BNW1 .check_width         ; 139E УП0
    ADD field_is_real         ; 13A0 +А
    SUBK 1                    ; 13A1 −К
; E is still selected after loading the second I in 2E9.1. But
; $2CFA has replaced $3D with zero, so the width test is for an integer.
    BW2 .check_precision_limit ; 13A2 УП2 · take only for a real field

.check_width:
    SUB field_is_real         ; 13A4 −А
    BW2 .count_columns        ; 13A5 УП2
    SUBK 1                    ; 13A7 −К

.count_columns:
    ADD field_columns         ; 13A8 +А
    SUB needs_minus           ; 13A9 −А
    SUB point_distance        ; 13AA −А
    BW2 .check_precision_limit ; 13AB УП2
    ADD.H point_distance      ; 13AD +СА
    ADDK 4                    ; 13AE +К
    BNW1 repeat_currency_marker ; 13AF УП0

.check_precision_limit:
    ADD field_is_real         ; 13B1 +А
    SUBK 1                    ; 13B2 −К
    BW2 prepare_number_output ; 13B3 УП2
    ADD [precision_digits]    ; 13B5 +Я
    SUB point_distance        ; 13B7 −А
    BW2 check_field_padding   ; 13B8 УП2
; The integer part needs more digits than were retained. Count
; markers by precision here. I8 with 12345678.0 prints six.
    ADD [precision_digits]    ; 13BA +Я
    JMP emit_overflow_markers ; 13BC БП

; Entry · A0 gives the integer digits. Reserve one column for a
;   minus if A3 is one. Pad only in a formatted field. Start at the high
;   digit of pair seven and stop when A0 reaches zero.
check_field_padding:
    SUB field_mode            ; 13BE −А
    BW2 .emit_minus_if_needed ; 13BF УП2
    ADD field_columns         ; 13C1 +А
    SUB needs_minus           ; 13C2 −А
    SUB point_distance        ; 13C3 −А
    CALL repeat_spaces        ; 13C4 ПВ

.emit_minus_if_needed:
    SUB needs_minus           ; 13C6 −А
    BW1 .start_digit_output   ; 13C7 УП1
    ADDI $2D                  ; 13C9 +С
    CALL gate_printer_character ; 13CB ПВ

.start_digit_output:
    ADDI $07                  ; 13CD +С
    ST digit_pair_index       ; 13CF ↑А
    ST digit_half             ; 13D0 ↑В

.check_field_limit:
    SUB point_distance        ; 13D1 −А
    BW2 return_after_field    ; 13D2 УП2
    CALL emit_packed_digit    ; 13D4 ПВ
    ADD point_distance        ; 13D6 +А
    SUBK.ST 1                 ; 13D7 −К↑
    JMP .check_field_limit    ; 13D8 БП

; Entry · ACC zero. Save all eight pairs before rounding.
;   Copy through П9 to page zero $10…17, then save B2 separately.
;   The dispatch enters $1406 without another return word.
prepare_number_output:
    ST A6                     ; 13DA ↑А
    ADDI $10                  ; 13DB +С
    ST A7                     ; 13DD ↑А
    BANK                      ; 13DE УСП
    CALL copy_eight_byte_group ; 13DF ПВ
    ADD B2                    ; 13E1 +В
    ST [saved_output_b2]      ; 13E2 ↑Я
    DISPATCH $14              ; 13E4 ПК
    .byte lo(choose_real_notation) ; 13E6 dispatch offset

emit_zero_before_point:
    ADDI $30                  ; 13E7 +С
    CALL gate_printer_character ; 13E9 ПВ

emit_decimal_point:
    ADDI $2E                  ; 13EB +С
    CALL gate_printer_character ; 13ED ПВ
    ADDK 1                    ; 13EF +К
    ST point_written          ; 13F0 ↑А
    RET                       ; 13F1 ВВ

; Entry · Round to BA digits. A7 saves the count. Add one to the
;   saved point distance if B2 changed parity. With BA zero $0962 can
;   clear the group to B2 = $40. Thus $C1 → $40 changes the printed
;   exponent even though there are no digits after the point.
save_offset_and_round:
    ST A7                     ; 13F2 ↑А
    ADD digits_to_emit        ; 13F3 +В
    CALL check_rounding_digit ; 13F4 ПВ
    ADD [saved_output_b2]     ; 13F6 +Я
    ADD B2                    ; 13F8 +В
    ANDI $01                  ; 13F9 ∧
    ADD A6                    ; 13FB +А
    ST point_distance         ; 13FC ↑А
    ADD A7                    ; 13FD +А
    ST available_digits       ; 13FE ↑А
    RET                       ; 13FF ВВ

; Focus · Formatting · Account for sign, point and exponent before choosing how many digits to print.
.org $1400

repeat_zero_digits:
    ST BB                     ; 1400 ↑В
    ADDI $30                  ; 1401 +С
    CALL repeat_output_byte   ; 1403 ПВ
    RET                       ; 1405 ВВ

; Dispatch $13E4 index $00
; Contract · $13E4 selects this entry with ACC zero. A1 zero uses
;   the interpreter state. For E allow six positions for 0. and E±dd.
;   A negative value needs a seventh. Excess columns become spaces.
;   In E7.1 with a minus there is no room for even one digit.
;   For F the point is placed by counting down the signed scale in A0.
choose_real_notation:
    SUB field_mode            ; 1406 −А
    BW2 .unformatted          ; 1407 УП2
    ADD [exponent_format]     ; 1409 +Я
    SUBK 1                    ; 140B −К
    BNW1 .size_fixed_field    ; 140C УП0
    ADDI e_fixed_columns      ; 140E +С
    ADD needs_minus           ; 1410 +А
    ADD [fraction_places]     ; 1411 +Я
    ST B0                     ; 1413 ↑В
    ADD field_columns         ; 1414 +А
    SUB B0                    ; 1415 −В
    ST B0                     ; 1416 ↑В
    BW2 .pad_output_field     ; 1417 УП2
    ADD field_columns         ; 1419 +А
    SUB needs_minus           ; 141A −А
    SUBK 3                    ; 141B −К
    SUBK 3                    ; 141C −К
    ST digits_to_emit         ; 141D ↑В
    JMP .begin_e              ; 141E БП

.pad_output_field:
    ADD B0                    ; 1420 +В
    CALL repeat_spaces        ; 1421 ПВ
    ADD [fraction_places]     ; 1423 +Я
    ST digits_to_emit         ; 1425 ↑В

.begin_e:
    CALL sign_and_precision   ; 1426 ПВ

.emit_zero:
    CALL emit_zero_before_point ; 1428 ПВ
    ADD digits_to_emit        ; 142A +В
    XORI $00                  ; 142B ДС
    BW1 .decide_exponent      ; 142D УП1

.start_digit_output:
    ADDI $07                  ; 142F +С
    ST digit_pair_index       ; 1431 ↑А
    ST digit_half             ; 1432 ↑В

.next_digit:
    CALL emit_packed_digit    ; 1433 ПВ · F can arrive with both counts zero
    ADD point_written         ; 1435 +А
    SUBK 1                    ; 1436 −К
    BW1 .count_digits         ; 1437 УП1
    ADD point_distance        ; 1439 +А
    SUBK.ST 1                 ; 143A −К↑
    ADD point_distance        ; 143B +А
    SUBK 1                    ; 143C −К
    BW2 .count_digits         ; 143D УП2
    CALL emit_decimal_point   ; 143F ПВ

.count_digits:
    ADD digits_to_emit        ; 1441 +В · post-decrement, zero takes 256 passes
    SUBK.ST 1                 ; 1442 −К↑
    ADD available_digits      ; 1443 +А
    SUBK.ST 1                 ; 1444 −К↑
    ADD digits_to_emit        ; 1445 +В
    XORI $00                  ; 1446 ДС
    BW1 .decide_exponent      ; 1448 УП1
    ADD available_digits      ; 144A +А
    SUBK 1                    ; 144B −К
    BW2 .next_digit           ; 144C УП2
    ADD digits_to_emit        ; 144E +В
; All available digits have gone to the device. Pad the remaining
; positions with zeros. If the point has not appeared, subtract this
; same count from A0 as a byte. F176.160 with 1.0E6 yields 1 − 161 = $60.
    CALL repeat_zero_digits   ; 144F ПВ
    SUB point_written         ; 1451 −А
    BNW1 .decide_exponent     ; 1452 УП0
    ADD point_distance        ; 1454 +А
    SUB digits_to_emit        ; 1455 −В
    ST point_distance         ; 1456 ↑А

.decide_exponent:
    SUB field_mode            ; 1457 −А
    BW2 .skip_zero_exponent   ; 1458 УП2
    ADD [exponent_format]     ; 145A +Я
    SUBK 1                    ; 145C −К
    BW1 .emit_exponent_marker ; 145D УП1

.skip_zero_exponent:
    SUB point_distance        ; 145F −А
    BW2 .restore_number       ; 1460 УП2

.emit_exponent_marker:
    ADDI $45                  ; 1462 +С
    CALL gate_printer_character ; 1464 ПВ
; This is a high-digit carry, not a sign-bit test. Only $C0…FF
; get a minus and a negation. $BF therefore reaches the packer intact.
    ADD.H A0                  ; 1466 +СА
    ADDK 4                    ; 1467 +К
    BNW1 .positive_sign       ; 1468 УП0
    SUB A0                    ; 146A −А
    ST A0                     ; 146B ↑А
    ADDI $2D                  ; 146C +С
    JMP .emit_exponent_sign   ; 146E БП

.positive_sign:
    ADDI $2B                  ; 1470 +С

.emit_exponent_sign:
    CALL gate_printer_character ; 1472 ПВ
    ADD A0                    ; 1474 +А
    ST A2                     ; 1475 ↑А
    CALL pack_exponent_digits ; 1476 ПВ · uses only the low seven bits
; No decimal range check. $A0 becomes the two characters :0.
    ADD.H A2                  ; 1478 +СА
    ADDI $30                  ; 1479 +С
    CALL gate_printer_character ; 147B ПВ
    ADD.L A2                  ; 147D +МА
    ADDI $30                  ; 147E +С
    CALL gate_printer_character ; 1480 ПВ

.restore_number:
    ADDI $10                  ; 1482 +С
    ST A6                     ; 1484 ↑А
    ST A7                     ; 1485 ↑А
    BANK                      ; 1486 УСП
    CALL copy_eight_byte_group ; 1487 ПВ
    ADD [saved_output_b2]     ; 1489 +Я
    ST B2                     ; 148B ↑В
    RET                       ; 148C ВВ

.unformatted:
    ADD [interpreter_state]   ; 148D +Я
    XORI $04                  ; 148F ДС
    BW1 .use_precision        ; 1491 УП1
    ADDK 3                    ; 1493 +К
    JMP .set_unformatted_digits ; 1494 БП

.use_precision:
    ADD [precision_digits]    ; 1496 +Я

.set_unformatted_digits:
    ST digits_to_emit         ; 1498 ↑В
    CALL sign_and_precision   ; 1499 ПВ
    CALL test_point_before_digits ; 149B ПВ
    BW1 .emit_zero            ; 149D УП1

.expect_point:
    ST point_written          ; 149F ↑А
    JMP .start_digit_output   ; 14A0 БП

.size_fixed_field:
    CALL test_point_before_digits ; 14A2 ПВ
    BW1 .include_extra_column ; 14A4 УП1
    ADD point_distance        ; 14A6 +А
    JMP .add_fraction_and_sign ; 14A7 БП

.include_extra_column:
    ADDK 1                    ; 14A9 +К

.add_fraction_and_sign:
    ADD [fraction_places]     ; 14AA +Я
    ADD needs_minus           ; 14AC +А
    ADDK 1                    ; 14AD +К
    ST BA                     ; 14AE ↑В · 64 + 192 + 1 wraps to 1 in span-192
    ADD field_columns         ; 14AF +А
    SUB BA                    ; 14B0 −В
    BW2 .pad_field            ; 14B1 УП2
; The requested layout is wider than A2. Cap BA at the available
; width before allowing for the sign. See format-wide.
    ADD field_columns         ; 14B3 +А
    ST BA                     ; 14B4 ↑В
    JMP .reserve_sign_dot     ; 14B5 БП

.pad_field:
    ADD field_columns         ; 14B7 +А
    SUB BA                    ; 14B8 −В
    CALL repeat_spaces        ; 14B9 ПВ

.reserve_sign_dot:
    ADD BA                    ; 14BB +В
    SUB needs_minus           ; 14BC −А
    SUBK 1                    ; 14BD −К
    ST digits_to_emit         ; 14BE ↑В · reserving the point now leaves zero
    CALL sign_and_precision   ; 14BF ПВ
    CALL test_point_before_digits ; 14C1 ПВ
    BNW1 .expect_point        ; 14C3 УП0
    CALL emit_zero_before_point ; 14C5 ПВ
    ADD digits_to_emit        ; 14C7 +В
    SUBK.ST 1                 ; 14C8 −К↑
    SUB digits_to_emit        ; 14C9 −В
    BW2 .restore_number       ; 14CA УП2
    SUB point_distance        ; 14CC −А
    SUB digits_to_emit        ; 14CD −В
    BW2 .pad_with_zeros       ; 14CE УП2
    SUB point_distance        ; 14D0 −А
    CALL repeat_zero_digits   ; 14D1 ПВ
    ADD digits_to_emit        ; 14D3 +В
    ADD point_distance        ; 14D4 +А
    ST digits_to_emit         ; 14D5 ↑В
    ST point_distance         ; 14D6 ↑А
    JMP .start_digit_output   ; 14D7 БП

.pad_with_zeros:
; The significant digits are beyond this field. Fill the remaining
; BA positions with zeros and restore the saved exponent at $1489.
    ADD digits_to_emit        ; 14D9 +В
    CALL repeat_zero_digits   ; 14DA ПВ
    JMP .restore_number       ; 14DC БП

; Entry · Wait ACC outer intervals in П10. Clear A5…A7 after saving the count in A4. Each A7 wrap increments A6. Each A6 wrap increments A5. Stop when A4 − A5 cannot supply one. Return with A5 = A4, A6 = A7 = ACC = 0 and both flags clear. Preserve page, A0…A3 and B.
transfer_delay:
    ST A4                     ; 14DE ↑А
    ST A5                     ; 14DF ↑А
    ST A6                     ; 14E0 ↑А
    ST A7                     ; 14E1 ↑А

test_delay_count:
    ADD A4                    ; 14E2 +А
    SUB A5                    ; 14E3 −А
    SUBK 1                    ; 14E4 −К
    BW2 delay_inner           ; 14E5 УП2
    RET                       ; 14E7 ВВ

delay_inner:
    ORI $00                   ; 14E8 ∨
    ORI $00                   ; 14EA ∨
    ADD A7                    ; 14EC +А
    ADDK.ST 1                 ; 14ED +К↑
    BW2 delay_middle          ; 14EE УП2
    JMP delay_inner           ; 14F0 БП

delay_middle:
    ADD A6                    ; 14F2 +А
    ADDK.ST 1                 ; 14F3 +К↑
    BW2 delay_outer           ; 14F4 УП2
    JMP delay_inner           ; 14F6 БП

delay_outer:
    ADD A5                    ; 14F8 +А
    ADDK.ST 1                 ; 14F9 +К↑
    JMP test_delay_count      ; 14FA БП
    .byte $38, $38, $26, $3B  ; 14FC unclassified

; Focus · TAPE and RECORD · From device eight back to the keyboard at $150C.
.org $1500

; Entry · From $161A with device eight selected and ACC zero, clear the retry count. BF = $10 loads. BF = $11 saves. Stay in П10 until $150C dispatches to the keyboard.
route_tape_command:
    ST tape_retries           ; 1500 ↑А
    ADD tape_command          ; 1501 +В
    XORI tape_key             ; 1502 ДС
    BNW1 prepare_record       ; 1504 УП0

; Entry · ACC zero asks for a load. An unsuccessful read can already have replaced RAM. Retry the whole read only if $15B2 returns W1 set.
load_tape_block:
    CALL read_or_verify_block ; 1506 ПВ
    CALL decide_block_retry   ; 1508 ПВ
    BW1 load_tape_block       ; 150A УП1

; Entry · ACC zero indexes $150E. Tail-dispatch to the keyboard even if an earlier read changed the current language or interpreter state.
finish_tape_command:
    DISPATCH $0F              ; 150C ПК
    .byte lo(keyboard_poll)   ; 150E dispatch offset from $150C

; Entry · Rewind if necessary. On W1 set the offline path has already printed 0143. Otherwise test write protection on a fresh $0F input.
prepare_record:
    CALL rewind_if_needed     ; 150F ПВ
    BW1 finish_tape_command   ; 1511 УП1

    ADDI drive_status_command ; 1513 +С
    IO                        ; 1515 Вызов
    XCHG                      ; 1516 Обмен
    ANDI write_protect_mask   ; 1517 ∧
    BW1 start_record_block    ; 1519 УП1

; Entry · The $0F reply has bit four set. Report 0144 before the first write command. Resume keyboard polling without retrying.
report_write_protection:
    ADDI error_write_protected ; 151B +С
    CALL report_diagnostic    ; 151D ПВ
    JMP finish_tape_command   ; 151F БП

; Entry · Send motion four, wait five intervals, clear the page, offset and sum. Send RAM zero with command eight. Send each following byte with nine. Skip $0018…$001F so the A registers can hold the live transfer state.
start_record_block:
    ADDK 4                    ; 1521 +К
    CALL send_tape_motion     ; 1522 ПВ
    ADDI $05                  ; 1524 +С
    CALL transfer_delay       ; 1526 ПВ
    ST block_page             ; 1528 ↑А
    ST block_offset           ; 1529 ↑А
    ST block_sum              ; 152A ↑А
    ADD [first_record_byte]   ; 152B +Я
    ST transfer_byte          ; 152D ↑А
    CALL update_transfer_sum  ; 152E ПВ
    ADD transfer_byte         ; 1530 +А
    XCHG                      ; 1531 Обмен
    ST B0                     ; 1532 ↑В
    ADDI first_write_command  ; 1533 +С
    IO                        ; 1535 Вызов
    CALL poll_transfer_status ; 1536 ПВ

; Entry · W1 from $155B stops the write on failure. Otherwise page $10 selects the checksum. For pages $00…$0F set PAGE before reading through A7, then add the byte to A5 and advance.
check_record_progress:
    BW1 finish_tape_command   ; 1538 УП1
    ADD block_page            ; 153A +А
    XORI block_page_limit     ; 153B ДС
    BW1 send_record_sum       ; 153D УП1
    ADD block_page            ; 153F +А
    PAGE                      ; 1540 УСМ
    ADD [block_offset]        ; 1541 +(А)
    ST transfer_byte          ; 1542 ↑А
    CALL update_transfer_sum  ; 1543 ПВ
    ADD transfer_byte         ; 1545 +А
    CALL send_next_record_byte ; 1546 ПВ
    JMP check_record_progress ; 1548 БП

; Entry · Send A5 modulo 256 with nine. The return goes to $154D instead of the payload test via $1548. A write failure can leave the CRT selected.
send_record_sum:
    ADD block_sum             ; 154A +А
    CALL send_next_record_byte ; 154B ПВ

; Entry · ACC zero on success or 0143. Ignore both carries. Wait one interval, send motion zero to the selected device and attempt verification with A2 = 1. On W1 set after the retry decision restart RECORD at $150F.
verify_after_checksum:
    ADDK 1                    ; 154D +К · overwrite W1 and W2 even on failure
    CALL transfer_delay       ; 154E ПВ
    CALL send_tape_motion     ; 1550 ПВ · device eight on success, five after 0143
    ADDK 1                    ; 1552 +К · ignore stop reply and IO flags
    CALL read_or_verify_block ; 1553 ПВ
    CALL decide_block_retry   ; 1555 ПВ
    BW1 prepare_record        ; 1557 УП1
    JMP finish_tape_command   ; 1559 БП

; Entry · Device eight selected. Save the initiating reply in B0. Test readiness with $0F before each command four. Busy loops with ACC zero, changing B0 at $0020. Return ACC zero, W1 clear on completion with the data still in IN. W1 set reports a fault. Clobber A1 and, if offline, A3. Compare П7 $3285 and $32B2.
poll_transfer_status:
    ST B0                     ; 155B ↑В
    CALL test_drive_ready     ; 155C ПВ
    BW1 return_transfer_status ; 155E УП1
    ADDK 4                    ; 1560 +К
    IO                        ; 1561 Вызов
    ANDI request_status_mask  ; 1562 ∧
    DISPATCH $15              ; 1564 ПК
    .byte lo(report_tape_timeout) ; 1566 status zero
    .byte lo(poll_transfer_status) ; 1567 busy
    .byte lo(complete_block_request) ; 1568 complete
    .byte lo(fail_block_request) ; 1569 framing fault

; Entry · In p12-interface the seventh request gets no reply. $1562 replaces the IO flags. The zero slot reports 0143 and then falls through with A3 set.
report_tape_timeout:
    CALL report_tape_offline  ; 156A ПВ

; Entry · Set both flags by subtracting one from one. Return ACC zero. The caller tests W1 after a fault, mismatch or retry request.
fail_block_request:
    ADDK 1                    ; 156C +К
    SUBK 1                    ; 156D −К
    RET                       ; 156E ВВ

; Entry · From the completion slot or after the final diagnostic, add zero to zero. Both carries clear, so the caller continues or finishes without retrying.
complete_block_request:
    ADDI $00                  ; 156F +С
return_transfer_status:
    RET                       ; 1571 ВВ

; Entry · Save ACC in A2. Zero loads, one verifies. The caller supplies the device. After rewind, play forward, delay twice and request the separator with $0C. W1 set after any poll returns failure. Otherwise read the payload and checksum with $0D. Use A1 and A3…A7, B0 and PAGE. Return ACC zero, W1 clear only on success.
read_or_verify_block:
    ST verify_only            ; 1572 ↑А
    CALL rewind_if_needed     ; 1573 ПВ
    BW1 return_block_result   ; 1575 УП1

    ADDI play_forward         ; 1577 +С
    CALL send_tape_motion     ; 1579 ПВ
    ADDK 2                    ; 157B +К
    CALL transfer_delay       ; 157C ПВ
    ADDI read_separator_command ; 157E +С
    IO                        ; 1580 Вызов
    CALL poll_transfer_status ; 1581 ПВ
    BW1 return_block_result   ; 1583 УП1
    ST block_page             ; 1585 ↑А
    ST block_offset           ; 1586 ↑А
    ST block_sum              ; 1587 ↑А

; Entry · XCHG captures IN from the last command four. Page $10 makes A4 the checksum. Otherwise PAGE clears ACC and zero minus A2 sets W1 for LOAD. VERIFY compares instead of storing.
read_transfer_byte:
    ADDI read_byte_command    ; 1588 +С
    IO                        ; 158A Вызов
    CALL poll_transfer_status ; 158B ПВ
    BW1 return_block_result   ; 158D УП1
    XCHG                      ; 158F Обмен
    ST transfer_byte          ; 1590 ↑А
    ADD block_page            ; 1591 +А
    XORI block_page_limit     ; 1592 ДС
    BW1 finish_transfer_block ; 1594 УП1
    ADD block_page            ; 1596 +А
    PAGE                      ; 1597 УСМ
    SUB verify_only           ; 1598 −А
    BW1 store_transfer_byte   ; 1599 УП1

; Subtract one from the wrapped difference. W2 means the full byte differed.
; The short adapter in cassette-record loses its $02 at $0020 before XCHG.
    ADD [block_offset]        ; 159B +(А)
    SUB transfer_byte         ; 159C −А
    SUBK 1                    ; 159D −К
    BW2 fail_block_request    ; 159E УП2

advance_transfer:
    CALL update_transfer_sum  ; 15A0 ПВ
    JMP read_transfer_byte    ; 15A2 БП

store_transfer_byte:
    ADD transfer_byte         ; 15A4 +А
    ST [block_offset]         ; 15A5 ↑(А) · each retry overwrites RAM before the checksum decision at $15AF
    JMP advance_transfer      ; 15A6 БП

; Entry · Stop playback. Subtract the sum in A5 from the received byte in A4 modulo 256. Subtract one. Only equal bytes borrow and reach $15B1 with W1 clear. The third failure calls here once more for cleanup.
finish_transfer_block:
    ADDI stop_playback        ; 15A8 +С
    CALL send_tape_motion     ; 15AA ПВ
    ADD transfer_byte         ; 15AC +А
    SUB block_sum             ; 15AD −А
    SUBK 1                    ; 15AE −К
    BW2 fail_block_request    ; 15AF УП2

return_block_result:
    RET                       ; 15B1 ВВ

; Observed from $1508. See cold-editor-0.
; Entry · From TAPE or RECORD with ACC zero and W1 from the read. Success prints 0022. A3 = 1 means 0143 was already reported. Otherwise retry while A0 is below two. Return W1 set only to request another attempt.
decide_block_retry:
    BW1 check_tape_retry_limit ; 15B2 УП1

; $15AF and $15B2 fall through. Diagnostic $12 + $BD selects END OF FILE.
    ADDI $12                  ; 15B4 +С
    CALL select_diagnostic_token ; 15B6 ПВ
    JMP complete_block_request ; 15B8 БП

; Entry · Zero minus A3 borrows for the offline flag and ends the command. With A3 clear compare A0 against two before incrementing it.
check_tape_retry_limit:
    SUB tape_offline          ; 15BA −А
    BNW1 complete_block_request ; 15BB УП0

; Retry with A0 incremented until the third mismatch (A0 = 2).
    ADD tape_retries          ; 15BD +А
    XORI $02                  ; 15BE ДС
    BW1 report_bad_block      ; 15C0 УП1
    ADD tape_retries          ; 15C2 +А
    ADDK.ST 1                 ; 15C3 +К↑
    JMP fail_block_request    ; 15C4 БП

; Entry · Stop playback, discard the comparison flags, print 0145 and clear W1. No previous stores are rolled back.
report_bad_block:
    CALL finish_transfer_block ; 15C6 ПВ
    ADDI error_bad_block      ; 15C8 +С
    CALL report_diagnostic    ; 15CA ПВ
    JMP complete_block_request ; 15CC БП

; Entry · ACC zero. Add A4 into A5 modulo 256. In pages zero through fifteen only page zero permits zero minus A6 without low borrow. At $0017 set A7 to $1F before incrementing. Carry from $FF increments A6. Return ACC zero with flags from the final increment. Preserve PAGE.
update_transfer_sum:
    SUB block_page            ; 15CE −А
    BNW1 add_transfer_byte    ; 15CF УП0
    ADD block_offset          ; 15D1 +А
    XORI last_before_working_registers ; 15D2 ДС
    BNW1 add_transfer_byte    ; 15D4 УП0
    ADDI last_working_register ; 15D6 +С
    ST block_offset           ; 15D8 ↑А

add_transfer_byte:
    ADD block_sum             ; 15D9 +А
    ADD transfer_byte         ; 15DA +А
    ST block_sum              ; 15DB ↑А
    ADD block_offset          ; 15DC +А
    ADDK.ST 1                 ; 15DD +К↑
    BW2 next_transfer_page    ; 15DE УП2
    RET                       ; 15E0 ВВ

next_transfer_page:
    ADD block_page            ; 15E1 +А
    ADDK.ST 1                 ; 15E2 +К↑
    RET                       ; 15E3 ВВ
    .byte $38, $38, $38, $38  ; 15E4 unclassified
    .byte $38, $38, $38, $0C, $50, $30, $0F, $10 ; 15E8 unclassified

; Contract · ACC zero. Index $15F4 by $31. The first two states resume source input via $25A5. State two goes directly to execution at $290A. Only state three selects a hardware RET. The two DISPATCH instructions to П9 cross banks without saving a return address.
dispatch_interpreter_state:
    ADD [interpreter_state]   ; 15F0 +Я
    DISPATCH $15              ; 15F2 ПК
    .byte lo(resume_source_input) ; 15F4 dispatch offset
    .byte lo(resume_source_input) ; 15F5 dispatch offset from $15F2
    .byte lo(resume_execution_cursor) ; 15F6 dispatch offset
    .byte lo(return_from_keyboard_request) ; 15F7 dispatch offset
    .byte $26                 ; 15F8 unclassified

; Contract · State three selects a hardware RET. Pop the bank and PC without a RAM write. A field call at $1112 resumes at $1114. A TAPE load can set state three while $2295 is on top, giving $2296 on return. In p12-wait-cold the second RET then selects $25A5. State two instead sends DISPLAY to $15FD.
return_from_keyboard_request:
    RET                       ; 15F9 ВВ

; Dispatch $15F2 index $00
; Contract · State zero or one enters with ACC zero. Use $15FC to resume the stored-input test at $25A5.
resume_source_input:
    DISPATCH $25              ; 15FA ПК
    .byte lo(select_source_or_keyboard) ; 15FC dispatch offset

; Dispatch $15F2 index $02
; Contract · State two enters with ACC zero. Read $0A from $15FF and fetch the next byte through pointer two. The execution cursor survived the wait for DISPLAY.
resume_execution_cursor:
    DISPATCH $29              ; 15FD ПК
    .byte lo(fetch_execution_code) ; 15FF dispatch offset
