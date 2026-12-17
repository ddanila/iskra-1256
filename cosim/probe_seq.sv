// Continuous free-running P3 periods. Change instruction only at I.t1.
module probe_seq;
    reg clk=0,clear=0,hold,carry;
    reg [7:0] op,peer;
    reg [1:0] flags;
    wire [3:0] a,b,tc,tc2;
    wire [79:0] x,y;
    wire [2:0] p,q;
    wire [15:0] e,f;
    wire [8:0] d,g;
    unlisted_path one(clk,clear,hold,op,flags,a,x,p,tc,e,d);
    unlisted_path two(clk,clear,hold,peer,flags,b,y,q,tc2,f,g);
    wire next_hold;
    cycle_latch latch(hold,p[2],tc==0,tc==10,tc==13,carry,next_hold);
    reg [4:0] v;
    wire out;
    cycle_latch check_latch(v[4],1'b1,v[3],v[2],v[1],v[0],out);
    integer fd,i,j,offset,passes,count=0;
    reg [7:0] probe,mate,other;
    reg [1023:0] phases;
    integer length;
    reg compare;
    task automatic run(input [7:0] code,control,input integer start);
        begin
            op=code; peer=control; carry=0; passes=start;
            #1;
            for(i=1;i<=300;i=i+1) begin
                if(i%4==3) begin
                    carry=passes==7; #1;
                    hold=next_hold;
                    if(tc==13) passes=passes+1;
                end
                clk=~clk; #1;
                if({a,p,tc,e,d}!=={b,q,tc2,f,g} || ^{a,p,tc,e,d}===1'bx)
                    $fatal(1,"transition %h/%h at %d",code,control,i);
                // Decimal service edges replace periods in the C engine.
                if(compare && !p[2] && (i>length || tc!==phases[(length-i)*4+:4]))
                    $fatal(1,"C/HDL phase %h edge %d",code,i);
                if(i%12==0 && tc==0) begin
                    if(compare && !p[2] && length!=i) $fatal(1,"C length");
                    if(p[2] && (i!=12*(1+3*(8-start)) || hold!==0))
                        $fatal(1,"feedback %h %d %d",code,start,i);
                    if(code!=control && p[2]) $display("L %d %d",start,i);
                    i=301;
                end
            end
            if(i!=302) $fatal(1,"unbounded %h",code);
        end
    endtask
    initial begin
        for(j=0;j<32;j=j+1) begin
            v=j; #1;
            if(out!==((v[3] || &v[1:0]) ? (v[2] ? 1'bx : 1'b0) : (v[2]|v[4])))
                $fatal(1,"SR %b",v);
        end
        v=5'b1001x; #1; if(out!==1'bx) $fatal(1,"unknown carry");
        v=5'bx1000; #1; if(out!==0) $fatal(1,"reset");
        // In the 3x group a floating or unknown fourth bit may not
        // change projected controls. The data bus remains unconstrained.
        flags=0; carry=0; clear=1; #1; clear=0;
        for(j=0;j<16;j=j+1) begin
            op=8'h30 | (j&7); peer=op;
            op[3]=j[3] ? 1'bz : 1'bx; #1;
            if(^{a,x,p,e,d}===1'bx || {a,x,p,e,d}!=={b,y,q,f,g})
                $fatal(1,"bit 3 leaked %b",op);
        end
        op=8'b0010101x; #1;
        if(^x!==1'bx) $fatal(1,"2A/2B decoder ambiguity lost");
        fd=$fopen("build/undocumented/sequence.vec","r");
        while($fscanf(fd,"%h %h %h %d %d %d %h\n",probe,mate,other,j,offset,length,phases)==7) begin
            clear=1; #1; clear=0; hold=1'bx; flags=other[1:0];
            compare=0;
            if(j==0) run(other,other,offset);
            compare=1; run(probe,mate,offset); compare=0;
            if(j==1) run(other,other,offset);
            if(j==2) run(probe,mate,offset);
            run(8'h20,8'h20,0);
            count=count+1;
        end
        if(!count || $fgetc(fd)!=-1) $fatal(1,"vector input");
        $display("sequences %0d",count);
    end
endmodule
