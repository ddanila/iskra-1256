// The ROM and initial chip contents are the only data inputs. Each committed
// half-cycle or memory service step is compared after the circuit settles.
module startup_integrated #(parameter GUARDED=0, DECIMAL_TIMING=0, BOARDS=1);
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
    reg io_ready=1,contact=0,down=0;
    reg [6:0] sw;
    wire reset_switch;
    reg [9:0] read_index;
    reg [3:0] scan;
    reg dot_clk=0,load=0;
    wire pixel;
    wire [4:0] dots;
    wire [6:0] glyph,x,width;
    wire [3:0] y;
    wire [31:0] bells;
    reg trainer,scripted,compact,power_clear=0;
    integer keyfile,contacts,stage,delivered=0;
    string keypath;
    wire [23:0] full_events;
    generate if (GUARDED) begin: devices
        boot_devices fixture(commit,power_clear,contact,sw,down,io_pending,io_ready,1'b0,device,command,out_byte,
                             answer,status,reply_data,reply_mask,armed,key_request,key_ready,reset_switch,
                             read_index,scan,dot_clk,load,pixel,dots,glyph,x,width,y,bells);
    end else assign reset_switch=0; endgenerate
    machine_core #(.DECIMAL_TIMING(DECIMAL_TIMING),.BOARDS(BOARDS),.DECIMAL(GUARDED),.SUBTRACT(GUARDED),.FIELDS(GUARDED),.READ_W(GUARDED),.ARITHMETIC_C4(GUARDED),
                   .INDEXED_ROM(GUARDED),.PERIPHERAL(GUARDED),.GUARD_ROM(1),.WRITEBACK(1),.LOCAL_BYTE(1),.RELEASED_HIGH(1),.EMPTY_EXPANSION(1),
                   .GROUP_K(1),.PIN15(6'h3f),.PIN13(GUARDED ? 4'hd : 4'hf)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(reset_switch),.x30_low(1'b0),
        .data(data),.pin14(GUARDED ? 4'he : 4'hf),.address(address),.rgm(rgm),.sp(sp),.usp(usp),
        .request(request),.ready(ready),.io_ready(io_ready),.io_answer(answer),.key_request(key_request),
        .io_pending(io_pending),.io_device(device),.io_command(command),.io_output(out_byte),
        .edge_events(full_events),.io_status(status),.io_data(reply_data),.io_mask(reply_mask),.rom_valid(valid),.rom_hole(hole),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu));

    integer fd,image,seed,tick,n,latency,io_delay;
    reg [31:0] rng;
    // 2048 words for each board, the stock board first.
    reg [15:0] cells[0:2048*BOARDS-1];
    reg init=0;
    integer index;
    wire [15:0] seen[0:BOARDS-1];
    wire [15:0] word_at_index=seen[index[14:11]];
`ifdef ISKRA_PACKED
    integer xy;
    always @(posedge init)
        for(xy=0;xy<2048;xy++) dut.ram.array.words[xy]=cells[xy];
    assign seen[0]=dut.ram.array.words[index[10:0]];
    for(genvar n=1;n<BOARDS;n++) begin: extra_words
        integer at;
        always @(posedge init)
            for(at=0;at<2048;at++) dut.more[n].fitted.ram.array.words[at]=cells[2048*n+at];
        assign seen[n]=dut.more[n].fitted.ram.array.words[index[10:0]];
    end
`else
    // Chip coordinates follow power.h, before byte reversal and XY wiring.
    for (genvar bank=0;bank<2;bank++) for (genvar lane=0;lane<16;lane++) begin: chip
        integer xy;
        always @(posedge init)
            for (xy=0;xy<1024;xy++)
                dut.ram.array.banks[bank].lanes[lane].chip.bits[xy]=cells[bank*1024+xy][lane];
    end
    for(genvar n=1;n<BOARDS;n++) for(genvar bank=0;bank<2;bank++) for(genvar lane=0;lane<16;lane++) begin: extra_chip
        integer xy;
        always @(posedge init)
            for(xy=0;xy<1024;xy++)
                dut.more[n].fitted.ram.array.banks[bank].lanes[lane].chip.bits[xy]=cells[2048*n+bank*1024+xy][lane];
    end
    for (genvar bitno=0;bitno<16;bitno++) begin: peek
        assign seen[0][bitno]=index[10] ?
            dut.ram.array.banks[1].lanes[bitno].chip.bits[index[9:0]] :
            dut.ram.array.banks[0].lanes[bitno].chip.bits[index[9:0]];
        for(genvar n=1;n<BOARDS;n++)
            assign seen[n][bitno]=index[10] ?
                dut.more[n].fitted.ram.array.banks[1].lanes[bitno].chip.bits[index[9:0]] :
                dut.more[n].fitted.ram.array.banks[0].lanes[bitno].chip.bits[index[9:0]];
    end
`endif
    reg binary;
    reg [31:0] magic;
    reg [167:0] record;
    reg [47:0] transfer_record;
    reg [55:0] io_record;
`ifdef ISKRA_PROFILE
    import "DPI-C" function void sample_cost(input int phase_id,kind,timer);
    import "DPI-C" function void costs_done();
    integer phase_id,kind;
    reg measure;
`endif
    task snapshot;
        reg [15:0] expected;
        begin
`ifdef ISKRA_PROFILE
            sample_cost(phase_id,-1,1);
`endif
            for (index=0;index<2048*BOARDS;index++) begin
                #1;
                if(binary) begin
                    if($fread(expected,fd)!=2) $fatal(1,"short binary snapshot");
                end else if ($fscanf(fd,"%b",expected)!=1) begin history(); $fatal(1,"short snapshot"); end
                if (word_at_index!==expected)
                    begin history(); $fatal(1,"tick %d chip word %h got %b expected %b",tick,index,word_at_index,expected); end
            end
`ifdef ISKRA_PROFILE
            sample_cost(phase_id,6,1);
`endif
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
    // The request that each board holds, and the one of the board that serves the call.
    wire [22:0] held[0:BOARDS-1];
    assign held[0]={dut.ram.a,dut.ram.hi,dut.ram.write,dut.ram.part,dut.ram.data[7:0]};
    for(genvar n=1;n<BOARDS;n++)
        assign held[n]={dut.more[n].fitted.ram.a,dut.more[n].fitted.ram.hi,dut.more[n].fitted.ram.write,
                        dut.more[n].fitted.ram.part,dut.more[n].fitted.ram.data[7:0]};
    reg [3:0] serving;
    integer at_board;
    always @* begin
        serving=0;
        for(at_board=1;at_board<BOARDS;at_board++)
            if(dut.board_pending[at_board]) serving=at_board[3:0];
    end
    wire [15:0] ram_addr;
    wire ram_wr;
    wire [1:0] ram_part;
    wire [7:0] stored_byte;
    assign ram_addr[15:12]=serving;
    assign {ram_addr[11:0],ram_wr,ram_part,stored_byte}=held[serving];
    wire [7:0] transferred=ram_wr ? stored_byte : dut.response[7:0];
    reg [7:0] dev,cmd,out_ref,in_ref;
    reg [3:0] status_ref,saved_status=0;
    reg ack_ref,saved_ack=0;
    reg [2:0] keys;
    `include "cosim/rtl_coverage.svh"
    integer timing_delta=0;
    // Relative to the reference's first service step, II.t1 and III.t1
    // are 12 and 24 clock edges later. IV.t2 is 40 edges later, but
    // already includes the two digit commits charged separately by C.
    wire [31:0] phase_delta=DECIMAL_TIMING && dut.dec_busy ?
        (ram_wr ? 38 : ram_addr>=8 ? 12 : 24) : 0;
    task compact_compare;
        integer step;
        reg [14:0] pc;
        reg [2:0] fw;
        reg [7:0] known;
        reg [1:0] part;
        begin
            if(binary) begin
                if($fread(record,fd)!=21) $fatal(1,"short binary event");
                step=record[167:136]; events=record[135:112]; pc=record[110:96];
                ap=record[94:80]; op=record[79:72]; slot=record[67:64];
                written=record[63:48]; top=record[45:32]; flags=record[26:24];
                fw=record[18:16]; acc=record[15:8]; known=record[7:0];
            end else if ($fscanf(fd,"%h %h %h %h %h %h %h %h %h %h %h %h",step,events,pc,ap,op,slot,
                written,top,flags,fw,acc,known)!=12) begin history(); $fatal(1,"short trace"); end
            if ({tick-timing_delta-phase_delta,ev,last_pc,address,rgm,sp,dut.written} !==
                {step,events,pc,ap,op,slot,written} || (written[slot] && dut.top!==top) ||
                (w & fw)!==(flags & fw) || (dut.acc & known)!==(acc & known))
                begin history(); $fatal(1,"step %d/%d PC %h/%h AP %h/%h op %h/%h ev %h/%h SP %h/%h W %b/%b ACC %h/%h",
                    tick,step,last_pc,pc,address,ap,rgm,op,ev,events,sp,slot,w,flags,dut.acc,acc); end
            if(ev[13]) begin
                // Each pass adds three periods and absorbs two commits.
                if(DECIMAL_TIMING && dut.dec_busy && ram_wr) timing_delta+=36-2;
                if(binary) begin
                    if($fread(transfer_record,fd)!=6) $fatal(1,"short binary memory");
                    addr=transfer_record[47:32]; wr=transfer_record[24];
                    part=transfer_record[17:16]; {payload,known}=transfer_record[15:0];
                end else if ($fscanf(fd,"%h %h %h %h %h",addr,wr,part,payload,known)!=5) begin history(); $fatal(1,"short memory trace"); end
                if (
                {ram_addr,ram_wr,ram_part}!=={addr,wr,part} ||
                (transferred & known)!==(payload & known))
                begin history(); $fatal(1,"step %d PC %h RAM %h/%h data %h/%h",tick,last_pc,ram_addr,addr,transferred,payload); end
            end
        end
    endtask
    task compare;
        begin
            if (compact) begin
                if (ev[23] || ev[13] || ev[21] || ev[22]) compact_compare();
            end else begin
            if ($fscanf(fd,"%h %h %h %h %h %h %h %h %b %b %b %b %b %b",ap,op,events,timer,
                 slot,high,written,top,flags,acc,ao,latch,rio,rso)!=14) begin history(); $fatal(1,"trace at %d",tick); end
            if ({address,rgm,ev,timing,sp,usp,dut.written,w,dut.acc,dut.ao_n,dut.address_latch,dut.rio,dut.rso}
                !=={ap,op,events,timer,slot,high,written,flags,acc,ao,latch,rio,rso} ||
                (written[slot] && dut.top!==top)) begin
                $display("edge %0d PC %h -> %h last access %h AP %h/%h op %h/%h event %h/%h timer %h/%h",
                         tick,prev_pc,last_pc,last_access,address,ap,rgm,op,ev,events,timing,timer);
                begin history(); $fatal(1,"W %b/%b ACC %h/%h AO %h/%h latch %h/%h RIO %h/%h RSO %h/%h SP %h/%h top %h/%h",
                       w,flags,dut.acc,acc,dut.ao_n,ao,dut.address_latch,latch,dut.rio,rio,dut.rso,rso,sp,slot,dut.top,top); end
            end
            if (ev[0] && ($fscanf(fd,"%h",decode)!=1 || dut.decoded!==decode))
                begin history(); $fatal(1,"PC %h decoder %h/%h",address,dut.decoded,decode); end
            if (ev[10] && ($fscanf(fd,"%h %b",mux,m1)!=2 ||
                {bus_select,sample[30:23]}!=={mux,m1}))
                begin history(); $fatal(1,"PC %h AO source %h/%h M1 %b/%b",last_pc,bus_select,mux,sample[30:23],m1); end
            if (ev[11]) begin
                if ($fscanf(fd,"%h %b",addr,wr)!=2 || {~dut.pins_n,dut.write,p3_select}!=={addr,wr,wr,1'b0})
                    begin history(); $fatal(1,"tick %d PC %h pins %h/%h write %b/%b",tick,last_pc,~dut.pins_n,addr,dut.write,wr); end
                last_access=~dut.pins_n;
            end
            if (ev[13] && ($fscanf(fd,"%h %b %b",addr,wr,payload)!=3 ||
                {ram_addr,ram_wr,transferred}!=={addr,wr,payload}))
                begin history(); $fatal(1,"tick %d PC %h address %h payload %b/%b",tick,last_pc,last_access,transferred,payload); end
            if (dut.sampled || ev[17]) begin
                if ($fscanf(fd,"%b %b %b %h %b",m1,m2,f,fn,carries)!=5 ||
                    sample!=={m1,m2,f,fn,carries})
                    begin history(); $fatal(1,"tick %d PC %h sample %b/%b",tick,last_pc,sample,{m1,m2,f,fn,carries}); end
            end
            end
            if (ev[21] || ev[22]) begin
                if(binary) begin
                    if($fread(io_record,fd)!=7) $fatal(1,"short binary I/O");
                    {dev,cmd,out_ref,in_ref}=io_record[55:24];
                    status_ref=io_record[19:16]; ack_ref=io_record[8]; keys=io_record[2:0];
                end else if ($fscanf(fd,"%h %h %h %h %h %h %h",dev,cmd,out_ref,in_ref,status_ref,ack_ref,keys)!=7) begin history(); $fatal(1,"short I/O trace"); end
                if (
                    {device,command,out_byte,dut.io_input,saved_status,saved_ack,armed,key_request,key_ready}
                    !=={dev,cmd,out_ref,in_ref,status_ref,ack_ref,keys})
                    begin history(); $fatal(1,"PC %h device %h/%h command %h/%h out %h/%h input %h/%h keys %b/%b",
                           last_pc,device,dev,command,cmd,out_byte,out_ref,dut.io_input,in_ref,
                           {armed,key_request,key_ready},keys); end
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
    task wait_for_ram(input integer delay_limit);
        reg [127:0] frozen;
        begin
            frozen=cpu_state;
            ready=0; #1;
            repeat(1+tick%delay_limit) begin
                pulse();
                if (cpu_state!==frozen || ev!==0 || !dut.pending || dut.answered || !hold_cpu)
                    $fatal(1,"RAM stall at PC %h address %h tick %d ev=%h pending=%b answered=%b hold=%b state=%h expected=%h",last_pc,last_access,tick,ev,dut.pending,dut.answered,hold_cpu,cpu_state,frozen);
            end
            ready=1;
        end
    endtask
    task wait_for_io;
        reg [154:0] frozen;
        begin
            frozen={cpu_state,device,command,out_byte,armed,key_request,key_ready};
            io_ready=0; #1;
            repeat(io_delay) begin
                pulse();
                if ({cpu_state,device,command,out_byte,armed,key_request,key_ready}!==frozen ||
                    ev!==0 || !io_pending || !hold_cpu)
                    $fatal(1,"I/O stall at PC %h command %h",last_pc,command);
            end
            io_ready=1; #1;
        end
    endtask
    task switch_event(input [6:0] number,input pressed);
        begin
            sw=number; down=pressed; #1; contact=1; #1; contact=0; #1;
        end
    endtask
    task reset_cpu;
        begin
            switch_event(108,1);
            clk=0; clear=1; #3; clear=0; #3;
            switch_event(108,0);
            saved_ack=0; saved_status=0;
        end
    endtask
    task video;
        integer i,j,k,ew,ex,ey,eb;
        reg [7:0] want;
        begin
            if($fscanf(fd,"%d %d %d %d",ew,ex,ey,eb)!=4) begin history(); $fatal(1,"short screen"); end
            if (
               width!=ew || x!=ex || y!=ey || bells!=eb) $fatal(1,"screen state");
            for(i=0;i<1024;i=i+1) begin
                read_index=i; #1;
                if($fscanf(fd,"%h",want)!=1) begin history(); $fatal(1,"short cells"); end
                if (glyph!==want[6:0]) $fatal(1,"cell %d: %h/%h",i,glyph,want);
            end
            for(i=0;i<ew/4;i=i+1) for(j=0;j<12;j=j+1) for(k=0;k<ew;k=k+1) begin
                read_index=i*64+k; scan=j; #1;
                if($fscanf(fd,"%h",want)!=1) begin history(); $fatal(1,"short raster"); end
                if (dots!==want[4:0]) $fatal(1,"pixel row %d %d %d",i,j,k);
            end
        end
    endtask
    reg cleared=0,done=0;
`ifdef ISKRA_FORK
    import "DPI-C" function int branch_start(input int n);
    integer batch=0,checkpoint=0,branch_id=0,limit1,limit2,alt_count;
    task clone_suffix(input integer id);
        integer pos;
        begin
            $fflush(cov);
            pos=$ftell(keyfile);
            if(branch_start(id)) begin
                branch_id=id;
                fd=$fopen($sformatf("branch%0d.trace",id),"rb");
                cov=$fopen($sformatf("branch%0d.obs",id),"w");
                if(batch>0) begin
                    keyfile=$fopen($sformatf("branch%0d.schedule",id),"r");
                    if(!keyfile || $fscanf(keyfile,"%d",contacts)!=1 || contacts<=delivered)
                        $fatal(1,"batch schedule");
                end else if(checkpoint && id==2) keyfile=$fopen("alternate.schedule","r");
                else keyfile=$fopen(keypath,"r");
                if(!fd || !cov || !keyfile || (!batch && $fseek(keyfile,pos,0)!=0)) $fatal(1,"branch files");
                if(checkpoint && id==2 && alt_count>=0) contacts=alt_count;
                if(!checkpoint) begin
                    dut.digit_trial=id;
                    contacts=delivered;
                    retire_limit=retired+(id==1 ? limit1 : limit2);
                    #1;
                end
            end
        end
    endtask
`endif
    integer prev_retired=0,repeats=0;
    reg [14:0] previous_poll='1;
    integer displays=0,retired=0;
    integer until_stop=0,interrupt_at=0,delay_count,extra_seed,extra_latency;
    reg stopping=0;
    task peripheral_step;
        reg waiting;
        reg [7:0] code;
        begin
            waiting=0;
            if (ev[23]) retired++;
            if (ev[22] && device==5 && command==9) begin
                if (!scripted && out_byte!==(displays ? 8'h31 : 8'h3a)) $fatal(1,"CRT %h",out_byte);
                displays++;
                if(until_stop>0) begin until_stop--; if(!until_stop) stopping=1; end
            end
            if(ev[0]) begin
                if(interrupt_at && retired>=interrupt_at) begin stopping=1; interrupt_at=0; end
                if(stopping && armed) begin
                    switch_event(79,1); switch_event(79,0); stopping=0;
                    $display("STOP %0d",retired);
                end
            end
            if (ev[0] && rgm==8'h28 && armed && !key_request) begin
                if(last_pc==previous_poll && (!trainer || retired-prev_retired==5)) repeats++;
                else repeats=0;
                waiting=repeats>=(trainer ? 2 : 1);
                prev_retired=retired;
                previous_poll=last_pc;
            end
            if (ev[21]) begin
                if (command==13) begin previous_poll='1; repeats=0; end
                waiting=device==1 && command==4 && armed;
            end
            if (waiting) begin
                if(stopping || until_stop || interrupt_at) $fatal(1,"missed STOP");
                $display("Armed at %h after %0d retirements",last_pc,retired);
                if (!scripted && (last_pc!==(delivered ? 15'h02ba : 15'h183a) || displays!=delivered+1))
                    $fatal(1,"unexpected wait");
                snapshot();
`ifdef ISKRA_FORK
                if(checkpoint && checkpoint==delivered+1 && !branch_id) begin
                    $display("checkpoint %0d %0d",retired,$ftell(cov));
                    if(batch>0) begin
                        for(integer n=1;n<=batch && !branch_id;n++) clone_suffix(n);
                        if(!branch_id) void'(branch_start(0));
                    end else begin
                        clone_suffix(1);
                        if(!branch_id) clone_suffix(2);
                    end
                end
`endif
                previous_poll='1; repeats=0;
                if (stage==2) begin reset_cpu(); stage=1; end
                else if (delivered<contacts) begin
                    code=1;
                    if(scripted) begin
                        if($fscanf(keyfile,"%h %d %d",code,until_stop,delay_count)!=3) $fatal(1,"missing contact");
                        if(delay_count) interrupt_at=retired+delay_count;
                    end
                    if(code[7]) switch_event(109,1);
                    switch_event(code[6:0]+1,1);
                    switch_event(code[6:0]+1,0);
                    if(code[7]) switch_event(109,0);
                    delivered++;
                    if (!key_ready || armed || (!scripted && !key_request)) $fatal(1,"contact");
                end else done=1;
            end
        end
    endtask
    integer guard_pc,guard_op,guard_count,guard_tick;
    string tracefile,fixture;
    integer retire_limit=0;
    initial begin
        if($value$plusargs("coverage=%s",covpath)) begin
            cov=$fopen(covpath,"w");
            if(!cov) $fatal(1,"coverage path");
        end
`ifdef ISKRA_FORK
        if(!$value$plusargs("batch=%d",batch)) batch=0;
        if(!$value$plusargs("limit1=%d",limit1)) limit1=250000;
        if(!$value$plusargs("limit2=%d",limit2)) limit2=250000;
        if(!$value$plusargs("alt_count=%d",alt_count)) alt_count=-1;
        if(!$value$plusargs("checkpoint=%d",checkpoint)) checkpoint=0;
`endif
        trainer=$test$plusargs("trainer");
        scripted=trainer || $test$plusargs("p7_session");
        compact=$test$plusargs("compact");
        if(!$value$plusargs("stage=%d",stage)) stage=0;
        if(!$value$plusargs("count=%d",contacts)) contacts=$test$plusargs("contact");
        if(scripted && contacts>0) begin
            if(!$value$plusargs("keys=%s",keypath)) $fatal(1,"contacts");
            keyfile=$fopen(keypath,"r");
        end
        raw=$test$plusargs("raw");
        if (!$value$plusargs("seed=%d",seed)) seed=0;
        if (!$value$plusargs("io_delay=%d",io_delay)) io_delay=0;
        if (!$value$plusargs("latency=%d",latency)) latency=0;
        if (!$value$plusargs("trace=%s",tracefile)) tracefile="build/startup-edges.txt";
        if (GUARDED) begin
            if(trainer) image=$fopen("build/trainer/valid.bin","rb");
            else image=$fopen("build/functional/valid.bin","rb");
            if (!image || $fread(present,image)!=16384) $fatal(1,"validity map");
            $fclose(image);
            if($value$plusargs("fixture=%s",fixture)) begin
                if(!trainer || !$value$plusargs("retire_limit=%d",retire_limit) || retire_limit<1)
                    $fatal(1,"fixture limit");
                image=$fopen(fixture,"rb");
            end else if(trainer) image=$fopen("build/trainer/rom.bin","rb");
            else image=$fopen("build/functional/p7.bin","rb");
            if (!image || $fread(rom,image)!=16384) $fatal(1,"guarded ROM");
        end else begin
            image=$fopen("build/candidate/rom.bin","rb");
            if (!image || $fread(rom,image)!=32768) $fatal(1,"ROM");
        end
        $fclose(image);
        fd=$fopen(tracefile,"r");
        if (!fd) $fatal(1,"trace");
        binary=$test$plusargs("binary");
        if(binary) begin
            if(!compact || $fread(magic,fd)!=4 || magic!=="ISK1")
                $fatal(1,"bad binary trace header");
        end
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
        if(!$value$plusargs("extra_seed=%d",extra_seed)) extra_seed=seed;
        if(!$value$plusargs("extra_latency=%d",extra_latency)) extra_latency=latency;
        // A random pattern differs from one board to the next, as in power.h.
        for(n=2048;n<2048*BOARDS;n++) begin
            if(n%2048==0) rng=extra_seed-4+n/2048-1;
            rng=rng^(rng<<13); rng=rng^(rng>>17); rng=rng^(rng<<5);
            case(extra_seed)
                0: cells[n]='x;
                1: cells[n]=0;
                2: cells[n]='1;
                3: cells[n]='haaaa;
                4: cells[n]='h5555;
                default: cells[n]=rng[15:0];
            endcase
        end
        #2; init=1; power_clear=1; #1; clear=1; #3; clear=0; power_clear=0; #3;
        if(stage==1) reset_cpu();
        tick=0;
        do begin
`ifdef ISKRA_PROFILE
            phase_id=delivered==0 ? 0 : delivered<contacts ? 1 : 2;
            measure=(tick%251)==0;
            kind=io_pending ? 2 : dut.pending ? 1 : 0;
            if(measure) sample_cost(phase_id,-1,0);
`endif
            if(dut.strict_gap) begin history(); $fatal(1,"unsupported opcode %h PC %h",rgm,last_pc); end
            if (dut.blocked || tick>(scripted ? 1200000000 : 400000))
                begin history(); $fatal(1,"blocked at %h op %h pins %h edge %d",address,rgm,dut.pins_n,tick); end
            if(dut.pending && !dut.answered) begin
                if(dut.board_pending & (dut.board_pending-1)) $fatal(1,"two boards selected");
                if(!dut.board_pending[0] && extra_latency) wait_for_ram(extra_latency);
                if(dut.board_pending[0] && latency) wait_for_ram(latency);
            end
            if (io_delay && io_pending) wait_for_io();
            if (!hold_cpu) clk=~clk;
            #3;
            if(dut.decimal_guard) begin
                if(!$test$plusargs("expect_guard")) $fatal(1,"invalid decimal input PC %h",address);
                if($fscanf(fd,"%h %h %h %h",guard_pc,guard_op,guard_count,guard_tick)!=4 ||
                   guard_pc!==int'(address) || guard_op!==int'(data) || guard_count!=retired || guard_tick!=tick-timing_delta)
                    $fatal(1,"guard mismatch PC %h retirements %d step %d",address,retired,tick);
                snapshot();
                if($fscanf(fd,"%h",ap)==1) $fatal(1,"trailing guard observations");
`ifdef ISKRA_FORK
                clone_suffix(1);
                if(!branch_id) clone_suffix(2);
                if(!branch_id) begin
`endif
                    $display("PASS integrated guard %h %h after %0d",address,data,retired);
                    $finish;
`ifdef ISKRA_FORK
                end
`endif
            end
            if (dut.dec_invalid) begin history(); $fatal(1,"invalid decimal input PC %h step %d",last_pc,tick); end
            if (hole) begin
                if (!raw || address!==15'h216a || !dut.gate || $fscanf(fd,"%h",ap)==1)
                    $fatal(1,"unexpected ROM gap %h pc %h op %h gate %b operand %b lookup %b pending %b",address,last_pc,rgm,dut.gate,dut.operand,dut.lookup,dut.pending);
                $display("PASS stopped before untrusted opcode at %h after %0d steps",address,tick);
                $finish;
            end
            bus_select=dut.sources.a ? 4'd8 : {1'b0,dut.sel};
            p3_select=dut.p3_sel;
            sample={dut.m1,dut.m2,dut.f,dut.logic_mode,dut.s,dut.c4,dut.c8};
            if (io_pending) begin saved_status=status; saved_ack=answer; end
            if(cov) begin rom_sample=address; observe_controls(); end
            pulse(); tick++;
            if (ev[21]) saved_ack=0;
            if (ev[0]) begin prev_pc=last_pc; last_pc=address; end
`ifdef ISKRA_PROFILE
            if(measure) sample_cost(phase_id,kind,0);
`endif
            observe_rtl();
`ifdef ISKRA_PROFILE
            if(measure) sample_cost(phase_id,3,0);
`endif
            compare();
`ifdef ISKRA_PROFILE
            if(measure) sample_cost(phase_id,4,0);
`endif
            if (GUARDED) peripheral_step();
            else if (!cleared && ev[0] && address==8) begin snapshot(); cleared=1; end
`ifdef ISKRA_PROFILE
            if(measure) sample_cost(phase_id,5,0);
`endif
            if(retire_limit && retired==retire_limit) begin
                snapshot(); done=1;
                $display("fixture ACC %h",~dut.acc);
            end
            if (raw && ev[0] && address=='h2e2) snapshot();
        end while (GUARDED ? !done : raw || !(ev[0] && address=='h2e2));
        if (!GUARDED) snapshot();
`ifdef ISKRA_PROFILE
        sample_cost(phase_id,-1,2);
`endif
        if (scripted && (!retire_limit || retired<retire_limit)) video();
`ifdef ISKRA_PROFILE
        sample_cost(phase_id,7,2); costs_done();
`endif
        if (!GUARDED && {sp,dut.written,dut.top}!=={4'h1,16'h0002,14'h001b}) $fatal(1,"first PV");
        if ((!GUARDED && !cleared) || $fscanf(fd,"%h",ap)==1) $fatal(1,"incomplete run");
        if(cov) $fclose(cov);
        $display("PASS integrated startup seed %0d latency %0d in %0d steps",seed,latency,tick);
    end
endmodule
