; Single-byte descriptor heads consumed at $2564. The same bytes can also
; serve as arguments on other paths. Do not infer the next record by size.
; The caller at $2389 reads with pointer 1. $238B saves the head in A0.
; For cursor changes, $2587 reads the next byte and $258B saves the return.
.macro grammar_call page_code
    .byte page_code
.endmacro
; Bit four requests an argument and also belongs to the five-bit selector.
.macro grammar_action selector
    .byte $80 | selector
.endmacro
.macro grammar_argument selector
    .byte $90 | selector
.endmacro
; Bit five routes to the depth test, bypassing normal action dispatch.
; Keep the low nibble visible even when the depth check ignores it.
.macro grammar_depth payload
    .byte $A0 | payload
.endmacro
.macro grammar_argument_depth payload
    .byte $B0 | payload
.endmacro
; Remaining classes reach $2597. Keep the whole byte pending further decoding.
.macro grammar_option value
    .byte value
.endmacro
