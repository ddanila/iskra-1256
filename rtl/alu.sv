// 74181 slice, physical input and output levels. Carry continues through
// the generate/propagate network when M disconnects it from the F outputs.
module ip3(input [3:0] a,b,s, input m,cn, output [3:0] f, output cout_n);
    wire [4:0] c;
    assign c[0] = ~cn;
    for (genvar i=0; i<4; i=i+1) begin : bit_cell
        wire p = (s[0] & s[1]) | a[i] | (s[0] & b[i]) | (s[1] & ~b[i]);
        wire g = a[i] & ((s[2] & s[3]) | (s[2] & ~b[i]) | (s[3] & b[i]));
        assign c[i+1] = g | (p & c[i]);
        // Preserve controlling values when X fans out to both p and g.
        assign f[i] = (m && s==12) ? 1'b1 :
                      (m && s==14) ? a[i] | b[i] :
                      (m && s==11) ? a[i] & b[i] : p ^ g ^ (m | c[i]);
    end
    assign cout_n = ~c[4];
endmodule

module p3_alu(input [7:0] a,b, input [3:0] s, input m,cn,
              output [7:0] f, output c4_n,c8_n);
    ip3 d12(a[3:0], b[3:0], s,m,cn, f[3:0], c4_n);
    ip3 d13(a[7:4], b[7:4], s,m,c4_n, f[7:4], c8_n);
endmodule
