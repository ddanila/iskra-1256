// P2 service cycle with a changing source bus after request capture.
module circuit_memory;
    reg clk=0,call=0,wr,wide,hi;
    reg [1:0] field;
    reg [15:0] data,expected;
    wire pending,answered;
    wire [15:0] response;
    p2_fields dut(clk,call,1'b1,11'h47f,wr,wide,hi,data,field,pending,answered,response);
    task tick; begin #1 clk=1; #1 clk=0; end endtask
    task cycle(input w,word_mode,upper,input [1:0] part,input [15:0] value);
        begin
            call=1; wr=w; wide=word_mode; hi=upper; field=part; data=value;
            tick(); field='x; data='x; hi='x; tick();
            if(answered!==1) $fatal(1,"no answer");
            call=0; tick();
        end
    endtask
    integer i,v;
    initial begin
        for(i=0;i<4;i=i+1) for(v=0;v<256;v=v+1) begin
            cycle(1,1,0,0,16'ha536);
            cycle(1,0,i[1],1+i[0],v);
            expected=16'ha536;
            expected[4*i+:4]=v[4*i[0]+:4];
            cycle(0,1,0,0,0);
            if(response!==expected) $fatal(1,"lane %d data %h",i,v);
            cycle(0,0,i[1],0,0);
            if(response[7:0]!==expected[8*i[1]+:8]) $fatal(1,"read");
        end
        $display("PASS 1024 P2 field transfers");
    end
endmodule

module circuit_dispatch;
    reg [7:0] a,b,raw;
    reg load_n=1,sub;
    wire [7:0] f,ap;
    wire [7:0] slot=a+b+1;
    p3_data alu(sub ? 6'h3e : 6'h3d,2'b0,~b,8'bx,~a,1'b1,,,,f,,,);
    p6 counter(1'b1,1'b0,load_n,3'b0,raw,8'bx,8'bx,ap);
    task preset(input [7:0] pins,expected);
        begin raw=pins; #1 load_n=0; #1 load_n=1;
            if(ap!==expected) $fatal(1,"AP %h vs %h",ap,expected);
        end
    endtask
    integer i;
    initial begin
        for(i=0;i<65536;i=i+1) begin
            {a,b}=i; sub=0; #1;
            preset(f,slot); // 30, b is AP at the page operand
            preset(~a,a); preset(~b,b); // 26, index and restore
            sub=1; #1;
            if(~f!==(a-b)) $fatal(1,"subtract");
        end
        $display("PASS 65536 AP slot, table restore and subtract combinations");
    end
endmodule

// Independent transaction model of the boot subset. Replay both firmware
// streams with a wait between request and response. No C status as stimulus.
module circuit_io;
    reg clk=0,ack=0,pending=0,armed=0,irq=0,ready=0,enable=0;
    reg [7:0] op,a,keycode,device=0,outport=0,inport=0,acc,cmd;
    reg answered;
    always @(posedge clk) begin
        if(pending) begin
            if(ack) begin
                pending<=0;
                answered<=device==1 || device==5;
                acc<=device==5 ? 2 : 0;
                if(device==1) case(cmd)
                    0: acc<=irq ? 6 : 2;
                    2: begin enable<=1; acc<=2; end
                    13: begin if(!ready) armed<=1; acc<=1; end
                    4: begin
                        acc<=armed ? 1 : 2;
                        if(ready) begin inport<=keycode; ready<=0; irq<=0; end
                    end
                endcase
            end
        end else case(op)
            0: if(armed) begin keycode<=a; ready<=1; irq<=enable; enable<=0; armed<=0; end
            8'h27: begin outport<=a; acc<=inport; inport<=0; end
            8'h28: begin acc<=0; answered<=1; end
            8'h29: begin cmd<=a; pending<=1; if(!a) device<=outport; end
        endcase
    end
    task tick; begin #1 clk=1; #1 clk=0; end endtask
    integer fd,n=0;
    reg [7:0] y,inp,outp,w1,w2;
    reg [2:0] keys;
    string filename;
    initial begin
        if(!$value$plusargs("file=%s",filename)) $fatal;
        fd=$fopen(filename,"r");
        while($fscanf(fd,"%h %h %h %h %h %h %h %h\n",op,a,y,inp,outp,keys,w1,w2)==8) begin
            tick();
            if(op==8'h29) begin
                a='x; tick();
                if(pending!==1) $fatal(1,"lost request");
                ack=1; tick(); ack=0;
            end
            if({armed,irq,ready}!==keys || (op!=0 && {acc,inport,outport}!=={y,inp,outp}))
                $fatal(1,"I/O %d op %h",n,op);
            if(op==8'h28 || op==8'h29)
                if(w1!==1+answered || w2!==1+(op==8'h28 && irq)) $fatal(1,"flags %d",n);
            n=n+1;
        end
        if(!n || $fgetc(fd)!=-1) $fatal;
        $display("PASS %s %d events",filename,n);
    end
endmodule
