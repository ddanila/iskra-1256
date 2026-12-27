; © Искра-1256 ROM developers, not named, c. 1982. Period work, reconstructed by LLM, Danila Sukharev, 2026. Source: https://github.com/radioegor146/iskra-1256
; Input fields and variable assignment
; ====================================

; Focus · Input completion · Track the translation mode before returning to execution.
.org $1800

finish_input_translation:
    BANK                      ; 1800 УСП
    CALL restore_translation_registers ; 1801 ПВ
    SUBK 1                    ; 1803 −К
    ADD [statement_flag]      ; 1804 +Я
    BW2 begin_set_transfer_mode_one ; 1806 УП2
    CALL report_syntax        ; 1808 ПВ
    BANK                      ; 180A УСП
    CALL warm_prompt          ; 180B ПВ

; observed · Enter the A4 mode ladder at offset three
; Contract · Add three to ACC before writing the low mode nibble in A4. The next two entries share this tail.
add_three_to_input_mode:
    ADDK 1                    ; 180D +К

; observed · Enter the A4 mode ladder at offset two
add_two_to_input_mode:
    ADDK 1                    ; 180E +К

; observed · Add one before saving the mode in the low nibble of A4
add_one_to_input_mode:
    ADDK 1                    ; 180F +К

set_input_mode:
    ST.L A4                   ; 1810 ↑МА

preserve_input_position:
    CALL test_cursor_page_one ; 1811 ПВ
    BNW1 .dispatch_input_mode ; 1813 УП0
    CALL restore_editor_position ; 1815 ПВ

.dispatch_input_mode:
    CALL save_work_position   ; 1817 ПВ
    SUB.H A3                  ; 1819 −СА
    BW1 acknowledge_and_count_keys ; 181A УП1
    ADD.L A4                  ; 181C +МА
    DISPATCH $18              ; 181D ПК
    .byte lo(save_input_state_and_poll) ; 181F dispatch offset
    .byte lo(select_completion_message) ; 1820 dispatch offset via $181D
    .byte lo(prepare_keyboard_poll) ; 1821 dispatch offset
    .byte lo(prepare_keyboard_poll) ; 1822 dispatch offset

; Dispatch $181D index $00
save_input_state_and_poll:
    CALL save_editor_b2       ; 1823 ПВ
    JMP prepare_keyboard_poll ; 1825 БП

; Start-stop jumps arrive with ACC zero. $1510 saved the comparison
; result in B4. A skipped jump borrows, a taken jump sets W2.
select_completion_message:
    SUB B4                    ; 1827 −В
    BW2 show_completed        ; 1828 УП2

; Audit · jump-skipped
show_not_completed:
    CALL emit_not_completed_message ; 182A ПВ
    JMP prepare_keyboard_poll ; 182C БП

; Audit · trap-1
show_completed:
    CALL emit_completed_message ; 182E ПВ


; observed · Prepare the saved input state before keyboard acknowledgment
prepare_keyboard_poll:
    CALL begin_inner_limit    ; 1830 ПВ

; observed · Acknowledge the keyboard and increment $80
acknowledge_and_count_keys:
    CALL acknowledge_keyboard ; 1832 ПВ
    ADD [input_counter]       ; 1834 +Я
    ADDK.ST 1                 ; 1836 +К↑
    BNW1 select_input_device  ; 1837 УП0
    SUBK.ST 1                 ; 1839 −К↑

; observed · POLL and BW2 at 183A–183B
keyboard_poll:
    POLL                      ; 183A Опрос
    BW2 key_ready             ; 183B УП2

dispatch_after_keyboard_wait:
    CALL snapshot_work_cursor ; 183D ПВ
    ADD.H A3                  ; 183F +СА
    DISPATCH $18              ; 1840 ПК
    .byte lo(check_program_end_across_banks) ; 1842 dispatch offset
    .byte lo(keyboard_poll)   ; 1843 dispatch offset
    .byte lo(prepare_reverse_input_cursor) ; 1844 dispatch offset

check_program_end_across_banks:
    BANK                      ; 1845 УСП
    CALL end_check            ; 1846 ПВ

; Dispatch $1840 index $02
prepare_reverse_input_cursor:
    CALL check_for_comma_across_banks ; 1848 ПВ
    PAGE                      ; 184A УСМ ?

; observed · Taken keyboard branch from 183B
key_ready:
    ORI $90                   ; 184B ∨
    ST A7                     ; 184D ↑А
    ST BD                     ; 184E ↑В

.retry_previous_program_byte:
    CALL previous_program_byte ; 184F ПВ
    ADD A5                    ; 1851 +А
    XCHG                      ; 1852 Обмен
    ST A0                     ; 1853 ↑А
    IO                        ; 1854 Вызов
    XORI $06                  ; 1855 ДС
    BNW1 .check_retry         ; 1857 УП0
    ORI $FB                   ; 1859 ∨ ?
    ST [input_counter]        ; 185B ↑Я ?
    ADD.H A3                  ; 185D +СА ?
    XORI $01                  ; 185E ДС ?
    BNW1 .begin_restore_work_position ; 1860 УП0 ?
    ADD A5                    ; 1862 +А ?
    ST [$10]                  ; 1863 ↑Я ?
    SUBK 1                    ; 1865 −К ?
    ST.L A3                   ; 1866 ↑МА ?
    CALL set_statement_scan_mode ; 1867 ПВ ?

.begin_restore_work_position:
    CALL restore_work_position ; 1869 ПВ ?
    CALL push_return_cursor   ; 186B ПВ ?

.check_retry:
    ADD A7                    ; 186D +А
    ADDK 3                    ; 186E +К
    BW1 .retry_previous_program_byte ; 186F УП1

select_input_device:
    ADD [selected_input]      ; 1871 +Я
    XCHG                      ; 1873 Обмен
    ST A0                     ; 1874 ↑А

; observed · Device 1 selection
select_keyboard:
    IO                        ; 1875 Вызов
    XORI $06                  ; 1876 ДС
    BNW1 dispatch_after_keyboard_wait ; 1878 УП0
    ADD.H A3                  ; 187A +СА
    XORI $01                  ; 187B ДС
    BNW1 .read_input_status   ; 187D УП0
    RET                       ; 187F ВВ

.read_input_status:
    ADDK 4                    ; 1880 +К

; observed · Command 4 during keyboard scan
keyboard_status:
    IO                        ; 1881 Вызов
    XCHG                      ; 1882 Обмен
    XORI $4E                  ; 1883 ДС
    BNW1 dispatch_after_keyboard_wait ; 1885 УП0
    CALL prepare_stop_message ; 1887 ПВ
    CALL begin_reset_cursor_for_edit ; 1889 ПВ
    PAGE                      ; 188B УСМ ?

scan_input_operand:
    CALL previous_program_byte ; 188C ПВ
    CALL test_marker_33       ; 188E ПВ
    BNW1 .compare_a5_with_2f  ; 1890 УП0
    CALL save_target_a0       ; 1892 ПВ ?
    JMP .read_index_and_restore ; 1894 БП ?

.compare_a5_with_2f:
    CALL test_marker_2f       ; 1896 ПВ
    BNW1 .read_index          ; 1898 УП0
    CALL decode_string_index  ; 189A ПВ
    JMP .read_index_and_restore ; 189C БП

.read_index:
    CALL fetch_reversed_index ; 189E ПВ ?
    ST B3                     ; 18A0 ↑В ?
    ADDK 1                    ; 18A1 +К ?
    ST B5                     ; 18A2 ↑В ?

.read_index_and_restore:
    ADD A2                    ; 18A3 +А
    ST BE                     ; 18A4 ↑В
    SUBK 1                    ; 18A5 −К
    ST B2                     ; 18A6 ↑В
    CALL fetch_reversed_index ; 18A7 ПВ
    ADD BE                    ; 18A9 +В
    ST A2                     ; 18AA ↑А
    ADD B5                    ; 18AB +В
    ST BE                     ; 18AC ↑В
    SUB B5                    ; 18AD −В
    BW2 .retreat_and_retry    ; 18AE УП2

.count_input_bytes:
    ADD B5                    ; 18B0 +В
    SUBK.ST 1                 ; 18B1 −К↑
    BW2 .compare_input_byte   ; 18B2 УП2
    ST A1                     ; 18B4 ↑А
    JMP .read_input_index     ; 18B5 БП

.compare_input_byte:
    ADD B3                    ; 18B7 +В
    PAGE                      ; 18B8 УСМ
    ADD [A2]                  ; 18B9 +(А)
    SUB A1                    ; 18BA −А
    SUBK 1                    ; 18BB −К
    BW2 .resume_decrement_a2  ; 18BC УП2
    SUB B5                    ; 18BE −В
    BW2 .compare_be_with_00   ; 18BF УП2

.measure_remaining_span:
    ADD BE                    ; 18C1 +В
    SUB B5                    ; 18C2 −В
    ST A1                     ; 18C3 ↑А

.read_input_index:
    ADD A1                    ; 18C4 +А
    ST BE                     ; 18C5 ↑В

.repeat:
    CALL read_index_from_program ; 18C6 ПВ
    BW2 .compare_input_limit  ; 18C8 УП2
    SUB B2                    ; 18CA −В
    BW2 abort_byte_operand_range ; 18CB УП2
    ADD BE                    ; 18CD +В
    ST [A2]                   ; 18CE ↑(А)
    CALL prepare_program_store ; 18CF ПВ
    JMP set_input_mode        ; 18D1 БП

.compare_input_limit:
    SUB B2                    ; 18D3 −В
    BW2 .prepare_carry        ; 18D4 УП2
    CALL prepare_program_store ; 18D6 ПВ

.load_1_into_b5:
    CALL load_1_into_b5       ; 18D8 ПВ
    JMP set_input_mode        ; 18DA БП

.resume_decrement_a2:
    CALL retreat_second_text_pointer ; 18DC ПВ
    JMP .count_input_bytes    ; 18DE БП

.compare_be_with_00:
    ADD BE                    ; 18E0 +В ?
    XORI $00                  ; 18E1 ДС ?
    BNW1 .measure_remaining_span ; 18E3 УП0 ?
    ST B2                     ; 18E5 ↑В ?
    JMP .repeat               ; 18E6 БП ?

.prepare_carry:
    ADDK 2                    ; 18E8 +К ?
    ST [decimal_carry]        ; 18E9 ↑Я ?
    ADDI $56                  ; 18EB +С ?
    ST A2                     ; 18ED ↑А ?
    CALL load_long_digit_pair ; 18EE ПВ ?
    CALL prepare_copy_and_reset_index ; 18F0 ПВ ?
    JMP .load_1_into_b5       ; 18F2 БП ?

.retreat_and_retry:
    SUBK.ST 1                 ; 18F4 −К↑ ?
    JMP .compare_input_byte   ; 18F5 БП ?

begin_set_transfer_mode_one:
    CALL set_transfer_mode_one ; 18F7 ПВ ?

abort_byte_operand_range:
    CALL report_byte_operand_range ; 18F9 ПВ ?

count_delete_across_banks:
    BANK                      ; 18FB УСП
    CALL count_delete         ; 18FC ПВ
    RET                       ; 18FE ВВ
    .byte $00                 ; 18FF unclassified

; Focus · Input indexing · Follow the saved A2 and its doubled offset.
.org $1900

scale_group_number:
    ST A2                     ; 1900 ↑А

scale_group_index_by_eight:
    ADD A2                    ; 1901 +А
    ADD A2                    ; 1902 +А
    ADD A2                    ; 1903 +А
    ADD A2                    ; 1904 +А
    ST A2                     ; 1905 ↑А
    ADD A2                    ; 1906 +А
    ADD A2                    ; 1907 +А
    ST A2                     ; 1908 ↑А
    RET                       ; 1909 ВВ

; observed · Read two previous bytes and dispatch using the first
fetch_pair_and_dispatch:
    CALL previous_program_byte ; 190A ПВ
    ADD A5                    ; 190C +А
    ST A0                     ; 190D ↑А
    CALL previous_program_byte ; 190E ПВ
    ADDK 3                    ; 1910 +К
    ST.L A4                   ; 1911 ↑МА
    ADD A0                    ; 1912 +А
    DISPATCH $19              ; 1913 ПК
    .byte lo(set_outer_limit) ; 1915 dispatch offset
    .byte lo(set_editor_setting) ; 1916 dispatch offset
    .byte lo(test_input_digit_range) ; 1917 dispatch offset
    .byte lo(set_output_selection) ; 1918 dispatch offset
    .byte $8A, $94, $99, $A3, $AA, $AF, $B9 ; 1919 unclassified
    .byte lo(save_statement_default) ; 1920 dispatch offset via $1913
    .byte lo(set_media_setting) ; 1921 dispatch offset
    .byte $CD                 ; 1922 unclassified
    .byte lo(compare_and_save_editor_position) ; 1923 possible offset for $1913
    .byte lo(set_input_selection) ; 1924 dispatch offset
    .byte lo(load_a5_into_output_device) ; 1925 dispatch offset
    .byte lo(select_io_device_with_a5) ; 1926 dispatch offset
    .byte $F2, $FD            ; 1927 unclassified

set_outer_limit:
    ADD A5                    ; 1929 +А
    ST [outer_limit]          ; 192A ↑Я
    CALL previous_program_byte ; 192C ПВ
    ADD A5                    ; 192E +А
    ST [inner_limit]          ; 192F ↑Я
    JMP resume_preserve_input_position ; 1931 БП

; Dispatch $1913 index $02
test_input_digit_range:
    SUB A5                    ; 1933 −А
    BW2 .route_input_selector ; 1934 УП2
    SUB A5                    ; 1936 −А
    ADDI $0A                  ; 1937 +С
    BW2 .route_input_selector ; 1939 УП2
    JMP add_1_into_b1         ; 193B БП

.route_input_selector:
    ADD A5                    ; 193D +А
    DISPATCH $19              ; 193E ПК
    .byte lo(add_five_to_b1_selector) ; 1940 dispatch offset
    .byte lo(add_five_to_b1_selector) ; 1941 possible offset for $193E
    .byte lo(add_five_to_b1_selector) ; 1942 possible offset for $193E
    .byte lo(add_five_to_b1_selector) ; 1943 possible offset for $193E
    .byte lo(add_five_to_b1_selector) ; 1944 dispatch offset
    .byte lo(add_4_via_ladder) ; 1945 dispatch offset
    .byte lo(add_4_via_ladder) ; 1946 dispatch offset
    .byte lo(select_input_mode_three) ; 1947 possible offset for $193E
    .byte lo(select_input_mode_three) ; 1948 dispatch offset
    .byte lo(select_input_mode_two) ; 1949 possible offset for $193E
    .byte lo(select_input_mode_two) ; 194A dispatch offset

; observed · Enter the B1 selector ladder five increments before the store
add_five_to_b1_selector:
    ADDK 1                    ; 194B +К

add_4_via_ladder:
    ADDK 1                    ; 194C +К

; Dispatch $193E index $08
select_input_mode_three:
    ADDK 1                    ; 194D +К

; Dispatch $193E index $0A
select_input_mode_two:
    ADDK 1                    ; 194E +К

add_1_into_b1:
    ADDK 1                    ; 194F +К
    ST B1                     ; 1950 ↑В
    CALL previous_program_byte ; 1951 ПВ
    ADD A5                    ; 1953 +А
    ST [editor_limit_setting] ; 1954 ↑Я
    CALL copy_tail_and_restore_offsets ; 1956 ПВ

bias_input_mode:
    ADDK 3                    ; 1958 +К
    ST.L A4                   ; 1959 ↑МА
    ADD.H A3                  ; 195A +СА
    XORI $01                  ; 195B ДС
    BNW1 resume_preserve_input_position ; 195D УП0
    CALL start_next_numbered_line ; 195F ПВ

set_editor_setting:
    ADD A5                    ; 1961 +А
    ST [editor_setting]       ; 1962 ↑Я
    CALL previous_program_byte ; 1964 ПВ
    ADD A5                    ; 1966 +А
    ST [output_limit]         ; 1967 ↑Я
    CALL editor_copy_tail     ; 1969 ПВ
    JMP bias_input_mode       ; 196B БП

set_output_selection:
    ADD A5                    ; 196D +А
    ST [selected_output]      ; 196E ↑Я
    CALL previous_program_byte ; 1970 ПВ
    ADD A5                    ; 1972 +А
    ST [output_setting]       ; 1973 ↑Я
    JMP resume_preserve_input_position ; 1975 БП

sum_df_and_a5:
    ADDI $DF                  ; 1977 +С
    ADD A5                    ; 1979 +А
    BW2 .begin_output         ; 197A УП2
    CALL editor_output_with_bias_fourteen ; 197C ПВ
    ADDI narrow_columns       ; 197E +С
    JMP .st_display_columns   ; 1980 БП

.begin_output:
    CALL begin_output_with_bias_fifteen ; 1982 ПВ
    ADDI wide_columns         ; 1984 +С

.st_display_columns:
    ST [display_columns]      ; 1986 ↑Я
    JMP resume_preserve_input_position ; 1988 БП
    .byte $B5, $25, $41, $09, $14, $B5, $25, $4D ; 198A unclassified
    .byte $2F, $D5, $B5, $25, $42, $2F, $A6, $B5 ; 1992 unclassified
    .byte $25, $5D, $09, $14, $B5, $25, $67, $2F ; 199A unclassified
    .byte $D5, $B5, $25, $5E  ; 19A2 unclassified

repeat_bias_cursor_by_minus_one:
    CALL retreat_program_cursor ; 19A6 ПВ
    JMP resume_preserve_input_position ; 19A8 БП
    .byte $B5, $25, $43, $2F, $A6, $B5, $25, $61 ; 19AA unclassified
    .byte $09, $14, $B5, $25, $83, $18, $0D, $B5 ; 19B2 unclassified
    .byte $25, $62, $2F, $A6  ; 19BA unclassified

; Audit · p7-593
save_statement_default:
    ADD A5                    ; 19BE +А
    ST [statement_default]    ; 19BF ↑Я
    JMP repeat_bias_cursor_by_minus_one ; 19C1 БП


set_media_setting:
    ADD A5                    ; 19C3 +А
    ST [media_setting]        ; 19C4 ↑Я
    CALL previous_program_byte ; 19C6 ПВ
    ADD A5                    ; 19C8 +А
    ST [$69]                  ; 19C9 ↑Я
    JMP resume_preserve_input_position ; 19CB БП
    .byte $B5, $25, $65, $09, $14, $B5, $25, $6A ; 19CD unclassified

resume_preserve_input_position:
    CALL preserve_input_position ; 19D5 ПВ

; observed · Compare the page offsets then save the position
compare_and_save_editor_position:
    CALL require_program      ; 19D7 ПВ
    CALL advance_saved_line   ; 19D9 ПВ
    RET                       ; 19DB ВВ

set_input_selection:
    ADD A5                    ; 19DC +А
    ST [selected_input]       ; 19DD ↑Я
    JMP repeat_bias_cursor_by_minus_one ; 19DF БП

load_a5_into_output_device:
    ADD A5                    ; 19E1 +А
    ST [output_device]        ; 19E2 ↑Я
    CALL previous_program_byte ; 19E4 ПВ
    JMP sum_df_and_a5         ; 19E6 БП

select_io_device_with_a5:
    ADD A5                    ; 19E8 +А
    CALL select_io_device     ; 19E9 ПВ
    ADDK 2                    ; 19EB +К

; observed · Command 2 during key input
keyboard_data:
    IO                        ; 19EC Вызов
    ANDI $02                  ; 19ED ∧
    BW1 .reject_device_failure ; 19EF УП1
    ADD A5                    ; 19F1 +А
    ST A0                     ; 19F2 ↑А
    CALL previous_program_byte ; 19F3 ПВ
    ORI $90                   ; 19F5 ∨
    SUB A5                    ; 19F7 −А
    ST A5                     ; 19F8 ↑А
    ADD A0                    ; 19F9 +А
    ST [A5]                   ; 19FA ↑(А)
    CALL add_three_to_input_mode ; 19FB ПВ

.reject_device_failure:
    CALL report_device_failure ; 19FD ПВ ?
    .byte $00                 ; 19FF unclassified
