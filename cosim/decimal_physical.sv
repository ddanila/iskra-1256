// Both drawings of П4 3.093.357. D3 and D2 inputs here are active low.
// Test the actual 109 rail separately from the assumed correction-time
// selection of M2. A forced rail during II.t2 need not reach IV.t2.
module decimal_physical(input [7:0] a,b,input sub,cin,group16,ii2,alias_op,
                        output [7:0] local_result,byte_result,
                        output w1,w2,n109,rail_l,rail_h);
    wire [3:0] fn=sub ? 4'h6 : 4'h9;
    wire [7:0] raw_n;
    wire c4,c8;
    p3_alu binary_pair(~a,~b,fn,1'b0,sub^cin,raw_n,c4,c8);
    wire [79:0] decode;
    control p4({4'h3,alias_op,1'b1,sub,~sub},4'b0010,decode);
    wire d3_5=~decode[48+5],d2_6=~ii2;
    wire d7_12,d1_12;
    not d7f(d7_12,d3_5);
    not d1f(d1_12,d2_6);
    nand d32d(n109,d1_12,d7_12);
    p3_correction live(raw_n,~c4,~c8,n109,rail_l,rail_h,,);

    // Falsifiable alternative: subtract both asserted sixes immediately.
    wire [7:0] forced_n;
    wire [7:0] live_k={1'b0,rail_h,rail_h,2'b0,rail_l,rail_l,1'b0};
    p3_data immediate(6'h3e,2'b01,8'hff,~live_k,raw_n,1'b1,,,,forced_n,,,);

    // Trial strobe after 109 is released. The D10 sampling order and
    // whether the low adjustment crosses bit four are not established.
    wire adjust_l,adjust_h;
    p3_correction low_path(raw_n,~c4,~c8,1'b1,adjust_l,,,);
    wire low=sub ? ~c4 : adjust_l;
    wire [3:0] upper_n;
    wire upper_carry;
    ip3 high_pass(~a[7:4],~b[7:4],fn,1'b0,sub^low,upper_n,upper_carry);
    p3_correction high_path({upper_n,4'hf},1'b1,~upper_carry,1'b1,,adjust_h,,);
    wire high=sub ? ~upper_carry : adjust_h;
    assign w1=sub^low;
    assign w2=sub && group16 ? w1 : sub^high;

    wire [7:0] k={1'b0,high,high,2'b0,low,low,1'b0};
    wire [7:0] joined_n,separate_n;
    // Feed the correction through D12→D13, or reset the carry between
    // slices after re-presenting the already propagated upper operand.
    p3_data joined(sub ? 6'h3e : 6'h3d,2'b01,8'hff,~k,raw_n,sub,,,,joined_n,,,);
    ip3 lower(raw_n[3:0],~k[3:0],fn,1'b0,sub,separate_n[3:0],);
    ip3 upper(upper_n,~k[7:4],fn,1'b0,sub,separate_n[7:4],);
    assign local_result=~separate_n;
    assign byte_result=~joined_n;
endmodule

module physical_sat(input [7:0] a,b,input sub,cin,group16,ii2,alias_op,output bad,distinguish);
    wire [7:0] x,y;
    wire w1,w2,n109,l,h;
    decimal_physical circuit(a,b,sub,cin,group16,ii2,alias_op,x,y,w1,w2,n109,l,h);
    wire [3:0] lo,hi;
    wire c,d;
    corrected_digit u(a[3:0],b[3:0],sub,cin,lo,c);
    corrected_digit v(a[7:4],b[7:4],sub,c,hi,d);
    wire valid=a[3:0]<10 && a[7:4]<10 && b[3:0]<10 && b[7:4]<10;
    wire [7:0] delta=b+cin+(c ? 8'h06 : 0)+(d ? 8'h60 : 0);
    assign distinguish=x!=y;
    assign bad=x!={hi,lo} || y!=(sub ? a-delta : a+delta) ||
        (valid && x!=y) || w1!=(sub^c) || w2!=(sub^(sub && group16 ? c : d)) ||
        n109!=(~(sub && ii2)) || (!n109 && !(l && h));
endmodule

`ifndef YOSYS
module physical_wave;
    reg [7:0] a,b;
    reg sub,cin,group16,ii2,alias_op=0;
    reg clock_w=0;
    wire raw_w1,raw_w2,gated_l,gated_h;
    wire [7:0] x,y;
    wire w1,w2,n109,l,h;
    decimal_physical dut(a,b,sub,cin,group16,ii2,alias_op,x,y,w1,w2,n109,l,h);
    // A proposed /232 release. These are sampled binary flags, distinct
    // from the post-adjustment W flags of the transaction hypothesis.
    p3_flags flags(clock_w,1'b1,1'b0,1'b0,dut.c4,dut.c8,2'b11,2'b11,raw_w1,raw_w2);
    p3_correction sampled(dut.raw_n,~raw_w1,~raw_w2,n109,gated_l,gated_h,,);
    task sample(input [7:0] left,right,input minus,incoming,bank);
        begin
            a=left; b=right; sub=minus; cin=incoming; group16=bank;
            ii2=0; #2; clock_w=1; #2; clock_w=0; #1;
            if({raw_w1,raw_w2}!=={dut.c4,dut.c8}) $fatal(1,"D10");
            ii2=1; #5;
            if({l,h}!=={gated_l,gated_h} || n109!==!sub || (sub && {l,h}!==3)) $fatal(1,"forced correction");
            if(sub && !cin && a==0 && b==0 && (~dut.forced_n!==8'h9a || x!==0 || y!==0))
                $fatal(1,"immediate-feedback discriminator");
            ii2=0; #5;
            if({l,h}!=={gated_l,gated_h} || n109!==1 || (^({x,y,w1,w2})===1'bx)) $fatal(1,"release");
        end
    endtask
    initial begin
        $dumpfile("build/decimal-invalid/correction.vcd");
        $dumpvars(1,dut,clock_w,raw_w1,raw_w2,gated_l,gated_h);
        sample('h00,'h00,1,0,0);
        sample('h20,'h0c,1,0,0);
        if(x!==8'h1e || y!==8'h0e) $fatal(1,"invalid subtraction");
        sample('h10,'h01,1,0,1);
        if(w1!==0 || w2!==0) $fatal(1,"group copy");
        alias_op=1;
        sample('h99,'h01,0,0,0);
        sample('h0f,'h0f,0,1,0);
        if(x===y) $fatal(1,"double carry");
    end
endmodule
`endif
