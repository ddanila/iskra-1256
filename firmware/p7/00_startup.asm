; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Power-on RAM test, initial device settings and the command prompt
; =================================================================

; Focus · Cold start · Follow the first-page clear into device initialization.
.org $0000

; observed · Cold start in circuit boot
power_on:
    ST A0                     ; 0000 ↑А
    SUBK.ST 1                 ; 0001 −К↑
    PAGE                      ; 0002 УСМ

; observed · Walk [A0] until the W2 loop ends
clear_first_page:
    ST [A0]                   ; 0003 ↑(А)
    ADD A0                    ; 0004 +А
    SUBK.ST 1                 ; 0005 −К↑
    BW2 clear_first_page      ; 0006 УП2

; observed · Select page from BD and test via [A1]
probe_ram_page:
    SUBK 1                    ; 0008 −К
    ADD BD                    ; 0009 +В
    PAGE                      ; 000A УСМ
    SUBK 1                    ; 000B −К
    ST [A1]                   ; 000C ↑(А)
    ADD [A1]                  ; 000D +(А)
    ADDK 1                    ; 000E +К
    BW2 record_ram_limit      ; 000F УП2
    ADDI $F0                  ; 0011 +С
    ADD BD                    ; 0013 +В
    ST BD                     ; 0014 ↑В
    JMP probe_ram_page        ; 0015 БП

; observed · Store BD in $50 before initialization
record_ram_limit:
    ADD BD                    ; 0017 +В
    ST [ram_limit]            ; 0018 ↑Я
    CALL save_status_and_load_tail ; 001A ПВ
    BANK                      ; 001C УСП
    CALL save_ba_bc           ; 001D ПВ
    ADDI $08                  ; 001F +С
    ST A0                     ; 0021 ↑А
    ADD A0                    ; 0022 +А
    ST [variable_input_device] ; 0023 ↑Я
    ADD A0                    ; 0025 +А
    ST [function_device]      ; 0026 ↑Я
    BANK                      ; 0028 УСП
    CALL initialize_editor_setting ; 0029 ПВ
    ADD A0                    ; 002B +А
    ST [program_input_setting] ; 002C ↑Я
    ADD A0                    ; 002E +А
    ST [expression_default]   ; 002F ↑Я
    ADDI $40                  ; 0031 +С
    ST [output_limit]         ; 0033 ↑Я
    ADDI $40                  ; 0035 +С
    ST [output_setting]       ; 0037 ↑Я
    ADDI $88                  ; 0039 +С
    ST [variable_output_device] ; 003B ↑Я
    ADDI $88                  ; 003D +С
    ST [program_output_setting] ; 003F ↑Я
    ADDI $05                  ; 0041 +С
    ST [selected_output]      ; 0043 ↑Я
    ADDI $05                  ; 0045 +С
    ST [$65]                  ; 0047 ↑Я
    ADDI $20                  ; 0049 +С
    ST [editor_limit_setting] ; 004B ↑Я
    ADDK 1                    ; 004D +К
    ST [input_default]        ; 004E ↑Я
    ADDK 1                    ; 0050 +К
    ST [statement_default]    ; 0051 ↑Я
    ADDK 1                    ; 0053 +К
    ST [media_setting]        ; 0054 ↑Я
    ADDI $14                  ; 0056 +С
    ST [saved_editor_a6]      ; 0058 ↑Я
    ADDK 3                    ; 005A +К
    ST B1                     ; 005B ↑В
    CALL editor_copy_tail     ; 005C ПВ
    CALL reset_line           ; 005E ПВ

check_for_comma_across_banks:
    BANK                      ; 0060 УСП
    CALL previous_byte_across_banks ; 0061 ПВ
    ADD A5                    ; 0063 +А
    XORI $2C                  ; 0064 ДС
    BW1 dispatch_after_separator ; 0066 УП1
    CALL reset_cursor_for_edit ; 0068 ПВ
    CALL restore_work_position ; 006A ПВ
    BANK                      ; 006C УСП
    CALL end_check            ; 006D ПВ

; observed · Compare the offset then reset the program position
check_statement_cursor:
    CALL compare_cursor_offset ; 006F ПВ
    ADD BF                    ; 0071 +В
    SUBK 1                    ; 0072 −К
    BW2 .reset_statement_scan ; 0073 УП2
    ADDK 2                    ; 0075 +К

.reset_statement_scan:
    ST.H A3                   ; 0076 ↑СА
    CALL initialize_program_cursor ; 0077 ПВ
    CALL initialize_statement_scan ; 0079 ПВ
    CALL set_cursor_at_ram_limit ; 007B ПВ
    CALL compare_and_save_editor_position ; 007D ПВ
    ADD [position_low]        ; 007F +Я
    ST A7                     ; 0081 ↑А
    ADD [position_page]       ; 0082 +Я
    ST BD                     ; 0084 ↑В

clear_line_state:
    ST [line_state]           ; 0085 ↑Я
    CALL load_ef_into_return_stack_cursor ; 0087 ПВ

; observed · Restore the work position and save A7 and BD at $48 and $51
snapshot_work_cursor:
    CALL restore_work_position ; 0089 ПВ
    ADD A7                    ; 008B +А
    ST [cursor_snapshot_low]  ; 008C ↑Я
    ADD BD                    ; 008E +В
    ST [cursor_snapshot_page] ; 008F ↑Я
    RET                       ; 0091 ВВ

; observed · Initialize BD:A7 in the editor
restart_editor_cursor:
    CALL initialize_program_cursor ; 0092 ПВ
    CALL check_pending_lines  ; 0094 ПВ
    CALL blank_editor_and_set_bound ; 0096 ПВ
    CALL compare_line_position ; 0098 ПВ
    ADD [position_low]        ; 009A +Я
    ST BC                     ; 009C ↑В
    ADD [position_page]       ; 009D +Я
    ST BA                     ; 009F ↑В
    ADD A1                    ; 00A0 +А
    ADDK.ST 1                 ; 00A1 +К↑

enter_editor_across_banks:
    BANK                      ; 00A2 УСП
    CALL edit_entry           ; 00A3 ПВ

; observed · Save ACC and BD at $73 and $5F
save_acc_and_cursor_page:
    ST [saved_acc]            ; 00A5 ↑Я
    ADD BD                    ; 00A7 +В
    ST [saved_page]           ; 00A8 ↑Я
    RET                       ; 00AA ВВ

; observed · Restore BD and return the saved accumulator
restore_cursor_page_and_acc:
    ADD [saved_page]          ; 00AB +Я
    ST BD                     ; 00AD ↑В
    ADD [saved_acc]           ; 00AE +Я
    RET                       ; 00B0 ВВ

; observed · Use ram_limit for the ВЫВОД П check. Empty memory takes $00BC
check_stored_program:
    ADD [ram_limit]           ; 00B1 +Я
    ST BD                     ; 00B3 ↑В

; observed · Compare program bounds and test the difference byte at $3A
require_program:
    CALL subtract_bd_from_ba  ; 00B4 ПВ
    ADD [program_difference]  ; 00B6 +Я
    SUBK 1                    ; 00B8 −К
    BW2 .reject_no_program    ; 00B9 УП2
    RET                       ; 00BB ВВ

.reject_no_program:
    CALL report_no_program    ; 00BC ПВ

; inferred · Preserve the sign bit of B3 and add BF plus one
combine_sign_and_bf:
    ADD B3                    ; 00BE +В · p7-1674
    ANDI sign_bit             ; 00BF ∧ · p7-1674
    ADD BF                    ; 00C1 +В · p7-1674
    ADDK 1                    ; 00C2 +К · p7-1674
    ST B3                     ; 00C3 ↑В · p7-1674
    RET                       ; 00C4 ВВ · p7-1674

; observed · Compare BD with page one
test_cursor_page_one:
    ADD BD                    ; 00C5 +В
    XORI $01                  ; 00C6 ДС
    RET                       ; 00C8 ВВ

; observed · Read count minus one into A6 while preserving A1 via B3 and A2/B3 via scratch RAM
; Contract · ACC zero on entry. Returns count minus one in A6 via $205F. Saves A1 in B3 and A2/B3 at $72/$73. Error 23 bypasses the normal return.
read_count_preserving_registers:
    BANK                      ; 00C9 УСП
    CALL save_a2_b3           ; 00CA ПВ
    ADD A1                    ; 00CC +А
    ST B3                     ; 00CD ↑В
    BANK                      ; 00CE УСП
    CALL read_count           ; 00CF ПВ
    ST A6                     ; 00D1 ↑А
    ADD B3                    ; 00D2 +В
    ST A1                     ; 00D3 ↑А
    BANK                      ; 00D4 УСП
    CALL restore_a2_b3        ; 00D5 ПВ
    RET                       ; 00D7 ВВ
    .byte $3F, $3F            ; 00D8 unclassified

; inferred · Call the buffer helper and test the low nibble of A4
test_transfer_mode:
    BANK                      ; 00DA УСП ?
    CALL save_separator_state ; 00DB ПВ ?
    ADD.L A4                  ; 00DD +МА ?
    XORI $01                  ; 00DE ДС ?
    BW1 reject_invalid_tape_statement ; 00E0 УП1 ?
    CALL report_tape_load_overflow ; 00E2 ПВ ?

dispatch_after_separator:
    CALL dispatch_statement_nibble ; 00E4 ПВ · p7-1548
    PAGE                      ; 00E6 УСМ ?
    PAGE                      ; 00E7 УСМ ?

reject_invalid_tape_statement:
    CALL report_invalid_tape_statement ; 00E8 ПВ ?

; observed · Dispatch to the tail pointer initializer
edit_from_tail:
    CALL prepare_tail_prompt  ; 00EA ПВ

; observed · Dispatch to the cursor comparison and prompt
edit_from_cursor:
    CALL compare_before_prompt ; 00EC ПВ

; observed · Enter the editor helper at $0598
edit_via_character_handler:
    CALL check_editor_cursor  ; 00EE ПВ

; observed · Compare the offset through the editor helper
edit_via_offset_test:
    CALL check_cursor_offset  ; 00F0 ПВ

; observed · Enter the previous byte path during the factory editor test
edit_from_previous_byte:
    CALL count_before_cursor_reset ; 00F2 ПВ

; observed · Call both lower bank helpers before returning
finish_editor_dispatch:
    CALL restore_math_registers ; 00F4 ПВ
    CALL restore_line_and_copy_tail ; 00F6 ПВ
    RET                       ; 00F8 ВВ
    .byte $13, $57, $03, $7C, $3B, $00, $00 ; 00F9 unclassified

; Focus · Editor reset · Check the operand selector before returning to input.
.org $0100

; observed · Reset vector in circuit boot
reset_line:
    ADDI $40                  ; 0100 +С
    ST [display_columns]      ; 0102 ↑Я
    ADDI $05                  ; 0104 +С
    ST [output_device]        ; 0106 ↑Я
    ADDK 1                    ; 0108 +К
    ST [selected_input]       ; 0109 ↑Я
    CALL check_editor_flags   ; 010B ПВ
    JMP start_next_numbered_line ; 010D БП

; observed · Test the saved low nibble of the program byte from $3C99
test_operand_selector:
    ADD [operand_selector]    ; 010F +Я
    SUBK 1                    ; 0111 −К
    BW2 .save_work_position   ; 0112 УП2
    ADDI $09                  ; 0114 +С
    SUB B2                    ; 0116 −В
    ST B2                     ; 0117 ↑В

.shifted_bit_set:
    ADDK 1                    ; 0118 +К

.save_shifted_bit:
    ST [startup_flag]         ; 0119 ↑Я
    SUB B2                    ; 011B −В
    BW2 .select_third_input_mode ; 011C УП2
    ADD B2                    ; 011E +В
    SUBK.ST 1                 ; 011F −К↑
    ADD [startup_shift_byte]  ; 0120 +Я
    ADD [startup_shift_byte]  ; 0122 +Я
    ST [startup_shift_byte]   ; 0124 ↑Я
    BW2 .shifted_bit_set      ; 0126 УП2
    JMP .save_shifted_bit     ; 0128 БП · p7-363

.save_work_position:
    CALL save_work_position   ; 012A ПВ ?
    RET                       ; 012C ВВ ?

.select_third_input_mode:
    CALL add_three_to_input_mode ; 012D ПВ

; observed · Save the working cursor and the B8 and A6 editor state
save_editor_position:
    CALL save_work_position   ; 012F ПВ
    ADD B8                    ; 0131 +В
    ST [saved_editor_b8]      ; 0132 ↑Я
    ADD A6                    ; 0134 +А
    ST [saved_editor_a6]      ; 0135 ↑Я
    RET                       ; 0137 ВВ

compare_a5_with_1d:
    ADD A5                    ; 0138 +А
    XORI $1D                  ; 0139 ДС
    BNW1 .done                ; 013B УП0

.match_previous_separator:
    CALL match_previous_separator ; 013D ПВ
    BNW1 .match_previous_separator ; 013F УП0
    CALL previous_program_byte ; 0141 ПВ

.done:
    RET                       ; 0143 ВВ

read_output_limit:
    ADD [output_limit]        ; 0144 +Я
    ST B5                     ; 0146 ↑В
    SUB B5                    ; 0147 −В
    BW2 .check_workspace_setting ; 0148 УП2
    ADD [editor_setting]      ; 014A +Я
    SUBK 1                    ; 014C −К
    ST A0                     ; 014D ↑А
    RET                       ; 014E ВВ

.check_workspace_setting:
    ADD [editor_setting]      ; 014F +Я ?
    ST B5                     ; 0151 ↑В ?
    SUB B5                    ; 0152 −В ?
    BW2 .reject_workspace_overflow ; 0153 УП2 ?
    SUBK 1                    ; 0155 −К ?
    ST A0                     ; 0156 ↑А ?
    RET                       ; 0157 ВВ ?

.reject_workspace_overflow:
    CALL report_workspace_overflow ; 0158 ПВ ?

; observed · Reload B8 and A6 from the saved editor state
restore_editor_position:
    CALL restore_statement_context ; 015A ПВ
    ADD [saved_editor_b8]     ; 015C +Я
    ST B8                     ; 015E ↑В
    ADD [saved_editor_a6]     ; 015F +Я
    ST A6                     ; 0161 ↑А
    RET                       ; 0162 ВВ
    .byte $3F, $3F, $3F, $3F  ; 0163 unclassified

; inferred · Seed the low nibble of A4 before the transfer mode test
set_transfer_mode_one:
    ADDK 1                    ; 0167 +К ?
    ST.L A4                   ; 0168 ↑МА ?
    CALL test_transfer_mode   ; 0169 ПВ ?

; observed · Add one to the bound at $52 and test carry
check_editor_boundary:
    ADD [editor_boundary]     ; 016B +Я
    ADDK 1                    ; 016D +К
    BW2 load_cursor_from_ba_bc ; 016E УП2
    CALL report_numbered_command ; 0170 ПВ ?
    CALL enter_editor_across_banks ; 0172 ПВ ?

; observed · Restore the cursor from BA and BC and save the RAM limit
load_cursor_from_ba_bc:
    ADD A7                    ; 0174 +А
    ST B2                     ; 0175 ↑В
    ADD BC                    ; 0176 +В
    ST A7                     ; 0177 ↑А
    ADD BA                    ; 0178 +В
    ST BD                     ; 0179 ↑В
    ADD [ram_limit]           ; 017A +Я
    ST [cursor_snapshot_page] ; 017C ↑Я
    ST [cursor_snapshot_low]  ; 017E ↑Я
    CALL previous_program_byte ; 0180 ПВ
    ADD.L A5                  ; 0182 +МА
    DISPATCH $00              ; 0183 ПК
    .byte lo(edit_from_tail)  ; 0185 dispatch offset
    .byte lo(edit_from_cursor) ; 0186 dispatch offset
    .byte lo(edit_via_character_handler) ; 0187 dispatch offset
    .byte lo(edit_via_offset_test) ; 0188 dispatch offset
    .byte lo(check_statement_cursor) ; 0189 dispatch offset
    .byte lo(restart_editor_cursor) ; 018A dispatch offset
    .byte lo(edit_from_previous_byte) ; 018B dispatch offset
    .byte $A5                 ; 018C unclassified

; observed · Load the tail pointers then jump to the prompt
prepare_tail_prompt:
    CALL load_tail_pointers   ; 018D ПВ
    CALL initialize_editor_pair_scan ; 018F ПВ
    CALL load_b9_into_a0      ; 0191 ПВ
    JMP enter_prompt          ; 0193 БП

; observed · Negate A5 into $81 and reinitialize the cursor
count_before_cursor_reset:
    CALL previous_program_byte ; 0195 ПВ
    SUB A5                    ; 0197 −А
    ST [editor_counter]       ; 0198 ↑Я
    CALL initialize_program_cursor ; 019A ПВ
    CALL check_pending_lines  ; 019C ПВ
    ADD [position_low]        ; 019E +Я
    ST [saved_bc]             ; 01A0 ↑Я
    ADD [position_page]       ; 01A2 +Я
    ST [saved_ba]             ; 01A4 ↑Я

.use_editor_counter:
    ADD [editor_counter]      ; 01A6 +Я
    ADDK.ST 1                 ; 01A8 +К↑
    BW2 .compare_line_position ; 01A9 УП2
    CALL restore_line_and_compare ; 01AB ПВ ?
    ADD [$3A]                 ; 01AD +Я ?
    SUBK 1                    ; 01AF −К ?
    BW2 .compare_line_position ; 01B0 УП2 ?
    CALL save_program_position ; 01B2 ПВ ?
    JMP .use_editor_counter   ; 01B4 БП ?

.compare_line_position:
    CALL compare_line_position ; 01B6 ПВ
    CALL restore_ba_bc        ; 01B8 ПВ
    JMP enter_prompt          ; 01BA БП

; observed · Compare the cursor offset and fall through to initialization
compare_before_prompt:
    CALL compare_cursor_offset ; 01BC ПВ
    PAGE                      ; 01BE УСМ
    PAGE                      ; 01BF УСМ
    PAGE                      ; 01C0 УСМ

; observed · Reset the program cursor, advance the line number and fall through to the prompt
; Contract · Initializes the cursor and increments the line counter to one. Falls through to enter_prompt.
start_next_numbered_line:
    CALL initialize_program_cursor ; 01C1 ПВ
    CALL increment_line_number ; 01C3 ПВ
    ADD cursor_page           ; 01C5 +В
    ST [line_position_page]   ; 01C6 ↑Я
    ST [line_position_low]    ; 01C8 ↑Я
    CALL compare_line_position ; 01CA ПВ

; observed · Cross banks to the colon prompt via $219A
; Contract · Selects the opposite bank for prompt_continue. No paired return in the corpus.
enter_prompt:
    BANK                      ; 01CC УСП
    CALL prompt_continue      ; 01CD ПВ

; ПРОГР 1 ПЕЧАТЬ repeats here for the second statement in word-print.
repeat_save_program_position:
    CALL save_program_position ; 01CF ПВ
    CALL increment_line_number ; 01D1 ПВ

; observed · $06FB starts the listing here. Temporarily use the selected output and width.
prepare_editor_output:
    ADD [display_columns]     ; 01D3 +Я
    ST [saved_output_setting] ; 01D5 ↑Я
    ADD [output_device]       ; 01D7 +Я
    ST [saved_output_device]  ; 01D9 ↑Я
    ADD [selected_output]     ; 01DB +Я
    ST [output_device]        ; 01DD ↑Я
    ADD [output_setting]      ; 01DF +Я
    ST [display_columns]      ; 01E1 ↑Я
    CALL prepare_and_fill_editor ; 01E3 ПВ
    ADD [saved_output_setting] ; 01E5 +Я
    ST [display_columns]      ; 01E7 ↑Я
    ADD [saved_output_device] ; 01E9 +Я
    ST [output_device]        ; 01EB ↑Я
    CALL restore_line_and_compare ; 01ED ПВ
    ADD [$3A]                 ; 01EF +Я
    SUBK 1                    ; 01F1 −К
    BW2 .increment_line_number ; 01F2 УП2
    JMP repeat_save_program_position ; 01F4 БП

.increment_line_number:
    CALL increment_line_number ; 01F6 ПВ
    JMP enter_prompt          ; 01F8 БП
    .byte $3F, $3F, $31, $16, $EF, $3B ; 01FA unclassified
