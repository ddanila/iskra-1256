; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Direct addresses. The selected RAM page determines physical storage.
.var position_low = $35
.var position_page = $36
.var line_low = $4E
.var line_high = $4F
.var ram_limit = $50
.var work_low = $74
.var work_page = $75
.var output_device = $7F
.reg cursor_offset, A7
.reg cursor_page, BD
.equ load_program_from_tape, $20E0
.equ save_program_to_tape, $20E6
.equ repeat_computed_branch, $20F2
.equ finish_cursor_check, $2152
.equ compare_tail_low, $216E
; Static call at 3009 overlaps the operand of XORI at 23CC in p7.asm.
.equ output_xor_operand, $23CD

; Additional direct offsets used by the reviewed helpers.
.var editor_flags = $8A
.var io_device = $F3
.var io_data = $F2
.var io_command = $F1
.var io_status = $F0
.var workspace_offset = $78
.equ line_position_low, $37
; The power sequence uses the same byte for the base sign and then parity.
.equ power_sign_state, $37
.var line_position_page = $38

; Register aliases apply only inside the transfer helper.
.reg program_byte, A5
.equ prompt_colon, $3A
.equ prompt_question, $3F

; Scratch storage is overlaid. Use aliases only within the indicated lifetime.
; $3D9A / $3DA7 preserve the cursor and fall into the A2/B3 pair helpers.
.var saved_cursor_page = $39
.equ saved_a2, $72
.equ saved_b3, $73
; Other owners of these two bytes
.equ saved_acc, $73
.equ saved_output_setting, $71
.equ saved_output_device, $72
.equ operand_selector, $72
.equ transfer_limit, $72
.equ editor_limit, $72
.equ editor_minimum, $73

; Before the expansion loop A5 still holds the complete keyboard reply.
; S92–S106 have no table index. They use $10 as a number from 1 to 30.
.reg contact_byte, A5
.reg key_position, A0
.reg key_index, B4
.equ operator_number, $10
.equ first_command_position, $4B
.equ first_operator_position, $5B
.equ final_key_position, $6A

; Keyboard expansion loop only. A descriptor reuses A5 before the first read.
.reg expansion_offset, B4
.reg chars_left, B5
.reg key_character, A5
.reg input_offset, A1

; Translation on pages $2A, $2C and $35. The code cursor descends.
.reg destination_page, BB
.reg destination_offset, A2
.reg quoted_character, A5
.reg translation_token, B5
.equ extra_character, $80

; Keyboard tokens. The class encodes the base length, the low digit selects text.
.equ expand_pi, $80
.equ expand_assign, $81
.equ expand_sign, $82
.equ expand_gr, $83
.equ expand_rg, $84
.equ expand_ln, $85
.equ expand_sin, $86
.equ expand_cos, $87
.equ expand_tan, $88
.equ expand_arc, $89
.equ expand_hip, $8A
.equ expand_abs, $8B
.equ expand_exp, $8C
.equ expand_int, $8D
.equ expand_sqrt, $8E
.equ expand_hex, $8F
.equ expand_loop, $90
.equ expand_string, $91
.equ expand_stop, $92
.equ expand_edit, $93
.equ expand_run, $94
.equ expand_input, $95
.equ expand_back, $96
.equ expand_forward, $97
.equ expand_output, $A0
.equ expand_reset, $A1
.equ expand_jump, $A2
.equ expand_program, $A3
.equ expand_print, $A4
.equ expand_select, $A5
.equ expand_controls, $B0

; Contextual offsets. See uses in the named routines before reusing a byte.
.equ editor_offset, $0A
.equ scan_top_low, $31
.equ scan_top_page, $32
.equ grammar_page_code, $37
.equ scan_tag, $3A
.equ digit_page, $3A
.equ translation_argument, $3A
.equ output_setting, $44
.equ window_low, $46
.equ window_page, $47
.equ saved_position_low, $4B
.equ saved_position_page, $4C
.equ translation_byte, $56
.equ inner_count, $58
.equ translation_selector, $58
.equ outer_count, $59
.equ leading_digit_flag, $6C
.equ saved_editor_a1, $6C
.equ translation_b1, $6D
.equ translation_b2, $6E
.equ translation_b9, $6F
.equ scan_window_bias, $100 - 32
.equ grammar_page_bias, $100 - 14

.equ wide_columns, 64
.equ narrow_columns, 32

; The same offset can change owners between subsystems.
.equ grammar_state, $04
.equ lower_digit, $06
.equ upper_digit, $07
.equ digit_mode, $07
.equ operator_flag, $10
.equ saved_scan_b5, $31
.equ saved_editor_b2, $32
.equ format_field, $32
.equ repeat_count, $33
.equ saved_list_a1, $33
.equ digit_adjustment, $33
.equ saved_statement_be, $33
.equ saved_translation_b2, $33
.equ scan_mode, $34
.equ saved_digit_a4, $34
.equ grammar_offset, $34
.equ saved_media_a1, $34
.equ target_flag, $39
.equ program_difference, $3A
.equ sought_byte, $3A
.equ math_page, $3A
.equ selected_output, $40
.equ display_columns, $45
.equ editor_boundary, $52
.equ editor_origin, $53
.equ transfer_byte, $55
.equ index_sign, $56
.equ saved_b4, $57
.equ saved_math_b0, $58
.equ saved_math_b1, $59
.equ format_nibble, $59
.equ saved_scan_a3, $5A
.equ operand_page, $5A
.equ saved_page, $5F
.equ saved_target_a6, $5F
.equ saved_bc, $7A
.equ saved_ba, $7B
.equ statement_marker, $7D
.equ selected_input, $7E
.equ saved_input_offset, $82
.equ saved_input_byte, $84
.equ saved_prompt_b3, $85
.equ saved_inner_a0, $86
.equ saved_target_b2, $87
.equ saved_target_a0, $88
.equ saved_target_a4, $89

; Local roles inferred from stores, subsequent reads and paired calls.
.equ indirect_page, $01
.equ saved_grammar_page, $02
.equ saved_grammar_offset, $03
.equ saved_translation_a5, $0B
.equ format_symbol, $0F
.equ saved_operator_a7, $17
.equ saved_program_b4, $30
.equ tape_read_setting, $30
.equ saved_decimal_be, $32
.equ media_count, $32
.equ operator_digit, $3A
.equ saved_program_a2, $3B
.equ inner_limit, $3C
.equ outer_limit, $3D
.equ editor_limit_setting, $3E
.equ output_limit, $3F
.equ cursor_snapshot_low, $48
.equ editor_setting, $49
.equ cursor_snapshot_page, $51
.equ transfer_count_flag, $56
.equ program_input_setting, $5D
.equ program_output_setting, $5E
.equ saved_a3_digit, $5F
.equ expression_default, $61
.equ input_default, $62
.equ statement_default, $63
.equ media_setting, $64
.equ statement_flag, $66
.equ variable_input_device, $41
.equ variable_output_device, $42
.equ function_device, $43
.equ output_flags, $68
.equ transfer_flag, $6B
.equ saved_translation_a0, $6C
.equ saved_target_a2, $6D
.equ saved_translation_b5, $6D
.equ operator_mode, $71
.equ saved_editor_a6, $76
.equ saved_statement_b6, $77
.equ saved_input_a5, $7C
.equ input_counter, $80
.equ editor_counter, $81
.equ saved_editor_b8, $8B
.equ line_state, $EF
.equ startup_shift_byte, $FF

.equ decimal_carry, $11
.equ static_operand, $83
.equ startup_flag, $FE
.equ saved_token, $31

; Message builder at $052A. Register roles end after the output loop.
.reg message_length, A4
.reg message_offset, B4
.reg message_character, A5
.reg message_destination, A7
.equ to_editor, 1
.equ short_message_length, 7
.equ free_memory_length, 17

; Packed decimal display only ($1E00–$1E3D).
.reg ten_thousands, A4
.reg thousands_hundreds, A2
.reg tens_units, A0
.equ saved_operator_a1, $12
