// Initial release experiment. The preset and external clear inputs
// are inactive. Delay the ROM data change past closure of the latch.
module fetch(input clk,clear,reset_key,x30_low,input [7:0] data,
             output [14:0] address, output reg [7:0] rgm, output reg request,
             output [15:0] timing_mask, output [3:0] strobe, output [79:0] lines);
    wire q1,q2,f0,n106,up,gate,clear_n;
    wire [1:0] phase,period;
    wire [15:0] d4;
    wire [7:0] ap;
    wire cycle_n;
    cycle_pin cycle(rgm,lines,cycle_n);
    timing p3(clk,clear,{3'bxxx,cycle_n},q1,q2,phase,period,timing_mask,d4);
    and d17d(f0,q1,q2);
    nand d25c(n106,timing_mask[0],f0);
    nand d23b(up,n106,1'b1,1'b1,1'b1);
    wire n130 = ~(phase == 2 && (q1 || q2));
    wire n36 = 1'b1;
    wire n39 = ~clear;
    wire n29;
    nand d29b(n29,n39,n36,n130);
    wire c = ~n29;
    and d28c(clear_n,n106,1'b1);
    always @(posedge c or negedge clear_n)
        if (!clear_n) request <= 0; else request <= 1;
    and d28a(gate,d4[0],request);
    always @* if (gate) rgm <= data;
    p6 counter(up,clear,1'b1,3'bxxx,8'hxx,8'hxx,8'hxx,ap);
    reader connector(ap,{5'b0,reset_key},~x30_low,address);
    p6_strobes strobes(rgm,strobe);
    control dec(rgm,strobe,lines);
endmodule
