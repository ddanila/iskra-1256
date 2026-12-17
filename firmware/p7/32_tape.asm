; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3200

loop_3200:
    CALL call_32E6_33AB       ; 3200 ПВ ?
    RET                       ; 3202 ВВ ?

; Traced | reads $18 | writes $24,$2F
call_33B7_3203:
    CALL call_32E6_33B7       ; 3203 ПВ
    ADD.L A0                  ; 3205 +МА
    ST B4                     ; 3206 ↑В
    ADDK 4                    ; 3207 +К
    ST BF                     ; 3208 ↑В
    RET                       ; 3209 ВВ
    .byte $3F, $3F            ; 320A unclassified

; observed · ВВОД cassette read path
; Traced | reads $25
check_tape_input:
    ADD B5                    ; 320C +В
    XORI $0C                  ; 320D ДС
    BW1 call_32E6_32BF        ; 320F УП1
    JMP loop_3200             ; 3211 БП ?
    .byte $D0, $D0            ; 3213 unclassified

; Static candidate | writes $18,$19,$1C
sub_3215:
    ADDK 1                    ; 3215 +К ?
    ST.H A0                   ; 3216 ↑СА ?
    ADDI $0D                  ; 3217 +С ?
    ST B5                     ; 3219 ↑В ?
    ADD B5                    ; 321A +В ?
    ST BF                     ; 321B ↑В ?
    CALL device_io_3390       ; 321C ПВ ?
    CALL sub_32CF             ; 321E ПВ ?
    ADDI $0C                  ; 3220 +С ?
    IO                        ; 3222 Вызов ?
    ST.L A0                   ; 3223 ↑МА ?
    BNW1 loop_32E2            ; 3224 УП0 ?
    ADDK 1                    ; 3226 +К ?
    ST.L A4                   ; 3227 ↑МА ?
    CALL sub_3285             ; 3228 ПВ ?
    JMP branch_3254           ; 322A БП ?

; observed · Cassette command 12
; Traced | reads $25,$6B | writes 6 addresses | devices $08
tape_read_c:
    ADDI $0C                  ; 322C +С
    ST B5                     ; 322E ↑В
    ADDK 1                    ; 322F +К
    ST.H A0                   ; 3230 ↑СА
    ST B4                     ; 3231 ↑В
    ADDI $0C                  ; 3232 +С
    ST BF                     ; 3234 ↑В
    CALL device_io_3390       ; 3235 ПВ
    CALL sub_32D3             ; 3237 ПВ
    ST.L A0                   ; 3239 ↑МА
    ADD B5                    ; 323A +В
    IO                        ; 323B Вызов
    ST.L A0                   ; 323C ↑МА
    BNW1 loop_32E2            ; 323D УП0
    ADDK 1                    ; 323F +К
    ST.L A4                   ; 3240 ↑МА
    CALL sub_3285             ; 3241 ПВ
    ADD [$6B]                 ; 3243 +Я
    XORI $00                  ; 3245 ДС
    BW1 branch_3254           ; 3247 УП1
    ADD.L A4                  ; 3249 +МА ?
    XORI $01                  ; 324A ДС ?
    BNW1 loop_32E4            ; 324C УП0 ?
    ADDI $09                  ; 324E +С ?
    ST.L A4                   ; 3250 ↑МА ?
    CALL device_io_3357       ; 3251 ПВ ?
    RET                       ; 3253 ВВ ?

branch_3254:
    ST.L A0                   ; 3254 ↑МА
    ST A1                     ; 3255 ↑А
    ST A4                     ; 3256 ↑А

; Traced | reads $18,$25 | writes $18,$24,$2F | devices $08
device_io_3257:
    ADDK 1                    ; 3257 +К
    ST.H A0                   ; 3258 ↑СА
    ST B4                     ; 3259 ↑В
    ADD B5                    ; 325A +В
    ST BF                     ; 325B ↑В
    CALL device_io_3390       ; 325C ПВ
    ADDI $0D                  ; 325E +С

; observed · Cassette command 13
tape_read_d:
    IO                        ; 3260 Вызов
    ST.L A0                   ; 3261 ↑МА
    BNW1 loop_32E2            ; 3262 УП0
    CALL sub_3285             ; 3264 ПВ
    ADD.H A0                  ; 3266 +СА
    DISPATCH $32              ; 3267 ПК
    .byte lo(call_32D3_327B), lo(case_326B) ; 3269 dispatch offsets

; Traced | reads $19
case_326B:
    ADD.H A1                  ; 326B +СА
    DISPATCH $32              ; 326C ПК
    .byte lo(call_30DC_3270)  ; 326E dispatch offsets
    .byte $77                 ; 326F unclassified

; Traced | reads $1C
call_30DC_3270:
    CALL sub_30DC             ; 3270 ПВ
    ADD.H A4                  ; 3272 +СА
    DISPATCH $32              ; 3273 ПК
    .byte lo(device_io_3257), lo(case_3277) ; 3275 dispatch offsets

; Traced | writes $19
case_3277:
    ADDK 1                    ; 3277 +К
    ST.H A1                   ; 3278 ↑СА
    JMP device_io_3257        ; 3279 БП

; Traced | writes $2F
call_32D3_327B:
    CALL sub_32D3             ; 327B ПВ
    ADDI $08                  ; 327D +С
    ST BF                     ; 327F ↑В
    CALL device_io_3390       ; 3280 ПВ
    CALL sub_32D1             ; 3282 ПВ
    RET                       ; 3284 ВВ

; Traced | reads $18 | writes $1D
sub_3285:
    XCHG                      ; 3285 Обмен
    ST A5                     ; 3286 ↑А
    ADD.L A0                  ; 3287 +МА
    DISPATCH $32              ; 3288 ПК
    .byte $E4                 ; 328A unclassified
    .byte lo(call_320C_32A6), lo(case_3292) ; 328B dispatch offsets
    .byte $95, $E4, $E4, $E4, $E4 ; 328D unclassified

; Traced | reads $19 | writes $1C
case_3292:
    ADD.L A1                  ; 3292 +МА
    ST.H A4                   ; 3293 ↑СА
    RET                       ; 3294 ВВ
    .byte $A1, $30, $32, $9A, $A5, $94, $30, $32 ; 3295 unclassified
    .byte $9F, $A4, $11, $39, $91, $E4, $3B, $D4 ; 329D unclassified
    .byte $3B                 ; 32A5 unclassified

; Traced | reads $18
call_320C_32A6:
    CALL check_tape_input     ; 32A6 ПВ
    ADD.L A0                  ; 32A8 +МА
    DISPATCH $32              ; 32A9 ПК
    .byte $E4                 ; 32AB unclassified
    .byte lo(device_io_32AD)  ; 32AC dispatch offsets

; Traced | reads $1C,$24 | writes $18,$24 | devices $08
device_io_32AD:
    ADD B4                    ; 32AD +В
    ADDK.ST 2                 ; 32AE +К↑
    BW2 branch_32B8           ; 32AF УП2

loop_32B1:
    ADDK 4                    ; 32B1 +К

; observed · Cassette status command 4
tape_poll:
    IO                        ; 32B2 Вызов
    ST.L A0                   ; 32B3 ↑МА
    BNW1 loop_32E2            ; 32B4 УП0
    JMP sub_3285              ; 32B6 БП

branch_32B8:
    ADD.L A4                  ; 32B8 +МА
    XORI $00                  ; 32B9 ДС
    BNW1 loop_32B1            ; 32BB УП0
    ST.H A0                   ; 32BD ↑СА
    RET                       ; 32BE ВВ

; Traced | writes $18
call_32E6_32BF:
    CALL tape_control         ; 32BF ПВ
    XCHG                      ; 32C1 Обмен
    ANDI $0D                  ; 32C2 ∧
    XORI $09                  ; 32C4 ДС
    BNW1 branch_32C9          ; 32C6 УП0
    ADDK 1                    ; 32C8 +К

branch_32C9:
    ST.L A0                   ; 32C9 ↑МА
    RET                       ; 32CA ВВ

; Static candidate
sub_32CB:
    ADDI $B9                  ; 32CB +С ?
    ADDI $19                  ; 32CD +С ?

; Traced
sub_32CF:
    ADDI $05                  ; 32CF +С

; Traced
sub_32D1:
    ADDI $0D                  ; 32D1 +С

; Traced | writes $18,$2E
sub_32D3:
    ADDI $1B                  ; 32D3 +С
    ST A0                     ; 32D5 ↑А
    ST BE                     ; 32D6 ↑В

; Traced | reads $18,$2E | writes $18,$2E
sub_32D7:
    ADD A0                    ; 32D7 +А
    SUBK.ST 1                 ; 32D8 −К↑
    BW2 loop_32DC             ; 32D9 УП2
    RET                       ; 32DB ВВ

loop_32DC:
    ADD BE                    ; 32DC +В
    ADDK.ST 2                 ; 32DD +К↑
    BW2 sub_32D7              ; 32DE УП2
    JMP loop_32DC             ; 32E0 БП

loop_32E2:
    CALL sub_33DF             ; 32E2 ПВ ?

loop_32E4:
    CALL sub_33E5             ; 32E4 ПВ ?

; observed · Issue command 15 at $32EA
; Traced | reads $18 | writes $18 | devices $08,$88
tape_control:
    ST.L A0                   ; 32E6 ↑МА
    ST.L A0                   ; 32E7 ↑МА
    ADDI $0F                  ; 32E8 +С
    IO                        ; 32EA Вызов
    ST.L A0                   ; 32EB ↑МА
    BNW1 loop_32E2            ; 32EC УП0
    ADD.L A0                  ; 32EE +МА
    XORI $02                  ; 32EF ДС
    BNW1 loop_32E4            ; 32F1 УП0
    RET                       ; 32F3 ВВ

; Traced | reads $24,$3F | writes $18,$19
sub_32F4:
    BANK                      ; 32F4 УСП
    CALL call_0914_0DCD       ; 32F5 ПВ
    ADD [$3F]                 ; 32F7 +Я
    SUB B4                    ; 32F9 −В
    SUBK 1                    ; 32FA −К
    ST A0                     ; 32FB ↑А
    CALL check_count          ; 32FC ПВ
    ST A1                     ; 32FE ↑А
    RET                       ; 32FF ВВ

.org $3300

; observed · Cassette device selection
; Traced | reads $18,$24
tape_select:
    ADD B4                    ; 3300 +В
    BANK                      ; 3301 УСП
    CALL device_io_11AA       ; 3302 ПВ
    CALL call_32E6_33CF       ; 3304 ПВ
    ADD.L A0                  ; 3306 +МА
    DISPATCH $33              ; 3307 ПК
    .byte lo(call_33C3_330B)  ; 3309 dispatch offsets
    .byte $04                 ; 330A unclassified

; Traced | reads $18
call_33C3_330B:
    CALL call_32E6_33C3       ; 330B ПВ
    ADD.L A0                  ; 330D +МА
    DISPATCH $33              ; 330E ПК
    .byte $12                 ; 3310 unclassified
    .byte lo(case_331B)       ; 3311 dispatch offsets
    .byte $12, $CB, $13, $C3, $90, $30, $33, $E5 ; 3312 unclassified
    .byte $1B                 ; 331A unclassified

; Traced | reads $25
case_331B:
    ADD B5                    ; 331B +В
    DISPATCH $33              ; 331C ПК
    .byte lo(call_322C_338D), lo(call_339F_3332) ; 331E dispatch offsets
    .byte $EB, $22, $24, $6B, $20, $13, $2C, $2D ; 3320 unclassified
    .byte $13, $DB, $13, $90, $3B, $23, $0E, $CF ; 3328 unclassified
    .byte $2F, $2A            ; 3330 unclassified

; Traced | reads $18
call_339F_3332:
    CALL call_32E6_339F       ; 3332 ПВ
    ADD.L A0                  ; 3334 +МА
    DISPATCH $33              ; 3335 ПК
    .byte lo(case_3340)       ; 3337 dispatch offsets
    .byte $39, $31, $13, $BF  ; 3338 unclassified

; Static candidate
call_386D_333C:
    CALL call_29E4_386D       ; 333C ПВ ?
    CALL sub_3F19             ; 333E ПВ ?

; Traced | reads $18,$24 | writes $1C
case_3340:
    ADDI $08                  ; 3340 +С
    ST.L A4                   ; 3342 ↑МА
    ADD B4                    ; 3343 +В
    ADD B4                    ; 3344 +В
    BW2 branch_3349           ; 3345 УП2
    JMP call_322C_338D        ; 3347 БП ?

branch_3349:
    CALL call_33B7_3203       ; 3349 ПВ
    CALL device_io_3390       ; 334B ПВ
    CALL store_b5_308B        ; 334D ПВ
    CALL call_32E6_32BF       ; 334F ПВ
    ADD.L A0                  ; 3351 +МА
    DISPATCH $33              ; 3352 ПК
    .byte $E5                 ; 3354 unclassified
    .byte lo(store_a0_3356)   ; 3355 dispatch offsets

; Traced | writes $18
store_a0_3356:
    ST A0                     ; 3356 ↑А

; Traced | reads $18,$1C,$1D | writes $18,$2F | devices $88
device_io_3357:
    ADDK 4                    ; 3357 +К
    ST BF                     ; 3358 ↑В
    CALL device_io_3390       ; 3359 ПВ
    CALL fetch_buffer_byte    ; 335B ПВ
    ADD A5                    ; 335D +А
    XCHG                      ; 335E Обмен
    ST.L A0                   ; 335F ↑МА
    ADD.L A4                  ; 3360 +МА

; observed · ВЫВОД cassette write path
tape_write_io:
    IO                        ; 3361 Вызов
    ST.L A0                   ; 3362 ↑МА
    BNW1 sub_33DF             ; 3363 УП0
    ADD.L A0                  ; 3365 +МА
    DISPATCH $33              ; 3366 ПК
    .byte $E5, $82            ; 3368 unclassified
    .byte lo(case_3370)       ; 336A dispatch offsets
    .byte $E5, $E5, $E5, $E5, $E5 ; 336B unclassified

; Traced | reads $19
case_3370:
    ADD.L A1                  ; 3370 +МА
    DISPATCH $33              ; 3371 ПК
    .byte lo(case_3375), lo(call_32CF_337A) ; 3373 dispatch offsets

; Traced | writes $1C
case_3375:
    ADDI $09                  ; 3375 +С
    ST.L A4                   ; 3377 ↑МА
    JMP device_io_3357        ; 3378 БП

; Traced | writes $2F
call_32CF_337A:
    CALL sub_32CF             ; 337A ПВ
    ST BF                     ; 337C ↑В
    CALL device_io_3390       ; 337D ПВ
    CALL sub_32D1             ; 337F ПВ
    RET                       ; 3381 ВВ
    .byte $12, $BF, $90, $30, $33, $E5, $89, $6F ; 3382 unclassified
    .byte $D4, $2F, $60       ; 338A unclassified

; Traced
call_322C_338D:
    CALL tape_read_c          ; 338D ПВ
    RET                       ; 338F ВВ

; Traced | reads $18,$2F | writes $18 | devices $08,$88
device_io_3390:
    ADD BF                    ; 3390 +В
    XCHG                      ; 3391 Обмен
    ST.L A0                   ; 3392 ↑МА
    ADDI $0B                  ; 3393 +С
    IO                        ; 3395 Вызов
    ST.L A0                   ; 3396 ↑МА
    BNW1 sub_33DF             ; 3397 УП0
    ADD.L A0                  ; 3399 +МА
    XORI $02                  ; 339A ДС
    BNW1 sub_33E5             ; 339C УП0
    RET                       ; 339E ВВ

; Traced | writes $18
call_32E6_339F:
    CALL tape_control         ; 339F ПВ
    XCHG                      ; 33A1 Обмен
    ANDI $10                  ; 33A2 ∧
    XORI $10                  ; 33A4 ДС
    BNW1 branch_33A9          ; 33A6 УП0
    ADDK 1                    ; 33A8 +К ?

branch_33A9:
    ST.L A0                   ; 33A9 ↑МА
    RET                       ; 33AA ВВ

; Static candidate
call_32E6_33AB:
    CALL tape_control         ; 33AB ПВ ?
    XCHG                      ; 33AD Обмен ?
    ANDI $0B                  ; 33AE ∧ ?
    XORI $09                  ; 33B0 ДС ?
    BNW1 branch_33B5          ; 33B2 УП0 ?
    ADDK 1                    ; 33B4 +К ?

branch_33B5:
    ST.L A0                   ; 33B5 ↑МА ?
    RET                       ; 33B6 ВВ ?

; Traced | writes $18
call_32E6_33B7:
    CALL tape_control         ; 33B7 ПВ
    XCHG                      ; 33B9 Обмен
    ANDI $42                  ; 33BA ∧
    PAGE                      ; 33BC УСМ
    PAGE                      ; 33BD УСМ
    BW1 branch_33C1           ; 33BE УП1
    ADDK 1                    ; 33C0 +К ?

branch_33C1:
    ST.L A0                   ; 33C1 ↑МА
    RET                       ; 33C2 ВВ

; Traced | writes $18
call_32E6_33C3:
    CALL tape_control         ; 33C3 ПВ
    XCHG                      ; 33C5 Обмен
    ANDI $01                  ; 33C6 ∧
    XORI $01                  ; 33C8 ДС
    BNW1 branch_33CD          ; 33CA УП0
    ADDK 1                    ; 33CC +К

branch_33CD:
    ST.L A0                   ; 33CD ↑МА
    RET                       ; 33CE ВВ

; Traced | writes $18
call_32E6_33CF:
    CALL tape_control         ; 33CF ПВ
    XCHG                      ; 33D1 Обмен
    ANDI $08                  ; 33D2 ∧
    XORI $08                  ; 33D4 ДС
    BNW1 branch_33D9          ; 33D6 УП0
    ADDK 1                    ; 33D8 +К ?

branch_33D9:
    ST.L A0                   ; 33D9 ↑МА
    RET                       ; 33DA ВВ
    .byte $23, $0F, $CF, $3B  ; 33DB unclassified

; Static candidate
sub_33DF:
    ST.L A0                   ; 33DF ↑МА ?
    ADDK 1                    ; 33E0 +К ?
    IO                        ; 33E1 Вызов ?
    BANK                      ; 33E2 УСП ?
    CALL sub_13C6             ; 33E3 ПВ ?

; Static candidate
sub_33E5:
    ST.L A0                   ; 33E5 ↑МА ?
    ADDK 1                    ; 33E6 +К ?
    IO                        ; 33E7 Вызов ?
    BANK                      ; 33E8 УСП ?
    CALL sub_13C5             ; 33E9 ПВ ?
    CALL sub_3215             ; 33EB ПВ ?
    RET                       ; 33ED ВВ ?
    .byte $10, $50, $3B       ; 33EE unclassified

; Static candidate
call_31F9_33F1:
    CALL sub_31F9             ; 33F1 ПВ ?

; Traced | reads $1A,$1F
sub_33F3:
    ADD A7                    ; 33F3 +А
    SUB A2                    ; 33F4 −А
    SUBK 1                    ; 33F5 −К
    BW2 branch_33FC           ; 33F6 УП2
    ADD B3                    ; 33F8 +В ?
    SUB BD                    ; 33F9 −В ?
    BW2 branch_33FD           ; 33FA УП2 ?

branch_33FC:
    RET                       ; 33FC ВВ

branch_33FD:
    BANK                      ; 33FD УСП ?
    CALL report_37            ; 33FE ПВ ?
