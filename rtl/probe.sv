// Free-running projection only. No inference about untraced enables.
// Retain bit 3 on the data bus. Its P6 page input 7 is gated by PV.
module unlisted_path(input clk,clear,net234,input [7:0] op,input [1:0] flags,
                     output [3:0] strobes,output [79:0] dec,
                     output [2:0] pins,output [3:0] timecode,
                     output [15:0] effects,output [8:0] drivers);
    wire [15:0] t,u;
    wire q1,q2;
    wire [1:0] phase,period;
    timing p3(clk,clear,{net234,pins},q1,q2,phase,period,t,u);
    assign timecode={period,phase};
    wire f0=q1&q2, fc=clk&q2;
    projection probe(op,flags,t,u,f0,fc,strobes,dec,pins,effects,drivers);
endmodule

module projection(input [7:0] op,input [1:0] flags,input [15:0] t,u,input f0,fc,
                  output [3:0] strobes,output [79:0] dec,output [2:0] pins,
                  output [15:0] effects,output [8:0] drivers);
    p6_strobes p6(op,strobes);
    control p45(op,strobes,dec);
    wire [15:0] d1,d3,a,b,c;
    assign {d1,d3,a,b,c}=~dec;
    cycle_pin p4d12(op,dec,pins[0]);
    assign pins[1]=d3[9];
    nand p5d14a(pins[2],d3[6],d3[5]);
    wire transfer,skip;
    p4_condition d5(d1,flags[0],flags[1],transfer,skip);
    wire pv=~(|op[7:5]), ret=~d3[12], pk=~d3[9], tab=~d1[6];
    wire avdc_n=d1[0]&d1[1]&d1[2];
    wire extra_enable=~(avdc_n & a[4] & a[5] & d1[6] & d1[3] & ~skip);
    wire ap=f0 & ((pk&t[4])|(tab&t[2])|((pv|transfer)&t[4])|((tab|pk|ret)&t[1]));
    wire page=fc & ((pv&t[5])|(ret&t[2]));
    wire select7=pv & u[5];
    direct_commands bus(pk,tab,t,drivers);
    // Specific to the 2A/2B and 30-group probes. Lines include the
    // common AP clock, return, BANK, page, correction and external terms.
    assign effects={t[0]&f0,t[5]&extra_enable,ap,page,select7,select7&op[3],
                    ret&t[2],~d3[10]&t[1]&fc,~d3[4]&t[1]&f0,
                    ~d3[5],~d3[6],pk,transfer,~(a[4]&a[5]),~a[9],~a[8]};
endmodule

// Settled trial for P5 D23.3/D26.2. Conflicting assertions have no
// defined release order. Preserve uncertainty until an explicit set/reset.
module cycle_latch(input prev, arithmetic, i1, iii3, iv2, carry, output next);
    wire set_n, reset_n;
    nand d14d(set_n, arithmetic, iii3);
    nand d26a(reset_n, iv2, carry);
    wire clear = i1 | ~reset_n;
    assign next = clear ? (set_n ? 1'b0 : 1'bx) : (~set_n | prev);
endmodule
