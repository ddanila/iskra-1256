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
