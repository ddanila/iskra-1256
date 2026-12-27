; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Execution, mathematical names and runtime dispatch
; ==================================================

; Focus · Indirect pairs · Compare the two-byte load and store paths.
.org $2800

; observed · Read two consecutive bytes via the low selector into the high selector pair
; Contract · ACC.H selects the destination pair, ACC.L the indirect source pointer. Fetch the high byte then increment the pointer for the low byte. Return its direct low-cell offset in ACC. A0–A2 and the indirect access cells are scratch. The two wrappers choose whether to undo or complete the advance.
load_pair_indirect:
    CALL split_pair_offsets   ; 2800 ПВ
    ADD A0                    ; 2802 +А
    ST A2                     ; 2803 ↑А
    ADD A2                    ; 2804 +А
    CALL read_pointed_byte    ; 2805 ПВ
    ST [A1]                   ; 2807 ↑(А)
    ADD A1                    ; 2808 +А
    ADDK.ST 1                 ; 2809 +К↑
    ADD A2                    ; 280A +А
    ADDK 1                    ; 280B +К
    CALL increment_pointer    ; 280C ПВ
    ADD A2                    ; 280E +А
    CALL read_pointed_byte    ; 280F ПВ
    ST [A1]                   ; 2811 ↑(А)
    ADD A2                    ; 2812 +А
    ADDK 1                    ; 2813 +К
    RET                       ; 2814 ВВ
    .byte $38, $38            ; 2815 unclassified

; observed · Write a pair through the low selector pointer
; Contract · ACC.H selects a source pair and ACC.L the destination pointer. Write high then low, advancing the destination once between writes, then retreat it. Selector $32 at $3698 saves the workspace end at the current block link. A0–A2, A7 and B0 are scratch.
store_pair_indirect:
    CALL split_pair_offsets   ; 2817 ПВ
    ADD A0                    ; 2819 +А
    ST A2                     ; 281A ↑А
    ADD [A1]                  ; 281B +(А)
    ST B0                     ; 281C ↑В
    ADD A2                    ; 281D +А
    CALL write_pointed_byte   ; 281E ПВ
    ADD A1                    ; 2820 +А
    ADDK.ST 1                 ; 2821 +К↑
    ADD A2                    ; 2822 +А
    ADDK 1                    ; 2823 +К
    CALL increment_pointer    ; 2824 ПВ
    ADD [A1]                  ; 2826 +(А)
    ST B0                     ; 2827 ↑В
    ADD A2                    ; 2828 +А
    CALL write_pointed_byte   ; 2829 ПВ
    ADD A2                    ; 282B +А
    ADDK 1                    ; 282C +К
    CALL decrement_pointer    ; 282D ПВ
    RET                       ; 282F ВВ

; Observed from $28D1. See cold-editor-3.
; Entry · ACC = 0–31. Return the encoded record length from $2834 + ACC. Only $27EA uses the upper half. TABLE reads the ROM page containing $2832, independent of the current RAM page. RET preserves the length.
read_record_length:
    ADDI lo(execution_record_lengths) ; 2830 +С
    TABLE                     ; 2832 ТАБ
    RET                       ; 2833 ВВ

; One length byte per record code. $28D1 indexes the first sixteen
; entries with BF & 15. $27EA uses byte(BF + $50) for $C0 through $CF.
; The length includes the code. No sentinel. See trainer-editor.md.
execution_record_lengths:
    .byte 2, 2, 4, 4          ; 2834 $80–83 · call, built-in, scalar, dimension paths
    .byte 4, 4, 4, 4          ; 2838 $84–87 · function, procedure, switch, label
    .byte 4, 4, 3, 3          ; 283C $88–8B · $88 in edit-header, $89 in edit-pending
    .byte 1, 1, 3, 4          ; 2840 $8C–8F · $8E in COMMENT, $8F in edit-header

listing_record_lengths:
    .byte 2, 1, 2, 1          ; 2844 $C0–C3 · ( ) * / · $C2 in edit-initializer
    .byte 2, 3, 3, 2          ; 2848 $C4–C7 · . E F X
    .byte 2, 3, 1, 5          ; 284C $C8–CB · H I and two opening brackets
    .byte 5, 1, 1, 1          ; 2850 $CC–CF · four opening parentheses, $CF in edit-loop

; Contract · With ACC zero add seven times the unsigned pair at $7E:$7F to pointer eight. A1:A2 and A3:A4 are scratch. The result wraps at 16 bits and the final low-byte store leaves ACC zero.
advance_seven_byte_records:
    CALL scale_index_by_seven ; 2854 ПВ
    ADD [pointer_8_high]      ; 2856 +Я
    ST A1                     ; 2858 ↑А
    ADD [pointer_8_low]       ; 2859 +Я
    ST A2                     ; 285B ↑А
    CALL add_pointer_pairs    ; 285C ПВ
    ADD A3                    ; 285E +А
    ST [pointer_8_high]       ; 285F ↑Я
    ADD A4                    ; 2861 +А
    ST [pointer_8_low]        ; 2862 ↑Я
    RET                       ; 2864 ВВ

; Observed from $27FB. See key-tran.
; Entry · Pointer seven is the sought record address. Search four-byte rows at $0E00 up to pointer three. Ten advances past the address as eight receives it. W1 set at $2879 selects the matching spelling. Otherwise skip its two-byte address and test for the end again.
find_reference_spelling:
    ADDI $0E                  ; 2865 +С
    ST [pointer_10_high]      ; 2867 ↑Я
    ST [pointer_10_low]       ; 2869 ↑Я

.next_record:
    ADDI (10 << 4) | 3        ; 286B +С
    CALL compare_pointer_equality ; 286D ПВ
    BW1 remember_new_reference ; 286F УП1
    ADDI (8 << 4) | 10        ; 2871 +С
    CALL advance_indirect_pointer ; 2873 ПВ
    ADDI (7 << 4) | 8         ; 2875 +С
    CALL compare_pointer_equality ; 2877 ПВ
    BW1 load_reference_spelling ; 2879 УП1
    ADDI (10 << 4) | 2        ; 287B +С · edit-label
    CALL advance_pointer_by_digit ; 287D ПВ
    JMP .next_record          ; 287F БП

; Entry · Pointer ten reached the end without a matching address. Register the current reference and the spelling just written, then consume the two-byte reference. This path does not copy another spelling.
remember_new_reference:
    CALL remember_record_spelling ; 2881 ПВ · edit-if

; Entry · Advance pointer two by two regardless of the copied spelling length. Clear ACC through B0 for the single-slot dispatch back to $2798. Both missing and matched references share this exit.
consume_listing_reference:
    CALL advance_pointer_two_twice ; 2883 ПВ
    ST B0                     ; 2885 ↑В

route_workspace_scan:
    DISPATCH $27              ; 2886 ПК
    .byte lo(initialize_workspace_scan.repeat) ; 2888 dispatch offset from $2886

; Entry · Pointer ten is just past the matching record address. Read its spelling address into four. Clear B4 and B5 to distinguish the first character and a numeric label. Append characters through pointer nine.
load_reference_spelling:
    ADDI (4 << 4) | 10        ; 2889 +С
    CALL advance_indirect_pointer ; 288B ПВ
    ST copied_character       ; 288D ↑В
    ST numeric_label          ; 288E ↑В

; Entry · Read the next spelling byte through four into BF. On W2 clear discard the delimiter and finish the reference. Otherwise classify the accepted byte again at $2899 to separate digits from letters.
scan_spelling_forwards:
    CALL peek_record_byte     ; 288F ПВ
    ST B0                     ; 2891 ↑В
    ADD listing_code          ; 2892 +В
    CALL classify_letter_or_digit ; 2893 ПВ
    BW2 copy_reference_character ; 2895 УП2
    JMP consume_listing_reference ; 2897 БП

; Entry · A letter ends a digit-led reference without being copied. All other accepted characters set copied_character, write BF at pointer nine and increment nine and four. In edit-label-pair this stops after 23 in 23A.
copy_reference_character:
    ADD listing_code          ; 2899 +В
    CALL decode_digit         ; 289A ПВ
    BW2 copy_reference_digit  ; 289C УП2
    ADD numeric_label         ; 289E +В
    SUBK 1                    ; 289F −К
    BW1 consume_listing_reference ; 28A0 УП1

.copy_character:
    ADDK 1                    ; 28A2 +К
    ST copied_character       ; 28A3 ↑В
    ADD listing_code          ; 28A4 +В
    ST B0                     ; 28A5 ↑В
    ADDI $78                  ; 28A6 +С
    CALL write_pointed_byte   ; 28A8 ПВ
    ADDI $79                  ; 28AA +С
    CALL increment_pointer    ; 28AC ПВ
    CALL advance_pointer_four ; 28AE ПВ
    JMP scan_spelling_forwards ; 28B0 БП

; Entry · W2 from decode_digit identifies $30–39. Only an initial digit sets numeric_label. Further digits, including those in a name, keep the first character’s classification.
copy_reference_digit:
    ADD copied_character      ; 28B2 +В · edit-label-pair
    SUBK 1                    ; 28B3 −К
    BW1 copy_reference_character.copy_character ; 28B4 УП1
    ADDK 1                    ; 28B6 +К
    ST numeric_label          ; 28B7 ↑В
    JMP copy_reference_character.copy_character ; 28B8 БП

; Observed from $27FB. See cold-editor-3.
; Entry · For a class-eight code in A0, register a spelling for $81–89 or $8F. The pending formal in edit-header takes the explicit $8F branch. $80 and $8A–8E only skip the record. BF retains the code for the length lookup.
select_named_record:
    ADD A0                    ; 28BA +А
    XORI $8F                  ; 28BB ДС
    BW1 index_record_name     ; 28BD УП1
    ADDI $89                  ; 28BF +С
    SUB A0                    ; 28C1 −А
    BW2 exclude_plain_call    ; 28C2 УП2
    JMP skip_execution_record ; 28C4 БП

exclude_plain_call:
    ADD A0                    ; 28C6 +А
    XORI $80                  ; 28C7 ДС
    BW1 skip_execution_record ; 28C9 УП1

index_record_name:
    CALL remember_record_spelling ; 28CB ПВ

; Entry · Clear ACC through B0. Index the lower sixteen lengths with BF.low, advance pointer two by the result and dispatch to $2798. No output byte is produced.
skip_execution_record:
    ST B0                     ; 28CD ↑В
    ADD listing_code          ; 28CE +В
    ANDI $0F                  ; 28CF ∧
    CALL read_record_length   ; 28D1 ПВ
    ADDI (2 << 4)             ; 28D3 +С
    CALL advance_pointer_by_digit ; 28D5 ПВ
    JMP route_workspace_scan  ; 28D7 БП

; Contract · Add three to the diagnostic selector and transfer to the lower bank.
report_and_reset_precision:
    ADDK 3                    ; 28D9 +К
    BANK                      ; 28DA УСП
    CALL select_diagnostic_token ; 28DB ПВ

; Observed from $0FAA. See catalog-assignment.
; RUN sets RAM $5B to six and skips the D-RUN assignment.
; Both paths initialize pointers and enter state two at $28E7.
select_six_digit_precision:
    ADDI run_digits           ; 28DD +С
    ST [precision_digits]     ; 28DF ↑Я
    JMP select_twelve_digit_precision.initialize_run ; 28E1 БП

; Observed from $0FAD. See key-d-run.
select_twelve_digit_precision:
    ADDI double_run_digits    ; 28E3 +С
    ST [precision_digits]     ; 28E5 ↑Я

.initialize_run:
    CALL initialize_workspace_pointers ; 28E7 ПВ
    ST [pointer_flag]         ; 28E9 ↑Я
    ADDK 2                    ; 28EB +К
    ST [interpreter_state]    ; 28EC ↑Я
    ST [numeric_mode]         ; 28EE ↑Я
    ST [runtime_mode]         ; 28F0 ↑Я
    CALL set_stack_top        ; 28F2 ПВ
    ST [console_mode]         ; 28F4 ↑Я
    ST [expression_mode]      ; 28F6 ↑Я
    ST [evaluation_flag]      ; 28F8 ↑Я
    CALL initialize_shared_slots ; 28FA ПВ
    DISPATCH $29              ; 28FC ПК
    .byte lo(poll_before_execution) ; 28FE dispatch offset
    .byte $38                 ; 28FF unclassified

; Focus · Stack setup · Follow the top pointer and the cross-bank keyboard poll.
.org $2900

; observed · Set the descending stack pointer to $0FFC
set_stack_top:
    ADDI $0F                  ; 2900 +С
    ST [pointer_0_high]       ; 2902 ↑Я
    SUBK 4                    ; 2904 −К
    ST [pointer_0_low]        ; 2905 ↑Я
    RET                       ; 2907 ВВ

; Contract · With ACC zero ask П10 for a key or permission to continue. The CALL saves $290A. State two also reaches $290A directly through $15FD, including after DISPLAY in resume-single.
poll_before_execution:
    CALL poll_keyboard_across_banks ; 2908 ПВ

; Contract · Read one execution byte through pointer two. Keep it in A0 and $40. Put the low digit in A4 and the high digit in $52. Advance two before dispatching by the high digit at $2919. For $DD both digits are thirteen and slot $2928 enters $29D1.
fetch_execution_code:
    CALL read_pointer_two     ; 290A ПВ
    CALL mirror_argument      ; 290C ПВ
    ST [execution_code]       ; 290E ↑Я
    ADD.L A0                  ; 2910 +МА
    ST A4                     ; 2911 ↑А
    ST B0                     ; 2912 ↑В
    ADD.H A0                  ; 2913 +СА
    ST [code_high]            ; 2914 ↑Я
    CALL advance_pointer_two  ; 2916 ПВ
    ADD.H A0                  ; 2918 +СА
    DISPATCH $29              ; 2919 ПК
    .byte lo(select_push_expression) ; 291B dispatch offset
    .byte lo(select_push_expression) ; 291C high nibble 1 · bounded argument and GO TO scans
    .byte lo(route_field_token) ; 291D dispatch offset
    .byte lo(route_expression_action) ; 291E dispatch offset
    .byte lo(list_execution_code) ; 291F dispatch offset
    .byte lo(route_subscript_token) ; 2920 dispatch offset
    .byte lo(list_execution_code) ; 2921 high nibble 6 · keys-pair
    .byte lo(list_execution_code) ; 2922 high nibble 7 · keys-pair
    .byte lo(route_class_eight) ; 2923 dispatch offset
; The high digits 9..E read offsets here. The exceptional $C0 and $C5
; paths instead CALL this address through the JMP operand at $38B4.
; Entry · Bank one, ACC zero. Clear B9–BB and just the low digits of A0–A2. The stores leave ACC zero. The recording ends with $38B6 still on the stack, before the unlisted $2B at $292A.
clear_registers_in_class_table:
    ST B9                     ; 2924 ↑В · 9 → bias_execution_selector
    ST BA                     ; 2925 ↑В · A → select_store_current_byte
    ST BB                     ; 2926 ↑В · B → route_marked_expression
    ST.L A0                   ; 2927 ↑МА · C → select_class_c_record
    ST.L A1                   ; 2928 ↑МА · D → select_save_operand_class
    ST.L A2                   ; 2929 ↑МА · E → route_marked_operand
    .byte lo(list_execution_code) ; 292A dispatch offset · F → $292B · no retirement at $292A

; $2914 stores A0.high. The interpreter also uses this saved class on
; re-entry from $3651, after A0 has served as a pointer offset.
; Contract · With ACC zero list one execution code in DEBUG only. If evaluation_flag.low is nonzero, clear the flag and poll without listing. Otherwise restore A0 from $40 and dispatch on $52. Every output path rejoins $2908.
list_execution_code:
    ADD [listing_mode]        ; 292B +Я
    XORI debug_mode           ; 292D ДС
    BNW1 poll_before_execution ; 292F УП0
    ADD [evaluation_flag]     ; 2931 +Я
    SUBK 1                    ; 2933 −К
    BNW1 .use_code            ; 2934 УП0
    ST [evaluation_flag]      ; 2936 ↑Я
    JMP poll_before_execution ; 2938 БП

.use_code:
    ADD [execution_code]      ; 293A +Я
    ST A0                     ; 293C ↑А
    ADD [code_high]           ; 293D +Я
; 0,1 and 8 skip. Classes 2–7 and D–F emit one byte, 9 emits
; a comma, A and B mask the quote bit, C indexes $2983.
    DISPATCH $29              ; 293F ПК
    .byte lo(poll_before_execution) ; 2941 dispatch offset from $293F
    .byte lo(poll_before_execution) ; 2942 high nibble 1 · static slot
    .byte lo(list_single_character) ; 2943 dispatch offset from $293F
    .byte lo(list_single_character) ; 2944 dispatch offset from $293F
    .byte lo(list_single_character) ; 2945 dispatch offset from $293F
    .byte lo(list_single_character) ; 2946 dispatch offset from $293F
    .byte lo(list_single_character) ; 2947 high nibble 6 · keys-pair
    .byte lo(list_single_character) ; 2948 high nibble 7 · keys-pair
    .byte lo(poll_before_execution) ; 2949 dispatch offset from $293F
    .byte lo(list_separator)  ; 294A high nibble 9 · debug-fields
    .byte lo(normalize_listing_quote) ; 294B dispatch offset from $293F
    .byte lo(normalize_listing_quote) ; 294C dispatch offset from $293F
    .byte lo(list_record_character) ; 294D dispatch offset from $293F
    .byte lo(list_single_character) ; 294E dispatch offset from $293F
    .byte lo(list_single_character) ; 294F dispatch offset from $293F
    .byte lo(list_single_character) ; 2950 dispatch offset from $293F

; Entry · A0 supplies the literal character or encoded keyword. Classes six and seven include Й ($6A) and У ($75). A non-delimiter can also arrive from $299C after masking.
list_single_character:
    ADD A0                    ; 2951 +А

; Entry · ACC is one encoded byte. Call П10 through $2187 to emit its spelling or character. Return to the keyboard poll in П9.
emit_and_resume_listing:
    CALL emit_encoded_byte    ; 2952 ПВ
    JMP poll_before_execution ; 2954 БП

; Entry · DEBUG turns a class-nine code into a comma. In debug-fields, $95 separates declared names and $96 separates fields at input and output. Leave the stored code unchanged.
list_separator:
    ADDI comma_character      ; 2956 +С · debug-fields
    JMP emit_and_resume_listing ; 2958 БП

; Entry · For a class-C record take the low digit of A0 as the index into $2983. Emit the corresponding single character and poll again.
list_record_character:
    ADD.L A0                  ; 295A +МА
    CALL lookup_listing_character ; 295B ПВ
    JMP emit_and_resume_listing ; 295D БП

; observed · Copy ACC into A0 and BF then return its value
; Contract · ACC is both input and output. A0 and BF receive the same byte. Adding it to zero clears both carries. No indirect accesses.
mirror_argument:
    ST A0                     ; 295F ↑А
    ADD A0                    ; 2960 +А
    ST BF                     ; 2961 ↑В
    ADD A0                    ; 2962 +А
    RET                       ; 2963 ВВ

; observed · Undo the intermediate pointer increment after reading a pair
; Contract · Fetch the indirect pair before decrementing the selected pointer through its low byte.
rewind_indirect_pointer:
    CALL load_pair_indirect   ; 2964 ПВ
    CALL decrement_pointer    ; 2966 ПВ
    RET                       ; 2968 ВВ

; observed · Advance past both bytes of the pair
; Contract · The pair read at $2800 advances its source by one. Use the returned cell offset to advance once more, carrying into the high byte if needed. The EDIT map scan thus consumes exactly two bytes. Return zero.
advance_indirect_pointer:
    CALL load_pair_indirect   ; 2969 ПВ
    CALL increment_pointer    ; 296B ПВ
    RET                       ; 296D ВВ

; Contract · With ACC zero, select page zero. Copy eight consecutive bytes forward from A6 to A7, incrementing both offsets modulo 256. B0 goes from eight to sixteen. The last increment carries in the low digit and clears W2. Return with ACC zero.
copy_eight_byte_group:
    ADDI $08                  ; 296E +С
    ST B0                     ; 2970 ↑В
    PAGE                      ; 2971 УСМ

.copy_next_byte:
    ADD [A6]                  ; 2972 +(А)
    ST [A7]                   ; 2973 ↑(А)
    ADD A6                    ; 2974 +А
    ADDK.ST 1                 ; 2975 +К↑
    ADD A7                    ; 2976 +А
    ADDK.ST 1                 ; 2977 +К↑
    ADD B0                    ; 2978 +В
    ADDK.ST 1                 ; 2979 +К↑
    BNW1 .copy_next_byte      ; 297A УП0
    RET                       ; 297C ВВ

; Observed from $295B. See f-debug-array.
; Entry · Take the low nibble of ACC. Return the source character at $2983 + index. No RAM writes. Used both to render during execution and to reconstruct text in EDIT.
lookup_listing_character:
    ANDI $0F                  ; 297D ∧
    ADDI lo(listing_characters) ; 297F +С
    TABLE                     ; 2981 ТАБ
    RET                       ; 2982 ВВ

; Both EDIT and the execution listing use this exact 16-character map.
; ANDI $0F bounds the index. All 16 slots have reads, including $C2 and $CF.
listing_characters:
    .iskra7 "()*/.EFXHI"      ; 2983 $C0–C9
    .iskra7 "[["              ; 298D $CA–CB
    .iskra7 "(((("            ; 298F $CC–CF

; Entry · Clear bit seven in A0 for class A or B. Suppress the resulting $22 delimiter, otherwise send the character through $2951. Both paths poll before executing the next code.
normalize_listing_quote:
    ADD A0                    ; 2993 +А
    ANDI $7F                  ; 2994 ∧
    ST A0                     ; 2996 ↑А
    ADD A0                    ; 2997 +А
    XORI $22                  ; 2998 ДС
    BW1 poll_before_execution ; 299A УП1
    JMP list_single_character ; 299C БП

; observed · Copy through A6 into the block at $90 and save B2
copy_to_decimal_workspace:
    ST A6                     ; 299E ↑А
    ADDI saved_decimal_pairs  ; 299F +С
    ST A7                     ; 29A1 ↑А
    CALL copy_eight_byte_group ; 29A2 ПВ
    ADD B2                    ; 29A4 +В
    ST [saved_execution_b2]   ; 29A5 ↑Я
    RET                       ; 29A7 ВВ

; Contract · With ACC zero recover B3 from saved_execution_b2 and clear $90. Copy eight bytes from $90…$97 into $08…$0F on page zero. A6, A7 and B0 advance. The entry at $29B1 targets B2 and $00…$07.
restore_second_operand:
    ADD [saved_execution_b2]  ; 29A8 +Я
    ST B3                     ; 29AA ↑В
    ST [saved_decimal_pairs]  ; 29AB ↑Я
    ADDI $08                  ; 29AD +С
    JMP initialize_execution_window ; 29AF БП

; Contract · ACC zero. Restore B2 from the execution save slot and clear the first saved pair before copying all eight pairs to page zero $00…07. The least significant pair is therefore zero. Enter at $29A8 to put the same value in the second group.
restore_execution_b2:
    ADD [saved_execution_b2]  ; 29B1 +Я
    ST B2                     ; 29B3 ↑В
    ST [saved_decimal_pairs]  ; 29B4 ↑Я

initialize_execution_window:
    ST A7                     ; 29B6 ↑А
    ADDI saved_decimal_pairs  ; 29B7 +С
    ST A6                     ; 29B9 ↑А
    CALL copy_eight_byte_group ; 29BA ПВ
    RET                       ; 29BC ВВ

; Dispatch $2919 index $05
; Contract · For a $5x code, add three in all. Slot $29C5 tests digit ten on page $35.
route_subscript_token:
    ADDK 1                    ; 29BD +К

; Dispatch $2919 index $00
; Contract · For a $0x or $1x code, add two in all. Slot $29C4 selects the current expression byte.
select_push_expression:
    ADDK 1                    ; 29BE +К

; Dispatch $2919 index $02
; Contract · For a $2x code, add one. Slot $29C3 routes the low digit to a separate operand table.
route_field_token:
    ADDK 1                    ; 29BF +К

; Dispatch $2919 index $03
; Contract · A $3x code enters with ACC zero and reaches $35B0. The preceding entries add one, two or three to select the other page $35 actions.
route_expression_action:
    DISPATCH $35              ; 29C0 ПК
    .byte lo(decode_expression_operator) ; 29C2 dispatch offset
    .byte lo(dispatch_operand_action) ; 29C3 dispatch offset
    .byte lo(dispatch_current_expression_byte) ; 29C4 dispatch offset
    .byte lo(test_operand_action_ten) ; 29C5 dispatch offset

; Contract · Class eight at $2919. Use slot $29C8 with ACC zero. Page $36 tests A4 before deciding whether to read a control byte.
route_class_eight:
    DISPATCH $36              ; 29C6 ПК
    .byte lo(dispatch_class_eight) ; 29C8 dispatch offset

; Dispatch $2919 index $09
bias_execution_selector:
    ADDK 1                    ; 29C9 +К

; Dispatch $2919 index $0A
select_store_current_byte:
    ADDK 1                    ; 29CA +К

; Dispatch $2919 index $0B
route_marked_expression:
    DISPATCH $37              ; 29CB ПК
    .byte lo(dispatch_marked_expression) ; 29CD dispatch offset
    .byte lo(dispatch_plain_operator) ; 29CE dispatch offset
    .byte lo(tag_evaluation_selector) ; 29CF dispatch offset

; Dispatch $2919 index $0C
select_class_c_record:
    ADDK 1                    ; 29D0 +К

; Dispatch $2919 index $0D
; Contract · For a $Dx code, add one. Slot $29D5 passes A4 to $384C. END and ALGOL assignment differ in that low digit.
select_save_operand_class:
    ADDK 1                    ; 29D1 +К

; Dispatch $2919 index $0E
route_marked_operand:
    DISPATCH $38              ; 29D2 ПК
    .byte lo(dispatch_marked_operand) ; 29D4 dispatch offset
    .byte lo(tag_operand_class) ; 29D5 dispatch offset
    .byte lo(decode_class_c_record) ; 29D6 dispatch offset

; Contract · Restore the pair at $68 before marking the workspace active.
pop_pair_with_68:
    ADDI $68                  ; 29D7 +С
    CALL pop_pair             ; 29D9 ПВ
    ADDK 1                    ; 29DB +К
    ST [workspace_mode]       ; 29DC ↑Я
    ADDK 1                    ; 29DE +К
    ST [workspace_flag]       ; 29DF ↑Я
    RET                       ; 29E1 ВВ

; Contract · Advance the pointer whose low byte is at $71 by two.
write_record_address:
    ADDI $52                  ; 29E2 +С
    CALL advance_pointer_by_digit ; 29E4 ПВ
    ADDI $85                  ; 29E6 +С
    CALL store_pair_indirect  ; 29E8 ПВ
    RET                       ; 29EA ВВ

; Contract · Add the expression state to the incoming tag bits, save in BE and fall into $29EE. The caller at $30A5 supplies B8. Pointer six still addresses the start of the translated record.
select_expression_record:
    ADD [expression_state]    ; 29EB +Я
    ST BE                     ; 29ED ↑В

; observed · Copy a pointer, append BE and pass the next pair to the writer
; Contract · Save the start in eight. Append BE and pointer six, high byte first, through three. Advance three by three on success and return zero. The low address at $0E1E becomes a token in the empty-name diagnostic.
append_expression_record:
    CALL copy_pointer_three_to_eight ; 29EE ПВ
    ADD BE                    ; 29F0 +В
    CALL append_byte          ; 29F1 ПВ
    ADDI pointer_6_high       ; 29F3 +С
    CALL append_pair          ; 29F5 ПВ
    RET                       ; 29F7 ВВ

; Contract · Keep control_flags in A6 for the selector-count comparison.
compare_selector_count:
.scope
.reg formal_control, A6
    ADD [control_flags]       ; 29F8 +Я
    ST formal_control         ; 29FA ↑А
    ADD [selector_count]      ; 29FB +Я
    SUB.L formal_control      ; 29FD −МА
    SUBK 1                    ; 29FE −К
    RET                       ; 29FF ВВ
.endscope

; Focus · Expression mode · Track B6 through the execution tests.
.org $2A00

; Contract · Save expression_mode in B6. Add $60 to the descriptor
;   at $4A. Values $A0…$B8 become indices 0…24 at $2A09. The selected
;   offset leads into page $2C with ACC zero. For $A5 see the forward
;   patch in sep-naked. $B8 selects the attribute test in bridge-sub-change.
dispatch_grammar_action:
    ADD [expression_mode]     ; 2A00 +Я
    ST B6                     ; 2A02 ↑В
    ADD [workspace_offset]    ; 2A03 +Я
    ADDI $60                  ; 2A05 +С
    DISPATCH $2C              ; 2A07 ПК
    .byte lo(open_translation_block) ; 2A09 dispatch offset
    .byte lo(append_numeric_text_tag) ; 2A0A dispatch offset
    .byte lo(execution_add_expression_state) ; 2A0B dispatch offset
    .byte lo(open_forward_patch) ; 2A0C dispatch offset
    .byte lo(prepare_workspace_push) ; 2A0D dispatch offset from $2A07
    .byte lo(patch_to_translation_end) ; 2A0E dispatch offset
    .byte lo(decrement_before_translation) ; 2A0F dispatch offset
    .byte lo(append_tagged_expression) ; 2A10 dispatch offset from $2A07
    .byte lo(restore_stacked_code) ; 2A11 dispatch offset
    .byte lo(retreat_workspace_pointer) ; 2A12 dispatch offset
    .byte lo(test_workspace_ready) ; 2A13 dispatch offset
    .byte lo(reset_workspace_selector) ; 2A14 dispatch offset
    .byte lo(count_selector_or_report) ; 2A15 dispatch offset
    .byte lo(pop_pair_with_76) ; 2A16 dispatch offset
    .byte lo(push_byte_with_selector_count) ; 2A17 dispatch offset
    .byte lo(restore_selector_count) ; 2A18 dispatch offset
    .byte lo(select_record_append) ; 2A19 dispatch offset
    .byte lo(select_scope_restore) ; 2A1A dispatch offset
    .byte lo(select_name_lookup) ; 2A1B dispatch offset
    .byte lo(dispatch_dimension_action) ; 2A1C dispatch offset
    .byte lo(dispatch_translation_record) ; 2A1D dispatch offset
    .byte lo(replace_translation_marker) ; 2A1E dispatch offset
    .byte lo(set_execution_class) ; 2A1F dispatch offset
    .byte lo(select_class_check) ; 2A20 dispatch offset
    .byte lo(select_attribute_check) ; 2A21 dispatch offset

; Contract · With ACC zero, BC counts loop boundaries crossed in the backward name search. A nonzero count with control bit four clear reports octal 0071 at the editor. All paths bind the record, including return from the diagnostic.
validate_label_crossing:
    SUB crossed_loops         ; 2A22 −В
; W2 is set on 0 minus 0. One or more crossed loops clear it.
; The later AND with $10 sets W1 for a direct jump and clears it
; for a SWITCH reference. Both records occur in switch-direct.
    BW2 .bind                 ; 2A23 УП2
    CALL test_control_bit_four ; 2A25 ПВ · jump-in
    BNW1 .bind                ; 2A27 УП0 · jump-in
    ADDI error_loop_entry     ; 2A29 +С · jump-in
    CALL report_with_editor_switch ; 2A2B ПВ · jump-in

.bind:
    CALL bind_name_record     ; 2A2D ПВ
    RET                       ; 2A2F ВВ

; Contract · Advance four over a two-byte link and consume bytes until
;   a tag above $7F. After $83 skip three more bytes and repeat. On the
;   other high tags use selector $C4 and return at $2A48. See the array
;   parameter call at $3B19.
scan_after_array_link:
    CALL advance_pointer_four_by_two ; 2A30 ПВ

scan_tagged_bytes:
    CALL consume_record_byte  ; 2A32 ПВ
    ADDI $7F                  ; 2A34 +С
    SUB BF                    ; 2A36 −В
    BW2 scan_tagged_bytes     ; 2A37 УП2
    ADD BF                    ; 2A39 +В
    XORI $83                  ; 2A3A ДС
    BNW1 load_pair_and_advance_with_c4 ; 2A3C УП0

; Contract · Pass $43 to advance pointer four by three. Scan to the next tag, skipping another three bytes for each $83. $2F3E calls this entry before scaling by seven. The scan also enters here from $2A3C.
skip_array_shape:
    ADDI $43                  ; 2A3E +С
    CALL advance_pointer_by_digit ; 2A40 ПВ
    JMP scan_tagged_bytes     ; 2A42 БП

load_pair_and_advance_with_c4:
    ADDI $C4                  ; 2A44 +С
    CALL advance_indirect_pointer ; 2A46 ПВ
    RET                       ; 2A48 ВВ

; Contract · Pop the saved control byte into control_flags.
pop_control_flags:
    CALL pop_stack_byte       ; 2A49 ПВ
    ST [control_flags]        ; 2A4B ↑Я
    RET                       ; 2A4D ВВ

; Contract · Tag BE with $20 before writing through pointer eight.
tag_pair_for_write:
    ADD BE                    ; 2A4E +В
    ORI $20                   ; 2A4F ∨

write_to_pair_eight:
    ST B0                     ; 2A51 ↑В

; Contract · Write the byte in B0 through the pair at $76.
write_pointed_byte_with_76:
    ADDI $76                  ; 2A52 +С
    CALL write_pointed_byte   ; 2A54 ПВ
    RET                       ; 2A56 ВВ

; inferred · Write the name tag with bit six set through pointer eight
; Contract · ACC zero. Leave the register unchanged and store BE OR $40
;   at the address in pointer eight via B0. Return at $2A56. The lookup
;   at $306A then marks the register itself with $C0.
mark_saved_name_tag:
    ADD name_tag              ; 2A57 +В
    ORI $40                   ; 2A58 ∨
    JMP write_to_pair_eight   ; 2A5A БП

; Contract · Split the control byte at $44 into class bits and count. Copy the reference class in B7 into $51 and return zero. A6 contains the original control. Used both by the translator and for named actuals at $3B8A.
unpack_reference_class:
    CALL unpack_expression_flags ; 2A5C ПВ
    ADD B7                    ; 2A5E +В
    ST [execution_mode]       ; 2A5F ↑Я
    RET                       ; 2A61 ВВ

; Contract · ACC zero on entry. Supply selector $46 so the actual-argument
;   and name readers retain the tag address in pointer six while moving
;   four to the control byte. Continue at $2A64.
remember_tag_address:
    ADDI (4 << 4) | 6         ; 2A62 +С

; Contract · Apply the pointer copy in ACC. Read the byte at four into
;   $46, advance four and put the next byte in $44. Return with the tag’s
;   low digit in B7, ACC zero and W1 reflecting a zero class.
fetch_tag_and_advance:
    CALL copy_pointer         ; 2A64 ПВ
    CALL read_pointer_four    ; 2A66 ПВ
    ST [tagged_code]          ; 2A68 ↑Я
    CALL advance_pointer_four ; 2A6A ПВ
    CALL read_pointer_four    ; 2A6C ПВ
    ST [control_flags]        ; 2A6E ↑Я
    ADD [tagged_code]         ; 2A70 +Я
    ANDI low_nibble_mask      ; 2A72 ∧
    ST B7                     ; 2A74 ↑В
    RET                       ; 2A75 ВВ

; Contract · With ACC zero compare the low nibbles of $51 and B7. If unequal, report octal 0060 and reset pointer four. If equal, check the Boolean flag at $2A86. Both successful paths leave ACC zero.
check_argument_class:
.scope
.reg formal_class, B7
    ADD [execution_mode]      ; 2A76 +Я
    SUB formal_class          ; 2A78 −В
    SUBK 1                    ; 2A79 −К
; The first subtraction wraps on an undershoot. The second subtracts
; one. W1 is set precisely when the difference has a nonzero low nibble.
    BW1 report_argument_mismatch ; 2A7A УП1
    CALL check_combined_bit_five ; 2A7C ПВ
    RET                       ; 2A7E ВВ
.endscope

; Entry · Zero input reports 0060. The bias of one from $2A8E gives 0061 when the Boolean flags disagree. Both use the shared pointer reset at $2A83.
report_argument_mismatch:
    ADDI $30                  ; 2A7F +С · argument-array

report_and_set_pointer_four:
    CALL report_with_editor_switch ; 2A81 ПВ · argument-array
    CALL set_pointer_four     ; 2A83 ПВ · argument-array
    RET                       ; 2A85 ВВ · argument-array

; Contract · Compare $3C (zero or $20) with bit five of $44. The sum has bit five set only for a mismatch. Issue 0061 on mismatch, otherwise return at $2A91.
check_combined_bit_five:
    ADD [expression_bit_five] ; 2A86 +Я
    ADD [control_flags]       ; 2A88 +Я
    ANDI $20                  ; 2A8A ∧
    BW1 .done                 ; 2A8C УП1
    ADDK 1                    ; 2A8E +К · value-boolean
    JMP report_argument_mismatch ; 2A8F БП · value-boolean

.done:
    RET                       ; 2A91 ВВ

; Contract · Scan pointer four to a byte in $80…$8F. Skip $8E and its two link bytes, then scan the comment body a byte at a time. Return with BF holding the tag, B7 its low nibble, ACC zero and W1 clear. Pointer four still selects the tag.
find_declaration_tag:
    CALL peek_record_byte     ; 2A92 ПВ
    ADDI $7F                  ; 2A94 +С
    SUB BF                    ; 2A96 −В
    BW2 .advance              ; 2A97 УП2
; BF now exceeds $7F. Adding $70 carries for $90…$FF.
; The remaining sixteen codes encode a class in the low nibble.
    ADD BF                    ; 2A99 +В
    ADDI $70                  ; 2A9A +С
    BW2 .advance              ; 2A9C УП2
    ADD BF                    ; 2A9E +В
    ANDI low_nibble_mask      ; 2A9F ∧
    ST reference_class        ; 2AA1 ↑В
    ADD reference_class       ; 2AA2 +В
    XORI procedure_comment    ; 2AA3 ДС
    BNW1 .done                ; 2AA5 УП0
    ADDI (4 << 4) | 3         ; 2AA7 +С · comment-heading
    CALL advance_pointer_by_digit ; 2AA9 ПВ · comment-heading
    JMP find_declaration_tag  ; 2AAB БП · comment-heading

.advance:
    CALL advance_pointer_four ; 2AAD ПВ
    JMP find_declaration_tag  ; 2AAF БП

.done:
    RET                       ; 2AB1 ВВ

; Contract · Pop a big-endian word into four from the RAM stack. Zero
;   returns at $2ADC. Otherwise six gets the tag address, B7 the class
;   and $44 the control. Bit seven clear selects the VALUE checks at
;   $2ADD. The other path requires a name or the B6 exception. Errors
;   can print the spelling through six. Translation calls from $2D4A,
;   execution from $3B8C. Both consume the word even on error.
check_saved_formal:
    CALL pop_pointer_four     ; 2AB2 ПВ
    ADDI pointer_4_high       ; 2AB4 +С
    CALL test_pair_zero       ; 2AB6 ПВ
    BW1 .done                 ; 2AB8 УП1
    CALL remember_tag_address ; 2ABA ПВ
    CALL test_control_bit_seven ; 2ABC ПВ
    BW1 .check_argument       ; 2ABE УП1
    ADD [named_actual]        ; 2AC0 +Я
    SUBK 1                    ; 2AC2 −К
    BW2 .check_execution_mode ; 2AC3 УП2
; An unnamed argument with B6 zero reports 0073. With B6 nonzero,
; class two can proceed to the Boolean test. Other classes report
; the same diagnostic. In unit-pair X has class $F, in unit-pair-zero it has two.
    SUB B6                    ; 2AC5 −В
    BW2 .report_mode_error    ; 2AC6 УП2
    ADD B7                    ; 2AC8 +В
    XORI $02                  ; 2AC9 ДС
    BW1 .combine_flags        ; 2ACB УП1

.report_mode_error:
    ADDI $3B                  ; 2ACD +С · argument-element
    JMP report_and_set_pointer_four ; 2ACF БП · argument-element

.check_execution_mode:
; The intrinsic name SIN arrives as mode one in argument-sine.
; Reclassify it as four before comparing it with the formal class.
    ADD [actual_class]        ; 2AD1 +Я
    XORI $01                  ; 2AD3 ДС
    BNW1 .repeat              ; 2AD5 УП0
    ADDK 4                    ; 2AD7 +К · argument-sine
    ST [actual_class]         ; 2AD8 ↑Я · argument-sine

.repeat:
    CALL check_argument_class ; 2ADA ПВ

.done:
    RET                       ; 2ADC ВВ

; Entry · A VALUE expression goes directly to the Boolean test. A bare
;   name usually checks the class too. In sep-naked this compares W
;   with a stack byte. In sep-expr the same byte escapes that test.
.check_argument:
    ADD [named_actual]        ; 2ADD +Я
    XORI $00                  ; 2ADF ДС
    BW1 .combine_flags        ; 2AE1 УП1
; A named VALUE argument of class four reaches the count test.
; A nonzero low digit means there are arguments (value-function).
; Zero borrows on subtracting one. Skip class equality and check
; the Boolean bit directly. At RUN see $3BCB in nullary-number.
    ADD [actual_class]        ; 2AE3 +Я · value-array
    XORI function_class       ; 2AE5 ДС · value-array
    BNW1 .repeat              ; 2AE7 УП0 · value-array
    ADD [argument_count]      ; 2AE9 +Я · value-function
    SUBK 1                    ; 2AEB −К · value-function
    BW1 .repeat               ; 2AEC УП1 · value-function

.combine_flags:
    CALL check_combined_bit_five ; 2AEE ПВ
    RET                       ; 2AF0 ВВ

; Contract · Add $4E to $44 modulo 256 and store in both $44 and the byte at pointer four. Tag the pair and return to the reference update. The addition can carry out of the low nibble.
add_reference_arity:
    ADD [control_flags]       ; 2AF1 +Я
    ADD [selector_count]      ; 2AF3 +Я
    ST [control_flags]        ; 2AF5 ↑Я
    ADD [control_flags]       ; 2AF7 +Я
    CALL write_pointer_four   ; 2AF9 ПВ
    CALL tag_pair_for_write   ; 2AFB ПВ
    RET                       ; 2AFD ВВ
    .byte $38, $38            ; 2AFE unclassified

; Focus · Scientific functions · Compare the inverse sine and cosine entries.
.org $2B00
; Function names are contiguous. $2BA0 fetches letters and $2B90 reads
; the length in the low nibble. Bit four distinguishes the first 13 entries.
function_arcsin:
    .iskra "ARCSIN"           ; 2B00
function_arccos:
    .iskra "ARCCOS"           ; 2B06
function_arctan:
    .iskra "ARCTAN"           ; 2B0C
function_sh:
    .iskra "SH"               ; 2B12
function_ch:
    .iskra "CH"               ; 2B14
function_th:
    .iskra "TH"               ; 2B16
function_sqrt:
    .iskra "SQRT"             ; 2B18
function_exp:
    .iskra "EXP"              ; 2B1C
function_sin:
    .iskra "SIN"              ; 2B1F
function_cos:
    .iskra "COS"              ; 2B22
function_tan:
    .iskra "TAN"              ; 2B25
function_ln:
    .iskra "LN"               ; 2B28
function_abs:
    .iskra "ABS"              ; 2B2A
function_sign:
    .iskra "SIGN"             ; 2B2D
function_entier:
    .iskra "ENTIER"           ; 2B31
function_lengths:
    .byte $16                 ; 2B37 ARCSIN
    .byte $16                 ; 2B38 ARCCOS
    .byte $16                 ; 2B39 ARCTAN
    .byte $12                 ; 2B3A SH
    .byte $12                 ; 2B3B CH
    .byte $12                 ; 2B3C TH
    .byte $14                 ; 2B3D SQRT
    .byte $13                 ; 2B3E EXP
    .byte $13                 ; 2B3F SIN
    .byte $13                 ; 2B40 COS
    .byte $13                 ; 2B41 TAN
    .byte $12                 ; 2B42 LN
    .byte $13                 ; 2B43 ABS
    .byte $04                 ; 2B44 SIGN
    .byte $06                 ; 2B45 ENTIER

; Contract · Search backwards from pointer eight for the spelling at pointer ten, length $43. ACC initializes BB, BD clears and BC keeps its caller’s count. Return $80 in BB with the tag unpacked on a match, or the initial BB at a boundary. Uses A3, A4, BE and pointers four and twelve as scratch.
find_matching_name:
    ST name_match             ; 2B46 ↑В
    ST boundary_flag          ; 2B47 ↑В

.repeat:
    CALL previous_name_record ; 2B48 ПВ
    SUB spelling_length       ; 2B4A −А
    BNW1 .compare_state       ; 2B4B УП0
; Each row at pointer eight has a tag and a big-endian address.
; A zero length marks a boundary. $40 counts a loop and continues
; the search. Otherwise leave the caller’s initial match byte intact.
    ADD name_tag              ; 2B4D +В
    ANDI bound_edge_bit       ; 2B4E ∧
    ST boundary_flag          ; 2B50 ↑В
    ADD name_tag              ; 2B51 +В
    ANDI continue_search_bit  ; 2B52 ∧
    BNW1 .advance_count       ; 2B54 УП0
    RET                       ; 2B56 ВВ

.advance_count:
    ADD crossed_loops         ; 2B57 +В
    ADDK.ST 1                 ; 2B58 +К↑
    JMP .repeat               ; 2B59 БП

.compare_state:
; Subtract the record length, then one. W1 is clear exactly when
; the two lengths agree modulo 16. The search compares only the low nibbles.
    ADD [candidate_length]    ; 2B5B +Я
    SUB spelling_length       ; 2B5D −А
    SUBK 1                    ; 2B5E −К
    BW1 .repeat               ; 2B5F УП1
; Compare the spelling before pointer four with the bytes at ten.
; Use twelve as the moving copy of ten. Subtracting one sets W2
; for any nonzero byte difference, including a wrapped difference.
    ADDI (10 << 4) | 12       ; 2B61 +С
    CALL copy_pointer         ; 2B63 ПВ
    ADD [candidate_length]    ; 2B65 +Я
    ORI $40                   ; 2B67 ∨
    CALL retreat_pointer_by_digit ; 2B69 ПВ

.retry_read_pointer_four:
    CALL read_pointer_four    ; 2B6B ПВ
    ST A4                     ; 2B6D ↑А
    ADDI $7E                  ; 2B6E +С
    CALL read_pointed_byte    ; 2B70 ПВ
    SUB A4                    ; 2B72 −А
    SUBK 1                    ; 2B73 −К
    BW2 .repeat               ; 2B74 УП2
    CALL advance_pointer_four ; 2B76 ПВ
    ADDI $7F                  ; 2B78 +С
    CALL increment_pointer    ; 2B7A ПВ
    ADD spelling_length       ; 2B7C +А
    SUBK.ST 1                 ; 2B7D −К↑
    SUB spelling_length       ; 2B7E −А
    BNW1 .retry_read_pointer_four ; 2B7F УП0
    CALL unpack_name_tag      ; 2B81 ПВ
    ADDI $80                  ; 2B83 +С
    ST name_match             ; 2B85 ↑В
    RET                       ; 2B86 ВВ

; $2B00…36 holds the spellings end to end. Only the low nibble of
; each directory byte at $2B37…45 is a length. Bit four distinguishes
; the real functions through ABS from SIGN and ENTIER. For ABS, read
; $13 at $2B43, then A B S at $2B2A…2C. $10 + index $0C gives $1C.
; Contract · Called by $3033 with zero ACC and pointer ten on the spelling, $43 its length. Scan B3 = 0…14. Return $51 = 1 and $44 = type bit + B3 on a match, B3 = 15 on exhaustion. Changes B5, BE, A3, A4, pointer twelve and the two type bits on success. ACC zero at $2BC4. The caller retests B3.low + 1.
find_builtin_function:
    ST function_index         ; 2B87 ↑В
    ST spelling_offset        ; 2B88 ↑В

.check_table_index:
; ADDK sets W1 on low carry. The sentinel here is index fifteen.
    ADD function_index        ; 2B89 +В
    ADDK 1                    ; 2B8A +К
    BW1 .done                 ; 2B8B УП1
    ADDI lo(function_lengths) ; 2B8D +С
    ADD function_index        ; 2B8F +В
    TABLE                     ; 2B90 ТАБ
    ST directory_entry        ; 2B91 ↑В
    ST letters_left           ; 2B92 ↑А
    ADD directory_entry       ; 2B93 +В
    ST.L letters_left         ; 2B94 ↑МА
    ADD [candidate_length]    ; 2B95 +Я
    SUB letters_left          ; 2B97 −А
    SUBK 1                    ; 2B98 −К
    BW1 .next_spelling        ; 2B99 УП1
    ADDI (10 << 4) | 12       ; 2B9B +С
    CALL copy_pointer         ; 2B9D ПВ

.compare_letter:
    ADD spelling_offset       ; 2B9F +В
    TABLE                     ; 2BA0 ТАБ
    ST expected_letter        ; 2BA1 ↑А
    ADDI pointer_12_high      ; 2BA2 +С
    CALL read_pointed_byte    ; 2BA4 ПВ
    SUB expected_letter       ; 2BA6 −А
; After subtraction, a zero difference alone borrows on subtracting
; one. On mismatch skip the remaining letters, including this one.
    SUBK 1                    ; 2BA7 −К
    BW2 .next_spelling        ; 2BA8 УП2
    ADDI pointer_12_low       ; 2BAA +С
    CALL increment_pointer    ; 2BAC ПВ
    ADD spelling_offset       ; 2BAE +В
    ADDK.ST 1                 ; 2BAF +К↑
    ADD letters_left          ; 2BB0 +А
    SUBK.ST 1                 ; 2BB1 −К↑
    SUB letters_left          ; 2BB2 −А
    BNW1 .compare_letter      ; 2BB3 УП0
    ST [expression_bit_five]  ; 2BB5 ↑Я
    ADD directory_entry       ; 2BB7 +В
    ANDI $10                  ; 2BB8 ∧
    ST [expression_bit_four]  ; 2BBA ↑Я
    ADD [expression_bit_four] ; 2BBC +Я
    ADD function_index        ; 2BBE +В
    ST [control_flags]        ; 2BBF ↑Я
    ADDK 1                    ; 2BC1 +К
    ST [execution_mode]       ; 2BC2 ↑Я

.done:
    RET                       ; 2BC4 ВВ

.next_spelling:
    ADD function_index        ; 2BC5 +В
    ADDK.ST 1                 ; 2BC6 +К↑
    ADD spelling_offset       ; 2BC7 +В
    ADD letters_left          ; 2BC8 +А
    ST spelling_offset        ; 2BC9 ↑В
    JMP .check_table_index    ; 2BCA БП

; Contract · Step pointer eight back two bytes, copy that address into four, then retreat eight by one more byte for the tag. Skip bare $80 records. Return BE = tag, A3 = low nibble and ACC zero. Pointer four addresses the byte after the spelling.
previous_name_record:
    ADDI $82                  ; 2BCC +С
    CALL retreat_pointer_by_digit ; 2BCE ПВ
    ADDI $48                  ; 2BD0 +С
    CALL rewind_indirect_pointer ; 2BD2 ПВ
    ADDI $77                  ; 2BD4 +С
    CALL decrement_pointer    ; 2BD6 ПВ
    ADDI $76                  ; 2BD8 +С
    CALL read_pointed_byte    ; 2BDA ПВ
    ST name_tag               ; 2BDC ↑В
    ADD name_tag              ; 2BDD +В
    XORI $80                  ; 2BDE ДС
    BW1 previous_name_record  ; 2BE0 УП1
    ST spelling_length        ; 2BE2 ↑А
    ADD name_tag              ; 2BE3 +В
    ST.L spelling_length      ; 2BE4 ↑МА
    RET                       ; 2BE5 ВВ

; Contract · Split BE into B8, B9, BA and $3E as separate masks $80, $40, $20 and $10. Save pointer four in six. Fetch class and control into $46 and $44, leaving four on the control byte, B7 holding the class nibble and ACC zero.
unpack_name_tag:
    ADD name_tag              ; 2BE6 +В
    ANDI sign_bit             ; 2BE7 ∧
    ST unresolved_tag         ; 2BE9 ↑В
    ADD name_tag              ; 2BEA +В
    ANDI $40                  ; 2BEB ∧
    ST B9                     ; 2BED ↑В
    ADD name_tag              ; 2BEE +В
    ANDI $20                  ; 2BEF ∧
    ST BA                     ; 2BF1 ↑В
    ADD name_tag              ; 2BF2 +В
    ANDI $10                  ; 2BF3 ∧
    ST [saved_tag_bit_four]   ; 2BF5 ↑Я
    CALL remember_tag_address ; 2BF7 ПВ
    RET                       ; 2BF9 ВВ

; Contract · Read and advance pointer four before the next record operation.
consume_record_byte:
    CALL peek_record_byte     ; 2BFA ПВ
    CALL advance_pointer_four ; 2BFC ПВ
    RET                       ; 2BFE ВВ
    .byte $38                 ; 2BFF unclassified

; Focus · Stacked code · Follow the saved code and appended workspace pair.
.org $2C00
    .byte $26, $3B            ; 2C00 unclassified

; Contract · Open a block with ACC zero. Push and clear stacked_code, append $8B via pointer nine, then set thirteen to the address after it. Write this address back at that position, high byte first. Continue at append_expression_marker. The block entry at $3698 later replaces that self-reference.
open_translation_block:
    ADD [stacked_code]        ; 2C02 +Я
    CALL push_byte            ; 2C04 ПВ
    ST [stacked_code]         ; 2C06 ↑Я
    ADDI translation_block_tag ; 2C08 +С
    CALL append_translation_byte ; 2C0A ПВ
    ADDI (9 << 4) | 13        ; 2C0C +С
; Pointer thirteen now supplies the default link for declarations in
; this block. Compare $00A9 at the top level and $00B8 in formal-inner.
    CALL copy_pointer         ; 2C0E ПВ
    CALL append_pair_from_workspace ; 2C10 ПВ
    JMP append_expression_marker ; 2C12 БП

; Contract · Complete the record by appending pointer thirteen through nine. After $300E the tag and control are already there. On success $2C16 dispatches to the next workspace action with ACC zero. A2 ends at $81.
append_scope_link:
    CALL append_pair_from_workspace ; 2C14 ПВ

route_workspace_after_append:
    DISPATCH $23              ; 2C16 ПК
    .byte lo(advance_grammar_cursor) ; 2C18 dispatch offset

; Dispatch $2A07 index $01
append_numeric_text_tag:
    ADDI numeric_text_tag     ; 2C19 +С · precedes 39 and 33 in both 9+3 recordings

emit_translation_marker:
    CALL append_translation_byte ; 2C1B ПВ · list $92, DO $93/$94 and arithmetic IF $98/$99 also use this writer
    JMP route_workspace_after_append ; 2C1D БП

; Contract · Include the expression state when continuing the append operation.
execution_add_expression_state:
    ADD [expression_state]    ; 2C1F +Я
    JMP emit_translation_marker ; 2C21 БП

; Observed from $2A07. See a-syntax-7.
prepare_workspace_push:
    ADDK 4                    ; 2C23 +К

; Dispatch $2A07 index $03
open_forward_patch:
    CALL append_forward_address_tag ; 2C24 ПВ
    ST B0                     ; 2C26 ↑В
    BANK                      ; 2C27 УСП
    CALL push_and_clear_workspace_mode ; 2C28 ПВ
    JMP append_scope_link     ; 2C2A БП

; Dispatch $2A07 index $05
; Contract · Use the current end in nine as the little-endian target
;   for a forward patch. The delimiter action at $1854 enters with ACC
;   zero. On exit four still points into the call, which changes the next
;   formal search. Compare sep-copy and sep-naked.
patch_to_translation_end:
    ADDI (9 << 4) | 10        ; 2C2C +С
    CALL copy_pointer         ; 2C2E ПВ

; Contract · Pop pointer four from the RAM stack. Write the low byte of pointer ten there, advance four and write the high byte. The little-endian patch is distinct from the big-endian link at $2C14.
patch_forward_address:
    CALL pop_pointer_four     ; 2C30 ПВ
    ADD [pointer_10_low]      ; 2C32 +Я
    CALL write_pointer_four   ; 2C34 ПВ
    CALL advance_pointer_four ; 2C36 ПВ
    ADD [pointer_10_high]     ; 2C38 +Я
    CALL write_pointer_four   ; 2C3A ПВ
    JMP route_workspace_after_append ; 2C3C БП

; Dispatch $2A07 index $06
decrement_before_translation:
    SUBK 1                    ; 2C3E −К
    JMP append_numeric_text_tag      ; 2C3F БП

; Observed from $2A07. See a-syntax-4.
append_tagged_expression:
    CALL tag_pair_for_write   ; 2C41 ПВ
    ADD BE                    ; 2C43 +В
    ORI $10                   ; 2C44 ∨
    ST BE                     ; 2C46 ↑В
    CALL append_expression_record ; 2C47 ПВ
    JMP route_workspace_after_append ; 2C49 БП

; Contract · Pop the saved code into its workspace slot.
restore_stacked_code:
    CALL pop_stack_byte       ; 2C4B ПВ
    ST [stacked_code]         ; 2C4D ↑Я
    JMP route_workspace_after_append ; 2C4F БП

; Dispatch $2A07 index $09
retreat_workspace_pointer:
    ADDI $79                  ; 2C51 +С
    CALL decrement_pointer    ; 2C53 ПВ
    ADDI $78                  ; 2C55 +С
    CALL read_pointed_byte    ; 2C57 ПВ
    ORI sign_bit              ; 2C59 ∨
    JMP emit_translation_marker ; 2C5B БП

; Contract · Test readiness before retreating the workspace cursor.
test_workspace_ready:
    ADD [workspace_ready]     ; 2C5D +Я
    SUBK 1                    ; 2C5F −К
    BW2 retreat_workspace_pointer ; 2C60 УП2

append_expression_marker:
    ADDI $A2                  ; 2C62 +С
    JMP emit_translation_marker ; 2C64 БП

; Contract · Initialize selector_count from ACC and clear workspace_mode.
reset_workspace_selector:
    ST [selector_count]       ; 2C66 ↑Я
    ST [workspace_mode]       ; 2C68 ↑Я
    ADDI $83                  ; 2C6A +С
    CALL advance_pointer_by_digit ; 2C6C ПВ
    ADDI $77                  ; 2C6E +С
    CALL push_pair            ; 2C70 ПВ
    JMP route_workspace_after_append ; 2C72 БП

; Dispatch $2A07 index $0C
; Contract · With ACC zero, test the low carry of selector_count + 1 before writing $4E. At $0F report the current grammar position without changing the count. Otherwise reload and increment the byte. Both routes rejoin $2C16. In heading-sixteen the closing parenthesis produces 1070.
count_selector_or_report:
    ADD [selector_count]      ; 2C74 +Я
    ADDK 1                    ; 2C76 +К
    BW1 .report               ; 2C77 УП1
    ADD [selector_count]      ; 2C79 +Я
    ADDK.ST 1                 ; 2C7B +К↑
    JMP route_workspace_after_append ; 2C7C БП

.report:
    CALL report_pointer_across_banks ; 2C7E ПВ · heading-sixteen
    JMP route_workspace_after_append ; 2C80 БП · heading-sixteen

; Contract · Restore the pair at $76 before rewinding execution pointers.
pop_pair_with_76:
    ADDI $76                  ; 2C82 +С
    CALL pop_pair             ; 2C84 ПВ
    CALL previous_name_record ; 2C86 ПВ
    CALL unpack_name_tag      ; 2C88 ПВ
    SUB BA                    ; 2C8A −В
    BW2 .combine_flags        ; 2C8B УП2
    CALL compare_selector_count ; 2C8D ПВ
    BW1 select_execution_field ; 2C8F УП1

.repeat:
    CALL unpack_reference_class ; 2C91 ПВ
    JMP route_workspace_after_append ; 2C93 БП

.combine_flags:
    CALL add_reference_arity  ; 2C95 ПВ
    JMP .repeat               ; 2C97 БП

; Contract · Save the selector count across the following workspace operation.
push_byte_with_selector_count:
    ADD [selector_count]      ; 2C99 +Я
    CALL push_byte            ; 2C9B ПВ
    JMP route_workspace_after_append ; 2C9D БП

; Contract · Restore the selector count from the top stack byte.
restore_selector_count:
    CALL pop_stack_byte       ; 2C9F ПВ
    ST [selector_count]       ; 2CA1 ↑Я
    JMP route_workspace_after_append ; 2CA3 БП

; Dispatch $2A07 index $13
; Contract · With ACC zero, current_byte selects one of five offsets at $2CA9. For COMMON X(2,2), save the record (0), scan 2 (4), exchange (1), scan 2 (4), multiply (2), then store the decoded product (3). Each action resumes the workspace loop.
dispatch_dimension_action:
    ADD [current_byte]        ; 2CA5 +Я
    DISPATCH $2C              ; 2CA7 ПК
    .byte lo(start_dimension_record) ; 2CA9 dispatch offset
    .byte lo(hold_first_extent) ; 2CAA dispatch offset from $2CA7
    .byte lo(multiply_extents) ; 2CAB dispatch offset from $2CA7
    .byte lo(store_decoded_dimension) ; 2CAC dispatch offset from $2CA7
    .byte lo(prepare_dimension_scan) ; 2CAD dispatch offset from $2CA7

; Contract · Start the dimension record by saving pointer nine in pointer five. Append the workspace pair and continue at $2CB4. The subsequent scans change the count and digit groups.
start_dimension_record:
    ADDI (9 << 4) | 5         ; 2CAE +С
    CALL copy_pointer         ; 2CB0 ПВ
    CALL append_pair_from_workspace ; 2CB2 ПВ
    JMP append_scope_link     ; 2CB4 БП

; Entry · After scanning the first COMMON extent, save it in the second digit group so the next scan can reuse the first. Enter $38FC past the division setup. RET restores П9.
hold_first_extent:
    CALL swap_for_next_operand ; 2CB6 ПВ · common-row
    JMP route_workspace_after_append ; 2CB8 БП · common-row

; Entry · The two scans supply the factors. Reuse arithmetic mode $30 across banks. COMMON X(2,2) leaves four for $2CBE. Resume the workspace loop with the product in the active group.
multiply_extents:
    CALL multiply_path        ; 2CBA ПВ · common-row
    JMP route_workspace_after_append ; 2CBC БП · common-row

; Observed from $2CA7. See f-common-integer.
; Entry · Decode the active digit group into the size pair at $7E:$7F. Selector $C5 writes the pair through pointer five. In common-row the two bytes are $00 $04.
store_decoded_dimension:
    CALL decode_dimension     ; 2CBE ПВ
    ADDI $C5                  ; 2CC0 +С
    CALL store_pair_indirect  ; 2CC2 ПВ
    JMP route_workspace_after_append ; 2CC4 БП

; Observed from $2CA7. See f-common-integer.
; Entry · Copy pointer ten to two. Pass six to П10 for a six-digit scan, then increment selector_count once per extent via $2C74.
prepare_dimension_scan:
    ADDI $A2                  ; 2CC6 +С
    CALL copy_pointer         ; 2CC8 ПВ
    ADDI $06                  ; 2CCA +С
    BANK                      ; 2CCC УСП
    CALL set_precision_and_scan ; 2CCD ПВ
    JMP count_selector_or_report ; 2CCF БП

; Contract · With ACC zero retreat pointer nine, then overwrite the preceding translation byte with $47 and advance again via $21EB. In repeat-two the $2A from the source becomes $C2. The normal space check still applies to the replacement.
replace_translation_marker:
    ADDI pointer_9_low        ; 2CD1 +С
    CALL decrement_pointer    ; 2CD3 ПВ
    ADD [current_byte]        ; 2CD5 +Я
    JMP emit_translation_marker ; 2CD7 БП

; Contract · Use the current byte as the next execution mode.
set_execution_class:
    ADD [current_byte]        ; 2CD9 +Я
    ST [execution_mode]       ; 2CDB ↑Я
    JMP route_workspace_after_append ; 2CDD БП

; Dispatch $2A07 index $10
select_record_append:
    ADDK 1                    ; 2CDF +К

; Contract · Index zero from $2A1D selects the action in current_byte
;   via $2D00. With index one from $2CDF instead append that byte and
;   the address in pointer thirteen via $2DF6. Both destinations start
;   with ACC zero.
dispatch_translation_record:
    DISPATCH $2D              ; 2CE0 ПК
    .byte lo(dispatch_record_operation) ; 2CE2 dispatch offset
    .byte lo(append_argument_and_address) ; 2CE3 dispatch offset

; Dispatch $2A07 index $11
; Contract · Four increments select $2CEE. Restore the enclosing scope.
;   Enter with ACC zero and dispatch at $2CE8. The offset is in page $2E.
select_scope_restore:
    ADDK 1                    ; 2CE4 +К

; Dispatch $2A07 index $12
; Contract · Three increments select $2CED. Resolve a source name.
;   Enter with ACC zero and dispatch at $2CE8. The offset is in page $2E.
select_name_lookup:
    ADDK 1                    ; 2CE5 +К

; Dispatch $2A07 index $17
; Contract · Two increments select $2CEC. Compare the execution class.
;   Enter with ACC zero and dispatch at $2CE8. The offset is in page $2E.
select_class_check:
    ADDK 1                    ; 2CE6 +К

; Dispatch $2A07 index $18
; Contract · One increment selects $2CEB. Compare the high digits.
;   Enter with ACC zero and dispatch at $2CE8. The offset is in page $2E.
select_attribute_check:
    ADDK 1                    ; 2CE7 +К

select_execution_field:
    DISPATCH $2E              ; 2CE8 ПК
    .byte lo(report_grammar_position) ; 2CEA dispatch offset from $2CE8
    .byte lo(compare_grammar_attribute) ; 2CEB dispatch offset
    .byte lo(check_execution_class) ; 2CEC dispatch offset
    .byte lo(resolve_source_name) ; 2CED dispatch offset
    .byte lo(restore_enclosing_scope) ; 2CEE dispatch offset

; Contract · With ACC zero, keep the full control at $44 in A6. Copy its $20 bit to $3C, its $10 bit to $3D and its low digit to selector_count. Return zero. Reading the INTEGER result of P therefore clears the pending real bit even after a diagnostic.
unpack_expression_flags:
    ADD [control_flags]       ; 2CEF +Я
    ST A6                     ; 2CF1 ↑А
    ADD A6                    ; 2CF2 +А
    ANDI $20                  ; 2CF3 ∧
    ST [expression_bit_five]  ; 2CF5 ↑Я
    ADD A6                    ; 2CF7 +А
    ANDI $10                  ; 2CF8 ∧
    ST [pending_real]         ; 2CFA ↑Я
    ADD.L A6                  ; 2CFC +МА
    ST [selector_count]       ; 2CFD ↑Я
    RET                       ; 2CFF ВВ

; Focus · Execution dispatch · Inspect the current byte before the page transfer.
.org $2D00

; Contract · The current byte selects a record operation, including count changes and field advancement.
dispatch_record_operation:
    ADD [current_byte]        ; 2D00 +Я
    DISPATCH $2D              ; 2D02 ПК
    .byte lo(append_expression_header) ; 2D04 dispatch offset from $2D02
    .byte lo(select_formal_for_actual) ; 2D05 dispatch offset from $2D02
    .byte lo(reject_self_argument) ; 2D06 dispatch offset from $2D02
    .byte lo(increment_execution_count) ; 2D07 dispatch offset from $2D02
    .byte lo(decrement_execution_count) ; 2D08 dispatch offset from $2D02
    .byte lo(compare_selector_count_with_1) ; 2D09 dispatch offset
    .byte lo(advance_field_pointer) ; 2D0A dispatch offset from $2D02
    .byte lo(push_pair_with_79) ; 2D0B dispatch offset
    .byte lo(restore_pointer_and_write) ; 2D0C dispatch offset
    .byte lo(copy_pointer_with_9a) ; 2D0D dispatch offset
    .byte lo(translate_fortran_return) ; 2D0E dispatch offset from $2D02
    .byte lo(check_execution_tag) ; 2D0F dispatch offset from $2D02
    .byte lo(save_declaration_scope) ; 2D10 dispatch offset from $2D02
    .byte lo(check_expression_class) ; 2D11 dispatch offset
    .byte lo(mark_execution_control) ; 2D12 dispatch offset from $2D02
    .byte lo(terminate_immediate_output) ; 2D13 dispatch offset from $2D02

; Observed from $2D02. See a-diagnostic-10.
append_expression_header:
    ADDI $80                  ; 2D14 +С
    CALL append_translation_byte ; 2D16 ПВ
    ADD [expression_mode]     ; 2D18 +Я

; Entry · Append ACC via pointer nine, then dispatch to the next grammar
;   position. A header supplies the expression mode. Direct output supplies $24.
append_translation_tail:
    CALL append_translation_byte ; 2D1A ПВ

; Entry · Index zero at $2D1E returns the record actions to the
;   grammar cursor in П9. No return address is pushed.
advance_after_record_action:
    DISPATCH $23              ; 2D1C ПК
    .byte lo(advance_grammar_cursor) ; 2D1E dispatch offset

; Observed from $2D02. See f-diagnostic-4.
; Entry · If four is zero, save a null formal. Otherwise check the
;   count against the callee’s control byte through $1F82. The selector
;   at $2D28 crosses from П9 to П10.
select_formal_for_actual:
    ADDI pointer_4_high       ; 2D1F +С
    CALL test_pair_zero       ; 2D21 ПВ
    BW1 save_formal_and_callee ; 2D23 УП1
    ST B0                     ; 2D25 ↑В
    DISPATCH $1F              ; 2D26 ПК
    .byte lo(check_formal_limit) ; 2D28 dispatch offset from $2D26

; Observed from $1F9F. See a-reference.
; Entry · Search forward through four for a non-comment tag. No
;   check confines the scan to the heading. In sep-naked it begins at
;   $0116 and finds $85 at $0FFE. Return from $2AB1 to the saves below.
scan_formal_tag:
    CALL find_declaration_tag ; 2D29 ПВ

; Entry · Push four and five, in that order. Copy the formal address
;   into six and then five. The top word is the saved callee, with the
;   formal beneath. Compare $2D3D and $2AB2.
save_formal_and_callee:
    ADDI $6F                  ; 2D2B +С
    CALL push_pair            ; 2D2D ПВ
    ADDI $71                  ; 2D2F +С
    CALL push_pair            ; 2D31 ПВ
    ADDI (4 << 4) | 6         ; 2D33 +С
    CALL copy_pointer         ; 2D35 ПВ

copy_execution_pointer:
    ADDI (6 << 4) | 5         ; 2D37 +С
    CALL copy_pointer         ; 2D39 ПВ
    JMP advance_after_record_action ; 2D3B БП

; Observed from $2D02. See f-diagnostic-4.
; Entry · Pop pointer five, then compare it with pointer six. Equality in argument-self enters $2D47 and reports the position. A difference restores pointer four instead.
reject_self_argument:
    ADDI $70                  ; 2D3D +С
    CALL pop_pair             ; 2D3F ПВ
    ADDI $56                  ; 2D41 +С
    CALL compare_pointer_equality ; 2D43 ПВ
    BNW1 finish_actual_argument ; 2D45 УП0
    DISPATCH $2E              ; 2D47 ПК · argument-self
    .byte lo(report_grammar_position) ; 2D49 dispatch offset from $2D47

; Entry · After the callee check, compare the actual with the saved
;   formal. Return from $2AB2 and resume the grammar through $2D1C.
finish_actual_argument:
    CALL check_saved_formal   ; 2D4A ПВ
    JMP advance_after_record_action ; 2D4C БП

; Observed from $2D02. See a-syntax-3.
increment_execution_count:
    ADD [execution_count]     ; 2D4E +Я
    ADDK.ST 1                 ; 2D50 +К↑
    JMP advance_after_record_action ; 2D51 БП

; Observed from $2D02. See a-syntax-7.
decrement_execution_count:
    ADD [execution_count]     ; 2D53 +Я
    SUBK.ST 1                 ; 2D55 −К↑
    JMP advance_after_record_action ; 2D56 БП

; Contract · Only a count of one continues through the following selector path.
compare_selector_count_with_1:
    ADD [selector_count]      ; 2D58 +Я
    SUBK 1                    ; 2D5A −К
    BNW1 advance_after_record_action ; 2D5B УП0
    ADDI $08                  ; 2D5D +С
    CALL advance_pointer_by_digit ; 2D5F ПВ
    ADD [selector_count]      ; 2D61 +Я
    SUBK.ST 1                 ; 2D63 −К↑
    ADDI $68                  ; 2D64 +С
    CALL pop_pair             ; 2D66 ПВ
    JMP advance_after_record_action ; 2D68 БП

; Observed from $2D02. See a-control-0.
advance_field_pointer:
    ADDI $9A                  ; 2D6A +С
    CALL copy_pointer         ; 2D6C ПВ
    ADDI $A4                  ; 2D6E +С
    CALL advance_pointer_by_digit ; 2D70 ПВ

route_operand_stack_read:
    DISPATCH $2C              ; 2D72 ПК
    .byte lo(patch_forward_address) ; 2D74 dispatch offset

; Contract · Stack the pair ending at $79 before the page $2C dispatch.
push_pair_with_79:
    ADDI $79                  ; 2D75 +С
    CALL push_pair            ; 2D77 ПВ
    DISPATCH $2C              ; 2D79 ПК
    .byte lo(execution_add_expression_state) ; 2D7B dispatch offset

; Dispatch $2D02 index $08
restore_pointer_and_write:
    CALL pop_pointer_four     ; 2D7C ПВ
    ADD [expression_state]    ; 2D7E +Я
    CALL write_pointer_four   ; 2D80 ПВ
    JMP advance_after_record_action ; 2D82 БП

; Contract · Copy pointers using selector $9A before reading the next field.
copy_pointer_with_9a:
    ADDI (9 << 4) | 10        ; 2D84 +С
    CALL copy_pointer         ; 2D86 ПВ
    ADD [workspace_ready]     ; 2D88 +Я
    XORI $00                  ; 2D8A ДС
    BW1 route_operand_stack_read ; 2D8C УП1
    ADDI $7B                  ; 2D8E +С
    CALL decrement_pointer    ; 2D90 ПВ
    JMP route_operand_stack_read ; 2D92 БП

; Entry · Action ten at $2D02 translates FORTRAN RETURN before RUN.
;   Append $8A through nine, save thirteen in six and start the name
;   scan at three. A unit boundary completes the address through $2270.
;   An open DO instead repeats the copy at $2DAA. See trainer-return.md.
translate_fortran_return:
    CALL append_forward_address_tag ; 2D94 ПВ
    ADDI (13 << 4) | 6        ; 2D96 +С
    CALL copy_pointer         ; 2D98 ПВ
    CALL copy_pointer_three_to_eight ; 2D9A ПВ

; Entry · Retreat eight by one three-byte record. Skip $80 records
;   and names with a nonzero length. Pointer four holds the address
;   in the record. Test the first zero-length tag without skipping $40.
find_return_boundary:
    CALL previous_name_record ; 2D9C ПВ
    SUB spelling_length       ; 2D9E −А
    BNW1 find_return_boundary ; 2D9F УП0 · $9C is also the instruction below
; Entry · $2DAE re-enters at the operand of the preceding branch.
;   With ACC zero add the low digit of RAM[PAGE:A4]. At most fifteen
;   plus a zero-length tag cannot carry into its high digit.
.overlap $2DA0
    ADD.L [A4]                ; 2DA0 +М(А) · add_digit_before_scope_test
    ADD name_tag              ; 2DA1 +В
    ANDI open_do_tag          ; 2DA2 ∧
    BNW1 recopy_open_do_address ; 2DA4 УП0 · $40 loops, $00 appends the unit address
    CALL append_reference_address ; 2DA6 ПВ
    JMP advance_after_record_action ; 2DA8 БП

; Entry · Copy four to six. Neither name_tag nor the scan pointer
;   changes. The jump enters $2DA0, so no further tag is fetched.
;   In route-main-early the $40 test repeats every 28 instructions.
recopy_open_do_address:
    ADDI (4 << 4) | 6         ; 2DAA +С
    CALL copy_pointer         ; 2DAC ПВ
    JMP add_digit_before_scope_test ; 2DAE БП
    .byte $38                 ; 2DB0 unclassified

; Contract · Emit the space in ACC, then zero $7E:$7F on the observed path. This makes the literal the only item. Return to $3D8A.
space_before_literal:
    CALL write_character_across_banks ; 2DB1 ПВ
    ST [items_left_high]      ; 2DB3 ↑Я
    ST [items_left_low]       ; 2DB5 ↑Я
    RET                       ; 2DB7 ВВ

; Observed from $2D02. See f-diagnostic-4.
check_execution_tag:
    ADD B6                    ; 2DB8 +В
    SUBK 1                    ; 2DB9 −К
    BW2 reset_execution_pointer ; 2DBA УП2
    ADD [control_flags]       ; 2DBC +Я
    ANDI $C0                  ; 2DBE ∧
    XORI $80                  ; 2DC0 ДС
    BW1 reset_execution_pointer ; 2DC2 УП1
    ADDI $43                  ; 2DC4 +С
    CALL advance_pointer_by_digit ; 2DC6 ПВ
    JMP copy_execution_pointer ; 2DC8 БП

reset_execution_pointer:
    CALL set_pointer_four     ; 2DCA ПВ
    JMP copy_execution_pointer ; 2DCC БП

; Observed from $2D02. See a-diagnostic-10.
; Entry · Set thirteen to the translation cursor in nine. If the class at $51 is four supply $10 to append_tagged_pair, otherwise enter it with zero. The end-of-scope search at $2E0B will restore thirteen.
save_declaration_scope:
    ADDI (9 << 4) | 13        ; 2DCE +С
    CALL copy_pointer         ; 2DD0 ПВ
    ADD [execution_mode]      ; 2DD2 +Я
    XORI $04                  ; 2DD4 ДС
    BNW1 append_tagged_pair   ; 2DD6 УП0
    ADDI $10                  ; 2DD8 +С
    JMP append_tagged_pair    ; 2DDA БП

; Contract · With ACC zero read a little-endian address through pointer two and advance it twice. Store the first byte at $6F. Return the second in BF and ACC so the caller can store the high byte. Used by the COMMENT record at $36C1.
fetch_and_store_pointer_low:
    CALL begin_load_bf_from_pointer_two ; 2DDC ПВ
    CALL load_bf_into_pointer_4_low ; 2DDE ПВ
    ADD BF                    ; 2DE0 +В
    RET                       ; 2DE1 ВВ

; Contract · A Boolean reference has bit five at $3C. Mark it by storing $80 at $3B. A zero class leaves the marker untouched. Both routes continue through the workspace loop. Compare types-mixed and types-reverse.
check_expression_class:
    ADD [boolean_class]       ; 2DE2 +Я
    XORI $00                  ; 2DE4 ДС
    BW1 advance_after_record_action ; 2DE6 УП1
    ADDI mark_boolean         ; 2DE8 +С
    ST [boolean_marker]       ; 2DEA ↑Я
    JMP advance_after_record_action ; 2DEC БП

; Observed from $2D02. See a-diagnostic-10.
mark_execution_control:
    CALL mark_saved_name_tag  ; 2DEE ПВ
    JMP advance_after_record_action ; 2DF0 БП

; Entry · The $0F argument at $1691 selects this path with ACC zero.
;   Append a dollar sign to end the translated list. The operator typed
;   only the closing parenthesis. See instant-print-sum at $00AF.
terminate_immediate_output:
    ADDI $24                  ; 2DF2 +С
    JMP append_translation_tail ; 2DF4 БП

; Contract · Append the grammar argument and the two bytes of pointer
;   thirteen to the name records through pointer three. For DO this
;   makes a $40 tag and the saved unit address. Later names follow
;   this marker until its numbered statement closes the loop.
append_argument_and_address:
    ADD [current_byte]        ; 2DF6 +Я

append_tagged_pair:
    CALL append_byte          ; 2DF8 ПВ
    ADDI pointer_13_high      ; 2DFA +С
    CALL append_pair          ; 2DFC ПВ
    JMP advance_after_record_action ; 2DFE БП

; Focus · Appending operands · Follow the pointer flag and saved BE.
.org $2E00

check_pointer_flag:
    ADD [pointer_flag]        ; 2E00 +Я
    SUBK 1                    ; 2E02 −К
    BW1 advance_after_declaration ; 2E03 УП1
    DISPATCH $28              ; 2E05 ПК
    .byte lo(report_and_reset_precision) ; 2E07 dispatch offset

; Contract · Append a name record with the incoming tag. Walk backward by whole records until the low digit of a tag is zero. Restore pointer three from eight and thirteen from the link in four. Start reading the following records at three plus three in seven. Pass zero also saves nine in eight and fourteen.
restore_enclosing_scope:
    ST BE                     ; 2E08 ↑В
    CALL append_expression_record ; 2E09 ПВ

.repeat:
    CALL previous_name_record ; 2E0B ПВ
    SUB A3                    ; 2E0D −А
    BNW1 .repeat              ; 2E0E УП0
    ADDI (8 << 4) | 3         ; 2E10 +С
    CALL copy_pointer         ; 2E12 ПВ
    ADDI (4 << 4) | 13        ; 2E14 +С
    CALL copy_pointer         ; 2E16 ПВ
    ADDI (3 << 4) | 7         ; 2E18 +С
    CALL copy_pointer         ; 2E1A ПВ
    ADDI $73                  ; 2E1C +С
    CALL advance_pointer_by_digit ; 2E1E ПВ
    ADD [current_byte]        ; 2E20 +Я
    SUBK 1                    ; 2E22 −К
    BW2 read_next_declaration_tag ; 2E23 УП2
    ADDI (9 << 4) | 8         ; 2E25 +С
    CALL copy_pointer         ; 2E27 ПВ
    ADDI (9 << 4) | 14        ; 2E29 +С
    CALL copy_pointer         ; 2E2B ПВ

; Contract · Read through pointer seven and advance it once. Zero terminates the list. Otherwise decode the tag into B registers, copy pointer six to five and use current_byte to dispatch at $2E47. Continue at $2F11 for the next tag.
read_next_declaration_tag:
    ADDI pointer_7_high       ; 2E2D +С
    CALL read_pointed_byte    ; 2E2F ПВ
    ST name_tag               ; 2E31 ↑В
    ADDI pointer_7_low        ; 2E32 +С
    CALL increment_pointer    ; 2E34 ПВ
    SUB name_tag              ; 2E36 −В
    BW2 .add_current_byte     ; 2E37 УП2
    ADDI $47                  ; 2E39 +С
    CALL advance_indirect_pointer ; 2E3B ПВ
    CALL unpack_name_tag      ; 2E3D ПВ
    ADD name_tag              ; 2E3F +В
; The last nonzero tag survives in B2 in common-pad. $3EBE copies
; it to the otherwise unread header of each unassigned slot. A
; partial overwrite exposes that byte on readback.
    ST B2                     ; 2E40 ↑В
    ADDI (6 << 4) | 5         ; 2E41 +С
    CALL copy_pointer         ; 2E43 ПВ
    ADD [current_byte]        ; 2E45 +Я
    DISPATCH $2F              ; 2E47 ПК
    .byte lo(route_storage_tag) ; 2E49 dispatch offset
    .byte lo(scan_next_declaration) ; 2E4A dispatch offset from $2E47 · КОД heading
    .byte lo(advance_declaration_pass) ; 2E4B dispatch offset from $2E47
    .byte lo(resolve_argument_record) ; 2E4C dispatch offset
    .byte lo(advance_declaration_pass) ; 2E4D dispatch offset from $2E47
    .byte lo(resolve_external_reference) ; 2E4E dispatch offset
    .byte lo(append_label_attribute) ; 2E4F dispatch offset

.add_current_byte:
    ADD [current_byte]        ; 2E50 +Я
    SUBK 1                    ; 2E52 −К
    BW2 advance_after_declaration ; 2E53 УП2
; End of pass zero. Reload the saved end even when no $2F1C ran.
; In common-row this restores $00FD and the bounds overlap X(2,1).
    ADDI (9 << 4) | 8         ; 2E55 +С
    CALL copy_pointer         ; 2E57 ПВ

; Entry · Compare pointer three with $0E01, the empty descriptor stack.
;   Each pair changes the low byte by two. With 128 still pending it is
;   $0F01, so $2E5D falls through and only $2E63 detects the difference.
;   On equality copy the final end from eight to nine and test pointer_flag.
reserve_pending_records:
    ADD [pointer_3_low]       ; 2E59 +Я
    XORI $01                  ; 2E5B ДС
    BNW1 assign_pending_record ; 2E5D УП0
    ADD [pointer_3_high]      ; 2E5F +Я
    XORI $0E                  ; 2E61 ДС
    BNW1 assign_pending_record ; 2E63 УП0
    ADDI (8 << 4) | 9         ; 2E65 +С
    CALL copy_pointer         ; 2E67 ПВ
    JMP check_pointer_flag    ; 2E69 БП
    .byte $38                 ; 2E6B unclassified

; Contract · Compare B2 with the zero marker $40 across banks.
check_zero_exponent_code:
    BANK                      ; 2E6C УСП
    CALL check_zero_exponent  ; 2E6D ПВ
    RET                       ; 2E6F ВВ

; Entry · Pop the top descriptor address into five, moving three down by
;   two. Write pointer eight at descriptor + 2. Add seven to eight, carrying
;   into the page at $203C if necessary. Repeat with ACC zero at $2E59.
assign_pending_record:
    ADDI $71                  ; 2E70 +С
    CALL read_pair_backwards  ; 2E72 ПВ
    CALL write_record_address ; 2E74 ПВ
    ADDI $87                  ; 2E76 +С
    CALL advance_pointer_by_digit ; 2E78 ПВ
    JMP reserve_pending_records ; 2E7A БП

; Entry · Dispatch through $2E7E with ACC zero. The grammar advances
;   after the name or attribute action, including a rejected trial.
advance_after_declaration:
    DISPATCH $23              ; 2E7C ПК
    .byte lo(advance_grammar_cursor) ; 2E7E dispatch offset
    .byte $38                 ; 2E7F unclassified

; Contract · Clear $3F and BC. Search from pointer three via eight with BB initially zero. A match dispatches the current action on page $31. A miss builds $44 from the two input bits, clears the tag masks and dispatches on $30.
resolve_source_name:
    CALL copy_pointer_three_to_eight ; 2E80 ПВ
    ST [translation_flag]     ; 2E82 ↑Я
    ST crossed_loops          ; 2E84 ↑В
    CALL find_matching_name   ; 2E85 ПВ
    SUB name_match            ; 2E87 −В
    BW2 .test_bit_five        ; 2E88 УП2
    ADD [current_byte]        ; 2E8A +Я
    DISPATCH $31              ; 2E8C ПК
    .byte lo(check_name_scope) ; 2E8E dispatch offset
    .byte lo(check_saved_console_mode) ; 2E8F dispatch offset from $2E8C
    .byte lo(report_selector_code_52) ; 2E90 dispatch offset from $2E8C
    .byte lo(select_formal_array) ; 2E91 dispatch offset from $2E8C
    .byte lo(route_array_pointers) ; 2E92 dispatch offset
    .byte lo(reject_duplicate_name) ; 2E93 dispatch offset from $2E8C
    .byte lo(bind_unit_heading) ; 2E94 dispatch offset from $2E8C
    .byte lo(bind_format_number) ; 2E95 dispatch offset
    .byte lo(define_algol_label) ; 2E96 dispatch offset from $2E8C
    .byte lo(define_statement_number) ; 2E97 dispatch offset
    .byte lo(report_selector_code_52) ; 2E98 dispatch offset from $2E8C
    .byte lo(reject_format_as_target) ; 2E99 dispatch offset
    .byte lo(validate_switch_target) ; 2E9A dispatch offset from $2E8C
    .byte lo(mark_value_parameter) ; 2E9B dispatch offset from $2E8C
    .byte lo(specify_formal_type) ; 2E9C dispatch offset from $2E8C
    .byte lo(check_name_scope) ; 2E9D dispatch offset from $2E8C
    .byte lo(require_format_reference) ; 2E9E dispatch offset from $2E8C
    .byte lo(write_expression_mode) ; 2E9F dispatch offset

.test_bit_five:
    ADD [expression_bit_five] ; 2EA0 +Я
    ADD [expression_bit_four] ; 2EA2 +Я
    ST [control_flags]        ; 2EA4 ↑Я
    ST unresolved_tag         ; 2EA6 ↑В
    ST B9                     ; 2EA7 ↑В
    ST BA                     ; 2EA8 ↑В
    ST [saved_tag_bit_four]   ; 2EA9 ↑Я

; Contract · Copy the translation cursor in nine to six before creating the reference. The selector at $47 indexes the offsets beginning at $2EB3. Index one enters $3004 with zero for an ordinary formal in a heading.
select_declaration_action:
    ADDI (9 << 4) | 6         ; 2EAB +С
    CALL copy_pointer         ; 2EAD ПВ
    ADD [current_byte]        ; 2EAF +Я
    DISPATCH $30              ; 2EB1 ПК
    .byte lo(test_pointer_four) ; 2EB3 dispatch offset
    .byte lo(mark_formal_parameter) ; 2EB4 dispatch offset from $2EB1
    .byte lo(emit_scoped_declaration) ; 2EB5 dispatch offset
    .byte lo(emit_scoped_declaration) ; 2EB6 dispatch offset
    .byte lo(emit_scoped_declaration) ; 2EB7 dispatch offset from $2EB1
    .byte lo(add_declaration_flag) ; 2EB8 dispatch offset from $2EB1
    .byte lo(emit_scoped_declaration) ; 2EB9 dispatch offset from $2EB1
    .byte lo(emit_scoped_declaration) ; 2EBA dispatch offset
    .byte lo(include_execution_count) ; 2EBB dispatch offset from $2EB1
    .byte lo(emit_scoped_declaration) ; 2EBC dispatch offset
    .byte lo(add_both_declaration_flags) ; 2EBD dispatch offset from $2EB1
    .byte lo(mark_unresolved_reference) ; 2EBE dispatch offset
    .byte lo(mark_unresolved_reference) ; 2EBF dispatch offset from $2EB1
    .byte lo(report_unknown_formal) ; 2EC0 dispatch offset from $2EB1
    .byte lo(report_unknown_formal) ; 2EC1 dispatch offset · switch-heading
    .byte lo(resolve_saved_class) ; 2EC2 dispatch offset from $2EB1
    .byte lo(mark_unresolved_reference) ; 2EC3 dispatch offset
    .byte lo(emit_scoped_declaration) ; 2EC4 dispatch offset

; Contract · ACC zero. Save execution_mode in A6 and compare its low
;   digit with the argument’s low digit. Equal resumes at $2E7C. On a
;   mismatch a nonzero workspace mode sets $36. Outside a trial the old
;   class must end in $F. Replace that class with the argument via $2EDC
;   or report the position at $2EF5.
check_execution_class:
    ADD [execution_mode]      ; 2EC5 +Я
    ST A6                     ; 2EC7 ↑А
    ADD [current_byte]        ; 2EC8 +Я
    SUB A6                    ; 2ECA −А
    SUBK 1                    ; 2ECB −К
    BNW1 advance_after_declaration ; 2ECC УП0
    ADD [workspace_mode]      ; 2ECE +Я
    SUBK 1                    ; 2ED0 −К
    BW2 flag_failed_grammar_trial ; 2ED1 УП2
    ADD [execution_mode]      ; 2ED3 +Я
    ADDK 1                    ; 2ED5 +К
    BNW1 report_grammar_position ; 2ED6 УП0
    ADD [current_byte]        ; 2ED8 +Я
    ST [execution_mode]       ; 2EDA ↑Я
    CALL write_reference_class ; 2EDC ПВ
    JMP advance_after_declaration ; 2EDE БП

; Contract · With ACC zero, save the argument in A6. Read the high
;   digit at $38 + its low digit through A5 on page zero. XOR with zero
;   sets W1 when the high digits agree. Resume at $2E7C on agreement.
;   On mismatch a nonzero workspace mode sets $36, otherwise report
;   the cursor. Argument $07 in bridge-sub-change reports 4304.
compare_grammar_attribute:
.scope
.reg grammar_argument_byte, A6
.reg attribute_offset, A5
    ADD [current_byte]        ; 2EE0 +Я
    ST grammar_argument_byte  ; 2EE2 ↑А
    ADD grammar_argument_byte ; 2EE3 +А
    ANDI low_nibble_mask      ; 2EE4 ∧
    ADDI $38                  ; 2EE6 +С
    ST attribute_offset       ; 2EE8 ↑А
    PAGE                      ; 2EE9 УСМ
    ADD.H [attribute_offset]  ; 2EEA +С(А)
    SUB.H grammar_argument_byte ; 2EEB −СА
    XORI $00                  ; 2EEC ДС
.endscope
    BW1 advance_after_declaration ; 2EEE УП1
    ADD [workspace_mode]      ; 2EF0 +Я
    SUBK 1                    ; 2EF2 −К
; SUBK 1 sets W2 for any nonzero byte. In p12-pause-cursor the
; changed saved page reaches $1AA8 with $35 = 1. Its $06 selects
; $3E = $10. The mismatch defers the report. With mode zero the
; same test in rec-active or bridge-sub-change reports a position.
    BW2 flag_failed_grammar_trial ; 2EF3 УП2

; Entry · Call $213C to report the current grammar location. If the
;   diagnostic returns, continue at the next grammar record via $2E7C.
report_grammar_position:
    CALL enable_position_report ; 2EF5 ПВ
    JMP advance_after_declaration ; 2EF7 БП

; Entry · From $2ED1 or $2EF3, ACC zero. Set $36 to one and
;   advance via $2E7C. This redirects the next descriptor through
;   the failed-match decoder at $2394. In p12-pause-cursor $23AF
;   selects a grammar return, then $2418 clears both trial bytes.
flag_failed_grammar_trial:
    ADDK 1                    ; 2EF9 +К
    ST [workspace_flag]       ; 2EFA ↑Я
    JMP advance_after_declaration ; 2EFC БП
    .byte $38, $38            ; 2EFE unclassified

; Focus · Operand flags · Compare the high bit before selecting a continuation.
.org $2F00

; Contract · During declaration pass zero BE holds the original list tag.
;   $80 alone selects storage allocation. Any other unresolved tag or
;   control bit seven still set reports 0074. For a bound unit compare
;   storage ends at $2F14. Start with zero ACC and stay in П9 until
;   the diagnostic. B7 is the class, B8 is tag bit seven.
route_storage_tag:
    ADD name_tag              ; 2F00 +В
    XORI $80                  ; 2F01 ДС
    BW1 allocate_tagged_record ; 2F03 УП1
    ADD unresolved_tag        ; 2F05 +В
    SUBK 1                    ; 2F06 −К
    BW2 report_reference_error ; 2F07 УП2
    CALL test_control_bit_seven ; 2F09 ПВ
    BW1 save_larger_workspace_end ; 2F0B УП1

; Entry · Add the incoming bias to $3C, then pass ACC to the editor diagnostic. Biases 0…3 select octal 0074…0077. Resume the declaration scan at $2F11.
report_reference_error:
    ADDI reference_error_base ; 2F0D +С
    CALL report_with_editor_switch ; 2F0F ПВ

; observed · Read the next declaration through the single offset at $2F13
; Contract · Return to the scan at $2E2D with ACC zero. Selector one
;   at $2E47 lands here after a КОД heading. The tag and its address
;   are already consumed. The next read is through pointer seven.
scan_next_declaration:
    DISPATCH $2E              ; 2F11 ПК
    .byte lo(read_next_declaration_tag) ; 2F13 dispatch offset

; Entry · Save eight in nine if the comparison at $2082 selects it.
;   Restart eight from fourteen. Only a class four result without
;   control bit five appends the address in five. The real result in
;   bridge-fa-real takes $2F2B and the Boolean in bridge-fa-boolean
;   takes $2F11. The comparison also runs for COMMON in shared-row.
save_larger_workspace_end:
    ADDI $98                  ; 2F14 +С
    CALL compare_pointer_order ; 2F16 ПВ
    BNW1 .copy_upper_pair     ; 2F18 УП0
; In shared-row the extra unit saves $015C here, keeping the bounds above X.
    ADDI (8 << 4) | 9         ; 2F1A +С
    CALL copy_pointer         ; 2F1C ПВ

.copy_upper_pair:
    ADDI (14 << 4) | 8        ; 2F1E +С
    CALL copy_pointer         ; 2F20 ПВ
    ADD reference_class       ; 2F22 +В
    XORI $04                  ; 2F23 ДС
    BNW1 scan_next_declaration ; 2F25 УП0
    CALL test_control_bit_five ; 2F27 ПВ
    BNW1 scan_next_declaration ; 2F29 УП0
    JMP append_declaration_link ; 2F2B БП

; Entry · Control bit six clear emits only the address in five.
;   Otherwise store pointer eight at the record plus two. Advance it by
;   seven for a scalar or by seven per array element through $2F3E.
allocate_tagged_record:
    CALL test_control_bit_six ; 2F2D ПВ
    BW1 append_declaration_link ; 2F2F УП1
    CALL write_record_address ; 2F31 ПВ
    ADD reference_class       ; 2F33 +В
    XORI $03                  ; 2F34 ДС
    BW1 advance_array_record  ; 2F36 УП1
    ADDI $87                  ; 2F38 +С
    CALL advance_pointer_by_digit ; 2F3A ПВ
    JMP scan_next_declaration ; 2F3C БП

; Entry · For B7 = 3, skip the shape and add seven times the element count to pointer eight. In common-row, $00FD becomes $0119. The later $2E57 reloads eight from nine, so this alone does not reserve the space.
advance_array_record:
    CALL skip_array_shape     ; 2F3E ПВ
    CALL advance_seven_byte_records ; 2F40 ПВ
    JMP scan_next_declaration ; 2F42 БП

; Observed from $2E47. See a-diagnostic-10.
; Entry · Advance pass two to three or four to five in $47.
;   Class five or B9 set resumes the scan. Any other class with
;   B9 zero adds one to the 0074 base and reports 0075.
advance_declaration_pass:
    ADD [current_byte]        ; 2F44 +Я
    ADDK.ST 1                 ; 2F46 +К↑
    ADD B7                    ; 2F47 +В
    XORI $05                  ; 2F48 ДС
    BW1 scan_next_declaration ; 2F4A УП1
    ADD B9                    ; 2F4C +В
    SUBK 1                    ; 2F4D −К
    BW2 scan_next_declaration ; 2F4E УП2
    ADDK 1                    ; 2F50 +К
    JMP report_reference_error ; 2F51 БП

; Dispatch $2E47 index $03
; Contract · B8 zero returns to dispatch. A set B8 with B9 zero looks up the label. With both bits set, search backward through record pairs and compare pointers four and five.
resolve_argument_record:
    SUB B8                    ; 2F53 −В
    BW2 scan_next_declaration ; 2F54 УП2
    SUB B9                    ; 2F56 −В
    BW2 prepare_label_reference ; 2F57 УП2
    CALL copy_pointer_three_to_eight ; 2F59 ПВ

.repeat:
    CALL previous_name_record ; 2F5B ПВ
    ADDI $45                  ; 2F5D +С
    CALL compare_pointer_equality ; 2F5F ПВ
    BW1 compare_execution_limit ; 2F61 УП1
    SUB A3                    ; 2F63 −А
    BNW1 .repeat              ; 2F64 УП0

; Entry · Load the original declaration tag from B2. It survived the
;   class and name checks. The shared path writes the tag before its link.
append_declaration_tag:
    ADD B2                    ; 2F66 +В

; Entry · Append ACC through pointer three. The $80 entry substitutes
;   a marker for B2. The pair below still comes from pointer five.
append_tag_and_link:
    CALL append_byte          ; 2F67 ПВ

; Entry · Append pointer five high byte first and advance three twice.
;   Check the stack limit after the writes. With enough room, fetch the
;   next declaration. A real result can enter here without a preceding tag.
append_declaration_link:
    ADDI pointer_5_high       ; 2F69 +С
    CALL append_pair          ; 2F6B ПВ
    JMP scan_next_declaration ; 2F6D БП

compare_execution_limit:
    SUB BA                    ; 2F6F −В
    BW2 scan_next_declaration ; 2F70 УП2
    CALL tag_pair_for_write   ; 2F72 ПВ
    JMP scan_next_declaration ; 2F74 БП

; Entry · Look up a label spelling. An absent outer match leaves BB zero and takes the ordinary append. Otherwise compare the class at $51 with B7 modulo 16. A mismatch reports 0076. The matched path tests the tag before writing markers.
prepare_label_reference:
    CALL prepare_reference_span ; 2F76 ПВ · label-scalar
    SUB name_match            ; 2F78 −В · label-scalar
    BW2 append_declaration_tag ; 2F79 УП2 · label-scalar
    ADD [execution_mode]      ; 2F7B +Я · label-scalar
    SUB reference_class       ; 2F7D −В · label-scalar
    SUBK 1                    ; 2F7E −К · label-scalar
    BNW1 fill_label_markers   ; 2F7F УП0 · label-scalar

; Entry · Add two to the cleared accumulator for 0076. The GO TO T of goto-real takes this path with class seven requested and class two found.
report_reference_class:
; The two one-unit increments reach 0076. The mismatch at $2FBA
; uses three units for an inconsistent argument count instead.
    ADDK 1                    ; 2F81 +К
    ADDK 1                    ; 2F82 +К
    JMP report_reference_error ; 2F83 БП

; Entry · B8 set appends the ordinary record. Otherwise BANK calls П10 to set pointer four from ten and A3 from $43. Overwrite each byte of the formal name with $A2, advancing pointer four. TARGET in long-formal takes five back edges, T in long-label takes none.
fill_label_markers:
    ADD unresolved_tag        ; 2F85 +В · label-scalar
    SUBK 1                    ; 2F86 −К · label-scalar
    BW2 append_declaration_tag ; 2F87 УП2 · label-scalar
    BANK                      ; 2F89 УСП · label-scalar
    CALL open_label_marker_span ; 2F8A ПВ · label-scalar

.write_marker:
.scope
.reg markers_left, A3
    ADDI label_marker         ; 2F8C +С · label-scalar
    CALL write_pointer_four   ; 2F8E ПВ · label-scalar
    CALL advance_pointer_four ; 2F90 ПВ · label-scalar
    ADD markers_left          ; 2F92 +А · label-scalar
    SUBK.ST 1                 ; 2F93 −К↑ · label-scalar
    SUB markers_left          ; 2F94 −А · label-scalar
    BNW1 .write_marker        ; 2F95 УП0 · label-scalar
.endscope

; Entry · Pass $65 to store_pair_indirect, then dispatch at $2F11. In pass-label pointer four now addresses the first byte after the marker.
commit_reference_pair:
    ADDI $65                  ; 2F97 +С · label-scalar
    CALL store_pair_indirect  ; 2F99 ПВ · label-scalar
    JMP scan_next_declaration ; 2F9B БП · label-scalar

; Dispatch $2E47 index $05
; Contract · For a tagged record check the control bits at $2FC3. For an untagged record accept class four or five, else report 0076. Search earlier names for this spelling. An absent match takes the ordinary append, a match checks the old signature.
resolve_external_reference:
    SUB unresolved_tag        ; 2F9D −В
    BW2 check_reference_flags ; 2F9E УП2
    ADD reference_class       ; 2FA0 +В
    XORI $04                  ; 2FA1 ДС
    BW1 .check_control        ; 2FA3 УП1
    ADD reference_class       ; 2FA5 +В
    XORI $05                  ; 2FA6 ДС
    BNW1 report_reference_class ; 2FA8 УП0

.check_control:
    CALL prepare_reference_span ; 2FAA ПВ
    SUB name_match            ; 2FAC −В
    BW2 append_declaration_tag ; 2FAD УП2

; Entry · B7 = 9 means an unspecialized EXTERNAL. Otherwise check the argument class and compare $4E with the low nibble of $44. Equal counts commit the reference via $2F97. A mismatch reports 0077 before the final link check.
match_external_signature:
    ADD reference_class       ; 2FAF +В · same-arity
    XORI external_class       ; 2FB0 ДС · same-arity
    BW1 specialize_external   ; 2FB2 УП1 · same-arity
    CALL check_argument_class ; 2FB4 ПВ · same-arity
; Earlier F(1.) has $44 = $11. Another F(1.) gives $FF after
; subtracting the saved one and another one. F(1.,2.) gives zero
; with W1 set and falls through to 0077.
    CALL compare_selector_count ; 2FB6 ПВ · same-arity
    BNW1 commit_reference_pair ; 2FB8 УП0 · same-arity
    ADDK 3                    ; 2FBA +К · other-arity
    JMP report_reference_error ; 2FBB БП · other-arity

; Entry · Take the class from the use at $51, retaining the high nibble of $46. Add its arity to $44 and write the new pair. formal-forward changes $89 to $84 and $D0 to $D1.
specialize_external:
    CALL write_reference_class ; 2FBD ПВ · formal-forward
    CALL add_reference_arity  ; 2FBF ПВ · formal-forward
    JMP commit_reference_pair ; 2FC1 БП · formal-forward

; Entry · Bit six set checks bit seven at $2FD7. With bit six clear, emit $80 only for nonzero B6, class two and bit seven clear. The other paths continue with the next declaration.
check_reference_flags:
    CALL test_control_bit_six ; 2FC3 ПВ
    BNW1 resolve_external_class ; 2FC5 УП0
    SUB B6                    ; 2FC7 −В
    BW2 scan_next_declaration ; 2FC8 УП2
    ADD reference_class       ; 2FCA +В
    XORI $02                  ; 2FCB ДС
    BNW1 scan_next_declaration ; 2FCD УП0
    CALL test_control_bit_seven ; 2FCF ПВ
    BNW1 scan_next_declaration ; 2FD1 УП0

; Entry · Append $80 and the link in pointer five. In pass five a
;   class two reference reaches this marker only with B6 nonzero and
;   control bits six and seven clear, or by the external path at $2FD9.
append_unresolved_marker:
    ADDI $80                  ; 2FD3 +С
    JMP append_tag_and_link   ; 2FD5 БП

; Entry · Bit seven clear appends $80. Otherwise find the older declaration. If present, advance pointer five by two. Class nine at $51 still permits a plain append. Other classes enter the signature check.
resolve_external_class:
    CALL test_control_bit_seven ; 2FD7 ПВ
    BW1 append_unresolved_marker ; 2FD9 УП1
    CALL prepare_reference_span ; 2FDB ПВ
    SUB name_match            ; 2FDD −В
    BW2 append_declaration_tag ; 2FDE УП2
    ADDI (5 << 4) | 2         ; 2FE0 +С · named-external
    CALL advance_pointer_by_digit ; 2FE2 ПВ · named-external
    ADD [execution_mode]      ; 2FE4 +Я · named-external
    XORI external_class       ; 2FE6 ДС · named-external
    BW1 append_declaration_tag ; 2FE8 УП1 · named-external
    JMP match_external_signature ; 2FEA БП · used-external

; Contract · Append B2 and the pair from $70. Set bit four in the appended byte only for a class seven label with B8 clear. jump-out reaches both outcomes of the B8 test.
append_label_attribute:
    ADD unresolved_tag        ; 2FEC +В
    SUBK 1                    ; 2FED −К
    BW2 append_declaration_tag ; 2FEE УП2
    ADD reference_class       ; 2FF0 +В
    XORI label_class          ; 2FF1 ДС
    BNW1 append_declaration_tag ; 2FF3 УП0
    ADD B2                    ; 2FF5 +В
    ORI $10                   ; 2FF6 ∨
    JMP append_tag_and_link   ; 2FF8 БП

; Contract · With ACC zero form $76 from two plus $74 for the long read at $3262. Then call $32F4 to multiply the loaded operand. Return via $2FFF to $3C0E, which stages the next operand.
multiply_saved_pair:
    ADDK 2                    ; 2FFA +К
    CALL load_second_operand  ; 2FFB ПВ
    CALL multiply_path        ; 2FFD ПВ
    RET                       ; 2FFF ВВ

; Focus · Control selection · Check BB before dispatching on execution state.
.org $3000
    .byte $26, $3B            ; 3000 unclassified

; Observed from $2EB1. See f-external.
; Entry · Selector ten falls through all three additions. Add $C0 to the control byte before writing the new record.
add_both_declaration_flags:
    ADDI $40                  ; 3002 +С

; Observed from $2EB1. See f-syntax-2.
; Entry · Selector one adds $40 twice. In formal-inner the initial $80 control marks a parameter before VALUE and REAL refine it.
mark_formal_parameter:
    ADDI $40                  ; 3004 +С

; Observed from $2EB1. See f-syntax-2.
; Entry · Selector five enters on the final addition. Add $40 to the control byte. All three entries use byte addition, so prior bits matter.
add_declaration_flag:
    ADDI $40                  ; 3006 +С

commit_execution_control:
    ADD [control_flags]       ; 3008 +Я
    ST [control_flags]        ; 300A ↑Я

; Contract · Call $30A0 to emit a tag and control byte. Its zero result selects $3010, taking $2C14 to append the current scope address. The other caller at $3044 omits that address.
emit_scoped_declaration:
    CALL emit_declaration_header ; 300C ПВ
    DISPATCH $2C              ; 300E ПК
    .byte lo(append_scope_link) ; 3010 dispatch offset

; Observed from $2EB1. See a-diagnostic-7.
include_execution_count:
    ADD [execution_count]     ; 3011 +Я
    JMP commit_execution_control ; 3013 БП

; Observed from $2EB1. See f-diagnostic-4.
; Entry · Test pointer five. With a saved pair and B7 equal to seven, record the LABEL class at $51 and set B8 to $80. The other cases check pointer four at $3026.
resolve_saved_class:
    ADDI $70                  ; 3015 +С
    CALL test_pair_zero       ; 3017 ПВ
    BW1 test_pointer_four     ; 3019 УП1
; Pointer five is nonzero. A LABEL uses class seven.
    ADD B7                    ; 301B +В · argument-forward
    XORI label_class          ; 301C ДС · argument-forward
    BNW1 test_pointer_four    ; 301E УП0 · argument-forward
    ADDI label_class          ; 3020 +С · pass-label
    ST [execution_mode]       ; 3022 ↑Я · pass-label
    JMP mark_unresolved_reference ; 3024 БП · pass-label

; Contract · Save ACC in B2 before checking the high byte of pointer four.
test_pointer_four:
    ST B2                     ; 3026 ↑В
    ADD [pointer_4_high]      ; 3027 +Я
    XORI $00                  ; 3029 ДС
    BNW1 find_outer_name      ; 302B УП0
    ADD [pointer_4_low]       ; 302D +Я
    XORI $00                  ; 302F ДС
    BNW1 find_outer_name      ; 3031 УП0
    CALL find_builtin_function ; 3033 ПВ
    ADD function_index        ; 3035 +В
    ADDK 1                    ; 3036 +К
    BNW1 emit_unlinked_header ; 3037 УП0
    SUB translation_language  ; 3039 −В
    BW2 report_expression_status ; 303A УП2
    ADD [expression_flag_a]   ; 303C +Я
    SUBK 1                    ; 303E −К
    BW2 emit_scoped_declaration ; 303F УП2

; Contract · With ACC zero set the unresolved indicator in B8 to $80. The exclusive OR at $30A8 then cancels the top bit of the tag. Continue at $3044.
mark_unresolved_reference:
    ADDI $80                  ; 3041 +С
    ST unresolved_tag         ; 3043 ↑В

; Entry · Emit the header at $30A0 for an unresolved name or a built-in function. Continue through $304E without appending pointer thirteen.
emit_unlinked_header:
    CALL emit_declaration_header ; 3044 ПВ
    JMP return_to_workspace_dispatch ; 3046 БП

; Entry · EXTERNAL T followed by DIMENSION T( leaves B7 = 9. The increment at $307F has no low carry. Enter here with ACC zero for two increments before the $28 bias. Report $2A (0052) and resume at $304E.
report_array_name_conflict:
    ADDK 1                    ; 3048 +К · external-dimension

; Entry · The VALUE list names U outside the procedure heading. Add one to the diagnostic base at $304A for octal 0051.
report_unknown_formal:
    ADDK 1                    ; 3049 +К · value-unknown

report_expression_status:
    ADDI $28                  ; 304A +С
    CALL report_with_editor_switch ; 304C ПВ

return_to_workspace_dispatch:
    DISPATCH $23              ; 304E ПК
    .byte lo(advance_grammar_cursor) ; 3050 dispatch offset

; Entry · If bit four of the name tag is set, retain $10 in B2 and
;   $3F during the backward search. Without a match try the previous
;   scope. With a match clear $3F only when B2 is nonzero and bit seven
;   of the control is clear. Follow bridge-sub-change through $2EEA.
find_outer_name:
    ADD name_tag              ; 3051 +В
    ANDI $10                  ; 3052 ∧
    BW1 .search_previous_names ; 3054 УП1
    ADDI $10                  ; 3056 +С
    ST B2                     ; 3058 ↑В
    ADD B2                    ; 3059 +В
    ST [translation_flag]     ; 305A ↑Я

.search_previous_names:
    CALL find_matching_name   ; 305C ПВ
    SUB name_match            ; 305E −В
    BW2 test_pointer_four     ; 305F УП2
    SUB B2                    ; 3061 −В
    BW2 .mark_reference       ; 3062 УП2
    CALL test_control_bit_seven ; 3064 ПВ
    BNW1 .mark_reference      ; 3066 УП0
    ST [translation_flag]     ; 3068 ↑Я

; Entry · Set bit six on the saved tag. Put the tag with both top
;   bits set into BE and append the record before linking this use.
.mark_reference:
    CALL mark_saved_name_tag  ; 306A ПВ
    ADD BE                    ; 306C +В
    ORI $C0                   ; 306D ∨
    ST BE                     ; 306F ↑В
    CALL append_expression_record ; 3070 ПВ

; observed · Unpack the class and append the resolved reference
; Contract · Unpack $44 and the reference class into the expression
;   fields. Fall through to the address append at $3074. Entries through
;   $31EE skip the unpacking and retain the existing fields.
link_typed_reference:
    CALL unpack_reference_class ; 3072 ПВ

; Contract · Restore nine from eleven and append the address of the reference in six, high byte first. Bypass the flag extraction at $3072 when arriving from $31EE. Resume via $304E.
append_resolved_reference:
    ADDI (11 << 4) | 9        ; 3074 +С
    CALL copy_pointer         ; 3076 ПВ
    ADDI pointer_6_high       ; 3078 +С
    CALL append_pair_at_pointer_nine ; 307A ПВ
    JMP return_to_workspace_dispatch ; 307C БП

; Entry · A formal array declaration enters through $313B. Only a low nibble of $F carries on the increment. Retag the saved byte, update pointer four, then append pointer five via pointer nine.
bind_array_parameter:
    ADD B7                    ; 307E +В · array-parameter
    ADDK 1                    ; 307F +К · array-parameter
    BNW1 report_array_name_conflict ; 3080 УП0 · array-parameter
    CALL write_reference_class ; 3082 ПВ · array-parameter
    ADDI (6 << 4) | 5         ; 3084 +С · array-parameter
    CALL copy_pointer         ; 3086 ПВ · array-parameter
    CALL advance_pointer_four_by_two ; 3088 ПВ · array-parameter
    CALL bind_name_record     ; 308A ПВ · array-parameter
    CALL emit_declaration_header ; 308C ПВ · array-parameter
    ADDI $70                  ; 308E +С · array-parameter
    CALL append_pair_at_pointer_nine ; 3090 ПВ · array-parameter
    JMP return_to_workspace_dispatch ; 3092 БП · array-parameter

; Pop pointer one, copy pair ten to two and eleven to nine.
; Dispatch $313C index $00
restore_array_pointers:
.bank 1
    CALL pop_pair_with_68     ; 3094 ПВ
    ADDI copy_ten_to_two      ; 3096 +С
    CALL copy_pointer         ; 3098 ПВ
    ADDI copy_eleven_to_nine  ; 309A +С
    CALL copy_pointer         ; 309C ПВ
    JMP return_to_workspace_dispatch ; 309E БП

; Contract · Enter with ACC zero. A nonzero name_match skips $30A5. Otherwise append the expression state plus B8 and the address in six to the list at three. Write (B8 XOR $80) plus the class, then control_flags, through nine. Preserve six and thirteen. Return zero after the two space checks.
emit_declaration_header:
    ADD name_match            ; 30A0 +В
    SUBK 1                    ; 30A1 −К
    BW2 .combine_mode_and_tag ; 30A2 УП2
    ADD unresolved_tag        ; 30A4 +В
    CALL select_expression_record ; 30A5 ПВ

.combine_mode_and_tag:
    ADD unresolved_tag        ; 30A7 +В
    XORI $80                  ; 30A8 ДС
    ADD [execution_mode]      ; 30AA +Я
    ST [tagged_code]          ; 30AC ↑Я
    ADD [tagged_code]         ; 30AE +Я
; An untyped formal has class $0F. The first header in formal-inner
; is $8F $80 at $00E2. The following two bytes point to $00B8.
    CALL append_translation_byte ; 30B0 ПВ
    ADD [control_flags]       ; 30B2 +Я
    CALL append_translation_byte ; 30B4 ПВ
    RET                       ; 30B6 ВВ
    .byte $38, $38            ; 30B7 unclassified

; Contract · Strip bit seven from BE and write through pointer eight. Copy nine to six, clear B8 and retreat six by one. Write the pair selected by $64, then store the pair selected by $67 after advancing the copy of eight in seven. Return zero.
bind_name_record:
    ADD name_tag              ; 30B9 +В
    ANDI magnitude_mask       ; 30BA ∧
    ST name_tag               ; 30BC ↑В
    ADD name_tag              ; 30BD +В
    ST B0                     ; 30BE ↑В
    CALL write_pointed_byte_with_76 ; 30BF ПВ
    ADDI (9 << 4) | 6         ; 30C1 +С
    CALL copy_pointer         ; 30C3 ПВ
    ST unresolved_tag         ; 30C5 ↑В
    ADDI $6F                  ; 30C6 +С
    CALL decrement_pointer    ; 30C8 ПВ
    ADDI $64                  ; 30CA +С
    CALL store_pair_indirect  ; 30CC ПВ
    ADDI (8 << 4) | 7         ; 30CE +С
    CALL copy_pointer         ; 30D0 ПВ
    ADDI $75                  ; 30D2 +С
    CALL increment_pointer    ; 30D4 ПВ
    ADDI $67                  ; 30D6 +С
    CALL store_pair_indirect  ; 30D8 ПВ
    RET                       ; 30DA ВВ

; Contract · Unpack the expression flags and save the spelling length BE.low in $43. Copy three to eight and six to ten. Retreat ten by the length, then search previous records. Return ACC zero with BB indicating a match and BD holding the last boundary bit.
prepare_reference_span:
    CALL unpack_reference_class ; 30DB ПВ
    ADD name_tag              ; 30DD +В
    ANDI low_nibble_mask      ; 30DE ∧
    ST [candidate_length]     ; 30E0 ↑Я
    CALL copy_pointer_three_to_eight ; 30E2 ПВ
    ADDI (6 << 4) | 10        ; 30E4 +С
    CALL copy_pointer         ; 30E6 ПВ
    ADD [candidate_length]    ; 30E8 +Я
    ORI $A0                   ; 30EA ∨
    CALL retreat_pointer_by_digit ; 30EC ПВ
    CALL find_matching_name   ; 30EE ПВ
    RET                       ; 30F0 ВВ

; Contract · Keep the upper nibble at $46 and add the class at $51. Write the sum through the pair at $72 via B0. Return to $2FBF with ACC zero.
write_reference_class:
    ADD [tagged_code]         ; 30F1 +Я
    ANDI high_nibble_mask     ; 30F3 ∧
    ADD [execution_mode]      ; 30F5 +Я
    ST B0                     ; 30F7 ↑В
    ADDI $72                  ; 30F8 +С
    CALL write_pointed_byte   ; 30FA ПВ
    RET                       ; 30FC ВВ
    .byte $38, $38, $38       ; 30FD unclassified

; Focus · Reusing a name · A local declaration is unavailable in the bounds of its own block.
.org $3100

; Dispatch $2E8C index $00
; The action at $2E9D shares this entry. On a hit, B8 is tag bit
; seven. B6 still holds the language from $2A02. Unresolved ALGOL
; names take $3119. A nonzero language and $3A can rebind at $310C.
; Contract · With ACC zero, reuse the name from $2B46. On a resolved name test BD and B7 for the array-bound exception. Reject a local non-intrinsic with 0057. The ordinary exit sends pointer six, flags and class through $3072. The rebind exit calls $30A0 through $3110.
check_name_scope:
    SUB unresolved_tag        ; 3100 −В
    BW2 .check_bound_scope    ; 3101 УП2
    SUB translation_language  ; 3103 −В
    BW2 .copy_selector_pair   ; 3104 УП2
    ADD [named_actual]        ; 3106 +Я
    XORI $00                  ; 3108 ДС
    BW1 .copy_selector_pair   ; 310A УП1
    CALL bind_name_record     ; 310C ПВ
    DISPATCH $30              ; 310E ПК
    .byte lo(emit_scoped_declaration) ; 3110 dispatch offset

.check_bound_scope:
; Marker $60 comes from the grammar at $17E1. $2B50 saves its
; $20 bit. An intervening ordinary block boundary ends the search
; and clears BD. With a local hit only a built-in can be reused.
; Compare bound-same (I, class 2) and bound-builtin (ABS, class 1).
    SUB boundary_flag         ; 3111 −В
    BW2 .copy_selector_pair   ; 3112 УП2
    ADD reference_class       ; 3114 +В · bound-same
    XORI intrinsic_class      ; 3115 ДС
    BNW1 report_selector_code_57 ; 3117 УП0 · bound-builtin falls through

.copy_selector_pair:
    DISPATCH $30              ; 3119 ПК
    .byte lo(link_typed_reference) ; 311B dispatch offset

; Observed from $2E8C. See f-syntax-2.
; Entry · For action one a zero saved mode reports 0053. Otherwise
;   BW1 leaves ACC zero. Install that control and repeat as a fresh name.
check_saved_console_mode:
    ADD [saved_console_mode]  ; 311C +Я
    XORI $00                  ; 311E ДС
    BW1 report_selector_code_53 ; 3120 УП1

; Entry · Take ACC as the control for this use. A pending DO and a
;   SWITCH reference can arrive here with a new meaning for an old name.
reissue_name_with_new_control:
    ST [control_flags]        ; 3122 ↑Я

; Entry · Set the match flag to zero before choosing the declaration
;   action. This path treats the spelling as a fresh entry.
forget_name_match:
    ST name_match             ; 3124 ↑В

; Entry · Dispatch with zero ACC to $2EAB. Copy nine to six and
;   use $47 to select how to emit the new record.
apply_declaration_action:
    DISPATCH $2E              ; 3125 ПК
    .byte lo(select_declaration_action) ; 3127 dispatch offset

; Each entry adds its own increment and falls through to $3134.
; The suffixes are octal totals from ACC zero, including the $2A base.
; goto-for enters at $3128. jump-end joins one step later at $3129.
report_selector_code_72:
    ADDK 1                    ; 3128 +К · goto-for

report_selector_code_71:
    ADDK 2                    ; 3129 +К · goto-for

report_selector_code_67:
    ADDK 1                    ; 312A +К · goto-for

report_selector_code_66:
    ADDK 1                    ; 312B +К · trainer-1068

report_selector_code_65:
    ADDK 1                    ; 312C +К · trainer-1068

report_selector_code_64:
    ADDK 4                    ; 312D +К

report_selector_code_60:
    ADDK 1                    ; 312E +К

report_selector_code_57:
    ADDK 1                    ; 312F +К

report_selector_code_56:
    ADDK 1                    ; 3130 +К

report_selector_code_55:
    ADDK 1                    ; 3131 +К

report_selector_code_54:
    ADDK 1                    ; 3132 +К

report_selector_code_53:
    ADDK 1                    ; 3133 +К

; Observed from $2E8C. See a-diagnostic-0.
; Entry · Add the accumulated bias to $2A. A direct entry reports
;   0052. From $312C add eleven for 0065. From $312B add twelve for
;   0066. $2148 handles the spelling and the return to the editor.
report_selector_code_52:
    ADDI selector_diagnostic_base ; 3134 +С
    CALL report_with_editor_switch ; 3136 ПВ

; observed · Advance the workspace cursor through the offset at $313A
; Contract · After a formal control store or a returning diagnostic,
;   ACC is zero. Jump through the sole slot to $237F to advance the
;   workspace cursor. No stack slot is pushed by this transfer.
advance_after_name_action:
    DISPATCH $23              ; 3138 ПК
    .byte lo(advance_grammar_cursor) ; 313A dispatch offset

; Entry · Slot $2E91 selects the second array action. Increment zero ACC so $313C reads $313F. Ordinary DIMENSION enters at $313C with ACC zero.
select_formal_array:
    ADDK 1                    ; 313B +К · array-parameter

; DIMENSION probes reach this second table with ACC zero.
; Dispatch $2E8C index $04
route_array_pointers:
    DISPATCH $30              ; 313C ПК
    .byte lo(restore_array_pointers) ; 313E dispatch offset
    .byte lo(bind_array_parameter) ; 313F dispatch offset from $313C

; Observed from $2E8C. See f-diagnostic-5.
; Entry · For action five, class $0F plus one sets W1 for 0055.
;   An already typed name has no low carry and gives 0052.
reject_duplicate_name:
    ADD B7                    ; 3140 +В
    ADDK 1                    ; 3141 +К
    BW1 report_selector_code_55 ; 3142 УП1
    JMP report_selector_code_52 ; 3144 БП

; Observed from $2E8C. See f-external.
; Entry · Action six binds the heading after the unit separator.
;   B8 nonzero identifies a forward use. Otherwise bit six must mark an
;   external entry. Skip its two-byte link before binding at $3150.
;   In unit-repeat the first binding clears this bit. The next reports 0052.
bind_unit_heading:
    ADD unresolved_tag        ; 3146 +В
    SUBK 1                    ; 3147 −К
    BW2 bind_unit_record      ; 3148 УП2
    CALL test_control_bit_six ; 314A ПВ
    BW1 report_selector_code_52 ; 314C УП1
    CALL advance_pointer_four_by_two ; 314E ПВ

; Entry · Write the untagged byte. If B7 equals nine, skip the argument class check. Otherwise call $3157 before clearing the top two class bits in control_flags. See external-unresolved.
bind_unit_record:
    CALL bind_name_record     ; 3150 ПВ
    ADD reference_class       ; 3152 +В
    XORI $09                  ; 3153 ДС
    BW1 keep_unit_type_and_arity ; 3155 УП1
    CALL check_argument_class ; 3157 ПВ

; Entry · Preserve bits zero through five of the matched control.
;   The low nibble gives the argument count. Bits four and five select
;   the result type. Re-enter the declaration table via $3125.
keep_unit_type_and_arity:
    ADD [control_flags]       ; 3159 +Я
    ANDI $3F                  ; 315B ∧
    ST [control_flags]        ; 315D ↑Я
    JMP apply_declaration_action ; 315F БП

; Dispatch $2E8C index $07
; Contract · Action seven binds FORMAT to an existing number.
;   Test bit four of control_flags. Clear gives 0065. Set binds the
;   record and continues through $3125. Pointer four addresses the
;   control, six the tag. W1 comes from the mask at $22C4.
bind_format_number:
    CALL test_control_bit_four ; 3161 ПВ
    BW1 report_selector_code_65 ; 3163 УП1

; Entry · Bind the selected record, then copy pointer nine to six and dispatch on the current byte. The DO exit at $3197 first saves BC as the selector count.
finish_name_resolution:
    CALL bind_name_record     ; 3165 ПВ
    JMP apply_declaration_action ; 3167 БП

; Observed from $2E8C. See a-diagnostic-7.
; Entry · A class other than seven gives 0060. B8 clear gives 0064 on a duplicate definition. Otherwise bind the forward references until the name search runs out.
define_algol_label:
    ADD reference_class       ; 3169 +В
    XORI label_class          ; 316A ДС
    BNW1 report_selector_code_60 ; 316C УП0
    SUB unresolved_tag        ; 316E −В
    BW2 report_selector_code_64 ; 316F УП2

; Entry · Check BC and the switch bit for this reference, bind it and continue looking backwards while BB is set. In switch-direct the same spelling has a direct reference and a switch reference with different control bits.
resolve_algol_references:
    CALL validate_label_crossing ; 3171 ПВ
    CALL find_matching_name   ; 3173 ПВ
    ADD name_match            ; 3175 +В
    SUBK 1                    ; 3176 −К
    BW2 resolve_algol_references ; 3177 УП2
    JMP mark_selector_sign    ; 3179 БП

; Dispatch $2E8C index $09
; Contract · B8 clear reports 0064 and control bit four set reports 0066. Bit five selects the saved pair exit. Otherwise check the loop count, bind this reference and repeat for each earlier one.
define_statement_number:
    SUB unresolved_tag        ; 317B −В
    BW2 report_selector_code_64 ; 317C УП2
    CALL test_control_bit_four ; 317E ПВ
    BNW1 report_selector_code_66 ; 3180 УП0

.repeat:
    CALL test_control_bit_five ; 3182 ПВ
    BNW1 mark_selector_sign.pop_pair_with_68 ; 3184 УП0
    CALL validate_label_crossing ; 3186 ПВ
    CALL find_matching_name   ; 3188 ПВ
    ADD name_match            ; 318A +В
    SUBK 1                    ; 318B −К
    BW2 .repeat               ; 318C УП2

mark_selector_sign:
    ADDI $80                  ; 318E +С
    JMP forget_name_match     ; 3190 БП

.pop_pair_with_68:
    CALL pop_pair_with_68     ; 3192 ПВ
    ADD crossed_loops         ; 3194 +В
    ST [selector_count]       ; 3195 ↑Я
    JMP finish_name_resolution ; 3197 БП

; Entry · With bit five set in $3C, a resolved tag reports 0067. For an unresolved tag, missing control bit five reports 0071 at the DO name. With $3C zero, a resolved tag takes the shared bit-four test at $31BD.
check_statement_target:
    ADD [expression_bit_five] ; 3199 +Я
    SUBK 1                    ; 319B −К
    BW2 .check_count          ; 319C УП2
    SUB unresolved_tag        ; 319E −В
    BW2 validate_switch_target.check_mode ; 319F УП2
    CALL test_control_bit_five ; 31A1 ПВ
    BW1 link_matching_reference ; 31A3 УП1
    JMP reissue_name_with_new_control ; 31A5 БП

.check_count:
    SUB unresolved_tag        ; 31A7 −В
    BW2 report_selector_code_67 ; 31A8 УП2
    CALL test_control_bit_five ; 31AA ПВ
    BW1 report_selector_code_71 ; 31AC УП1
    JMP link_matching_reference ; 31AE БП

; Observed from $2E8C. See a-diagnostic-7.
; Entry · Check for class seven. A different class reports 0060. An unresolved reference uses bit four from $3D. A resolved target with bit four in its tag reports 0072, as in goto-for.
validate_switch_target:
    ADD reference_class       ; 31B0 +В
    XORI label_class          ; 31B1 ДС
    BNW1 report_selector_code_60 ; 31B3 УП0
    SUB unresolved_tag        ; 31B5 −В
    BW2 .check_mode           ; 31B6 УП2
    ST B0                     ; 31B8 ↑В
    ADD [expression_bit_four] ; 31B9 +Я
    JMP reissue_name_with_new_control ; 31BB БП

.check_mode:
; The tag came from $2BF5. Bit four distinguishes goto-for
; from goto-after even though the IF need never run.
    ADD [saved_tag_bit_four]  ; 31BD +Я
    SUBK 1                    ; 31BF −К
    BW2 report_selector_code_72 ; 31C0 УП2
    JMP link_matching_reference ; 31C2 БП

; Observed from $2E8C. See algol-procedure.
; Entry · Action $0D checks VALUE. Bit seven must still be set.
;   Clearing it through pointer four makes the next VALUE X fail with
;   0054. A name outside the heading instead reaches 0051 at $3049.
mark_value_parameter:
    CALL test_control_bit_seven ; 31C4 ПВ
    BW1 report_selector_code_54 ; 31C6 УП1
    ADD [control_flags]       ; 31C8 +Я
    ANDI $7F                  ; 31CA ∧
    JMP write_formal_control  ; 31CC БП

; Observed from $2E8C. See a-diagnostic-10.
; Entry · Action $0E counts the specification before testing it.
;   Only class $0F carries into the high digit. Thus a repeated REAL X
;   gives 0054 even without VALUE. With VALUE, a mode whose low digit
;   is at least three also fails, this time with 0056.
specify_formal_type:
    ADD [selector_count]      ; 31CE +Я
    ADDK.ST 1                 ; 31D0 +К↑
    ADD reference_class       ; 31D1 +В
    ADDK 1                    ; 31D2 +К
    BNW1 report_selector_code_54 ; 31D3 УП0
    CALL test_control_bit_seven ; 31D5 ПВ
    BNW1 combine_selector_fields ; 31D7 УП0
    ADD [execution_mode]      ; 31D9 +Я
    SUBK 3                    ; 31DB −К
    BW1 report_selector_code_56 ; 31DC УП1

; Entry · Write the resolved class through pointer six. Add the Boolean and real fields to the control at $44. At $31E6 update the byte addressed by four, leaving the following address intact. In formal-inner the final header is $82 $10.
combine_selector_fields:
    CALL write_reference_class ; 31DE ПВ
    ADD [control_flags]       ; 31E0 +Я
    ADD [expression_bit_five] ; 31E2 +Я

; Entry · ACC already includes the Boolean contribution on the
;   formal path. Add the real bit at $3D. A separate path from $31F4
;   first masks the existing control byte.
add_real_type_bit:
    ADD [expression_bit_four] ; 31E4 +Я

; Entry · Write ACC through pointer four without advancing it. The VALUE path clears bit seven and the REAL path supplies bit four. Both resume the workspace scan at $3138.
write_formal_control:
    CALL write_pointer_four   ; 31E6 ПВ
    JMP advance_after_name_action ; 31E8 БП

; Observed from $2E8C. See triangle.
; Entry · Action $10 uses an existing FORMAT number in WRITE or READ.
;   Only a control byte with bit four set is compatible. A number already
;   used for GO TO gives 0065, even before its statement is defined.
require_format_reference:
    CALL test_control_bit_four ; 31EA ПВ
    BW1 report_selector_code_65 ; 31EC УП1

; Entry · Dispatch through $31F0 with ACC zero. Append the address
;   of the matching record at $3074. Both FORMAT and ordinary references
;   come here after their own kind checks.
link_matching_reference:
    DISPATCH $30              ; 31EE ПК
    .byte lo(append_resolved_reference) ; 31F0 dispatch offset

; Contract · Read control bit four across banks before writing the expression mode.
write_expression_mode:
    BANK                      ; 31F1 УСП
    CALL mask_control_bit_four ; 31F2 ПВ
    JMP add_real_type_bit     ; 31F4 БП

; Contract · After a nonfinal array field, call П10 with ACC zero. $0DF6 decides whether to emit a space. Return to $3D6E to advance the record pointer.
separate_array_items:
    BANK                      ; 31F6 УСП
    CALL space_if_unformatted ; 31F7 ПВ
    RET                       ; 31F9 ВВ

; Dispatch $2E8C index $0B
; Contract · Action $0B expects an executable statement number.
;   Read bit four through $22C2. Set gives 0066 for a pending or defined
;   FORMAT. Clear continues to $3199. The DO path then tests B8 and
;   bit five, whereas GO TO can accept a previous definition.
reject_format_as_target:
    CALL test_control_bit_four ; 31FA ПВ
    BNW1 report_selector_code_66 ; 31FC УП0
    JMP check_statement_target ; 31FE БП
