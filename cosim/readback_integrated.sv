// Inputs are the ROM, power-on, a service policy and reply delays.
// Observe settled state after every commit, including the branch boundary.
module readback_integrated;
    reg clk=0,clear=0,commit=0,ready=0;
    reg [1:0] mode;
    reg [7:0] rom[0:255];
    wire [14:0] address;
    wire [7:0] data,rgm;
    assign #1 data=rom[address];
    wire [18:0] events;
    wire hold_cpu,read_stop,request;
    machine_core #(.LOCAL_BYTE(1),.RELEASED_HIGH(1)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(4'hx),.address(address),.rgm(rgm),.request(request),
        .sp(),.usp(),.events(events),.io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),
        .io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1),.carry225(1'bx),.ready(ready),.read_mode(mode),
        .hold_cpu(hold_cpu),.read_stop(read_stop));

    integer fd,i,j,k,base,steps,reads,calls,taken=0;
    reg [14:0] ap;
    reg [18:0] actions;
    reg [1:0] period,phase;
    reg [7:0] rio,acc,m1,m2,f,bus1,bus2,result;
    reg [2:0] flags;
    wire [2:0] current_flags={dut.w0,dut.w1,dut.w2};
    wire boundary=request && {dut.period,dut.phase,dut.q1,dut.q2}==0;

    task pulse;
        begin
            commit=1; #3; commit=0; #3;
        end
    endtask
    task stalled(input integer delay);
        reg [63:0] state;
        begin
            state={address,rgm,dut.period,dut.phase,dut.q1,dut.q2,dut.rio,
                   dut.rso,dut.acc,current_flags,request,dut.pending,dut.answered};
            ready=0;
            repeat(delay) begin
                pulse();
                if (!hold_cpu || state!=={address,rgm,dut.period,dut.phase,dut.q1,dut.q2,
                    dut.rio,dut.rso,dut.acc,current_flags,request,dut.pending,dut.answered})
                    $fatal(1,"state changed while stalled at %h",address);
            end
        end
    endtask
    task step;
        begin
            if (dut.blocked || steps>260) $fatal(1,"blocked at %h",address);
            if (dut.pending && !dut.answered) stalled(k ? 1+i%4 : 0);
            ready=1;
            if (!hold_cpu) clk=~clk;
            #3;
            bus1=dut.m1; bus2=dut.m2; result=dut.f;
            pulse();
            steps++;
            if ($fscanf(fd,"%h %h %h %h %h %h %b",ap,actions,period,phase,rio,acc,flags)!=7)
                $fatal(1,"missing reference step");
            if ({address,events,dut.period,dut.phase,dut.rio,dut.acc,current_flags} !==
                {ap,actions,period,phase,rio,acc,flags})
                $fatal(1,"value=%h mode=%d overwrite=%d step=%d AP/event/time/RIO/ACC/W HDL %h %h %h%h %h %h %b C %h %h %h%h %h %h %b",
                    rom[4],mode,k,steps,address,events,dut.period,dut.phase,dut.rio,dut.acc,
                    current_flags,ap,actions,period,phase,rio,acc,flags);
            if (events[12]) begin
                calls++;
                if (dut.ram.a!==11'h045 || dut.ram.hi!==(k==1 && calls==2) ||
                    dut.ram.write!==(calls<2+k)) $fatal(1,"wrong call at %h",address);
            end
            if (events[17]) begin
                reads++;
                if ($fscanf(fd,"%h %h %h",m1,m2,f)!=3 || {bus1,bus2,result}!=={m1,m2,f})
                    $fatal(1,"read consumer mismatch at %h",address);
            end
        end
    endtask
    // Exercise cancellation without consuming reference vectors.
    task interrupt_store(input [7:0] location,input bad_address);
        begin
            rom[6]=location;
            clear=1; #2; clk=0; #2; clear=0; #3;
            ready=0;
            for (steps=0;steps<120 && !hold_cpu;steps++) begin
                clk=~clk; #3; pulse();
            end
            if (hold_cpu!==1 || dut.blocked!==bad_address) $fatal(1,"address guard");
            pulse();
            stalled(2);
            if (dut.pending!==!bad_address) $fatal(1,"unexpected call");
            clear=1; #2;
            if ({hold_cpu,dut.pending,dut.answered,read_stop}!==0)
                $fatal(1,"service survived clear");
        end
    endtask
    initial begin
        fd=$fopen("build/readback-integrated.txt","r");
        if (!fd) $fatal(1,"missing native vectors");
        rom[0]='h21; rom[1]=0; rom[2]='h3f; rom[3]='h23; rom[5]='h25; rom[6]='h8a;
        for (k=0;k<2;k++) begin
            // The second program overwrites RIO via the opposite lane.
            // Reusing the last store in place of a memory read must fail.
            base=7+4*k;
            if (k) begin rom[7]='h23; rom[9]='h25; rom[10]='h8b; end
            rom[base]='h21; rom[base+1]=0; rom[base+2]='h24; rom[base+3]='h8a;
            rom[base+4]='h21; rom[base+5]=1; rom[base+6]='h2c; rom[base+7]='hfd;
            for (i=0;i<256;i++) begin
                rom[4]=i;
                if (k) rom[8]=~i;
                for (j=0;j<3;j++) begin
                    mode=j; clear=1; #2; clk=0; #2; clear=0; #3;
                    steps=0; calls=0; reads=0;
                    do step(); while (!read_stop && !(boundary && rgm==8'h2c));
                    if (calls!=2+k || reads!=(j!=0) || read_stop!==(j==0))
                        $fatal(1,"service sequence");
                    if (read_stop) stalled(2);
                    else if (address=='hfd) taken++;
                end
            end
        end
        if (taken!=256 || $fscanf(fd,"%h",ap)==1) $fatal(1,"branch totals or trailing data");
        interrupt_store(8'h8a,0);
        interrupt_store(8'hxx,1);
        $display("PASS integrated local RAM through RIO, ALU, W1 and branch, including delayed replies");
    end
endmodule
