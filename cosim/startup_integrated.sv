// The ROM and initial chip contents are the only data inputs. Each committed
// half-cycle or memory service step is compared after the circuit settles.
module startup_integrated #(parameter GUARDED=0);
    reg clk=0,clear=0,commit=0,ready=1;
    reg [7:0] rom[0:32767];
    wire [14:0] address;
    wire [7:0] data,rgm;
    assign #1 data=rom[address];
    reg raw;
    wire hole;
    reg [7:0] present[0:16383];
    wire valid=GUARDED ? (!address[14] && |present[address[13:0]]) : !(raw && address[14:10]==5'b01000 && address[6]);
    wire hold_cpu,request,usp;
    wire [3:0] sp;
    wire io_pending,answer,armed,key_request,key_ready;
    wire [7:0] device,command,out_byte,reply_data,reply_mask;
    wire [3:0] status;
    reg io_ready=1,s2=0;
    wire [23:0] full_events;
    generate if (GUARDED) begin: devices
        boot_devices fixture(commit,clear,s2,io_pending,io_ready,1'b0,device,command,out_byte,
                             answer,status,reply_data,reply_mask,armed,key_request,key_ready);
    end endgenerate
    machine_core #(.SUBTRACT(GUARDED),.FIELDS(GUARDED),.READ_W(GUARDED),.ARITHMETIC_C4(GUARDED),
                   .INDEXED_ROM(GUARDED),.PERIPHERAL(GUARDED),.GUARD_ROM(1),.WRITEBACK(1),.LOCAL_BYTE(1),.RELEASED_HIGH(1),.EMPTY_EXPANSION(1),
                   .GROUP_K(1),.PIN15(6'h3f),.PIN13(GUARDED ? 4'hd : 4'hf)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(GUARDED ? 4'he : 4'hf),.address(address),.rgm(rgm),.sp(sp),.usp(usp),
        .request(request),.ready(ready),.io_ready(io_ready),.io_answer(answer),.key_request(key_request),
        .io_pending(io_pending),.io_device(device),.io_command(command),.io_output(out_byte),
        .edge_events(full_events),.io_status(status),.io_data(reply_data),.io_mask(reply_mask),.rom_valid(valid),.rom_hole(hole),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu));

    integer fd,image,seed,tick,n,latency,io_delay;
    reg [31:0] rng;
    reg [15:0] cells[0:2047];
    reg init=0;
    // Chip coordinates follow power.h, before byte reversal and XY wiring.
    for (genvar bank=0;bank<2;bank++) for (genvar lane=0;lane<16;lane++) begin: chip
        integer xy;
        always @(posedge init)
            for (xy=0;xy<1024;xy++)
                dut.ram.array.banks[bank].lanes[lane].chip.bits[xy]=cells[bank*1024+xy][lane];
    end
    integer index;
    wire [15:0] word_at_index;
    for (genvar bitno=0;bitno<16;bitno++) begin: peek
        assign word_at_index[bitno]=index<1024 ?
            dut.ram.array.banks[0].lanes[bitno].chip.bits[index] :
            dut.ram.array.banks[1].lanes[bitno].chip.bits[index-1024];
    end
    task snapshot;
        reg [15:0] expected;
        begin
            for (index=0;index<2048;index++) begin
                #1;
                if ($fscanf(fd,"%b",expected)!=1 || word_at_index!==expected)
                    $fatal(1,"tick %d chip word %h got %b expected %b",tick,index,word_at_index,expected);
            end
        end
    endtask
    reg [14:0] ap;
    reg [7:0] op,timer,acc,ao,latch,rio,rso;
    reg [23:0] events;
    reg [3:0] slot;
    reg high;
    reg [15:0] written;
    reg [13:0] top;
    reg [2:0] flags;
    wire [2:0] w={dut.w0,dut.w1,dut.w2};
    wire [7:0] timing={dut.period,dut.phase,clk,dut.q1,dut.q2,request};
    wire [23:0] ev=GUARDED ? full_events : {4'b0,dut.all_events};
    reg [15:0] addr;
    reg wr;
    reg [7:0] payload,m1,m2,f;
    reg [4:0] fn;
    reg [1:0] carries;
    reg [30:0] sample;
    reg [79:0] decode;
    reg [3:0] mux,bus_select;
    reg [1:0] p3_select;
    reg [14:0] last_pc,prev_pc;
    reg [15:0] last_access;
    wire [7:0] transferred=dut.ram.write ? dut.ram.data[7:0] : dut.response[7:0];
    reg [7:0] dev,cmd,out_ref,in_ref;
    reg [3:0] status_ref,saved_status=0;
    reg ack_ref,saved_ack=0;
    reg [2:0] keys;
    task compare;
        begin
            if ($fscanf(fd,"%h %h %h %h %h %h %h %h %b %b %b %b %b %b",ap,op,events,timer,
                 slot,high,written,top,flags,acc,ao,latch,rio,rso)!=14) $fatal(1,"trace at %d",tick);
            if ({address,rgm,ev,timing,sp,usp,dut.written,w,dut.acc,dut.ao_n,dut.address_latch,dut.rio,dut.rso}
                !=={ap,op,events,timer,slot,high,written,flags,acc,ao,latch,rio,rso} ||
                (written[slot] && dut.top!==top)) begin
                $display("edge %0d PC %h -> %h last access %h AP %h/%h op %h/%h event %h/%h timer %h/%h",
                         tick,prev_pc,last_pc,last_access,address,ap,rgm,op,ev,events,timing,timer);
                $fatal(1,"W %b/%b ACC %h/%h AO %h/%h latch %h/%h RIO %h/%h RSO %h/%h SP %h/%h top %h/%h",
                       w,flags,dut.acc,acc,dut.ao_n,ao,dut.address_latch,latch,dut.rio,rio,dut.rso,rso,sp,slot,dut.top,top);
            end
            if (ev[0] && ($fscanf(fd,"%h",decode)!=1 || dut.decoded!==decode))
                $fatal(1,"PC %h decoder %h/%h",address,dut.decoded,decode);
            if (ev[10] && ($fscanf(fd,"%h %b",mux,m1)!=2 ||
                {bus_select,sample[30:23]}!=={mux,m1}))
                $fatal(1,"PC %h AO source %h/%h M1 %b/%b",last_pc,bus_select,mux,sample[30:23],m1);
            if (ev[11]) begin
                if ($fscanf(fd,"%h %b",addr,wr)!=2 || {~dut.pins_n,dut.write,p3_select}!=={addr,wr,wr,1'b0})
                    $fatal(1,"tick %d PC %h pins %h/%h write %b/%b",tick,last_pc,~dut.pins_n,addr,dut.write,wr);
                last_access=~dut.pins_n;
            end
            if (ev[13] && ($fscanf(fd,"%h %b %b",addr,wr,payload)!=3 ||
                {dut.ram.a,dut.ram.hi,dut.ram.write,transferred}!=={addr[11:0],wr,payload}))
                $fatal(1,"tick %d PC %h address %h payload %b/%b",tick,last_pc,last_access,transferred,payload);
            if (dut.sampled || ev[17]) begin
                if ($fscanf(fd,"%b %b %b %h %b",m1,m2,f,fn,carries)!=5 ||
                    sample!=={m1,m2,f,fn,carries})
                    $fatal(1,"tick %d PC %h sample %b/%b",tick,last_pc,sample,{m1,m2,f,fn,carries});
            end
            if (ev[21] || ev[22]) begin
                if ($fscanf(fd,"%h %h %h %h %h %h %h",dev,cmd,out_ref,in_ref,status_ref,ack_ref,keys)!=7 ||
                    {device,command,out_byte,dut.io_input,saved_status,saved_ack,armed,key_request,key_ready}
                    !=={dev,cmd,out_ref,in_ref,status_ref,ack_ref,keys})
                    $fatal(1,"PC %h device %h/%h command %h/%h out %h/%h input %h/%h keys %b/%b",
                           last_pc,device,dev,command,cmd,out_byte,out_ref,dut.io_input,in_ref,
                           {armed,key_request,key_ready},keys);
            end
            if (ev[19] && (dut.pending || dut.answered || ev[13] || ev[12]))
                $fatal(1,"local response during timeout");
        end
    endtask
    task pulse;
        begin commit=1; #3; commit=0; #3; end
    endtask
    wire [127:0] cpu_state={address,rgm,timing,sp,usp,dut.written,w,dut.acc,dut.ao_n,
                            dut.address_latch,dut.rio,dut.rso,dut.commands_n,dut.pins_n};
    task wait_for_ram;
        reg [127:0] frozen;
        begin
            frozen=cpu_state;
            ready=0;
            repeat(1+tick%latency) begin
                pulse();
                if (cpu_state!==frozen || ev!==0 || !dut.pending || dut.answered || !hold_cpu)
                    $fatal(1,"RAM stall at PC %h address %h tick %d",last_pc,last_access,tick);
            end
            ready=1;
        end
    endtask
    task wait_for_io;
        reg [154:0] frozen;
        begin
            frozen={cpu_state,device,command,out_byte,armed,key_request,key_ready};
            io_ready=0;
            repeat(io_delay) begin
                pulse();
                if ({cpu_state,device,command,out_byte,armed,key_request,key_ready}!==frozen ||
                    ev!==0 || !io_pending || !hold_cpu)
                    $fatal(1,"I/O stall at PC %h command %h",last_pc,command);
            end
            io_ready=1; #1;
        end
    endtask
    reg cleared=0,done=0,delivered=0;
    reg [14:0] previous_poll='1;
    integer displays=0,retired=0;
    task peripheral_step;
        reg waiting;
        begin
            waiting=0;
            if (ev[23]) retired++;
            if (ev[22] && device==5 && command==9) begin
                if (out_byte!==(displays ? 8'h31 : 8'h3a)) $fatal(1,"CRT %h",out_byte);
                displays++;
            end
            if (ev[0] && rgm==8'h28 && armed && !key_request) begin
                waiting=last_pc==previous_poll;
                previous_poll=last_pc;
            end
            if (ev[21]) begin
                if (command==13) previous_poll='1;
                waiting=device==1 && command==4 && armed;
            end
            if (waiting) begin
                $display("Armed at %h after %0d retirements",last_pc,retired);
                if (last_pc!==(delivered ? 15'h02ba : 15'h183a) || displays!=delivered+1)
                    $fatal(1,"unexpected wait");
                if (!delivered && $test$plusargs("contact")) begin
                    snapshot();
                    s2=1; #2; s2=0; #2; delivered=1; previous_poll='1;
                    if (!key_ready || !key_request || armed) $fatal(1,"S2");
                end else done=1;
            end
        end
    endtask
    string tracefile;
    initial begin
        raw=$test$plusargs("raw");
        if (!$value$plusargs("seed=%d",seed)) seed=0;
        if (!$value$plusargs("io_delay=%d",io_delay)) io_delay=0;
        if (!$value$plusargs("latency=%d",latency)) latency=0;
        if (!$value$plusargs("trace=%s",tracefile)) tracefile="build/startup-edges.txt";
        if (GUARDED) begin
            image=$fopen("build/functional/valid.bin","rb");
            if (!image || $fread(present,image)!=16384) $fatal(1,"validity map");
            $fclose(image);
            image=$fopen("build/functional/p7.bin","rb");
            if (!image || $fread(rom,image)!=16384) $fatal(1,"guarded ROM");
        end else begin
            image=$fopen("build/candidate/rom.bin","rb");
            if (!image || $fread(rom,image)!=32768) $fatal(1,"ROM");
        end
        $fclose(image);
        fd=$fopen(tracefile,"r");
        if (!fd) $fatal(1,"trace");
        rng=seed-4;
        for (n=0;n<2048;n++) begin
            rng=rng^(rng<<13); rng=rng^(rng>>17); rng=rng^(rng<<5);
            case (seed)
                0: cells[n]='x;
                1: cells[n]=0;
                2: cells[n]='1;
                3: cells[n]='haaaa;
                4: cells[n]='h5555;
                default: cells[n]=rng[15:0];
            endcase
        end
        #2; init=1; clear=1; #3; clear=0; #3;
        tick=0;
        do begin
            if (dut.blocked || dut.strict_gap || tick>400000)
                $fatal(1,"blocked at %h op %h pins %h edge %d",address,rgm,dut.pins_n,tick);
            if (latency && dut.pending && !dut.answered) wait_for_ram();
            if (io_delay && io_pending) wait_for_io();
            if (!hold_cpu) clk=~clk;
            #3;
            if (hole) begin
                if (!raw || address!==15'h216a || !dut.gate || $fscanf(fd,"%h",ap)==1)
                    $fatal(1,"unexpected ROM gap %h",address);
                $display("PASS stopped before untrusted opcode at %h after %0d steps",address,tick);
                $finish;
            end
            bus_select=dut.sources.a ? 4'd8 : {1'b0,dut.sel};
            p3_select=dut.p3_sel;
            sample={dut.m1,dut.m2,dut.f,dut.logic_mode,dut.s,dut.c4,dut.c8};
            if (io_pending) begin saved_status=status; saved_ack=answer; end
            pulse(); tick++;
            if (ev[21]) saved_ack=0;
            if (ev[0]) begin prev_pc=last_pc; last_pc=address; end
            compare();
            if (GUARDED) peripheral_step();
            else if (!cleared && ev[0] && address==8) begin snapshot(); cleared=1; end
            if (raw && ev[0] && address=='h2e2) snapshot();
        end while (GUARDED ? !done : raw || !(ev[0] && address=='h2e2));
        snapshot();
        if (!GUARDED && {sp,dut.written,dut.top}!=={4'h1,16'h0002,14'h001b}) $fatal(1,"first PV");
        if ((!GUARDED && !cleared) || $fscanf(fd,"%h",ap)==1) $fatal(1,"incomplete run");
        $display("PASS integrated startup seed %0d latency %0d in %0d steps",seed,latency,tick);
    end
endmodule
