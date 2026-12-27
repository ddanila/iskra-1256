; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; $2389 reads pointer one and $238B saves the descriptor in A0 for $2564.
; A call stores a page relative to $1600 and an offset. $2587 advances
; before reading the offset. $258B saves the cursor on that byte, then
; $258F and $2593 install the destination. The source shows the ROM address.
; The call at $16FF reads its offset from another TABLE reader on page $17.
.macro grammar_call destination
    .byte hi(destination) - $16, lo(destination)
.endmacro
; Bit four requests an argument and also belongs to the five-bit selector.
.macro grammar_action selector
    .byte $80 | selector
.endmacro
; $2575 fetches the second byte through the same advance and read helper.
.macro grammar_argument selector, argument
    .byte $90 | selector, argument
.endmacro
; Bit five routes to the depth test, bypassing normal action dispatch.
; Keep the low nibble visible even when the depth check ignores it.
.macro grammar_depth payload
    .byte $A0 | payload
.endmacro
.macro grammar_argument_depth payload, argument
    .byte $B0 | payload, argument
.endmacro
; Remaining classes reach $2597. Keep the whole byte pending further decoding.
.macro grammar_option value
    .byte value
.endmacro

; A resumed translation after a payload fault can install a pair
; with a selector beyond nine. Retain the selector and offset as
; written, without assuming the selector reaches a TABLE reader.
.macro fault_cursor selector, offset
    .byte selector, offset
.endmacro
