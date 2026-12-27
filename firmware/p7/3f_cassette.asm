; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Program image transfers and cassette completion
; ===============================================

; Focus · Program cassette · Follow the image read through the program position update.
.org $3F00

; observed · ВВОД П program transfer
read_program_image:
    ADD [program_input_setting] ; 3F00 +Я
    ST [expression_cell]      ; 3F02 ↑Я
    CALL adjust_statement_flag ; 3F04 ПВ
    CALL media_store_tape_read_setting ; 3F06 ПВ
    BANK                      ; 3F08 УСП
    CALL save_work_position   ; 3F09 ПВ
    ADD A5                    ; 3F0B +А
    XORI $1C                  ; 3F0C ДС
    BNW1 read_load_parameters ; 3F0E УП0
    CALL test_a3_high         ; 3F10 ПВ
    CALL retreat_cursor_by_record ; 3F12 ПВ
    ADDK 1                    ; 3F14 +К
    BNW1 resume_at_workspace_offset ; 3F15 УП0
    CALL restore_media_workspace ; 3F17 ПВ ?

; Static call candidate. Bank selection and return path need a trace.
save_loaded_program_position:
    ADD [position_page]       ; 3F19 +Я ?
    ST BA                     ; 3F1B ↑В ?
    ADD [position_low]        ; 3F1C +Я ?
    ST BC                     ; 3F1E ↑В ?

resume_at_workspace_offset:
    ADD [workspace_offset]    ; 3F1F +Я
    ST A1                     ; 3F21 ↑А

scan_loaded_line:
    BANK                      ; 3F22 УСП
    CALL read_editor_byte     ; 3F23 ПВ
    ADD A5                    ; 3F25 +А
    XORI $17                  ; 3F26 ДС
    BW1 .check_loaded_line_end ; 3F28 УП1
    CALL initialize_grammar_page ; 3F2A ПВ
    ADD A1                    ; 3F2C +А
    SUBK.ST 1                 ; 3F2D −К↑
    ADD A7                    ; 3F2E +А
    ST BC                     ; 3F2F ↑В
    ADD BD                    ; 3F30 +В
    ST BA                     ; 3F31 ↑В
    JMP scan_loaded_line      ; 3F32 БП

.check_loaded_line_end:
    CALL read_last_editor_byte ; 3F34 ПВ
    ADD A5                    ; 3F36 +А
    XORI $1C                  ; 3F37 ДС
    BNW1 advance_tape_input   ; 3F39 УП0
    SUB.H A3                  ; 3F3B −СА
    BNW1 restart_after_tape_input ; 3F3C УП0
    CALL copy_tail            ; 3F3E ПВ ?
    BANK                      ; 3F40 УСП ?
    CALL initialize_statement_scan ; 3F41 ПВ ?
    ADD [saved_prompt_b3]     ; 3F43 +Я ?
    ADDK 1                    ; 3F45 +К ?
    BW2 resume_at_memory_limit ; 3F46 УП2 ?
    JMP resume_after_tape_output ; 3F48 БП ?

resume_at_memory_limit:
    BANK                      ; 3F4A УСП ?
    CALL set_cursor_at_ram_limit ; 3F4B ПВ ?
    CALL loop_body            ; 3F4D ПВ ?

advance_tape_input:
    CALL read_tape_setting    ; 3F4F ПВ
    CALL isolate_output_mode  ; 3F51 ПВ
    SUBK 2                    ; 3F53 −К
    SUB A1                    ; 3F54 −А
    JMP scan_loaded_line      ; 3F55 БП

restart_after_tape_input:
    BANK                      ; 3F57 УСП
    CALL start_next_numbered_line ; 3F58 ПВ

read_load_parameters:
    CALL begin_previous_byte_across_banks ; 3F5A ПВ ?
    ADD [$39]                 ; 3F5C +Я ?
    XORI $01                  ; 3F5E ДС ?
    BW1 check_load_position   ; 3F60 УП1 ?
    CALL reload_cursor_before_operand ; 3F62 ПВ ?
    ADDI $2C                  ; 3F64 +С ?
    ST B5                     ; 3F66 ↑В ?
    CALL store_token_and_retreat ; 3F67 ПВ ?
    ADD [saved_b4]            ; 3F69 +Я ?
    ST B5                     ; 3F6B ↑В ?
    CALL store_token_and_retreat ; 3F6C ПВ ?
    BANK                      ; 3F6E УСП ?
    CALL next_program_position ; 3F6F ПВ ?
    ADD A7                    ; 3F71 +А ?
    ST BC                     ; 3F72 ↑В ?
    ADD BD                    ; 3F73 +В ?
    ST BA                     ; 3F74 ↑В ?
    JMP resume_at_workspace_offset ; 3F75 БП ?

check_load_position:
    CALL grammar_previous_byte_across_banks ; 3F77 ПВ ?
    ADDK 1                    ; 3F79 +К ?
    BW2 resume_at_tape_line   ; 3F7A УП2 ?
    JMP save_loaded_program_position ; 3F7C БП ?

; observed · ВЫВОД П program transfer
write_program_image:
    ADD [program_output_setting] ; 3F7E +Я
    ST [expression_cell]      ; 3F80 ↑Я
    CALL reduce_pending_value ; 3F82 ПВ
    CALL previous_byte_across_banks ; 3F84 ПВ
    ADD A5                    ; 3F86 +А
    XORI $1C                  ; 3F87 ДС
    BNW1 check_save_target    ; 3F89 УП0
    CALL translation_save_work_position ; 3F8B ПВ
    ST A7                     ; 3F8D ↑А
    BANK                      ; 3F8E УСП
    CALL check_stored_program ; 3F8F ПВ

prepare_tape_output_cursor:
    ST B2                     ; 3F91 ↑В
    ADD [workspace_offset]    ; 3F92 +Я
    ST A1                     ; 3F94 ↑А

save_tape_output_position:
    BANK                      ; 3F95 УСП
    CALL save_program_position ; 3F96 ПВ

check_tape_output_bounds:
    ADD A1                    ; 3F98 +А
    ST [workspace_offset]     ; 3F99 ↑Я
    BANK                      ; 3F9B УСП
    CALL restore_cursor_for_scan ; 3F9C ПВ
    ADD [$31]                 ; 3F9E +Я
    XORI $01                  ; 3FA0 ДС
    BW1 write_workspace_record ; 3FA2 УП1
    ADD [line_position_page]  ; 3FA4 +Я
    SUB BA                    ; 3FA6 −В
    SUBK 1                    ; 3FA7 −К
    BW2 save_tape_output_position ; 3FA8 УП2
    ADD [line_position_low]   ; 3FAA +Я
    SUB BC                    ; 3FAC −В
    SUBK 1                    ; 3FAD −К
    BW2 save_tape_output_position ; 3FAE УП2

write_program_records:
    CALL emit_code_and_check_boundary ; 3FB0 ПВ
    SUBK 1                    ; 3FB2 −К
    ST A1                     ; 3FB3 ↑А
    BANK                      ; 3FB4 УСП
    CALL read_editor_byte     ; 3FB5 ПВ
    ADD A5                    ; 3FB7 +А
    XORI $01                  ; 3FB8 ДС
    BNW1 .finish_record_stream ; 3FBA УП0
    CALL begin_select_tape_write ; 3FBC ПВ
    JMP write_program_records ; 3FBE БП

.finish_record_stream:
    SUBK 1                    ; 3FC0 −К
    ST A1                     ; 3FC1 ↑А
    CALL write_editor_code_1c ; 3FC2 ПВ
    CALL select_tape_write_then_copy_tail ; 3FC4 ПВ

finish_tape_transfer:
    CALL return_after_transfer ; 3FC6 ПВ

resume_after_tape_output:
    BANK                      ; 3FC8 УСП
    CALL restore_work_position ; 3FC9 ПВ
    CALL loop_body            ; 3FCB ПВ

write_workspace_record:
    ADD [workspace_offset]    ; 3FCD +Я ?
    ST A1                     ; 3FCF ↑А ?
    CALL emit_code_and_check_boundary ; 3FD0 ПВ ?
    CALL begin_select_tape_write ; 3FD2 ПВ ?
    JMP check_tape_output_bounds ; 3FD4 БП ?

check_save_target:
    CALL begin_previous_byte_across_banks ; 3FD6 ПВ ?
    ADD [$39]                 ; 3FD8 +Я ?
    XORI $01                  ; 3FDA ДС ?
    BNW1 tape_missing_target  ; 3FDC УП0 ?
    CALL grammar_previous_byte_across_banks ; 3FDE ПВ ?
    ADDK 1                    ; 3FE0 +К ?
    BW2 decode_tape_line_position ; 3FE1 УП2 ?

restore_tape_output_cursor:
    ADD [position_low]        ; 3FE3 +Я ?
    ST A7                     ; 3FE5 ↑А ?
    ADD [position_page]       ; 3FE6 +Я ?
    ST BD                     ; 3FE8 ↑В ?
    JMP prepare_tape_output_cursor ; 3FE9 БП ?

decode_tape_line_position:
    CALL restore_encoded_line_position ; 3FEB ПВ ?
    JMP restore_tape_output_cursor ; 3FED БП ?

tape_missing_target:
    BANK                      ; 3FEF УСП ?
    CALL report_missing_target ; 3FF0 ПВ ?

adjust_statement_flag:
    ADD [$67]                 ; 3FF2 +Я
    ADDK 1                    ; 3FF4 +К
    ST [statement_flag]       ; 3FF5 ↑Я
    RET                       ; 3FF7 ВВ

; Static call candidate. Bank selection and return path need a trace.
restore_tape_page_and_offset:
    ADD B2                    ; 3FF8 +В · fields-pair
    ST BD                     ; 3FF9 ↑В · fields-pair
    ADD [workspace_offset]    ; 3FFA +Я · fields-pair
    ST A1                     ; 3FFC ↑А · fields-pair
    RET                       ; 3FFD ВВ · fields-pair

resume_at_tape_line:
    CALL load_tape_line_position ; 3FFE ПВ ?
