; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Character conversion and output handling
; ========================================

.org $3000

; probe-tape-load · from $370D to RET $3006 · ACC $00 → $00
isolate_output_mode:
    ADD [output_flags]        ; 3000 +Я
    ANDI $03                  ; 3002 ∧
    BNW1 .begin_scan_to_separator ; 3004 УП0
    RET                       ; 3006 ВВ

.begin_scan_to_separator:
    CALL scan_to_separator    ; 3007 ПВ ?
    CALL entry_23CD           ; 3009 ПВ ?

; Recorded calls · read before write A2, A7, B3, BD
save_a0_then_add_expression_cell:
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
    BW2 resume_sub_a2         ; 301C УП2
    ADD B3                    ; 301E +В
    SUBK.ST 1                 ; 301F −К↑

repeat_st_a1:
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

; catalog-factory-keyboard · first entry from $3028 with ACC $00
; Dispatch $3028 index $00
test_b5_before_carriage_return:
    SUB B5                    ; 303D −В
    BNW1 resume_sub_l_a2      ; 303E УП0
    ADDI $0D                  ; 3040 +С
    ST BE                     ; 3042 ↑В
    ADD BE                    ; 3043 +В
    ST A4                     ; 3044 ↑А
    ADD B4                    ; 3045 +В
    BANK                      ; 3046 УСП
    CALL select_io_device     ; 3047 ПВ
    CALL compare_b3_with_1    ; 3049 ПВ
    RET                       ; 304B ВВ

; observed · Dispatch on B5 during ADC capture
dispatch_adc_mode:
    ADD B5                    ; 304C +В
    DISPATCH $30              ; 304D ПК
    .byte lo(begin_adc_transfer) ; 304F dispatch offset

resume_sub_l_a2:
    SUB.L A2                  ; 3050 −МА ?
    SUB.L A5                  ; 3051 −МА ?
    CALL select_io_device_with_b4 ; 3052 ПВ ?
    RET                       ; 3054 ВВ ?

invoke_set_buffer_flag:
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

; catalog-bottles-adapted · first entry from $3028 with ACC $00
; Dispatch $3028 index $01
test_single_buffer_flag:
    ST A1                     ; 3072 ↑А
    ADD B5                    ; 3073 +В
    XORI $01                  ; 3074 ДС
    BNW1 invoke_set_buffer_flag ; 3076 УП0
    ADDI $09                  ; 3078 +С
    ST BE                     ; 307A ↑В
    ADD BE                    ; 307B +В
    ST A4                     ; 307C ↑А
    ADD B4                    ; 307D +В
    CALL select_output        ; 307E ПВ

; observed · Return from the output setup path
finish_buffer_setup:
    RET                       ; 3080 ВВ

resume_sub_a2:
    SUB A2                    ; 3081 −А
    BW2 .sub_b3               ; 3082 УП2
    JMP repeat_st_a1          ; 3084 БП

.sub_b3:
    SUB B3                    ; 3086 −В
    BW2 finish_buffer_setup   ; 3087 УП2
    JMP repeat_st_a1          ; 3089 БП

; Recorded calls · read before write B4 · changed on return A0, B5, BE
store_b5_and_clear_b5:
    ST B5                     ; 308B ↑В
    ST B5                     ; 308C ↑В

.retry_test_tape_flags:
    CALL test_tape_flags      ; 308D ПВ
    SUB.L A0                  ; 308F −МА
    BNW1 .st                  ; 3090 УП0
    ADD B5                    ; 3092 +В
    ADDI $9F                  ; 3093 +С
    BW2 .st_b5                ; 3095 УП2
    ST BE                     ; 3097 ↑В
    ADDK 1                    ; 3098 +К
    ST A0                     ; 3099 ↑А
    CALL count_tape_delay     ; 309A ПВ
    ADD B5                    ; 309C +В
    ADDK.ST 1                 ; 309D +К↑
    JMP .retry_test_tape_flags ; 309E БП

.st_b5:
    ST B5                     ; 30A0 ↑В
    SUB B4                    ; 30A1 −В
    BW2 .done                 ; 30A2 УП2
    ADD B4                    ; 30A4 +В ?
    ADDI $A0                  ; 30A5 +С ?
    BW2 .addi_07              ; 30A7 УП2 ?
    JMP .add_07_into_b5       ; 30A9 БП ?

.st:
    ST B5                     ; 30AB ↑В ?
    ADD B4                    ; 30AC +В ?
    ADDK.ST 1                 ; 30AD +К↑ ?
    BW2 .subk_1               ; 30AE УП2 ?
    JMP .retry_test_tape_flags ; 30B0 БП ?

.subk_1:
    SUBK 1                    ; 30B2 −К ?
    ST B4                     ; 30B3 ↑В ?
    JMP .retry_test_tape_flags ; 30B4 БП ?

.addi_07:
    ADDI $07                  ; 30B6 +С ?

.add_07_into_b5:
    ADDI $07                  ; 30B8 +С ?
    ST B5                     ; 30BA ↑В ?

.retry_tape_add_b9:
    CALL tape_add_b9          ; 30BB ПВ ?
    ADD B5                    ; 30BD +В ?
    SUBK.ST 1                 ; 30BE −К↑ ?
    BW2 .retry_tape_add_b9    ; 30BF УП2 ?

.done:
    RET                       ; 30C1 ВВ

; observed · Buffered output source
; Recorded calls · read before write A2, A7, B3, BD
fetch_buffer_byte:
    CALL read_cursor_across_banks ; 30C2 ПВ
    BANK                      ; 30C4 УСП
    CALL bias_cursor_by_minus_one ; 30C5 ПВ
    ADD A2                    ; 30C7 +А
    SUBK.ST 1                 ; 30C8 −К↑
    BW2 .add_a2               ; 30C9 УП2
    ADD B3                    ; 30CB +В
    SUBK.ST 1                 ; 30CC −К↑
    BW2 .st_l_a1              ; 30CD УП2

.add_a2:
    ADD A2                    ; 30CF +А
    ADD B3                    ; 30D0 +В
    BW2 .st_l_a1              ; 30D1 УП2
    ADD A2                    ; 30D3 +А
    ADD B3                    ; 30D4 +В
    XORI $00                  ; 30D5 ДС
    BNW1 .st_l_a1             ; 30D7 УП0
    ADDK 1                    ; 30D9 +К

.st_l_a1:
    ST.L A1                   ; 30DA ↑МА
    RET                       ; 30DB ВВ

; observed · Store A5 through BD:A7 and retreat the cursor
; Recorded calls · read before write A2, A5, A7, B3, BD · changed on return A1, A2, A7, B3, BD
store_buffer_byte:
    ADD BD                    ; 30DC +В
    PAGE                      ; 30DD УСМ
    ADD A5                    ; 30DE +А
    ST [A7]                   ; 30DF ↑(А)
    BANK                      ; 30E0 УСП
    CALL bias_cursor_by_minus_one ; 30E1 ПВ
    ADD A2                    ; 30E3 +А
    SUBK 3                    ; 30E4 −К
    BW2 .st_l_a1              ; 30E5 УП2
    ADD B3                    ; 30E7 +В
    SUBK 1                    ; 30E8 −К
    BW2 .add_a2               ; 30E9 УП2
    ADDK 1                    ; 30EB +К

.st_l_a1:
    ST.L A1                   ; 30EC ↑МА

.add_a2:
    ADD A2                    ; 30ED +А
    SUBK.ST 1                 ; 30EE −К↑

; observed · Test W2 before decrementing B3
; Recorded calls · read before write B3 · changed on return B3
decrement_buffer_high_if_needed:
    BW2 .done                 ; 30EF УП2
    ADD B3                    ; 30F1 +В
    SUBK.ST 1                 ; 30F2 −К↑
    RET                       ; 30F3 ВВ
    .byte $13, $EE, $3B, $13, $EE ; 30F4 unclassified

.done:
    RET                       ; 30F9 ВВ

; Static call candidate. Bank selection and return path need a trace.
scan_to_separator_into_statement_flag:
    CALL scan_to_separator    ; 30FA ПВ ?
    ST [statement_flag]       ; 30FC ↑Я ?
    RET                       ; 30FE ВВ ?
    .byte $00                 ; 30FF unclassified

.org $3100

; observed · Select the printer and issue buffered output
write_printer_buffer:
    ADD B4                    ; 3100 +В
    BANK                      ; 3101 УСП
    CALL select_io_device     ; 3102 ПВ
    ADDI $08                  ; 3104 +С
    ST A4                     ; 3106 ↑А
    ADDI $0A                  ; 3107 +С
    ST BE                     ; 3109 ↑В

.retry_poll_buffer_status:
    CALL poll_buffer_status   ; 310A ПВ
    ADD A1                    ; 310C +А
    SUBK 1                    ; 310D −К
    BW2 finish_buffer_transfer ; 310E УП2
    CALL fetch_buffer_byte    ; 3110 ПВ
    ADD A1                    ; 3112 +А
    SUBK 1                    ; 3113 −К
    BW2 .add_be               ; 3114 УП2
    CALL send_buffer_byte     ; 3116 ПВ
    ST A4                     ; 3118 ↑А
    ADDI $09                  ; 3119 +С
    ST A4                     ; 311B ↑А
    JMP .retry_poll_buffer_status ; 311C БП

.add_be:
    ADD BE                    ; 311E +В
    ST A4                     ; 311F ↑А
    CALL send_buffer_byte     ; 3120 ПВ
    RET                       ; 3122 ВВ

; observed · Issue command four and test the selected device
poll_buffer_status:
    ST A0                     ; 3123 ↑А
    ADDK 4                    ; 3124 +К

; observed · Poll selected device
query_output_status:
    IO                        ; 3125 Вызов
    ST A0                     ; 3126 ↑А
    BNW1 signal_device_missing ; 3127 УП0

; observed · Exchange the reply into A5 and dispatch on the status nibble
; Recorded calls · read before write A0 · changed on return A0, A5
dispatch_buffer_status:
    XCHG                      ; 3129 Обмен
    ST A5                     ; 312A ↑А
    ADD.L A0                  ; 312B +МА
    DISPATCH $31              ; 312C ПК
    .byte $36                 ; 312E unclassified
    .byte lo(poll_buffer_status) ; 312F dispatch offset
    .byte lo(finish_buffer_transfer) ; 3130 dispatch offset
    .byte $39, $36, $36, $36, $41, $31, $13, $C5 ; 3131 unclassified
    .byte $D0, $24, $68, $22, $01, $25, $68 ; 3139 unclassified

; observed · Return from a shared buffered transfer path
finish_buffer_transfer:
    RET                       ; 3140 ВВ
    .byte $F1, $5C, $3B       ; 3141 unclassified

; observed · Transfer A5 via XCHG and A4, CRT or printer
; Recorded calls · read before write A4, A5 · changed on return A0
send_buffer_byte:
    ADD A5                    ; 3144 +А
    XCHG                      ; 3145 Обмен
    ST A0                     ; 3146 ↑А
    ADD A4                    ; 3147 +А
    IO                        ; 3148 Вызов
    ST A0                     ; 3149 ↑А
    BNW1 signal_device_missing ; 314A УП0
    ADD.L A0                  ; 314C +МА
    DISPATCH $31              ; 314D ПК
    .byte $36, $40            ; 314F unclassified
    .byte lo(finish_buffer_transfer) ; 3151 dispatch offset
    .byte $39, $36, $36, $36, $41, $84, $31, $11 ; 3152 unclassified
    .byte $AA, $23, $0C, $F4, $23, $0E, $CE ; 315A unclassified

; catalog-factory-keyboard · from $3049 to RET $318F · ACC $00 → $00
compare_b3_with_1:
    ADD B3                    ; 3161 +В
    SUBK 1                    ; 3162 −К
    BW2 .st_a0                ; 3163 УП2
    ADD A2                    ; 3165 +А
    SUBK 2                    ; 3166 −К
    BW2 .st_a0                ; 3167 УП2
    JMP issue_command_be      ; 3169 БП

.st_a0:
    ST A0                     ; 316B ↑А
    ADD A4                    ; 316C +А
    IO                        ; 316D Вызов
    ST A0                     ; 316E ↑А
    BNW1 signal_device_missing ; 316F УП0
    CALL dispatch_buffer_status ; 3171 ПВ
    ADD A1                    ; 3173 +А
    SUBK 1                    ; 3174 −К
    BW2 invoke_store_buffer_byte ; 3175 УП2
    CALL store_buffer_byte    ; 3177 ПВ
    ADD A1                    ; 3179 +А
    SUBK 1                    ; 317A −К
    BW2 issue_command_be      ; 317B УП2
    ADDI $0D                  ; 317D +С
    ST A4                     ; 317F ↑А
    JMP .st_a0                ; 3180 БП

; observed · Add two to the command base of twelve
read_adc_high_command:
    ADDK 2                    ; 3182 +К
    ADDI $0C                  ; 3183 +С
    ST BE                     ; 3185 ↑В

issue_command_be:
    ADD BE                    ; 3186 +В
    IO                        ; 3187 Вызов
    ST A0                     ; 3188 ↑А
    BNW1 signal_device_missing ; 3189 УП0
    CALL dispatch_buffer_status ; 318B ПВ

invoke_store_buffer_byte:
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
    BW2 .add_bf               ; 31A9 УП2 ?

.add_b5:
    ADD B5                    ; 31AB +В ?
    DISPATCH $31              ; 31AC ПК ?
    .byte $B0, $B7, $23, $08, $F4, $6C, $C5, $2F ; 31AE unclassified
    .byte $BB, $23, $0A, $F4, $C5, $11, $44, $F0 ; 31B6 unclassified
    .byte $8F, $30, $31, $9F, $40 ; 31BE unclassified

.add_bf:
    ADD BF                    ; 31C3 +В ?
    ADDK.ST 1                 ; 31C4 +К↑ ?
    JMP .add_b5               ; 31C5 БП ?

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

repeat_add_b5:
    ADD B5                    ; 31D1 +В
    DISPATCH $31              ; 31D2 ПК
    .byte lo(issue_device_command_0c) ; 31D4 dispatch offset
    .byte lo(issue_device_command_0e) ; 31D5 dispatch offset

; catalog-adc · first entry from $31D2 with ACC $00
; Dispatch $31D2 index $00
issue_device_command_0c:
    ST A1                     ; 31D6 ↑А
    ADDI $0C                  ; 31D7 +С
    ST A4                     ; 31D9 ↑А
    ADDK 1                    ; 31DA +К
    ST B5                     ; 31DB ↑В
    JMP issue_command_a4      ; 31DC БП

; catalog-adc · first entry from $31D2 with ACC $00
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
    BW2 invoke_store_buffer_byte ; 31EC УП2
    CALL store_buffer_byte    ; 31EE ПВ
    ADD A1                    ; 31F0 +А
    SUBK 1                    ; 31F1 −К
    BW2 dispatch_by_b5        ; 31F2 УП2
    JMP repeat_add_b5         ; 31F4 БП

signal_device_missing:
    BANK                      ; 31F6 УСП ?
    CALL report_device_missing ; 31F7 ПВ ?

; observed · Bank switch to adjust the cursor then fall through to read
; Recorded calls · read before write A7, BD · changed on return A5, A7
previous_byte_across_banks:
    BANK                      ; 31F9 УСП
    CALL bias_cursor_by_minus_one ; 31FA ПВ

; observed · Bank switch to read the current program byte
; Recorded calls · read before write A7, BD · changed on return A5
read_cursor_across_banks:
    BANK                      ; 31FC УСП
    CALL read_program_byte_at_cursor ; 31FD ПВ
    RET                       ; 31FF ВВ
