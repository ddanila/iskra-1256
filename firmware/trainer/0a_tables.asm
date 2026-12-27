; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Console dictionary, text offsets and token lengths
; ==================================================

; Focus · Token text · Read a character from the lower vocabulary page.
.org $0A00

; observed · Use B9 to select the text page and B8 for the offset.
; Contract · With ACC zero, subtract B9. A zero result selects page $0A. A nonzero selector dispatches through $0A05 to $0B00. Both read at B8 and return the character in ACC. The caller advances B8, so a wrap stays on the selected page.
read_token_character:
    SUB token_page            ; 0A00 −В
    BW1 .read_lower_page      ; 0A01 УП1
    DISPATCH $0B              ; 0A03 ПК
    .byte lo(read_upper_token_character) ; 0A05 dispatch offset

.read_lower_page:
    ADD token_offset          ; 0A06 +В
    TABLE                     ; 0A07 ТАБ
    RET                       ; 0A08 ВВ

; Overlapping console spellings. Read exactly B7 bytes, including shared
; quotes or spaces. The token directory below gives each full spelling.
word_record:
    .iskra "RECORD"           ; 0A09
suffix_d_run:
    .iskra "-RUN"             ; 0A0F
word_error:
    .iskra "ERROR  "          ; 0A13
word_trace:
    .iskra "TRACE"            ; 0A1A
suffix_edit:
    .iskra "DIT"              ; 0A1F
suffix_tran:
    .iskra "RAN"              ; 0A22
word_bust:
    .iskra "BUST"             ; 0A25
word_pause:
    .iskra "PAUSE"            ; 0A29 word-pause · $0A07 reads all five bytes
suffix_end_of_file:
    .iskra "ND OF FILE"       ; 0A2E dictionary-eof reads from the final E of PAUSE through the first E of ERASE
suffix_erase:
    .iskra "RASE"             ; 0A38
suffix_exec:
    .iskra "XEC"              ; 0A3C
word_tape:
    .iskra "TAPE"             ; 0A3F
word_recall:
    .iskra "RECALL"           ; 0A43
suffix_list:
    .iskra "IST"              ; 0A49
suffix_too_big:
    .iskra "OO BIG"           ; 0A4C
word_debug:
    .iskra "DEBUG"            ; 0A52
word_suppres:
    .iskra "SUPPRES"          ; 0A57
word_step:
    .iskra "'STEP'"           ; 0A5E
suffix_until:
    .iskra "UNTIL'"           ; 0A64
suffix_while:
    .iskra "WHILE'"           ; 0A6A
suffix_do:
    .iskra "DO'"              ; 0A70
suffix_end:
    .iskra "END'"             ; 0A73
suffix_equiv:
    .iskra "EQUIV'"           ; 0A77
suffix_impl:
    .iskra "IMPL'"            ; 0A7D
suffix_or:
    .iskra "OR'"              ; 0A82
suffix_and:
    .iskra "AND'"             ; 0A85
suffix_not:
    .iskra "NOT'"             ; 0A89
suffix_else:
    .iskra "ELSE'"            ; 0A8D
suffix_then:
    .iskra "THEN'"            ; 0A92
word_quoted_stop:
    .iskra "STOP "            ; 0A97
word_program:
    .iskra "PROGRAM "         ; 0A9C P and R also read separately by token $DF in token-tail-pr.
word_assign:
    .iskra ":="               ; 0AA4
word_begin:
    .iskra "'BEGIN'"          ; 0AA6
suffix_for:
    .iskra "FOR'"             ; 0AAD
suffix_if:
    .iskra "IF'"              ; 0AB1
suffix_read:
    .iskra "READ("            ; 0AB4
word_input:
    .iskra7 "'ВВОД'("         ; 0AB9
word_write:
    .iskra " WRITE("          ; 0AC0
word_output:
    .iskra7 "'ВЫВОД'("        ; 0AC7
word_true:
    .iskra "'TRUE'"           ; 0ACF
suffix_go_to:
    .iskra "GO TO'"           ; 0AD5
suffix_false:
    .iskra "FALSE'"           ; 0ADB
suffix_return:
    .iskra "RETURN'"          ; 0AE1
suffix_comment:
    .iskra "COMMENT'"         ; 0AE8
suffix_external:
    .iskra "EXTERNAL "        ; 0AF0
suffix_format:
    .iskra "FORMAT("          ; 0AF9

; Focus · Token text · Compare the upper vocabulary with the lower page reader.
.org $0B00

; observed · Read the second console text pool at $0B00 + B8.
; Contract · The dispatch clears ACC. Read page $0B at B8 without changing B7 or B8. In token-tail-fe the TABLE and RET here supply the first two characters, $26 and $3B.
read_upper_token_character:
    ADD token_offset          ; 0B00 +В
    TABLE                     ; 0B01 ТАБ
    RET                       ; 0B02 ВВ

; Overlapping console spellings. Read exactly B7 bytes, including shared
; quotes or spaces. The token directory below gives each full spelling.
word_common:
    .iskra " COMMON'"         ; 0B03
suffix_value:
    .iskra "VALUE'"           ; 0B0B
suffix_label:
    .iskra "LABEL'"           ; 0B11
suffix_switch:
    .iskra "SWITCH'"          ; 0B17
suffix_array:
    .iskra "ARRAY'"           ; 0B1E · $0B1F doubles as offset $52 on a LIST fault
suffix_real:
    .iskra "REAL'"            ; 0B24
suffix_integer:
    .iskra "INTEGER'"         ; 0B29
suffix_boolean:
    .iskra "BOOLEAN'"         ; 0B31
suffix_procedure:
    .iskra "PROCEDURE'"       ; 0B39
suffix_subroutine:
    .iskra "SUBROUTINE "      ; 0B43
suffix_function:
    .iskra "FUNCTION "        ; 0B4E
suffix_dimension:
    .iskra "DIMENSION "       ; 0B57
suffix_continue:
    .iskra "CONTINUE "        ; 0B61
suffix_call:
    .iskra "CALL "            ; 0B6A

; observed · Add $B5 modulo 256 to select a length for tokens $BE–$FC.
; Contract · Add $B5 to ACC modulo 256. Return the byte at that offset on page $0B. The directory ends at token $FC. The routine has no upper bound check. The next three inputs read the instructions at $0BB2–B4.
read_token_length:
    ADDI $B5                  ; 0B6F +С
    TABLE                     ; 0B71 ТАБ
    RET                       ; 0B72 ВВ

; $0B71 indexes by token + $B5 with page wrap. Length includes shared punctuation.
token_lengths:
    .byte 4                   ; 0B73 token $BE "EDIT"
    .byte 4                   ; 0B74 token $BF "TRAN"
    .byte 3                   ; 0B75 token $C0 "RUN"
    .byte 5                   ; 0B76 token $C1 "D-RUN"
    .byte 4                   ; 0B77 token $C2 "EXEC"
    .byte 5                   ; 0B78 token $C3 "TRACE"
    .byte 5                   ; 0B79 token $C4 "DEBUG"
    .byte 4                   ; 0B7A token $C5 "LIST"
    .byte 7                   ; 0B7B token $C6 "SUPPRES"
    .byte 5                   ; 0B7C token $C7 "ERASE"
    .byte 7                   ; 0B7D token $C8 "TOO BIG"
    .byte 6                   ; 0B7E token $C9 "RECALL"
    .byte 5                   ; 0B7F token $CA "PAUSE"
    .byte 4                   ; 0B80 token $CB "BUST"
    .byte 4                   ; 0B81 token $CC "STOP"
    .byte 4                   ; 0B82 token $CD "TAPE"
    .byte 6                   ; 0B83 token $CE "RECORD"
    .byte 11                  ; 0B84 token $CF "END OF FILE"
    .byte 6                   ; 0B85 token $D0 "'STEP'"
    .byte 7                   ; 0B86 token $D1 "'UNTIL'"
    .byte 7                   ; 0B87 token $D2 "'WHILE'"
    .byte 4                   ; 0B88 token $D3 "'DO'"
    .byte 5                   ; 0B89 token $D4 "'END'"
    .byte 7                   ; 0B8A token $D5 "'EQUIV'"
    .byte 6                   ; 0B8B token $D6 "'IMPL'"
    .byte 4                   ; 0B8C token $D7 "'OR'"
    .byte 5                   ; 0B8D token $D8 "'AND'"
    .byte 5                   ; 0B8E token $D9 "'NOT'"
    .byte 6                   ; 0B8F token $DA "'ELSE'"
    .byte 6                   ; 0B90 token $DB "'THEN'"
    .byte 6                   ; 0B91 token $DC "'STOP "
    .byte 2                   ; 0B92 token $DD ":="
    .byte 7                   ; 0B93 token $DE "ERROR  "
    .byte 2                   ; 0B94 token $DF "PR"
    .byte 9                   ; 0B95 token $E0 " PROGRAM "
    .byte 7                   ; 0B96 token $E1 "'BEGIN'"
    .byte 5                   ; 0B97 token $E2 "'FOR'"
    .byte 4                   ; 0B98 token $E3 "'IF'"
    .byte 6                   ; 0B99 token $E4 "'READ("
    .byte 7                   ; 0B9A token $E5 "'ВВОД'("
    .byte 7                   ; 0B9B token $E6 " WRITE("
    .byte 8                   ; 0B9C token $E7 "'ВЫВОД'("
    .byte 6                   ; 0B9D token $E8 "'TRUE'"
    .byte 7                   ; 0B9E token $E9 "'GO TO'"
    .byte 7                   ; 0B9F token $EA "'FALSE'"
    .byte 8                   ; 0BA0 token $EB "'RETURN'"
    .byte 9                   ; 0BA1 token $EC "'COMMENT'"
    .byte 8                   ; 0BA2 token $ED " FORMAT("
    .byte 10                  ; 0BA3 token $EE "'EXTERNAL "
    .byte 8                   ; 0BA4 token $EF " COMMON'"
    .byte 7                   ; 0BA5 token $F0 "'VALUE'"
    .byte 7                   ; 0BA6 token $F1 "'LABEL'"
    .byte 8                   ; 0BA7 token $F2 "'SWITCH'"
    .byte 7                   ; 0BA8 token $F3 "'ARRAY'"
    .byte 6                   ; 0BA9 token $F4 "'REAL'"
    .byte 9                   ; 0BAA token $F5 "'INTEGER'"
    .byte 9                   ; 0BAB token $F6 "'BOOLEAN'"
    .byte 11                  ; 0BAC token $F7 "'PROCEDURE'"
    .byte 12                  ; 0BAD token $F8 "'SUBROUTINE "
    .byte 10                  ; 0BAE token $F9 " FUNCTION "
    .byte 11                  ; 0BAF token $FA " DIMENSION "
    .byte 10                  ; 0BB0 token $FB " CONTINUE "
    .byte 6                   ; 0BB1 token $FC " CALL "

; observed · Select the page in B9 and return the spelling offset for B6.
; Contract · Enter with ACC zero. Full carry on $EE minus B6 sets B9 to zero, selecting page $0A. A borrow selects one for $0B. Use B6 minus one modulo 256 to read the offset on page $0B and return it in ACC. B6 and B7 survive.
locate_token_text:
; The empty spelling in token-tail-fd, -fe and -ff reaches these
; bytes via the length reader at $0B71. $23, $EE and $46 count
; 35, 238 and 70 characters. These are outside the dictionary.
    ADDI $EE                  ; 0BB2 +С
    SUB B6                    ; 0BB4 −В
    BW2 .fetch_offset         ; 0BB5 УП2
    ADDK 1                    ; 0BB7 +К

.fetch_offset:
    ST B9                     ; 0BB8 ↑В
    ADD B6                    ; 0BB9 +В
    SUBK 1                    ; 0BBA −К
    TABLE                     ; 0BBB ТАБ
    RET                       ; 0BBC ВВ

; $0BBB indexes by B6 − 1. B9 selects page $0A through token $EE and $0B thereafter.
; Adjacent words often share a final quote, character or space.
token_offsets:
    .byte lo(suffix_edit) - 1 ; 0BBD token $BE "EDIT"
    .byte lo(suffix_tran) - 1 ; 0BBE token $BF "TRAN"
    .byte lo(suffix_d_run) + 1 ; 0BBF token $C0 "RUN"
    .byte lo(suffix_d_run) - 1 ; 0BC0 token $C1 "D-RUN"
    .byte lo(suffix_exec) - 1 ; 0BC1 token $C2 "EXEC"
    .byte lo(word_trace)      ; 0BC2 token $C3 "TRACE"
    .byte lo(word_debug)      ; 0BC3 token $C4 "DEBUG"
    .byte lo(suffix_list) - 1 ; 0BC4 token $C5 "LIST"
    .byte lo(word_suppres)    ; 0BC5 token $C6 "SUPPRES"
    .byte lo(suffix_erase) - 1 ; 0BC6 token $C7 "ERASE"
    .byte lo(suffix_too_big) - 1 ; 0BC7 token $C8 "TOO BIG"
    .byte lo(word_recall)     ; 0BC8 token $C9 "RECALL"
    .byte lo(word_pause)      ; 0BC9 token $CA "PAUSE"
    .byte lo(word_bust)       ; 0BCA token $CB "BUST"
    .byte lo(word_quoted_stop) ; 0BCB token $CC "STOP"
    .byte lo(word_tape)       ; 0BCC token $CD "TAPE"
    .byte lo(word_record)     ; 0BCD token $CE "RECORD"
    .byte lo(suffix_end_of_file) - 1 ; 0BCE token $CF "END OF FILE"
    .byte lo(word_step)       ; 0BCF token $D0 "'STEP'"
    .byte lo(suffix_until) - 1 ; 0BD0 token $D1 "'UNTIL'"
    .byte lo(suffix_while) - 1 ; 0BD1 token $D2 "'WHILE'"
    .byte lo(suffix_do) - 1   ; 0BD2 token $D3 "'DO'"
    .byte lo(suffix_end) - 1  ; 0BD3 token $D4 "'END'"
    .byte lo(suffix_equiv) - 1 ; 0BD4 token $D5 "'EQUIV'"
    .byte lo(suffix_impl) - 1 ; 0BD5 token $D6 "'IMPL'" · also width $7C on a LIST fault
    .byte lo(suffix_or) - 1   ; 0BD6 token $D7 "'OR'"
    .byte lo(suffix_and) - 1  ; 0BD7 token $D8 "'AND'"
    .byte lo(suffix_not) - 1  ; 0BD8 token $D9 "'NOT'"
    .byte lo(suffix_else) - 1 ; 0BD9 token $DA "'ELSE'"
    .byte lo(suffix_then) - 1 ; 0BDA token $DB "'THEN'"
    .byte lo(suffix_then) + 4 ; 0BDB token $DC "'STOP "
    .byte lo(word_assign)     ; 0BDC token $DD ":="
    .byte lo(word_error)      ; 0BDD token $DE "ERROR  "
    .byte lo(word_program)    ; 0BDE token $DF "PR"
    .byte lo(word_quoted_stop) + 4 ; 0BDF token $E0 " PROGRAM "
    .byte lo(word_begin)      ; 0BE0 token $E1 "'BEGIN'"
    .byte lo(suffix_for) - 1  ; 0BE1 token $E2 "'FOR'"
    .byte lo(suffix_if) - 1   ; 0BE2 token $E3 "'IF'"
    .byte lo(suffix_read) - 1 ; 0BE3 token $E4 "'READ("
    .byte lo(word_input)      ; 0BE4 token $E5 "'ВВОД'("
    .byte lo(word_write)      ; 0BE5 token $E6 " WRITE("
    .byte lo(word_output)     ; 0BE6 token $E7 "'ВЫВОД'("
    .byte lo(word_true)       ; 0BE7 token $E8 "'TRUE'"
    .byte lo(suffix_go_to) - 1 ; 0BE8 token $E9 "'GO TO'"
    .byte lo(suffix_false) - 1 ; 0BE9 token $EA "'FALSE'"
    .byte lo(suffix_return) - 1 ; 0BEA token $EB "'RETURN'"
    .byte lo(suffix_comment) - 1 ; 0BEB token $EC "'COMMENT'"
    .byte lo(suffix_format) - 1 ; 0BEC token $ED " FORMAT("
    .byte lo(suffix_external) - 1 ; 0BED token $EE "'EXTERNAL "
    .byte lo(word_common)     ; 0BEE token $EF " COMMON'"
    .byte lo(suffix_value) - 1 ; 0BEF token $F0 "'VALUE'"
    .byte lo(suffix_label) - 1 ; 0BF0 token $F1 "'LABEL'"
    .byte lo(suffix_switch) - 1 ; 0BF1 token $F2 "'SWITCH'"
    .byte lo(suffix_array) - 1 ; 0BF2 token $F3 "'ARRAY'"
    .byte lo(suffix_real) - 1 ; 0BF3 token $F4 "'REAL'"
    .byte lo(suffix_integer) - 1 ; 0BF4 token $F5 "'INTEGER'"
    .byte lo(suffix_boolean) - 1 ; 0BF5 token $F6 "'BOOLEAN'"
    .byte lo(suffix_procedure) - 1 ; 0BF6 token $F7 "'PROCEDURE'"
    .byte lo(suffix_subroutine) - 1 ; 0BF7 token $F8 "'SUBROUTINE "
    .byte lo(suffix_function) - 1 ; 0BF8 token $F9 " FUNCTION "
    .byte lo(suffix_dimension) - 1 ; 0BF9 token $FA " DIMENSION "
    .byte lo(suffix_continue) - 1 ; 0BFA token $FB " CONTINUE "
    .byte lo(suffix_call) - 1 ; 0BFB token $FC " CALL "

; Observed from $103F. See cold-editor-1.
; Entry · At $103F, take the page-zero pointer cell in ACC across to П9. Return the pointed byte via $0BFF to $1041. A0 and A7 are scratch. The offset reader at $0BBB also reads $0BFC–FE as data for inputs $FD–FF.
fetch_across_banks:
; As offsets on page $0B the bytes are $31, $01 and $30.
; Only the call from $103F executes the BANK and CALL here.
    BANK                      ; 0BFC УСП
    CALL read_pointed_byte    ; 0BFD ПВ
    RET                       ; 0BFF ВВ
