// 3.093.356, free-running case. Ideal settled edges.
module timing(input clk, clear, input [3:0] pins,
              output reg q1,q2, output [1:0] phase, period,
              output [15:0] p4_d2, p5_d4);
    always @(posedge clk or posedge clear)
        if (clear) q1 <= 0; else q1 <= ~q1;
    always @(negedge clk or posedge clear)
        if (clear) q2 <= 0; else q2 <= q1;

    wire c2, inhibit;
    nand d22c(c2, ~q1, ~q2);
    and d19c(inhibit, ~q1, ~q2);
    reg [2:0] d7;
    always @(negedge c2 or posedge clear)
        if (clear) d7 <= 0;
        else case (d7)
            0: d7 <= 1;
            1: d7 <= 2;
            2: d7 <= 4;
            4: d7 <= 5;
            5: d7 <= 6;
            6: d7 <= 0;
            default: d7 <= 'x;
        endcase
    assign phase = d7[1:0];

    reg d31,d30;
    wire [1:0] next_period;
    period_step jk(period,pins,next_period);
    assign period = {d30,d31};
    always @(negedge d7[1] or posedge clear)
        if (clear) {d30,d31} <= 0;
        else {d30,d31} <= next_period;
    id3 d2(~inhibit, phase[0],phase[1],d31,d30,p4_d2);
    id3 d4(~inhibit, phase[0],phase[1],d31,d30,p5_d4);
endmodule

// D30 and D31 sample the old state together at falling QC.
module period_step(input [1:0] period,input [3:0] pins,output [1:0] next_period);
    wire d30=period[1],d31=period[0];
    wire a,b,c,d,e;
    not d28c(a, pins[2]);
    nand d23b(b, d31, pins[3], d30);
    nand d24d(c, d30, a);
    nand d24c(d, a, pins[1]);
    nand d24b(e, pins[2], ~d31);
    wire [1:0] j = {d31 & d, pins[0] & c & b};
    wire [1:0] k = {e, b & c};
    assign next_period=(j & ~period) | (~k & period);
endmodule
