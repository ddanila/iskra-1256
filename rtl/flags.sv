// Settled П3 candidate outside IV.t2. D10 clocks on release of /232.
// 'qualify' keeps the disputed D14.1 term separate from the clock.
// A simultaneous active preset and clear leaves the stored bit unknown.
module w_cell(input clk,set_n,clear_n,d,output reg q);
    always @(posedge clk or negedge set_n or negedge clear_n)
        if (!set_n && !clear_n) q <= 1'bx;
        else if (!set_n) q <= 1;
        else if (!clear_n) q <= 0;
        else q <= d;
endmodule

module p3_flags(input clock_w,qualify,avdc,eq,c4,c8,
                input [1:0] set_n,clear_n,output w1,w2);
    wire arithmetic,comparison_n,low_n,d1,high_inv,d2;
    not d1c(arithmetic,avdc);
    nand d6(comparison_n,avdc,eq);
    nand d14a(low_n,arithmetic,qualify,c4);
    nand d11a(d1,comparison_n,low_n);
    not d1a(high_inv,c8);
    nand d3c(d2,high_inv,1'b1);
    w_cell d10b(clock_w,set_n[0],clear_n[0],d1,w1);
    w_cell d10a(clock_w,set_n[1],clear_n[1],d2,w2);
endmodule

// Architectural BCD correction around the real low binary slice.
// Valid decimal digits only. 'incoming' is carry for + and borrow for -.
module decimal_digit(input [3:0] a,b,input sub,incoming,
                     output [3:0] digit,output outgoing);
    wire [7:0] f;
    wire c4;
    p3_data slice(sub ? 6'h3e : 6'h3d,2'b0,{4'hf,~b},8'bx,{4'hf,~a},
                  sub ^ incoming,,,,f,c4,,);
    wire [3:0] raw_result=~f[3:0];
    assign outgoing=sub ? ~c4 : c4 | (raw_result>9);
    assign digit=raw_result+(outgoing ? (sub ? 4'ha : 4'h6) : 0);
endmodule
