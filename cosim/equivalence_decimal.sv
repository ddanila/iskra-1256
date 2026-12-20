// Combinational П3 projection and actual П6/П4 decode for all four bytes.
module decimal_pair(input [7:0] a,b, input sub,alias_op,cin,group16,ii2,output bad);
    `include "decimal_ref.svh"
    wire [7:0] op={4'h3,alias_op,1'b1,sub,~sub};
    wire [3:0] strobe;
    wire [79:0] lines;
    p6_strobes p6(op,strobe);
    control p4(op,strobe,lines);
    wire [7:0] x,y;
    wire w1,w2,n109;
    decimal_physical gates(a,b,sub,cin,group16,ii2,alias_op,x,y,w1,w2,n109,,);
    wire [3:0] lo,hi;
    wire mid,last;
    corrected_digit u(a[3:0],b[3:0],sub,cin,lo,mid);
    corrected_digit v(a[7:4],b[7:4],sub,mid,hi,last);
    wire l=ref_dc(a[3:0],b[3:0],cin,sub);
    wire h=ref_dc(a[7:4],b[7:4],l,sub);
    wire [3:0] units=ref_dd(a[3:0],b[3:0],cin,sub);
    wire [3:0] tens=ref_dd(a[7:4],b[7:4],l,sub);
    wire valid=a[3:0]<10 && a[7:4]<10 && b[3:0]<10 && b[7:4]<10;
    assign bad = lines[54:53]!={~sub,sub} || n109!=(~(sub && ii2)) ||
        valid!=(ref_valid(a) && ref_valid(b)) ||
        (valid && ({hi,lo,mid,last}!={tens,units,l,h} || x!={tens,units} || y!=x ||
                   w1!=(sub^l) || w2!=ref_dw(group16 ? 0 : 8,l,h,sub)));
endmodule

// TIMED=1, strict packed digits. Each transaction has an arbitrary wait
// before the answer. Values are sampled only on acknowledged reads.
module decimal_sequence(input clk,clear,start,ready,sub,input [7:0] control,data,
                        input [15:0] strobes,input scheduled,
                        output bad,one,eight);
    `include "decimal_ref.svh"
    wire busy,call,write,low,high,flag,finish,invalid,service,carry225;
    wire [4:0] address;
    wire [7:0] result;
    reg pending=0;
    wire answered=pending && ready;
    reg [2:0] phase;
    reg [3:0] count,index;
    reg [4:0] src;
    reg [7:0] ctrl,a,b;
    reg minus,incoming,waited;
    wire [15:0] automatic_phase=phase==1 ? 16'h10 : phase==2 ? 16'h100 :
                               phase==3 ? 16'h400 : phase==4 ? 16'h1000 : 16'h2000;
    wire [15:0] t=scheduled ? automatic_phase : strobes;
    wire [7:0] response=ref_valid(data) ? data : 8'h00;
    decimal_transfer #(.TIMED(1)) transfer(clk,clear,start && !busy,sub,control,
        pending,answered,response,busy,call,write,low,high,flag,finish,invalid,address,result,
        t,service,carry225,2'b00);
    wire l=ref_dc(a[3:0],b[3:0],incoming,minus);
    wire h=ref_dc(a[7:4],b[7:4],l,minus);
    wire [3:0] units=ref_dd(a[3:0],b[3:0],incoming,minus);
    wire [3:0] tens=ref_dd(a[7:4],b[7:4],l,minus);
    wire last=index+1==count;
    always @(posedge clk) begin
        if(clear) begin phase<=0; pending<=0; waited<=0; end
        else begin
            if(answered) pending<=0;
            else if(call) pending<=1;
            if(pending && !ready) waited<=1;
            if(start && !busy) begin
                ctrl<=control; src<=ref_source(control); count<=ref_length(control);
                index<=0; minus<=sub; incoming<=control[7]; phase<=1; waited<=0;
            end else case(phase)
                1: if(answered) begin b<=response; phase<=2; end
                2: if(answered) begin a<=response; phase<=3; end
                3: if(t[10]) phase<=4;
                4: if(t[12]) phase<=5;
                5: if(answered) begin
                    phase<=last ? 0 : 1;
                    incoming<=h; index<=index+1;
                end
            endcase
        end
    end
    assign bad=!clear && (invalid || busy!=(phase!=0) || write!=(phase==5) ||
        low!=(phase==3 && t[10]) || high!=(phase==4 && t[12]) ||
        (busy && address!=(phase==1 ? src+index : index)) ||
        (call && (answered || !service || !(phase==1 || phase==2 || phase==5))) ||
        (pending && !answered && !call) || (pending && !service) ||
        (low && flag!=(minus^l)) || (high && flag!=ref_dw(ctrl,l,h,minus)) ||
        (write && (result!={tens,units} || carry225!=last)) ||
        finish!=(phase==5 && answered && last));
    assign one=finish && waited && count==1;
    assign eight=finish && waited && count==8;
endmodule

`ifndef YOSYS
// Exercise full transfers against the same scoreboard on the original
// four-state controller. Stall every read and write for at least one tick.
module decimal_walk;
    reg clk=0,clear,start,sub,ready,waited_one;
    reg [7:0] control,data;
    wire bad,one,eight;
    decimal_sequence dut(clk,clear,start,ready,sub,control,data,16'b0,1'b1,bad,one,eight);
    task tick;
        begin
            #1;
            if(bad!==0) $fatal(1,"transaction sub=%h ctrl=%h phase=%h",sub,control,dut.phase);
            clk=1; #1; clk=0;
        end
    endtask
    integer cycles,stores;
    initial begin
        for(integer i=0;i<512;i=i+1) begin
            {sub,control}=i[8:0];
            clear=1; start=0; ready=0; data=0; tick();
            clear=0; start=1; tick(); start=0;
            cycles=0; stores=0; waited_one=0;
            while(dut.busy===1 && cycles<160) begin
                data=dut.phase==1 ? (control[4] ? 8'h01 : 0) : (sub ? 0 : 8'h99);
                ready=dut.pending && waited_one;
                waited_one=dut.pending && !ready;
                if(dut.pending && ready && dut.write) stores=stores+1;
                tick();
                cycles=cycles+1;
            end
            if(dut.busy!==0 || stores!=8-control[2:0]) $fatal(1,"incomplete transfer");
        end
        $display("PASS decimal controls and stalled stores");
        $finish;
    end
endmodule
`endif
