; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Expansion strings, key editing and input validation
; ===================================================

; Focus · Key expansion · Follow the key index into the editor character stream.
.org $0300
; Keyboard expansion pool. Offsets and lengths come from $0400 and $0485.
; ␠ marks a trailing space. Mixed Latin/Cyrillic glyphs retain the machine encoding.
key_pi:
    .iskra "PI"               ; 0300
key_assign:
    .iskra "=>"               ; 0302
key_sign:
    .iskra "ЗН"               ; 0304
key_gr:
    .iskra "ГР"               ; 0306
key_rg:
    .iskra "РГ"               ; 0308
key_ln:
    .iskra "LN"               ; 030A
key_sin:
    .iskra "SIN"              ; 030C
key_cos:
    .iskra "COS"              ; 030F
key_tan:
    .iskra "TAN"              ; 0312
key_arc:
    .iskra "ARC"              ; 0315
key_hip:
    .iskra "HIP"              ; 0318
key_abs:
    .iskra "ABS"              ; 031B
key_exp:
    .iskra "EXP"              ; 031E
key_int:
    .iskra "INT"              ; 0321
key_sqrt:
    .iskra "SQR"              ; 0324
key_hex:
    .iskra "HEX"              ; 0327
key_loop:
    .iskra "ЦИКЛ"             ; 032A
key_string:
    .iskra "STR("             ; 032E
key_stop:
    .iskra "СТОП"             ; 0332
key_edit:
    .iskra "РЕД "             ; 0336
key_run:
    .iskra "СЧЕТ "            ; 033A
key_input:
    .iskra "ВВОД "            ; 033F
key_back:
    .fill 5, $08              ; 0344 5 × $08
key_forward:
    .fill 5, $09              ; 0349 5 × $09
key_output:
    .iskra "ВЫВОД "           ; 034E
key_reset:
    .iskra "СБРОС "           ; 0354
key_jump:
    .iskra "ПЕРЕХ "           ; 035A
key_program:
    .iskra "ПРОГР "           ; 0360
key_print:
    .iskra "ПЕЧАТЬ"           ; 0366
key_select:
    .iskra "СЕЛЕКТ("          ; 036C
key_controls:
    .byte $0C, $18            ; 0373 $0C $18

; Read one character of a keyboard expansion. ПЕЧАТЬ uses offsets $66–$6B.
; Input    expansion_offset (B4), ACC zero
; Output   A5 receives ROM[$0300 + B4]. The caller decrements B5 at $047B.
; Contract · With ACC zero and B4 indexing the expansion pool, return the character in A5 and zero ACC. B4 and B5 stay intact until the caller resumes at $04B1. In quote-limit the two reads at offsets 2 and 3 supply the assignment arrow.
read_key_expansion_char:
    ADD expansion_offset      ; 0375 +В
    TABLE                     ; 0376 ТАБ
    ST key_character          ; 0377 ↑А
    RET                       ; 0378 ВВ

; No recorded target or lookup here. RET ends the reader and the pool ends at
; $0374. As code these bytes could add $80 before $037C, but no entry is known.
    .byte $6C, $23, $7F       ; 0379 –037B retained, purpose unresolved

; observed · Supply code $1E to the editor
; Contract · Submit $1E in ACC to the editor. Return through the common byte handler.
submit_editor_control:
    ADDI $1E                  ; 037C +С
    CALL process_editor_byte  ; 037E ПВ
    RET                       ; 0380 ВВ

; Contract · A2.H selects the first table character. A3.L retains the index for the suffix check.
emit_indexed_token:
    ADD.H A2                  ; 0381 +СА
    ADDI $3C                  ; 0382 +С
    CALL process_table_character ; 0384 ПВ
    ADD.H A2                  ; 0386 +СА
    ST.L A3                   ; 0387 ↑МА
    ADD.L A2                  ; 0388 +МА
    ST A2                     ; 0389 ↑А
    ADD.L A3                  ; 038A +МА
    XORI $08                  ; 038B ДС
    BNW1 .check_indexed_suffix ; 038D УП0
    ADD A2                    ; 038F +А
    ADDI $10                  ; 0390 +С
    ST A2                     ; 0392 ↑А

.check_indexed_suffix:
    ADD.L A3                  ; 0393 +МА
    ADDI $07                  ; 0394 +С
    BNW1 .mask_token_bits ; 0396 УП0
    ADD.L A3                  ; 0398 +МА
    ADDI $52                  ; 0399 +С
    CALL process_table_character ; 039B ПВ

.mask_token_bits:
    CALL begin_mask_a2_with_f8 ; 039D ПВ
    RET                       ; 039F ВВ

read_first_text_byte:
    ADD B2                    ; 03A0 +В
    PAGE                      ; 03A1 УСМ
    ADD [A0]                  ; 03A2 +(А)
    ST A1                     ; 03A3 ↑А

select_page_from_b3:
    ADD B3                    ; 03A4 +В
    PAGE                      ; 03A5 УСМ
    ADD [A2]                  ; 03A6 +(А)
    ST B4                     ; 03A7 ↑В

compare_b4_with_a1:
    ADD B4                    ; 03A8 +В
    SUB A1                    ; 03A9 −А
    BW2 .compare_first_to_second ; 03AA УП2
    ST A1                     ; 03AC ↑А
    ADDK.ST 1                 ; 03AD +К↑
    RET                       ; 03AE ВВ

.compare_first_to_second:
    ADD A1                    ; 03AF +А
    SUB B4                    ; 03B0 −В
    SUBK 1                    ; 03B1 −К
    BW2 return_byte_in_a1     ; 03B2 УП2
    ADD BE                    ; 03B4 +В
    SUBK.ST 1                 ; 03B5 −К↑
    ADD B5                    ; 03B6 +В
    SUBK.ST 1                 ; 03B7 −К↑

check_first_text_length:
    SUB BE                    ; 03B8 −В
    BW2 .check_second_length  ; 03B9 УП2
    SUB B5                    ; 03BB −В
    BW2 .pad_second_with_space ; 03BC УП2
    CALL retreat_both_text_pointers ; 03BE ПВ
    JMP read_first_text_byte  ; 03C0 БП

.check_second_length:
    SUB B5                    ; 03C2 −В
    BW2 mark_comparison_result ; 03C3 УП2
    CALL retreat_second_text_pointer ; 03C5 ПВ ?
    ADD BE                    ; 03C7 +В ?
    ADDK.ST 1                 ; 03C8 +К↑ ?
    ADDI $20                  ; 03C9 +С ?
    ST A1                     ; 03CB ↑А ?
    JMP select_page_from_b3   ; 03CC БП ?

.pad_second_with_space:
    CALL retreat_both_text_pointers ; 03CE ПВ
    ADD B5                    ; 03D0 +В
    ADDK.ST 1                 ; 03D1 +К↑
    ADDI $20                  ; 03D2 +С
    ST B4                     ; 03D4 ↑В
    ADD B2                    ; 03D5 +В
    PAGE                      ; 03D6 УСМ
    ADD [A0]                  ; 03D7 +(А)
    ST A1                     ; 03D8 ↑А
    JMP compare_b4_with_a1    ; 03D9 БП

return_byte_in_a1:
    ST A1                     ; 03DB ↑А
    RET                       ; 03DC ВВ

mark_comparison_result:
    ST A1                     ; 03DD ↑А
    ADDK 1                    ; 03DE +К
    ST.H A1                   ; 03DF ↑СА
    RET                       ; 03E0 ВВ

select_page_from_b2:
    ADD B2                    ; 03E1 +В
    PAGE                      ; 03E2 УСМ
    ADD [A0]                  ; 03E3 +(А)
    ST A1                     ; 03E4 ↑А
    ADD B3                    ; 03E5 +В
    PAGE                      ; 03E6 УСМ
    ADD A1                    ; 03E7 +А
    ST [A2]                   ; 03E8 ↑(А)
    CALL retreat_both_text_pointers ; 03E9 ПВ
    ADD BE                    ; 03EB +В
    SUBK.ST 1                 ; 03EC −К↑

count_text_destination:
    ADD B5                    ; 03ED +В
    SUBK.ST 1                 ; 03EE −К↑
    SUB B5                    ; 03EF −В
    BW2 return_byte_in_a1     ; 03F0 УП2
; ACC zero. BE counts remaining source bytes, B5 counts destination
; positions. With no source left, pad with spaces until B5 reaches zero.
; The cassette reader enters here with BE = B5 = 8, B2 = 1.
copy_or_pad_text:
    SUB BE                    ; 03F2 −В
    BW2 .fill_trailing_space  ; 03F3 УП2
    JMP select_page_from_b2   ; 03F5 БП

.fill_trailing_space:
    ADD B3                    ; 03F7 +В
    PAGE                      ; 03F8 УСМ
    ADDI $20                  ; 03F9 +С
    ST [A2]                   ; 03FB ↑(А)
    CALL retreat_second_text_pointer ; 03FC ПВ
    JMP count_text_destination ; 03FE БП

; Focus · Program navigation · Walk back through stored bytes and inspect packed digits.
.org $0400
; Low seven bits address the pool above. Bit 7 extends the group length by one.
    .byte lo(key_pi)          ; 0400 PI
    .byte lo(key_assign)      ; 0401 =>
    .byte lo(key_sign)        ; 0402 ЗН
    .byte lo(key_gr)          ; 0403 ГР
    .byte lo(key_rg)          ; 0404 РГ
    .byte lo(key_ln)          ; 0405 LN
    .byte lo(key_sin) + extra_character ; 0406 SIN
    .byte lo(key_cos) + extra_character ; 0407 COS
    .byte lo(key_tan) + extra_character ; 0408 TAN
    .byte lo(key_arc) + extra_character ; 0409 ARC
    .byte lo(key_hip) + extra_character ; 040A HIP
    .byte lo(key_abs) + extra_character ; 040B ABS
    .byte lo(key_exp) + extra_character ; 040C EXP
    .byte lo(key_int) + extra_character ; 040D INT
    .byte lo(key_sqrt) + extra_character ; 040E SQR
    .byte lo(key_hex) + extra_character ; 040F HEX
    .byte lo(key_loop)        ; 0410 ЦИКЛ
    .byte lo(key_string)      ; 0411 STR(
    .byte lo(key_stop)        ; 0412 СТОП
    .byte lo(key_edit)        ; 0413 РЕД␠
    .byte lo(key_run) + extra_character ; 0414 СЧЕТ␠
    .byte lo(key_input) + extra_character ; 0415 ВВОД␠
    .byte lo(key_back) + extra_character ; 0416 5 × $08
    .byte lo(key_forward) + extra_character ; 0417 5 × $09
    .byte lo(key_output)      ; 0418 ВЫВОД␠
    .byte lo(key_reset)       ; 0419 СБРОС␠
    .byte lo(key_jump)        ; 041A ПЕРЕХ␠
    .byte lo(key_program)     ; 041B ПРОГР␠
    .byte lo(key_print)       ; 041C ПЕЧАТЬ
    .byte lo(key_select) + extra_character ; 041D СЕЛЕКТ(
    .byte lo(key_controls)    ; 041E $0C $18

; Contract · Retreat the program cursor, fetch A5 and decode its high nibble at $0421.
read_index_from_program:
    CALL previous_program_byte ; 041F ПВ

; observed · A5.H minus six selects a handler at $0424. Selector two adds sixteen before the bounds check.
; Contract · A5.H minus six selects a page-four handler. Direct entry reuses the already fetched byte.
decode_index_by_high_nibble:
    ADD.H A5                  ; 0421 +СА
    ADDI $FA                  ; 0422 +С
    DISPATCH $04              ; 0424 ПК
    .byte lo(read_prior_digit_index) ; 0426 dispatch offset
    .byte lo(use_low_index_digit) ; 0427 dispatch offset
    .byte lo(check_numeric_variable_index) ; 0428 dispatch offset
    .byte lo(combine_reversed_index) ; 0429 dispatch offset

combine_reversed_index:
    CALL read_reverse_digit_index ; 042A ПВ
    ADD A1                    ; 042C +А
    JMP check_one_based_index ; 042D БП

; Dispatch $0424 index $02
check_numeric_variable_index:
    ADDI $10                  ; 042F +С

use_low_index_digit:
    ADD.L A5                  ; 0431 +МА

check_one_based_index:
    ADDK 1                    ; 0432 +К
    ST B4                     ; 0433 ↑В
    BW2 reject_numeric_index_range ; 0434 УП2
    ADD [editor_limit_setting] ; 0436 +Я
    SUB B4                    ; 0438 −В
    ST A0                     ; 0439 ↑А
    BW2 return_digit_index    ; 043A УП2
    CALL report_numeric_index_range ; 043C ПВ · p7-1479

fetch_reversed_index:
    CALL previous_program_byte ; 043E ПВ

read_prior_digit_index:
    CALL read_reverse_digit_index ; 0440 ПВ

return_digit_index:
    RET                       ; 0442 ВВ

; Contract · With ACC zero and B4 indexing the page-four directory, load A5 from ROM[$0400 + B4]. Bit seven adds one character to the base length at $04A9. The low seven bits are the start offset in the $0300 pool. Return zero ACC, leaving both B4 and B5 intact.
read_expansion_descriptor:
    ADD expansion_offset      ; 0443 +В
    TABLE                     ; 0444 ТАБ
    ST key_character          ; 0445 ↑А
    RET                       ; 0446 ВВ

; Contract · ACC zero. Advance the expansion offset B4 modulo 256. Tail-call $04AF for the next byte in A5. The count B5 excludes that byte on return. Both the prompt at $0C33 and the editor at $04DF enter here.
next_key_expansion_char:
    ADD expansion_offset      ; 0447 +В
    ADDK.ST 1                 ; 0448 +К↑
    JMP consume_next_key_character ; 0449 БП

; Contract · From $04CF or $0C19 with ACC zero, keep a character count of one and strip bit seven of the raw contact into A0. The keypad, command row and S107 need no shift test. For a table key set B4 and replace A5. Return the first character after consuming one count or start an expansion. S92–S106 start an operator transfer instead of returning a character.
classify_editor_byte:
    ADDK 1                    ; 044B +К
    ST chars_left             ; 044C ↑В
    ADD contact_byte          ; 044D +А
    ANDI magnitude_mask       ; 044E ∧
    ST key_position           ; 0450 ↑А
    ADD.H key_position        ; 0451 +СА
    ANDI low_nibble_mask      ; 0452 ∧
    BW1 .translate_control_code ; 0454 УП1
    ADD key_position          ; 0456 +А
    XORI final_key_position   ; 0457 ДС
    BW1 translate_last_control ; 0459 УП1
    ADD key_position          ; 045B +А
    ADDI $100 - first_operator_position ; 045C +С
    BW2 select_keyboard_operator ; 045E УП2
    ADD key_position          ; 0460 +А
    ADDI $100 - first_command_position ; 0461 +С
    BW2 .translate_control_code ; 0463 УП2
    ADD contact_byte          ; 0465 +А
    ADDI $80                  ; 0466 +С
    BW2 .rebase_key_code      ; 0468 УП2

.translate_control_code:
    ADD key_position          ; 046A +А
    JMP translate_key_index   ; 046B БП

.rebase_key_code:
; $DB + $F1 adds $CC modulo 256. S17 shifted gives $90,
; so $90 − $34 = $5C. Here the number row starts with plus.
    ADD contact_byte          ; 046D +А
    ADDI $DB                  ; 046E +С

; Entry · Subtract fifteen modulo 256. S107 skips all fifteen operator positions in one step. The shifted number and letter rows have already taken the $DB adjustment.
subtract_key_bias:
    ADDI $F1                  ; 0470 +С

translate_key_index:
    ST key_index              ; 0472 ↑В
    CALL translate_b4_key     ; 0473 ПВ
    ADD key_character         ; 0475 +А
    ADDI $80                  ; 0476 +С
    BW2 classify_expansion_length ; 0478 УП2

; Contract · ACC zero. Consume the character in A5 by decrementing B5 modulo 256. Return with zero ACC and W2 set unless the count wrapped. Callers test B5 again before requesting another character.
consume_key_character:
    ADD chars_left            ; 047A +В
    SUBK.ST 1                 ; 047B −К↑
    RET                       ; 047C ВВ

translate_last_control:
    ADD key_position          ; 047D +А
    JMP subtract_key_bias     ; 047E БП

; $C0 and above pass through. $80, $90 and $A0 select groups of
; two, four and six characters. $B0 selects the control pair at $0373.
classify_expansion_length:
    ADD key_character         ; 0480 +А
    ADDI $40                  ; 0481 +С
    BW2 consume_key_character ; 0483 УП2
    ADD.H key_character       ; 0485 +СА
    XORI $0B                  ; 0486 ДС
    BW1 select_control_pair   ; 0488 УП1
    ADD.H key_character       ; 048A +СА
    XORI $0A                  ; 048B ДС
    BW1 select_six_character_group ; 048D УП1
    ADD.H key_character       ; 048F +СА
    XORI $09                  ; 0490 ДС
    BW1 extend_length_by_two  ; 0492 УП1
    JMP strip_expansion_tag   ; 0494 БП

select_six_character_group:
    ADD key_character         ; 0496 +А
    ADDI $F8                  ; 0497 +С
    ST key_character          ; 0499 ↑А
    ADD chars_left            ; 049A +В
    ADDK.ST 2                 ; 049B +К↑

extend_length_by_two:
    ADD chars_left            ; 049C +В
    ADDK.ST 2                 ; 049D +К↑

strip_expansion_tag:
    ADDI $80                  ; 049E +С
    ADD key_character         ; 04A0 +А

; observed · Store the byte in B4 and increment B5
load_key_expansion:
    ST expansion_offset       ; 04A1 ↑В
    ADD chars_left            ; 04A2 +В
    ADDK.ST 1                 ; 04A3 +К↑
    CALL read_expansion_descriptor ; 04A4 ПВ
    ADD key_character         ; 04A6 +А
    ADDI $80                  ; 04A7 +С
    BW2 extend_key_expansion  ; 04A9 УП2

; observed · Strip the extra-character flag before indexing the character pool.
unpack_expansion_offset:
    ADD key_character         ; 04AB +А
    ANDI magnitude_mask       ; 04AC ∧
    ST expansion_offset       ; 04AE ↑В

; Contract · With ACC zero, read the character at expansion offset B4 via $0375. Jump to $047A to reduce B5 by one. Return the character in A5 with B4 unchanged. See quote-limit for both bytes of the assignment arrow.
consume_next_key_character:
    CALL read_key_expansion_char ; 04AF ПВ
    JMP consume_key_character ; 04B1 БП

select_control_pair:
    ADDI $1E                  ; 04B3 +С
    JMP load_key_expansion    ; 04B5 БП

; Entry · With A5 from $5B–$69 or $DB–$E9, test the full carry on adding $80. Use $A6 for the first register and $35 for the second. BANK selects $36EA to form numbers 1–15 and 16–30. Set A3.low to F and start a line. With no stored target, the transfer reports ОШИБКА 13.
select_keyboard_operator:
    ADD contact_byte         ; 04B7 +А · p7-91
    ADDI $80                  ; 04B8 +С · p7-91
    BW2 .apply_shifted_code   ; 04BA УП2 · p7-91
    ADDI $A6                  ; 04BC +С · p7-91

.apply_operator:
    BANK                      ; 04BE УСП · p7-91
    CALL save_keyboard_operator ; 04BF ПВ · p7-91
    ST.L A3                   ; 04C1 ↑МА · p7-91
    CALL start_new_display_line ; 04C2 ПВ · p7-91
    CALL begin_load_saved_start_into_b0 ; 04C4 ПВ · p7-91

.apply_shifted_code:
    ADDI $35                  ; 04C6 +С · p7-219
    JMP .apply_operator       ; 04C8 БП · p7-219

; observed · Bit seven of the descriptor adds one character to the base length.
extend_key_expansion:
    ADD chars_left            ; 04CA +В
    ADDK.ST 1                 ; 04CB +К↑
    JMP unpack_expansion_offset ; 04CC БП

; observed · Pass ACC through A5 to the character classifier
; Contract · ACC supplies a character or control. Save it in A5, classify it and compare B2 with editor position A1.
process_editor_byte:
    ST A5                     ; 04CE ↑А
    CALL classify_editor_byte ; 04CF ПВ

; The prompt stopped accepting keys at A1 = $EF in quote-limit.
; This writer has a different bound, B2 = 0. It appends =>A01 and $1F.
; Contract · ACC zero. Compare B2 with descending A1 before and after the first page-one store. While B5 is nonzero, expand the next character into A5, store it and retreat A1. Write $31 = 0 on exhaustion or 1 at the bound. B4 advances through the expansion. ACC returns zero.
check_editor_space:
    ADD B2                    ; 04D1 +В
    SUB A1                    ; 04D2 −А
    BW2 .set_editor_state     ; 04D3 УП2
    BANK                      ; 04D5 УСП
    CALL write_editor_byte_and_step ; 04D6 ПВ
    ADD B2                    ; 04D8 +В
    SUB A1                    ; 04D9 −А
    BW2 .set_editor_state     ; 04DA УП2

.check_remaining_keys:
    SUB chars_left            ; 04DC −В
    BW2 .clear_editor_work    ; 04DD УП2
    CALL next_key_expansion_char ; 04DF ПВ
    BANK                      ; 04E1 УСП
    CALL write_editor_byte_and_step ; 04E2 ПВ
    ADD B2                    ; 04E4 +В
    SUB A1                    ; 04E5 −А
; After a continuation byte, only an exact match borrows here.
; This differs from the initial unsigned comparison at $04D3.
    SUBK 1                    ; 04E6 −К
    BW2 .check_remaining_keys ; 04E7 УП2

.set_editor_state:
    ADDK 1                    ; 04E9 +К ?

.clear_editor_work:
    ST [$31]                  ; 04EA ↑Я
    RET                       ; 04EC ВВ

; observed · Decrement B2:A0 then B3:A2, borrowing into each page on offset wrap.
retreat_both_text_pointers:
    ADD A0                    ; 04ED +А
    SUBK.ST 1                 ; 04EE −К↑
    BW2 retreat_second_text_pointer ; 04EF УП2
    ADD B2                    ; 04F1 +В
    SUBK.ST 1                 ; 04F2 −К↑

; Contract · Subtract one from B3:A2. A low-byte borrow decrements B3.
retreat_second_text_pointer:
.scope
.reg text_offset, A2
.reg text_page, B3
    ADD text_offset           ; 04F3 +А
    SUBK.ST 1                 ; 04F4 −К↑
    BW2 .done                 ; 04F5 УП2
    ADD text_page             ; 04F7 +В
    SUBK.ST 1                 ; 04F8 −К↑

.done:
    RET                       ; 04F9 ВВ
.endscope

prepare_editor_destination:
    CALL prepare_second_destination ; 04FA ПВ
    CALL load_b3_into_a4      ; 04FC ПВ

reject_numeric_index_range:
    CALL report_numeric_index_range ; 04FE ПВ ?

; Focus · Messages · Start with the error text and follow its reader to the display.
.org $0500
; Message pool at $0500. B4 supplies the offset and A4 counts characters.
message_error:
    .iskra "ОШИБКА "          ; 0500
message_not_completed:
    .iskra "НЕ ВЫПОЛНЕН"      ; 0507 jump-skipped reads all eleven, jump-taken starts at $050A
message_free_memory:
    .iskra "СВОБОДНАЯ ПАМЯТЬ=" ; 0512
message_stop:
    .iskra "ОСТАНОВ"          ; 0523

; observed · ЛИСТ enters with ACC zero. Add 6 + 3 + 1 and fall through for 17 characters in A4.
; Contract · ЛИСТ from $1A1D, ACC zero → A4 = 17. Fall through $052E after adding ten.
set_free_memory_message_length:
    ADDI $06                  ; 052A +С
set_not_completed_length:
    ADDK 3                    ; 052C +К
set_completed_length:
    ADDK 1                    ; 052D +К

; observed · Direct entry with ACC zero counts seven characters for ОШИБКА or ОСТАНОВ. Fallthrough adds seven to ACC.
; Contract · ОСТАНОВ and ОШИБКА enter directly with zero → A4 = 7. ЛИСТ shares the final seven.
set_short_message_length:
    ADDI short_message_length ; 052E +С
    ST message_length         ; 0530 ↑А
    RET                       ; 0531 ВВ

; observed · With ACC zero, skip the 17 free-memory characters in addition to the shared prefix. B4 becomes $23.
; Contract · ОСТАНОВ → B4 = $23. Skip the 17 characters of the ЛИСТ message before the shared offset.
select_stop_message:
    ADDI free_memory_length   ; 0532 +С

; observed · Direct entry adds 8 + 3 + 7 to zero for offset $12. From $0532 it adds the same displacement to 17.
; Contract · ЛИСТ from $1A1F, ACC zero → B4 = $12. Offsets count from $0500.
select_free_memory_message:
    ADDI $08                  ; 0534 +С
select_completed_message:
    ADDK 3                    ; 0536 +К
select_not_completed_message:
    ADDI short_message_length ; 0537 +С

; observed · Save ACC in B4. The error path at $0730 enters with zero to select ОШИБКА.
; Contract · ACC → B4. From $0730, zero selects ОШИБКА at $0500.
set_message_offset:
    ST message_offset         ; 0539 ↑В
    RET                       ; 053A ВВ

; Contract · Read display_columns and return the last zero-based column in B4.
set_column_limit:
.scope
.reg last_column, B4
    ADD [display_columns]     ; 053B +Я
    SUBK 1                    ; 053D −К
    ST last_column            ; 053E ↑В
    RET                       ; 053F ВВ
.endscope

; observed · Fill the editor and reduce A1 by eleven
blank_and_back_up_editor:
    CALL fill_editor_with_spaces ; 0540 ПВ
    ADD A1                    ; 0542 +А
    ADDI $F5                  ; 0543 +С
    ST A1                     ; 0545 ↑А
    RET                       ; 0546 ВВ

; observed · Read a byte of ОШИБКА, СВОБОДНАЯ ПАМЯТЬ or ОСТАНОВ into A5.
read_message_character:
    ADD message_offset        ; 0547 +В
    TABLE                     ; 0548 ТАБ
    ST message_character      ; 0549 ↑А
    RET                       ; 054A ВВ

; observed · Set A7 to one and copy A4 characters from $0500 + B4 into the descending editor buffer.
copy_message_to_editor:
    ADDK to_editor            ; 054B +К

; observed · Save ACC in A7. Zero selects display output and one selects the editor. Consume A4 characters from $0500 + B4.
emit_message_span:
    ST message_destination    ; 054C ↑А

.next_message_char:
    CALL read_message_character ; 054D ПВ
    CALL route_character_by_destination ; 054F ПВ
    ADD message_length        ; 0551 +А
    SUBK.ST 1                 ; 0552 −К↑
    SUB message_length        ; 0553 −А
    BW2 .done                 ; 0554 УП2
    ADD message_offset        ; 0556 +В
    ADDK.ST 1                 ; 0557 +К↑
    JMP .next_message_char    ; 0558 БП

.done:
    RET                       ; 055A ВВ

locate_saved_field:
    SUBK 1                    ; 055B −К
    SUB.L A5                  ; 055C −МА
    SUB.L A5                  ; 055D −МА
    ADD [saved_position_low]  ; 055E +Я
    ST A0                     ; 0560 ↑А
    BW2 .use_saved_position_page ; 0561 УП2
    SUBK 1                    ; 0563 −К

.use_saved_position_page:
    ADD [saved_position_page] ; 0564 +Я
    ST A2                     ; 0566 ↑А
    ADD A2                    ; 0567 +А
    PAGE                      ; 0568 УСМ
    SUB [A0]                  ; 0569 −(А)
    BW2 .mark_found           ; 056A УП2
    ADD [A0]                  ; 056C +(А)
    ST BD                     ; 056D ↑В
    ADD A0                    ; 056E +А
    SUBK.ST 1                 ; 056F −К↑
    BW2 .read_target_offset   ; 0570 УП2
    SUBK 1                    ; 0572 −К · p7-1377
    ADD A2                    ; 0573 +А · p7-1377
    PAGE                      ; 0574 УСМ · p7-1377

.read_target_offset:
    ADD [A0]                  ; 0575 +(А)
    ST A7                     ; 0576 ↑А
    JMP .save_match           ; 0577 БП

.mark_found:
    ADDK 1                    ; 0579 +К

.save_match:
    ST [target_flag]          ; 057A ↑Я
    RET                       ; 057C ВВ

; observed · Call the shared cursor setter from the editor
reset_cursor_for_edit:
    CALL set_cursor_at_ram_limit ; 057D ПВ

.increment_line_number:
    CALL increment_line_number ; 057F ПВ
    CALL save_program_position ; 0581 ПВ
    ADD [cursor_snapshot_page] ; 0583 +Я
    ST BF                     ; 0585 ↑В
    ADD [position_page]       ; 0586 +Я
    SUB BF                    ; 0588 −В
    SUBK 1                    ; 0589 −К
    BW2 .increment_line_number ; 058A УП2
    ADD [cursor_snapshot_low] ; 058C +Я
    ST BF                     ; 058E ↑В
    ADD [position_low]        ; 058F +Я
    SUB BF                    ; 0591 −В
    SUBK 1                    ; 0592 −К
    BW2 .increment_line_number ; 0593 УП2
    CALL prepare_and_fill_editor ; 0595 ПВ
    RET                       ; 0597 ВВ

check_editor_cursor:
    CALL compare_cursor_offset ; 0598 ПВ
    ADD BF                    ; 059A +В
    SUBK 1                    ; 059B −К
    BW2 .start_cursor_scan    ; 059C УП2
    CALL previous_program_byte ; 059E ПВ · jump-short
    ADD A5                    ; 05A0 +А · jump-short
    XORI $12                  ; 05A1 ДС · jump-short
    BNW1 resume_previous_program_byte ; 05A3 УП0 · jump-short
    ADDK 2                    ; 05A5 +К · jump-short

.start_cursor_scan:
    ST.H A3                   ; 05A6 ↑СА
    CALL initialize_program_cursor ; 05A7 ПВ
    CALL initialize_statement_scan ; 05A9 ПВ
    CALL initialize_editor_pair_scan ; 05AB ПВ
    CALL load_b9_into_a0      ; 05AD ПВ
    CALL set_cursor_at_ram_limit ; 05AF ПВ
    CALL clear_line_state     ; 05B1 ПВ

; Static call candidate. Bank selection and return path need a trace.
begin_load_saved_start_into_b0:
    CALL restore_math_registers ; 05B3 ПВ · p7-91
    CALL set_statement_scan_mode ; 05B5 ПВ · p7-91
    PAGE                      ; 05B7 УСМ ?

resume_previous_program_byte:
    CALL previous_program_byte ; 05B8 ПВ ?
    SUBK 1                    ; 05BA −К ?
    ST.L A3                   ; 05BB ↑МА ?
    ADD A5                    ; 05BC +А ?
    ST [$10]                  ; 05BD ↑Я ?
    CALL compare_cursor_offset ; 05BF ПВ ?
    SUB BF                    ; 05C1 −В ?
    BNW1 set_statement_scan_mode ; 05C2 УП0 ?
    ADDK 2                    ; 05C4 +К ?

; Static call candidate. Bank selection and return path need a trace.
set_statement_scan_mode:
    ST.H A3                   ; 05C5 ↑СА · p7-91
    CALL initialize_program_cursor ; 05C6 ПВ · p7-91
    CALL initialize_statement_scan ; 05C8 ПВ · p7-91
    ADD [$10]                 ; 05CA +Я · p7-91
    ST A5                     ; 05CC ↑А · p7-91
    PAGE                      ; 05CD УСМ · p7-91
    PAGE                      ; 05CE УСМ · p7-91
    PAGE                      ; 05CF УСМ · p7-91
    CALL reject_empty_subroutine_key ; 05D0 ПВ · p7-91
    ADD [target_flag]         ; 05D2 +Я · p7-91
    SUBK 1                    ; 05D4 −К · p7-91
    BNW1 reject_missing_target ; 05D5 УП0 · p7-91
    CALL read_program_byte_at_cursor ; 05D7 ПВ ?
    ADD A5                    ; 05D9 +А ?
    ST [line_state]           ; 05DA ↑Я ?
    CALL previous_program_byte ; 05DC ПВ ?
    ADD A5                    ; 05DE +А ?
    ST [cursor_snapshot_page] ; 05DF ↑Я ?
    CALL previous_program_byte ; 05E1 ПВ ?
    ADD A5                    ; 05E3 +А ?
    ST [cursor_snapshot_low]  ; 05E4 ↑Я ?
    ADDI $EF                  ; 05E6 +С ?
    ST [return_stack_cursor]  ; 05E8 ↑Я ?
    ADD A7                    ; 05EA +А ?
    ST [saved_position_low]   ; 05EB ↑Я ?
    ADD BD                    ; 05ED +В ?
    ST [saved_position_page]  ; 05EE ↑Я ?
    ADD A5                    ; 05F0 +А ?
    ST A7                     ; 05F1 ↑А ?
    ADD [cursor_snapshot_page] ; 05F2 +Я ?
    ST BD                     ; 05F4 ↑В ?

load_ef_into_return_stack_cursor:
    ADDI $EF                  ; 05F5 +С
    ST [return_stack_cursor]  ; 05F7 ↑Я
    CALL add_three_to_input_mode ; 05F9 ПВ
    PAGE                      ; 05FB УСМ ?
    PAGE                      ; 05FC УСМ ?

reject_missing_target:
    CALL report_missing_target ; 05FD ПВ · p7-91
    .byte $00                 ; 05FF unclassified

; Focus · Character processing · Trace the selected table character through the editor.
.org $0600
    .byte $B9                 ; 0600 lookup via $0662
    .byte $B9                 ; 0601 unclassified
    .byte $B9                 ; 0602 lookup
    .byte $B8, $B8, $B8       ; 0603 unclassified
    .byte $BB, $AD, $AD, $C2  ; 0606 lookup
    .byte $3B                 ; 060A lookup via $0662
    .byte $3B                 ; 060B lookup via $0662
    .byte $0C                 ; 060C lookup
    .byte $0B                 ; 060D lookup via $0662
    .byte $0E                 ; 060E lookup via $0662
    .byte $0D                 ; 060F lookup via $0662
    .byte $B0                 ; 0610 lookup via $0662
    .byte $9A                 ; 0611 unclassified
    .byte $C6                 ; 0612 lookup
    .byte $21                 ; 0613 lookup via $0662
    .byte $0C, $0B            ; 0614 lookup
    .byte $0E                 ; 0616 lookup via $0662
    .byte $1F, $AA, $9B       ; 0617 lookup
    .byte $9D                 ; 061A lookup via $0662
    .byte $9E                 ; 061B lookup via $0662
    .byte $2B, $2A            ; 061C lookup
    .byte $0F                 ; 061E unclassified
    .byte $92, $00, $01, $02, $03, $04, $05, $06 ; 061F lookup
    .byte $07, $08, $09, $0A  ; 0627 lookup
    .byte $30, $3B, $31, $31  ; 062B unclassified
    .byte $43, $AA            ; 062F lookup
    .byte $27                 ; 0631 unclassified
    .byte $B6                 ; 0632 lookup
    .byte $C4                 ; 0633 lookup via $0662
    .byte $A9                 ; 0634 lookup via $0662
    .byte $26                 ; 0635 lookup via $0662
    .byte $AB                 ; 0636 lookup via $0662
    .byte $29                 ; 0637 lookup via $0662
    .byte $23                 ; 0638 lookup via $0662
    .byte $24                 ; 0639 lookup via $0662
    .byte $25                 ; 063A lookup via $0662
    .byte $28                 ; 063B lookup
    .byte $A6, $A7            ; 063C unclassified
    .byte $A8                 ; 063E lookup via $0662
    .byte $22, $B7            ; 063F unclassified
    .byte $44, $45, $3A, $3A, $3A, $BB, $21, $0C ; 0641 lookup
    .byte $0B                 ; 0649 lookup via $0662
    .byte $0E                 ; 064A lookup via $0662
    .byte $1F                 ; 064B lookup via $0662
    .byte $3A, $3B            ; 064C unclassified
    .byte $44                 ; 064E lookup
    .byte $3A, $3B, $44       ; 064F unclassified
    .byte $3B, $0E, $2A, $2A  ; 0652 lookup
    .byte $44                 ; 0656 lookup via $0662
    .byte $3B                 ; 0657 lookup via $0662
    .byte $43                 ; 0658 unclassified
    .byte $3A, $02, $45, $44, $3A, $3A ; 0659 lookup
    .byte $3A                 ; 065F lookup via $0662
    .byte $3A                 ; 0660 lookup via $0662
    .byte $3A                 ; 0661 lookup via $0662

; observed · Look up ACC in this page and send it to the editor
; Contract · ACC indexes page $06. Pass the selected character to the common editor handler.
process_table_character:
    TABLE                     ; 0662 ТАБ
    CALL process_editor_byte  ; 0663 ПВ
    RET                       ; 0665 ВВ

initialize_editor_pair_scan:
    ST A0                     ; 0666 ↑А
    ADDK 2                    ; 0667 +К
    ST BF                     ; 0668 ↑В
    ADD [saved_program_a2]    ; 0669 +Я
    ST A2                     ; 066B ↑А
    ADD B9                    ; 066C +В
    ST A1                     ; 066D ↑А
    ADDI $20                  ; 066E +С

save_a5_then_compare_a0_with_a1:
    ST A5                     ; 0670 ↑А
    CALL fill_backwards       ; 0671 ПВ
    RET                       ; 0673 ВВ

; observed · Test W2 before subtracting two from BE
adjust_be_on_no_carry:
    BW2 .check_length         ; 0674 УП2
    ADD BE                    ; 0676 +В
    SUBK.ST 2                 ; 0677 −К↑
    ADD A6                    ; 0678 +А
    SUBK 1                    ; 0679 −К
    SUB BE                    ; 067A −В
    BW2 .done                 ; 067B УП2

.bad_length:
    CALL report_string_length_mismatch ; 067D ПВ · p7-1461

.check_length:
    ADD BE                    ; 067F +В
    SUBK 2                    ; 0680 −К
    BW2 .bad_length           ; 0681 УП2
    SUB A6                    ; 0683 −А
    BW2 .done                 ; 0684 УП2
    SUB BE                    ; 0686 −В ?
    BW2 .done                 ; 0687 УП2 ?
    CALL report_string_length_mismatch ; 0689 ПВ ?

.done:
    RET                       ; 068B ВВ

; observed · Select the device via $7E then issue commands two and thirteen
acknowledge_keyboard:
    ADD [selected_input]      ; 068C +Я
    XCHG                      ; 068E Обмен
    ST A0                     ; 068F ↑А
    CALL issue_keyboard_command ; 0690 ПВ
    ADDK 2                    ; 0692 +К
    IO                        ; 0693 Вызов
    ST A0                     ; 0694 ↑А
    ADDI $0D                  ; 0695 +С
    IO                        ; 0697 Вызов
    ST A0                     ; 0698 ↑А
    RET                       ; 0699 ВВ

begin_inner_limit:
    CALL load_inner_limit     ; 069A ПВ
    ADD.H A3                  ; 069C +СА
    XORI $01                  ; 069D ДС
    BW1 .prompt               ; 069F УП1
    RET                       ; 06A1 ВВ

.prompt:
    CALL enter_prompt         ; 06A2 ПВ

save_scan_digit:
    ST BA                     ; 06A4 ↑В
    ST B6                     ; 06A5 ↑В
    ADD.H A3                  ; 06A6 +СА
    ST [saved_a3_digit]       ; 06A7 ↑Я
    RET                       ; 06A9 ВВ

; Static call candidate. Bank selection and return path need a trace.
restore_a3_digit:
    ADD [saved_a3_digit]      ; 06AA +Я ?
    ST.H A3                   ; 06AC ↑СА ?
    RET                       ; 06AD ВВ ?
    .byte $24, $47, $72, $2E, $B5, $13, $DD, $24 ; 06AE unclassified
    .byte $47, $3B            ; 06B6 unclassified

save_input_offset:
    ST [saved_input_offset]   ; 06B8 ↑Я
    CALL start_next_numbered_line ; 06BA ПВ

; observed · Issue IO and test W1 for failure
issue_keyboard_command:
    IO                        ; 06BC Вызов
    ST A0                     ; 06BD ↑А
    BNW1 .reject_keyboard_missing ; 06BE УП0
    RET                       ; 06C0 ВВ

.reject_keyboard_missing:
    CALL report_keyboard_missing ; 06C1 ПВ ?
    PAGE                      ; 06C3 УСМ ?
    ADD.H [A5]                ; 06C4 +С(А) ?
    RET                       ; 06C5 ВВ ?

; Static call candidate. Bank selection and return path need a trace.
snapshot_editor_offset:
    ADD A7                    ; 06C6 +А ?
    ST B2                     ; 06C7 ↑В ?
    CALL restore_math_registers ; 06C8 ПВ ?
    RET                       ; 06CA ВВ ?

; Static call candidate. Bank selection and return path need a trace.
begin_increment_line_number:
    CALL increment_line_number ; 06CB ПВ · p7-780
    ADDK 1                    ; 06CD +К · p7-780
    ST.H A3                   ; 06CE ↑СА · p7-780
    CALL report_missing_target ; 06CF ПВ · p7-780

check_cursor_offset:
    CALL compare_cursor_offset ; 06D1 ПВ
    SUB BF                    ; 06D3 −В
    BNW1 .save_and_reset_cursor ; 06D4 УП0
    SUBK 1                    ; 06D6 −К · word-print

.save_and_reset_cursor:
    ST BF                     ; 06D7 ↑В
    CALL initialize_program_cursor ; 06D8 ПВ

.repeat:
    CALL restore_line_and_compare ; 06DA ПВ
    ADD [$3A]                 ; 06DC +Я
    XORI $00                  ; 06DE ДС
    BNW1 begin_increment_line_number ; 06E0 УП0
    CALL increment_line_number ; 06E2 ПВ
    CALL save_program_position ; 06E4 ПВ
    ADD BF                    ; 06E6 +В
    ADDK 1                    ; 06E7 +К
    BW1 .check_start          ; 06E8 УП1
    CALL prepare_and_fill_editor ; 06EA ПВ

.check_start:
    CALL load_saved_start_into_a4 ; 06EC ПВ
    SUB.L A3                  ; 06EE −МА
    BW1 .repeat               ; 06EF УП1
    ADD BF                    ; 06F1 +В
    ADDK 1                    ; 06F2 +К
    BW1 resume_prepare_editor_output ; 06F3 УП1
    CALL increment_line_number ; 06F5 ПВ
    CALL compare_line_position ; 06F7 ПВ
    CALL enter_prompt         ; 06F9 ПВ

resume_prepare_editor_output:
    CALL prepare_editor_output ; 06FB ПВ · word-print
    PAGE                      ; 06FD УСМ ?
    PAGE                      ; 06FE УСМ ?
    .byte $00                 ; 06FF unclassified

; Focus · Error reporting · Follow the command number into the diagnostic path.
.org $0700
    .byte $00                 ; 0700 lookup
    .byte $01, $02            ; 0701 unclassified
    .byte $03, $04            ; 0703 lookup
    .byte $05, $06, $07, $08, $09, $3A, $39, $43 ; 0705 unclassified
    .byte $BF, $30, $B7       ; 070D unclassified

; observed · Add the last five increments and store the complete error code in BE
finish_error_code:
    ADDK 1                    ; 0710 +К
    ADDK 1                    ; 0711 +К

; inferred · ОШИБКА 3 · numbered command with ACC zero. Table 16, pp. 145–146.
report_numbered_command:
    ADDK 1                    ; 0712 +К

; observed · ОШИБКА 2 · program entry overflow with ACC zero. Table 16, pp. 145–146.
report_program_entry_overflow:
    ADDK 1                    ; 0713 +К

; observed · ОШИБКА 1 · syntax with ACC zero. Table 16, pp. 145–146.
report_syntax:
    ADDK 1                    ; 0714 +К
    ST BE                     ; 0715 ↑В
    ST BF                     ; 0716 ↑В
    CALL check_editor_flags   ; 0717 ПВ
    ADD [saved_input_offset]  ; 0719 +Я
    SUB BE                    ; 071B −В
    SUBK 1                    ; 071C −К
    BW2 .set_column_limit     ; 071D УП2
    ADD [saved_input_byte]    ; 071F +Я
    ST A5                     ; 0721 ↑А
    ST B4                     ; 0722 ↑В
    CALL compare_statement_flag ; 0723 ПВ

.set_column_limit:
    CALL set_column_limit     ; 0725 ПВ
    ADDI $0A                  ; 0727 +С
    ST B5                     ; 0729 ↑В
    CALL output_counted_run   ; 072A ПВ
    CALL set_short_message_length ; 072C ПВ
    CALL use_saved_editor_offset ; 072E ПВ
    CALL set_message_offset   ; 0730 ПВ
    CALL emit_message_span    ; 0732 ПВ
    CALL binary_to_packed_decimal ; 0734 ПВ
    CALL emit_packed_decimal  ; 0736 ПВ
    CALL last_display_column  ; 0738 ПВ
    ADD [saved_editor_b2]     ; 073A +Я
    ADDI $FA                  ; 073C +С
    BW2 resume_test_a3_w1     ; 073E УП2
    RET                       ; 0740 ВВ

save_editor_b2:
    ADD B2                    ; 0741 +В
    ST [saved_editor_b2]      ; 0742 ↑Я
    CALL fill_editor_with_spaces ; 0744 ПВ
    CALL set_column_limit     ; 0746 ПВ
    ADDK 1                    ; 0748 +К
    ST BE                     ; 0749 ↑В
    SUBK 1                    ; 074A −К
    ST [workspace_offset]     ; 074B ↑Я
    ADDI $3D                  ; 074D +С
    BANK                      ; 074F УСП
    CALL store_workspace_byte ; 0750 ПВ
    ADD [saved_editor_b2]     ; 0752 +Я
    ST B2                     ; 0754 ↑В
    BANK                      ; 0755 УСП
    CALL extract_grammar_count ; 0756 ПВ
    BANK                      ; 0758 УСП
    CALL branch_on_translation_class ; 0759 ПВ
    ADD A1                    ; 075B +А
    ST B2                     ; 075C ↑В
    CALL prepare_editor_index ; 075D ПВ
    RET                       ; 075F ВВ

; observed · Call the blanking helper before adjusting A1
prepare_and_fill_editor:
    CALL blank_editor_and_set_bound ; 0760 ПВ

; observed · Set A1 from the adjusted display count
prepare_editor_index:
    CALL emit_buffered_line   ; 0762 ПВ
    CALL last_display_column  ; 0764 ПВ
    RET                       ; 0766 ВВ

; observed · Subtract the low nibble of A5 from the decremented index
; Contract · With ACC zero, read index $FF minus A5.L into A1 through A2 on page zero.
read_reverse_digit_index:
    SUBK 1                    ; 0767 −К
    SUB.L A5                  ; 0768 −МА
    ST A2                     ; 0769 ↑А
    PAGE                      ; 076A УСМ
    ADD [A2]                  ; 076B +(А)
    ST A1                     ; 076C ↑А
    RET                       ; 076D ВВ

; observed · Write $20 through A1 on page one until the bound in A4
; Contract · Select page one, start A1 at zero and fill the editor with spaces. A4 holds the bound.
fill_editor_with_spaces:
.scope
.reg buffer_offset, A1
.reg fill_limit, A4
    SUBK 1                    ; 076E −К
    ST fill_limit             ; 076F ↑А
    ADDK 1                    ; 0770 +К
    PAGE                      ; 0771 УСМ
    ST buffer_offset          ; 0772 ↑А

.write_space:
    ADDI $20                  ; 0773 +С
    ST [buffer_offset]        ; 0775 ↑(А)
    ADD buffer_offset         ; 0776 +А
    SUB fill_limit            ; 0777 −А
    BW2 .save_boundary        ; 0778 УП2
    ADD buffer_offset         ; 077A +А
    ADDK.ST 1                 ; 077B +К↑
    JMP .write_space          ; 077C БП

.save_boundary:
    ADD buffer_offset         ; 077E +А
    ST B2                     ; 077F ↑В
.endscope
    RET                       ; 0780 ВВ

measure_editor_span:
    ADD A1                    ; 0781 +А
    SUB B2                    ; 0782 −В
    ST B0                     ; 0783 ↑В
    ADD B0                    ; 0784 +В
    ST B1                     ; 0785 ↑В
    RET                       ; 0786 ВВ

expand_program_nibble:
    CALL previous_program_byte ; 0787 ПВ
    ADD.L A5                  ; 0789 +МА
    ST.L A2                   ; 078A ↑МА
    ADD.H A5                  ; 078B +СА
    TABLE                     ; 078C ТАБ
    CALL process_editor_byte  ; 078D ПВ
    ADD.L A2                  ; 078F +МА
    TABLE                     ; 0790 ТАБ
    CALL process_editor_byte  ; 0791 ПВ
    RET                       ; 0793 ВВ

editor_copy_tail:
    BANK                      ; 0794 УСП
    CALL copy_tail            ; 0795 ПВ
    ADDK 2                    ; 0797 +К
    ST A2                     ; 0798 ↑А
    ST A1                     ; 0799 ↑А
    CALL read_output_limit    ; 079A ПВ
    JMP .save_window_position ; 079C БП
    .byte $3F, $3F, $3F       ; 079E unclassified

.save_window_position:
    CALL advance_window_by_stride ; 07A1 ПВ
    ADD A1                    ; 07A3 +А
    ST B9                     ; 07A4 ↑В
    ADD A2                    ; 07A5 +А
    ST [saved_program_a2]     ; 07A6 ↑Я
    CALL initialize_editor_pair_scan ; 07A8 ПВ

copy_tail_and_restore_offsets:
    BANK                      ; 07AA УСП
    CALL copy_tail            ; 07AB ПВ
    ADD B9                    ; 07AD +В
    ST A1                     ; 07AE ↑А
    ADD [saved_program_a2]    ; 07AF +Я
    ST A2                     ; 07B1 ↑А
    ADD [editor_limit_setting] ; 07B2 +Я
    ST B5                     ; 07B4 ↑В
    ORI $07                   ; 07B5 ∨
    SUB B1                    ; 07B7 −В
    ST A0                     ; 07B8 ↑А
    CALL advance_window_by_stride ; 07B9 ПВ
    ADD A1                    ; 07BB +А
    ST [tail_low]             ; 07BC ↑Я
    ADD A2                    ; 07BE +А
    ST [tail_high]            ; 07BF ↑Я
    ADD A1                    ; 07C1 +А
    ST B6                     ; 07C2 ↑В
    ADD A2                    ; 07C3 +А
    ST B0                     ; 07C4 ↑В
    ADD A1                    ; 07C5 +А
    ST B7                     ; 07C6 ↑В
    ADD A2                    ; 07C7 +А
    ST BB                     ; 07C8 ↑В
    CALL load_b9_into_a0      ; 07C9 ПВ
    RET                       ; 07CB ВВ

; observed · Compare $38 and $37 with BA and the saved BC
; Contract · Compare the saved line position with the cursor in BA:BC. Copy B6 and BC into A0 and A4 first.
compare_line_position:
    ADD B6                    ; 07CC +В
    ST A0                     ; 07CD ↑А
    ADD BC                    ; 07CE +В
    ST A4                     ; 07CF ↑А

.use_line_position_page:
    ADD [line_position_page]  ; 07D0 +Я
    SUB BA                    ; 07D2 −В
    SUBK 1                    ; 07D3 −К
    BW2 .copy_paged_byte      ; 07D4 УП2
    ADD [line_position_low]   ; 07D6 +Я
    SUB A4                    ; 07D8 −А
    SUBK 1                    ; 07D9 −К
    BW2 .copy_paged_byte      ; 07DA УП2
    PAGE                      ; 07DC УСМ
    ADD A0                    ; 07DD +А
    ST B7                     ; 07DE ↑В
    ADD B0                    ; 07DF +В
    ST BB                     ; 07E0 ↑В
    ADD A0                    ; 07E1 +А
    ST B6                     ; 07E2 ↑В
    ADD A4                    ; 07E3 +А
    ST BC                     ; 07E4 ↑В
    RET                       ; 07E5 ВВ

.copy_paged_byte:
    ADD BA                    ; 07E6 +В
    PAGE                      ; 07E7 УСМ
    ADD [A4]                  ; 07E8 +(А)
    ST A2                     ; 07E9 ↑А
    ADD B0                    ; 07EA +В
    PAGE                      ; 07EB УСМ
    ADD A2                    ; 07EC +А
    ST [A0]                   ; 07ED ↑(А)
    ADD A0                    ; 07EE +А
    ADDK.ST 1                 ; 07EF +К↑
    BW2 .advance_pages        ; 07F0 УП2
    SUBK 1                    ; 07F2 −К

.advance_pages:
    ADD B0                    ; 07F3 +В
    ADDK.ST 1                 ; 07F4 +К↑
    ADD A4                    ; 07F5 +А
    ADDK.ST 1                 ; 07F6 +К↑
    BW2 .increment_ba         ; 07F7 УП2
    SUBK 1                    ; 07F9 −К

.increment_ba:
    ADD BA                    ; 07FA +В
    ADDK.ST 1                 ; 07FB +К↑
    JMP .use_line_position_page ; 07FC БП

resume_test_a3_w1:
    CALL test_a3_w1           ; 07FE ПВ

; Focus · Output conversion · Compare the two character biases before emission.
.org $0800

editor_output_with_bias_fourteen:
    CALL output_with_bias_fourteen ; 0800 ПВ
    JMP finish_biased_output  ; 0802 БП

begin_output_with_bias_fifteen:
    CALL output_with_bias_fifteen ; 0804 ПВ

finish_biased_output:
    CALL output_with_bias_three ; 0806 ПВ
    RET                       ; 0808 ВВ

; observed · Test B4 before decrementing the remaining count
decrement_output_count:
    SUB B4                    ; 0809 −В
    BW2 start_new_display_line ; 080A УП2

; observed · B4 tracks remaining output columns. The newline path reloads the display width before this decrement.
consume_output_column:
    ADD B4                    ; 080C +В
    SUBK.ST 1                 ; 080D −К↑
    RET                       ; 080E ВВ

; observed · Emit CR and LF then reload B4 from $45
start_new_display_line:
    CALL output_carriage_return ; 080F ПВ
    CALL output_line_feed     ; 0811 ПВ
    ADD [display_columns]     ; 0813 +Я
    ST B4                     ; 0815 ↑В
    JMP consume_output_column ; 0816 БП

output_counted_run:
    SUB B5                    ; 0818 −В
    BW2 .done                 ; 0819 УП2
    ADD B5                    ; 081B +В
    SUBK.ST 1                 ; 081C −К↑
    CALL output_with_bias_nine ; 081D ПВ
    CALL decrement_output_count ; 081F ПВ
    JMP output_counted_run    ; 0821 БП

.done:
    RET                       ; 0823 ВВ

; Contract · Preserve A5 in A2 and inspect the upper two bits before routing the character.
classify_output_character:
    ADD A5                    ; 0824 +А
    ST A2                     ; 0825 ↑А
    ADD.H A5                  ; 0826 +СА
    ANDI $0C                  ; 0827 ∧
    BW1 emit_and_route_character ; 0829 УП1
    SUB.H A5                  ; 082B −СА
    ADDK 4                    ; 082C +К
    BW1 begin_process_editor_byte_with_b7 ; 082D УП1
    CALL emit_indexed_token   ; 082F ПВ

finish_load_a5_into_a2:
    RET                       ; 0831 ВВ

emit_and_route_character:
    ADD A5                    ; 0832 +А
    CALL process_table_character ; 0833 ПВ
    ADD.H A2                  ; 0835 +СА
    DISPATCH $08              ; 0836 ПК
    .byte lo(process_editor_byte_with_2a) ; 0838 dispatch offset
    .byte lo(test_low_digit)  ; 0839 dispatch offset
    .byte lo(dispatch_extended_digit) ; 083A dispatch offset
    .byte lo(test_a2_low)     ; 083B dispatch offset

process_editor_byte_with_2a:
    ADDI $2A                  ; 083C +С
    CALL process_editor_byte  ; 083E ПВ
    RET                       ; 0840 ВВ

; Dispatch $0836 index $01
test_low_digit:
    ADD.L A2                  ; 0841 +МА
    ADDK 1                    ; 0842 +К
    BNW1 finish_load_a5_into_a2 ; 0843 УП0
    CALL fetch_previous_minus_one ; 0845 ПВ
    SUB A5                    ; 0847 −А
    BW2 .emit_biased_byte     ; 0848 УП2

.previous_program_byte:
    CALL previous_program_byte ; 084A ПВ
    PAGE                      ; 084C УСМ
    CALL check_editor_space   ; 084D ПВ
    ADD A2                    ; 084F +А
    SUBK.ST 1                 ; 0850 −К↑
    BW2 .previous_program_byte ; 0851 УП2

.emit_biased_byte:
    ADDI $92                  ; 0853 +С
    CALL process_editor_byte  ; 0855 ПВ
    RET                       ; 0857 ВВ

; Dispatch $0836 index $02
dispatch_extended_digit:
    ADD.L A2                  ; 0858 +МА
    ADDI $06                  ; 0859 +С
    BNW1 finish_load_a5_into_a2 ; 085B УП0
    ADD.L A2                  ; 085D +МА
    ADDI $F6                  ; 085E +С
    DISPATCH $08              ; 0860 ПК
    .byte lo(fetch_indexed_editor_byte) ; 0862 dispatch offset
    .byte lo(finish_load_a5_into_a2) ; 0863 possible offset for $0860
    .byte $7D                 ; 0864 unclassified
    .byte lo(process_editor_byte_with_a1) ; 0865 possible offset for $0860
    .byte lo(emit_biased_table_character) ; 0866 possible offset for $0860
    .byte lo(process_a2_token) ; 0867 dispatch offset

; Dispatch $0860 index $00
fetch_indexed_editor_byte:
    CALL previous_program_byte ; 0868 ПВ
    ADD A5                    ; 086A +А
    ST A2                     ; 086B ↑А
    ADD.H A5                  ; 086C +СА
    XORI $06                  ; 086D ДС
    BW1 .emit_index_prefix    ; 086F УП1
    CALL next_program_position ; 0871 ПВ
    RET                       ; 0873 ВВ

.emit_index_prefix:
    ADD A1                    ; 0874 +А ?
    ADDK.ST 1                 ; 0875 +К↑ ?
    ADDI $43                  ; 0876 +С ?
    CALL process_editor_byte  ; 0878 ПВ ?
    CALL emit_indexed_token   ; 087A ПВ ?
    RET                       ; 087C ВВ ?
    .byte $0D, $6A, $3B       ; 087D unclassified

emit_biased_table_character:
    ADD A2                    ; 0880 +А
    ADDI $2A                  ; 0881 +С
    CALL process_table_character ; 0883 ПВ
    ADD.H A2                  ; 0885 +СА
    SUBK 3                    ; 0886 −К
    BW1 finish_load_a5_into_a2 ; 0887 УП1

process_editor_byte_with_a1:
    ADDI $A1                  ; 0889 +С
    CALL process_editor_byte  ; 088B ПВ
    RET                       ; 088D ВВ

; Dispatch $0860 index $05
process_a2_token:
    CALL emit_token_prefix    ; 088E ПВ
    RET                       ; 0890 ВВ

test_a2_low:
    SUB.L A2                  ; 0891 −МА
    BW1 emit_biased_table_character ; 0892 УП1
    ADD.L A2                  ; 0894 +МА
    XORI $02                  ; 0895 ДС
    BW1 emit_asterisk_and_read_count ; 0897 УП1
    ADD.L A2                  ; 0899 +МА
    XORI $03                  ; 089A ДС
    BNW1 finish_load_a5_into_a2 ; 089C УП0
    CALL previous_program_byte ; 089E ПВ · p7-1461
    ADD A5                    ; 08A0 +А · p7-1461
    ST [$34]                  ; 08A1 ↑Я · p7-1461
    ADDI $43                  ; 08A3 +С · p7-1461
    CALL process_editor_byte  ; 08A5 ПВ · p7-1461
    ADDI $2F                  ; 08A7 +С · p7-1461
    ST A2                     ; 08A9 ↑А · p7-1461
    CALL emit_token_prefix    ; 08AA ПВ · p7-1461
    CALL submit_editor_control ; 08AC ПВ · p7-1461
    ADD [$34]                 ; 08AE +Я · p7-1461
    ST A2                     ; 08B0 ↑А · p7-1461
    ADD.L A2                  ; 08B1 +МА · p7-1461
    ST [$34]                  ; 08B2 ↑Я · p7-1461
    SUB.H A2                  ; 08B4 −СА · p7-1461
    BW1 .preserve_index       ; 08B5 УП1 · p7-1461
    CALL previous_program_byte ; 08B7 ПВ ?
    ADD A5                    ; 08B9 +А ?
    ST A2                     ; 08BA ↑А ?
    CALL emit_indexed_token   ; 08BB ПВ ?
    JMP .begin_process_code_1e ; 08BD БП ?

.preserve_index:
    CALL process_previous_preserving_a1 ; 08BF ПВ · p7-1461

.begin_process_code_1e:
    CALL submit_editor_control ; 08C1 ПВ · p7-1461
    ADD [$34]                 ; 08C3 +Я · p7-1461
    SUBK 1                    ; 08C5 −К · p7-1461
    BW2 retry_previous_program_byte ; 08C6 УП2 · p7-1461
    CALL process_previous_preserving_a1 ; 08C8 ПВ · p7-1461
    JMP emit_plus             ; 08CA БП · p7-1461

retry_previous_program_byte:
    CALL previous_program_byte ; 08CC ПВ ?
    ADD A5                    ; 08CE +А ?
    ST A2                     ; 08CF ↑А ?
    CALL emit_indexed_token   ; 08D0 ПВ ?

emit_plus:
    ADDI $2B                  ; 08D2 +С
    CALL process_editor_byte  ; 08D4 ПВ
    RET                       ; 08D6 ВВ

emit_asterisk_and_read_count:
    ADDI $2A                  ; 08D7 +С
    CALL process_editor_byte  ; 08D9 ПВ
    CALL previous_program_byte ; 08DB ПВ
    ADD A5                    ; 08DD +А
    SUBK 1                    ; 08DE −К
    ST [$33]                  ; 08DF ↑Я

.expand_next_digit:
    CALL expand_program_nibble ; 08E1 ПВ
    ADD [$33]                 ; 08E3 +Я
    SUBK.ST 1                 ; 08E5 −К↑
    BW2 .expand_next_digit    ; 08E6 УП2
    JMP emit_plus             ; 08E8 БП

begin_process_editor_byte_with_b7:
    CALL process_editor_byte_with_b7 ; 08EA ПВ
    CALL previous_program_byte ; 08EC ПВ
    ADD A5                    ; 08EE +А
    ST.L A3                   ; 08EF ↑МА
    SUB A5                    ; 08F0 −А
    BNW1 retry_previous_program_byte ; 08F1 УП0
    CALL process_previous_preserving_a1 ; 08F3 ПВ
    JMP emit_plus             ; 08F5 БП

decrement_a0:
    ADD A0                    ; 08F7 +А
    SUBK.ST 1                 ; 08F8 −К↑
    BW2 .done                 ; 08F9 УП2
    ADD A1                    ; 08FB +А
    SUBK.ST 1                 ; 08FC −К↑
    ADD A1                    ; 08FD +А
    PAGE                      ; 08FE УСМ

.done:
    RET                       ; 08FF ВВ
