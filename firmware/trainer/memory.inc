; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Direct addresses. The selected RAM page determines physical storage.
.var pointer_0_high = $66
.var pointer_0_low = $67
.var pointer_1_high = $68
.var pointer_1_low = $69
.var pointer_2_high = $6A
.var pointer_2_low = $6B
.var pointer_3_high = $6C
.var pointer_3_low = $6D

; Alternate entries that also supply the preceding instruction’s operand.
.equ enter_product_from_tail, $0808
.equ bias_integer_count, $0950
.equ use_b4_as_spelling_page, $2101
.equ decode_dimension, $2312
.equ bias_last_pointer_read, $2382
.equ add_digit_before_scope_test, $2DA0
.equ reload_zero_page, $3501
.equ use_pair_at_page_end, $3730
.equ call_through_jump_operand, $38B4
.equ negate_copy_offset, $3951

; Additional direct offsets used by the reviewed helpers.
.var control_flags = $44
.var current_byte = $47
.var pointer_4_high = $6E
.var pointer_4_low = $6F
.var pointer_7_high = $74
.var pointer_7_low = $75
.var pointer_8_high = $76
.var pointer_8_low = $77
.var pointer_9_high = $78
.var pointer_9_low = $79
.var pointer_15_high = $84
.var pointer_15_low = $85

; Register aliases apply only inside the transfer helper.
.reg source_pair, A1
.reg destination_pair, A0

; Contextual offsets. See uses in the named routines before reusing a byte.
.equ dimension_tail, $06
.equ dimension_digits, $07
.equ workspace_mode, $35
.equ arithmetic_counter, $37
.equ expression_mode, $38
; During typed transfers the trainer reuses the translator workspace.
.equ language_mode, $38
.equ named_field, $3A
.equ boolean_field, $3C
.equ pending_real, $3D
.equ boolean_value, $42
.equ items_left_high, $7E
.equ items_left_low, $7F
.equ false_token, $EA
.equ true_token, $E8
.equ invalid_boolean, $5F
.equ integer_range_error, $44
.equ underflow_error, $57
.equ label_class, $07
.equ entier_range_error, $58
.equ expression_flag_a, $3A
.equ workspace_byte, $3B
.equ expression_flag_b, $3B
.equ translator_left, $3C
.equ workspace_aux, $3C
.equ expression_bit_five, $3C
.equ translator_right, $3D
.equ expression_bit_four, $3D
.equ translator_first, $42
.equ expression_flags, $42
; Three successive uses in the loop test at $3269…$329F.
.equ first_candidate, $42
.equ step_sign, $42
.equ continue_loop, $42
.equ expression_state, $43
.equ execution_mode, $51
.equ output_column, $53
.equ output_row, $55
.equ arithmetic_limit, $5B
.equ console_mode, $60
.equ printer_echo, $62
.equ dimension_high, $7E
.equ dimension_low, $7F
.equ column_mask, 63
.equ copy_ten_to_two, $A2
.equ copy_eleven_to_nine, $B9

; The same offset can change owners between subsystems.
.equ interpreter_state, $31
.equ evaluation_flag, $33
.equ evaluation_selector, $34
.equ saved_mode_nibble, $35
.equ workspace_flag, $36
.equ workspace_depth, $37
.equ saved_console_mode, $3E
.equ translation_flag, $3F
.equ editor_control, $41
.equ workspace_index, $43
.equ device_code, $45
.equ stacked_code, $45
.equ tagged_code, $46
.equ expression_selector, $4D
.equ selector_count, $4E
.equ numeric_mode, $58
.equ editor_switch, $5A
.equ precision_digits, $5B
.equ workspace_option, $5B
.equ runtime_mode, $5C
.equ pointer_flag, $5E
.equ key_state, $61
.equ workspace_switch, $64
.equ size_high, $7E
.equ size_low, $7F

; Local roles inferred from stores, subsequent reads and paired calls.
.equ leading_digits, $07
.equ saved_sign, $30
.equ saved_expression_bit, $32
.equ execution_code, $40
.equ saved_program_byte, $42
.equ expression_count, $48
; Decimal source counts, assignment records and statement function return.
.equ decimal_prefix, $43
.equ initializer_repetitions, $48
.equ repeat_initial_value, $17
.equ statement_function_tag, $08
.reg execution_class, A4
.reg restored_selector, A5
.equ workspace_offset, $4A
; In a FORTRAN numeric FORMAT, w and d of Fw.d / Ew.d occupy different
; bytes. The field count is independent of the group count at $49.
.equ field_repetitions, $48
.equ literal_count, $48
.equ output_list_done, $3B
.equ field_width, $4B
.equ fraction_places, $4C
.equ exponent_format, $3F
.equ real_field, $3D
.reg point_distance, A0
.reg field_mode, A1
.reg field_columns, A2
.reg needs_minus, A3
.reg point_written, A3
.reg field_is_real, A5
.reg digits_to_emit, BA
.reg available_digits, A2
.reg digit_pair_index, A4
.reg digit_half, BD
.equ e_fixed_columns, 6
.equ code_high, $52
.equ workspace_ready, $5D
.equ saved_execution_b2, $5F
.equ saved_output_b2, $65
.equ pointer_5_high, $70
.equ pointer_6_high, $72
.equ pointer_6_low, $73
.equ pointer_10_high, $7A
.equ pointer_10_low, $7B
.equ pointer_11_high, $7C
.equ pointer_11_low, $7D
.equ pointer_13_high, $80
.equ pointer_13_low, $81
.equ pointer_14_high, $82
.equ pointer_14_low, $83
.equ printer_state, $86
.equ pointer_17_high, $88
.equ pointer_17_low, $89
.equ saved_stack_high, $8C
.equ saved_stack_low, $8D
.equ saved_pointer_two_high, $8E
.equ saved_pointer_two_low, $8F
.equ digit_cursor, $98

; While the grammar checks an identifier or a statement number, action
; $0E clears this byte and $0F counts the accepted characters.
.equ name_length, $43
.equ boolean_marker, $3B
.equ boolean_class, $3C
.equ mark_boolean, $80
; Execution listing and comment records
.equ listing_mode, $58
.equ debug_mode, 2
.equ comma_character, $2C
; The two keyboard registers have separate ROM rows. BF holds a matrix
; contact up to $0F4C and a translated token or character afterwards.
.reg raw_contact, BF
.reg translated_key, BF
.equ last_console_control, $1F
.equ recall_command, $0B
.equ delete_command, $0C
.equ key_code, $50
.equ saved_column, $54

; EDIT and DELETE use source codes in BF. The screen position is zero based.
.reg listing_code, BF
.reg columns_to_blank, B6
.reg copied_character, B4
.reg numeric_label, B5
.equ source_newline, $21
.equ token_width_bias, $30
.equ display_columns, 64
.equ listing_origin, $A8
; Tags in the translated stream. See trainer-program.md for digit controls.
.equ translation_block_tag, $8B
.equ numeric_text_tag, $8D
.equ copy_verbatim, $39
.equ saw_name_letter, $64

; Integer conversion for DIMENSION, FORMAT, array and SWITCH indices.
.reg bound_exponent, B2
.reg leading_pair, A0
.reg tens_units, A1
.reg trailing_pair, A2

; SWITCH selects a translated address. A3 and A6 survive the integer conversion.
.reg switch_length, A3
.reg entries_left, A6
.reg reference_page, BF
.equ reference_limit, $20
.equ invalid_switch, $43

; Console vocabulary reader and diagnostic output
.reg token_remaining, B7
.reg token_offset, B8
.reg token_page, B9
.equ digit_zero, $30
.equ decimal_point, $2E
.equ exponent_marker, $45
.equ plus_sign, $2B
.equ minus_sign, $2D
.reg source_character, BF
.reg literal_exponent, BC
.equ error_token, $DE

; The execution path increments and decrements $45 and folds it into $44.
; The stacked-code and device paths use the same physical cell.
.equ execution_count, $45
.equ run_digits, 6
.equ double_run_digits, 12
.equ editor_diagnostic_base, $13
.equ poll_diagnostic_base, $15
.equ printer_missing, $62
.equ selector_diagnostic_base, $2A

; Name search in the translator. These bits belong to different bytes.
; BE holds a tag, $44 holds control flags and $3E holds BE bit four.
.reg spelling_length, A3
.reg reference_class, B7
.reg unresolved_tag, B8
.reg name_match, BB
.reg crossed_loops, BC
.reg boundary_flag, BD
.reg name_tag, BE
.equ open_do_tag, $40
.equ candidate_length, $43
.equ saved_tag_bit_four, $3E
.equ external_class, 9
.equ procedure_comment, $0E

; ALGOL bounds and the built-in function directory. A block edge stops
; the local search. Both an array-bound edge ($60) and a loop edge
; ($40) allow it to continue, but only the first leaves $20 in BD.
.equ pointer_12_high, $7E
.equ pointer_12_low, $7F
.equ bound_edge_bit, $20
.equ continue_search_bit, $40
.equ intrinsic_class, $01
.reg function_index, B3
.reg spelling_offset, B5
.reg directory_entry, BE
.reg letters_left, A3
.reg expected_letter, A4

; Procedure references at RUN. $3A denotes a name rather than a value
; on the argument path. $51 holds the class and $4E the argument count.
.reg linked_formal, BA
.reg followed_link, B9
.reg translation_language, B6
.equ named_actual, $3A
.equ actual_class, $51
.equ argument_count, $4E
.equ function_class, $04
.equ assignment_priority, $02
.equ token_priority, $43
.equ assignment_token, $3D
.equ algol_assignment, $DD
.equ array_arity_error, $32
.equ label_marker, $A2
.equ error_loop_entry, $39
.equ reference_error_base, $3C
.equ format_repeat_count, $49
.equ saved_decimal_pairs, $90

; П12, device eight. The $0B command takes motion on OUT. $04 and $0F
; return different inputs. See trainer-block.md and 3.030.002 ТО, tables 10–11.
.reg tape_retries, A0
.reg drive_flags, A1
.reg verify_only, A2
.reg tape_offline, A3
.reg transfer_byte, A4
.reg block_sum, A5
.reg block_page, A6
.reg block_offset, A7
.equ first_record_byte, $00
.reg tape_command, BF
.equ tape_device, $08
.equ tape_key, $10
.equ drive_status_command, $0F
.equ motion_command, $0B
.equ first_write_command, $08
.equ next_write_command, $09
.equ read_separator_command, $0C
.equ read_byte_command, $0D
.equ stop_playback, $08
.equ play_forward, $0C
.equ rewind_motion, $0F
.equ drive_ready_mask, $01
.equ start_marker_mask, $02
.equ drive_moving_mask, $08
.equ write_protect_mask, $10
.equ request_status_mask, $03
.equ block_page_limit, $10
.equ last_before_working_registers, $17
.equ last_working_register, $1F
.equ error_tape_offline, $63
.equ error_write_protected, $64
.equ error_bad_block, $65
