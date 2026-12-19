// Short diagnostic ROMs. Observe actual calls, data and flag retention
// independently of the C trace and the path taken by the startup image.
module startup_cases #(parameter ALLOW=1);
    reg clk=0,clear=0,commit=0,key=0,ready=1;
    reg [7:0] rom[0:63];
    wire [14:0] address;
    wire [7:0] data,rgm;
    assign #1 data=rom[address];
    wire hold_cpu,request;
    wire [18:0] ev;
    machine_core #(.WRITEBACK(1),.LOCAL_BYTE(1),.RELEASED_HIGH(1),.EMPTY_EXPANSION(ALLOW),
                   .GROUP_K(1),.PIN15(6'h3f),.PIN13(4'hf)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(key),.x30_low(1'b0),
        .data(data),.pin14(4'hf),.address(address),.rgm(rgm),.events(ev),
        .ready(ready),.io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),
        .io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu),.request(request));
    integer tick,i,j,calls,timeouts;
    reg [7:0] result;
    reg [1:0] flags;
    wire boundary=request && {dut.period,dut.phase,dut.q1,dut.q2}==0;
    task start;
        begin
            clear=0; key=0; #1; clear=1; #2; clk=0; ready=1; #2; clear=0; #3;
            tick=0; calls=0; timeouts=0;
            if (dut.acc!==8'hff) $fatal(1,"entry");
        end
    endtask
    task step;
        begin
            if (tick>350 || dut.blocked) $fatal(1,"blocked at AP %h op %h",address,rgm);
            if (!hold_cpu) clk=~clk;
            #3; commit=1; #3; commit=0; #3;
            tick++;
            if (ev[12]) calls++;
            if (dut.timed_out) begin
                timeouts++;
                if (dut.pending || dut.answered || ev!==0) $fatal(1,"timeout issued local call");
            end
        end
    endtask
    task expect_call(input [11:0] location,input wr,input [7:0] payload);
        begin
            do step(); while (!ev[12]);
            if ({dut.ram.a,dut.ram.hi,dut.ram.write,dut.ram.word_mode}!=={location,wr,1'b0} ||
                (wr && dut.ram.data[7:0]!==payload))
                $fatal(1,"op %h AP %h address %h/%h write %b/%b byte %h/%h",rgm,address,
                       {dut.ram.a,dut.ram.hi},location,dut.ram.write,wr,dut.ram.data[7:0],payload);
        end
    endtask
    task finish_read(input [7:0] expected);
        begin
            do step(); while (!ev[17]);
            if (dut.acc!==~expected || dut.rio!==~expected)
                $fatal(1,"read AP %h op %h raw ACC %h RIO %h expected %h",address,rgm,dut.acc,dut.rio,~expected);
        end
    endtask
    task cancel;
        begin
            ready=0; repeat(3) step();
            if (!dut.pending || dut.answered) $fatal(1,"reply before ready");
            key=1; #2; clear=1; #3;
            if ({hold_cpu,dut.pending,dut.answered,dut.read_wait,dut.withdrawn}!==0 ||
                address!==15'h100) $fatal(1,"Reset at call %d",calls);
        end
    endtask
    task writeback;
        begin
            // Retain AO from F1. K1 writes its result, K2 leaves RAM alone.
            for (i=0;i<16;i++) for (j=0;j<4;j++) begin
                rom[0]='hf1; rom[1]='h23;
                case (j)
                    0: rom[2]=0;
                    1: rom[2]='h0f;
                    2: rom[2]='h80;
                    3: rom[2]='hff;
                endcase
                rom[3]=i<8 ? 'h58+i : 'h60+i; rom[4]='hb1;
                start();
                expect_call(9,1,0);
                do step(); while (!(ev[9] && rgm==rom[3]));
                result=~dut.acc; flags={dut.w1,dut.w2};
                if ($isunknown(result) || $isunknown(flags)) $fatal(1,"undefined K result");
                if (i<8) expect_call(9,1,result);
                do step(); while (!boundary);
                if (dut.ao_n!==8'hf6 || flags!=={dut.w1,dut.w2} ||
                    dut.acc!==(i<8 ? 8'hff : ~result) || calls!==(i<8 ? 2 : 1))
                    $fatal(1,"K writeback op %h A %h",rom[3],rom[2]);
                if (i<8) begin
                    expect_call(9,0,0);
                    finish_read(result);
                end
            end
        end
    endtask
    task indirect;
        begin
            // The first pointer has never been initialized.
            rom[0]='h3f; rom[1]='hf8;
            start(); expect_call(8,0,0);
            do step(); while (!dut.blocked);
            if (calls!=1 || timeouts || dut.rso!==8'hff || !$isunknown(dut.pins_n[7:0])) $fatal(1,"unknown pointer");
            for (i=0;i<8;i++) begin
                rom[0]='h23; rom[1]=2; rom[2]='h3f; // RSO page 02
                rom[3]='h23; rom[4]='h40+i; rom[5]='hf0+i;
                rom[6]='h23; rom[7]='ha0+i; rom[8]='hf8+i; rom[9]='hb8+i;
                start();
                expect_call(8+i,1,'h40+i);
                expect_call(8+i,0,0);
                expect_call('h240+i,1,'ha0+i);
                expect_call(8+i,0,0);
                expect_call('h240+i,0,0);
                finish_read('ha0+i);
                if (calls!=5 || timeouts) $fatal(1,"indirect call sequence");
            end
            for (j=0;j<2;j++) begin
                start();
                expect_call(15,1,'h47);
                expect_call(15,0,0);
                if (j) expect_call('h247,1,'ha7);
                cancel();
            end
        end
    endtask
    task group_b;
        begin
            for (i=0;i<16;i++) begin
                rom[0]='h23; rom[1]='h90+i; rom[2]='hc0+i; rom[3]='h80+i;
                start(); expect_call(i,1,'h90+i);
                expect_call(i,0,0); finish_read('h90+i);
                if (calls!=2 || timeouts) $fatal(1,"B group calls");
            end
        end
    endtask
    task timeout;
        begin
            // Save a sentinel at 0000. A missing store to 1000 must not wrap.
            rom[0]='h23; rom[1]='h56; rom[2]='hc0;
            rom[3]='h23; rom[4]='h10; rom[5]='h3f; rom[6]='hf0;
            rom[7]='h23; rom[8]='h37; rom[9]='hf8; rom[10]='hb8;
            rom[11]='h21; rom[12]=0; rom[13]='h80;
            start();
            expect_call(0,1,'h56); expect_call(8,1,0); expect_call(8,0,0);
            do step(); while (!(ev[11] && dut.period==1));
            if (dut.pins_n!==16'hefff || dut.blocked!==!ALLOW) $fatal(1,"nonlocal address");
            if (ALLOW) begin
                step();
                if (!dut.timed_out) $fatal(1,"missing write timeout");
                expect_call(8,0,0);
                do step(); while (!dut.timed_out);
                if (dut.rio!==8'hff || !dut.read_wait) $fatal(1,"floating read");
                expect_call(0,0,0); finish_read('h56);
                if (timeouts!=2 || calls!=5) $fatal(1,"timeout count");
            end else begin
                repeat(3) begin commit=1; #3; commit=0; #3; end
                if (!dut.blocked || dut.pending || dut.timed_out) $fatal(1,"timeout disabled");
            end
        end
    endtask
    initial begin
        #2;
        if ($test$plusargs("writeback")) writeback();
        else if ($test$plusargs("indirect")) indirect();
        else if ($test$plusargs("group-b")) group_b();
        else if ($test$plusargs("timeout")) timeout();
        else $fatal(1,"select a test");
        $display("PASS startup control trial");
    end
endmodule
