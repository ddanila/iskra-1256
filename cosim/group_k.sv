module k_check;
    integer fd, count;
    reg [7:0] op,a,bus,expected;
    reg [1:0] mode;
    reg active,carry,w1,w2,commit;
    wire [79:0] lines;
    control decode(op,4'b1000,lines);
    wire [15:0] q = ~lines[15:0];
    wire [4:0] v1,v2;
    wire kn,neg,sel_n,minus_n,preset;
    wire other,k_minus;
    assign {kn,neg,sel_n,minus_n,preset}=v1;
    p5_group_k reference_gate(q,other,k_minus);
    pins1 first(q[4],q[5],q[6],q[7],q[10],q[11],1'b1,~kn,neg,
                v1[4],v1[3],v1[2],v1[1],v1[0]);
    pins2 second(q[4],q[5],q[6],q[7],q[10],q[11],1'b1,~kn,neg,
                 v2[4],v2[3],v2[2],v2[1],v2[0]);
    wire w0 = mode==1 ? preset : k_minus;
    wire [7:0] m1,m1b,ao,aob;
    mux1 mux_a(op[2:0],8'hff,m1,ao);
    mux2 mux_b(op[2:0],8'hff,m1b,aob);
    wire [7:0] f,acc;
    wire c8,flag1,flag2;
    p3_data alu({4'hf,k_minus,~(~other & k_minus)},2'b0,m1,8'bx,a,w0,,,,f,,c8,);
    p3_write regs(commit,~kn,~kn,1'b0,f,c8,acc,flag1,flag2);
    initial begin
        fd=$fopen("build/group_k.txt","r");
        for(count=0;count<12288;count=count+1) begin
            commit=0;
            if ($fscanf(fd,"%h %h %h %h %h %h %h %h %h\n",
                        op,a,mode,active,bus,carry,expected,w1,w2)!=9) $fatal(1,"vector");
            #1;
            if(m1!==m1b || ao!==aob || ao!=={5'b11110,~op[2:0]}) $fatal(1,"mux %h",op);
            if(v1!==v2 || kn!==~active || sel_n!==kn || other!==kn || k_minus!==neg) $fatal(1,"decode %h",op);
            commit=1; #1;
            if(active && {m1,w0,acc,flag1,flag2}!=={bus,carry,expected,w1,w2})
                $fatal(1,"K %h A %h got %h expected %h",op,a,acc,expected);
        end
        $display("Group K and exclusions: %d vectors",count);
    end
endmodule
