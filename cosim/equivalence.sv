// Inputs are architectural bytes. Keep the two's-complement-independent
// physical inversions at the boundary of the actual П3 and П4 modules.
module equivalence(input [7:0] op,acc,arg, input z,c,cn,clk,
                   output logic_bad, branch_bad, capture_bad, trainer_bad,
                   output literal, branch_op, transfer, skip);
    wire [3:0] strobes;
    wire [79:0] dec;
    p6_strobes p6(op,strobes);
    control p45(op,strobes,dec);
    wire [15:0] d1=dec[79:64], sel=dec[47:32];
    assign literal=|d1[2:0];
    assign branch_op=|d1[15:12];
    wire [7:0] want, f, pin_f;
    wire w1,w2,c4,c8,eq,lo,hi,take;
    reference refop(op,6'd0,8'd0,acc,arg,z,c,cn,,,want,w1,w2,pin_f,lo,hi,take);
    wire [3:0] s;
    wire mode;
    // Literal operand phase u[4] active, M1 selected, correction idle.
    wire [5:0] pins={1'b0,~sel[1],~sel[2],~sel[0],~d1[3],1'b1};
    p3_data data(pins,2'b00,~arg,8'h00,~acc,cn,,s,mode,f,c4,c8,eq);
    wire [3:0] expected_s=op==32 ? 9 : op==33 ? 14 : 11;
    assign logic_bad=!literal || branch_op || !mode || s!=expected_s ||
        {~f,eq,c4,c8}!={pin_f,w1,lo,hi} || ~f!=want;
    p4_condition condition_p4(~d1,z,c,transfer,skip);
    assign branch_bad=!branch_op || literal || transfer!=take || skip==take;

    // One SAT transition is a release of /232. No initial-state constraint.
    wire latched_z,latched_c;
    p3_flags flags(clk,1'b0,literal,eq,c4,c8,2'b11,2'b11,latched_z,latched_c);
    reg expected_z,expected_c,sign;
    always @(posedge clk) begin
        expected_z <= w1;
        expected_c <= w2;
        sign <= acc[7];
    end
    assign capture_bad={latched_z,latched_c}!={expected_z,expected_c};
    wire [3:0] bs;
    wire [79:0] bd;
    wire jump,fall;
    p6_strobes bp6(8'h2e,bs);
    control bp45(8'h2e,bs,bd);
    p4_condition bw2(~bd[79:64],latched_z,latched_c,jump,fall);
    assign trainer_bad=capture_bad || jump!=sign || fall==sign;
endmodule
