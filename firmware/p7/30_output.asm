; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Character conversion and output handling
; ========================================

; Focus · Output mode · Trace the expression cell into the output routine.
.org $3000

; With zero ACC, either low flag bit set enters the separator scan.
; All audited visits return at $3006. No evidence yet that $3007 can
; return to the call into the XORI operand at $23CD.
isolate_output_mode:
    ADD [output_flags]        ; 3000 +Я
    ANDI $03                  ; 3002 ∧
    BNW1 .begin_scan_to_separator ; 3004 УП0
    RET                       ; 3006 ВВ

.begin_scan_to_separator:
    CALL scan_to_separator    ; 3007 ПВ ?
    CALL output_xor_operand    ; 3009 ПВ ?

; Contract · Copy expression_cell into B4 and the low transfer_flag nibble into B5. Clear output_flags.
prepare_transfer_fields:
    ST A0                     ; 300B ↑А
    ADD [expression_cell]     ; 300C +Я
    ST B4                     ; 300E ↑В
    ADD [transfer_flag]       ; 300F +Я
    ST A0                     ; 3011 ↑А
    ADD.L A0                  ; 3012 +МА
    ST B5                     ; 3013 ↑В
    ST [output_flags]         ; 3014 ↑Я
    ADD BD                    ; 3016 +В
    SUB B3                    ; 3017 −В
    ST B3                     ; 3018 ↑В
    ADD A7                    ; 3019 +А
    SUB A2                    ; 301A −А
    ST A2                     ; 301B ↑А
    BW2 compare_buffer_start  ; 301C УП2
    ADD B3                    ; 301E +В
    SUBK.ST 1                 ; 301F −К↑

scale_buffer_index:
    ST A1                     ; 3020 ↑А
    ADD B4                    ; 3021 +В
    ADD B4                    ; 3022 +В
    ST A0                     ; 3023 ↑А
    ADD A0                    ; 3024 +А
    ADD A0                    ; 3025 +А
    ST A0                     ; 3026 ↑А
    ADD.H A0                  ; 3027 +СА
    DISPATCH $30              ; 3028 ПК
    .byte lo(test_b5_before_carriage_return) ; 302A dispatch offset
    .byte lo(test_single_buffer_flag) ; 302B dispatch offset
    .byte lo(select_tape_device) ; 302C dispatch offset
    .byte lo(dispatch_printer_mode) ; 302D dispatch offset
    .byte $67                 ; 302E unclassified
    .byte lo(test_single_buffer_flag) ; 302F possible offset for $3028
    .byte lo(dispatch_printer_mode) ; 3030 possible offset for $3028
    .byte lo(dispatch_printer_mode) ; 3031 possible offset for $3028
    .byte lo(dispatch_adc_mode) ; 3032 dispatch offset
    .byte $4C, $58, $58, $58, $58, $58, $58, $13 ; 3033 unclassified
    .byte $EE, $3B            ; 303B unclassified

; Dispatch $3028 index $00
test_b5_before_carriage_return:
    SUB B5                    ; 303D −В
    BNW1 adjust_device_selector ; 303E УП0
    ADDI $0D                  ; 3040 +С
    ST BE                     ; 3042 ↑В
    ADD BE                    ; 3043 +В
    ST A4                     ; 3044 ↑А
    ADD B4                    ; 3045 +В
    BANK                      ; 3046 УСП
    CALL select_io_device     ; 3047 ПВ
    CALL check_buffer_command_limits ; 3049 ПВ
    RET                       ; 304B ВВ

; observed · Dispatch on B5 during ADC capture
dispatch_adc_mode:
    ADD B5                    ; 304C +В
    DISPATCH $30              ; 304D ПК
    .byte lo(begin_adc_transfer) ; 304F dispatch offset

adjust_device_selector:
    SUB.L A2                  ; 3050 −МА ?
    SUB.L A5                  ; 3051 −МА ?
    CALL select_io_device_with_b4 ; 3052 ПВ ?
    RET                       ; 3054 ВВ ?

enable_buffer_flag:
    CALL set_buffer_flag      ; 3055 ПВ ?
    RET                       ; 3057 ВВ ?

; observed · Dispatch on B5 in both printed survey sessions
dispatch_printer_mode:
    ADD B5                    ; 3058 +В
    DISPATCH $30              ; 3059 ПК
    .byte $61                 ; 305B unclassified
    .byte lo(print_survey_buffer) ; 305C dispatch offset
    .byte $55                 ; 305D unclassified

; observed · Call the cassette selector
select_tape_device:
    CALL tape_select          ; 305E ПВ
    RET                       ; 3060 ВВ
    .byte $11, $57, $3B       ; 3061 unclassified

; observed · Both surveys reach the buffered printer via this call
print_survey_buffer:
    CALL write_printer_buffer ; 3064 ПВ
    RET                       ; 3066 ВВ
    .byte $F0, $85, $20, $01, $2C, $55, $2F, $78 ; 3067 unclassified

; observed · ADC capture enters the device selector
begin_adc_transfer:
    CALL select_adc_operation ; 306F ПВ
    RET                       ; 3071 ВВ

; Dispatch $3028 index $01
test_single_buffer_flag:
    ST A1                     ; 3072 ↑А
    ADD B5                    ; 3073 +В
    XORI $01                  ; 3074 ДС
    BNW1 enable_buffer_flag   ; 3076 УП0
    ADDI $09                  ; 3078 +С
    ST BE                     ; 307A ↑В
    ADD BE                    ; 307B +В
    ST A4                     ; 307C ↑А
    ADD B4                    ; 307D +В
    CALL select_output        ; 307E ПВ

; observed · Return from the output setup path
finish_buffer_setup:
    RET                       ; 3080 ВВ

compare_buffer_start:
    SUB A2                    ; 3081 −А
    BW2 .compare_limit        ; 3082 УП2
    JMP scale_buffer_index    ; 3084 БП

.compare_limit:
    SUB B3                    ; 3086 −В
    BW2 finish_buffer_setup   ; 3087 УП2
    JMP scale_buffer_index    ; 3089 БП

store_b5_and_clear_b5:
    ST B5                     ; 308B ↑В
    ST B5                     ; 308C ↑В

.retry_test_tape_flags:
    CALL test_tape_flags      ; 308D ПВ
    SUB.L A0                  ; 308F −МА
    BNW1 .save_index          ; 3090 УП0
    ADD B5                    ; 3092 +В
    ADDI $9F                  ; 3093 +С
    BW2 .save_buffer_index    ; 3095 УП2
    ST BE                     ; 3097 ↑В
    ADDK 1                    ; 3098 +К
    ST A0                     ; 3099 ↑А
    CALL count_tape_delay     ; 309A ПВ
    ADD B5                    ; 309C +В
    ADDK.ST 1                 ; 309D +К↑
    JMP .retry_test_tape_flags ; 309E БП

.save_buffer_index:
    ST B5                     ; 30A0 ↑В
    SUB B4                    ; 30A1 −В
    BW2 .done                 ; 30A2 УП2
    ADD B4                    ; 30A4 +В ?
    ADDI $A0                  ; 30A5 +С ?
    BW2 .bias_index           ; 30A7 УП2 ?
    JMP .add_07_into_b5       ; 30A9 БП ?

.save_index:
    ST B5                     ; 30AB ↑В ?
    ADD B4                    ; 30AC +В ?
    ADDK.ST 1                 ; 30AD +К↑ ?
    BW2 .retry_previous_index ; 30AE УП2 ?
    JMP .retry_test_tape_flags ; 30B0 БП ?

.retry_previous_index:
    SUBK 1                    ; 30B2 −К ?
    ST B4                     ; 30B3 ↑В ?
    JMP .retry_test_tape_flags ; 30B4 БП ?

.bias_index:
    ADDI $07                  ; 30B6 +С ?

.add_07_into_b5:
    ADDI $07                  ; 30B8 +С ?
    ST B5                     ; 30BA ↑В ?

.wait_for_tape:
    CALL wait_longest_tape_interval ; 30BB ПВ ?
    ADD B5                    ; 30BD +В ?
    SUBK.ST 1                 ; 30BE −К↑ ?
    BW2 .wait_for_tape        ; 30BF УП2 ?

.done:
    RET                       ; 30C1 ВВ

; observed · Buffered output source
; Contract · Use BD:A7 to fetch a character across banks into A5 and retreat the cursor. Decrement B3:A2 with borrow. A1.low becomes one only when both remaining count bytes are zero. Return zero at $30DB. A carry from their sum rejects a false zero such as $01 + $FF.
fetch_buffer_byte:
    CALL read_cursor_across_banks ; 30C2 ПВ
    BANK                      ; 30C4 УСП
    CALL retreat_program_cursor ; 30C5 ПВ
    ADD A2                    ; 30C7 +А
    SUBK.ST 1                 ; 30C8 −К↑
    BW2 .check_buffer_sum     ; 30C9 УП2
    ADD B3                    ; 30CB +В
    SUBK.ST 1                 ; 30CC −К↑
    BW2 .save_buffer_flag     ; 30CD УП2

.check_buffer_sum:
    ADD A2                    ; 30CF +А
    ADD B3                    ; 30D0 +В
    BW2 .save_buffer_flag     ; 30D1 УП2
    ADD A2                    ; 30D3 +А
    ADD B3                    ; 30D4 +В
    XORI $00                  ; 30D5 ДС
    BNW1 .save_buffer_flag    ; 30D7 УП0
    ADDK 1                    ; 30D9 +К

.save_buffer_flag:
    ST.L A1                   ; 30DA ↑МА
    RET                       ; 30DB ВВ

; observed · Store A5 through BD:A7 and retreat the cursor
store_buffer_byte:
    ADD BD                    ; 30DC +В
    PAGE                      ; 30DD УСМ
    ADD A5                    ; 30DE +А
    ST [A7]                   ; 30DF ↑(А)
    BANK                      ; 30E0 УСП
    CALL retreat_program_cursor ; 30E1 ПВ
    ADD A2                    ; 30E3 +А
    SUBK 3                    ; 30E4 −К
    BW2 .save_flag            ; 30E5 УП2
    ADD B3                    ; 30E7 +В
    SUBK 1                    ; 30E8 −К
    BW2 .retreat_buffer       ; 30E9 УП2
    ADDK 1                    ; 30EB +К

.save_flag:
    ST.L A1                   ; 30EC ↑МА

.retreat_buffer:
    ADD A2                    ; 30ED +А
    SUBK.ST 1                 ; 30EE −К↑

; observed · Test W2 before decrementing B3
decrement_buffer_high_if_needed:
    BW2 .done                 ; 30EF УП2
    ADD B3                    ; 30F1 +В
    SUBK.ST 1                 ; 30F2 −К↑
    RET                       ; 30F3 ВВ
    .byte $13, $EE, $3B, $13, $EE ; 30F4 unclassified

.done:
    RET                       ; 30F9 ВВ

; Static call candidate. Bank selection and return path need a trace.
save_separator_state:
    CALL scan_to_separator    ; 30FA ПВ ?
    ST [statement_flag]       ; 30FC ↑Я ?
    RET                       ; 30FE ВВ ?
    .byte $00                 ; 30FF unclassified

; Focus · Printer buffer · Follow a buffered character through the readiness poll.
.org $3100

.scope
.reg buffer_exhausted, A1
.reg send_command, A4
.reg final_command, BE
.reg transfer_byte, A5
.reg device_reply, A0
; The device number in B4 is the selected print destination.
; Contract · At $3064 enter with ACC zero, B4 the device, BD:A7 pointing at the next byte and B3:A2 the count. Select through $11AA and poll before each fetch. Send eight first and nine thereafter, replacing either by ten when A1 marks the last byte. Return zero via $3122 or $3140. A0 and A3–A5, BE and the I/O latches are scratch. Errors 43 and 44 abandon the transfer.
write_printer_buffer:
    ADD B4                    ; 3100 +В
    BANK                      ; 3101 УСП
    CALL select_io_device     ; 3102 ПВ
    ADDI first_character      ; 3104 +С
    ST send_command           ; 3106 ↑А
    ADDI last_character       ; 3107 +С
    ST final_command          ; 3109 ↑В

.retry_poll_buffer_status:
    CALL poll_buffer_status   ; 310A ПВ
    ADD buffer_exhausted      ; 310C +А
    SUBK 1                    ; 310D −К
    BW2 finish_buffer_transfer ; 310E УП2
    CALL fetch_buffer_byte    ; 3110 ПВ
    ADD buffer_exhausted      ; 3112 +А
    SUBK 1                    ; 3113 −К
    BW2 .send_final_command   ; 3114 УП2
    CALL send_buffer_byte     ; 3116 ПВ
    ST send_command           ; 3118 ↑А
    ADDI write_character      ; 3119 +С
    ST send_command           ; 311B ↑А
    JMP .retry_poll_buffer_status ; 311C БП

.send_final_command:
    ADD final_command         ; 311E +В
    ST send_command           ; 311F ↑А
    CALL send_buffer_byte     ; 3120 ПВ
    RET                       ; 3122 ВВ

; observed · Issue command four and test the selected device
; Contract · Clear ACC via A0, poll the selected device with command four and test W1 for a reply. Silence transfers to error 43 via $31F6. On success $3129 also moves IN into A5. The final RET is shared with the byte sender.
poll_buffer_status:
    ST device_reply           ; 3123 ↑А
    ADDK query_ready          ; 3124 +К

; observed · Poll selected device
; Contract · ACC four. IO samples status into A0 and sets W1 on a reply. ST clears ACC without disturbing W1. Continue to $3129 on reply or abandon the call through $31F6 on silence.
query_output_status:
    IO                        ; 3125 Вызов
    ST device_reply           ; 3126 ↑А
    BNW1 signal_device_missing ; 3127 УП0

; observed · Exchange the reply into A5 and dispatch on the status nibble
; Contract · With ACC zero exchange IN into A5, then index $312E with A0.low. Zero signals fault 44. One reissues command four. Two returns zero. In print-busy the next poll sees two busy replies after every accepted character. Other devices also use this entry.
dispatch_buffer_status:
    XCHG                      ; 3129 Обмен
    ST transfer_byte          ; 312A ↑А
    ADD.L device_reply        ; 312B +МА
    DISPATCH $31              ; 312C ПК
    .byte lo(signal_device_fault) ; 312E fault · print-fault
    .byte lo(poll_buffer_status) ; 312F dispatch offset
    .byte lo(finish_buffer_transfer) ; 3130 dispatch offset
    .byte $39, $36, $36, $36, $41 ; 3131 unclassified

; Entry · From $312C status zero, ACC zero. Use the other bank to start the error ladder at 44. The character is still in the buffer. This path does not resume the write at $310C.
signal_device_fault:
    BANK                      ; 3136 УСП · print-fault
    CALL report_device_failure ; 3137 ПВ · print-fault
    .byte $D0, $24, $68, $22, $01, $25, $68 ; 3139 unclassified

; observed · Return from a shared buffered transfer path
; Contract · Return zero to the latest hardware caller. A readiness test resumes before a fetch, an accepted byte resumes after a send and a finished buffer resumes in its caller. No register or flag writes here.
finish_buffer_transfer:
    RET                       ; 3140 ВВ
    .byte $F1, $5C, $3B       ; 3141 unclassified

; observed · Transfer A5 via XCHG and A4, CRT or printer
; Contract · Enter with zero. Exchange the A5 character into OUT, send A4 and save status in A0. No W1 reply selects error 43. Use the low digit to dispatch through $314F. Both one and two return zero. The caller polls before fetching another character.
send_buffer_byte:
    ADD transfer_byte         ; 3144 +А
    XCHG                      ; 3145 Обмен
    ST device_reply           ; 3146 ↑А
    ADD send_command          ; 3147 +А
    IO                        ; 3148 Вызов
    ST device_reply           ; 3149 ↑А
    BNW1 signal_device_missing ; 314A УП0
    ADD.L device_reply        ; 314C +МА
    DISPATCH $31              ; 314D ПК
    .byte lo(signal_device_fault) ; 314F status zero · static match to $312E
    .byte lo(finish_buffer_transfer) ; 3150 accepted, busy · print-busy
    .byte lo(finish_buffer_transfer) ; 3151 dispatch offset
.endscope
    .byte $39, $36, $36, $36, $41, $84, $31, $11 ; 3152 unclassified
    .byte $AA, $23, $0C, $F4, $23, $0E, $CE ; 315A unclassified

check_buffer_command_limits:
    ADD B3                    ; 3161 +В
    SUBK 1                    ; 3162 −К
    BW2 .read_response        ; 3163 УП2
    ADD A2                    ; 3165 +А
    SUBK 2                    ; 3166 −К
    BW2 .read_response        ; 3167 УП2
    JMP issue_buffer_command  ; 3169 БП

.read_response:
    ST A0                     ; 316B ↑А
    ADD A4                    ; 316C +А
    IO                        ; 316D Вызов
    ST A0                     ; 316E ↑А
    BNW1 signal_device_missing ; 316F УП0
    CALL dispatch_buffer_status ; 3171 ПВ
    ADD A1                    ; 3173 +А
    SUBK 1                    ; 3174 −К
    BW2 commit_buffer_byte    ; 3175 УП2
    CALL store_buffer_byte    ; 3177 ПВ
    ADD A1                    ; 3179 +А
    SUBK 1                    ; 317A −К
    BW2 issue_buffer_command  ; 317B УП2
    ADDI $0D                  ; 317D +С
    ST A4                     ; 317F ↑А
    JMP .read_response        ; 3180 БП

; observed · Add two to the command base of twelve
read_adc_high_command:
    ADDK 2                    ; 3182 +К
    ADDI $0C                  ; 3183 +С
    ST BE                     ; 3185 ↑В

issue_buffer_command:
    ADD BE                    ; 3186 +В
    IO                        ; 3187 Вызов
    ST A0                     ; 3188 ↑А
    BNW1 signal_device_missing ; 3189 УП0
    CALL dispatch_buffer_status ; 318B ПВ

commit_buffer_byte:
    CALL store_buffer_byte    ; 318D ПВ
    RET                       ; 318F ВВ

; inferred · Set bit one of $68
set_buffer_flag:
    ST A0                     ; 3190 ↑А ?
    ADD [output_flags]        ; 3191 +Я ?
    ORI $02                   ; 3193 ∨ ?
    ST [output_flags]         ; 3195 ↑Я ?
    RET                       ; 3197 ВВ ?

; Static call candidate. Bank selection and return path need a trace.
select_io_device_with_b4:
    ADD B4                    ; 3198 +В ?
    BANK                      ; 3199 УСП ?
    CALL select_io_device     ; 319A ПВ ?
    ST A1                     ; 319C ↑А ?
    ST B5                     ; 319D ↑В ?
    ST BF                     ; 319E ↑В ?
    CALL poll_buffer_status   ; 319F ПВ ?
    ADD A1                    ; 31A1 +А ?
    SUBK 1                    ; 31A2 −К ?
    BW2 finish_buffer_transfer ; 31A3 УП2 ?
    CALL fetch_buffer_byte    ; 31A5 ПВ ?
    ADD A1                    ; 31A7 +А ?
    SUBK 1                    ; 31A8 −К ?
    BW2 .retry_status         ; 31A9 УП2 ?

.dispatch_status:
    ADD B5                    ; 31AB +В ?
    DISPATCH $31              ; 31AC ПК ?
    .byte $B0, $B7, $23, $08, $F4, $6C, $C5, $2F ; 31AE unclassified
    .byte $BB, $23, $0A, $F4, $C5, $11, $44, $F0 ; 31B6 unclassified
    .byte $8F, $30, $31, $9F, $40 ; 31BE unclassified

.retry_status:
    ADD BF                    ; 31C3 +В ?
    ADDK.ST 1                 ; 31C4 +К↑ ?
    JMP .dispatch_status      ; 31C5 БП ?

dispatch_by_b5:
    ADD B5                    ; 31C7 +В
    DISPATCH $31              ; 31C8 ПК
    .byte $83                 ; 31CA unclassified
    .byte lo(read_adc_high_command) ; 31CB dispatch offset

; observed · Select the device in B4 and dispatch on B5
select_adc_operation:
    ADD B4                    ; 31CC +В
    BANK                      ; 31CD УСП
    CALL select_io_device     ; 31CE ПВ
    ST B5                     ; 31D0 ↑В

dispatch_buffer_command:
    ADD B5                    ; 31D1 +В
    DISPATCH $31              ; 31D2 ПК
    .byte lo(issue_device_command_0c) ; 31D4 dispatch offset
    .byte lo(issue_device_command_0e) ; 31D5 dispatch offset

; Dispatch $31D2 index $00
issue_device_command_0c:
    ST A1                     ; 31D6 ↑А
    ADDI $0C                  ; 31D7 +С
    ST A4                     ; 31D9 ↑А
    ADDK 1                    ; 31DA +К
    ST B5                     ; 31DB ↑В
    JMP issue_command_a4      ; 31DC БП

; Dispatch $31D2 index $01
issue_device_command_0e:
    ST A1                     ; 31DE ↑А
    ADDI $0E                  ; 31DF +С
    ST A4                     ; 31E1 ↑А
    ST B5                     ; 31E2 ↑В

issue_command_a4:
    ADD A4                    ; 31E3 +А

; observed · Device 32 commands 12 and 14 in ADC session
sample_adc:
    IO                        ; 31E4 Вызов
    ST A0                     ; 31E5 ↑А
    BNW1 signal_device_missing ; 31E6 УП0
    CALL dispatch_buffer_status ; 31E8 ПВ
    ADD A1                    ; 31EA +А
    SUBK 1                    ; 31EB −К
    BW2 commit_buffer_byte    ; 31EC УП2
    CALL store_buffer_byte    ; 31EE ПВ
    ADD A1                    ; 31F0 +А
    SUBK 1                    ; 31F1 −К
    BW2 dispatch_by_b5        ; 31F2 УП2
    JMP dispatch_buffer_command ; 31F4 БП

; Entry · A missing reply after command four or a byte transfer takes the banked call to error 43. Selection itself detects silence separately at $11AE. The latter is the path in print-off.
signal_device_missing:
    BANK                      ; 31F6 УСП ?
    CALL report_device_missing ; 31F7 ПВ ?

; observed · Bank switch to adjust the cursor then fall through to read
; Contract · Switch banks for the retreat and again for the read. Return the preceding byte in A5 through $31FF.
previous_byte_across_banks:
    BANK                      ; 31F9 УСП
    CALL retreat_program_cursor ; 31FA ПВ

; observed · Bank switch to read the current program byte
read_cursor_across_banks:
    BANK                      ; 31FC УСП
    CALL read_program_byte_at_cursor ; 31FD ПВ
    RET                       ; 31FF ВВ
