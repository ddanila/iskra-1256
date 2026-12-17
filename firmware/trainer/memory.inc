; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Direct addresses. The selected RAM page determines physical storage.
.var pointer_0_high = $66
.var pointer_0_low = $67
.var pointer_1_high = $68
.var pointer_1_low = $69
.var pointer_2_high = $6A
.var pointer_2_low = $6B
.var pointer_3_high = $6C
.var pointer_3_low = $6D

; Additional direct offsets used by the reviewed helpers.
.var control_flags = $44
.var current_byte = $47
.var pointer_4_high = $6E
.var pointer_4_low = $6F
.var pointer_7_high = $74
.var pointer_7_low = $75
.var pointer_8_high = $76
.var pointer_8_low = $77
.var pointer_9_high = $78
.var pointer_9_low = $79
.var pointer_15_high = $84
.var pointer_15_low = $85

; Register aliases apply only inside the transfer helper.
.reg source_pair, A1
.reg destination_pair, A0
