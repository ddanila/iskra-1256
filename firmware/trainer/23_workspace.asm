; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Workspace selectors and pair transfers
; ======================================

; Focus · DIMENSION · Convert packed decimal bounds into an unsigned binary size.
.org $2300
; DIMENSION · the hundreds digit minus one selects a column in both rows.
hundreds_low:
    .byte lo(100), lo(200), lo(300) ; 2300 hundreds
    .byte lo(400)             ; 2303 hundreds

; These instructions also complete the low row and supply all nine
; high bytes. The column at index n−1 must still give 100 × n. The
; arithmetic checks in tools/operand-algorithms.mjs enforce this.
; Entry · CALL from $3935 in operand-name, bank one, page and ACC zero.
;   Wrap A4 to $FF and read the changed reference at that offset.
;   The two calls into the spelling routine each emit a full address
;   space. The final CALL re-enters the translator before a return.
read_changed_reference:
    ST A4                     ; 2304 ↑А · lo(500)
    SUBK.ST 1                 ; 2305 −К↑ · lo(600)
    ADD [A4]                  ; 2306 +(А) · lo(700)
    XORI $84                  ; 2307 ДС · lo(800), lo(900)

; Entry · With $E0 XOR $84 = $64, the initial ADD at $2000 adds
;   the cursor low byte $EA. Only the subsequent +1 sets the carry
;   tested there. The low byte becomes $4F and the page stays zero.
hundreds_high:
    CALL advance_pointer_two ; 2309 ПВ · hi(100), hi(200)
    CALL use_b4_as_spelling_page ; 230B ПВ · hi(300), hi(400)
    CALL save_spelling_page   ; 230D ПВ · hi(500), hi(600)
    CALL compare_workspace_page ; 230F ПВ · hi(700), hi(800)
    CALL bias_last_pointer_read ; 2311 ПВ · hi(900), ADD B2

; Contract · With ACC zero and B2 = integer digits minus one, convert the leading
;   packed digits at $07:$06 into an unsigned big-endian size at $7E:$7F.
;   A0, A1 and A2 are scratch. BW2 tests the full scale before touching the size.
;   For B2 ≥ 3, 0013 can return with the old word still in place. The SWITCH
;   caller at $3B4A then uses it as an index. See trainer-switch.md.
.overlap $2312
    ADD B2                    ; 2312 +В · decode_dimension, bound_exponent
    SUBK 3                    ; 2313 −К
    BW2 reject_long_dimension ; 2314 УП2
    ST [dimension_high]       ; 2316 ↑Я
    ADD bound_exponent        ; 2318 +В
    DISPATCH $23              ; 2319 ПК
    .byte lo(decode_one_digit) ; 231B dispatch offset
    .byte lo(decode_two_digits) ; 231C dispatch offset
    .byte lo(decode_three_digits) ; 231D dispatch offset

; Contract · B2 = 0. Put the first packed byte into A0 and copy its high
;   digit into $7F. Return with $7E still zero. S[2.9] takes this path with two.
decode_one_digit:
    ADD [dimension_digits]    ; 231E +Я
    ST leading_pair           ; 2320 ↑А
    ADD.H leading_pair        ; 2321 +СА
    ST [dimension_low]        ; 2322 ↑Я
    RET                       ; 2324 ВВ

; Contract · B2 = 1. Put the first packed byte into A1 as tens and units.
;   Fall through to bcd_pair_to_binary, which returns to the original caller.
decode_two_digits:
    ADD [dimension_digits]    ; 2325 +Я
    ST tens_units             ; 2327 ↑А

; Contract · With ACC zero and A1 = 16 × tens + units, subtract the high
;   digit six times to get 10 × tens + units. Store the byte at $7F.
;   Return with ACC zero, A1 preserved and carries from the last subtraction.
bcd_pair_to_binary:
    ADD tens_units            ; 2328 +А
    SUB.H tens_units          ; 2329 −СА
    SUB.H tens_units          ; 232A −СА
    SUB.H tens_units          ; 232B −СА
    SUB.H tens_units          ; 232C −СА
    SUB.H tens_units          ; 232D −СА
    SUB.H tens_units          ; 232E −СА
    ST [dimension_low]        ; 232F ↑Я
    RET                       ; 2331 ВВ

; Dispatch $2319 index $02
; Contract · B2 = 2. A0 and A2 receive the two packed pairs. Join their
;   middle digits in A1 and convert to binary at $7F. Read the hundreds rows
;   with the high digit of A0. For 256 add 200 to 56. The store leaves W2
;   set for $234B, so $2350 increments the page at $7E before returning.
decode_three_digits:
    ADD [dimension_digits]    ; 2332 +Я
    ST leading_pair           ; 2334 ↑А
    ADD.L leading_pair        ; 2335 +МА
    ST.H tens_units           ; 2336 ↑СА
    ADD [dimension_tail]      ; 2337 +Я
    ST trailing_pair          ; 2339 ↑А
    ADD.H trailing_pair       ; 233A +СА
    ST.L tens_units           ; 233B ↑МА
.bank 1
    CALL bcd_pair_to_binary   ; 233C ПВ
    ADD.H leading_pair        ; 233E +СА
    ADDI lo(hundreds_high) - 1 ; 233F +С
    TABLE                     ; 2341 ТАБ
    ST [dimension_high]       ; 2342 ↑Я
    ADD.H leading_pair        ; 2344 +СА
    SUBK 1                    ; 2345 −К
    TABLE                     ; 2346 ТАБ
    ADD [dimension_low]       ; 2347 +Я
    ST [dimension_low]        ; 2349 ↑Я
    BW2 .carry                ; 234B УП2
    RET                       ; 234D ВВ

.carry:
    ADD [dimension_high]      ; 234E +Я
    ADDK.ST 1                 ; 2350 +К↑
    RET                       ; 2351 ВВ

; Contract · The full scale was at least three. Pass $0B to the diagnostic
;   across banks for 0013. Return with the previous size in $7E:$7F.
;   The caller must handle the error even if the old size looks legitimate.
reject_long_dimension:
    ADDI $0B                  ; 2352 +С
    CALL report_diagnostic_across_banks ; 2354 ПВ
    RET                       ; 2356 ВВ
    .byte $26, $3B            ; 2357 unclassified

; Contract · The branch at $2392 clears ACC after finding the
;   low digit of $36 zero. Read $235B to decode A0 at $2564
;   without changing page. The same head is skipped at $2394
;   with a nonzero digit. Compare $1EC9 in p12-pause-common-skip.
decode_matched_record:
    DISPATCH $25              ; 2359 ПК
    .byte lo(decode_grammar_descriptor) ; 235B dispatch offset

; Contract · From cold start at $1644 with zero ACC. Put the source origin $00A8
;   into pointers fourteen and nine, set interpreter_state to one and key_state to
;   zero. Reset fifteen and two as well. A0 ends at $6B, B0 and ACC at zero on
;   page zero. Dispatch to П10 to prepare the workspace scan.
reset_program_cursors:
    ADDI pointer_14_high      ; 235C +С
    CALL reset_source_cursor  ; 235E ПВ
    ADDI pointer_9_high       ; 2360 +С
    CALL reset_source_cursor  ; 2362 ПВ
    ADDK 1                    ; 2364 +К
    ST [interpreter_state]    ; 2365 ↑Я
    ST [key_state]            ; 2367 ↑Я
    CALL initialize_workspace_pointers ; 2369 ПВ
    DISPATCH $0F              ; 236B ПК
    .byte lo(prepare_workspace_scan) ; 236D dispatch offset

; Observed from $383E. See a-control-8.
append_stack_pair:
    CALL begin_advance_stack_pointer ; 236E ПВ
    ADDI $6E                  ; 2370 +С
    CALL append_pair          ; 2372 ПВ
    ADDK 1                    ; 2374 +К
    ST [evaluation_flag]      ; 2375 ↑Я
    DISPATCH $37              ; 2377 ПК
    .byte lo(reposition_operand_pointer) ; 2379 dispatch offset from $2377
    .byte $38                 ; 237A unclassified

; Observed from $10BF. See cold-editor-1.
select_workspace_mode:
    CALL reset_editor_across_banks ; 237B ПВ
    JMP poll_before_grammar_fetch ; 237D БП

; Contract · Advance the grammar cursor in direct RAM $68:$69,
;   carrying into the page at $2010. The return through $200F
;   or $2013 supplies ACC zero. Poll or fetch at $2381. A direct
;   entry there reuses the current cursor. See trainer-skip.md.
advance_grammar_cursor:
    CALL advance_pointer_one  ; 237F ПВ

; Contract · When pointer_flag is one, poll before fetching. Otherwise
;   fetch the next grammar byte immediately. The alternate entry below
;   bypasses this read entirely.
poll_before_grammar_fetch:
    ADD [pointer_flag]        ; 2381 +Я
; Entry · In operand-name, $5E is ADDK.ST 3. The last read at $220C
;   was A0. Add three to ACC ($8D) and store $90 there. ACC clears
;   so the following subtraction borrows and skips the poll.
.overlap $2382
    ADDK.ST 3                 ; 2382 +К↑ · bias_last_pointer_read
    SUBK 1                    ; 2383 −К
    BNW1 fetch_grammar_head ; 2384 УП0
    CALL poll_keyboard_across_banks ; 2386 ПВ

; Contract · П9. Read one byte at $68:$69 across banks
;   via $164C. Keep copies in A0 and $4A. Both are direct,
;   even with page $0F in p12-wait-bound. The SUBK below tests
;   the low digit of $36, leaving W1 clear for zero. In that case
;   use the ordinary grammar decoder. Otherwise skip records
;   until a marker, a return or a retry changes the mode.
fetch_grammar_head:
    BANK                      ; 2388 УСП
    CALL fetch_translation_table ; 2389 ПВ
.scope
.reg grammar_head, A0
    ST grammar_head           ; 238B ↑А
    ADD grammar_head          ; 238C +А
    ST [workspace_offset]     ; 238D ↑Я
    ADD [workspace_flag]      ; 238F +Я
    SUBK 1                    ; 2391 −К
    BNW1 decode_matched_record ; 2392 УП0

; The branch clears ACC. Skip two bytes for a call below $20.
; For heads outside $80…$BF skip one. Within that range bit
; four marks an argument. Bit five alone skips one. This leaves
; exactly $80…$8F for the table. The order matters for $B8.
    ADD grammar_head          ; 2394 +А
    ANDI $E0                  ; 2395 ∧
    BW1 skip_grammar_argument ; 2397 УП1
    ADD grammar_head          ; 2399 +А
    ANDI $C0                  ; 239A ∧
    XORI $80                  ; 239C ДС
    BNW1 advance_grammar_cursor ; 239E УП0
    ADD grammar_head          ; 23A0 +А
    ANDI $10                  ; 23A1 ∧
    BNW1 skip_grammar_argument ; 23A3 УП0
    ADD grammar_head          ; 23A5 +А
    ANDI $20                  ; 23A6 ∧
    BNW1 advance_grammar_cursor ; 23A8 УП0
    ADD.L grammar_head        ; 23AA +МА
.endscope
; Index by the low digit. $87 skips the save instead of entering
; $23F5. $8E skips the clear at $24AE. Each is a single byte.
    DISPATCH $23              ; 23AB ПК
    .byte lo(skip_grammar_argument) ; 23AD dispatch offset
    .byte lo(test_skip_end) ; 23AE dispatch offset
    .byte lo(return_from_grammar_rule) ; 23AF dispatch offset
    .byte lo(bias_skip_action) ; 23B0 dispatch offset
    .byte lo(bias_skip_action) ; 23B1 dispatch offset
    .byte lo(bias_skip_action) ; 23B2 dispatch offset
    .byte lo(bias_skip_action) ; 23B3 dispatch offset
    .byte lo(advance_grammar_cursor) ; 23B4 dispatch offset · p12-pause-finish-skip
    .byte lo(bias_skip_action) ; 23B5 dispatch offset
    .byte lo(advance_grammar_cursor) ; 23B6 dispatch offset from $23AB
    .byte lo(increment_skip_route) ; 23B7 dispatch offset
    .byte lo(advance_grammar_cursor) ; 23B8 dispatch offset
    .byte lo(advance_grammar_cursor) ; 23B9 dispatch offset
    .byte lo(advance_grammar_cursor) ; 23BA dispatch offset
    .byte lo(advance_grammar_cursor) ; 23BB dispatch offset · p12-pause-common-skip
    .byte lo(advance_grammar_cursor) ; 23BC dispatch offset

; Contract · Two-byte grammar record (or $80 in the skip table).
;   Ignore the argument by stepping over it. The second advance
;   takes place at $237F. Both increments carry across pages.
skip_grammar_argument:
    CALL advance_pointer_one  ; 23BD ПВ
    JMP advance_grammar_cursor ; 23BF БП

; Dispatch $23AB index $01
; Contract · $81 while skipping. If $35 has low digit zero,
;   $23C4 clears ACC and sends zero directly to $23FB. Otherwise
;   clear $36 before the next fetch. The second path restores
;   normal decoding at $1EC8 in p12-pause-common-clean.
test_skip_end:
    ADD [workspace_mode]      ; 23C1 +Я
    SUBK 1                    ; 23C3 −К
    BNW1 dispatch_skip_route ; 23C4 УП0
    ST [workspace_flag]       ; 23C6 ↑Я
    JMP advance_grammar_cursor ; 23C8 БП

; Dispatch $23AB index $02
; Contract · Grammar return with ACC zero. Except at the active saved stack position, pop the two-byte return cursor into pointer one and advance it. At that position resume after clearing mode if depth.low is nonzero, otherwise pop and report the position. B0 and the pop helper registers are scratch.
return_from_grammar_rule:
    ADD [workspace_mode]      ; 23CA +Я
    SUBK 1                    ; 23CC −К
    BNW1 .pop_workspace_pointer ; 23CD УП0
    ADD [saved_stack_high]    ; 23CF +Я
    ST B0                     ; 23D1 ↑В
    ADD [pointer_0_high]      ; 23D2 +Я
    SUB B0                    ; 23D4 −В
    SUBK 1                    ; 23D5 −К
; SUBK 1 borrows only for a zero difference. A different page
; skips the low-byte comparison. In nest-self-28 the subtraction
; $0E − $0F wraps to $FF and $FF − 1 has no borrow.
    BW2 .pop_workspace_pointer ; 23D6 УП2
    ADD [saved_stack_low]     ; 23D8 +Я
    ST B0                     ; 23DA ↑В
    ADD [pointer_0_low]       ; 23DB +Я
    SUB B0                    ; 23DD −В
    SUBK 1                    ; 23DE −К
; On the same page use the same test for unequal low bytes.
; Only an exact match needs the depth check.
    BW2 .pop_workspace_pointer ; 23DF УП2
    ADD [workspace_depth]     ; 23E1 +Я
    SUBK 1                    ; 23E3 −К
    BNW1 .pop_for_comparison  ; 23E4 УП0
    ST [workspace_mode]       ; 23E6 ↑Я

.pop_workspace_pointer:
    ADDI $68                  ; 23E8 +С
    CALL pop_pair             ; 23EA ПВ
    JMP advance_grammar_cursor ; 23EC БП

.pop_for_comparison:
    ADDI $68                  ; 23EE +С
    CALL pop_pair             ; 23F0 ПВ
    DISPATCH $26              ; 23F2 ПК
    .byte lo(report_workspace) ; 23F4 dispatch offset from $23F2

; Contract · $83…$86 or $88, ACC zero. Subtract $83 modulo
;   256. $87 is absent, so the resulting A0 skips four. The
;   store clears ACC. Fall through both increments to $23FB.
bias_skip_action:
.scope
.reg grammar_head, A0
    ADD grammar_head          ; 23F5 +А
.endscope
    ADDI $7D                  ; 23F6 +С
.scope
.reg action_index, A0
    ST action_index           ; 23F8 ↑А
.endscope
    ADDK 1                    ; 23F9 +К

; Dispatch $23AB index $0A
; Contract · $8A enters with ACC zero, selecting the switch setter.
;   From $23F9 add one to one and use A0 in a second table.
increment_skip_route:
    ADDK 1                    ; 23FA +К

; Entry · Select by route, not A0. ACC zero from $23C4 in
;   missing-index restores a pair. One or two from $23FA select
;   the switch or action below. All destinations get ACC zero.
dispatch_skip_route:
    DISPATCH $24              ; 23FB ПК
    .byte lo(restore_workspace_pair) ; 23FD dispatch offset · missing-index
    .byte lo(clear_grammar_switch) ; 23FE dispatch offset
    .byte lo(dispatch_skip_action) ; 23FF dispatch offset

; Focus · Workspace selection · Follow the current byte through the mode tests.
.org $2400

; Contract · ACC zero via $23FF. A0 holds the biased head.
;   Index $2403 with it. Column four has no input from this
;   chain. Keep its ROM byte separate from observed transfers.
;   The proof and negative controls are in trainer-skip.md.
dispatch_skip_action:
.scope
.reg action_index, A0
    ADD action_index          ; 2400 +А
.endscope
    DISPATCH $24              ; 2401 ПК
    .byte lo(skip_through_84) ; 2403 dispatch offset
    .byte lo(discard_grammar_pair) ; 2404 dispatch offset
    .byte lo(skip_through_86) ; 2405 dispatch offset
    .byte lo(end_alternative_scan) ; 2406 dispatch offset
    .byte lo(dispatch_workspace_action) ; 2407 possible offset for $2401
    .byte lo(restore_skipped_alternative) ; 2408 dispatch offset

; Dispatch $2401 index $00
; Contract · $83 in the skip table. Read successive records,
;   stepping over arguments in classify_workspace_byte. Stop
;   on $84 (e.g. $1ED6), retain the cursor there, W1 set and
;   ACC zero. The next advance starts at the following byte.
skip_through_84:
    CALL classify_workspace_byte ; 2409 ПВ
    ADD [current_byte]        ; 240B +Я
    XORI $84                  ; 240D ДС
    BNW1 skip_through_84 ; 240F УП0

; Contract · Rejoin the grammar scan at $237F through one inline
;   offset. ACC must be zero. After $240F, W1 records equality
;   with $84. The other actions supply their own flags.
dispatch_workspace_action:
    DISPATCH $23              ; 2411 ПК
    .byte lo(advance_grammar_cursor) ; 2413 dispatch offset

; Dispatch $2401 index $01
; Contract · $84 after a failed match. Discard a stacked pair
;   by advancing pointer zero twice. Do not copy its bytes.
discard_grammar_pair:
    CALL advance_stack_pointer ; 2414 ПВ
    CALL advance_stack_pointer ; 2416 ПВ

; Contract · From $2416, $86 on a skip or $86 as a regular action.
;   ACC zero clears both mode and skip. Decode the next record
;   normally, as for the dollar after $16A4.
end_alternative_scan:
    ST [workspace_mode]       ; 2418 ↑Я
    ST [workspace_flag]       ; 241A ↑Я
    JMP dispatch_workspace_action ; 241C БП

; Dispatch $2401 index $02
; Contract · $85 while skipping. Scan as at $2409 but stop at
;   $86, using W1 from XORI. Keep $35 and $36. Advance at $237F.
skip_through_86:
    CALL classify_workspace_byte ; 241E ПВ
    ADD [current_byte]        ; 2420 +Я
    XORI $86                  ; 2422 ДС
    BNW1 skip_through_86 ; 2424 УП0
    JMP dispatch_workspace_action ; 2426 БП

; Contract · $88 gives index five. Set mode one and join the
;   alternative restore at $2490. Compare $16A1 after END$.
restore_skipped_alternative:
    ADDK 1                    ; 2428 +К
    ST [workspace_mode]       ; 2429 ↑Я
    JMP restore_grammar_alternative ; 242B БП

; Contract · Normal action. $2564 handles any argument before
;   dispatch. With ACC zero, select by the low five bits of A0.
;   At $1EC9, $8E in a successful match clears the count. The
;   skip decoder at $23AB would just advance over the same byte.
dispatch_matched_action:
    ADD A0                    ; 242D +А
    ANDI $1F                  ; 242E ∧
    DISPATCH $24              ; 2430 ПК
    .byte lo(enable_workspace_option) ; 2432 dispatch offset
    .byte lo(restore_workspace_pair) ; 2433 dispatch offset
    .byte lo(restore_workspace_pair) ; 2434 dispatch offset
    .byte lo(save_grammar_retry) ; 2435 dispatch offset
    .byte lo(restore_workspace_pair) ; 2436 dispatch offset
    .byte lo(advance_translation_cursor) ; 2437 dispatch offset
    .byte lo(end_alternative_scan) ; 2438 dispatch offset
    .byte lo(save_grammar_alternative) ; 2439 dispatch offset
    .byte lo(restore_grammar_alternative) ; 243A dispatch offset
    .byte lo(save_translation_cursors) ; 243B dispatch offset
    .byte lo(clear_grammar_switch) ; 243C dispatch offset
    .byte lo(save_expression_class) ; 243D dispatch offset
    .byte lo(restore_expression_class) ; 243E dispatch offset
    .byte lo(check_assignment_class) ; 243F dispatch offset
    .byte lo(clear_grammar_counter) ; 2440 dispatch offset
    .byte lo(count_name_character) ; 2441 dispatch offset
    .byte lo(route_biased_table_byte) ; 2442 dispatch offset
    .byte lo(route_current_byte) ; 2443 dispatch offset
    .byte lo(select_byte_handler) ; 2444 dispatch offset

enable_workspace_option:
    ADDK 1                    ; 2445 +К
    ST [workspace_option]     ; 2446 ↑Я
    DISPATCH $25              ; 2448 ПК
    .byte lo(compare_pointer_two_and_fifteen) ; 244A dispatch offset

; observed · Pop the pair beginning at $68
restore_workspace_pair:
    ADDI $68                  ; 244B +С
    CALL pop_pair             ; 244D ПВ

; observed · Store ACC at $35 then rejoin the workspace loop
update_workspace_state:
    ST [workspace_mode]       ; 244F ↑Я
    JMP dispatch_workspace_action ; 2451 БП

; Dispatch $2430 index $05
advance_translation_cursor:
    CALL advance_pointer_one  ; 2453 ПВ
    JMP remember_grammar_stack ; 2455 БП

; Contract · Action three saves the cursor one byte before this action. Decrement pointer one, push the pair through $69, advance twice and enter the mode check with the cursor one byte past this action. A retry can read the action again.
save_grammar_retry:
    ADDI $69                  ; 2457 +С
    CALL decrement_pointer    ; 2459 ПВ
    ADDI $69                  ; 245B +С
    CALL push_pair            ; 245D ПВ
    CALL advance_pointer_one  ; 245F ПВ
    CALL advance_pointer_one  ; 2461 ПВ

; Contract · If workspace_mode.low is zero, save the current grammar stack address at $8C:$8D and set mode one. Otherwise keep the older address. Re-enter the descriptor loop with ACC zero. The return at $23CA tests this address.
remember_grammar_stack:
    ADD [workspace_mode]      ; 2463 +Я
    SUBK 1                    ; 2465 −К
    BW1 .route_operation      ; 2466 УП1
    ADD [pointer_0_high]      ; 2468 +Я
    ST [saved_stack_high]     ; 246A ↑Я
    ADD [pointer_0_low]       ; 246C +Я
    ST [saved_stack_low]      ; 246E ↑Я
    ADDK 1                    ; 2470 +К
    ST [workspace_mode]       ; 2471 ↑Я

.route_operation:
    DISPATCH $23              ; 2473 ПК
    .byte lo(poll_before_grammar_fetch) ; 2475 dispatch offset

; Contract · Save pointer two at $8E:$8F only on the first level. Increment the depth byte, then push pointer two followed by the saved grammar stack position. Both words grow down from pointer zero. Continue through $2411 unless the stack collides with the workspace.
save_grammar_alternative:
    ADD [workspace_depth]     ; 2476 +Я
    SUBK 1                    ; 2478 −К
    BW2 .use_workspace_depth  ; 2479 УП2
    ADD [pointer_2_high]      ; 247B +Я
    ST [saved_pointer_two_high] ; 247D ↑Я
    ADD [pointer_2_low]       ; 247F +Я
    ST [saved_pointer_two_low] ; 2481 ↑Я

.use_workspace_depth:
    ADD [workspace_depth]     ; 2483 +Я
    ADDK.ST 1                 ; 2485 +К↑
    ADDI $6B                  ; 2486 +С
    CALL push_pair            ; 2488 ПВ
    ADDI $8D                  ; 248A +С
    CALL push_pair            ; 248C ПВ
    JMP dispatch_workspace_action ; 248E БП

; Contract · Read the saved stack position from the top of the grammar stack and then the prior input cursor. Restore $8C:$8D and pointer two, advance pointer zero by four and decrement the depth byte. Continue with the next grammar action.
restore_grammar_alternative:
    ADDI $8C                  ; 2490 +С
    CALL pop_pair             ; 2492 ПВ
    ADDI $6A                  ; 2494 +С
    CALL pop_pair             ; 2496 ПВ
    ADD [workspace_depth]     ; 2498 +Я
    SUBK.ST 1                 ; 249A −К↑
    JMP dispatch_workspace_action ; 249B БП

; In letter-l the saved pairs are 05 05 and 01 2C. A displaced
; execution cursor later starts at $007B, so $3202 reads 05 01.
; Contract · From action $243B copy the translated position (9) to pointer eleven and the input position (2) to ten. Set $64 to one and resume the workspace actions. The copy helper uses A0 and A1. Page zero on return.
save_translation_cursors:
    ADDI (9 << 4) | 11        ; 249D +С
    CALL copy_pointer         ; 249F ПВ
    ADDI (2 << 4) | 10        ; 24A1 +С
    CALL copy_pointer         ; 24A3 ПВ
    ADDK 1                    ; 24A5 +К
    ST [workspace_switch]     ; 24A6 ↑Я
    JMP dispatch_workspace_action ; 24A8 БП

; Contract · ACC zero via $23FE or $243C. Clear $64 before the
;   next grammar step. In p12-pause-common-skip this happens
;   after $1ED7. The later match at $1EC8 sets it again at $24A6.
clear_grammar_switch:
    ST [workspace_switch]     ; 24AA ↑Я
    JMP dispatch_workspace_action ; 24AC БП

; Dispatch $2430 index $0E
; Contract · Action $0E enters with ACC zero. Clear the byte at $43 before counting name characters or accumulating decimal digits. The grammar chooses the next use. Resume through $2411.
clear_grammar_counter:
    ST [workspace_index]      ; 24AE ↑Я
    JMP dispatch_workspace_action ; 24B0 БП

; Contract · On page zero in П9, $1979 checks the next destination,
;   $19C0 a completed expression. Read the marker and class at $3B:$3C.
;   Pointer zero addresses the older marker then class. With a marker,
;   discard that older marker, pop the class into B0 and use W1 from
;   XORI after subtraction to test equality. Without one enter $24C7.
;   Both routes consume two stack bytes using A0, A7 and B0. Rejoin
;   at $2411 with ACC zero, or reject at $24C4. No direct device I/O.
check_assignment_class:
    ADD [boolean_marker]      ; 24B2 +Я
    XORI $00                  ; 24B4 ДС
    BW1 check_unmarked_class  ; 24B6 УП1
    CALL advance_stack_pointer ; 24B8 ПВ
    CALL pop_stack_byte       ; 24BA ПВ
    ST B0                     ; 24BC ↑В
    ADD [boolean_class]       ; 24BD +Я
    SUB B0                    ; 24BF −В
    XORI $00                  ; 24C0 ДС
; For A:=B:= with B Boolean, $20 − $00 is nonzero. XOR
; with zero clears W1. Fall through to reject at $0379 (1571).
    BW1 dispatch_workspace_action ; 24C2 УП1

; Entry · ACC zero. Transfer to $269C. A pending alternative can defer a grammar failure. At depth and mode zero, $26A6 reports pointer one in octal.
reject_grammar_match:
    DISPATCH $26              ; 24C4 ПК
    .byte lo(check_workspace_space.check_workspace_mode) ; 24C6 dispatch offset from $24C4

; Entry · $24B6 saw no current marker. Restore the saved one at $3B
;   and discard its class. A clear marker accepts immediately. For
;   B:=A:= the old marker is $80 and the new class zero, so $24D5
;   borrows and $24D8 rejects.
check_unmarked_class:
    CALL pop_stack_byte       ; 24C7 ПВ
    ST [boolean_marker]       ; 24C9 ↑Я
    CALL advance_stack_pointer ; 24CB ПВ
    ADD [boolean_marker]      ; 24CD +Я
    XORI $00                  ; 24CF ДС
    BW1 dispatch_workspace_action ; 24D1 УП1
    ADD [boolean_class]       ; 24D3 +Я
    SUBK 1                    ; 24D5 −К
; W2 tests the full byte, unlike the low-digit W1. A bit fault in
; the saved class at $0FE0 restores $20 in p12-pause-class or $01
; in p12-pause-low. Both accept B:=1. Changing only the checksum
; leaves zero at $24D3 and reports 1700. See trainer-pause.md.
    BW2 dispatch_workspace_action ; 24D6 УП2
    JMP reject_grammar_match  ; 24D8 БП

; Contract · Action $0C in П9, page zero. Pop the marker into $3B
;   then the class into $3C, advancing pointer zero twice via A0, A7
;   and B0. Both stores clear ACC. Rejoin at $2411 with the pop
;   helper’s flags. In p12-pause-live the second store overwrites
;   the damaged $3C before the check. No change to the stacked bytes.
restore_expression_class:
    CALL pop_stack_byte       ; 24DA ПВ
    ST [boolean_marker]       ; 24DC ↑Я
    CALL pop_stack_byte       ; 24DE ПВ
    ST [boolean_class]        ; 24E0 ↑Я
    JMP dispatch_workspace_action ; 24E2 БП

; Contract · Push the class at $3C and then the marker at $3B. After both pushes clear the marker and workspace_mode. On a chained assignment the next destination supplies its own class before $24B2 checks the pair.
save_expression_class:
    ADD [boolean_class]       ; 24E4 +Я
    CALL push_byte            ; 24E6 ПВ
    ADD [boolean_marker]      ; 24E8 +Я
    CALL push_byte            ; 24EA ПВ
    ST [boolean_marker]       ; 24EC ↑Я
    JMP update_workspace_state ; 24EE БП

; Contract · Action $0F counts an accepted character in $43. Increment the whole byte. W1 from ADDK.ST tests the low nibble, so $0F becomes $10 and fails even though W2 is clear. Otherwise continue through $2411. Pointer one still identifies the action.
count_name_character:
    ADD [name_length]         ; 24F0 +Я
    ADDK.ST 1                 ; 24F2 +К↑
    BW1 reject_grammar_match  ; 24F3 УП1
    JMP dispatch_workspace_action ; 24F5 БП

; Dispatch $2430 index $10
route_biased_table_byte:
    ADDK 1                    ; 24F7 +К

; Dispatch $2430 index $11
route_current_byte:
    ADDK 1                    ; 24F8 +К

select_byte_handler:
    DISPATCH $25              ; 24F9 ПК
    .byte lo(compare_workspace_tag) ; 24FB dispatch offset
    .byte lo(store_tag_by_low_nibble) ; 24FC dispatch offset
    .byte lo(dispatch_current_byte_value) ; 24FD dispatch offset
    .byte $38, $38            ; 24FE unclassified

; Focus · Workspace flags · Extract the low digit before selecting the flag path.
.org $2500

; Dispatch $24F9 index $00
; Contract · Use the low digit of the tag at $47 to select $38…47
;   in A0. Keep the tag in A1. Compare the upper digits modulo sixteen.
;   Subtracting one clears W1 only for equal digits. Set workspace_flag
;   on mismatch. Resume the workspace scanner through $250F.
compare_workspace_tag:
    ADD [current_byte]        ; 2500 +Я
    ST A1                     ; 2502 ↑А
    ADD.L A1                  ; 2503 +МА
    ADDI $38                  ; 2504 +С
    ST A0                     ; 2506 ↑А
    ADD.H [A0]                ; 2507 +С(А)
    SUB.H A1                  ; 2508 −СА
    SUBK 1                    ; 2509 −К
    BNW1 scan_next_descriptor ; 250A УП0

enable_workspace_flag:
    ADDK 1                    ; 250C +К
    ST [workspace_flag]       ; 250D ↑Я

scan_next_descriptor:
    DISPATCH $23              ; 250F ПК
    .byte lo(advance_grammar_cursor) ; 2511 dispatch offset

; Contract · Take a tag in $47 and copy it to A1. The low digit selects
;   $38…47 in A0. Store just the upper half with zeros in the lower half.
;   Resume through $250F. Grammar bytes $82 and $02 at $1EC0 and $1ED9
;   leave different values at $3A for the execution reader at $351A.
store_tag_by_low_nibble:
    ADD [current_byte]        ; 2512 +Я
    ST A1                     ; 2514 ↑А
    ADD.L A1                  ; 2515 +МА
    ADDI $38                  ; 2516 +С
    ST A0                     ; 2518 ↑А
    ADD A1                    ; 2519 +А
    ANDI high_nibble_mask     ; 251A ∧
    ST [A0]                   ; 251C ↑(А)
    JMP scan_next_descriptor  ; 251D БП

; Dispatch $24F9 index $02
; Contract · With ACC zero, the argument at $40 selects the raw keyboard
;   test (zero), a FORMAT count step (one) or another decimal digit (two).
;   Dispatch on page $25. A count step can return to the grammar through
;   $250F. The keyboard test stays in its own poll loop.
dispatch_current_byte_value:
    ADD [current_byte]        ; 251F +Я
    DISPATCH $25              ; 2521 ПК
    .byte lo(start_key_test)  ; 2523 instant-pad
    .byte lo(decrement_format_index) ; 2524 dispatch offset via $2521
    .byte lo(accumulate_decimal_count) ; 2525 dispatch offset

; Entry · A question mark at the initial prompt has already echoed.
;   Enter with ACC zero, print CR and LF on the CRT through П10, then
;   sample the keyboard directly. This path bypasses the key map at $0E6C.
start_key_test:
    BANK                      ; 2526 УСП
    CALL emit_newline         ; 2527 ПВ

; Entry · Wait for the keyboard request in W2. A quiet pass takes three
;   instructions. Each ready pass reads, acknowledges and rearms the key,
;   emits its full byte in octal, then a space. No return to the grammar.
poll_key_test:
    POLL                      ; 2529 Опрос
    BW2 print_key_code        ; 252A УП2
    JMP poll_key_test         ; 252C БП

; Entry · Read device one in П10 and preserve bit seven in BA.
;   ST clears ACC so $41 contributes zero to the first octal digit.
;   The result for S1 is 000 or 200 depending on the register.
print_key_code:
    BANK                      ; 252E УСП
    CALL read_keyboard        ; 252F ПВ
    ST BA                     ; 2531 ↑В
    ST [editor_control]       ; 2532 ↑Я
    BANK                      ; 2534 УСП
    CALL emit_octal_code_digits ; 2535 ПВ
    BANK                      ; 2537 УСП
    CALL emit_space           ; 2538 ПВ
    JMP poll_key_test         ; 253A БП

; Audit · format-hollerith
decrement_format_index:
    ADD [workspace_index]      ; 253C +Я
    SUBK.ST 1                  ; 253E −К↑
    ADD [workspace_index]      ; 253F +Я
    SUBK 1                     ; 2541 −К
    BW2 scan_next_descriptor  ; 2542 УП2
    ADDK 1                     ; 2544 +К
    ST [workspace_mode]        ; 2545 ↑Я
    JMP enable_workspace_flag  ; 2547 БП

; Dispatch $2521 index $02
; Contract · ACC zero. BF is an encoded digit. Save its value in B0. If the unsigned prefix at $43 exceeds 21, take the grammar failure path at $25DF. Otherwise form 10 × prefix + digit, write $43 and test W2 from the last add. A0 holds twice the old prefix on success.
accumulate_decimal_count:
    ADD BF                    ; 2549 +В
    ADDI $D0                  ; 254A +С
    ST B0                     ; 254C ↑В
    ADD [decimal_prefix]      ; 254D +Я
    ST A0                     ; 254F ↑А
    ADD A0                    ; 2550 +А
; Adding $EA carries at 22. Check BEFORE multiplying by ten.
; The prefix 21 followed by 9 yields 219. Prefix 22 fails even
; before a zero, as in repeat-high.
    ADDI $EA                  ; 2551 +С
    BW2 add_one_to_workspace_index ; 2553 УП2
    ADD A0                    ; 2555 +А
    ADD A0                    ; 2556 +А
    ST A0                     ; 2557 ↑А
    ADD A0                    ; 2558 +А
    ADD A0                    ; 2559 +А
    ADD A0                    ; 255A +А
    ADD A0                    ; 255B +А
    ADD A0                    ; 255C +А
    ADD B0                    ; 255D +В
; A0 is now twice the prefix. Five adds plus the digit cannot
; carry for a decimal input (5 × 42 + 9 = 219). ST preserves W2.
    ST [decimal_prefix]       ; 255E ↑Я
    BW2 add_one_to_workspace_index ; 2560 УП2
    JMP scan_next_descriptor  ; 2562 БП

; Translation descriptors · $2389 reads through $68:$69 and $238B saves the byte.
; $00–1F saves the return position and replaces the grammar cursor.
; $80–BF uses two independent controls. Other classes enter the workspace option path.
decode_grammar_descriptor:
.scope
.reg descriptor, A0
.equ class_bits, $E0
.equ family_bits, $C0
.equ action_family, $80
.equ fetch_argument, $10
.equ check_depth, $20
    ADD descriptor            ; 2564 +А
    ANDI class_bits           ; 2565 ∧
    BW1 .push_next_position   ; 2567 УП1
    ADD descriptor            ; 2569 +А
    ANDI family_bits          ; 256A ∧
    XORI action_family        ; 256C ДС
    BNW1 .set_workspace_option ; 256E УП0
    ADD descriptor            ; 2570 +А
    ANDI fetch_argument       ; 2571 ∧
    BW1 .check_depth_flag     ; 2573 УП1
    CALL translate_next_byte  ; 2575 ПВ
.check_depth_flag:
    ADD descriptor            ; 2577 +А
    ANDI check_depth          ; 2578 ∧
    BW1 .dispatch_to_workspace ; 257A УП1
.endscope
    ADD [workspace_depth]     ; 257C +Я
    SUBK 1                    ; 257E −К
    BW2 scan_next_descriptor  ; 257F УП2
    DISPATCH $2A              ; 2581 ПК
    .byte lo(dispatch_grammar_action) ; 2583 dispatch offset

.dispatch_to_workspace:
    DISPATCH $24              ; 2584 ПК
    .byte lo(dispatch_matched_action) ; 2586 dispatch offset

.push_next_position:
    CALL translate_next_byte  ; 2587 ПВ
    ADDI $69                  ; 2589 +С
    CALL push_pair            ; 258B ПВ
    ADD [workspace_offset]    ; 258D +Я
    ST [pointer_1_high]       ; 258F ↑Я
    ADD [current_byte]        ; 2591 +Я
    ST [pointer_1_low]        ; 2593 ↑Я
    JMP route_workspace_mode  ; 2595 БП

.set_workspace_option:
    ST [workspace_option]     ; 2597 ↑Я

; observed · Pass selector $2F to the pointer equality test
compare_pointer_two_and_fifteen:
    ADDI $2F                  ; 2599 +С
    CALL compare_pointer_equality ; 259B ПВ
    BW1 .poll                 ; 259D УП1
    CALL fetch_source_character ; 259F ПВ
    JMP add_two_to_workspace_index ; 25A1 БП

.poll:
    CALL poll_keyboard_across_banks ; 25A3 ПВ

; Contract · SUBK 1 sets W1 for any nonzero low mode nibble. A stored-source request fetches BF through pointer two. Zero takes the $25AA dispatch.
select_source_or_keyboard:
    ADD [console_mode]        ; 25A5 +Я
    SUBK 1                    ; 25A7 −К
    BW1 .fetch_stored ; 25A8 УП1
    DISPATCH $26              ; 25AA ПК
    .byte lo(insert_source_character) ; 25AC dispatch offset

.fetch_stored:
    CALL fetch_source_character ; 25AD ПВ · edit-line

; Dispatch $2642 index $00
; Contract · Measure one column for BF below $D0. Otherwise call П10 with the original token to get its width. Full carry after adding column and $BF detects overflow at 65. At column zero or on overflow save pointer two as the start of this line.
measure_source_width:
    ADD listing_code          ; 25AF +В
    ADDI token_width_bias     ; 25B0 +С
    BW2 .read_spelling_length ; 25B2 УП2
    ADDK 1                    ; 25B4 +К
    JMP .check_line_width     ; 25B5 БП

.read_spelling_length:
    ADD listing_code          ; 25B7 +В
    BANK                      ; 25B8 УСП
    CALL read_token_length    ; 25B9 ПВ

.check_line_width:
    ADD [output_column]       ; 25BB +Я
    ADDI $BF                  ; 25BD +С
    BW2 .save_output_position ; 25BF УП2
    ADD [output_column]       ; 25C1 +Я
    SUBK 1                    ; 25C3 −К
    BW2 .save_column          ; 25C4 УП2

.save_output_position:
    ADD [pointer_2_high]      ; 25C6 +Я
    ST [pointer_17_high]      ; 25C8 ↑Я
    ADD [pointer_2_low]       ; 25CA +Я
    ST [pointer_17_low]       ; 25CC ↑Я

.save_column:
    ADD [output_column]       ; 25CE +Я
    ST [saved_column]         ; 25D0 ↑Я
    ADD BF                    ; 25D2 +В
    CALL emit_encoded_byte    ; 25D3 ПВ
    ADDI $85                  ; 25D5 +С
    CALL increment_pointer    ; 25D7 ПВ
    ADD [interpreter_state]   ; 25D9 +Я
    SUBK 1                    ; 25DB −К
    BW1 dispatch_workspace_index ; 25DC УП1

; observed · Add two before dispatching to page $26
add_two_to_workspace_index:
    ADDK 1                    ; 25DE +К

; observed · Add one before dispatching to page $26
add_one_to_workspace_index:
    ADDK 1                    ; 25DF +К

; observed · Select a page $26 handler by the adjusted index
dispatch_workspace_index:
    DISPATCH $26              ; 25E0 ПК
    .byte lo(check_workspace_space.retry_increment_pair_6a) ; 25E2 dispatch offset from $25E0
    .byte $9C                 ; 25E3 dispatch offset via $25E0
    .byte lo(check_workspace_space) ; 25E4 dispatch offset
    .byte $38, $C0, $02, $31, $80, $F7, $3B ; 25E5 unclassified

route_workspace_mode:
    DISPATCH $24              ; 25EC ПК
    .byte lo(remember_grammar_stack) ; 25EE dispatch offset

; observed · Add A1:A2 into A3:A4 with carry
; Contract · Add A1:A2 to A3:A4, including low-byte carry. The sum replaces A3:A4.
add_pointer_pairs:
.scope
.reg addend_high, A1
.reg addend_low, A2
.reg sum_high, A3
.reg sum_low, A4
    ADD addend_high           ; 25EF +А
    ADD sum_high              ; 25F0 +А
    ST sum_high               ; 25F1 ↑А
    ADD addend_low            ; 25F2 +А
    ADD sum_low               ; 25F3 +А
    ST sum_low                ; 25F4 ↑А
    BW2 .carry_high_byte      ; 25F5 УП2
    RET                       ; 25F7 ВВ

.carry_high_byte:
    ADD sum_high              ; 25F8 +А
    ADDK.ST 1                 ; 25F9 +К↑
    RET                       ; 25FA ВВ
    .byte $38                 ; 25FB unclassified
.endscope

; Observed from $0F88. See cold-editor-3.
save_pointer_flag:
    ST [pointer_flag]         ; 25FC ↑Я
    JMP compare_pointer_two_and_fifteen.poll ; 25FE БП

; Focus · Inserting a character · Compare cursor and end before shifting the suffix.
.org $2600

; Contract · With ACC zero compare pointer two with fourteen. If inserting inside the text shift the suffix up by one, using fifteen as a temporary descending cursor and saving it in A3:A4. Increment fourteen. Page $0E reports 0013 before the final store. Otherwise put BF at pointer two and dispatch to the width calculation.
insert_source_character:
    ADDI (2 << 4) | 14        ; 2600 +С
    CALL compare_pointer_equality ; 2602 ПВ
    BW1 .extend_source        ; 2604 УП1
    ADD [pointer_15_high]     ; 2606 +Я
    ST A3                     ; 2608 ↑А
    ADD [pointer_15_low]      ; 2609 +Я
    ST A4                     ; 260B ↑А
    ADDI (14 << 4) | 15       ; 260C +С
    CALL copy_pointer         ; 260E ПВ

.compare_workspace_end:
    ADDI (15 << 4) | 2        ; 2610 +С
    CALL compare_pointer_order ; 2612 ПВ
; Equal pages compare the full offsets. Different pages use the low
; carry from $2087. Even $10 looks earlier than $0D to this test.
    BW1 .restore_cursor       ; 2614 УП1
    ADDI pointer_15_high      ; 2616 +С
    CALL read_pointed_byte    ; 2618 ПВ
    ST B0                     ; 261A ↑В
    ADDI pointer_15_low       ; 261B +С
    CALL increment_pointer    ; 261D ПВ
    ADDI pointer_15_high      ; 261F +С
    CALL write_pointed_byte   ; 2621 ПВ
    ADDI (15 << 4) | 2        ; 2623 +С
    CALL retreat_pointer_by_digit ; 2625 ПВ
    JMP .compare_workspace_end ; 2627 БП

.restore_cursor:
    ADD A3                    ; 2629 +А
    ST [pointer_15_high]      ; 262A ↑Я
    ADD A4                    ; 262C +А
    ST [pointer_15_low]       ; 262D ↑Я

.extend_source:
    ADDI pointer_14_low       ; 262F +С
    CALL increment_pointer    ; 2631 ПВ
    ADD [pointer_14_high]     ; 2633 +Я
    XORI $0E                  ; 2635 ДС
; After 3,415 characters from $00A8, the free cell is $0DFF.
; The next increment reaches $0E00 and prevents the store.
; The end increment and any shifted bytes stay in RAM. After further
; RECALL and Z attempts $0F00 passes this equality test in wait-through.
    BNW1 .put_character       ; 2637 УП0
    CALL report_pointer_limit ; 2639 ПВ · layout-edit-full

.put_character:
    ST B0                     ; 263B ↑В
    ADD BF                    ; 263C +В
    ST B0                     ; 263D ↑В
    ADDI pointer_2_high       ; 263E +С
    CALL write_pointed_byte   ; 2640 ПВ · BF to the input area, $04B3 for the final 3 in ALGOL 9+3
    DISPATCH $25              ; 2642 ПК
    .byte lo(measure_source_width) ; 2644 dispatch offset
    .byte $38                 ; 2645 unclassified

; Contract · With ACC zero and A0 at the next unused position, call П10 $0725 to clear through the first position of this eight-byte group. A0 ends one below it. Reselect the page in A1 for the header read at $3EAD. A2 still holds its offset.
fill_and_restore_page:
    BANK                      ; 2646 УСП
    CALL fill_digit_group     ; 2647 ПВ
    ADD A1                    ; 2649 +А
    PAGE                      ; 264A УСМ
    RET                       ; 264B ВВ

; observed · Test $64 before comparing BF with the space code
check_workspace_space:
    ADD [workspace_switch]    ; 264C +Я
    SUBK 1                    ; 264E −К
    BW1 .use_workspace_option ; 264F УП1
    BANK                      ; 2651 УСП
    CALL check_space_or_exclamation ; 2652 ПВ
    BNW1 .use_workspace_option ; 2654 УП0
    ADDK 1                    ; 2656 +К
    ST [workspace_ready]      ; 2657 ↑Я

.retry_increment_pair_6a:
    CALL advance_pointer_two  ; 2659 ПВ
; For stored-source modes compare the advanced pointer with the end.
; $2664 inherits equality in W1 from П9 $2096. The second $24 in END $$
; clears DISPLAY in edit-display. A line break can clear LINE earlier.
    ADD [console_mode]        ; 265B +Я
    SUBK 1                    ; 265D −К
    BNW1 .check_interpreter_mode ; 265E УП0
    ADDI (2 << 4) | 14        ; 2660 +С · edit-display
    CALL compare_pointer_equality ; 2662 ПВ · edit-display
    BNW1 .check_interpreter_mode ; 2664 УП0 · edit-display
    ST [console_mode]         ; 2666 ↑Я · edit-display

.check_interpreter_mode:
    ADD [interpreter_state]   ; 2668 +Я
    SUBK 1                    ; 266A −К
    BW1 report_workspace.route_space_check ; 266B УП1
    ADD [workspace_depth]     ; 266D +Я
    SUBK 1                    ; 266F −К
    BW1 .route_operation      ; 2670 УП1
    ST B0                     ; 2672 ↑В
    ADD BF                    ; 2673 +В
    CALL append_translation_byte ; 2674 ПВ · the same digit enters the translated stream at $00C2 via $21EE

.route_operation:
    DISPATCH $23              ; 2676 ПК
    .byte lo(poll_before_grammar_fetch) ; 2678 dispatch offset

.use_workspace_option:
    ADD [workspace_option]    ; 2679 +Я
    SUBK 1                    ; 267B −К
    BW1 .read_next_byte       ; 267C УП1
    ST B0                     ; 267E ↑В
    ADD BF                    ; 267F +В
    ST B0                     ; 2680 ↑В
    ADD [workspace_offset]    ; 2681 +Я
    SUB B0                    ; 2683 −В
    XORI $00                  ; 2684 ДС
    BNW1 .check_workspace_mode ; 2686 УП0

.retry_increment_pair_68:
    CALL advance_pointer_one  ; 2688 ПВ
    ST [workspace_ready]      ; 268A ↑Я
    ST [workspace_mode]       ; 268C ↑Я
    JMP .retry_increment_pair_6a ; 268E БП

; Entry · Option $80 asks for an inclusive range. Compare the
;   key in BF with the next byte. A borrow discards the upper
;   bound unread. In p12-pause-finish-skip $24 is below $91,
;   so advance past $169C and test the saved mode at $269C.
.read_next_byte:
    CALL translate_next_byte  ; 2690 ПВ
    ADD [current_byte]        ; 2692 +Я
    ST B0                     ; 2694 ↑В
    ST B1                     ; 2695 ↑В
    ADD BF                    ; 2696 +В
    SUB B0                    ; 2697 −В
    BW2 report_workspace.compare_upper_bound ; 2698 УП2
    CALL advance_pointer_one  ; 269A ПВ

.check_workspace_mode:
; Each SUBK 1 tests the low digit with W1. If either is nonzero,
; set workspace_flag at $250C without a diagnostic. In length-goto-x
; the same $08D5 action is retried at depth zero after the semicolon.
    ADD [workspace_mode]      ; 269C +Я
    SUBK 1                    ; 269E −К
    BW1 report_workspace.dispatch_space_result ; 269F УП1
    ADD [workspace_depth]     ; 26A1 +Я
    SUBK 1                    ; 26A3 −К
    BW1 report_workspace.dispatch_space_result ; 26A4 УП1

; Entry · Call П10 to display the grammar position and error token through $213F, then route the next operation. The number printed is the octal cursor, relative to $1600.
report_workspace:
    CALL report_pointer_across_banks ; 26A6 ПВ
    JMP check_workspace_space.route_operation ; 26A8 БП

.dispatch_space_result:
    ADDK 1                    ; 26AA +К

.route_space_check:
    DISPATCH $25              ; 26AB ПК
    .byte lo(compare_pointer_two_and_fifteen.poll) ; 26AD dispatch offset from $26AB
    .byte lo(enable_workspace_flag) ; 26AE dispatch offset
    .byte $38, $26, $3B       ; 26AF unclassified

; Entry · BF met or exceeded the lower bound. Read the next
;   grammar byte, now as the upper bound. W2 set accepts BF
;   inclusive. On failure retain the cursor there for $269C.
.compare_upper_bound:
    CALL translate_next_byte  ; 26B2 ПВ
    ADD [current_byte]        ; 26B4 +Я
    SUB BF                    ; 26B6 −В
    BW2 check_workspace_space.retry_increment_pair_68 ; 26B7 УП2
    JMP check_workspace_space.check_workspace_mode ; 26B9 БП

; Contract · With ACC zero copy [$00A8, pointer nine) backwards to just below pointer two. Predecrement both before each read and write. An empty range does nothing. At return nine is $00A8, two is the relocated start and W1 indicates equality. B0 and the indirect address cells are scratch.
move_source_backwards:
    ADD [pointer_9_high]      ; 26BB +Я
    XORI $00                  ; 26BD ДС
    BNW1 .retreat             ; 26BF УП0
    ADD [pointer_9_low]       ; 26C1 +Я
    XORI listing_origin       ; 26C3 ДС
    BNW1 .retreat             ; 26C5 УП0
    RET                       ; 26C7 ВВ

.retreat:
    CALL retreat_pointer_two  ; 26C8 ПВ
    ADDI $79                  ; 26CA +С
    CALL decrement_pointer    ; 26CC ПВ
    ADDI $78                  ; 26CE +С
    CALL read_pointed_byte    ; 26D0 ПВ
    ST B0                     ; 26D2 ↑В
    ADDI $6A                  ; 26D3 +С
    CALL write_pointed_byte   ; 26D5 ПВ
    JMP move_source_backwards ; 26D7 БП

; Contract · Rebuild the source unless already in state one. Clear the state, copy pointer fourteen to nine and two, then add four pages to two. The second addition tests the result against page $0E. Clamp at $0E00 on full carry. Continue through $2700.
relocate_edit_buffer:
    ADD [interpreter_state]   ; 26D9 +Я
    XORI $01                  ; 26DB ДС
    BW1 .save_interpreter_state ; 26DD УП1
    CALL initialize_workspace_scan ; 26DF ПВ

.save_interpreter_state:
    ST [interpreter_state]    ; 26E1 ↑Я
    ADDI (14 << 4) | 9        ; 26E3 +С
    CALL copy_pointer         ; 26E5 ПВ
    ADDI (14 << 4) | 2        ; 26E7 +С
    CALL copy_pointer         ; 26E9 ПВ
    ADD [pointer_2_high]      ; 26EB +Я
    ADDK.ST 4                 ; 26ED +К↑
    ADD [pointer_2_high]      ; 26EE +Я
    ADDI $F2                  ; 26F0 +С
; Carry comes from adding $F2 to the proposed page. In layout-recall
; $0DFF + $0400 = $11FF. The two stores replace it with $0E00.
    BW2 .clamp_at_workspace   ; 26F2 УП2
    JMP .move_text            ; 26F4 БП

.clamp_at_workspace:
    ADDI $0E                  ; 26F6 +С · layout-clamp
    ST [pointer_2_high]       ; 26F8 ↑Я · layout-clamp
    ST [pointer_2_low]        ; 26FA ↑Я · layout-recall

.move_text:
    DISPATCH $27              ; 26FC ПК
    .byte lo(finish_buffer_relocation) ; 26FE dispatch offset
    .byte $38                 ; 26FF unclassified

; Focus · Pointer transfer · Follow the packed selector into the state test.
.org $2700

; Contract · Save the new upper bound from pointer two into fourteen. Copy the text backwards, clear pointer thirteen and call the editor reset in П10. Return to the caller of $26D9.
finish_buffer_relocation:
    ADDI (2 << 4) | 14        ; 2700 +С
    CALL copy_pointer         ; 2702 ПВ
; The source ends just before pointer nine. The destination ends
; just before pointer fourteen. Copy high addresses first to handle overlap.
    CALL move_source_backwards ; 2704 ПВ
    ST [pointer_13_high]      ; 2706 ↑Я
    ST [pointer_13_low]       ; 2708 ↑Я
    CALL reset_editor_across_banks ; 270A ПВ
    RET                       ; 270C ВВ

; Observed from $28CB. See key-tran.
; Entry · Copy pointer two to seven. Subtract the saved relocation offset, including a high-byte correction for low borrow. Append the resulting original address to the map at pointer three. Scan backwards from the last output byte to find its spelling. The second pair records the spelling start.
remember_record_spelling:
    ADDI $27                  ; 270D +С
    CALL copy_pointer         ; 270F ПВ
    ADD [saved_stack_low]     ; 2711 +Я
    ST B0                     ; 2713 ↑В
    ADD [pointer_7_low]       ; 2714 +Я
    SUB B0                    ; 2716 −В
    ST [pointer_7_low]        ; 2717 ↑Я
    BW2 finish_record_address ; 2719 УП2
    ADDK 1                    ; 271B +К

; Entry · ACC is one for low borrow and zero otherwise. Include it in the high subtrahend. Append the address, clear the letter flag and set pointer ten to pointer nine minus one. Pointer eleven holds the start of the spelling.
finish_record_address:
    ADD [saved_stack_high]    ; 271C +Я
    ST B0                     ; 271E ↑В
    ADD [pointer_7_high]      ; 271F +Я
    SUB B0                    ; 2721 −В
    ST [pointer_7_high]       ; 2722 ↑Я
    CALL append_pointer_seven ; 2724 ПВ
    ST [saw_name_letter]      ; 2726 ↑Я
    ADDI $9A                  ; 2728 +С
    CALL copy_pointer         ; 272A ПВ
    ADDI $7B                  ; 272C +С
    CALL decrement_pointer    ; 272E ПВ

; Entry · Read through pointer ten. W2 clear from $20D5 ends the scan and appends pointer eleven. Otherwise B0 holds a digit or a name character. The RET after $273A returns through the call to $270D.
scan_spelling_backwards:
    ADDI $7A                  ; 2730 +С
    CALL read_pointed_byte    ; 2732 ПВ
    CALL classify_letter_or_digit ; 2734 ПВ
    BW2 distinguish_leading_digits ; 2736 УП2
    ADDI $7C                  ; 2738 +С
    CALL append_pair          ; 273A ПВ
    RET                       ; 273C ВВ

; Entry · Enter with B0 in the accepted set. A letter sets saw_name_letter. A digit can move the spelling start only while that flag is clear. In 23A the scan of A stops extending the start before 3 and 2.
distinguish_leading_digits:
    ADD B0                    ; 273D +В
    CALL decode_digit         ; 273E ПВ
    BW2 test_leading_digit    ; 2740 УП2
    ADDK 1                    ; 2742 +К
    ST [saw_name_letter]      ; 2743 ↑Я
    JMP extend_spelling_left  ; 2745 БП

; Entry · A digit to the left of a recorded letter belongs to the preceding field. Keep pointer eleven fixed but continue looking for a delimiter. A run of digits alone extends the numeric label.
test_leading_digit:
    ADD [saw_name_letter]     ; 2747 +Я · edit-label-pair
    SUBK 1                    ; 2749 −К
    BW1 extend_spelling_left.previous ; 274A УП1

; Entry · Copy pointer ten to eleven as the earliest byte to reproduce. The entry at $2750 only decrements ten. Both paths test the next character to the left.
extend_spelling_left:
    ADDI $AB                  ; 274C +С
    CALL copy_pointer         ; 274E ПВ

.previous:
    ADDI $7B                  ; 2750 +С
    CALL decrement_pointer    ; 2752 ПВ
    JMP scan_spelling_backwards ; 2754 БП

; Contract · With ACC zero a nonzero low state nibble saves pointer fourteen to nine and initializes pointer two to $0E00. Otherwise restore pointer two only when depth is nonzero. Copy two to one and scan using the workspace loop at $2798.
initialize_workspace_scan:
    ADD [interpreter_state]   ; 2756 +Я
    SUBK 1                    ; 2758 −К
    BW1 .copy_workspace_pair  ; 2759 УП1
    ADD [workspace_depth]     ; 275B +Я
    XORI $00                  ; 275D ДС
    BW1 .copy_scan_pointer    ; 275F УП1
    ADD [saved_pointer_two_high] ; 2761 +Я · trainer-144
    ST [pointer_2_high]       ; 2763 ↑Я · trainer-144
    ADD [saved_pointer_two_low] ; 2765 +Я · trainer-144
    ST [pointer_2_low]        ; 2767 ↑Я · trainer-144
    JMP .copy_scan_pointer    ; 2769 БП · trainer-144

.copy_workspace_pair:
    ADDI (14 << 4) | 9        ; 276B +С
    CALL copy_pointer         ; 276D ПВ
    ADDI $0E                  ; 276F +С
    ST [pointer_2_high]       ; 2771 ↑Я
    ST [pointer_2_low]        ; 2773 ↑Я

.copy_scan_pointer:
    ADDI (2 << 4) | 1         ; 2775 +С
    CALL copy_pointer         ; 2777 ПВ
    CALL move_source_backwards ; 2779 ПВ
    ADDI $0E                  ; 277B +С
    ST [pointer_3_high]       ; 277D ↑Я
    ST [pointer_3_low]        ; 277F ↑Я
    ST [copy_verbatim]        ; 2781 ↑Я
    ADDI $0F                  ; 2783 +С
    ST [pointer_0_high]       ; 2785 ↑Я
    SUBK 1                    ; 2787 −К
    ST [pointer_0_low]        ; 2788 ↑Я
    ADD [pointer_2_low]       ; 278A +Я
    ADDI $58                  ; 278C +С
    ST [saved_stack_low]      ; 278E ↑Я
    BW2 .save_pointer_two     ; 2790 УП2
    SUBK 1                    ; 2792 −К

.save_pointer_two:
    ADD [pointer_2_high]      ; 2793 +Я
    ST [saved_stack_high]     ; 2795 ↑Я
    ST B0                     ; 2797 ↑В

.repeat:
    ADDI $21                  ; 2798 +С
    CALL compare_pointer_order ; 279A ПВ
    BW1 .read_scan_byte       ; 279C УП1
    ADD [copy_verbatim]       ; 279E +Я
    SUBK 1                    ; 27A0 −К
    BNW1 copy_unquoted_character.mark_workspace ; 27A1 УП0
    ADDI (9 << 4) | 14        ; 27A3 +С
    CALL copy_pointer         ; 27A5 ПВ
    RET                       ; 27A7 ВВ

.read_scan_byte:
    CALL fetch_source_character ; 27A8 ПВ
    ADD [copy_verbatim]       ; 27AA +Я
    SUBK 1                    ; 27AC −К
    BW1 .advance_scan         ; 27AD УП1
    ADD listing_code          ; 27AF +В
    ST A0                     ; 27B0 ↑А
; A0 holds the record code. The high nibble supplies exactly sixteen
; slots, $27B4–C3. A set copy_verbatim bypasses this classification.
; After the SWITCH jump in edit-cross, $10 and $11 also reach the
; reference reader. The original source has no such references.
; Ordinary text advances the input and output once. Multi-byte records
; consume a different number of bytes from the number they produce.
    ADD.H A0                  ; 27B1 +СА
    DISPATCH $27              ; 27B2 ПК
    .byte lo(read_listing_reference) ; 27B4 dispatch offset from $27B2
    .byte lo(read_listing_reference) ; 27B5 dispatch offset · edit-cross
    .byte lo(.advance_scan)   ; 27B6 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27B7 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27B8 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27B9 high nibble 5 · edit-format
    .byte lo(.advance_scan)   ; 27BA high nibble 6 · keys-edit
    .byte lo(.advance_scan)   ; 27BB high nibble 7 · keys-edit
    .byte lo(route_listing_record) ; 27BC dispatch offset from $27B2
    .byte lo(.restore_comma)  ; 27BD high nibble 9 · edit-if
    .byte lo(copy_unquoted_character) ; 27BE dispatch offset from $27B2
    .byte lo(copy_unquoted_character) ; 27BF dispatch offset from $27B2
    .byte lo(restore_listing_character) ; 27C0 high nibble C · edit-format
    .byte lo(.advance_scan)   ; 27C1 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27C2 dispatch offset from $27B2
    .byte lo(.advance_scan)   ; 27C3 dispatch offset from $27B2

; The editor restores a comma for each class-nine record in IF(A)2,2,2.
.restore_comma:
    ADDI $2C                  ; 27C4 +С · edit-if
    ST listing_code           ; 27C6 ↑В

.advance_scan:
    CALL advance_pointer_two  ; 27C7 ПВ

.emit:
    CALL place_listing_character ; 27C9 ПВ
    ADDI $79                  ; 27CB +С
    CALL increment_pointer    ; 27CD ПВ
    JMP .repeat               ; 27CF БП

; Observed from $27B2. See cold-editor-3.
; Entry · For classes A and B clear bit seven of BF. Skip a double quote entirely. Other bytes take the one-byte copy path. The separate entry at $27DE sets verbatim mode for the remaining source.
copy_unquoted_character:
    ADD listing_code          ; 27D1 +В
    ANDI $7F                  ; 27D2 ∧
    ST listing_code           ; 27D4 ↑В
    ADD listing_code          ; 27D5 +В
    XORI $22                  ; 27D6 ДС
    BNW1 initialize_workspace_scan.advance_scan ; 27D8 УП0
    CALL advance_pointer_two  ; 27DA ПВ
    JMP initialize_workspace_scan.repeat ; 27DC БП

.mark_workspace:
    ADDK 1                    ; 27DE +К
    ST [copy_verbatim]        ; 27DF ↑Я
    ADDI (14 << 4) | 1        ; 27E1 +С
    CALL copy_pointer         ; 27E3 ПВ
    JMP initialize_workspace_scan.repeat ; 27E5 БП

; Entry · For $C0–CF add $50 modulo 256 to select length indices 16–31. Advance pointer two by that length. Use the original low nibble to recover a single source character. Join the write after the normal increment.
restore_listing_character:
    ADD listing_code          ; 27E7 +В · edit-format
    ADDI $50                  ; 27E8 +С
    CALL read_record_length   ; 27EA ПВ
    ADDI (2 << 4)             ; 27EC +С
    CALL advance_pointer_by_digit ; 27EE ПВ
    ADD listing_code          ; 27F0 +В
    CALL lookup_listing_character ; 27F1 ПВ
    ST listing_code           ; 27F3 ↑В
    JMP initialize_workspace_scan.emit ; 27F4 БП

; Observed from $27B2. See key-tran.
; Entry · Read the two-byte reference at pointer two into seven. Undo the single advance made while fetching the low byte. Dispatch index one to search the address map. Class eight enters $27FB directly with index zero.
read_listing_reference:
    ADDI $72                  ; 27F6 +С
    CALL rewind_indirect_pointer ; 27F8 ПВ
    ADDK 1                    ; 27FA +К

; Observed from $27B2. See cold-editor-3.
; Entry · Index zero processes a class-eight record. Index one resolves a two-byte reference. DISPATCH selects page $28 and clears ACC.
route_listing_record:
    DISPATCH $28              ; 27FB ПК
    .byte lo(select_named_record) ; 27FD dispatch offset from $27FB
    .byte lo(find_reference_spelling) ; 27FE dispatch offset from $27FB
    .byte $38                 ; 27FF unclassified
