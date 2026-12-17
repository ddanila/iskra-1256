; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3F00

; observed · ВВОД П program transfer
read_program_image:
    ADD [$5D]                 ; 3F00 +Я
    ST [$60]                  ; 3F02 ↑Я
    CALL store_adjusted_cell_67_in_cell_66 ; 3F04 ПВ
    CALL media_store_cell_30  ; 3F06 ПВ
    BANK                      ; 3F08 УСП
    CALL save_work_position   ; 3F09 ПВ
    ADD A5                    ; 3F0B +А
    XORI $1C                  ; 3F0C ДС
    BNW1 resume_begin_previous_byte_across_banks ; 3F0E УП0
    CALL test_a3_high         ; 3F10 ПВ
    CALL store_adjusted_bc_in_a7 ; 3F12 ПВ
    ADDK 1                    ; 3F14 +К
    BNW1 load_workspace_offset_into_a1 ; 3F15 УП0
    CALL load_line_and_workspace_offset ; 3F17 ПВ ?

; Static candidate
add_position_page_into_ba:
    ADD [position_page]       ; 3F19 +Я ?
    ST BA                     ; 3F1B ↑В ?
    ADD [position_low]        ; 3F1C +Я ?
    ST BC                     ; 3F1E ↑В ?

; Traced | reads 6 addresses | writes $19,$2A,$2C
load_workspace_offset_into_a1:
    ADD [workspace_offset]    ; 3F1F +Я
    ST A1                     ; 3F21 ↑А

resume_read_editor_byte:
    BANK                      ; 3F22 УСП
    CALL read_editor_byte     ; 3F23 ПВ
    ADD A5                    ; 3F25 +А
    XORI $17                  ; 3F26 ДС
    BW1 .call                 ; 3F28 УП1
    CALL save_a0_then_addi_0e ; 3F2A ПВ
    ADD A1                    ; 3F2C +А
    SUBK.ST 1                 ; 3F2D −К↑
    ADD A7                    ; 3F2E +А
    ST BC                     ; 3F2F ↑В
    ADD BD                    ; 3F30 +В
    ST BA                     ; 3F31 ↑В
    JMP resume_read_editor_byte ; 3F32 БП

.call:
    CALL read_last_editor_byte ; 3F34 ПВ
    ADD A5                    ; 3F36 +А
    XORI $1C                  ; 3F37 ДС
    BNW1 resume_select_tape_read_with_cell_30 ; 3F39 УП0
    SUB.H A3                  ; 3F3B −СА
    BNW1 resume_initialize_program_and_prompt ; 3F3C УП0
    CALL copy_tail            ; 3F3E ПВ ?
    BANK                      ; 3F40 УСП ?
    CALL subtract_1_from_bc   ; 3F41 ПВ ?
    ADD [$85]                 ; 3F43 +Я ?
    ADDK 1                    ; 3F45 +К ?
    BW2 resume_set_cursor_at_ram_limit ; 3F46 УП2 ?
    JMP invoke_restore_work_position ; 3F48 БП ?

resume_set_cursor_at_ram_limit:
    BANK                      ; 3F4A УСП ?
    CALL set_cursor_at_ram_limit ; 3F4B ПВ ?
    CALL loop_body            ; 3F4D ПВ ?

resume_select_tape_read_with_cell_30:
    CALL select_tape_read_with_cell_30 ; 3F4F ПВ
    CALL mask_cell_68_with_03 ; 3F51 ПВ
    SUBK 2                    ; 3F53 −К
    SUB A1                    ; 3F54 −А
    JMP resume_read_editor_byte ; 3F55 БП

resume_initialize_program_and_prompt:
    BANK                      ; 3F57 УСП
    CALL initialize_program_and_prompt ; 3F58 ПВ

resume_begin_previous_byte_across_banks:
    CALL begin_previous_byte_across_banks ; 3F5A ПВ ?
    ADD [$39]                 ; 3F5C +Я ?
    XORI $01                  ; 3F5E ДС ?
    BW1 resume_grammar_previous_byte_across_banks ; 3F60 УП1 ?
    CALL load_bc_into_a7      ; 3F62 ПВ ?
    ADDI $2C                  ; 3F64 +С ?
    ST B5                     ; 3F66 ↑В ?
    CALL begin_compare_cursor_and_destination ; 3F67 ПВ ?
    ADD [$57]                 ; 3F69 +Я ?
    ST B5                     ; 3F6B ↑В ?
    CALL begin_compare_cursor_and_destination ; 3F6C ПВ ?
    BANK                      ; 3F6E УСП ?
    CALL next_program_position ; 3F6F ПВ ?
    ADD A7                    ; 3F71 +А ?
    ST BC                     ; 3F72 ↑В ?
    ADD BD                    ; 3F73 +В ?
    ST BA                     ; 3F74 ↑В ?
    JMP load_workspace_offset_into_a1 ; 3F75 БП ?

resume_grammar_previous_byte_across_banks:
    CALL grammar_previous_byte_across_banks ; 3F77 ПВ ?
    ADDK 1                    ; 3F79 +К ?
    BW2 begin_load_tape_line_position ; 3F7A УП2 ?
    JMP add_position_page_into_ba ; 3F7C БП ?

; observed · ВЫВОД П program transfer
write_program_image:
    ADD [$5E]                 ; 3F7E +Я
    ST [$60]                  ; 3F80 ↑Я
    CALL translation_subtract_1 ; 3F82 ПВ
    CALL previous_byte_across_banks ; 3F84 ПВ
    ADD A5                    ; 3F86 +А
    XORI $1C                  ; 3F87 ДС
    BNW1 cassette_begin_previous_byte_across_banks ; 3F89 УП0
    CALL translation_save_work_position ; 3F8B ПВ
    ST A7                     ; 3F8D ↑А
    BANK                      ; 3F8E УСП
    CALL load_ram_limit_into_bd ; 3F8F ПВ

cassette_st_b2:
    ST B2                     ; 3F91 ↑В
    ADD [workspace_offset]    ; 3F92 +Я
    ST A1                     ; 3F94 ↑А

resume_save_program_position:
    BANK                      ; 3F95 УСП
    CALL save_program_position ; 3F96 ПВ

load_a1_into_workspace_offset:
    ADD A1                    ; 3F98 +А
    ST [workspace_offset]     ; 3F99 ↑Я
    BANK                      ; 3F9B УСП
    CALL program_add_position_low ; 3F9C ПВ
    ADD [$31]                 ; 3F9E +Я
    XORI $01                  ; 3FA0 ДС
    BW1 add_workspace_offset_into_a1 ; 3FA2 УП1
    ADD [$38]                 ; 3FA4 +Я
    SUB BA                    ; 3FA6 −В
    SUBK 1                    ; 3FA7 −К
    BW2 resume_save_program_position ; 3FA8 УП2
    ADD [$37]                 ; 3FAA +Я
    SUB BC                    ; 3FAC −В
    SUBK 1                    ; 3FAD −К
    BW2 resume_save_program_position ; 3FAE УП2

; Traced | reads $1D | writes $19
cassette_grammar_add_16_then_add_a1:
    CALL grammar_add_16_then_add_a1 ; 3FB0 ПВ
    SUBK 1                    ; 3FB2 −К
    ST A1                     ; 3FB3 ↑А
    BANK                      ; 3FB4 УСП
    CALL read_editor_byte     ; 3FB5 ПВ
    ADD A5                    ; 3FB7 +А
    XORI $01                  ; 3FB8 ДС
    BNW1 .subk_1              ; 3FBA УП0
    CALL begin_select_tape_write ; 3FBC ПВ
    JMP cassette_grammar_add_16_then_add_a1 ; 3FBE БП

.subk_1:
    SUBK 1                    ; 3FC0 −К
    ST A1                     ; 3FC1 ↑А
    CALL grammar_add_05       ; 3FC2 ПВ
    CALL select_tape_write_then_copy_tail ; 3FC4 ПВ

; Traced
begin_return_after_transfer:
    CALL return_after_transfer ; 3FC6 ПВ

; Traced | reads 6 addresses | writes $78
invoke_restore_work_position:
    BANK                      ; 3FC8 УСП
    CALL restore_work_position ; 3FC9 ПВ
    CALL loop_body            ; 3FCB ПВ

add_workspace_offset_into_a1:
    ADD [workspace_offset]    ; 3FCD +Я ?
    ST A1                     ; 3FCF ↑А ?
    CALL grammar_add_16_then_add_a1 ; 3FD0 ПВ ?
    CALL begin_select_tape_write ; 3FD2 ПВ ?
    JMP load_a1_into_workspace_offset ; 3FD4 БП ?

cassette_begin_previous_byte_across_banks:
    CALL begin_previous_byte_across_banks ; 3FD6 ПВ ?
    ADD [$39]                 ; 3FD8 +Я ?
    XORI $01                  ; 3FDA ДС ?
    BNW1 cassette_add_error_offset_13 ; 3FDC УП0 ?
    CALL grammar_previous_byte_across_banks ; 3FDE ПВ ?
    ADDK 1                    ; 3FE0 +К ?
    BW2 resume_call           ; 3FE1 УП2 ?

add_position_low:
    ADD [position_low]        ; 3FE3 +Я ?
    ST A7                     ; 3FE5 ↑А ?
    ADD [position_page]       ; 3FE6 +Я ?
    ST BD                     ; 3FE8 ↑В ?
    JMP cassette_st_b2        ; 3FE9 БП ?

resume_call:
    CALL restore_encoded_line_position ; 3FEB ПВ ?
    JMP add_position_low      ; 3FED БП ?

cassette_add_error_offset_13:
    BANK                      ; 3FEF УСП ?
    CALL add_error_offset_13  ; 3FF0 ПВ ?

; Traced | reads $67 | writes $66
store_adjusted_cell_67_in_cell_66:
    ADD [$67]                 ; 3FF2 +Я
    ADDK 1                    ; 3FF4 +К
    ST [$66]                  ; 3FF5 ↑Я
    RET                       ; 3FF7 ВВ

; Static candidate
add_b2_into_bd:
    ADD B2                    ; 3FF8 +В ?
    ST BD                     ; 3FF9 ↑В ?
    ADD [workspace_offset]    ; 3FFA +Я ?
    ST A1                     ; 3FFC ↑А ?
    RET                       ; 3FFD ВВ ?

begin_load_tape_line_position:
    CALL load_tape_line_position ; 3FFE ПВ ?
