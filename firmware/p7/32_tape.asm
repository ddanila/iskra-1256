; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.
; Cassette status, commands and block transfers
; =============================================

.org $3200

invoke_compare_tape_status:
    CALL compare_tape_status  ; 3200 ПВ ?
    RET                       ; 3202 ВВ ?

; Recorded calls · changed on return B4, BF
begin_test_tape_flags:
    CALL test_tape_flags      ; 3203 ПВ
    ADD.L A0                  ; 3205 +МА
    ST B4                     ; 3206 ↑В
    ADDK 4                    ; 3207 +К
    ST BF                     ; 3208 ↑В
    RET                       ; 3209 ВВ
    .byte $3F, $3F            ; 320A unclassified

; observed · ВВОД cassette read path
; Recorded calls · read before write B5
check_tape_input:
    ADD B5                    ; 320C +В
    XORI $0C                  ; 320D ДС
    BW1 check_tape_ready      ; 320F УП1
    JMP invoke_compare_tape_status ; 3211 БП ?
    .byte $D0, $D0            ; 3213 unclassified

; Static candidate | writes $18,$19,$1C
; Static call candidate. Bank selection and return path need a trace.
tape_add_1:
    ADDK 1                    ; 3215 +К ?
    ST.H A0                   ; 3216 ↑СА ?
    ADDI $0D                  ; 3217 +С ?
    ST B5                     ; 3219 ↑В ?
    ADD B5                    ; 321A +В ?
    ST BF                     ; 321B ↑В ?
    CALL send_tape_control_byte ; 321C ПВ ?
    CALL tape_add_05          ; 321E ПВ ?
    ADDI $0C                  ; 3220 +С ?
    IO                        ; 3222 Вызов ?
    ST.L A0                   ; 3223 ↑МА ?
    BNW1 begin_tape_store_low_a0 ; 3224 УП0 ?
    ADDK 1                    ; 3226 +К ?
    ST.L A4                   ; 3227 ↑МА ?
    CALL accept_tape_reply    ; 3228 ПВ ?
    JMP resume_st_l_a0        ; 322A БП ?

; observed · Cassette command 12
; Recorded calls · read before write A1, A2, A7, B3, BD
tape_read_c:
    ADDI $0C                  ; 322C +С
    ST B5                     ; 322E ↑В
    ADDK 1                    ; 322F +К
    ST.H A0                   ; 3230 ↑СА
    ST B4                     ; 3231 ↑В
    ADDI $0C                  ; 3232 +С
    ST BF                     ; 3234 ↑В
    CALL send_tape_control_byte ; 3235 ПВ
    CALL add_1b_into_a0       ; 3237 ПВ
    ST.L A0                   ; 3239 ↑МА
    ADD B5                    ; 323A +В
    IO                        ; 323B Вызов
    ST.L A0                   ; 323C ↑МА
    BNW1 begin_tape_store_low_a0 ; 323D УП0
    ADDK 1                    ; 323F +К
    ST.L A4                   ; 3240 ↑МА
    CALL accept_tape_reply    ; 3241 ПВ
    ADD [transfer_flag]       ; 3243 +Я
    XORI $00                  ; 3245 ДС
    BW1 resume_st_l_a0        ; 3247 УП1
    ADD.L A4                  ; 3249 +МА ?
    XORI $01                  ; 324A ДС ?
    BNW1 begin_signal_tape_error ; 324C УП0 ?
    ADDI $09                  ; 324E +С ?
    ST.L A4                   ; 3250 ↑МА ?
    CALL send_next_tape_byte  ; 3251 ПВ ?
    RET                       ; 3253 ВВ ?

resume_st_l_a0:
    ST.L A0                   ; 3254 ↑МА
    ST A1                     ; 3255 ↑А
    ST A4                     ; 3256 ↑А

; observed · Send control followed by cassette command thirteen
read_next_tape_block:
    ADDK 1                    ; 3257 +К
    ST.H A0                   ; 3258 ↑СА
    ST B4                     ; 3259 ↑В
    ADD B5                    ; 325A +В
    ST BF                     ; 325B ↑В
    CALL send_tape_control_byte ; 325C ПВ
    ADDI $0D                  ; 325E +С

; observed · Cassette command 13
tape_read_d:
    IO                        ; 3260 Вызов
    ST.L A0                   ; 3261 ↑МА
    BNW1 begin_tape_store_low_a0 ; 3262 УП0
    CALL accept_tape_reply    ; 3264 ПВ
    ADD.H A0                  ; 3266 +СА
    DISPATCH $32              ; 3267 ПК
    .byte lo(begin_add_1b_into_a0) ; 3269 dispatch offset
    .byte lo(dispatch_tape_input_phase) ; 326A dispatch offset

; observed · Use the high nibble of A1 to select a read phase
dispatch_tape_input_phase:
    ADD.H A1                  ; 326B +СА
    DISPATCH $32              ; 326C ПК
    .byte lo(store_tape_data_byte) ; 326E dispatch offset
    .byte $77                 ; 326F unclassified

; observed · Store the byte then dispatch on the high nibble of A4
store_tape_data_byte:
    CALL store_buffer_byte    ; 3270 ПВ
    ADD.H A4                  ; 3272 +СА
    DISPATCH $32              ; 3273 ПК
    .byte lo(read_next_tape_block) ; 3275 dispatch offset
    .byte lo(mark_and_read_tape_block) ; 3276 dispatch offset

; probe-tape-load · first entry from $3273 with ACC $00
; Dispatch $3273 index $01
mark_and_read_tape_block:
    ADDK 1                    ; 3277 +К
    ST.H A1                   ; 3278 ↑СА
    JMP read_next_tape_block  ; 3279 БП

; probe-tape-load · first entry from $3267 with ACC $00
begin_add_1b_into_a0:
    CALL add_1b_into_a0       ; 327B ПВ
    ADDI $08                  ; 327D +С
    ST BF                     ; 327F ↑В
    CALL send_tape_control_byte ; 3280 ПВ
    CALL tape_add_0d          ; 3282 ПВ
    RET                       ; 3284 ВВ

; observed · Read A5 via XCHG and dispatch on the status nibble
; Recorded calls · read before write A0, A1, A4, B4, B5 · changed on return A0, A4, A5
accept_tape_reply:
    XCHG                      ; 3285 Обмен
    ST A5                     ; 3286 ↑А
    ADD.L A0                  ; 3287 +МА
    DISPATCH $32              ; 3288 ПК
    .byte $E4                 ; 328A unclassified
    .byte lo(begin_check_tape_input) ; 328B dispatch offset
    .byte lo(copy_a1_low_to_a4_high) ; 328C dispatch offset
    .byte $95, $E4, $E4, $E4, $E4 ; 328D unclassified

; probe-tape-load · first entry from $3288 with ACC $00
copy_a1_low_to_a4_high:
    ADD.L A1                  ; 3292 +МА
    ST.H A4                   ; 3293 ↑СА
    RET                       ; 3294 ВВ
    .byte $A1, $30, $32, $9A, $A5, $94, $30, $32 ; 3295 unclassified
    .byte $9F, $A4, $11, $39, $91, $E4, $3B, $D4 ; 329D unclassified
    .byte $3B                 ; 32A5 unclassified

; probe-tape-load · first entry from $3288 with ACC $00
begin_check_tape_input:
    CALL check_tape_input     ; 32A6 ПВ
    ADD.L A0                  ; 32A8 +МА
    DISPATCH $32              ; 32A9 ПК
    .byte $E4                 ; 32AB unclassified
    .byte lo(increase_b4_by_2) ; 32AC dispatch offset

; probe-tape-load · first entry from $32A9 with ACC $00
increase_b4_by_2:
    ADD B4                    ; 32AD +В
    ADDK.ST 2                 ; 32AE +К↑
    BW2 test_a4_low_against_00 ; 32AF УП2

issue_command_4:
    ADDK 4                    ; 32B1 +К

; observed · Cassette status command 4
tape_poll:
    IO                        ; 32B2 Вызов
    ST.L A0                   ; 32B3 ↑МА
    BNW1 begin_tape_store_low_a0 ; 32B4 УП0
    JMP accept_tape_reply     ; 32B6 БП

test_a4_low_against_00:
    ADD.L A4                  ; 32B8 +МА
    XORI $00                  ; 32B9 ДС
    BNW1 issue_command_4      ; 32BB УП0
    ST.H A0                   ; 32BD ↑СА
    RET                       ; 32BE ВВ

; observed · Mask cassette reply with $0D and compare with nine
; Recorded calls · changed on return A0
check_tape_ready:
    CALL tape_control         ; 32BF ПВ
    XCHG                      ; 32C1 Обмен
    ANDI $0D                  ; 32C2 ∧
    XORI $09                  ; 32C4 ДС
    BNW1 .st_l_a0             ; 32C6 УП0
    ADDK 1                    ; 32C8 +К

.st_l_a0:
    ST.L A0                   ; 32C9 ↑МА
    RET                       ; 32CA ВВ

; Static call candidate. Bank selection and return path need a trace.
tape_add_b9:
    ADDI $B9                  ; 32CB +С ?
    ADDI $19                  ; 32CD +С ?

; Recorded calls · changed on return A0
tape_add_05:
    ADDI $05                  ; 32CF +С

; Recorded calls · changed on return A0
tape_add_0d:
    ADDI $0D                  ; 32D1 +С

; Recorded calls · changed on return A0, BE
add_1b_into_a0:
    ADDI $1B                  ; 32D3 +С
    ST A0                     ; 32D5 ↑А
    ST BE                     ; 32D6 ↑В

; observed · Count down A0 with an inner BE loop
; Recorded calls · read before write A0, BE · changed on return A0
count_tape_delay:
    ADD A0                    ; 32D7 +А
    SUBK.ST 1                 ; 32D8 −К↑
    BW2 .add_be               ; 32D9 УП2
    RET                       ; 32DB ВВ

.add_be:
    ADD BE                    ; 32DC +В
    ADDK.ST 2                 ; 32DD +К↑
    BW2 count_tape_delay      ; 32DE УП2
    JMP .add_be               ; 32E0 БП

begin_tape_store_low_a0:
    CALL tape_store_low_a0    ; 32E2 ПВ ?

begin_signal_tape_error:
    CALL signal_tape_error    ; 32E4 ПВ ?

; observed · Issue command 15 at $32EA
; Recorded calls · changed on return A0
tape_control:
    ST.L A0                   ; 32E6 ↑МА
    ST.L A0                   ; 32E7 ↑МА
    ADDI $0F                  ; 32E8 +С
    IO                        ; 32EA Вызов
    ST.L A0                   ; 32EB ↑МА
    BNW1 begin_tape_store_low_a0 ; 32EC УП0
    ADD.L A0                  ; 32EE +МА
    XORI $02                  ; 32EF ДС
    BNW1 begin_signal_tape_error ; 32F1 УП0
    RET                       ; 32F3 ВВ

; Recorded calls · read before write A7, B9, BD
tape_program_previous_program_byte:
    BANK                      ; 32F4 УСП
    CALL program_previous_program_byte ; 32F5 ПВ
    ADD [output_limit]        ; 32F7 +Я
    SUB B4                    ; 32F9 −В
    SUBK 1                    ; 32FA −К
    ST A0                     ; 32FB ↑А
    CALL check_count          ; 32FC ПВ
    ST A1                     ; 32FE ↑А
    RET                       ; 32FF ВВ

.org $3300

; observed · Cassette device selection
tape_select:
    ADD B4                    ; 3300 +В
    BANK                      ; 3301 УСП
    CALL select_io_device     ; 3302 ПВ
    CALL test_tape_bit_three  ; 3304 ПВ
    ADD.L A0                  ; 3306 +МА
    DISPATCH $33              ; 3307 ПК
    .byte lo(test_tape_status) ; 3309 dispatch offset
    .byte $04                 ; 330A unclassified

; observed · Check cassette status bit zero before dispatch
test_tape_status:
    CALL test_tape_bit_zero   ; 330B ПВ
    ADD.L A0                  ; 330D +МА
    DISPATCH $33              ; 330E ПК
    .byte $12                 ; 3310 unclassified
    .byte lo(dispatch_tape_direction) ; 3311 dispatch offset
    .byte $12, $CB, $13, $C3, $90, $30, $33, $E5 ; 3312 unclassified
    .byte $1B                 ; 331A unclassified

; observed · Select input or output using B5
dispatch_tape_direction:
    ADD B5                    ; 331B +В
    DISPATCH $33              ; 331C ПК
    .byte lo(begin_tape_read) ; 331E dispatch offset
    .byte lo(begin_test_tape_bit_four) ; 331F dispatch offset
    .byte $EB, $22, $24, $6B, $20, $13, $2C, $2D ; 3320 unclassified
    .byte $13, $DB, $13, $90, $3B, $23, $0E, $CF ; 3328 unclassified
    .byte $2F, $2A            ; 3330 unclassified

; probe-tape-save · first entry from $331C with ACC $00
begin_test_tape_bit_four:
    CALL test_tape_bit_four   ; 3332 ПВ
    ADD.L A0                  ; 3334 +МА
    DISPATCH $33              ; 3335 ПК
    .byte lo(set_tape_flag)   ; 3337 dispatch offset
    .byte $39, $31, $13, $BF  ; 3338 unclassified

; inferred · Restore the program pair and prepare cassette output
load_tape_line_position:
    CALL restore_encoded_line_position ; 333C ПВ ?
    CALL add_position_page_into_ba ; 333E ПВ ?

; probe-tape-save · first entry from $3335 with ACC $00
; Dispatch $3335 index $00
set_tape_flag:
    ADDI $08                  ; 3340 +С
    ST.L A4                   ; 3342 ↑МА
    ADD B4                    ; 3343 +В
    ADD B4                    ; 3344 +В
    BW2 .begin_test_tape_flags ; 3345 УП2
    JMP begin_tape_read       ; 3347 БП ?

.begin_test_tape_flags:
    CALL begin_test_tape_flags ; 3349 ПВ
    CALL send_tape_control_byte ; 334B ПВ
    CALL store_b5_and_clear_b5 ; 334D ПВ
    CALL check_tape_ready     ; 334F ПВ
    ADD.L A0                  ; 3351 +МА
    DISPATCH $33              ; 3352 ПК
    .byte $E5                 ; 3354 unclassified
    .byte lo(send_tape_control_four) ; 3355 dispatch offset

; probe-tape-save · first entry from $3352 with ACC $00
; Dispatch $3352 index $01
send_tape_control_four:
    ST A0                     ; 3356 ↑А

; observed · Fetch a buffered byte and send via command in A4
send_next_tape_byte:
    ADDK 4                    ; 3357 +К
    ST BF                     ; 3358 ↑В
    CALL send_tape_control_byte ; 3359 ПВ
    CALL fetch_buffer_byte    ; 335B ПВ
    ADD A5                    ; 335D +А
    XCHG                      ; 335E Обмен
    ST.L A0                   ; 335F ↑МА
    ADD.L A4                  ; 3360 +МА

; observed · ВЫВОД cassette write path
tape_write_io:
    IO                        ; 3361 Вызов
    ST.L A0                   ; 3362 ↑МА
    BNW1 tape_store_low_a0    ; 3363 УП0
    ADD.L A0                  ; 3365 +МА
    DISPATCH $33              ; 3366 ПК
    .byte $E5, $82            ; 3368 unclassified
    .byte lo(dispatch_by_a1_low) ; 336A dispatch offset
    .byte $E5, $E5, $E5, $E5, $E5 ; 336B unclassified

; probe-tape-save · first entry from $3366 with ACC $00
dispatch_by_a1_low:
    ADD.L A1                  ; 3370 +МА
    DISPATCH $33              ; 3371 ПК
    .byte lo(select_tape_command_nine) ; 3373 dispatch offset
    .byte lo(send_tape_control_five) ; 3374 dispatch offset

; observed · Store nine in the command nibble and resume writing
select_tape_command_nine:
    ADDI $09                  ; 3375 +С
    ST.L A4                   ; 3377 ↑МА
    JMP send_next_tape_byte   ; 3378 БП

; probe-tape-save · first entry from $3371 with ACC $00
; Dispatch $3371 index $01
send_tape_control_five:
    CALL tape_add_05          ; 337A ПВ
    ST BF                     ; 337C ↑В
    CALL send_tape_control_byte ; 337D ПВ
    CALL tape_add_0d          ; 337F ПВ
    RET                       ; 3381 ВВ
    .byte $12, $BF, $90, $30, $33, $E5, $89, $6F ; 3382 unclassified
    .byte $D4, $2F, $60       ; 338A unclassified

; observed · Enter the command twelve path
begin_tape_read:
    CALL tape_read_c          ; 338D ПВ
    RET                       ; 338F ВВ

; observed · Exchange BF and issue command eleven
; Recorded calls · read before write BF · changed on return A0
send_tape_control_byte:
    ADD BF                    ; 3390 +В
    XCHG                      ; 3391 Обмен
    ST.L A0                   ; 3392 ↑МА
    ADDI $0B                  ; 3393 +С
    IO                        ; 3395 Вызов
    ST.L A0                   ; 3396 ↑МА
    BNW1 tape_store_low_a0    ; 3397 УП0
    ADD.L A0                  ; 3399 +МА
    XORI $02                  ; 339A ДС
    BNW1 signal_tape_error    ; 339C УП0
    RET                       ; 339E ВВ

; observed · Test mask $10 in the cassette control reply
; Recorded calls · changed on return A0
test_tape_bit_four:
    CALL tape_control         ; 339F ПВ
    XCHG                      ; 33A1 Обмен
    ANDI $10                  ; 33A2 ∧
    XORI $10                  ; 33A4 ДС
    BNW1 .st_l_a0             ; 33A6 УП0
    ADDK 1                    ; 33A8 +К ?

.st_l_a0:
    ST.L A0                   ; 33A9 ↑МА
    RET                       ; 33AA ВВ

; inferred · Mask the reply with $0B and compare with nine
compare_tape_status:
    CALL tape_control         ; 33AB ПВ ?
    XCHG                      ; 33AD Обмен ?
    ANDI $0B                  ; 33AE ∧ ?
    XORI $09                  ; 33B0 ДС ?
    BNW1 .st_l_a0             ; 33B2 УП0 ?
    ADDK 1                    ; 33B4 +К ?

.st_l_a0:
    ST.L A0                   ; 33B5 ↑МА ?
    RET                       ; 33B6 ВВ ?

; observed · Test bits selected by $42
; Recorded calls · changed on return A0
test_tape_flags:
    CALL tape_control         ; 33B7 ПВ
    XCHG                      ; 33B9 Обмен
    ANDI $42                  ; 33BA ∧
    PAGE                      ; 33BC УСМ
    PAGE                      ; 33BD УСМ
    BW1 .st_l_a0              ; 33BE УП1
    ADDK 1                    ; 33C0 +К ?

.st_l_a0:
    ST.L A0                   ; 33C1 ↑МА
    RET                       ; 33C2 ВВ

; observed · Test mask one
; Recorded calls · changed on return A0
test_tape_bit_zero:
    CALL tape_control         ; 33C3 ПВ
    XCHG                      ; 33C5 Обмен
    ANDI $01                  ; 33C6 ∧
    XORI $01                  ; 33C8 ДС
    BNW1 .st_l_a0             ; 33CA УП0
    ADDK 1                    ; 33CC +К

.st_l_a0:
    ST.L A0                   ; 33CD ↑МА
    RET                       ; 33CE ВВ

; observed · Test mask eight
test_tape_bit_three:
    CALL tape_control         ; 33CF ПВ
    XCHG                      ; 33D1 Обмен
    ANDI $08                  ; 33D2 ∧
    XORI $08                  ; 33D4 ДС
    BNW1 .st_l_a0             ; 33D6 УП0
    ADDK 1                    ; 33D8 +К ?

.st_l_a0:
    ST.L A0                   ; 33D9 ↑МА
    RET                       ; 33DA ВВ
    .byte $23, $0F, $CF, $3B  ; 33DB unclassified

; Static call candidate. Bank selection and return path need a trace.
tape_store_low_a0:
    ST.L A0                   ; 33DF ↑МА ?
    ADDK 1                    ; 33E0 +К ?
    IO                        ; 33E1 Вызов ?
    BANK                      ; 33E2 УСП ?
    CALL report_device_missing ; 33E3 ПВ ?

; inferred · Issue command one before entering the error ladder
signal_tape_error:
    ST.L A0                   ; 33E5 ↑МА ?
    ADDK 1                    ; 33E6 +К ?
    IO                        ; 33E7 Вызов ?
    BANK                      ; 33E8 УСП ?
    CALL report_device_failure ; 33E9 ПВ ?
    CALL tape_add_1           ; 33EB ПВ ?
    RET                       ; 33ED ВВ ?
    .byte $10, $50, $3B       ; 33EE unclassified

; Static call candidate. Bank selection and return path need a trace.
tape_previous_byte_across_banks:
    CALL previous_byte_across_banks ; 33F1 ПВ ?

; catalog-manual-delimiter · from $37D2 to RET $33FC · ACC $00 → $00
subtract_a2_from_a7:
    ADD A7                    ; 33F3 +А
    SUB A2                    ; 33F4 −А
    SUBK 1                    ; 33F5 −К
    BW2 .done                 ; 33F6 УП2
    ADD B3                    ; 33F8 +В ?
    SUB BD                    ; 33F9 −В ?
    BW2 .bad_transfer         ; 33FA УП2 ?

.done:
    RET                       ; 33FC ВВ

.bad_transfer:
    BANK                      ; 33FD УСП ?
    CALL report_transfer_parameter_mismatch ; 33FE ПВ ?
