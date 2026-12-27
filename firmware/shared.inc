; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256

; П11 devices and command values at IO boundaries
.equ keyboard_device, 1
.equ crt_device, 5
; Commands 8, 9 and 10 mark first, subsequent and last bytes at device 12.
; Command 9 alone sends a character to device 5.
.equ first_character, 8
.equ write_character, 9
.equ last_character, 10
.equ query_ready, 4
.equ sign_bit, $80
.equ printer_device, 12
.equ acknowledge_key, 2
.equ carriage_return, $0D
.equ line_feed, $0A

; Bit fields common to both ROMs
.equ magnitude_mask, $7F
.equ low_nibble_mask, $0F
.equ high_nibble_mask, $F0

; Shared arithmetic table at П7 $3D00 and trainer $0500
.equ short_row_width, 29
.equ long_row_width, 11
.equ long_selector_bias, $35
