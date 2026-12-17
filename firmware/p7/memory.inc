; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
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
.equ entry_23CD, $23CD

; Additional direct offsets used by the reviewed helpers.
.var editor_flags = $8A
.var io_device = $F3
.var io_data = $F2
.var io_command = $F1
.var io_status = $F0
.var workspace_offset = $78
.equ line_position_low, $37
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

; Keyboard expansion loop only. A descriptor reuses A5 before the first read.
.reg expansion_offset, B4
.reg chars_left, B5
.reg key_character, A5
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
