// Candidate settled paths, not a board design. Hysteresis inputs are the
// thresholded levels at the capacitor nodes, independent of the gate delays.
module p7_return(input call_n, bank_match, bcs, c38, c39, c40,
                 input [7:0] held_n, output cs0_n, cs1_n, md,
                 output wire reply_n, output wire [7:0] data_n);
    wire d12_4, d13_8, select_bus, d14_10;
    not  (d12_4,call_n);
    nand (d13_8,bank_match,d12_4,d12_4,c38);
    not  (select_bus,d13_8);
    nand (cs0_n,bcs,select_bus);
    nand (cs1_n,~bcs,select_bus);
    nand (d14_10,select_bus,c39); // R7 pull-up
    nand (md,d14_10,d14_10,d14_10,c40);
    // D14:13 open collector. D27:1 and :13 grounded, so /DS1 & DS2
    // is false. Use the 8212 mode equation for the K589IR12.
    assign reply_n = md ? 1'b0 : 1'bz;
    assign data_n = md ? held_n : 8'bz;
endmodule

// Album 932 scan 7. Only the call-dependent term of the start circuit.
// Keep refresh and feedback inputs external, not derived from address.
module p2_003_start(input n228, refresh_gate, feedback, output d4_8);
    wire d1_6;
    not (d1_6,n228);
    nand (d4_8,d1_6,refresh_gate,feedback);
endmodule

// 3.055.147 rev 1. Input names denote physical levels, not decoded
// commands. Keep the 3.055.003 AC2 connection as a separate hypothesis.
module rio_visibility(input n04, n137, n228, n239, n229, ac2_003,
                      input [7:0] rio_n,
                      output local_call_n, ac2_147,
                      output wire [7:0] imp147_n, imp003_n);
    wire n06, d27_6, d29_6;
    nand (n06,n04,n137);
    nand (local_call_n,n228,~n06);
    nand (d27_6,n06,n228,n239);
    nand (d29_6,~n239,~n229);
    and  (ac2_147,d27_6,d29_6);
    assign imp147_n = ac2_147 ? rio_n : 8'bz;
    assign imp003_n = ac2_003 ? rio_n : 8'bz;
endmodule

// 3.093.356, album 932 scan 21. Normal D15 B4..B7 selection.
// n238 is also D16:13. For B6 use the manual p.8 ROM-only rule,
// with DMA and I/O holds inactive. No guess about D29 polarity.
module p3_rom_block(input q1,q2, input [1:0] phase,
                    input rom_reply_n, d33_10, n238, output run_nclear);
    wire c2, d33_8, d34_11;
    nand (c2,~q1,~q2);
    nand (d33_8,d33_10,n238);
    nand (d34_11,~rom_reply_n,d33_8);
    wire [3:0] b = {1'b0,~rom_reply_n,~n238,d34_11};
    // Inverted output on pin 6. D9:13 (initial setup) high.
    assign run_nclear = c2 | ~b[phase];
endmodule
