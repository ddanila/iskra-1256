module flags_check;
    reg [7:0] a,b;
    reg sub,cin,clk=0,qualify=1,avdc=0;
    reg [1:0] set_n=3,clear_n=3;
    wire c4,c8,eq,w1,w2;
    wire [7:0] f;
    p3_data slice(sub ? 6'h3e : 6'h3d,2'b0,~b,8'bx,~a,cin,,,,f,c4,c8,eq);
    p3_flags flags(clk,qualify,avdc,eq,c4,c8,set_n,clear_n,w1,w2);
    integer i;
    reg [8:0] sum;
    reg [4:0] lo;
    reg [3:0] branch;
    wire take;
    p4_condition condition(~(16'h1<<branch),w1,w2,take,);
    task pulse; begin #1; clk=1; #1; clk=0; end endtask
    initial begin
        for(i=0;i<262144;i=i+1) begin
            {sub,cin,a,b}=i[17:0];
            sum={1'b0,a}+{1'b0,(b^{8{sub}})}+cin;
            lo={1'b0,a[3:0]}+{1'b0,(b[3:0]^{4{sub}})}+cin;
            pulse();
            if ({w2,w1,~f}!=={sum[8],lo[4],sum[7:0]}) $fatal(1,"binary %h",i);
        end
        for(i=0;i<16;i=i+1) begin
            branch=12+i[3:2];
            set_n=~i[1:0]; clear_n=i[1:0]; #1;
            set_n=3; clear_n=3; #1;
            if(take!==(branch==12 ? ~i[0] : branch==13 ? i[0] : branch==14 ? i[1] : 1'b1))
                $fatal(1,"branch %d",i);
        end
        // 1803 SUBK 1 uses the one's complement of K-1 and cin=0.
        // 1804 ADD [66] sees FF + FF for the fixed FF reset seed.
        sub=1; a=0; b=0; cin=0; branch=14; pulse();
        if(~f!==8'hff || w2!==0) $fatal(1,"1803");
        sub=0; a=255; b=255; #1;
        if(c8!==1 || take!==0) $fatal(1,"1804 no W pulse");
        pulse();
        if(take!==1 || ~f!==8'hfe) $fatal(1,"1806 W pulse");
        sub=0; a=255; b=1; cin=0; qualify=0; pulse();
        if({w1,w2}!==2'b01) $fatal(1,"unqualified carry");
        avdc=1; pulse(); if(w1!==1) $fatal(1,"zero");
        a=0; pulse(); if(w1!==0) $fatal(1,"nonzero");
        avdc=0; qualify=1; a=8'hxx; pulse();
        if({w1,w2}!==2'bxx) $fatal(1,"lost X");
        set_n=0; clear_n=0; #1;
        if({w1,w2}!==2'bxx) $fatal(1,"conflicting overrides");
        $display("PASS P3 latch trials 262144 arithmetic inputs and P4 branches");
    end
endmodule

module decimal_check;
    reg [3:0] a,b,expected;
    reg sub,incoming,expected_out;
    wire [3:0] digit;
    wire outgoing;
    decimal_digit dut(a,b,sub,incoming,digit,outgoing);
    integer fd,n=0;
    initial begin
        fd=$fopen("build/accuracy/decimal.vec","r");
        if(!fd) $fatal(1,"missing vectors");
        while ($fscanf(fd,"%h %h %h %h %h %h\n",a,b,sub,incoming,expected,expected_out)==6) begin
            #1;
            if({outgoing,digit}!=={expected_out,expected}) $fatal(1,"decimal %d",n);
            n=n+1;
        end
        if(n<400 || $fgetc(fd)!=-1) $fatal(1,"invalid stream");
        $display("PASS decimal digit slice %d checks",n);
    end
endmodule
