; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Power-on vector and packed arithmetic setup
; ===========================================

; Focus · Cold start · Follow the boot dispatch before entering the decimal helpers.
.org $0000

; observed · Trainer cold start in circuit boot
; Contract · At power on ACC is zero. A CALL at $1683 also supplies zero
;   after a payload fault. Clear B0 and $86 on the current page and
;   dispatch through $0005. The CALL has pushed $1685. No power cycle
;   or RAM clear took place. Follow p12-grammar-rank-flip to $0C38.
power_on:
    ST B0                     ; 0000 ↑В
    ST [printer_state]        ; 0001 ↑Я

; observed · Inline table byte at 0005 selects 1640
boot_dispatch:
    DISPATCH $16              ; 0003 ПК
    .byte lo(boot_entry)      ; 0005 dispatch offset
    .byte $00                 ; 0006 unclassified

; observed · Copy a byte and rearrange nibbles between A0 and A2
; Contract · Loop body. ACC and page zero. Copy the next pair to A1 before changing either digit. Its low digit completes the byte at A2. Advance both destinations, then fall through with A0 unchanged.
copy_byte_and_repack_digit:
.scope
.reg source_pair, A0
.reg whole_pair, A1
.reg split_pair, A2
    ADD [source_pair]         ; 0007 +(А)
    ST [whole_pair]           ; 0008 ↑(А)
    ADD whole_pair            ; 0009 +А
    ADDK.ST 1                 ; 000A +К↑
    ADD.L [source_pair]       ; 000B +М(А)
    ST.H [split_pair]         ; 000C ↑С(А)
    ADD split_pair            ; 000D +А
    ADDK.ST 1                 ; 000E +К↑
.endscope

; Contract · Call with A0 = $08 and destinations $08 and $10. Multiply at $0310 uses A1 = $08. Divide at $060F uses A2 = $08. Start with the high digit only. Stop on the low carry from $0F + 1 in A0. Clear the last whole byte and the last high digit. Return ACC zero, W1 set and W2 clear. Compare П7 $1308.
finish_shifted_digit_pair:
.scope
.reg source_pair, A0
.reg whole_pair, A1
.reg split_pair, A2
; The other half of the byte will come from the NEXT source pair.
; In the guarded SIN examples $0F holds $FF. Its low digit goes
; to the high half at $16 and the high digit to the low half at $17.
    ADD.H [source_pair]       ; 000F +С(А)
    ST.L [split_pair]         ; 0010 ↑М(А)
    ADD source_pair           ; 0011 +А
    ADDK.ST 1                 ; 0012 +К↑
; Eight pairs in ascending address order. A1 and A2 end on
; $0F and $17 in one order or the other.
    BNW1 copy_byte_and_repack_digit; 0013 УП0
    ST [whole_pair]           ; 0015 ↑(А)
    ST.H [split_pair]         ; 0016 ↑С(А)
    RET                       ; 0017 ВВ
.endscope

; Scientific directory. For each function, read the same column twice.
; First row → B5, byte offset relative to $0103. Second row → A4,
; high digit = first half (0 high, 1 low), low digit survives phase
; changes and helps choose the continuation at $0279. See П7 $3A00/$3B00.
; In each row the first six columns are ASIN, ACOS, ATAN, SH, CH, TH.
    .byte $58, $5E, $68, $A5, $A5, $A5 ; 0018 lookup via $0064
    .byte $00, $A5            ; 001E lookup · SQRT, EXP
    .byte $26, $23, $27, $90  ; 0020 lookup · SIN, COS, TAN, LN
    .byte $12, $1C            ; 0024 lookup columns C,D · П7 ГР, РГ only
    .byte $7E                 ; 0026 lookup · general power via $0844 or $085E
    .byte $00                 ; 0027 unclassified
    .byte $07, $17, $07, $10, $11, $13 ; 0028 lookup via $0069
    .byte $13, $12            ; 002E lookup · SQRT, EXP
    .byte $0C, $1C, $08, $00  ; 0030 lookup · SIN, COS, TAN, LN
    .byte $00, $10            ; 0034 lookup columns C,D · П7 ГР, РГ only
    .byte $00                 ; 0036 lookup · general power
    .byte $13                 ; 0037 unclassified
; Function diagnostics. This row has the same column order as
; $0018 through power (14). Index 15 would alias the next row.
; No recorded lookup in a column marked unread. The $38 bytes
; in particular need not be printable diagnostics.
function_diagnostic_codes:
    .byte $55, $56            ; 0038 ASIN, ACOS · 0125, 0126
    .byte $38                 ; 003A ATAN column · unread
    .byte $54                 ; 003B lookup via $0059 · SH reports 0124
    .byte $54                 ; 003C lookup via $0059 · CH reports 0124
    .byte $54                 ; 003D TH column · unread
    .byte $50                 ; 003E SQRT · 0120
    .byte $52                 ; 003F EXP · 0122
    .byte $38, $38, $53       ; 0040 SIN, COS, TAN columns · unread
    .byte $51                 ; 0043 LN · 0121
    .byte $38, $38            ; 0044 ГР, РГ columns · unread
    .byte $4E                 ; 0046 general power · 0116
operation_diagnostic_codes:
    .byte $4D                 ; 0047 divide, literal zero in power · 0115
    .byte $4C                 ; 0048 computed zero or overflowing sum · 0114
    .byte $4C                 ; 0049 internal subtraction · bound-overflow
    .byte $4F                 ; 004A multiplication · 0117
    .byte $53, $2E, $53        ; 004B unclassified

; Entry · From $02F8 with ACC zero, page zero and A3.low nonzero.
;   Direct operations use A3.high. Ordinary A−X and the limit
;   subtraction differ here even though both can report 0114.
;   See docs/w2.md for the two zero probes in integer powers.
;   Join $0059, returning via $005D to $02FA.
select_operation_diagnostic:
.scope
.reg operation, A3
    ADD.H operation           ; 004E +СА
.endscope
    ADDI lo(operation_diagnostic_codes) ; 004F +С
    JMP emit_arithmetic_diagnostic ; 0051 БП

; Entry · From $02F5 with ACC zero and A3.low zero. On page zero
;   $35 holds the function digit and the sign saved at $008D.
;   Strip the sign, add the row base and return through $02F7.
select_function_diagnostic:
    ADD [saved_mode_nibble]   ; 0053 +Я
    ANDI $0F                  ; 0055 ∧
    ADDI lo(function_diagnostic_codes) ; 0057 +С

; Entry · ACC indexes page zero in П10. Pass the byte to П9,
;   where $214D calls back across banks to display the octal
;   number. In minus-overflow $2143 sets $5E and $2145 clears
;   $60. RET returns with ACC and page zero. The caller still
;   stores A, including its out-of-range exponent.
emit_arithmetic_diagnostic:
    TABLE                     ; 0059 ТАБ
    BANK                      ; 005A УСП
    CALL report_diagnostic_across_banks ; 005B ПВ
    RET                       ; 005D ВВ
    .byte $38                 ; 005E unclassified

; observed · Start a packed selector stream using the function index and scale
; Contract · П10, page zero. $085E passes a function number in ACC,
;   $0844 passes fourteen for power. B2 is the signed scale header of
;   the group at zero. Reserve one more digit pair by decrementing B1.
;   A5.low selects a column, A3.low becomes zero. The first store
;   clears ACC, so $0060 does not copy the function. Compare П7 $3A6B.
;   The stream uses all three digit groups, A0…A7, B0…B5, B7, $35,
;   $37 and flags. In the SH/TH replays $07EB leaves the result in
;   group zero and B2, B0 = $C0, ACC and PAGE zero. RET to $0860,
;   then $3A4F in П9. Range errors can call the diagnostic printer.
start_scientific_function:
.scope
.reg function_digit, A5
.reg arithmetic_mode, A3
.reg selector_offset, B5
.reg selector_control, A4
.reg guard_boundary, B1
.reg scale_header, B2
    ST.L function_digit       ; 005F ↑МА
    ST.L arithmetic_mode      ; 0060 ↑МА
    ADD.L function_digit      ; 0061 +МА
    ADDI $18                  ; 0062 +С
    TABLE                     ; 0064 ТАБ
    ST selector_offset        ; 0065 ↑В
    ADD.L function_digit      ; 0066 +МА
    ADDI $28                  ; 0067 +С
    TABLE                     ; 0069 ТАБ
    ST selector_control       ; 006A ↑А
    ADD guard_boundary        ; 006B +В
    SUBK.ST 1                 ; 006C −К↑
    ADD scale_header          ; 006D +В
    ANDI magnitude_mask       ; 006E ∧
; Let e = B2 & $7F. After +$C0 modulo 256, +$C1 carries
; exactly when e < $40 or e = $7F. Thus −1 keeps the ordinary
; stream. −2 through −64 (including the zero header) test SH/TH.
    ADDI $C0                  ; 0070 +С
    ADDI $C1                  ; 0072 +С
    BW2 .initialize_sign      ; 0074 УП2
    ADD.L function_digit      ; 0076 +МА
    XORI $03                  ; 0077 ДС · SH enters $0081 with ACC zero
    BW1 .small_hyperbolic     ; 0079 УП1
    ADD.L function_digit      ; 007B +МА
    XORI $05                  ; 007C ДС · only TH falls through to add one
    BNW1 .initialize_sign     ; 007E УП0
    ADDK 1                    ; 0080 +К
.endscope

; Entry · $0079 supplies zero for SH, $0080 one for TH.
;   Replace the initial offset $A5 with $CA and the control byte
;   with $19 or $1A. ST clears ACC before ORI. $0938 returns the
;   low digit A of $01CD. Later $041B reads $0419 or $041A.
.small_hyperbolic:
.scope
.reg selector_control, A4
.reg selector_offset, B5
    ADDI $19                  ; 0081 +С
    ST selector_control       ; 0083 ↑А
    ORI $CA                   ; 0084 ∨
    ST selector_offset        ; 0086 ↑В
.endscope

; Entry · Both the skip branches and the replacement store clear ACC.
;   Save the sign and original function at $35 before $0096 changes
;   A5.low. Clear A6, A7 and $37, then start with B7 = $98.
.initialize_sign:
    ST A6                     ; 0087 ↑А
    ST A7                     ; 0088 ↑А
    ADD B2                    ; 0089 +В
    ANDI sign_bit             ; 008A ∧
    ADD.L A5                  ; 008C +МА
    ST [saved_mode_nibble]    ; 008D ↑Я
    ST [arithmetic_counter]   ; 008F ↑Я
    ADDI $98                  ; 0091 +С
    ST B7                     ; 0093 ↑В

; Contract · With ACC zero, page and bank zero, read the next
;   half through B5 and A4.high. The store at $009A preserves
;   the low carry from digit + 9. Digits 0…6 keep A5.low and set
;   mode zero via $00F2. For 7…15 the carry leaves index 0…8
;   in A2.low. Copy it to A5.low for the page-two action.
;   The mode-zero dispatch at $07E2 loops here. Compare П7 $3B52.
next_scientific_operation:
.scope
.reg operation_digit, A5
.reg action_index, A2
    CALL dispatch_decimal_lookup ; 0094 ПВ
    ST.L operation_digit      ; 0096 ↑МА
    ORI $09                   ; 0097 ∨
    ADD.L operation_digit     ; 0099 +МА
    ST.L action_index         ; 009A ↑МА
    BNW1 route_decimal_mode   ; 009B УП0
    ADD.L action_index        ; 009D +МА
    ST.L operation_digit      ; 009E ↑МА
    ADD.L action_index        ; 009F +МА
    DISPATCH $02              ; 00A0 ПК
.endscope
    .byte lo(subtract_b1_from_08) ; 00A2 dispatch offset
    .byte lo(adjust_digit_pointer) ; 00A3 dispatch offset
    .byte lo(save_a1_and_copy_b1_to_a0_with_b7) ; 00A4 dispatch offset
    .byte lo(select_math_column) ; 00A5 dispatch offset
    .byte lo(select_exponent_path) ; 00A6 dispatch offset
    .byte lo(test_a7_before_copy) ; 00A7 dispatch offset
    .byte lo(select_scale_operation) ; 00A8 dispatch offset
    .byte lo(increment_mode_and_clear)   ; 00A9 dispatch offset
    .byte lo(increment_mode_and_clear)   ; 00AA dispatch offset

; observed · Select the page from ACC and invoke the arithmetic helper
select_arithmetic_page:
    PAGE                      ; 00AB УСМ
    CALL read_arithmetic_limit ; 00AC ПВ
    RET                       ; 00AE ВВ

; Contract · ACC zero. Split A2 & $7F into tens and units. Return
;   them in A2.high and A2.low with ACC zero. Page, bank and all other
;   bytes survive. LN at $04D6 uses a magnitude. $1476 can also supply
;   the scale left by a wide F field. $64 (100) gives $A0, outside BCD.
pack_exponent_digits:
; As at П7 $1321, discard bit seven when doubling the masked part.
; The remaining x = 8q + r gives 16q + r. Treat the high
; nibble as q. Subtract 2q, then correct a low digit below zero
; by subtracting six for each decimal borrow. At x = 64, q = 8
; and r = 0. The carry at $00B9 adds an extra correction. The
; loop finishes with $64. The second test needs q ≥ 12 (x ≥ 96).
.scope
.reg packed_count, A2
    ADD packed_count          ; 00AF +А
; Entry · $1681 bypasses the load. Add (ACC & $F8) to A2 modulo
;   256 before the same reduction. In p12-grammar-rank-flip the
;   values are 9 and $68. $70 gives a high digit of seven. Remove
;   fourteen and correct twice by six to reach $56. Return to $1683
;   with A2 changed, ACC zero, W1 set and PAGE unchanged.
.merge_addend:
    ANDI $F8                  ; 00B0 ∧
    ADD packed_count          ; 00B2 +А
    ST packed_count           ; 00B3 ↑А
    SUB.H packed_count        ; 00B4 −СА
    BW1 .done                 ; 00B5 УП1
    ADD.H packed_count        ; 00B7 +СА
    ADD.H packed_count        ; 00B8 +СА
    BNW1 .subtract_twice_high_digit ; 00B9 УП0
    ADD.H packed_count        ; 00BB +СА · minimum-log
    ADDK 4                    ; 00BC +К · minimum-log
    BNW1 .subtract_six        ; 00BD УП0 · minimum-log
    ADDI $FA                  ; 00BF +С · wide-160, q = 12

.subtract_six:
    ADDI $FA                  ; 00C1 +С · minimum-log

.subtract_twice_high_digit:
    SUB.H packed_count        ; 00C3 −СА
    SUB.H packed_count        ; 00C4 −СА
    ADDI $06                  ; 00C5 +С

.reduce_by_sixes:
    ADDI $FA                  ; 00C7 +С
    ADD packed_count          ; 00C9 +А
    ST packed_count           ; 00CA ↑А
    BNW1 .reduce_by_sixes     ; 00CB УП0

.done:
    RET                       ; 00CD ВВ
.endscope

; observed · Set A0 to $0F as at П7 $1C1D
; Contract · ACC zero selects $0F in A0. The entry sets the starting offset for a later group clear.
select_long_digit_group:
    ORI $07                   ; 00CE ∨

; observed · Set A0 to $08
; Contract · A0 gets (ACC + 8) modulo 256. Direct calls with zero select $08. Falling through from ORI with seven selects $0F. The shared store clears ACC and retains the final addition flags.
select_second_group_start:
    ADDK 1                    ; 00D0 +К

; observed · Set A0 to $07
; Contract · ACC zero selects $07 in A0. A caller entering earlier contributes a bias.
select_first_digit_group:
    ADDI $07                  ; 00D1 +С
    ST A0                     ; 00D3 ↑А
    RET                       ; 00D4 ВВ

; observed · Isolate sign of B3 as at П7 $1C00
extract_sign:
    ADD B3                    ; 00D5 +В
    ANDI sign_bit             ; 00D6 ∧
    ST A0                     ; 00D8 ↑А
    SUB B3                    ; 00D9 −В

; Contract · Multiplication at $0302 and division at $0334 enter with
;   ACC zero. Mask the sign of B3 and fall into $00DD. B4 receives the
;   product or quotient sign. Extend both scales and return with ACC zero.
;   Compare П7 $1C05 and the alternate sign input from $00D9.
combine_operand_signs:
    ADD B3                    ; 00DA +В
    ANDI sign_bit             ; 00DB ∧

; Contract · With ACC zero take the numerator sign in B4. With the
;   second sign already in ACC take their exclusive OR. In both B2 and
;   B3 discard bit 7 and extend scale bit 6 through it. Return ACC zero
;   on the same page. W1 and W2 reflect the final addition to B3. See П7 $1C08.
split_sign_and_mode:
    ADD B2                    ; 00DD +В
    ANDI sign_bit             ; 00DE ∧
    ST B4                     ; 00E0 ↑В
    ADD B2                    ; 00E1 +В
    ANDI $40                  ; 00E2 ∧
    ADD B2                    ; 00E4 +В
    ANDI $C0                  ; 00E5 ∧
    ADD B2                    ; 00E7 +В
    ST B2                     ; 00E8 ↑В
    ADD B3                    ; 00E9 +В
    ANDI $40                  ; 00EA ∧
    ADD B3                    ; 00EC +В
    ANDI $C0                  ; 00ED ∧
    ADD B3                    ; 00EF +В
    ST B3                     ; 00F0 ↑В
    RET                       ; 00F1 ВВ

route_decimal_mode:
    DISPATCH $02              ; 00F2 ПК
    .byte lo(set_mode_and_clear_digits) ; 00F4 dispatch offset

; Dispatch $07E8 index $00
test_b4_before_increment:
    SUB B4                    ; 00F5 −В
    BW2 .route_decimal_lookup ; 00F6 УП2
    ADD B5                    ; 00F8 +В
    ADDK.ST 1                 ; 00F9 +К↑
    DISPATCH $02              ; 00FA ПК
    .byte lo(select_decimal_mode) ; 00FC dispatch offset

.route_decimal_lookup:
    DISPATCH $02              ; 00FD ПК
    .byte lo(begin_dispatch_decimal_lookup) ; 00FF dispatch offset
