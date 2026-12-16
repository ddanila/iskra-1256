module fetch_check;
    reg [7:0] rom[0:32767];
    reg clear=0,clk=0;
    reg reset_key,x30;
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire request;
    wire [15:0] mask;
    wire [3:0] strobe;
    wire [79:0] lines;
    assign #1 data = rom[address];
    fetch dut(clk,clear,reset_key,~x30,data,address,rgm,request,mask,strobe,lines);

    integer f,r,idx,total=0;
    reg next_clk,q1,q2,req,valid;
    reg [1:0] phase,period;
    reg [15:0] expected;
    reg [14:0] addr;
    reg [7:0] byte_on_bus,latched;
    reg [3:0] s;
    reg [79:0] d;
    reg [8*256-1:0] name;
    initial begin
        f=$fopen("build/candidate/rom.bin","rb");
        if (!f || $fread(rom,f)!=32768) $fatal(1,"missing ROM");
        $fclose(f);
        f=$fopen("build/candidate/fetch.csv","r");
        if (!f || !$fgets(name,f)) $fatal(1,"missing trace");
        while (!$feof(f)) begin
            r=$fscanf(f,"%d,%d,%d,%d,%d,%d,%d,%d,%h,%d,%h,%h,%d,%h,%h,%h,%h,%h,%h,%h,%s\n",
                      reset_key,x30,idx,next_clk,q1,q2,phase,period,expected,req,addr,
                      byte_on_bus,valid,latched,s,d[79:64],d[63:48],d[47:32],d[31:16],d[15:0],name);
            if (r!=21 || idx!=total%13 || {~x30,reset_key}!=total/13) $fatal(1,"malformed row %0d",total);
            if (idx==0) begin
                clear=1; #2; clk=0; #2; clear=0;
            end else clk=~clk;
            #4;
            if ({clk,dut.q1,dut.q2,dut.phase,dut.period,address,data,request,mask} !==
                {next_clk,q1,q2,phase,period,addr,byte_on_bus,req,expected} ||
                valid!=(idx>0) || (valid && {rgm,strobe,lines} !== {latched,s,d}))
                $fatal(1,"row %d %0s addr %h data %h rgm %h req %b timing %h",
                       total,name,address,data,rgm,request,mask);
            if (idx==12)
                $display("Reset=%b X1:30=%b latched=%h bus[%h]=%h next period=%0d",
                         reset_key,x30,rgm,address,data,period+1);
            total=total+1;
        end
        if (total!=52) $fatal(1,"missing entry experiment");
        $fclose(f);
    end
endmodule
