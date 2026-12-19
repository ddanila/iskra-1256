// 3.055.150 (1), stable levels only. No propagation delay model.
// The unused down clock is assumed inactive. Carry is active low.
module up193(input up, clear, load_n, input [3:0] d,
             output reg [3:0] q, output carry_n);
    assign carry_n = up | ~(&q);
    // Strobes and data are stable before load is asserted.
    always @(posedge up or posedge clear or negedge load_n)
        if (clear) q <= 0;
        else if (!load_n) q <= d;
        else q <= q + 1'b1;
endmodule

// D1..D8 physical levels before consumer inversion. Net 137 is S0.
// The upper inputs for K, short A and B have no implicit bias.
module p6_mux(input [2:0] sel,input [7:0] m2,stack_n,rom_n,ap,rgm,input usp,
              input [5:0] pin15,input [3:0] pin14,pin13,output [7:0] y);
    wire [7:0] k={pin15,~rgm[1:0]};
    wire [7:0] short_a={pin14,1'b0,~rgm[2:0]};
    wire [7:0] group_b={pin13,~rgm[3:0]};
    wire [7:0] page={2'bxx,~usp,~rgm[4:0]};
    for (genvar i=0;i<8;i++) begin: chip
        wire [7:0] pins={page[i],group_b[i],short_a[i],k[i],~ap[i],rom_n[i],stack_n[i],m2[i]};
        assign y[i]=pins[sel];
    end
endmodule

module p6(input up, clear, load_n, input [2:0] sel,
          input [7:0] m2, stack, rom_n, output [7:0] low);
    wire [7:0] y;
    p6_mux mux(sel,m2,stack,rom_n,low,8'hxx,1'bx,6'hxx,4'hx,4'hx,y);
    p6_counter counter(up,clear,load_n,~y,low);
endmodule

module p6_counter(input up,clear,load_n,input [7:0] preset,output [7:0] low);
    wire carry_n;
    up193 d11(up, clear, load_n, preset[3:0], low[3:0], carry_n);
    up193 d12(carry_n, clear, load_n, preset[7:4], low[7:4], );
endmodule

// D10 complementary outputs and the four active-low П6 decoder enables.
// 'byte_in' is in the ROM reader's logical polarity.
module p6_strobes(input [7:0] byte_in, output [3:0] asserted);
    wire [3:0] reg_n = ~byte_in[7:4]; // 115..118
    wire [3:0] reg_p = ~reg_n;         // 125..128
    wire common, n131, n132, n133, n134;
    nand d26a(n131, reg_n[0], reg_p[1], reg_n[2], reg_n[3]);
    nand d26b(n132, reg_p[0], reg_p[1], reg_n[2], reg_n[3]);
    nand d22d(common, reg_n[0], reg_n[1]);
    nand d27(n133, reg_p[3], common);
    nand d29(n134, common, reg_p[2], reg_n[3]);
    assign asserted = ~{n134,n133,n132,n131};
endmodule

// Net numbers from drawing (1). Express the active-low connector explicitly.
module reader(input [7:0] count, input [5:0] page, input x30_n,
              output [14:0] offset);
    wire [30:13] x;
    assign x[15] = ~count[0];       // 93, via X11:16
    assign x[23:17] = ~count[7:1];  // 94..100
    assign x[29:24] = ~page;        // 71..76
    assign x[30] = x30_n;
    assign offset = ~{x[30:17], x[15]};
endmodule
