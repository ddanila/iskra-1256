; Iskra-1256 modern recovery, 2026. Historical ROM bytes, modern names. See firmware/README.md.

.org $0900

; observed · Load both offsets from ACC
initialize_nibble_copy:
    ST A0                     ; 0900 ↑А
    ADD A0                    ; 0901 +А
    ST A1                     ; 0902 ↑А
    JMP copy_high_to_low      ; 0903 БП

; observed · Transfer a low nibble into the next high nibble
copy_low_to_high:
    ADD.L [A0]                ; 0905 +М(А)
    ST.H [A1]                 ; 0906 ↑С(А)
    ADD A1                    ; 0907 +А
    ADDK.ST 1                 ; 0908 +К↑

; observed · Transfer a high nibble into the next low nibble
copy_high_to_low:
    ADD.H [A0]                ; 0909 +С(А)
    ST.L [A1]                 ; 090A ↑М(А)
    ADD A0                    ; 090B +А
    ADDK.ST 1                 ; 090C +К↑
    ADD A0                    ; 090D +А
    ANDI $07                  ; 090E ∧
    BNW1 copy_low_to_high     ; 0910 УП0
    ST.H [A1]                 ; 0912 ↑С(А)
    RET                       ; 0913 ВВ

; observed · Decrement BD:A7 with borrow, fetch [A7] into A5 and restore page zero
; Traced | reads $1F,$2D | writes $1F,$2D
previous_program_byte:
    ADD cursor_offset         ; 0914 +А
    SUBK.ST 1                 ; 0915 −К↑
    BW2 read_program_byte_at_cursor ; 0916 УП2
    ADD cursor_page           ; 0918 +В
    SUBK.ST 1                 ; 0919 −К↑

; observed · Read BD:A7 into A5 and restore page zero
read_program_byte_at_cursor:
    ADD cursor_page           ; 091A +В
    PAGE                      ; 091B УСМ
    ADD [cursor_offset]       ; 091C +(А)
    ST program_byte           ; 091D ↑А
    PAGE                      ; 091E УСМ
    RET                       ; 091F ВВ

; Traced
program_decimal_store_cell_11:
    CALL decimal_store_cell_11 ; 0920 ПВ

; observed · Start at offset fifteen and assemble two nibbles
load_long_digit_pair:
    CALL begin_long_clear     ; 0922 ПВ
    SUBK 1                    ; 0924 −К
    ADD [$11]                 ; 0925 +Я
    BNW1 .sub_a2              ; 0927 УП0
    ADD [$11]                 ; 0929 +Я
    ST.H [A0]                 ; 092B ↑С(А)
    ADD.H A2                  ; 092C +СА
    ST.L [A0]                 ; 092D ↑М(А)
    ADD A0                    ; 092E +А
    SUBK.ST 1                 ; 092F −К↑
    ADDK 2                    ; 0930 +К
    JMP .st_b3                ; 0931 БП

.sub_a2:
    SUB A2                    ; 0933 −А
    BW2 .ori_40               ; 0934 УП2
    SUB.H A2                  ; 0936 −СА
    BW1 .st_b3                ; 0937 УП1
    ADDK 1                    ; 0939 +К
    ST B3                     ; 093A ↑В
    ADD A2                    ; 093B +А
    ST [A0]                   ; 093C ↑(А)

.retry_step_digit_group:
    CALL step_digit_group     ; 093D ПВ
    RET                       ; 093F ВВ

.ori_40:
    ORI $40                   ; 0940 ∨

.st_b3:
    ST B3                     ; 0942 ↑В
    ADD.L A2                  ; 0943 +МА
    ST.H [A0]                 ; 0944 ↑С(А)
    ST.L [A0]                 ; 0945 ↑М(А)
    JMP .retry_step_digit_group ; 0946 БП

; Traced | reads $1B,$1D,$35,$36 | writes $1A,$1F,$2D,$5A
program_add_position_low:
    ADD [position_low]        ; 0948 +Я
    ST A7                     ; 094A ↑А
    ADD A3                    ; 094B +А
    ST [$5A]                  ; 094C ↑Я
    ADD [position_page]       ; 094E +Я
    ST BD                     ; 0950 ↑В
    CALL previous_program_byte ; 0951 ПВ
    ADD A5                    ; 0953 +А
    ST A2                     ; 0954 ↑А
    ADD.H A5                  ; 0955 +СА
    ADDI $0B                  ; 0956 +С
    BW1 begin_load_a5_into_a2 ; 0958 УП1
    ADD.H A5                  ; 095A +СА
    DISPATCH $09              ; 095B ПК
    .byte lo(emit_token_and_restore_a3) ; 095D dispatch offset
    .byte lo(classify_zero_low_digit) ; 095E dispatch offset
    .byte lo(begin_load_a5_into_a2) ; 095F dispatch offset
    .byte $EF, $78            ; 0960 unclassified

; Traced | reads $5A | writes $1B
; Dispatch $095B index $00
emit_token_and_restore_a3:
    CALL process_table_character_with_a5 ; 0962 ПВ
    JMP load_cell_5a_into_a3  ; 0964 БП

; Traced | reads $1D,$5A | writes $1B
; Dispatch $095B index $01
classify_zero_low_digit:
    SUB.L A5                  ; 0966 −МА
    BNW1 begin_load_a5_into_a2 ; 0967 УП0
    ADD A5                    ; 0969 +А ?
    CALL process_table_character ; 096A ПВ ?
    ADDK 2                    ; 096C +К ?
    ST.L A3                   ; 096D ↑МА ?

.repeat:
    CALL process_previous_preserving_a1 ; 096E ПВ ?
    ADD.L A3                  ; 0970 +МА ?
    SUBK.ST 1                 ; 0971 −К↑ ?
    BNW1 .addi_2b             ; 0972 УП0 ?
    CALL process_code_1e      ; 0974 ПВ ?
    JMP .repeat               ; 0976 БП ?
    .byte $95, $F2, $95, $D3, $13, $5C, $93, $30 ; 0978 unclassified
    .byte $09, $90, $96, $9C, $AB, $C6, $CA, $DB ; 0980 unclassified
    .byte $8C, $8C, $8C, $EF, $B1, $5C, $2F, $E5 ; 0988 unclassified
    .byte $00, $F9, $23, $43, $04, $CE, $00, $F9 ; 0990 unclassified
    .byte $13, $57, $2F, $E1, $23, $2F, $F5, $08 ; 0998 unclassified
    .byte $24, $03, $7C, $0D, $6A, $03, $7C, $13 ; 09A0 unclassified
    .byte $57, $2F, $B8, $13, $57, $03, $7C, $0D ; 09A8 unclassified
    .byte $6A, $03, $7C, $23, $2F, $F5, $08, $24 ; 09B0 unclassified
    .byte $03, $7C, $0D, $6A, $03, $7C, $3F, $3F ; 09B8 unclassified
    .byte $3F, $3F, $0D, $6A, $2F, $E1, $01, $FC ; 09C0 unclassified
    .byte $2F, $E1, $01, $FC, $03, $7C, $09, $14 ; 09C8 unclassified
    .byte $75, $2C, $D7, $0D, $6A, $2F, $E1, $13 ; 09D0 unclassified
    .byte $57, $2F, $E1, $0D, $6A, $03, $7C, $13 ; 09D8 unclassified
    .byte $57                 ; 09E0 unclassified

.addi_2b:
    ADDI $2B                  ; 09E1 +С ?
    CALL process_editor_byte  ; 09E3 ПВ ?

load_cell_5a_into_a3:
    ADD [$5A]                 ; 09E5 +Я
    ST A3                     ; 09E7 ↑А

; Traced | writes $1D
load_1f_into_a5:
    ADDI $1F                  ; 09E8 +С
    ST A5                     ; 09EA ↑А
    PAGE                      ; 09EB УСМ
    CALL check_editor_space   ; 09EC ПВ
    RET                       ; 09EE ВВ

; Traced | reads 5 addresses | writes $1B
begin_load_a5_into_a2:
    CALL load_a5_into_a2      ; 09EF ПВ
    ADD [$38]                 ; 09F1 +Я
    SUB BD                    ; 09F3 −В
    SUBK 1                    ; 09F4 −К
    BW2 .previous_program_byte ; 09F5 УП2
    ADD [$37]                 ; 09F7 +Я
    SUB A7                    ; 09F9 −А
    BW2 load_cell_5a_into_a3  ; 09FA УП2

.previous_program_byte:
    CALL previous_program_byte ; 09FC ПВ
    JMP begin_load_a5_into_a2 ; 09FE БП

.org $0A00

; observed · Select page one and write A5 through A1
write_editor_byte:
    ADDK 1                    ; 0A00 +К
    PAGE                      ; 0A01 УСМ
    ADD A5                    ; 0A02 +А
    ST [A1]                   ; 0A03 ↑(А)
    RET                       ; 0A04 ВВ

; observed · Select page one and read through A1 into A5
read_editor_byte:
    ADDK 1                    ; 0A05 +К
    PAGE                      ; 0A06 УСМ
    ADD [A1]                  ; 0A07 +(А)
    ST A5                     ; 0A08 ↑А
    RET                       ; 0A09 ВВ

; observed · Save B4 at $30 and load it from $57
save_b4_load_editor_value:
    ADD B4                    ; 0A0A +В
    ST [$30]                  ; 0A0B ↑Я
    ADD [$57]                 ; 0A0D +Я
    ST B4                     ; 0A0F ↑В
    RET                       ; 0A10 ВВ

; observed · Save B4 at $57 and restore it from $30
save_editor_value_restore_b4:
    ADD B4                    ; 0A11 +В
    ST [$57]                  ; 0A12 ↑Я
    ADD [$30]                 ; 0A14 +Я
    ST B4                     ; 0A16 ↑В
    RET                       ; 0A17 ВВ

; observed · Check the bound at $53 before decrementing A1
move_editor_index_back:
    ADD [$53]                 ; 0A18 +Я
    SUB A1                    ; 0A1A −А
    SUBK 1                    ; 0A1B −К
    BW2 .add_b5               ; 0A1C УП2
    RET                       ; 0A1E ВВ ?

.add_b5:
    ADD B5                    ; 0A1F +В
    ST [$31]                  ; 0A20 ↑Я
    ADD A1                    ; 0A22 +А
    SUBK.ST 1                 ; 0A23 −К↑
    ADDK 1                    ; 0A24 +К
    ST B5                     ; 0A25 ↑В
    CALL test_b5_w2           ; 0A26 ПВ
    ADD [$31]                 ; 0A28 +Я
    ST B5                     ; 0A2A ↑В
    RET                       ; 0A2B ВВ

; observed · Check the bound at $52 before incrementing A1
move_editor_index_forward:
    ADD [$52]                 ; 0A2C +Я
    SUB A1                    ; 0A2E −А
    SUBK 1                    ; 0A2F −К
    BW2 .add_b5               ; 0A30 УП2
    RET                       ; 0A32 ВВ

.add_b5:
    ADD B5                    ; 0A33 +В
    ST [$31]                  ; 0A34 ↑Я
    ADD A1                    ; 0A36 +А
    ADDK.ST 1                 ; 0A37 +К↑
    ADDK 1                    ; 0A38 +К
    ST B5                     ; 0A39 ↑В
    CALL decimal_test_b5      ; 0A3A ПВ
    ADD [$31]                 ; 0A3C +Я
    ST B5                     ; 0A3E ↑В
    RET                       ; 0A3F ВВ

; observed · Count down B0 while moving backward
repeat_backward_move:
    SUB B0                    ; 0A40 −В
    BW2 .done                 ; 0A41 УП2
    CALL move_editor_index_back ; 0A43 ПВ
    ADD B0                    ; 0A45 +В
    SUBK.ST 1                 ; 0A46 −К↑
    JMP repeat_backward_move  ; 0A47 БП

.done:
    RET                       ; 0A49 ВВ

; observed · Count down B0 while moving forward
repeat_forward_move:
    SUB B0                    ; 0A4A −В
    BW2 .done                 ; 0A4B УП2
    CALL move_editor_index_forward ; 0A4D ПВ
    ADD B0                    ; 0A4F +В
    SUBK.ST 1                 ; 0A50 −К↑
    JMP repeat_forward_move   ; 0A51 БП

.done:
    RET                       ; 0A53 ВВ

; Traced | reads $19,$22 | writes $25
subtract_b2_from_a1:
    ADD A1                    ; 0A54 +А
    SUB B2                    ; 0A55 −В
    ST B5                     ; 0A56 ↑В
    BW2 .resume_test_b5_w2    ; 0A57 УП2

.subtract_1_from_cell_45:
    CALL subtract_1_from_cell_45 ; 0A59 ПВ
    RET                       ; 0A5B ВВ

.resume_test_b5_w2:
    CALL test_b5_w2           ; 0A5C ПВ
    JMP .subtract_1_from_cell_45 ; 0A5E БП

; Traced | reads $1A,$1D
process_table_character_with_a5:
    ADD A5                    ; 0A60 +А
    CALL process_table_character ; 0A61 ПВ
    ADD A2                    ; 0A63 +А
    ADDI $4C                  ; 0A64 +С
    CALL process_table_character ; 0A66 ПВ
    ADD.L A2                  ; 0A68 +МА
    ADDI $0A                  ; 0A69 +С
    BW1 resume_add_l_a2       ; 0A6B УП1
    ADDI $2A                  ; 0A6D +С
    CALL process_editor_byte  ; 0A6F ПВ
    ADD.L A2                  ; 0A71 +МА
    DISPATCH $0A              ; 0A72 ПК
    .byte $7A, $7A            ; 0A74 unclassified
    .byte lo(decode_token_parity) ; 0A76 dispatch offset
    .byte $7A, $7A, $AC, $09, $14, $B5, $25, $33 ; 0A77 unclassified
    .byte $A5, $69, $2D, $8F, $B5, $20, $1C, $2C ; 0A7F unclassified
    .byte $8C, $03, $7C, $2F, $E4, $31, $03, $D0 ; 0A87 unclassified
    .byte $03, $7C, $31, $03, $DE, $2D, $A4, $92 ; 0A8F unclassified
    .byte $20, $03, $2D, $A4, $A5, $69, $2C, $E4 ; 0A97 unclassified
    .byte $08, $24, $13, $57, $3B, $08, $24, $03 ; 0A9F unclassified
    .byte $7C, $0D, $6A, $2F, $E4 ; 0AA7 unclassified

; Traced | reads $1B,$1D | writes $1B,$1D
; Dispatch $0A72 index $02
decode_token_parity:
    CALL previous_program_byte ; 0AAC ПВ
    ADD.L A5                  ; 0AAE +МА
    ST.L A3                   ; 0AAF ↑МА
    ADD.L A3                  ; 0AB0 +МА
    ANDI $01                  ; 0AB1 ∧
    BW1 .begin_process_code_1e ; 0AB3 УП1
    CALL process_previous_preserving_a1 ; 0AB5 ПВ

.begin_process_code_1e:
    CALL process_code_1e      ; 0AB7 ПВ
    ADD.L A3                  ; 0AB9 +МА
    ANDI $02                  ; 0ABA ∧
    BW1 .resume_process_code_1e ; 0ABC УП1
    CALL previous_program_byte_then_add_l_a5 ; 0ABE ПВ ?

.resume_process_code_1e:
    CALL process_code_1e      ; 0AC0 ПВ
    ADD.L A3                  ; 0AC2 +МА
    ANDI $04                  ; 0AC3 ∧
    BW1 .process_code_1e      ; 0AC5 УП1
    CALL previous_program_byte_then_add_l_a5 ; 0AC7 ПВ

.process_code_1e:
    CALL process_code_1e      ; 0AC9 ПВ
    ADDI $2F                  ; 0ACB +С
    ST A5                     ; 0ACD ↑А
    CALL load_a5_into_a2      ; 0ACE ПВ
    CALL process_code_1e      ; 0AD0 ПВ
    CALL process_previous_preserving_a1 ; 0AD2 ПВ
    JMP resume_addi_2b        ; 0AD4 БП

resume_add_l_a2:
    ADD.L A2                  ; 0AD6 +МА
    ADDI $06                  ; 0AD7 +С
    BW1 .addi_2a              ; 0AD9 УП1
    CALL program_add_low_a2   ; 0ADB ПВ
    RET                       ; 0ADD ВВ

.addi_2a:
    ADDI $2A                  ; 0ADE +С ?
    CALL process_editor_byte  ; 0AE0 ПВ ?
    CALL fetch_previous_into_a2 ; 0AE2 ПВ ?

resume_addi_2b:
    ADDI $2B                  ; 0AE4 +С
    CALL process_editor_byte  ; 0AE6 ПВ
    RET                       ; 0AE8 ВВ

; Traced | reads 5 addresses | writes 6463 addresses
; observed · Compare A2:A1 against BF:A0 and write A5 while moving down
fill_backwards:
    ADD A0                    ; 0AE9 +А
    SUB A1                    ; 0AEA −А
    BW2 .add_bf               ; 0AEB УП2
    JMP .retreat              ; 0AED БП

.add_bf:
    ADD BF                    ; 0AEF +В
    SUB A2                    ; 0AF0 −А
    BW2 .done                 ; 0AF1 УП2

.retreat:
    ADD A1                    ; 0AF3 +А
    SUBK.ST 1                 ; 0AF4 −К↑
    BW2 .write_byte           ; 0AF5 УП2
    ADD A2                    ; 0AF7 +А
    SUBK.ST 1                 ; 0AF8 −К↑

.write_byte:
    ADD A2                    ; 0AF9 +А
    PAGE                      ; 0AFA УСМ
    ADD A5                    ; 0AFB +А
    ST [A1]                   ; 0AFC ↑(А)
    JMP fill_backwards        ; 0AFD БП

.done:
    RET                       ; 0AFF ВВ

.org $0B00

; Traced
program_editor_add_high_a5:
    CALL editor_add_high_a5   ; 0B00 ПВ
    BW2 load_88_into_bf       ; 0B02 УП2
    CALL program_decimal_store_cell_11 ; 0B04 ПВ
    RET                       ; 0B06 ВВ

; Traced | writes $2F
load_88_into_bf:
    ADDI $88                  ; 0B07 +С
    ST BF                     ; 0B09 ↑В
    CALL arithmetic_store_b5  ; 0B0A ПВ
    RET                       ; 0B0C ВВ

; Traced | reads $1A
program_add_low_a2:
    ADD.L A2                  ; 0B0D +МА
    ADDI $FA                  ; 0B0E +С
    DISPATCH $0B              ; 0B10 ПК
    .byte lo(process_token_preserving_a1) ; 0B12 dispatch offset
    .byte lo(invoke_retreat_cursor_two) ; 0B13 dispatch offset
    .byte lo(fetch_previous_into_a2_into_cell_34) ; 0B14 dispatch offset
    .byte lo(test_token_class) ; 0B15 dispatch offset

; Traced
; Dispatch $0B10 index $00
process_token_preserving_a1:
    CALL process_previous_preserving_a1 ; 0B16 ПВ
    RET                       ; 0B18 ВВ

; Traced | reads $1D,$33,$34 | writes $33,$34
fetch_previous_into_a2_into_cell_34:
    CALL fetch_previous_into_a2 ; 0B19 ПВ

.st_cell_34:
    ST [$34]                  ; 0B1B ↑Я
    CALL process_code_1e      ; 0B1D ПВ
    CALL previous_program_byte ; 0B1F ПВ
    ADD A5                    ; 0B21 +А
    ST [$33]                  ; 0B22 ↑Я

.repeat:
    CALL fetch_previous_into_a2 ; 0B24 ПВ
    ADD [$33]                 ; 0B26 +Я
    SUBK.ST 1                 ; 0B28 −К↑
    ADD [$33]                 ; 0B29 +Я
    SUBK 1                    ; 0B2B −К
    BW2 .repeat               ; 0B2C УП2
    ADD [$34]                 ; 0B2E +Я
    SUBK 1                    ; 0B30 −К
    BW2 .call                 ; 0B31 УП2
    ADDK 1                    ; 0B33 +К
    JMP .st_cell_34           ; 0B34 БП

.call:
    CALL retreat_cursor_two   ; 0B36 ПВ
    PAGE                      ; 0B38 УСМ
    PAGE                      ; 0B39 УСМ

process_editor_byte_with_2b:
    ADDI $2B                  ; 0B3A +С
    CALL process_editor_byte  ; 0B3C ПВ
    RET                       ; 0B3E ВВ

; Traced | reads $1A,$1D | writes $1A,$1D
; Dispatch $0B10 index $03
test_token_class:
    CALL previous_program_byte ; 0B3F ПВ
    SUB.H A5                  ; 0B41 −СА
    ADDK 1                    ; 0B42 +К
    BW1 .compare_a5_with_1c   ; 0B43 УП1

.retry_load_a5_into_a2:
    CALL load_a5_into_a2      ; 0B45 ПВ
    CALL previous_program_byte ; 0B47 ПВ
    ADD A5                    ; 0B49 +А
    XORI $1D                  ; 0B4A ДС
    BNW1 .add_a5              ; 0B4C УП0
    CALL load_a5_into_a2      ; 0B4E ПВ ?
    ST.L A3                   ; 0B50 ↑МА ?

.retry_previous_program_byte:
    CALL previous_program_byte ; 0B51 ПВ ?
    ADD A5                    ; 0B53 +А ?
    XORI $1C                  ; 0B54 ДС ?
    BW1 .begin_arithmetic_add_1 ; 0B56 УП1 ?
    ADD.L A3                  ; 0B58 +МА ?
    ADDK.ST 1                 ; 0B59 +К↑ ?
    JMP .retry_previous_program_byte ; 0B5A БП ?

.begin_arithmetic_add_1:
    CALL arithmetic_add_1     ; 0B5C ПВ ?
    ADD.L A3                  ; 0B5E +МА ?
    SUBK 3                    ; 0B5F −К ?
    BW1 .resume_next_program_position ; 0B60 УП1 ?
    ADD.L A3                  ; 0B62 +МА ?
    SUBK 2                    ; 0B63 −К ?
    BW1 .retry_fetch_previous_into_a2 ; 0B64 УП1 ?
    CALL bias_cursor_by_minus_one ; 0B66 ПВ ?
    CALL previous_program_byte ; 0B68 ПВ ?
    ADD A5                    ; 0B6A +А ?
    XORI $32                  ; 0B6B ДС ?
    BNW1 .begin_next_program_position ; 0B6D УП0 ?
    ADD A5                    ; 0B6F +А ?
    CALL process_table_character ; 0B70 ПВ ?
    JMP .begin_previous_program_byte ; 0B72 БП ?

.retry_fetch_previous_into_a2:
    CALL fetch_previous_into_a2 ; 0B74 ПВ ?
    CALL process_previous_preserving_a1 ; 0B76 ПВ ?
    JMP .begin_previous_program_byte ; 0B78 БП ?

.begin_next_program_position:
    CALL next_program_position ; 0B7A ПВ ?
    CALL process_previous_preserving_a1 ; 0B7C ПВ ?
    JMP .begin_previous_program_byte ; 0B7E БП ?

.resume_next_program_position:
    CALL next_program_position ; 0B80 ПВ ?
    CALL process_previous_preserving_a1 ; 0B82 ПВ ?
    JMP .retry_fetch_previous_into_a2 ; 0B84 БП ?

.begin_previous_program_byte:
    CALL previous_program_byte ; 0B86 ПВ ?
    CALL load_a5_into_a2      ; 0B88 ПВ ?
    CALL previous_program_byte ; 0B8A ПВ ?

.add_a5:
    ADD A5                    ; 0B8C +А
    ST A2                     ; 0B8D ↑А
    CALL process_code_1e      ; 0B8E ПВ
    ADD A2                    ; 0B90 +А
    ST A5                     ; 0B91 ↑А

.compare_a5_with_1c:
    ADD A5                    ; 0B92 +А
    XORI $1C                  ; 0B93 ДС
    BW1 .jmp                  ; 0B95 УП1
    ADD A5                    ; 0B97 +А
    XORI $16                  ; 0B98 ДС
    BNW1 .retry_load_a5_into_a2 ; 0B9A УП0
    CALL process_code_1e      ; 0B9C ПВ

.jmp:
    JMP process_editor_byte_with_2b ; 0B9E БП

; Traced
invoke_retreat_cursor_two:
    CALL retreat_cursor_two   ; 0BA0 ПВ
    RET                       ; 0BA2 ВВ

; Traced | reads 6 addresses | writes $18,$19,$1A
sum_a1_and_b5:
    ADD A1                    ; 0BA3 +А
    ADD B5                    ; 0BA4 +В
    ST A1                     ; 0BA5 ↑А
    BW2 .add_a2               ; 0BA6 УП2
    JMP .add_cell_47          ; 0BA8 БП

.add_a2:
    ADD A2                    ; 0BAA +А
    ADDK.ST 1                 ; 0BAB +К↑

.add_cell_47:
    ADD [$47]                 ; 0BAC +Я
    SUB A2                    ; 0BAE −А
    SUBK 1                    ; 0BAF −К
    BW2 .add_a0               ; 0BB0 УП2
    ADD [$46]                 ; 0BB2 +Я
    SUB A1                    ; 0BB4 −А
    BW2 .add_a0               ; 0BB5 УП2
    CALL report_workspace_overflow ; 0BB7 ПВ

.add_a0:
    ADD A0                    ; 0BB9 +А
    SUBK.ST 1                 ; 0BBA −К↑
    BW2 sum_a1_and_b5         ; 0BBB УП2
    RET                       ; 0BBD ВВ

; Traced
subtract_5_via_ladder:
    SUBK 1                    ; 0BBE −К

; Traced
subtract_4_via_ladder:
    SUBK 1                    ; 0BBF −К

; observed · Enter the cursor offset ladder three steps before the sum
retreat_cursor_three:
    SUBK 1                    ; 0BC0 −К

; observed · Enter the cursor offset ladder two steps before the sum
retreat_cursor_two:
    SUBK 1                    ; 0BC1 −К

; observed · Subtract one from ACC before adding to the cursor
bias_cursor_by_minus_one:
    SUBK 1                    ; 0BC2 −К

; observed · Add ACC to A7 and propagate borrow into BD
adjust_cursor_offset:
    ADD cursor_offset         ; 0BC3 +А
    ST cursor_offset          ; 0BC4 ↑А
    BW2 .done                 ; 0BC5 УП2
    ADD cursor_page           ; 0BC7 +В
    SUBK.ST 1                 ; 0BC8 −К↑

.done:
    RET                       ; 0BC9 ВВ
    .byte $16, $DC            ; 0BCA unclassified

; Traced
begin_copy_b3_and_reset_index:
    CALL copy_b3_and_reset_index ; 0BCC ПВ
    CALL initialize_long_digits ; 0BCE ПВ
    CALL decimal_add_b2       ; 0BD0 ПВ

; Traced | reads $19,$23 | writes $19,$23
mask_b3_with_3f:
    ADD B3                    ; 0BD2 +В
    ANDI $3F                  ; 0BD3 ∧
    ST B3                     ; 0BD5 ↑В
    ADD B3                    ; 0BD6 +В
    SUBK 3                    ; 0BD7 −К
    BW2 reject_byte_operand_range ; 0BD8 УП2
    ADD A1                    ; 0BDA +А
    SUBK.ST 1                 ; 0BDB −К↑
    ADD B3                    ; 0BDC +В
    DISPATCH $0B              ; 0BDD ПК
    .byte lo(copy_via_a1_high_to_a1) ; 0BDF dispatch offset
    .byte lo(load_via_a1_into_a1)  ; 0BE0 dispatch offset
    .byte lo(copy_via_a1_high_to_cell_07) ; 0BE1 dispatch offset

; Traced | reads $0F,$19 | writes $19
copy_via_a1_high_to_a1:
    ADD.H [A1]                ; 0BE2 +С(А)
    ST A1                     ; 0BE3 ↑А
    RET                       ; 0BE4 ВВ

; Traced | reads $0F,$19 | writes $19
load_via_a1_into_a1:
    ADD [A1]                  ; 0BE5 +(А)
    ST A1                     ; 0BE6 ↑А
    CALL arithmetic_subtract_high_a1 ; 0BE7 ПВ
    RET                       ; 0BE9 ВВ

; Traced | reads 5 addresses | writes $06,$07,$19
copy_via_a1_high_to_cell_07:
    ADD.H [A1]                ; 0BEA +С(А)
    ST [$07]                  ; 0BEB ↑Я
    ADD.L [A1]                ; 0BED +М(А)
    ST [$06]                  ; 0BEE ↑Я
    ADD A1                    ; 0BF0 +А
    SUBK.ST 1                 ; 0BF1 −К↑
    ADD.H [A1]                ; 0BF2 +С(А)
    ST.L A1                   ; 0BF3 ↑МА
    ADD [$06]                 ; 0BF4 +Я
    ST.H A1                   ; 0BF6 ↑СА
    CALL arithmetic_subtract_high_a1 ; 0BF7 ПВ
    CALL compare_cell_07_with_3 ; 0BF9 ПВ
    ADD B5                    ; 0BFB +В
    ST A1                     ; 0BFC ↑А
    RET                       ; 0BFD ВВ

reject_byte_operand_range:
    CALL report_byte_operand_range ; 0BFE ПВ ?

.org $0C00

; Traced | writes $1F,$52,$53
add_1_into_cell_53:
    ADDK 1                    ; 0C00 +К
    ST [$53]                  ; 0C01 ↑Я
    ADDK 1                    ; 0C03 +К
    ST A7                     ; 0C04 ↑А
    SUBK 1                    ; 0C05 −К
    ST [$52]                  ; 0C06 ↑Я
    CALL fill_editor_with_spaces ; 0C08 ПВ
    CALL load_b0_into_saved_start ; 0C0A ПВ

; Traced | reads 6 addresses | writes $1D
load_expression_cell_into_a5:
    ADD [$60]                 ; 0C0C +Я
    ST A5                     ; 0C0E ↑А
    ADD [$7E]                 ; 0C0F +Я
    SUB A5                    ; 0C11 −А
    SUBK 1                    ; 0C12 −К
    BW2 st_cell_6b            ; 0C13 УП2
    CALL exchange_keyboard_status ; 0C15 ПВ
    CALL save_b4_load_editor_value ; 0C17 ПВ
    CALL classify_editor_byte ; 0C19 ПВ
    CALL save_editor_value_restore_b4 ; 0C1B ПВ

add_h_a5:
    ADD.H A5                  ; 0C1D +СА
    ANDI $0E                  ; 0C1E ∧
    BW1 sub_a5                ; 0C20 УП1
    ADD [$53]                 ; 0C22 +Я
    SUB A1                    ; 0C24 −А
    SUBK 1                    ; 0C25 −К
    BW2 .begin_test_a7_w2     ; 0C26 УП2
    JMP load_expression_cell_into_a5 ; 0C28 БП ?

.begin_test_a7_w2:
    CALL test_a7_w2           ; 0C2A ПВ
    CALL emit_character       ; 0C2C ПВ

; observed · Test B5 after emitting a character
test_remaining_characters:
    SUB B5                    ; 0C2E −В
    BW2 load_expression_cell_into_a5 ; 0C2F УП2
    CALL save_b4_load_editor_value ; 0C31 ПВ
    CALL next_key_expansion_char ; 0C33 ПВ
    CALL save_editor_value_restore_b4 ; 0C35 ПВ
    JMP add_h_a5              ; 0C37 БП

st_cell_6b:
    ST [$6B]                  ; 0C39 ↑Я ?
    SUBK 1                    ; 0C3B −К ?
    ST A7                     ; 0C3C ↑А ?
    ADDK 1                    ; 0C3D +К ?
    ST BD                     ; 0C3E ↑В ?
    ADDK 1                    ; 0C3F +К ?
    ST B3                     ; 0C40 ↑В ?
    ADD [$53]                 ; 0C41 +Я ?
    ST A2                     ; 0C43 ↑А ?
    BANK                      ; 0C44 УСП ?
    CALL save_a0_then_add_expression_cell ; 0C45 ПВ ?
    CALL add_a7_into_b2       ; 0C47 ПВ ?
    SUBK 1                    ; 0C49 −К ?
    ST A1                     ; 0C4A ↑А ?
    CALL read_editor_byte     ; 0C4B ПВ ?
    ADD A5                    ; 0C4D +А ?
    XORI $3F                  ; 0C4E ДС ?
    BW1 .call                 ; 0C50 УП1 ?
    RET                       ; 0C52 ВВ ?

.call:
    CALL prepare_editor_index ; 0C53 ПВ ?
    RET                       ; 0C55 ВВ ?

sub_a5:
    SUB A5                    ; 0C56 −А
    BW2 resume_compare_b2_with_a1 ; 0C57 УП2
    ADD.H A5                  ; 0C59 +СА
    ANDI $01                  ; 0C5A ∧
    BW1 .add_a5               ; 0C5C УП1
    ADD.L A5                  ; 0C5E +МА
    SUBK 1                    ; 0C5F −К
    DISPATCH $0C              ; 0C60 ПК
    .byte lo(begin_finish_editor_dispatch) ; 0C62 dispatch offset
    .byte lo(convert_remaining_line_number) ; 0C63 dispatch offset
    .byte $0C, $2E, $0C, $0C, $0C ; 0C64 unclassified
    .byte lo(restore_editor_start_and_prompt) ; 0C69 dispatch offset
    .byte $0C                 ; 0C6A unclassified
    .byte lo(check_deletion_span) ; 0C6B dispatch offset
    .byte $0C, $0C, $0C, $0C  ; 0C6C unclassified
    .byte lo(begin_subtract_b2_from_a1) ; 0C70 dispatch offset

.add_a5:
    ADD A5                    ; 0C71 +А
    ADDI $F8                  ; 0C72 +С
    DISPATCH $0C              ; 0C74 ПК
    .byte lo(program_move_editor_index_forward) ; 0C76 dispatch offset
    .byte lo(program_move_editor_index_back) ; 0C77 dispatch offset
    .byte lo(move_editor_text_backward) ; 0C78 dispatch offset
    .byte lo(load_cell_45_into_b0) ; 0C79 dispatch offset
    .byte lo(move_editor_text_forward) ; 0C7A dispatch offset
    .byte $97                 ; 0C7B unclassified

; Traced | reads $19,$1D,$25,$53
program_move_editor_index_forward:
    CALL move_editor_index_forward ; 0C7C ПВ
    JMP test_remaining_characters ; 0C7E БП

; Traced | reads $19,$1D,$25,$53
program_move_editor_index_back:
    CALL move_editor_index_back ; 0C80 ПВ
    JMP test_remaining_characters ; 0C82 БП

; Traced | reads 5 addresses | writes $20
; Dispatch $0C74 index $02
move_editor_text_backward:
    ADD [$45]                 ; 0C84 +Я
    ST B0                     ; 0C86 ↑В
    CALL repeat_backward_move ; 0C87 ПВ
    JMP test_remaining_characters ; 0C89 БП

; Traced | reads 5 addresses | writes $20
load_cell_45_into_b0:
    ADD [$45]                 ; 0C8B +Я
    ST B0                     ; 0C8D ↑В

repeat_repeat_forward_move:
    CALL repeat_forward_move  ; 0C8E ПВ
    JMP test_remaining_characters ; 0C90 БП

; Traced | reads $19,$1D,$25,$53 | writes $20
; Dispatch $0C74 index $04
move_editor_text_forward:
    SUBK 1                    ; 0C92 −К
    SUB A1                    ; 0C93 −А
    ST B0                     ; 0C94 ↑В
    JMP repeat_repeat_forward_move ; 0C95 БП
    .byte $24, $45, $68, $44, $C0, $2F, $8E ; 0C97 unclassified

; Traced
; Dispatch $0C60 index $07
restore_editor_start_and_prompt:
    CALL subtract_b2_from_a1  ; 0C9E ПВ
    CALL load_saved_start_into_b0 ; 0CA0 ПВ
    CALL enter_prompt         ; 0CA2 ПВ

; Traced | reads 6 addresses | writes $19,$24,$52
; Dispatch $0C60 index $01
convert_remaining_line_number:
    ADD B2                    ; 0CA4 +В
    ADDK 1                    ; 0CA5 +К
    SUBK 1                    ; 0CA6 −К
    BW2 test_remaining_characters ; 0CA7 УП2
    CALL convert_line_number  ; 0CA9 ПВ
    CALL store_adjusted_cell_45_in_b4_into_a1 ; 0CAB ПВ
    ADD B4                    ; 0CAD +В
    SUBK.ST 1                 ; 0CAE −К↑
    ADD B2                    ; 0CAF +В
    ST [$52]                  ; 0CB0 ↑Я
    ADD B2                    ; 0CB2 +В
    ST A1                     ; 0CB3 ↑А
    JMP test_remaining_characters ; 0CB4 БП

; Traced | reads 6 addresses | writes $19,$21,$22
; Dispatch $0C60 index $09
check_deletion_span:
    ADD B2                    ; 0CB6 +В
    SUB A1                    ; 0CB7 −А
    BW2 test_remaining_characters ; 0CB8 УП2
    CALL invoke_count_delete  ; 0CBA ПВ

.sub_b1:
    SUB B1                    ; 0CBC −В
    BW2 .begin_repeat_forward_move ; 0CBD УП2
    ADD A1                    ; 0CBF +А
    SUBK.ST 1                 ; 0CC0 −К↑
    CALL read_editor_byte     ; 0CC1 ПВ
    ADD A1                    ; 0CC3 +А
    ADDK.ST 1                 ; 0CC4 +К↑
    CALL write_editor_byte    ; 0CC5 ПВ
    CALL emit_character       ; 0CC7 ПВ
    ADD A1                    ; 0CC9 +А
    SUBK.ST 1                 ; 0CCA −К↑
    ADD B1                    ; 0CCB +В
    SUBK.ST 1                 ; 0CCC −К↑
    JMP .sub_b1               ; 0CCD БП

.begin_repeat_forward_move:
    CALL repeat_forward_move  ; 0CCF ПВ
    ADD B2                    ; 0CD1 +В
    ADDK.ST 1                 ; 0CD2 +К↑
    JMP test_remaining_characters ; 0CD3 БП

resume_compare_b2_with_a1:
    CALL compare_b2_with_a1   ; 0CD5 ПВ
    JMP test_remaining_characters ; 0CD7 БП

; Static candidate
begin_load_b0_into_saved_start:
    CALL load_b0_into_saved_start ; 0CD9 ПВ ?
    ADD A1                    ; 0CDB +А ?
    SUB B2                    ; 0CDC −В ?
    ST B0                     ; 0CDD ↑В ?
    ADDK 1                    ; 0CDE +К ?
    ST A7                     ; 0CDF ↑А ?
    CALL store_adjusted_cell_45_in_b4_into_a1 ; 0CE0 ПВ ?
    CALL repeat_forward_move  ; 0CE2 ПВ ?
    JMP load_expression_cell_into_a5 ; 0CE4 БП ?

; Traced
begin_finish_editor_dispatch:
    CALL finish_editor_dispatch ; 0CE6 ПВ
    CALL enter_prompt         ; 0CE8 ПВ

; Traced | reads $22 | writes $19,$1D
begin_subtract_b2_from_a1:
    CALL subtract_b2_from_a1  ; 0CEA ПВ
    ADDI $1F                  ; 0CEC +С
    ST A5                     ; 0CEE ↑А
    ADD B2                    ; 0CEF +В
    ST A1                     ; 0CF0 ↑А
    CALL write_editor_byte    ; 0CF1 ПВ
    CALL load_saved_start_into_b0 ; 0CF3 ПВ
    RET                       ; 0CF5 ВВ

; observed · Compare A7 with B2 and record the result in BF
compare_cursor_offset:
    ADD A7                    ; 0CF6 +А
    SUB B2                    ; 0CF7 −В
    SUBK 1                    ; 0CF8 −К
    BW2 .st_bf                ; 0CF9 УП2
    SUBK 1                    ; 0CFB −К

.st_bf:
    ST BF                     ; 0CFC ↑В
    RET                       ; 0CFD ВВ
    .byte $00, $00            ; 0CFE unclassified

.org $0D00

; Traced | reads $19,$21,$22 | writes 5 addresses
compare_b2_with_a1:
    ADD B2                    ; 0D00 +В
    SUB A1                    ; 0D01 −А
    BW2 .done                 ; 0D02 УП2
    CALL editor_add_a1        ; 0D04 ПВ
    CALL repeat_backward_move ; 0D06 ПВ
    ADD A1                    ; 0D08 +А
    ADDK.ST 1                 ; 0D09 +К↑

.sub_b1:
    SUB B1                    ; 0D0A −В
    BW2 .add_a1               ; 0D0B УП2
    CALL read_editor_byte     ; 0D0D ПВ
    ADD A1                    ; 0D0F +А
    SUBK.ST 1                 ; 0D10 −К↑
    CALL write_editor_byte    ; 0D11 ПВ
    CALL emit_character       ; 0D13 ПВ
    ADD A1                    ; 0D15 +А
    ADDK.ST 2                 ; 0D16 +К↑
    ADDK 2                    ; 0D17 +К
    ST B5                     ; 0D18 ↑В
    CALL decimal_test_b5      ; 0D19 ПВ
    ADD B1                    ; 0D1B +В
    SUBK.ST 1                 ; 0D1C −К↑
    JMP .sub_b1               ; 0D1D БП

.add_a1:
    ADD A1                    ; 0D1F +А
    SUBK.ST 1                 ; 0D20 −К↑
    ADDI $20                  ; 0D21 +С
    ST A5                     ; 0D23 ↑А
    CALL write_editor_byte    ; 0D24 ПВ
    CALL emit_character       ; 0D26 ПВ
    ADDK 1                    ; 0D28 +К
    ST B5                     ; 0D29 ↑В
    CALL decimal_test_b5      ; 0D2A ПВ
    ADD B2                    ; 0D2C +В
    SUBK.ST 1                 ; 0D2D −К↑

.done:
    RET                       ; 0D2E ВВ

; Traced | reads $3C,$3D,$58,$59 | writes $2E,$2F,$58,$59
load_cell_3c_into_saved_start:
    ADD [$3C]                 ; 0D2F +Я
    ST [$58]                  ; 0D31 ↑Я
    ADD [$3D]                 ; 0D33 +Я
    ST [$59]                  ; 0D35 ↑Я

.add_saved_start:
    ADD [$58]                 ; 0D37 +Я
    SUBK.ST 1                 ; 0D39 −К↑
    BW2 .addi_16              ; 0D3A УП2
    ADD [$59]                 ; 0D3C +Я
    SUBK.ST 1                 ; 0D3E −К↑
    BW2 .addi_0a              ; 0D3F УП2
    RET                       ; 0D41 ВВ

.addi_16:
    ADDI $16                  ; 0D42 +С
    ST BF                     ; 0D44 ↑В
    ST BE                     ; 0D45 ↑В
    CALL binary_to_packed_decimal ; 0D46 ПВ
    JMP .add_saved_start      ; 0D48 БП

.addi_0a:
    ADDI $0A                  ; 0D4A +С
    ST [$58]                  ; 0D4C ↑Я
    JMP .add_saved_start      ; 0D4E БП

; Traced | reads $1A,$1D | writes $1A
program_add_a2:
    ADD A2                    ; 0D50 +А
    ADDI $2A                  ; 0D51 +С
    CALL process_table_character ; 0D53 ПВ
    CALL previous_program_byte ; 0D55 ПВ
    ADD A5                    ; 0D57 +А
    ST A2                     ; 0D58 ↑А
    ADD.H A5                  ; 0D59 +СА
    XORI $06                  ; 0D5A ДС
    BW1 .invoke_emit_indexed_token ; 0D5C УП1
    CALL begin_mask_a2_with_f8 ; 0D5E ПВ
    RET                       ; 0D60 ВВ

.invoke_emit_indexed_token:
    CALL emit_indexed_token   ; 0D61 ПВ
    RET                       ; 0D63 ВВ

repeat_add_cell_11:
    ADD [$11]                 ; 0D64 +Я ?
    CALL process_table_character_with_20 ; 0D66 ПВ ?
    JMP begin_decimal_add_high_a2 ; 0D68 БП ?

; Traced | reads 5 addresses | writes $19,$33
; observed · Save A1 at $33 while processing the preceding byte
process_previous_preserving_a1:
    CALL previous_program_byte ; 0D6A ПВ
    ADD A1                    ; 0D6C +А
    ST [$33]                  ; 0D6D ↑Я
    ADD A5                    ; 0D6F +А
    ST A1                     ; 0D70 ↑А
    CALL decimal_store_cell_11 ; 0D71 ПВ
    ADD [$33]                 ; 0D73 +Я
    ST A1                     ; 0D75 ↑А
    ADD [$11]                 ; 0D76 +Я
    SUBK 1                    ; 0D78 −К
    BW2 repeat_add_cell_11    ; 0D79 УП2
    SUB.H A2                  ; 0D7B −СА
    BW1 add_l_a2              ; 0D7C УП1

begin_decimal_add_high_a2:
    CALL decimal_add_high_a2  ; 0D7E ПВ

add_l_a2:
    ADD.L A2                  ; 0D80 +МА
    CALL process_table_character_with_20 ; 0D81 ПВ
    RET                       ; 0D83 ВВ

; Traced | reads $29,$3B,$5B,$5C | writes $18,$19,$1A,$2F
load_b9_into_a0:
    ADD B9                    ; 0D84 +В
    ST A0                     ; 0D85 ↑А
    ADD [$3B]                 ; 0D86 +Я
    ST BF                     ; 0D88 ↑В
    ADD [$5C]                 ; 0D89 +Я
    ST A2                     ; 0D8B ↑А
    ADD [$5B]                 ; 0D8C +Я
    ST A1                     ; 0D8E ↑А
    CALL save_a5_then_compare_a0_with_a1 ; 0D8F ПВ
    ADDI $F0                  ; 0D91 +С
    ST A0                     ; 0D93 ↑А
    ST BF                     ; 0D94 ↑В
    ST A1                     ; 0D95 ↑А
    ADDK 1                    ; 0D96 +К
    ST A2                     ; 0D97 ↑А
    CALL save_a5_then_compare_a0_with_a1 ; 0D98 ПВ
    RET                       ; 0D9A ВВ

; Traced | reads 6 addresses | writes $1B,$1C,$1D
load_saved_start_into_a4:
    ADD [$58]                 ; 0D9B +Я
    ST A4                     ; 0D9D ↑А
    ADD [$59]                 ; 0D9E +Я
    ST A5                     ; 0DA0 ↑А
    ADD [line_low]            ; 0DA1 +Я
    SUB A4                    ; 0DA3 −А
    SUBK 1                    ; 0DA4 −К
    BW2 .st_l_a3              ; 0DA5 УП2
    ADD [line_high]           ; 0DA7 +Я
    SUB A5                    ; 0DA9 −А
    SUBK 1                    ; 0DAA −К
    BW2 .st_l_a3              ; 0DAB УП2
    ADDK 1                    ; 0DAD +К

.st_l_a3:
    ST.L A3                   ; 0DAE ↑МА
    RET                       ; 0DAF ВВ

; Traced | reads $1B
begin_save_program_position:
    CALL save_program_position ; 0DB0 ПВ
    CALL increment_line_number ; 0DB2 ПВ
    CALL load_saved_start_into_a4 ; 0DB4 ПВ
    SUB.L A3                  ; 0DB6 −МА
    BW2 begin_load_pending_lines_into_a7 ; 0DB7 УП2
    RET                       ; 0DB9 ВВ

; Traced | reads $3A
begin_load_pending_lines_into_a7:
    CALL load_pending_lines_into_a7 ; 0DBA ПВ
    ADD [$3A]                 ; 0DBC +Я
    SUBK 1                    ; 0DBE −К
    BW2 resume_begin_increment_line_number ; 0DBF УП2
    JMP begin_save_program_position ; 0DC1 БП

; Traced
previous_program_byte_then_add_a7:
    CALL previous_program_byte ; 0DC3 ПВ

; Traced | reads $1D,$1F,$2D | writes $1F,$2D
subtract_a5_from_a7:
    ADD A7                    ; 0DC5 +А
    SUB A5                    ; 0DC6 −А
    ST A7                     ; 0DC7 ↑А
    BW2 .done                 ; 0DC8 УП2
    ADD BD                    ; 0DCA +В
    SUBK.ST 1                 ; 0DCB −К↑

.done:
    RET                       ; 0DCC ВВ

; Traced | reads $19,$1D
program_previous_program_byte:
    CALL previous_program_byte ; 0DCD ПВ
    ADD.H A5                  ; 0DCF +СА
    XORI $06                  ; 0DD0 ДС
    BNW1 .add_a5              ; 0DD2 УП0
    CALL read_reverse_digit_index ; 0DD4 ПВ
    ADD A1                    ; 0DD6 +А
    JMP save_b4_then_subk_1   ; 0DD7 БП

.add_a5:
    ADD A5                    ; 0DD9 +А

; Traced | reads 8 addresses | writes $1A,$23,$24,$25
save_b4_then_subk_1:
    ST B4                     ; 0DDA ↑В
    SUBK 1                    ; 0DDB −К
    ADD [$3F]                 ; 0DDC +Я
    SUB B4                    ; 0DDE −В
    BW2 .add_b9               ; 0DDF УП2
    CALL report_string_index_range ; 0DE1 ПВ ?

.add_b9:
    ADD B9                    ; 0DE3 +В
    ST A2                     ; 0DE4 ↑А
    ADD [$3B]                 ; 0DE5 +Я
    ST B3                     ; 0DE7 ↑В
    ADD [$49]                 ; 0DE8 +Я
    SUBK 1                    ; 0DEA −К
    ST B5                     ; 0DEB ↑В

.subtract_step:
    ADD A2                    ; 0DEC +А
    SUB B4                    ; 0DED −В
    ST A2                     ; 0DEE ↑А
    BW2 .count_down           ; 0DEF УП2
    ADD B3                    ; 0DF1 +В
    SUBK.ST 1                 ; 0DF2 −К↑

.count_down:
    ADD B5                    ; 0DF3 +В
    SUBK.ST 1                 ; 0DF4 −К↑
    BW2 .subtract_step        ; 0DF5 УП2
    CALL decrement_a2         ; 0DF7 ПВ
    ADD [$49]                 ; 0DF9 +Я
    ST B5                     ; 0DFB ↑В
    RET                       ; 0DFC ВВ

resume_begin_increment_line_number:
    CALL begin_increment_line_number ; 0DFD ПВ ?
    .byte $00                 ; 0DFF unclassified

.org $0E00

; Traced | writes $1D
add_30_into_a5:
    ADDI $30                  ; 0E00 +С
    ST A5                     ; 0E02 ↑А

; Traced | reads $19,$1F,$22 | writes $19
test_a7_w2:
    SUB A7                    ; 0E03 −А
    BW2 begin_save_editor_value_restore_b4 ; 0E04 УП2
    CALL write_editor_byte    ; 0E06 ПВ
    ADD B2                    ; 0E08 +В
    SUB A1                    ; 0E09 −А
    BW2 decrement_a1          ; 0E0A УП2
    ADD A1                    ; 0E0C +А
    SUBK.ST 1                 ; 0E0D −К↑
    RET                       ; 0E0E ВВ

; Traced | reads $19 | writes $19,$22
decrement_a1:
    ADD A1                    ; 0E0F +А
    SUBK.ST 1                 ; 0E10 −К↑
    ADD A1                    ; 0E11 +А
    ST B2                     ; 0E12 ↑В
    RET                       ; 0E13 ВВ

begin_save_editor_value_restore_b4:
    CALL save_editor_value_restore_b4 ; 0E14 ПВ
    CALL emit_character       ; 0E16 ПВ
    CALL save_b4_load_editor_value ; 0E18 ПВ
    RET                       ; 0E1A ВВ

; observed · Save A7 and BD at $35 and $36
; Traced | reads $1F,$2D | writes $35,$36
save_program_position:
    ADD cursor_offset         ; 0E1B +А
    ST [position_low]         ; 0E1C ↑Я
    ADD cursor_page           ; 0E1E +В
    ST [position_page]        ; 0E1F ↑Я

; observed · Fetch the preceding program byte and dispatch on its high nibble
dispatch_program_nibble:
    CALL previous_program_byte ; 0E21 ПВ
    ADD.H A5                  ; 0E23 +СА
    DISPATCH $0E              ; 0E24 ПК
    .byte lo(program_add_low_a5)   ; 0E26 dispatch offset
    .byte lo(check_program_low_nibble) ; 0E27 dispatch offset
    .byte lo(adjust_and_dispatch_low_digit) ; 0E28 dispatch offset
    .byte lo(match_token_32_or_33) ; 0E29 dispatch offset
    .byte lo(dispatch_by_a5_low)   ; 0E2A dispatch offset
    .byte lo(mark_four_at_line_position) ; 0E2B dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E2C dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E2D dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E2E dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E2F dispatch offset
    .byte lo(save_line_position)   ; 0E30 dispatch offset
    .byte lo(save_line_position)   ; 0E31 dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E32 dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E33 dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E34 dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E35 dispatch offset

; Traced | reads $1D
program_add_low_a5:
    ADD.L A5                  ; 0E36 +МА
    ADDK 4                    ; 0E37 +К
    BW1 dispatch_program_nibble ; 0E38 УП1
    ADD.L A5                  ; 0E3A +МА
    DISPATCH $0E              ; 0E3B ПК
    .byte $51, $4D            ; 0E3D unclassified
    .byte lo(test_token_flag_four) ; 0E3F dispatch offset
    .byte $51, $4D, $62       ; 0E40 unclassified
    .byte lo(program_bias_cursor_by_minus_one) ; 0E43 dispatch offset
    .byte lo(begin_retreat_cursor_two) ; 0E44 dispatch offset
    .byte lo(retreat_and_mark_one) ; 0E45 dispatch offset
    .byte lo(fetch_decimal_and_mark_line) ; 0E46 dispatch offset
    .byte lo(program_bias_cursor_by_minus_one) ; 0E47 dispatch offset
    .byte lo(program_bias_cursor_by_minus_one) ; 0E48 dispatch offset

; Traced
; Dispatch $0E3B index $09
fetch_decimal_and_mark_line:
    CALL decimal_previous_program_byte ; 0E49 ПВ
    JMP save_line_position    ; 0E4B БП
    .byte $12, $BF, $2F, $F7, $09, $14, $B5, $20 ; 0E4D unclassified
    .byte $1F, $2C, $5C, $0D, $C3, $09, $14, $12 ; 0E55 unclassified
    .byte $EB, $2C, $EA, $2F, $E6 ; 0E5D unclassified

; Traced | reads $1D
; Dispatch $0E3B index $02
test_token_flag_four:
    CALL previous_program_byte ; 0E62 ПВ
    ADD A5                    ; 0E64 +А
    ANDI $04                  ; 0E65 ∧
    BW1 .add_a5               ; 0E67 УП1
    CALL bias_cursor_by_minus_one ; 0E69 ПВ

.add_a5:
    ADD A5                    ; 0E6B +А
    ANDI $02                  ; 0E6C ∧
    BW1 .mask_a5_with_01      ; 0E6E УП1
    CALL bias_cursor_by_minus_one ; 0E70 ПВ ?

.mask_a5_with_01:
    ADD A5                    ; 0E72 +А
    ANDI $01                  ; 0E73 ∧
    BW1 retreat_twice_and_mark_line ; 0E75 УП1
    JMP program_retreat_cursor_three ; 0E77 БП

repeat_subtract_4_via_ladder:
    CALL subtract_4_via_ladder ; 0E79 ПВ
    JMP dispatch_program_nibble ; 0E7B БП

repeat_previous_program_byte_then_add_a7:
    CALL previous_program_byte_then_add_a7 ; 0E7D ПВ
    JMP dispatch_program_nibble ; 0E7F БП

; Traced
; Dispatch $0EAD index $03
retreat_and_decode_nibble:
    CALL bias_cursor_by_minus_one ; 0E81 ПВ
    JMP dispatch_program_nibble ; 0E83 БП

; observed · Test two offsets from the low nibble of the program byte
check_program_low_nibble:
    ADD.L A5                  ; 0E85 +МА
    ADDK 1                    ; 0E86 +К
    BW1 repeat_previous_program_byte_then_add_a7 ; 0E87 УП1
    ADD.L A5                  ; 0E89 +МА
    ADDI $0C                  ; 0E8A +С
    BW1 dispatch_program_nibble ; 0E8C УП1
    ADD.L A5                  ; 0E8E +МА
    DISPATCH $0E              ; 0E8F ПК
    .byte lo(program_retreat_cursor_three) ; 0E91 dispatch offset
    .byte lo(dispatch_program_nibble) ; 0E92 dispatch offset
    .byte lo(save_line_position)   ; 0E93 dispatch offset
    .byte lo(match_program_slash)  ; 0E94 dispatch offset

; observed · Compare the preceding program byte with $2F
match_program_slash:
    CALL previous_program_byte ; 0E95 ПВ
    CALL compare_a5_with_2f   ; 0E97 ПВ
    BW1 program_bias_cursor_by_minus_one ; 0E99 УП1
    ADD A5                    ; 0E9B +А
    XORI $2A                  ; 0E9C ДС
    BW1 program_bias_cursor_by_minus_one ; 0E9E УП1
    CALL compare_a5_with_33   ; 0EA0 ПВ
    BNW1 save_line_position   ; 0EA2 УП0
    CALL subtract_4_via_ladder ; 0EA4 ПВ
    JMP save_line_position    ; 0EA6 БП

; Traced | reads $1D | writes $1D
; Dispatch $0E24 index $02
adjust_and_dispatch_low_digit:
    ADD.L A5                  ; 0EA8 +МА
    ADDK.ST 4                 ; 0EA9 +К↑
    BNW1 dispatch_program_nibble ; 0EAA УП0
    ADD.L A5                  ; 0EAC +МА
    DISPATCH $0E              ; 0EAD ПК
    .byte lo(retreat_and_mark_three) ; 0EAF dispatch offset
    .byte lo(program_bias_cursor_by_minus_one) ; 0EB0 dispatch offset
    .byte lo(match_program_slash)  ; 0EB1 dispatch offset
    .byte lo(retreat_and_decode_nibble) ; 0EB2 dispatch offset

; Traced
; Dispatch $0E24 index $03
match_token_32_or_33:
    CALL compare_a5_with_32   ; 0EB3 ПВ
    BW1 repeat_previous_program_byte_then_add_a7 ; 0EB5 УП1
    CALL compare_a5_with_33   ; 0EB7 ПВ
    BW1 repeat_subtract_4_via_ladder ; 0EB9 УП1
    JMP dispatch_program_nibble ; 0EBB БП

; Traced
; Dispatch $0EAD index $00
retreat_and_mark_three:
    CALL bias_cursor_by_minus_one ; 0EBD ПВ
    ADDK 3                    ; 0EBF +К
    JMP save_line_position    ; 0EC0 БП

; Traced
; Dispatch $0E3B index $08
retreat_and_mark_one:
    CALL begin_bias_cursor_by_minus_one ; 0EC2 ПВ
    ADDK 1                    ; 0EC4 +К
    JMP save_line_position    ; 0EC5 БП

; Traced
begin_retreat_cursor_two:
    CALL retreat_cursor_two   ; 0EC7 ПВ
    ADDK 2                    ; 0EC9 +К
    JMP save_line_position    ; 0ECA БП

; Traced | reads $1D
dispatch_by_a5_low:
    ADD.L A5                  ; 0ECC +МА
    DISPATCH $0E              ; 0ECD ПК
    .byte lo(find_code_33)         ; 0ECF dispatch offset
    .byte lo(retreat_twice_and_mark_line) ; 0ED0 dispatch offset
    .byte lo(program_subtract_5_via_ladder) ; 0ED1 dispatch offset
    .byte lo(program_subtract_5_via_ladder) ; 0ED2 dispatch offset
    .byte $EA                 ; 0ED3 unclassified
    .byte lo(program_retreat_cursor_three) ; 0ED4 dispatch offset
    .byte $E6                 ; 0ED5 unclassified
    .byte lo(save_line_position)   ; 0ED6 dispatch offset
    .byte lo(save_line_position)   ; 0ED7 dispatch offset
    .byte $E6, $DA            ; 0ED8 unclassified

; observed · Compare the preceding program byte with $33 during the find session
find_code_33:
    CALL previous_program_byte ; 0EDA ПВ
    CALL compare_a5_with_33   ; 0EDC ПВ
    BNW1 program_retreat_cursor_three ; 0EDE УП0
    CALL retreat_cursor_three ; 0EE0 ПВ ?

; Traced
program_retreat_cursor_three:
    CALL retreat_cursor_three ; 0EE2 ПВ
    JMP save_line_position    ; 0EE4 БП

; Traced
; Dispatch $0ECD index $01
retreat_twice_and_mark_line:
    CALL retreat_cursor_two   ; 0EE6 ПВ
    JMP save_line_position    ; 0EE8 БП

; Traced
program_bias_cursor_by_minus_one:
    CALL bias_cursor_by_minus_one ; 0EEA ПВ
    JMP save_line_position    ; 0EEC БП

; Traced
program_subtract_5_via_ladder:
    CALL subtract_5_via_ladder ; 0EEE ПВ
    JMP save_line_position    ; 0EF0 БП

; Traced
; Dispatch $0E24 index $05
mark_four_at_line_position:
    ADDK 4                    ; 0EF2 +К
    JMP save_line_position    ; 0EF3 БП
    .byte $8D, $58            ; 0EF5 unclassified

; observed · Save A7 and BD at $37 and $38
; Traced | reads $1F,$2D | writes $37,$38,$3A
save_line_position:
    ST [$3A]                  ; 0EF7 ↑Я
    ADD A7                    ; 0EF9 +А
    ST [line_position_low]    ; 0EFA ↑Я
    ADD BD                    ; 0EFC +В
    ST [line_position_page]   ; 0EFD ↑Я
    RET                       ; 0EFF ВВ

.org $0F00

repeat_sub_l_a3:
    SUB.L A3                  ; 0F00 −МА
    BNW1 resume_ori_06        ; 0F01 УП0

; Traced | reads $1B,$1C,$1D | writes 5 addresses
load_10_into_a0:
    ADDI $10                  ; 0F03 +С
    ST A0                     ; 0F05 ↑А
    ADDK 1                    ; 0F06 +К
    ST [position_low]         ; 0F07 ↑Я
    ST.L A3                   ; 0F09 ↑МА
    ADD A4                    ; 0F0A +А
    ST [$34]                  ; 0F0B ↑Я
    ST A4                     ; 0F0D ↑А

resume_ori_06:
    ORI $06                   ; 0F0E ∨
    ADD.L A5                  ; 0F10 +МА
    BW1 resume_addi_f6        ; 0F11 УП1
    ADD.L A3                  ; 0F13 +МА
    DISPATCH $0F              ; 0F14 ПК
    .byte lo(initialize_token_counter) ; 0F16 dispatch offset
    .byte lo(count_zero_low_digits) ; 0F17 dispatch offset
    .byte lo(increment_cell_33)    ; 0F18 dispatch offset
    .byte lo(toggle_position_parity) ; 0F19 dispatch offset
    .byte lo(copy_a5_low_to_a4_low) ; 0F1A dispatch offset
    .byte lo(copy_a4_low_to_a1_high) ; 0F1B dispatch offset
    .byte $FC                 ; 0F1C unclassified

; Traced | reads 9 addresses | writes 7 addresses
; Dispatch $0F14 index $00
initialize_token_counter:
    ST B3                     ; 0F1D ↑В
    SUB.L A5                  ; 0F1E −МА
    BNW1 st_cell_33           ; 0F1F УП0
    SUBK 1                    ; 0F21 −К
    ST [$33]                  ; 0F22 ↑Я

repeat_addk_1:
    ADDK 1                    ; 0F24 +К

repeat_st_l_a3:
    ST.L A3                   ; 0F25 ↑МА
    JMP repeat_sub_be         ; 0F26 БП

st_cell_33:
    ST [$33]                  ; 0F28 ↑Я
    ADDK 2                    ; 0F2A +К

program_st_l_a3:
    ST.L A3                   ; 0F2B ↑МА
    JMP toggle_position_parity ; 0F2C БП

; Traced | reads 9 addresses | writes 7 addresses
; Dispatch $0F14 index $01
count_zero_low_digits:
    SUB.L A5                  ; 0F2E −МА
    BW1 .add_cell_33          ; 0F2F УП1
    ADDK 3                    ; 0F31 +К
    JMP program_st_l_a3       ; 0F32 БП

.add_cell_33:
    ADD [$33]                 ; 0F34 +Я
    SUBK.ST 1                 ; 0F36 −К↑
    JMP repeat_sub_be         ; 0F37 БП

; Traced | reads $33 | writes $33
increment_cell_33:
    ADD [$33]                 ; 0F39 +Я
    ADDK.ST 1                 ; 0F3B +К↑

; Traced | reads 9 addresses | writes 12 addresses
; Dispatch $0F14 index $03
toggle_position_parity:
    PAGE                      ; 0F3C УСМ
    ADD [position_low]        ; 0F3D +Я
    XORI $01                  ; 0F3F ДС
    ST [position_low]         ; 0F41 ↑Я
    BNW1 .add_l_a5            ; 0F43 УП0
    ADD A0                    ; 0F45 +А
    SUBK.ST 1                 ; 0F46 −К↑
    ADD A0                    ; 0F47 +А
    XORI $09                  ; 0F48 ДС
    BW1 reject_invalid_constant ; 0F4A УП1
    ADD.L A5                  ; 0F4C +МА
    ST.H [A0]                 ; 0F4D ↑С(А)
    SUB.L A5                  ; 0F4E −МА

.add_l_a5:
    ADD.L A5                  ; 0F4F +МА
    ST.L [A0]                 ; 0F50 ↑М(А)

repeat_sub_be:
    SUB BE                    ; 0F51 −В
    BW2 repeat_select_page    ; 0F52 УП2
    CALL previous_program_byte ; 0F54 ПВ
    ADD BE                    ; 0F56 +В
    SUBK.ST 1                 ; 0F57 −К↑
    ADD.H A5                  ; 0F58 +СА
    XORI $02                  ; 0F59 ДС
    BW1 repeat_sub_l_a3       ; 0F5B УП1
    ADD.L A3                  ; 0F5D +МА
    XORI $04                  ; 0F5E ДС
    BNW1 compare_a5_with_3f   ; 0F60 УП0
    ADD A5                    ; 0F62 +А
    XORI $14                  ; 0F63 ДС
    BW1 repeat_sub_be         ; 0F65 УП1
    JMP compare_b3_with_40    ; 0F67 БП

repeat_select_page:
    PAGE                      ; 0F69 УСМ
    ADD A0                    ; 0F6A +А
    SUBK 1                    ; 0F6B −К
    ADD [position_low]        ; 0F6C +Я
    BNW1 mask_b3_with_40      ; 0F6E УП0
    ADD A0                    ; 0F70 +А
    SUBK.ST 1                 ; 0F71 −К↑

select_page:
    PAGE                      ; 0F72 УСМ
    ST [A0]                   ; 0F73 ↑(А)
    ADDI $40                  ; 0F74 +С

save_b3_then_step_digit_group:
    ST B3                     ; 0F76 ↑В
    CALL step_digit_group     ; 0F77 ПВ
    ADD [$34]                 ; 0F79 +Я
    ST A4                     ; 0F7B ↑А
    ST.L A3                   ; 0F7C ↑МА
    RET                       ; 0F7D ВВ

repeat_begin_long_clear:
    CALL begin_long_clear     ; 0F7E ПВ ?
    JMP select_page           ; 0F80 БП ?

; Traced | reads 9 addresses | writes 6 addresses
copy_a5_low_to_a4_low:
    ADD.L A5                  ; 0F82 +МА
    ST.L A4                   ; 0F83 ↑МА

repeat_add_l_a3:
    ADD.L A3                  ; 0F84 +МА
    JMP repeat_addk_1         ; 0F85 БП

; Traced | reads 10 addresses | writes 7 addresses
copy_a4_low_to_a1_high:
    ADD.L A4                  ; 0F87 +МА
    ST.H A1                   ; 0F88 ↑СА
    ADD.L A5                  ; 0F89 +МА
    ST.L A1                   ; 0F8A ↑МА
    CALL arithmetic_subtract_high_a1 ; 0F8B ПВ
    ADD A1                    ; 0F8D +А
    ST A4                     ; 0F8E ↑А
    JMP repeat_add_l_a3       ; 0F8F БП

resume_addi_f6:
    ADDI $F6                  ; 0F91 +С
    ADD.L A5                  ; 0F93 +МА
    DISPATCH $0F              ; 0F94 ПК
    .byte lo(test_a3_low_against_02) ; 0F96 dispatch offset
    .byte lo(program_add_4)        ; 0F97 dispatch offset

program_sub_l_a3:
    SUB.L A3                  ; 0F98 −МА
    BNW1 repeat_sub_be        ; 0F99 УП0
    ADD [$34]                 ; 0F9B +Я ?
    ST A4                     ; 0F9D ↑А ?
    JMP repeat_sub_be         ; 0F9E БП ?

; Traced | reads 9 addresses | writes 6 addresses
test_a3_low_against_02:
    ADD.L A3                  ; 0FA0 +МА
    XORI $02                  ; 0FA1 ДС
    BNW1 program_sub_l_a3     ; 0FA3 УП0
    SUBK 1                    ; 0FA5 −К
    ADDK 4                    ; 0FA6 +К
    JMP repeat_st_l_a3        ; 0FA7 БП

compare_b3_with_40:
    ADD B3                    ; 0FA9 +В
    XORI $40                  ; 0FAA ДС
    ST B3                     ; 0FAC ↑В
    JMP repeat_sub_be         ; 0FAD БП

mask_b3_with_40:
    ADD B3                    ; 0FAF +В
    ANDI $40                  ; 0FB0 ∧
    BW1 .add_a4               ; 0FB2 УП1
    SUB A4                    ; 0FB4 −А
    SUB A4                    ; 0FB5 −А

.add_a4:
    ADD A4                    ; 0FB6 +А
    ADD [$33]                 ; 0FB7 +Я
    ST A4                     ; 0FB9 ↑А
    ADD A4                    ; 0FBA +А
    ANDI $C0                  ; 0FBB ∧
    XORI $80                  ; 0FBD ДС
    BW1 repeat_begin_long_clear ; 0FBF УП1
    ADD A4                    ; 0FC1 +А
    ANDI $C0                  ; 0FC2 ∧
    XORI $40                  ; 0FC4 ДС
    BW1 reject_exponent_overflow ; 0FC6 УП1
    ADD A4                    ; 0FC8 +А
    ANDI $7F                  ; 0FC9 ∧
    ST A4                     ; 0FCB ↑А
    ADD B3                    ; 0FCC +В
    ANDI sign_bit             ; 0FCD ∧
    ADD A4                    ; 0FCF +А
    JMP save_b3_then_step_digit_group ; 0FD0 БП

; Traced | reads 9 addresses | writes 6 addresses
program_add_4:
    ADDK 4                    ; 0FD2 +К
    JMP repeat_st_l_a3        ; 0FD3 БП

compare_a5_with_3f:
    ADD A5                    ; 0FD5 +А
    XORI $3F                  ; 0FD6 ДС
    BNW1 repeat_select_page   ; 0FD8 УП0
    ADD B3                    ; 0FDA +В
    XORI $80                  ; 0FDB ДС
    ST B3                     ; 0FDD ↑В
    JMP repeat_sub_be         ; 0FDE БП

; observed · Carry from $4E into $4F
; Traced | reads $4E,$4F | writes $4E,$4F
increment_line_number:
    ADD [line_low]            ; 0FE0 +Я
    ADDK.ST 1                 ; 0FE2 +К↑
    BW2 .carry                ; 0FE3 УП2
    RET                       ; 0FE5 ВВ

.carry:
    ADD [line_high]           ; 0FE6 +Я
    ADDK.ST 1                 ; 0FE8 +К↑
    RET                       ; 0FE9 ВВ

; Traced | reads $19,$1A,$31,$32 | writes $18,$19,$1A,$2F
load_cell_31_into_a1:
    ADD [$31]                 ; 0FEA +Я
    ST A1                     ; 0FEC ↑А
    ADD [$32]                 ; 0FED +Я
    ST A2                     ; 0FEF ↑А
    ADD A1                    ; 0FF0 +А
    ADDI $E0                  ; 0FF1 +С
    ST A0                     ; 0FF3 ↑А
    BW2 .add_a2               ; 0FF4 УП2
    SUBK 1                    ; 0FF6 −К

.add_a2:
    ADD A2                    ; 0FF7 +А
    ST BF                     ; 0FF8 ↑В
    CALL save_a5_then_compare_a0_with_a1 ; 0FF9 ПВ
    RET                       ; 0FFB ВВ

reject_invalid_constant:
    CALL report_invalid_constant ; 0FFC ПВ ?

reject_exponent_overflow:
    CALL report_exponent_overflow ; 0FFE ПВ ?
