// Free-running projection only. No inference about untraced enables.
// Retain bit 3 on the data bus. Its P6 page input 7 is gated by PV.
module unlisted_path(input clk,clear,net234,input [7:0] op,input [1:0] flags,
                     output [3:0] strobes,output [79:0] dec,
                     output [2:0] pins,output [3:0] timecode,
                     output [15:0] effects,output [8:0] drivers);
    p6_strobes p6(op,strobes);
    control p45(op,strobes,dec);
    wire [15:0] d1,d3,a,b,c,t,u;
    assign {d1,d3,a,b,c}=~dec;
    wire q1,q2;
    wire [1:0] phase,period;
    cycle_pin p4d12(op,dec,pins[0]);
    assign pins[1]=d3[9];
    nand p5d14a(pins[2],d3[6],d3[5]);
    timing p3(clk,clear,{net234,pins},q1,q2,phase,period,t,u);
    assign timecode={period,phase};
    wire f0=q1&q2, fc=clk&q2;
    wire transfer,skip;
    p4_condition d5(d1,flags[0],flags[1],transfer,skip);
    wire pv=~(|op[7:5]), ret=~d3[12], pk=~d3[9], tab=~d1[6];
    wire avdc_n=d1[0]&d1[1]&d1[2];
    wire extra_enable=~(avdc_n & a[4] & a[5] & d1[6] & d1[3] & ~skip);
    wire ap=f0 & ((pk&t[4])|(tab&t[2])|((pv|transfer)&t[4])|((tab|pk|ret)&t[1]));
    wire page=fc & ((pv&t[5])|(ret&t[2]));
    wire select7=pv & u[5];
    direct_commands bus(pk,tab,t,drivers);
    // Specific to the 2A/2B and 30-group probes. Lines include the
    // common AP clock, return, BANK, page, correction and external terms.
    assign effects={t[0]&f0,t[5]&extra_enable,ap,page,select7,select7&op[3],
                    ret&t[2],~d3[10]&t[1]&fc,~d3[4]&t[1]&f0,
                    ~d3[5],~d3[6],pk,transfer,~(a[4]&a[5]),~a[9],~a[8]};
endmodule

module undocumented_check;
    integer fd,i,j,n=0,steps;
    reg clk=0,clear=0;
    reg [7:0] op,peer;
    reg [1:0] flags;
    wire [3:0] st,other_st,tc,other_tc;
    wire [79:0] dec,other_dec;
    wire [2:0] pins,other_pins;
    wire [15:0] eff,other_eff;
    wire [8:0] drivers,other_drivers;
    unlisted_path one(clk,clear,j[2],op,flags,st,dec,pins,tc,eff,drivers);
    unlisted_path two(clk,clear,j[2],peer,flags,other_st,other_dec,other_pins,other_tc,other_eff,other_drivers);
    reg [3:0] want_st;
    reg [79:0] want_dec;
    reg cycle,unused;
    reg [15:0] seen;
    initial begin
        fd=$fopen("build/undocumented/controls.vec","r");
        while($fscanf(fd,"%h %h %h %h %h %h\n",op,peer,want_st,want_dec,cycle,unused)==6) begin
            for(j=0;j<8;j=j+1) begin
                flags=j; clear=1; #2; clk=0; #2; clear=0; #2;
                seen=0; steps=0;
                for(i=1;i<=96;i=i+1) begin
                    clk=~clk; #2;
                    if({st,dec,pins[0]}!=={want_st,want_dec,cycle})
                        $fatal(1,"C/HDL decoder %h",op);
                    if({st,pins,tc,eff,drivers}!=={other_st,other_pins,other_tc,other_eff,other_drivers})
                        $fatal(1,"projection %h/%h edge %d",op,peer,i);
                    if((^eff)===1'bx || (^drivers)===1'bx || (^tc)===1'bx) $fatal(1,"unknown");
                    if(unused && (eff[14:0]!==0 || drivers!==9'h1ff)) $fatal(1,"active %h",op);
                    seen=seen|eff;
                    if(i%12==0 && tc==0) begin steps=i; i=97; end
                end
                if(!seen[15] || (!steps && !(pins[2] && j[2]))) $fatal(1,"no completion %h",op);
                if(j%4==0) $display("P %02h %h %04h %0d",op,pins,seen,steps);
            end
            n=n+1;
        end
        if(n!=12 || $fgetc(fd)!=-1) $fatal(1,"incomplete probes");
    end
endmodule
