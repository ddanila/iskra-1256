module short_memory_check;
    wire a,b;
    short_trial #(0) board(a);
    short_trial #(1) full(b);
    initial begin
        wait(a && b);
        $display("PASS F0-F7 pins, byte lanes, delayed replies, Reset and read consumers");
        $finish;
    end
endmodule

module short_trial #(parameter FULL=0)(output reg done=0);
    reg clk=0,clear=0,commit=0,ready=1,key=0;
    reg [1:0] mode;
    reg [7:0] rom[0:16];
    wire [14:0] address;
    wire [7:0] data,rgm;
    assign #1 data=rom[address];
    wire [18:0] events;
    wire hold_cpu,read_stop;
    reg [3:0] upper;
    machine_core #(.LOCAL_BYTE(1),.RELEASED_HIGH(FULL)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(key),.x30_low(1'b0),
        .data(data),.pin14(upper),.address(address),.rgm(rgm),.events(events),
        .ready(ready),.io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),
        .io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1),.carry225(1'bx),.read_mode(mode),.hold_cpu(hold_cpu),.read_stop(read_stop));
    integer fd,i,j,n,steps;
    reg [15:0] pins,mask;
    reg allowed;
    reg [18:0] actions;
    reg [14:0] ap;
    reg [1:0] period,phase;
    reg [7:0] rio,acc,op;
    wire [63:0] state={address,rgm,dut.period,dut.phase,dut.q1,dut.q2,
                       dut.request,dut.rio,dut.rso,dut.acc,dut.w0,dut.w1,dut.w2};
    reg [63:0] frozen;
    task pulse;
        begin commit=1; #3; commit=0; #3; end
    endtask
    task reach_access;
        begin
            clear=1; #2; clk=0; #2; clear=0; ready=1; #3;
            steps=0;
            do begin
                if (!hold_cpu) clk=~clk;
                #3; pulse();
                steps++;
                if (steps>260) $fatal(1,"no access %h AP %h",op,address);
            end while (!(events[11] && rgm==op));
        end
    endtask
    task stall;
        begin
            ready=0; #1; // Settle the event decoder before commit.
            frozen=state;
            repeat(1+i%4) begin
                pulse();
                if (!hold_cpu || frozen!==state || dut.answered || dut.pending!==FULL[0])
                    $fatal(1,"stall %h AP %h phase %h",op,address,dut.phase);
            end
            ready=1; #1; // Settle the event decoder before commit.
        end
    endtask
    initial begin
        fd=$fopen("build/short-memory.txt","r");
        // The shared file starts with the unresolved board cases.
        if (FULL) repeat (128)
            if ($fscanf(fd,"%h %h %d",pins,mask,allowed)!=3 || allowed)
                $fatal(1,"board vector");
        for (i=FULL ? 128 : 0;i<(FULL ? 256 : 128);i++) begin
            upper=i[6:3];
            op=8'hf0+i[2:0];
            rom[0]=FULL ? 8'h21 : op; rom[1]=0; rom[2]='h3f;
            rom[3]='h23; rom[4]='h35; rom[5]='h25; rom[6]={~upper,1'b1,i[2:1],1'b0};
            rom[7]='h21; rom[8]=0; rom[9]='h23; rom[10]='hca; rom[11]='h25;
            rom[12]=rom[6]+1; rom[13]='h21; rom[14]=0; rom[15]=op;
            for (j=0;j<(i<128 ? 1 : 3);j++) begin
                if ($fscanf(fd,"%h %h %d",pins,mask,allowed)!=3) $fatal(1,"pin vector");
                mode=j;
                reach_access();
                if ({dut.eligible,dut.write,dut.wide_n,hold_cpu}!=={allowed,3'b011} ||
                    (dut.pins_n & mask)!==pins)
                    $fatal(1,"%h phase %h AP %h pins %h expected %h/%h",op,dut.phase,address,dut.pins_n,pins,mask);
                for (n=0;n<16;n++)
                    if (mask[n]!==!$isunknown(dut.pins_n[n])) $fatal(1,"pin %d",n);
                if (!FULL) stall();
                else begin
                    for (n=0;n<(j ? 5 : 4);n++) begin
                        if (!hold_cpu || read_stop) $fatal(1,"early release");
                        pulse();
                        if ($fscanf(fd,"%h %h %h %h %h %h",actions,ap,period,phase,rio,acc)!=6 ||
                            {events,address,dut.period,dut.phase,dut.rio,dut.acc} !==
                            {actions,ap,period,phase,rio,acc})
                            $fatal(1,"%h phase %h AP %h event/RIO/ACC %h/%h/%h expected %h/%h/%h",
                                   op,dut.phase,address,events,dut.rio,dut.acc,actions,rio,acc);
                        if (!n) begin
                            if ({dut.ram.a,dut.ram.hi,dut.ram.write,dut.ram.word_mode} !==
                                {3'b000,~pins[7:0],2'b00}) $fatal(1,"request %h",op);
                            stall();
                        end
                    end
                    if (read_stop!==(j==0) || hold_cpu!==read_stop) $fatal(1,"consumer");
                end
            end
        end
        if (FULL) begin
            reach_access(); pulse(); stall();
            key=1; #1; clear=1; #3;
            if ({hold_cpu,dut.pending,dut.answered,read_stop}!==0) $fatal(1,"Reset");
        end
        $fclose(fd);
        done=1;
    end
endmodule
