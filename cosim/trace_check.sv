module trace_check;
    reg clk=0,clear=0,commit=0,key,x30;
    reg [7:0] rom[0:32767];
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire [3:0] sp;
    wire usp,req;
    wire [8:0] events;
    assign #1 data = rom[address];
    machine dut(clk,clear,commit,key,~x30,data,address,rgm,sp,usp,req,events);
    integer f,count=0,idx,next_idx=0,profiles=0,r;
    reg c,a,b,request,valid,high;
    reg [1:0] phase,period;
    reg [14:0] addr;
    reg [7:0] bus,latch;
    reg [8:0] actions;
    reg [3:0] slot;
    reg [15:0] written;
    reg [13:0] top;
    reg sample;
    reg [7:0] m2,mode,result,known;
    reg [2047:0] status;
    string prefix,tracefile;
    initial begin
        if (!$value$plusargs("prefix=%s",prefix)) prefix="build/candidate";
        f=$fopen({prefix,"/rom.bin"},"rb");
        if (!f || $fread(rom,f)!=32768) $fatal(1,"bad ROM");
        $fclose(f);
        if (!$value$plusargs("tracefile=%s",tracefile)) tracefile={prefix,"/trace.csv"};
        f=$fopen(tracefile,"r");
        if (!f || !$fgets(status,f)) $fatal(1,"missing trace");
        while (!$feof(f)) begin
            r=$fscanf(f,"%d,%d,%d,%d,%d,%d,%d,%d,%d,%h,%h,%d,%h,%h,%h,%d,%h,%h,%d,%h,%h,%h,%h,%s\n",
                     key,x30,idx,c,a,b,phase,period,request,addr,bus,valid,
                     latch,actions,slot,high,written,top,sample,m2,mode,result,known,status);
            if (r!=24 || idx!=next_idx || {~x30,key}!=profiles)
                $fatal(1,"malformed trace row %0d",count);
            if (!idx) begin
                #1; clear=1; #2; clk=0; #2; clear=0; #2;
            end else begin
                clk=~clk; #2; commit=1; #3; commit=0; #2;
            end
            if ({clk,dut.q1,dut.q2,dut.phase,dut.period,req,address,data,events,sp,dut.written} !==
                {c,a,b,phase,period,request,addr,bus,actions,slot,written} ||
                (idx>0 && (usp!==high || rgm!==latch)) || valid!=(idx>0) ||
                (written[slot] && dut.top!==top))
                $fatal(1,"profile %0d edge %0d addr %h/%h RgM %h/%h phase %d/%d period %d/%d request %b/%b events %h/%h sp %h/%h USP %b/%b",
                     profiles,idx,address,addr,rgm,latch,dut.phase,phase,dut.period,period,req,request,events,actions,sp,slot,usp,high);
            if (sample!==dut.sampled || (sample && (m2!==dut.saved_m2 ||
                mode[4:0]!==dut.saved_mode || (dut.acc & known)!==result)))
                $fatal(1,"P3 profile %0d edge %0d mode %h/%h F %h/%h known %h",profiles,idx,
                       mode,dut.saved_mode,result,dut.acc,known);
            count=count+1;
            if (status=="step") next_idx=idx+1;
            else begin next_idx=0; profiles=profiles+1; end
        end
        if (profiles!=4 || next_idx!=0) $fatal(1,"incomplete trace");
        $display("PASS %0d settled states across %0d ROM control experiments",count,profiles);
        $fclose(f);
    end
endmodule
