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
