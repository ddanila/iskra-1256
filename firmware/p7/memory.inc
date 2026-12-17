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
.equ call_3F00_20E0, $20E0
.equ call_3F7E_20E6, $20E6
.equ case_20F2, $20F2
.equ branch_2152, $2152
.equ loop_216E, $216E
; Static call at 3009 overlaps the operand of XORI at 23CC in p7.asm.
.equ entry_23CD, $23CD
