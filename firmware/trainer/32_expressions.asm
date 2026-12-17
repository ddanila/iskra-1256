; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $3200

; Traced | reads $2F | writes 5 addresses
store_b9_3200:
    ST B9                     ; 3200 ↑В
    ST BA                     ; 3201 ↑В

loop_3202:
    ADD BF                    ; 3202 +В
    ST [$72]                  ; 3203 ↑Я
    CALL sub_2227             ; 3205 ПВ
    ST [$73]                  ; 3207 ↑Я
    ADDI $64                  ; 3209 +С
    CALL copy_pointer         ; 320B ПВ

loop_320D:
    CALL call_2236_2BFA       ; 320D ПВ
    ADDI $1F                  ; 320F +С
    SUB BF                    ; 3211 −В
    BW2 branch_323B           ; 3212 УП2
    CALL sub_2227             ; 3214 ПВ
    ST [$44]                  ; 3216 ↑Я
    CALL sub_2020             ; 3218 ПВ
    ADDI $74                  ; 321A +С
    CALL call_2800_2964       ; 321C ПВ
    CALL sub_22B3             ; 321E ПВ
    BNW1 branch_3223          ; 3220 УП0
    RET                       ; 3222 ВВ

branch_3223:
    ADDI $74                  ; 3223 +С ?
    CALL copy_pointer         ; 3225 ПВ ?
    ADD BA                    ; 3227 +В ?
    SUBK 1                    ; 3228 −К ?
    BW2 loop_320D             ; 3229 УП2 ?
    ADD BF                    ; 322B +В ?
    ANDI $0F                  ; 322C ∧ ?
    ST [$51]                  ; 322E ↑Я ?
    ADD [$44]                 ; 3230 +Я ?
    ANDI $0F                  ; 3232 ∧ ?
    ST [$4E]                  ; 3234 ↑Я ?
    ADDI $01                  ; 3236 +С ?
    ST BA                     ; 3238 ↑В ?
    JMP loop_320D             ; 3239 БП ?

branch_323B:
    ADDK 1                    ; 323B +К
    ST B9                     ; 323C ↑В
    JMP loop_3202             ; 323D БП

; Traced | reads $27,$29,$2F | writes $27,$3B,$47
store_3b_323F:
    ST [$3B]                  ; 323F ↑Я
    CALL call_20AD_22D2       ; 3241 ПВ
    CALL store_b9_3200        ; 3243 ПВ
    ADD BF                    ; 3245 +В
    ANDI $0F                  ; 3246 ∧
    ST B7                     ; 3248 ↑В
    ADD B7                    ; 3249 +В
    ST [$47]                  ; 324A ↑Я
    ADDI $62                  ; 324C +С
    CALL call_207B_2082       ; 324E ПВ
    BW1 branch_3255           ; 3250 УП1
    SUB B9                    ; 3252 −В
    BW2 branch_3257           ; 3253 УП2

branch_3255:
    CALL sub_33F8             ; 3255 ПВ

branch_3257:
    RET                       ; 3257 ВВ

; Traced
call_21BE_3258:
    CALL call_2195_21BE       ; 3258 ПВ
    CALL sub_2054             ; 325A ПВ
    CALL call_21C3_34BB       ; 325C ПВ
    ADDI $35                  ; 325E +С
    CALL add_low_digit        ; 3260 ПВ

; Traced
sub_3262:
    ADDI $74                  ; 3262 +С
    CALL store_a2_3E85        ; 3264 ПВ
    RET                       ; 3266 ВВ
    .byte $38, $38            ; 3267 unclassified

; Traced | reads $22,$30,$42,$58 | writes $30,$42
call_3258_3269:
    CALL call_21BE_3258       ; 3269 ПВ
    ADD B2                    ; 326B +В
    ANDI sign_bit             ; 326C ∧
    ST [$30]                  ; 326E ↑Я
    ADD [$42]                 ; 3270 +Я
    SUBK 1                    ; 3272 −К
    BW2 branch_328A           ; 3273 УП2
    CALL arithmetic_common    ; 3275 ПВ
    CALL call_22B8_3F7C       ; 3277 ПВ
    ADD [$58]                 ; 3279 +Я
    SUBK 2                    ; 327B −К
    BNW1 branch_328A          ; 327C УП0
    ADDI $3C                  ; 327E +С ?
    CALL store_be_3371        ; 3280 ПВ ?
    ST [$3B]                  ; 3282 ↑Я ?
    CALL sub_335B             ; 3284 ПВ ?
    ADDI $3E                  ; 3286 +С ?
    CALL store_be_3371        ; 3288 ПВ ?

branch_328A:
    ADD [$30]                 ; 328A +Я
    ST [$42]                  ; 328C ↑Я
    RET                       ; 328E ВВ

; Traced | reads $22,$42 | writes $42
call_32F6_328F:
    CALL sub_32F6             ; 328F ПВ
    CALL sub_2E6C             ; 3291 ПВ
    BW1 branch_329C           ; 3293 УП1
    ADD B2                    ; 3295 +В
    ADD [$42]                 ; 3296 +Я
    ADDI $80                  ; 3298 +С
    BW2 branch_329D           ; 329A УП2

branch_329C:
    ADDK 1                    ; 329C +К

branch_329D:
    ST [$42]                  ; 329D ↑Я
    RET                       ; 329F ВВ

; Traced
call_2025_32A0:
    CALL sub_2025             ; 32A0 ПВ
    CALL sub_226B             ; 32A2 ПВ
    CALL sub_21D2             ; 32A4 ПВ

; Traced
sub_32A6:
    ADDI $72                  ; 32A6 +С
    CALL store_a1_2175        ; 32A8 ПВ
    RET                       ; 32AA ВВ

; Traced | reads $2A,$38
sub_32AB:
    ADD [$38]                 ; 32AB +Я
    XORI $00                  ; 32AD ДС
    BW1 branch_32BA           ; 32AF УП1
    SUB BA                    ; 32B1 −В
    BW2 branch_32BA           ; 32B2 УП2
    ADDI $64                  ; 32B4 +С ?
    CALL call_20A2_2A64       ; 32B6 ПВ ?
    CALL sub_2020             ; 32B8 ПВ ?

branch_32BA:
    CALL call_2044_2A30       ; 32BA ПВ
    RET                       ; 32BC ВВ

; Traced | reads $07
call_22B8_32BD:
    CALL sub_22B8             ; 32BD ПВ
    BW1 branch_32D1           ; 32BF УП1
    ADDI $74                  ; 32C1 +С ?
    CALL read_pointed_byte    ; 32C3 ПВ ?
    ST [$42]                  ; 32C5 ↑Я ?
    ADD [$42]                 ; 32C7 +Я ?
    XORI $FF                  ; 32C9 ДС ?
    BNW1 branch_32DE          ; 32CB УП0 ?
    ST [$42]                  ; 32CD ↑Я ?
    JMP branch_32DB           ; 32CF БП ?

branch_32D1:
    ADDI $74                  ; 32D1 +С
    CALL store_a2_3E8A        ; 32D3 ПВ
    ADD [$07]                 ; 32D5 +Я
    XORI $FF                  ; 32D7 ДС
    BNW1 branch_32DE          ; 32D9 УП0

branch_32DB:
    SUBK 3                    ; 32DB −К ?
    CALL sub_34C6             ; 32DC ПВ ?

branch_32DE:
    CALL sub_2CEF             ; 32DE ПВ
    RET                       ; 32E0 ВВ

; Traced
sub_32E1:
    ADDI $78                  ; 32E1 +С
    CALL copy_pointer         ; 32E3 ПВ

; Traced
call_3262_32E5:
    CALL sub_3262             ; 32E5 ПВ

; Traced | reads $5B
sub_32E7:
    ADD [$5B]                 ; 32E7 +Я
    XORI $06                  ; 32E9 ДС
    BW1 branch_32EE           ; 32EB УП1
    ADDK 3                    ; 32ED +К ?

branch_32EE:
    ADDK 4                    ; 32EE +К
    ADDI $70                  ; 32EF +С
    CALL add_low_digit        ; 32F1 ПВ
    RET                       ; 32F3 ВВ

; observed · FORTRAN and ALGOL multiplication probes
; Traced
multiply_path:
    ADDI $10                  ; 32F4 +С

; Traced
sub_32F6:
    ADDI $10                  ; 32F6 +С

; observed · Shared by plus, minus and multiplication in both languages
; Traced
arithmetic_common:
    ADDI $10                  ; 32F8 +С
    BANK                      ; 32FA УСП
    CALL store_a0_0847        ; 32FB ПВ
    CALL sub_33DA             ; 32FD ПВ
    RET                       ; 32FF ВВ

.org $3300

; Traced | reads $1C | writes $07,$1C
sub_3300:
    SUBK 1                    ; 3300 −К
    ST A4                     ; 3301 ↑А
    ADD A4                    ; 3302 +А
    ST [$07]                  ; 3303 ↑Я

; Traced
call_22B8_3305:
    CALL sub_22B8             ; 3305 ПВ
    BNW1 branch_330C          ; 3307 УП0
    CALL sub_3EBE             ; 3309 ПВ
    RET                       ; 330B ВВ

branch_330C:
    ADD A4                    ; 330C +А ?
    CALL store_b0_2251        ; 330D ПВ ?
    RET                       ; 330F ВВ ?

; Traced
call_36FB_3310:
    CALL call_2231_36FB       ; 3310 ПВ
    BANK                      ; 3312 УСП
    CALL sub_09B6             ; 3313 ПВ
    BW1 call_36FB_3310        ; 3315 УП1
    RET                       ; 3317 ВВ

; Traced
sub_3318:
    ADDI $34                  ; 3318 +С
    CALL call_206E_2817       ; 331A ПВ
    CALL sub_3300             ; 331C ПВ
    RET                       ; 331E ВВ

; Traced | reads $58
sub_331F:
    ADD [$58]                 ; 331F +Я
    SUBK 2                    ; 3321 −К
    BNW1 branch_332A          ; 3322 УП0
    ADD BF                    ; 3324 +В ?
    CALL sub_2187             ; 3325 ПВ ?

; Static candidate
sub_3327:
    ADDK 1                    ; 3327 +К ?
    ST [$33]                  ; 3328 ↑Я ?

branch_332A:
    RET                       ; 332A ВВ

; Traced | reads $58
sub_332B:
    ADD [$58]                 ; 332B +Я
    SUBK 2                    ; 332D −К
    BNW1 branch_333C          ; 332E УП0
    CALL sub_3338             ; 3330 ПВ ?
    ADDI $26                  ; 3332 +С ?
    CALL sub_2187             ; 3334 ПВ ?
    CALL sub_3327             ; 3336 ПВ ?

; Static candidate
sub_3338:
    ADDI $20                  ; 3338 +С ?
    CALL sub_2187             ; 333A ПВ ?

branch_333C:
    RET                       ; 333C ВВ

; Traced | reads $1D,$44,$4E | writes $4E
sub_333D:
    ADD [$44]                 ; 333D +Я
    ANDI $0F                  ; 333F ∧
    ST [$4E]                  ; 3341 ↑Я

loop_3343:
    ADD [$4E]                 ; 3343 +Я
    SUBK.ST 1                 ; 3345 −К↑
    ADD [$4E]                 ; 3346 +Я
    SUBK 1                    ; 3348 −К
    BNW1 branch_335A          ; 3349 УП0
    CALL call_2195_3EE5       ; 334B ПВ
    CALL multiply_path        ; 334D ПВ
    CALL call_2195_3EE5       ; 334F ПВ
    ADD A5                    ; 3351 +А
    XORI $1D                  ; 3352 ДС
    BNW1 loop_3343            ; 3354 УП0
    CALL arithmetic_common    ; 3356 ПВ
    JMP loop_3343             ; 3358 БП

branch_335A:
    RET                       ; 335A ВВ

; Traced | reads $58
sub_335B:
    ADD [$58]                 ; 335B +Я
    SUBK 2                    ; 335D −К
    BNW1 branch_3370          ; 335E УП0
    ADD [$3B]                 ; 3360 +Я ?
    SUBK 1                    ; 3362 −К ?
    BW2 branch_3370           ; 3363 УП2 ?
    CALL sub_3338             ; 3365 ПВ ?
    ADDI $25                  ; 3367 +С ?
    CALL sub_2187             ; 3369 ПВ ?
    BANK                      ; 336B УСП ?
    CALL sub_1322             ; 336C ПВ ?
    CALL sub_3338             ; 336E ПВ ?

branch_3370:
    RET                       ; 3370 ВВ

; Static candidate
store_be_3371:
    ST BE                     ; 3371 ↑В ?
    ADD [$58]                 ; 3372 +Я ?
    XORI $00                  ; 3374 ДС ?
    BW1 branch_3384           ; 3376 УП1 ?
    CALL sub_3338             ; 3378 ПВ ?
    ADD BE                    ; 337A +В ?
    CALL sub_2187             ; 337B ПВ ?
    ADD BE                    ; 337D +В ?
    CALL sub_2187             ; 337E ПВ ?
    ADDI $20                  ; 3380 +С ?
    CALL sub_2187             ; 3382 ПВ ?

branch_3384:
    RET                       ; 3384 ВВ ?

; Traced | reads 5 addresses | writes $20,$2E
sub_3385:
    ADD A5                    ; 3385 +А
    ST BE                     ; 3386 ↑В
    ADD [$58]                 ; 3387 +Я
    SUBK 2                    ; 3389 −К
    BW1 branch_33BD           ; 338A УП1
    ADDI $20                  ; 338C +С
    CALL sub_2187             ; 338E ПВ
    CALL sub_2100             ; 3390 ПВ
    ADD [$44]                 ; 3392 +Я
    ANDI $0F                  ; 3394 ∧
    BW1 branch_33BD           ; 3396 УП1
    ADDI $7E                  ; 3398 +С
    CALL store_a0_21A4        ; 339A ПВ
    BNW1 branch_33BD          ; 339C УП0
    ST B0                     ; 339E ↑В
    BANK                      ; 339F УСП
    CALL store_b0_097F        ; 33A0 ПВ
    ADD [$38]                 ; 33A2 +Я
    SUBK 1                    ; 33A4 −К
    BW2 branch_33B2           ; 33A5 УП2
    ADDI $5B                  ; 33A7 +С ?
    CALL sub_2187             ; 33A9 ПВ ?
    BANK                      ; 33AB УСП ?
    CALL store_a5_1335        ; 33AC ПВ ?
    ADDI $5D                  ; 33AE +С ?
    JMP branch_33BB           ; 33B0 БП ?

branch_33B2:
    ADDI $28                  ; 33B2 +С
    CALL sub_2187             ; 33B4 ПВ
    BANK                      ; 33B6 УСП
    CALL store_a5_1335        ; 33B7 ПВ
    ADDI $29                  ; 33B9 +С

branch_33BB:
    CALL sub_2187             ; 33BB ПВ

branch_33BD:
    ADD BE                    ; 33BD +В
    XORI $25                  ; 33BE ДС
    BNW1 branch_33C4          ; 33C0 УП0
    ADDI $A0                  ; 33C2 +С

branch_33C4:
    ADDI $3D                  ; 33C4 +С
    CALL sub_2187             ; 33C6 ПВ
    RET                       ; 33C8 ВВ

; Traced
sub_33C9:
    ADDI $7E                  ; 33C9 +С
    CALL store_a0_21A4        ; 33CB ПВ
    BNW1 branch_33D7          ; 33CD УП0
    ADDI $7F                  ; 33CF +С ?
    CALL increment_pointer    ; 33D1 ПВ ?

; Static candidate
sub_33D3:
    SUBK 4                    ; 33D3 −К ?
    CALL sub_34C6             ; 33D4 ПВ ?
    RET                       ; 33D6 ВВ ?

branch_33D7:
    CALL call_22B8_3F7C       ; 33D7 ПВ
    RET                       ; 33D9 ВВ

; Traced | reads 5 addresses | writes $20,$3D
sub_33DA:
    ADD [$3D]                 ; 33DA +Я
    SUBK 1                    ; 33DC −К
    BW2 branch_33F3           ; 33DD УП2
    ADD [$44]                 ; 33DF +Я
    ANDI $10                  ; 33E1 ∧
    ST [$3D]                  ; 33E3 ↑Я
    ADD [$3D]                 ; 33E5 +Я
    SUBK 1                    ; 33E7 −К
    BW2 branch_33F3           ; 33E8 УП2
    ADD [$5B]                 ; 33EA +Я
    ST B0                     ; 33EC ↑В
    ADD B2                    ; 33ED +В
    ANDI $3F                  ; 33EE ∧
    SUB B0                    ; 33F0 −В
    BW2 branch_33F4           ; 33F1 УП2

branch_33F3:
    RET                       ; 33F3 ВВ

branch_33F4:
    SUBK 1                    ; 33F4 −К ?
    CALL sub_34C6             ; 33F5 ПВ ?
    RET                       ; 33F7 ВВ ?

; Traced | reads $58
sub_33F8:
    ADD [$58]                 ; 33F8 +Я
    SUBK 2                    ; 33FA −К
    BNW1 branch_33FF          ; 33FB УП0
    CALL sub_2100             ; 33FD ПВ ?

branch_33FF:
    RET                       ; 33FF ВВ

.org $3400

; Traced | reads $2F,$3B,$48,$5C | writes $20,$48
sub_3400:
    ADD [$5C]                 ; 3400 +Я
    SUBK 2                    ; 3402 −К
    BNW1 branch_34A1          ; 3403 УП0
    ADD [$48]                 ; 3405 +Я
    SUBK.ST 1                 ; 3407 −К↑
    ADD [$48]                 ; 3408 +Я
    SUBK 1                    ; 340A −К
    BW2 branch_34A1           ; 340B УП2
    ADDI $21                  ; 340D +С
    CALL copy_pointer         ; 340F ПВ
    ADDI $B2                  ; 3411 +С
    CALL copy_pointer         ; 3413 ПВ

loop_3415:
    CALL call_2231_36FB       ; 3415 ПВ
    ADDI $7F                  ; 3417 +С
    SUB BF                    ; 3419 −В
    BW2 branch_34A2           ; 341A УП2
    ADD BF                    ; 341C +В
    XORI $ED                  ; 341D ДС
    BNW1 branch_3427          ; 341F УП0
    BANK                      ; 3421 УСП
    CALL sub_161D             ; 3422 ПВ
    ST B0                     ; 3424 ↑В
    JMP loop_3415             ; 3425 БП

branch_3427:
    ADD BF                    ; 3427 +В
    ADDI $40                  ; 3428 +С
    DISPATCH $34              ; 342A ПК
    .byte $36, $44, $15       ; 342C unclassified
    .byte lo(case_3455), lo(case_345F), lo(case_3465), lo(store_3f_3466) ; 342F dispatch offsets
    .byte $70, $80, $91, $23, $49, $14, $D0, $23 ; 3433 unclassified
    .byte $2A, $00, $A2, $23, $A2, $00, $49, $2F ; 343B unclassified
    .byte $15, $24, $49, $58, $24, $49, $20, $00 ; 3443 unclassified
    .byte $2D, $15, $23, $A2, $00, $A2, $00, $2A ; 344B unclassified
    .byte $2F, $15            ; 3453 unclassified

; Traced | reads $2F,$3B | writes $20
case_3455:
    ADDI $0D                  ; 3455 +С
    CALL sub_2138             ; 3457 ПВ
    ADDI $0A                  ; 3459 +С
    CALL sub_2138             ; 345B ПВ
    JMP loop_3415             ; 345D БП

; Traced
case_345F:
    ADDI $4C                  ; 345F +С
    CALL store_a6_34D0        ; 3461 ПВ
    JMP loop_3499             ; 3463 БП

; Traced
case_3465:
    ADDK 1                    ; 3465 +К

; Traced | reads $2F,$3B | writes $20,$3D,$3F
store_3f_3466:
    ST [$3F]                  ; 3466 ↑Я
    ADDI $10                  ; 3468 +С
    ST [$3D]                  ; 346A ↑Я
    CALL call_34CE_34D8       ; 346C ПВ
    JMP loop_3415             ; 346E БП
    .byte $14, $CE, $23, $20, $01, $38, $24, $48 ; 3470 unclassified
    .byte $58, $24, $48, $68, $2E, $72, $2F, $15 ; 3478 unclassified
    .byte $14, $CE, $16, $FB, $8F, $01, $38, $24 ; 3480 unclassified
    .byte $48, $58, $24, $48, $68, $2E, $82, $2F ; 3488 unclassified
    .byte $15, $25, $3D, $25, $3F, $25, $4C, $14 ; 3490 unclassified
    .byte $D8                 ; 3498 unclassified

loop_3499:
    ADDI $2B                  ; 3499 +С
    CALL copy_pointer         ; 349B ПВ
    ADDI $12                  ; 349D +С
    CALL copy_pointer         ; 349F ПВ

branch_34A1:
    RET                       ; 34A1 ВВ

branch_34A2:
    ADD BF                    ; 34A2 +В
    XORI $27                  ; 34A3 ДС
    BNW1 branch_34AB          ; 34A5 УП0
    CALL call_36FB_34DF       ; 34A7 ПВ
    JMP loop_3415             ; 34A9 БП

branch_34AB:
    ADD BF                    ; 34AB +В
    XORI $29                  ; 34AC ДС
    BNW1 loop_3415            ; 34AE УП0
    ADD [$3B]                 ; 34B0 +Я
    SUBK 1                    ; 34B2 −К
    BW2 loop_3499             ; 34B3 УП2
    ADDI $A2                  ; 34B5 +С ?
    CALL copy_pointer         ; 34B7 ПВ ?
    JMP case_3455             ; 34B9 БП ?

; Traced
call_21C3_34BB:
    CALL call_2195_21C3       ; 34BB ПВ
    CALL sub_21C8             ; 34BD ПВ
    RET                       ; 34BF ВВ

; Traced
call_32F6_34C0:
    CALL sub_32F6             ; 34C0 ПВ
    CALL sub_22CC             ; 34C2 ПВ
    BNW1 branch_34CD          ; 34C4 УП0

; Static candidate
sub_34C6:
    ADDI $45                  ; 34C6 +С ?
    CALL sub_214D             ; 34C8 ПВ ?
    BANK                      ; 34CA УСП ?
    CALL sub_08C7             ; 34CB ПВ ?

branch_34CD:
    RET                       ; 34CD ВВ

; Traced
sub_34CE:
    ADDI $48                  ; 34CE +С

; Traced | reads $1E | writes 5 addresses
store_a6_34D0:
    ST A6                     ; 34D0 ↑А
    PAGE                      ; 34D1 УСМ
    CALL sub_222C             ; 34D2 ПВ
    ST [A6]                   ; 34D4 ↑(А)
    CALL increment_pair_6a    ; 34D5 ПВ
    RET                       ; 34D7 ВВ

; Traced
call_34CE_34D8:
    CALL sub_34CE             ; 34D8 ПВ
    ADDI $4B                  ; 34DA +С
    CALL store_a6_34D0        ; 34DC ПВ
    RET                       ; 34DE ВВ

; Traced | reads $2F
call_36FB_34DF:
    CALL call_2231_36FB       ; 34DF ПВ
    ADD BF                    ; 34E1 +В
    XORI $27                  ; 34E2 ДС
    BW1 branch_34EB           ; 34E4 УП1
    ADD BF                    ; 34E6 +В
    CALL sub_2138             ; 34E7 ПВ
    JMP call_36FB_34DF        ; 34E9 БП

branch_34EB:
    RET                       ; 34EB ВВ

; Traced | writes $42
sub_34EC:
    ADDI $6B                  ; 34EC +С
    CALL store_a1_2215        ; 34EE ПВ
    CALL sub_2069             ; 34F0 ПВ
    ADDI $32                  ; 34F2 +С
    CALL add_low_digit        ; 34F4 ПВ
    ST [$42]                  ; 34F6 ↑Я
    RET                       ; 34F8 ВВ

; Traced
sub_34F9:
    ADDI $6B                  ; 34F9 +С
    CALL store_a2_215B        ; 34FB ПВ
    CALL call_2000_202A       ; 34FD ПВ
    RET                       ; 34FF ВВ

.org $3500

; Traced | reads $47
call_323F_3500:
    CALL store_3b_323F        ; 3500 ПВ
    ADD [$47]                 ; 3502 +Я
    DISPATCH $35              ; 3504 ПК
    .byte $29                 ; 3506 unclassified
    .byte lo(case_350F), lo(call_21CD_3560), lo(call_32AB_3524) ; 3507 dispatch offsets
    .byte $2C, $3A, $5A       ; 350A unclassified
    .byte lo(case_3564)       ; 350D dispatch offsets
    .byte $3A                 ; 350E unclassified

; Traced | reads $2A
case_350F:
    SUB BA                    ; 350F −В
    BW2 case_351A             ; 3510 УП2
    ADD [$4E]                 ; 3512 +Я ?
    XORI $01                  ; 3514 ДС ?
    BNW1 branch_3552          ; 3516 УП0 ?
    CALL sub_36ED             ; 3518 ПВ ?

; Traced | reads $3A
case_351A:
    ADD [$3A]                 ; 351A +Я
    CALL store_b0_20BC        ; 351C ПВ
    ADDI $42                  ; 351E +С
    CALL subtract_low_digit   ; 3520 ПВ
    JMP call_21CD_3560        ; 3522 БП

; Traced
call_32AB_3524:
    CALL sub_32AB             ; 3524 ПВ
    ADDK 2                    ; 3526 +К

loop_3527:
    CALL store_b0_20BC        ; 3527 ПВ

; Traced
dispatch_3529:
    DISPATCH $29              ; 3529 ПК
    .byte lo(case_292B)       ; 352B dispatch offsets
    .byte $13, $10, $00, $69, $8F, $20, $DD, $2D ; 352C unclassified
    .byte $29, $8F, $20, $3D, $2D, $29, $16, $ED ; 3534 unclassified
    .byte $01, $D7, $01, $E1, $23, $45, $00, $38 ; 353C unclassified
    .byte $1F, $AA, $2D, $52, $24, $3A, $00, $BC ; 3544 unclassified

; Traced
case_354C:
    ADDI $6D                  ; 354C +С
    CALL store_a2_215B        ; 354E ПВ
    JMP call_21CD_3560        ; 3550 БП

branch_3552:
    ADDK 1                    ; 3552 +К ?

loop_3553:
    ADDI $32                  ; 3553 +С ?
    CALL store_b0_2148        ; 3555 ПВ ?
    DISPATCH $28              ; 3557 ПК ?
    .byte $D9, $23, $6F, $01, $5B ; 3559 unclassified

; Traced
call_21E1_355E:
    CALL sub_21E1             ; 355E ПВ

; Traced
call_21CD_3560:
    CALL sub_21CD             ; 3560 ПВ
    JMP dispatch_3529         ; 3562 БП

; Traced | reads $2A
case_3564:
    SUB BA                    ; 3564 −В
    BW2 dispatch_3529         ; 3565 УП2
    ADDI $46                  ; 3567 +С ?
    CALL copy_pointer         ; 3569 ПВ ?
    ADDI $62                  ; 356B +С ?
    CALL subtract_low_digit   ; 356D ПВ ?
    JMP dispatch_3529         ; 356F БП ?

; Traced | reads $1C
case_3571:
    ADD A4                    ; 3571 +А
    DISPATCH $35              ; 3572 ПК
    .byte lo(dispatch_3529), lo(dispatch_3529) ; 3574 dispatch offsets
    .byte $29, $95            ; 3576 unclassified
    .byte lo(case_35A2)       ; 3578 dispatch offsets
    .byte $29, $29, $84       ; 3579 unclassified
    .byte lo(case_359E), lo(store_43_3599), lo(case_3595), lo(case_3595), lo(dispatch_3529), lo(case_3595) ; 357C dispatch offsets
    .byte $29                 ; 3582 unclassified
    .byte lo(case_358E)       ; 3583 dispatch offsets
    .byte $13, $1F, $14, $DF, $00, $25, $13, $1F ; 3584 unclassified
    .byte $2F, $29            ; 358C unclassified

; Traced | writes $47
case_358E:
    ADDI $0F                  ; 358E +С

loop_3590:
    ST [$47]                  ; 3590 ↑Я
    DISPATCH $39              ; 3592 ПК
    .byte lo(store_4d_3949)   ; 3594 dispatch offsets

; Traced | reads $2F | writes $47
case_3595:
    ADD BF                    ; 3595 +В
    JMP loop_3590             ; 3596 БП

; Traced
case_3598:
    ADDK 1                    ; 3598 +К

; Traced | writes $43
store_43_3599:
    ST [$43]                  ; 3599 ↑Я
    DISPATCH $39              ; 359B ПК
    .byte lo(case_3943)       ; 359D dispatch offsets

; Traced
case_359E:
    ADDI $28                  ; 359E +С
    JMP loop_3527             ; 35A0 БП

; Traced | writes $33,$60
case_35A2:
    ADDK 1                    ; 35A2 +К
    ST [$33]                  ; 35A3 ↑Я
    CALL sub_2069             ; 35A5 ПВ
    ADDI $0F                  ; 35A7 +С
    BANK                      ; 35A9 УСП
    CALL call_0D76_0D89       ; 35AA ПВ
    ST [$60]                  ; 35AC ↑Я
    JMP dispatch_3529         ; 35AE БП

; Traced | reads $1C
case_35B0:
    ADDI $0A                  ; 35B0 +С
    SUB A4                    ; 35B2 −А
    BW1 dispatch_3529         ; 35B3 УП1
    ADD A4                    ; 35B5 +А
    ADDI $F5                  ; 35B6 +С
    DISPATCH $35              ; 35B8 ПК
    .byte lo(case_3598), lo(case_3595), lo(dispatch_35BF), lo(case_3595) ; 35BA dispatch offsets
    .byte $29                 ; 35BE unclassified

; Traced
dispatch_35BF:
    DISPATCH $38              ; 35BF ПК
    .byte lo(case_384C)       ; 35C1 dispatch offsets

; Traced | reads $1C
case_35C2:
    ADDI $0A                  ; 35C2 +С
    SUB A4                    ; 35C4 −А
    BW1 dispatch_3529         ; 35C5 УП1
    ADD A4                    ; 35C7 +А ?
    XORI $0B                  ; 35C8 ДС ?
    BNW1 store_43_3599        ; 35CA УП0 ?
    CALL sub_3FAA             ; 35CC ПВ ?
    BW1 loop_3553             ; 35CE УП1 ?

; Traced | reads $44
case_35D0:
    ADDI $73                  ; 35D0 +С
    CALL store_a2_215B        ; 35D2 ПВ
    ADDI $75                  ; 35D4 +С
    CALL store_a2_215B        ; 35D6 ПВ
    ADD [$44]                 ; 35D8 +Я
    CALL store_b0_20BC        ; 35DA ПВ
    ADDI $1D                  ; 35DC +С
    CALL store_b0_20BC        ; 35DE ПВ
    ADDI $74                  ; 35E0 +С
    CALL call_2800_2964       ; 35E2 ПВ

; Traced
case_35E4:
    ADDI $74                  ; 35E4 +С
    CALL store_a1_2244        ; 35E6 ПВ
    ADDI $09                  ; 35E8 +С
    CALL store_b0_20BC        ; 35EA ПВ

; Traced
case_35EC:
    ADDI $0B                  ; 35EC +С
    CALL store_b0_20BC        ; 35EE ПВ

; Traced | writes $3B
case_35F0:
    ADDI $80                  ; 35F0 +С
    ST [$3B]                  ; 35F2 ↑Я
    JMP dispatch_3529         ; 35F4 БП
    .byte $38, $38            ; 35F6 unclassified

; Traced | writes $2F
call_332B_35F8:
    CALL sub_332B             ; 35F8 ПВ
    ADDI $21                  ; 35FA +С
    ST BF                     ; 35FC ↑В
    CALL sub_331F             ; 35FD ПВ
    RET                       ; 35FF ВВ

.org $3600

; Traced | reads $1C | writes $47
case_3600:
    ADDI $09                  ; 3600 +С
    SUB A4                    ; 3602 −А
    BNW1 branch_360C          ; 3603 УП0
    ADD A4                    ; 3605 +А
    ST [$47]                  ; 3606 ↑Я
    ADDI $44                  ; 3608 +С
    CALL store_a6_34D0        ; 360A ПВ

branch_360C:
    ADD A4                    ; 360C +А
    DISPATCH $36              ; 360D ПК
    .byte $1F                 ; 360F unclassified
    .byte lo(call_36E0_363C), lo(case_3643), lo(call_34F9_3654) ; 3610 dispatch offsets
    .byte $59, $4F, $6F       ; 3613 unclassified
    .byte lo(call_36E0_367B)  ; 3616 dispatch offsets
    .byte $4F, $4F            ; 3617 unclassified
    .byte lo(call_2DDC_3687), lo(case_3692), lo(case_369C), lo(call_3FFC_36BD) ; 3619 dispatch offsets
    .byte $C1, $DA, $23, $71, $01, $5B, $24, $38 ; 361D unclassified
    .byte $00, $BC, $01, $CD, $24, $44, $25, $38 ; 3625 unclassified
    .byte $24, $38, $20, $00, $2D, $51, $C0, $B5 ; 362D unclassified
    .byte $20, $08, $2D, $51, $30, $35, $9E ; 3635 unclassified

; Traced
call_36E0_363C:
    CALL sub_36E0             ; 363C ПВ
    CALL sub_20AD             ; 363E ПВ
    DISPATCH $35              ; 3640 ПК
    .byte lo(case_351A)       ; 3642 dispatch offsets

; Traced | reads $38
case_3643:
    ADD [$38]                 ; 3643 +Я
    XORI $00                  ; 3645 ДС
    BW1 branch_36E8           ; 3647 УП1
    ADDI $72                  ; 3649 +С
    CALL call_2800_2964       ; 364B ПВ
    CALL sub_36E0             ; 364D ПВ

loop_364F:
    CALL call_2000_202A       ; 364F ПВ

loop_3651:
    DISPATCH $29              ; 3651 ПК
    .byte lo(case_292B)       ; 3653 dispatch offsets

; Traced
call_34F9_3654:
    CALL sub_34F9             ; 3654 ПВ

loop_3656:
    DISPATCH $35              ; 3656 ПК
    .byte lo(call_21CD_3560)  ; 3658 dispatch offsets
    .byte $02, $BD, $2C, $63  ; 3659 unclassified

loop_365D:
    CALL sub_20AD             ; 365D ПВ
    CALL sub_3318             ; 365F ПВ
    JMP loop_364F             ; 3661 БП
    .byte $02, $B8, $2D, $4F, $23, $42, $09, $64 ; 3663 unclassified
    .byte $00, $44, $2F, $5F, $24, $38, $20, $00 ; 366B unclassified
    .byte $2F, $4F, $14, $F9, $01, $E1, $2F, $51 ; 3673 unclassified

; Traced
call_36E0_367B:
    CALL sub_36E0             ; 367B ПВ
    CALL call_2000_202A       ; 367D ПВ
    CALL sub_36ED             ; 367F ПВ
    CALL sub_22B8             ; 3681 ПВ
    BW1 loop_3651             ; 3683 УП1
    JMP loop_3656             ; 3685 БП

; Traced | writes $6E
call_2DDC_3687:
    CALL call_36FB_2DDC       ; 3687 ПВ
    ST [$6E]                  ; 3689 ↑Я
    CALL sub_20B7             ; 368B ПВ

; Traced
call_332B_368D:
    CALL sub_332B             ; 368D ПВ
    JMP loop_3651             ; 368F БП
    .byte $38                 ; 3691 unclassified

; Traced
case_3692:
    ADDI $66                  ; 3692 +С
    CALL store_a1_2244        ; 3694 ПВ
    ADDI $32                  ; 3696 +С
    CALL call_206E_2817       ; 3698 ПВ
    JMP loop_364F             ; 369A БП

; Traced | reads $2F,$47 | writes $3A,$3B,$7E,$7F
case_369C:
    ADDI $80                  ; 369C +С
    ST [$3A]                  ; 369E ↑Я
    ST [$7E]                  ; 36A0 ↑Я
    ST [$7F]                  ; 36A2 ↑Я
    CALL call_36FB_3310       ; 36A4 ПВ
    ADDI $1F                  ; 36A6 +С
    SUB BF                    ; 36A8 −В
    BW2 branch_36B1           ; 36A9 УП2
    ST [$3B]                  ; 36AB ↑Я
    CALL sub_2069             ; 36AD ПВ
    JMP loop_3651             ; 36AF БП

branch_36B1:
    CALL store_3b_323F        ; 36B1 ПВ
    ADD [$47]                 ; 36B3 +Я
    XORI $03                  ; 36B5 ДС
    BNW1 loop_3651            ; 36B7 УП0
    CALL sub_32AB             ; 36B9 ПВ
    JMP loop_3651             ; 36BB БП

; Traced
call_3FFC_36BD:
    CALL sub_3FFC             ; 36BD ПВ
    JMP loop_3651             ; 36BF БП
    .byte $0D, $DC, $25, $6E, $24, $58, $69, $2D ; 36C1 unclassified
    .byte $CE, $00, $B7, $2C, $51, $23, $42, $00 ; 36C9 unclassified
    .byte $82, $2C, $51, $0B, $FA, $13, $1F, $2F ; 36D1 unclassified
    .byte $CE                 ; 36D9 unclassified

; Traced
case_36DA:
    ADDI $23                  ; 36DA +С
    CALL add_low_digit        ; 36DC ПВ
    JMP loop_3651             ; 36DE БП

; Traced
sub_36E0:
    ADDI $26                  ; 36E0 +С
    CALL copy_pointer         ; 36E2 ПВ
    BANK                      ; 36E4 УСП
    CALL sub_162F             ; 36E5 ПВ
    RET                       ; 36E7 ВВ

branch_36E8:
    BANK                      ; 36E8 УСП
    CALL sub_1639             ; 36E9 ПВ
    JMP loop_365D             ; 36EB БП

; Traced | reads $58
sub_36ED:
    ADD [$58]                 ; 36ED +Я
    XORI $01                  ; 36EF ДС
    BNW1 branch_36F7          ; 36F1 УП0
    CALL sub_3338             ; 36F3 ПВ ?
    CALL sub_2100             ; 36F5 ПВ ?

branch_36F7:
    RET                       ; 36F7 ВВ

; Traced | reads $2F | writes $6F
sub_36F8:
    ADD BF                    ; 36F8 +В
    ST [$6F]                  ; 36F9 ↑Я

; Traced
call_2231_36FB:
    CALL call_222C_2231       ; 36FB ПВ
    CALL increment_pair_6a    ; 36FD ПВ
    RET                       ; 36FF ВВ

.org $3700

; Traced | reads $1C | writes $34,$43,$47
case_3700:
    ADD A4                    ; 3700 +А
    ORI $10                   ; 3701 ∨
    ST [$47]                  ; 3703 ↑Я
    ADD A4                    ; 3705 +А
    ST [$34]                  ; 3706 ↑Я
    ADDK 1                    ; 3708 +К
    ST [$43]                  ; 3709 ↑Я
    DISPATCH $39              ; 370B ПК
    .byte lo(case_3941)       ; 370D dispatch offsets

; Traced
call_3FC0_370E:
    CALL call_32E7_3FC0       ; 370E ПВ
    DISPATCH $35              ; 3710 ПК
    .byte lo(call_21CD_3560)  ; 3712 dispatch offsets

; Traced | reads $38
call_3EBE_3713:
    CALL sub_3EBE             ; 3713 ПВ
    ADD [$38]                 ; 3715 +Я
    XORI $00                  ; 3717 ДС
    BW1 branch_371D           ; 3719 УП1
    CALL sub_39F5             ; 371B ПВ

branch_371D:
    ADDI $11                  ; 371D +С
    CALL store_b0_20BC        ; 371F ПВ
    DISPATCH $35              ; 3721 ПК
    .byte lo(case_35E4)       ; 3723 dispatch offsets
    .byte $24, $42, $68, $2E, $10, $12, $A0, $23 ; 3724 unclassified
    .byte $23, $00, $38, $23, $6A, $02, $44, $23 ; 372C unclassified
    .byte $62, $00, $A2, $23, $02, $00, $49, $23 ; 3734 unclassified
    .byte $15                 ; 373C unclassified

loop_373D:
    CALL store_b0_20BC        ; 373D ПВ

; Traced
dispatch_373F:
    DISPATCH $29              ; 373F ПК
    .byte lo(case_292B)       ; 3741 dispatch offsets

; Traced
dispatch_3742:
    DISPATCH $38              ; 3742 ПК
    .byte lo(call_21DC_3841)  ; 3744 dispatch offsets
    .byte $1A, $F7, $2F, $3F  ; 3745 unclassified

; Traced
call_2064_3749:
    CALL decrement_pair_66    ; 3749 ПВ
    JMP branch_37B0           ; 374B БП

; Traced
call_34EC_374D:
    CALL sub_34EC             ; 374D ПВ
    CALL sub_331F             ; 374F ПВ
    DISPATCH $36              ; 3751 ПК
    .byte lo(call_332B_368D)  ; 3753 dispatch offsets
    .byte $02, $CC, $2C, $3F, $00, $25 ; 3754 unclassified

; Traced | reads $1E,$44 | writes $1E
call_38ED_375A:
    CALL sub_38ED             ; 375A ПВ
    ST A6                     ; 375C ↑А
    ADD [$44]                 ; 375D +Я
    ST.L A6                   ; 375F ↑МА

loop_3760:
    SUB A6                    ; 3760 −А
    BW1 branch_376F           ; 3761 УП1
    ADD A6                    ; 3763 +А ?
    SUBK.ST 1                 ; 3764 −К↑ ?
    ADDI $6D                  ; 3765 +С ?
    CALL store_a2_215B        ; 3767 ПВ ?
    ADDI $21                  ; 3769 +С ?
    CALL store_b0_20BC        ; 376B ПВ ?
    JMP loop_3760             ; 376D БП ?

branch_376F:
    ADDI $62                  ; 376F +С
    CALL copy_pointer         ; 3771 ПВ
    CALL call_332B_35F8       ; 3773 ПВ
    CALL sub_33F8             ; 3775 ПВ
    JMP dispatch_373F         ; 3777 БП
    .byte $00, $25, $31, $09, $95, $2D, $5A, $23 ; 3779 unclassified
    .byte $29, $2F, $3D       ; 3781 unclassified

; Traced | reads $1C | writes $47
case_3784:
    ADD A4                    ; 3784 +А
    ST [$47]                  ; 3785 ↑Я
    ADD A4                    ; 3787 +А
    DISPATCH $37              ; 3788 ПК
    .byte lo(dispatch_3798), lo(dispatch_3798), lo(case_379B) ; 378A dispatch offsets
    .byte $3F, $3F, $3F, $3F, $3F ; 378D unclassified
    .byte lo(case_37A2)       ; 3792 dispatch offsets
    .byte $B3                 ; 3793 unclassified
    .byte lo(call_331F_37B9)  ; 3794 dispatch offsets
    .byte $3F, $B3, $10       ; 3795 unclassified

; Traced
dispatch_3798:
    DISPATCH $35              ; 3798 ПК
    .byte lo(case_3598)       ; 379A dispatch offsets

; Traced | reads $38
case_379B:
    ADD [$38]                 ; 379B +Я
    SUBK 1                    ; 379D −К
    BW2 dispatch_3798         ; 379E УП2
    JMP dispatch_373F         ; 37A0 БП

; Traced
case_37A2:
    ADDI $28                  ; 37A2 +С
    CALL store_b0_20BC        ; 37A4 ПВ
    CALL call_2236_2A92       ; 37A6 ПВ
    ADDI $6F                  ; 37A8 +С
    CALL store_a2_215B        ; 37AA ПВ
    ADDI $0C                  ; 37AC +С
    CALL store_b0_20BC        ; 37AE ПВ

branch_37B0:
    DISPATCH $38              ; 37B0 ПК
    .byte lo(store_3a_38D3)   ; 37B2 dispatch offsets
    .byte $6C, $25, $43, $30, $39, $42 ; 37B3 unclassified

; Traced
call_331F_37B9:
    CALL sub_331F             ; 37B9 ПВ
    CALL call_36FB_3310       ; 37BB ПВ
    CALL sub_331F             ; 37BD ПВ
    DISPATCH $39              ; 37BF ПК
    .byte lo(store_4d_3949)   ; 37C1 dispatch offsets

; Traced | reads $1C | writes $47
case_37C2:
    ADD A4                    ; 37C2 +А
    ORI $20                   ; 37C3 ∨
    ST [$47]                  ; 37C5 ↑Я
    ADD A4                    ; 37C7 +А
    DISPATCH $37              ; 37C8 ПК
    .byte lo(case_37D9), lo(case_37E2), lo(case_37E7) ; 37CA dispatch offsets
    .byte $3F, $3F            ; 37CD unclassified
    .byte lo(case_37F0)       ; 37CF dispatch offsets
    .byte $F0                 ; 37D0 unclassified
    .byte lo(case_37F0)       ; 37D1 dispatch offsets
    .byte $3F, $3F, $F7, $3F  ; 37D2 unclassified
    .byte lo(call_331F_37B9)  ; 37D6 dispatch offsets
    .byte $F9, $B9            ; 37D7 unclassified

; Traced | writes $3C,$3D
case_37D9:
    BANK                      ; 37D9 УСП
    CALL sub_08C7             ; 37DA ПВ

loop_37DC:
    ST [$3C]                  ; 37DC ↑Я
    ST [$3D]                  ; 37DE ↑Я
    JMP dispatch_373F         ; 37E0 БП

; Traced | writes $3C,$3D
case_37E2:
    BANK                      ; 37E2 УСП
    CALL store_b2_086C        ; 37E3 ПВ
    JMP loop_37DC             ; 37E5 БП

; Traced | writes $07,$3C,$3D
case_37E7:
    BANK                      ; 37E7 УСП
    CALL store_b2_086C        ; 37E8 ПВ
    ADDI $20                  ; 37EA +С
    ST [$07]                  ; 37EC ↑Я
    JMP loop_37DC             ; 37EE БП

; Traced | reads $1C | writes $45
case_37F0:
    ADD A4                    ; 37F0 +А
    ST [$45]                  ; 37F1 ↑Я
    ADDI $18                  ; 37F3 +С
    JMP loop_373D             ; 37F5 БП
    .byte $23, $0B, $23, $2F, $25, $47, $2F, $BF ; 37F7 unclassified
    .byte $38                 ; 37FF unclassified

.org $3800

; Traced | reads $1C | writes $47
case_3800:
    ADD A4                    ; 3800 +А
    XORI $02                  ; 3801 ДС
    BNW1 branch_380E          ; 3803 УП0
    CALL sub_34CE             ; 3805 ПВ ?
    ADDI $17                  ; 3807 +С ?

loop_3809:
    CALL store_b0_20BC        ; 3809 ПВ

loop_380B:
    DISPATCH $29              ; 380B ПК
    .byte lo(case_292B)       ; 380D dispatch offsets

branch_380E:
    ADD A4                    ; 380E +А
    ORI $10                   ; 380F ∨
    ST [$47]                  ; 3811 ↑Я
    ADD A4                    ; 3813 +А
    ADDI $F6                  ; 3814 +С
    DISPATCH $38              ; 3816 ПК
    .byte $2C, $1E            ; 3818 unclassified
    .byte lo(call_34F9_381E), lo(dispatch_3832), lo(call_21CD_3843), lo(call_21E6_38AF) ; 381A dispatch offsets

; Traced | reads $44
call_34F9_381E:
    CALL sub_34F9             ; 381E ПВ
    CALL sub_20AD             ; 3820 ПВ
    CALL call_2000_202A       ; 3822 ПВ
    ADDI $34                  ; 3824 +С
    CALL call_206E_2817       ; 3826 ПВ
    ADD [$44]                 ; 3828 +Я
    CALL store_b0_20BC        ; 382A ПВ
    CALL sub_21CD             ; 382C ПВ
    ADDK 1                    ; 382E +К

; Traced
case_382F:
    ADDK 1                    ; 382F +К

; Traced
case_3830:
    ADDK 1                    ; 3830 +К

; Traced
case_3831:
    ADDK 1                    ; 3831 +К

; Traced
dispatch_3832:
    DISPATCH $35              ; 3832 ПК
    .byte lo(case_35D0), lo(case_359E), lo(case_35A2), lo(case_354C), lo(case_35EC) ; 3834 dispatch offsets
    .byte $24, $42, $68, $2E, $43, $30, $23, $6E ; 3839 unclassified

; Traced
call_21DC_3841:
    CALL sub_21DC             ; 3841 ПВ

; Traced
call_21CD_3843:
    CALL sub_21CD             ; 3843 ПВ

loop_3845:
    ADDI $0E                  ; 3845 +С
    CALL store_b0_20BC        ; 3847 ПВ

loop_3849:
    DISPATCH $35              ; 3849 ПК
    .byte lo(case_35F0)       ; 384B dispatch offsets

; Traced | reads $1C | writes $34,$47
case_384C:
    ADD A4                    ; 384C +А
    ST [$34]                  ; 384D ↑Я
    ADD A4                    ; 384F +А
    ORI $30                   ; 3850 ∨
    ST [$47]                  ; 3852 ↑Я
    DISPATCH $39              ; 3854 ПК
    .byte lo(case_3948)       ; 3856 dispatch offsets

; Traced | reads $38,$42
case_3857:
    ADD [$38]                 ; 3857 +Я
    SUBK 1                    ; 3859 −К
    BW2 dispatch_3869         ; 385A УП2
    ADD [$42]                 ; 385C +Я
    SUBK 1                    ; 385E −К
    BW2 branch_3865           ; 385F УП2
    CALL call_2025_32A0       ; 3861 ПВ
    JMP loop_380B             ; 3863 БП

branch_3865:
    ADDI $23                  ; 3865 +С
    CALL add_low_digit        ; 3867 ПВ

; Traced
dispatch_3869:
    DISPATCH $35              ; 3869 ПК
    .byte lo(call_21CD_3560)  ; 386B dispatch offsets

; Traced | reads $38
case_386C:
    ADD [$38]                 ; 386C +Я
    XORI $00                  ; 386E ДС
    BW1 loop_380B             ; 3870 УП1
    DISPATCH $35              ; 3872 ПК ?
    .byte $98, $01, $DC, $2F, $69, $00, $25, $01 ; 3874 unclassified
    .byte $95, $25, $3B, $24, $42, $20, $00, $2D ; 387C unclassified
    .byte $69, $30, $36, $DA  ; 3884 unclassified

; Traced | writes $3B
case_3888:
    ADDI $80                  ; 3888 +С
    ST [$3B]                  ; 388A ↑Я
    CALL sub_21D7             ; 388C ПВ
    DISPATCH $35              ; 388E ПК
    .byte lo(call_21E1_355E)  ; 3890 dispatch offsets

; Traced | reads $1C | writes $47
case_3891:
    ADD A4                    ; 3891 +А
    ORI $20                   ; 3892 ∨
    ST [$47]                  ; 3894 ↑Я
    ADD A4                    ; 3896 +А
    DISPATCH $38              ; 3897 ПК
    .byte lo(case_38A9), lo(case_382F), lo(call_21E6_38AF), lo(case_38B5), lo(dispatch_3869), lo(case_38C4), lo(dispatch_3869), lo(case_38C4) ; 3899 dispatch offsets
    .byte $D7                 ; 38A1 unclassified
    .byte lo(dispatch_3869)   ; 38A2 dispatch offsets
    .byte $D8, $E0, $0B       ; 38A3 unclassified
    .byte lo(case_3831)       ; 38A6 dispatch offsets
    .byte $0B, $0B            ; 38A7 unclassified

; Traced | writes $38
case_38A9:
    ADDI $80                  ; 38A9 +С
    ST [$38]                  ; 38AB ↑Я
    JMP dispatch_3869         ; 38AD БП

; Traced
call_21E6_38AF:
    CALL sub_21E6             ; 38AF ПВ
    ADDI $16                  ; 38B1 +С
    JMP loop_3809             ; 38B3 БП

; Traced | reads $38
case_38B5:
    ADD [$38]                 ; 38B5 +Я
    SUBK 1                    ; 38B7 −К
    BW2 loop_380B             ; 38B8 УП2
    ADD [$3B]                 ; 38BA +Я ?
    CALL store_b0_2251        ; 38BC ПВ ?
    ADDI $28                  ; 38BE +С ?
    CALL store_b0_20BC        ; 38C0 ПВ ?
    JMP loop_3845             ; 38C2 БП ?

; Traced | reads $1C | writes $45
case_38C4:
    ADD A4                    ; 38C4 +А
    ST [$45]                  ; 38C5 ↑Я
    ADDI $28                  ; 38C7 +С
    CALL store_b0_20BC        ; 38C9 ПВ
    CALL sub_21CD             ; 38CB ПВ

; Traced | writes $20
call_331F_38CD:
    CALL sub_331F             ; 38CD ПВ
    BANK                      ; 38CF УСП
    CALL sub_0DED             ; 38D0 ПВ
    ST B0                     ; 38D2 ↑В

; Traced | writes $3A
store_3a_38D3:
    ST [$3A]                  ; 38D3 ↑Я
    JMP loop_3849             ; 38D5 БП
    .byte $6C, $25, $42, $23, $20, $25, $3C, $2F ; 38D7 unclassified
    .byte $0B, $00, $00, $23, $72, $09, $64, $18 ; 38DF unclassified
    .byte $ED, $25, $43, $30, $39, $40 ; 38E7 unclassified

; Traced
sub_38ED:
    ADDI $37                  ; 38ED +С
    CALL call_2800_2964       ; 38EF ПВ
    ADDI $67                  ; 38F1 +С
    CALL store_a1_2215        ; 38F3 ПВ
    ADDI $32                  ; 38F5 +С
    CALL add_low_digit        ; 38F7 ПВ
    RET                       ; 38F9 ВВ

; observed · FORTRAN and ALGOL division probes
; Traced
divide_path:
    CALL call_21C3_39FB       ; 38FA ПВ
    BANK                      ; 38FC УСП
    CALL call_09E0_06E9       ; 38FD ПВ
    RET                       ; 38FF ВВ

.org $3900
    .byte $01                 ; 3900 unclassified
    .byte $0C, $0C, $0C       ; 3901 lookup
    .byte $0C, $01, $01       ; 3904 unclassified
    .byte $01                 ; 3907 lookup
    .byte $0C                 ; 3908 unclassified
    .byte $01, $0B, $01, $01  ; 3909 lookup
    .byte $0A                 ; 390D unclassified
    .byte $01, $0A, $01, $01  ; 390E lookup
    .byte $01                 ; 3912 unclassified
    .byte $01                 ; 3913 lookup
    .byte $01, $02            ; 3914 unclassified
    .byte $02                 ; 3916 lookup
    .byte $01                 ; 3917 unclassified
    .byte $00                 ; 3918 lookup
    .byte $00, $00, $00       ; 3919 unclassified
    .byte $01, $00, $00, $00, $00, $00, $01 ; 391C lookup
    .byte $08                 ; 3923 unclassified
    .byte $01, $01, $01, $01, $00, $01, $0A, $09 ; 3924 lookup
    .byte $08, $09            ; 392C lookup
    .byte $08, $08            ; 392E unclassified
    .byte $01, $01            ; 3930 lookup
    .byte $01                 ; 3932 unclassified
    .byte $01, $00            ; 3933 lookup
    .byte $03, $04, $05, $06, $07, $01, $01 ; 3935 unclassified
    .byte $08, $02, $08       ; 393C lookup
    .byte $00, $6C            ; 393F unclassified

; Traced
case_3941:
    ADDK 1                    ; 3941 +К
    ADDK 1                    ; 3942 +К

; Traced | writes $4D
case_3943:
    ADDK 2                    ; 3943 +К
    ST [$4D]                  ; 3944 ↑Я
    JMP call_2152_3950        ; 3946 БП

; Traced
case_3948:
    ADDK 1                    ; 3948 +К

; Traced | reads $47 | writes $43,$4D
store_4d_3949:
    ST [$4D]                  ; 3949 ↑Я
    ADD [$47]                 ; 394B +Я
    TABLE                     ; 394D ТАБ
    ST [$43]                  ; 394E ↑Я

; Traced | reads $1D,$1E,$43 | writes $1D,$1E
call_2152_3950:
    CALL fetch_pair_66        ; 3950 ПВ
    ST A5                     ; 3952 ↑А
    ADD [$43]                 ; 3953 +Я
    ST A6                     ; 3955 ↑А
    ADD A5                    ; 3956 +А
    TABLE                     ; 3957 ТАБ
    SUB A6                    ; 3958 −А
    BW2 branch_399C           ; 3959 УП2

; Traced
call_2064_395B:
    CALL decrement_pair_66    ; 395B ПВ

; Traced | reads $4D
case_395D:
    ADD [$4D]                 ; 395D +Я
    DISPATCH $39              ; 395F ПК
    .byte lo(call_3AF7_3967), lo(case_3978), lo(dispatch_3972) ; 3961 dispatch offsets
    .byte $75                 ; 3964 unclassified
    .byte lo(case_398A)       ; 3965 dispatch offsets
    .byte $99                 ; 3966 unclassified

; Traced | reads $47
call_3AF7_3967:
    CALL call_3EBE_3AF7       ; 3967 ПВ
    ADD [$47]                 ; 3969 +Я
    XORI $3A                  ; 396B ДС
    BNW1 dispatch_3972        ; 396D УП0
    DISPATCH $35              ; 396F ПК ?
    .byte $EC                 ; 3971 unclassified

; Traced
dispatch_3972:
    DISPATCH $29              ; 3972 ПК
    .byte lo(case_292B)       ; 3974 dispatch offsets
    .byte $30, $37, $A6       ; 3975 unclassified

; Traced | reads $34
case_3978:
    ADD [$34]                 ; 3978 +Я
    DISPATCH $38              ; 397A ПК
    .byte lo(call_21DC_3841), lo(call_21DC_3841) ; 397C dispatch offsets
    .byte $39                 ; 397E unclassified
    .byte lo(case_3857), lo(case_386C) ; 397F dispatch offsets
    .byte $75, $75, $75, $75, $69, $0B, $79 ; 3981 unclassified
    .byte lo(case_3830), lo(case_3888) ; 3988 dispatch offsets

; Traced | reads $34
case_398A:
    ADD [$34]                 ; 398A +Я
    DISPATCH $37              ; 398C ПК
    .byte lo(call_3FC0_370E), lo(call_3EBE_3713) ; 398E dispatch offsets
    .byte $24                 ; 3990 unclassified
    .byte lo(dispatch_3742)   ; 3991 dispatch offsets
    .byte $45                 ; 3992 unclassified
    .byte lo(dispatch_373F), lo(call_2064_3749), lo(call_34EC_374D) ; 3993 dispatch offsets
    .byte $54, $79, $38, $30, $35, $98 ; 3996 unclassified

branch_399C:
    ADD.H A5                  ; 399C +СА
    DISPATCH $39              ; 399D ПК
    .byte lo(case_39A3), lo(case_39B6), lo(case_39C9), lo(case_39E3) ; 399F dispatch offsets

; Traced | reads $1D
case_39A3:
    ADD.L A5                  ; 39A3 +МА
    DISPATCH $3A              ; 39A4 ПК
    .byte $00                 ; 39A6 unclassified
    .byte lo(call_2152_3A35), lo(case_3A51), lo(case_3AC8) ; 39A7 dispatch offsets
    .byte $5B, $5B, $C9       ; 39AA unclassified
    .byte lo(dispatch_3A6C)   ; 39AD dispatch offsets
    .byte $5B                 ; 39AE unclassified
    .byte lo(store_44_3A6F), lo(call_38FA_3A93), lo(store_44_3AC0), lo(dispatch_3ACA) ; 39AF dispatch offsets
    .byte $CF                 ; 39B3 unclassified
    .byte lo(call_335B_3AC4), lo(call_38FA_3AD5) ; 39B4 dispatch offsets

; Traced | reads $1D
case_39B6:
    ADD.L A5                  ; 39B6 +МА
    DISPATCH $3C              ; 39B7 ПК
    .byte lo(call_33C9_3C00), lo(case_3C05) ; 39B9 dispatch offsets
    .byte $5C                 ; 39BB unclassified
    .byte lo(case_3C14)       ; 39BC dispatch offsets
    .byte $26, $65            ; 39BD unclassified
    .byte lo(call_21E6_3C69)  ; 39BF dispatch offsets
    .byte $73                 ; 39C0 unclassified
    .byte lo(case_3C85)       ; 39C1 dispatch offsets
    .byte $96, $D1, $A8       ; 39C2 unclassified
    .byte lo(case_3CC4), lo(dispatch_3CC5), lo(call_331F_3CC9), lo(case_3CDE) ; 39C5 dispatch offsets

; Traced | reads $1D
case_39C9:
    ADDI $29                  ; 39C9 +С
    SUB A5                    ; 39CB −А
    BW2 branch_39D0           ; 39CC УП2
    CALL call_21C3_39FB       ; 39CE ПВ

branch_39D0:
    ADD.L A5                  ; 39D0 +МА
    DISPATCH $3D              ; 39D1 ПК
    .byte $00                 ; 39D3 unclassified
    .byte lo(case_3D03), lo(case_3D0A) ; 39D4 dispatch offsets
    .byte $1B                 ; 39D6 unclassified
    .byte lo(call_3385_3D2B), lo(call_3385_3D2B), lo(call_3FE9_3D56), lo(call_3FEB_3D7F), lo(dispatch_3D07), lo(dispatch_3D90), lo(call_32F4_3D93), lo(call_32F8_3D97) ; 39D7 dispatch offsets
    .byte lo(call_3FE0_3D9B), lo(case_3D9F) ; 39DF dispatch offsets
    .byte $A5, $A9            ; 39E1 unclassified

; Traced | reads $1D
case_39E3:
    ADD.L A5                  ; 39E3 +МА
    DISPATCH $3D              ; 39E4 ПК
    .byte lo(call_3269_3DAF), lo(call_3258_3DB3) ; 39E6 dispatch offsets
    .byte $28                 ; 39E8 unclassified
    .byte lo(case_3DB9)       ; 39E9 dispatch offsets
    .byte $28, $C9, $D1, $DB, $E5, $CB, $EC, $ED ; 39EA unclassified
    .byte lo(call_39FB_3DF1), lo(dispatch_3DF7), lo(call_39FB_3DFA) ; 39F2 dispatch offsets

; Traced
sub_39F5:
    ADDK 2                    ; 39F5 +К
    CALL sub_3262             ; 39F6 ПВ
    CALL sub_3EC4             ; 39F8 ПВ
    RET                       ; 39FA ВВ

; Traced
call_21C3_39FB:
    CALL call_2195_21C3       ; 39FB ПВ
    CALL call_2195_3EE5       ; 39FD ПВ
    RET                       ; 39FF ВВ

.org $3A00
    .byte $01, $52, $25, $38, $23, $6A, $01, $75 ; 3A00 unclassified
    .byte $00, $69, $01, $52, $F5, $23, $6C, $01 ; 3A08 unclassified
    .byte $75, $01, $52, $25, $3A, $14, $BB, $B5 ; 3A10 unclassified
    .byte $20, $08, $2D, $2E, $B5, $20, $04, $2C ; 3A18 unclassified
    .byte $23, $12, $BD, $13, $1F, $25, $3B, $23 ; 3A20 unclassified
    .byte $3E, $13, $71, $30, $29, $2B, $1F, $91 ; 3A28 unclassified
    .byte $6C, $25, $33, $2F, $25 ; 3A30 unclassified

; Traced | reads $1E,$4E | writes $1E,$3A,$3B
call_2152_3A35:
    CALL fetch_pair_66        ; 3A35 ПВ
    ST [$3A]                  ; 3A37 ↑Я
    CALL sub_2CEF             ; 3A39 ПВ
    ST [$3B]                  ; 3A3B ↑Я
    ADD [$4E]                 ; 3A3D +Я
    ST A6                     ; 3A3F ↑А
    ADDI $0B                  ; 3A40 +С
    SUB A6                    ; 3A42 −А
    BW2 branch_3A4B           ; 3A43 УП2
    BANK                      ; 3A45 УСП
    CALL sub_09BF             ; 3A46 ПВ

loop_3A48:
    DISPATCH $39              ; 3A48 ПК
    .byte lo(call_2152_3950)  ; 3A4A dispatch offsets

branch_3A4B:
    ADD A6                    ; 3A4B +А

loop_3A4C:
    BANK                      ; 3A4C УСП
    CALL store_a0_0847        ; 3A4D ПВ
    JMP loop_3A48             ; 3A4F БП

; Traced | reads $43
case_3A51:
    ADD [$43]                 ; 3A51 +Я
    XORI $02                  ; 3A53 ДС
    BW1 loop_3A48             ; 3A55 УП1
    CALL call_22B8_32BD       ; 3A57 ПВ
    JMP loop_3A48             ; 3A59 БП
    .byte $23, $25, $00, $A2, $00, $64, $0A, $92 ; 3A5B unclassified
    .byte $00, $B7, $6C, $25, $33, $23, $3C, $2F ; 3A63 unclassified
    .byte $29                 ; 3A6B unclassified

; Traced
dispatch_3A6C:
    DISPATCH $3C              ; 3A6C ПК
    .byte lo(call_2054_3C5C)  ; 3A6E dispatch offsets

; Traced | writes $44
store_44_3A6F:
    ST [$44]                  ; 3A6F ↑Я
    CALL sub_21C8             ; 3A71 ПВ
    CALL call_3262_32E5       ; 3A73 ПВ
    CALL call_32F6_34C0       ; 3A75 ПВ
    CALL store_a6_299E        ; 3A77 ПВ
    BANK                      ; 3A79 УСП
    CALL store_b0_097F        ; 3A7A ПВ
    CALL sub_32E1             ; 3A7C ПВ
    CALL sub_32F6             ; 3A7E ПВ
    CALL sub_22CC             ; 3A80 ПВ
    BW1 branch_3A8F           ; 3A82 УП1
    BANK                      ; 3A84 УСП
    CALL sub_0995             ; 3A85 ПВ
    BW1 branch_3A8F           ; 3A87 УП1
    CALL sub_34C6             ; 3A89 ПВ ?
    CALL store_a6_299E        ; 3A8B ПВ ?
    JMP loop_3A48             ; 3A8D БП ?

branch_3A8F:
    CALL sub_29B1             ; 3A8F ПВ
    JMP loop_3A48             ; 3A91 БП

; Traced | reads $23,$3D,$44 | writes $3D
call_38FA_3A93:
    CALL divide_path          ; 3A93 ПВ
    ADD [$3D]                 ; 3A95 +Я
    SUBK 1                    ; 3A97 −К
    BW2 branch_3AAA           ; 3A98 УП2
    ADD B3                    ; 3A9A +В
    XORI $80                  ; 3A9B ДС
    BW2 branch_3AAE           ; 3A9D УП2
    ADD [$44]                 ; 3A9F +Я
    ANDI $10                  ; 3AA1 ∧

loop_3AA3:
    ST [$3D]                  ; 3AA3 ↑Я
    BANK                      ; 3AA5 УСП
    CALL sub_0800             ; 3AA6 ПВ
    JMP loop_3A48             ; 3AA8 БП

branch_3AAA:
    ADDI $0E                  ; 3AAA +С
    JMP loop_3A4C             ; 3AAC БП

branch_3AAE:
    ADD [$38]                 ; 3AAE +Я ?
    SUBK 1                    ; 3AB0 −К ?
    BW2 branch_3AB7           ; 3AB1 УП2 ?

loop_3AB3:
    ADDI $10                  ; 3AB3 +С ?
    JMP loop_3AA3             ; 3AB5 БП ?

branch_3AB7:
    CALL sub_22C2             ; 3AB7 ПВ ?
    BNW1 loop_3AB3            ; 3AB9 УП0 ?
    BANK                      ; 3ABB УСП ?
    CALL sub_08C7             ; 3ABC ПВ ?
    JMP loop_3A48             ; 3ABE БП ?

; Traced | writes $44
store_44_3AC0:
    ST [$44]                  ; 3AC0 ↑Я
    CALL call_22C2_3F91       ; 3AC2 ПВ

; Traced
call_335B_3AC4:
    CALL sub_335B             ; 3AC4 ПВ
    JMP loop_3A48             ; 3AC6 БП

; Traced
case_3AC8:
    ADDK 1                    ; 3AC8 +К
    ADDK 1                    ; 3AC9 +К

; Traced
dispatch_3ACA:
    DISPATCH $3B              ; 3ACA ПК
    .byte lo(case_3B80)       ; 3ACC dispatch offsets
    .byte $3F                 ; 3ACD unclassified
    .byte lo(call_21D2_3B00)  ; 3ACE dispatch offsets
    .byte $82, $20, $80, $C2, $2F, $48 ; 3ACF unclassified

; Traced | reads $38,$3D | writes $3D
call_38FA_3AD5:
    CALL divide_path          ; 3AD5 ПВ
    ADDI $0F                  ; 3AD7 +С
    BANK                      ; 3AD9 УСП
    CALL store_a0_0847        ; 3ADA ПВ
    ADD [$38]                 ; 3ADC +Я
    XORI $00                  ; 3ADE ДС
    BW1 branch_3AF0           ; 3AE0 УП1
    CALL sub_22C2             ; 3AE2 ПВ
    BNW1 branch_3AF0          ; 3AE4 УП0
    ADD [$3D]                 ; 3AE6 +Я
    SUBK 1                    ; 3AE8 −К
    BW2 branch_3AF0           ; 3AE9 УП2
    BANK                      ; 3AEB УСП
    CALL sub_0879             ; 3AEC ПВ
    JMP loop_3A48             ; 3AEE БП

branch_3AF0:
    ADDI $10                  ; 3AF0 +С
    ST [$3D]                  ; 3AF2 ↑Я
    JMP loop_3A48             ; 3AF4 БП
    .byte $38                 ; 3AF6 unclassified

; Traced | reads $3D
call_3EBE_3AF7:
    CALL sub_3EBE             ; 3AF7 ПВ
    ADD [$3D]                 ; 3AF9 +Я
    CALL store_b0_2251        ; 3AFB ПВ
    CALL sub_21CD             ; 3AFD ПВ
    RET                       ; 3AFF ВВ

.org $3B00

; Traced
call_21D2_3B00:
    CALL sub_21D2             ; 3B00 ПВ
    CALL sub_22BD             ; 3B02 ПВ
    BW1 branch_3B0D           ; 3B04 УП1
    ADDI $74                  ; 3B06 +С ?
    CALL call_2800_2964       ; 3B08 ПВ ?

loop_3B0A:
    DISPATCH $39              ; 3B0A ПК
    .byte lo(call_2152_3950)  ; 3B0C dispatch offsets

branch_3B0D:
    ADDI $CD                  ; 3B0D +С
    CALL copy_pointer         ; 3B0F ПВ
    CALL sub_22B3             ; 3B11 ПВ
    BW1 branch_3B2B           ; 3B13 УП1
    CALL call_2236_2BFA       ; 3B15 ПВ ?
    CALL store_b9_3200        ; 3B17 ПВ ?
    CALL call_2044_2A30       ; 3B19 ПВ ?
    ADDI $7F                  ; 3B1B +С ?
    CALL increment_pointer    ; 3B1D ПВ ?
    ADDI $DC                  ; 3B1F +С ?
    CALL call_207B_2082       ; 3B21 ПВ ?
    BNW1 branch_3B39          ; 3B23 УП0 ?

loop_3B25:
    ADDI $DC                  ; 3B25 +С
    CALL copy_pointer         ; 3B27 ПВ
    JMP loop_3B0A             ; 3B29 БП

branch_3B2B:
    CALL sub_3318             ; 3B2B ПВ

loop_3B2D:
    CALL sub_3FF7             ; 3B2D ПВ
    ADDI $7E                  ; 3B2F +С
    CALL store_a0_21A4        ; 3B31 ПВ
    BW1 loop_3B25             ; 3B33 УП1
    CALL call_22B8_3305       ; 3B35 ПВ
    JMP loop_3B2D             ; 3B37 БП

branch_3B39:
    SUBK 1                    ; 3B39 −К ?
    CALL sub_33D3             ; 3B3A ПВ ?

loop_3B3C:
    DISPATCH $28              ; 3B3C ПК ?
    .byte $D9, $01, $95, $F3, $02, $CC, $2D, $58 ; 3B3E unclassified
    .byte $0E, $6C, $2D, $58, $03, $12, $24, $7E ; 3B46 unclassified
    .byte $68, $2E, $58, $24, $7F, $F6, $B3, $76 ; 3B4E unclassified
    .byte $2E, $62, $23, $43, $01, $48, $23, $03 ; 3B56 unclassified
    .byte $00, $38, $2F, $0A, $23, $6A, $01, $75 ; 3B5E unclassified
    .byte $23, $25, $00, $38, $16, $FB, $8F, $23 ; 3B66 unclassified
    .byte $E0, $2E, $6A, $B6, $58, $76, $2E, $7A ; 3B6E unclassified
    .byte $00, $00, $2F, $6A, $02, $D2, $12, $00 ; 3B76 unclassified
    .byte $2F, $0A            ; 3B7E unclassified

; Traced | reads $27,$3A
case_3B80:
    ADD [$3A]                 ; 3B80 +Я
    XORI $00                  ; 3B82 ДС
    BW1 branch_3B8C           ; 3B84 УП1
    ADDI $65                  ; 3B86 +С ?
    CALL copy_pointer         ; 3B88 ПВ ?
    CALL call_2CEF_2A5C       ; 3B8A ПВ ?

branch_3B8C:
    CALL call_21D2_2AB2       ; 3B8C ПВ
    ADDI $02                  ; 3B8E +С
    CALL subtract_low_digit   ; 3B90 ПВ
    ADDI $6E                  ; 3B92 +С
    CALL store_a0_21A4        ; 3B94 ПВ
    BW1 loop_3B3C             ; 3B96 УП1
    CALL sub_22B3             ; 3B98 ПВ
    BW1 branch_3BC1           ; 3B9A УП1
    ADD [$3A]                 ; 3B9C +Я ?
    SUBK 1                    ; 3B9E −К ?
    BW2 branch_3BB3           ; 3B9F УП2 ?
    CALL call_335B_3FB1       ; 3BA1 ПВ ?
    ADDI $35                  ; 3BA3 +С ?
    CALL copy_pointer         ; 3BA5 ПВ ?
    ADD [$46]                 ; 3BA7 +Я ?
    CALL store_b0_2251        ; 3BA9 ПВ ?
    ADD [$3D]                 ; 3BAB +Я ?
    CALL store_b0_2251        ; 3BAD ПВ ?
    ADDI $76                  ; 3BAF +С ?
    CALL store_a1_2244        ; 3BB1 ПВ ?

branch_3BB3:
    ADDI $71                  ; 3BB3 +С ?
    CALL store_a2_215B        ; 3BB5 ПВ ?

loop_3BB7:
    ADDI $43                  ; 3BB7 +С ?
    CALL add_low_digit        ; 3BB9 ПВ ?
    ADDI $19                  ; 3BBB +С ?
    CALL store_b0_20BC        ; 3BBD ПВ ?
    JMP loop_3B0A             ; 3BBF БП ?

branch_3BC1:
    ADD [$3A]                 ; 3BC1 +Я
    XORI $00                  ; 3BC3 ДС
    BW1 branch_3BCF           ; 3BC5 УП1
    ADD [$51]                 ; 3BC7 +Я ?
    XORI $04                  ; 3BC9 ДС ?
    BW1 branch_3BDC           ; 3BCB УП1 ?
    CALL call_22B8_32BD       ; 3BCD ПВ ?

branch_3BCF:
    ADD B7                    ; 3BCF +В
    XORI $01                  ; 3BD0 ДС
    BW1 branch_3BE6           ; 3BD2 УП1
    CALL call_335B_3FB1       ; 3BD4 ПВ ?
    ADDI $77                  ; 3BD6 +С ?
    CALL store_a2_215B        ; 3BD8 ПВ ?
    JMP loop_3BB7             ; 3BDA БП ?

branch_3BDC:
    CALL decrement_pair_66    ; 3BDC ПВ ?
    ADDK 1                    ; 3BDE +К ?
    ST [$33]                  ; 3BDF ↑Я ?
    ST [$3A]                  ; 3BE1 ↑Я ?
    DISPATCH $35              ; 3BE3 ПК ?
    .byte $3A                 ; 3BE5 unclassified

branch_3BE6:
    CALL sub_335B             ; 3BE6 ПВ
    ADDI $02                  ; 3BE8 +С
    CALL add_low_digit        ; 3BEA ПВ
    JMP loop_3B0A             ; 3BEC БП

; Traced | reads $43
case_3BEE:
    ADD [$43]                 ; 3BEE +Я
    XORI $02                  ; 3BF0 ДС
    BW1 branch_3BFD           ; 3BF2 УП1
    CALL call_21C3_34BB       ; 3BF4 ПВ
    CALL call_22B8_3F7C       ; 3BF6 ПВ
    CALL sub_2CEF             ; 3BF8 ПВ
    DISPATCH $3A              ; 3BFA ПК
    .byte lo(call_335B_3AC4)  ; 3BFC dispatch offsets

branch_3BFD:
    DISPATCH $39              ; 3BFD ПК ?
    .byte $5B                 ; 3BFF unclassified
