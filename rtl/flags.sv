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

module p3_flag_inputs(input qualify,avdc,eq,c4,c8,output d1,d2);
    wire arithmetic,comparison_n,low_n,high_inv;
    not d1c(arithmetic,avdc);
    nand d6(comparison_n,avdc,eq);
    nand d14a(low_n,arithmetic,qualify,c4);
    nand d11a(d1,comparison_n,low_n);
    not d1a(high_inv,c8);
    nand d3c(d2,high_inv,1'b1);
endmodule

module p3_flags(input clock_w,qualify,avdc,eq,c4,c8,
                input [1:0] set_n,clear_n,output w1,w2);
    wire d1,d2;
    p3_flag_inputs inputs(qualify,avdc,eq,c4,c8,d1,d2);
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

// П3 3.093.356 Э3, Сх. коррекции. Inputs are complemented РгСм
// pins and inverted D10 outputs. Expose both rails before the M2 mux.
module p3_correction(input [7:0] cm_n,input w1_n,w2_n,correction_n,
                     output low,high,low_n,high_n);
    wire pair,msb,next_bit,top,pair_high,prop_n,upper_n,lower_n;
    nand d11b(pair,cm_n[1],cm_n[2]);
    not d16e(msb,cm_n[3]);
    not d16c(next_bit,cm_n[4]);
    not d16f(top,cm_n[7]);
    nand d22d(lower_n,pair,msb);
    nand d21a(prop_n,pair,msb,next_bit);
    nand d21b(pair_high,prop_n,cm_n[5],cm_n[6]);
    nand d24a(upper_n,pair_high,top);
    nand d21c(low,w1_n,lower_n,correction_n);
    nand d25c(high,w2_n,upper_n,correction_n);
    not d23a(low_n,low);
    not d23b(high_n,high);
endmodule

// One digit at a time under the §1.10 transaction hypothesis.
// Subtraction uses the binary borrow. Its IV.t2 routing is still open.
module corrected_digit(input [3:0] a,b,input sub,incoming,
                       output [3:0] digit,output outgoing);
    wire [7:0] f;
    wire c4,adjust;
    p3_data binary_slice(sub ? 6'h3e : 6'h3d,2'b00,{4'hf,~b},8'bx,{4'hf,~a},
                         sub ^ incoming,,,,f,c4,,);
    p3_correction network(f,~c4,1'b1,1'b1,adjust,,,);
    assign outgoing=sub ? ~c4 : adjust;
    wire [3:0] addend=outgoing ? (sub ? 4'ha : 4'h6) : 0;
    wire [3:0] adjusted_n;
    ip3 correction_slice(f[3:0],~addend,4'h9,1'b0,1'b0,adjusted_n,);
    assign digit=~adjusted_n;
endmodule
