module trace_check;
    reg clk=0,clear=0,commit=0,key,x30;
    reg [7:0] rom[0:32767];
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire [3:0] sp;
    wire usp,req;
    wire [18:0] events;
    assign #1 data = rom[address];
    machine dut(clk,clear,commit,key,~x30,data,4'hx,address,rgm,sp,usp,req,events);
    integer f,count=0,idx,next_idx=0,profiles=0,r;
    reg c,a,b,request,valid,high;
    reg [1:0] phase,period;
    reg [14:0] addr;
    reg [7:0] bus,latch;
    reg [18:0] actions;
    reg [7:0] k_m4,k_mask;
    reg [3:0] slot;
    reg [15:0] written;
    reg [13:0] top;
    reg sample,strict;
    reg [1:0] w0,w1,w2;
    reg [7:0] ao_n,ao_mask,acc,acc_mask,rio,rio_mask,rso,rso_mask;
    reg [1:0] src,lane,rso_enable;
    reg [14:0] amp,amp_mask;
    reg [15:0] drive,active,active_mask,resolved_n,resolved_mask;
    wire [15:0] resolved;
    p2_pins pins(dut.core.port_n,dut.core.drive_mask,dut.core.access_set ? 16'h9e00 : 16'b0,16'b0,resolved);
    reg [1:0] write_pin,wide_n;
    wire [14:0] amp_n;
    wire upper_n;
    p2_address candidate(dut.core.ao_n,dut.core.rso,amp_n,upper_n);
    function automatic [1:0] level(input v);
        level = v===1 ? 2 : v===0 ? 1 : 0;
    endfunction
    function automatic [7:0] mask(input [7:0] v);
        for (int i=0;i<8;i=i+1) mask[i] = v[i]!==1'bx && v[i]!==1'bz;
    endfunction
    reg [2047:0] predicted;
    reg [7:0] m2,mode,result,known;
    reg [4095:0] status;
    string prefix,tracefile;
    initial begin
        strict=$test$plusargs("strict");
        if (!$value$plusargs("prefix=%s",prefix)) prefix="build/candidate";
        f=$fopen({prefix,"/rom.bin"},"rb");
        if (!f || $fread(rom,f)!=32768) $fatal(1,"bad ROM");
        $fclose(f);
        if (!$value$plusargs("tracefile=%s",tracefile)) tracefile={prefix,"/trace.csv"};
        f=$fopen(tracefile,"r");
        if (!f || !$fgets(status,f)) $fatal(1,"missing trace");
        while (!$feof(f)) begin
            r=$fscanf(f,"%d,%d,%d,%d,%d,%d,%d,%d,%d,%h,%h,%d,%h,%h,%h,%d,%h,%h,%d,%h,%h,%h,%h,%d,%d,%d,%h,%h,%h,%h,%h,%h,%h,%h,%d,%h,%h,%h,%d,%h,%h,%h,%d,%d,%h,%h,%h,%h,%s\n",
                     key,x30,idx,c,a,b,phase,period,request,addr,bus,valid,
                     latch,actions,slot,high,written,top,sample,m2,mode,result,known,w0,w1,w2,ao_n,ao_mask,acc,acc_mask,rio,rio_mask,rso,rso_mask,rso_enable,src,amp,amp_mask,lane,drive,active,active_mask,write_pin,wide_n,resolved_n,resolved_mask,k_m4,k_mask,status);
            if (r!=49 || idx!=next_idx || {~x30,key}!=profiles)
                $fatal(1,"malformed trace row %0d",count);
            if (!idx) begin
                // Each trace starts from a fresh machine, including key runs.
                if (key) begin
                    key=0; #1; clear=1; #2; clear=0; #1; key=1;
                end
                #1; clear=1; #2; clk=0; #2; clear=0; #2;
            end else begin
                clk=~clk; #2; commit=1; #3; commit=0; #2;
            end
            if ({clk,dut.core.q1,dut.core.q2,dut.core.phase,dut.core.period,req,address,data,events,sp,dut.core.written} !==
                {c,a,b,phase,period,request,addr,bus,actions,slot,written} ||
                (idx>0 && (usp!==high || rgm!==latch)) || valid!=(idx>0) ||
                (written[slot] && dut.core.top!==top))
                $fatal(1,"profile %0d edge %0d addr %h/%h RgM %h/%h phase %d/%d period %d/%d request %b/%b events %h/%h sp %h/%h USP %b/%b",
                     profiles,idx,address,addr,rgm,latch,dut.core.phase,phase,dut.core.period,period,req,request,events,actions,sp,slot,usp,high);
            if (sample!==dut.core.sampled || (sample && (m2!==dut.core.saved_m2 ||
                mode[4:0]!==dut.core.saved_mode || mask(dut.core.saved_f)!==known || (dut.core.saved_f & known)!==result)))
                $fatal(1,"P3 profile %0d edge %0d mode %h/%h F %h/%h known %h",profiles,idx,
                       mode,dut.core.saved_mode,result,dut.core.saved_f,known);
            if ((dut.core.ao_n & ao_mask)!==ao_n || mask(dut.core.ao_n)!==ao_mask)
                $fatal(1,"P2 AO edge %0d expected %h observed %h",idx,ao_n,dut.core.ao_n);
            if ((amp_n & amp_mask)!==amp || {mask({1'bx,amp_n[14:8]}),mask(amp_n[7:0])}!=={1'b0,amp_mask}
                || level(upper_n)!==lane)
                $fatal(1,"P2 direct pins edge %0d",idx);
            if (actions[18] && (mask(dut.core.m4)!==k_mask || (dut.core.m4 & k_mask)!==k_m4))
                $fatal(1,"group K M4 edge %d",idx);
            if (resolved_n!==(resolved & resolved_mask) ||
                resolved_mask!=={mask(resolved[15:8]),mask(resolved[7:0])})
                $fatal(1,"P2 resolved edge %d %h/%h",idx,resolved_n,resolved);
            if (drive!==dut.core.drive_mask || active!==(dut.core.active_n & active_mask) ||
                active_mask!=={mask(dut.core.active_n[15:8]),mask(dut.core.active_n[7:0])} ||
                write_pin!==level(dut.core.write) || wide_n!==level(dut.core.wide_n))
                $fatal(1,"P2 active pins edge %d drive %h/%h data %h/%h",idx,drive,dut.core.drive_mask,active,dut.core.active_n);
            if (mask(dut.core.rso)!==rso_mask || (dut.core.rso & rso_mask)!==rso ||
                level(dut.core.rso_enable)!==rso_enable)
                $fatal(1,"P2 RSO edge %d %h/%h enable %b/%d",idx,dut.core.rso,rso,dut.core.rso_enable,rso_enable);
            if (mask(dut.core.rio)!==rio_mask || (dut.core.rio & rio_mask)!==rio ||
                (actions[11] && dut.core.p3_sel!==src))
                $fatal(1,"P2 RIO edge %0d data %h/%h select %d/%d",idx,rio,dut.core.rio,src,dut.core.p3_sel);
            if (mask(dut.core.acc)!==acc_mask || (dut.core.acc & acc_mask)!==acc)
                $fatal(1,"accumulator edge %0d",idx);
            if (w0!==level(dut.core.w0)) $fatal(1,"W0 edge %0d",idx);
            if (w1!==level(dut.core.w1) || w2!==level(dut.core.w2))
                $fatal(1,"W flags at edge %0d expected %d%d observed %b%b",idx,w1,w2,dut.core.w1,dut.core.w2);
            predicted="step";
            if (strict && dut.core.strict_short) predicted="P2_short_access";
            else if (strict && dut.core.strict_memory) predicted="P2_address_and_call";
            else if (strict && dut.core.strict_gap) predicted="unverified_bus_controls";
            else if (dut.core.missing_m2) predicted="P4_D27_M2";
            else if (dut.core.missing_stack) predicted="P6_D18_D21_unwritten";
            else if (dut.core.missing_flag) predicted="P4_D5_condition";
            else if (dut.core.missing_ii) predicted="unresolved_period_II";
            if (status!="break" && status!="budget" && predicted!==status)
                $fatal(1,"profile %0d edge %0d HDL=%0s C=%0s",profiles,idx,predicted,status);
            count=count+1;
            if (status=="step") next_idx=idx+1;
            else begin next_idx=0; profiles=profiles+1; end
        end
        if (profiles!=4 || next_idx!=0) $fatal(1,"incomplete trace");
        $display("PASS %0d settled states across %0d ROM control experiments",count,profiles);
        $fclose(f);
    end
endmodule
