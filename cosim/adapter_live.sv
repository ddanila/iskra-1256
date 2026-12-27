// Service commits leave the processor clock stationary. PS time below is
// the independent nominal oscillator, not the settling delays of this bench.
module adapter_live #(parameter SHADOW=1);
    reg clk=0,clear=0,commit=0;
    wire [14:0] pc;
    wire [7:0] dev,cmd,rgm;
    wire hold_cpu,io_pending;
    wire [23:0] ev;
    reg [7:0] boot[0:255],tape[0:511];
    integer pos=0,zone=0,writes=0,reads=0,waits=0;
    integer done,miss,reply_ps,release_ps,data_ps,fd,age=0,tail_ps=0;
    wire [7:0] code;
    wire mapped;
    // One additional RAM service step per transaction. Keep the CPU stopped.
    reg ram_ready=0;
    always @(posedge commit) ram_ready<=dut.pending && !dut.answered;

    wire [7:0] data=pc[14:8]==0 ? boot[pc[7:0]] :
                    pc[14:8]==7'h20 ? code : 8'hxx;
    machine_core #(.ADAPTER_PAGE(!SHADOW),.SUBTRACT(1),.FIELDS(1),.READ_W(1),
        .ARITHMETIC_C4(1),.INDEXED_ROM(1),.PERIPHERAL(1),.WRITEBACK(1),
        .LOCAL_BYTE(1),.RELEASED_HIGH(1),.EMPTY_EXPANSION(1),.GROUP_K(1),
        .PIN15(6'h3f),.PIN13(4'hd)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(4'he),.address(pc),.rgm(rgm),.ready(ram_ready),
        .io_ready(1'b1),.io_answer(dev==8),.key_request(1'b0),
        .io_pending(io_pending),.io_device(dev),.io_command(cmd),
        .edge_events(ev),.io_status(4'd2),.io_data(tape[pos]),.io_mask(cmd==13 ? 8'hff : 8'h00),
        .rom_valid(1'b1),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu));
    generate if(SHADOW) begin: passive
        adapter_capture #(.PAGE(2)) tap(commit,dut.ram.array.cs_n,dut.ram.array.xy,
            miss && writes==257 ? 4'hf : dut.ram.array.wr_n,
            dut.ram.array.di_n,{4'h2,pc[7:0]},code);
        assign mapped=(pc[14:8]==0 || pc[14:8]==7'h20);
    end else begin
        assign code=dut.external_page.port.instruction;
        assign mapped=!pc[14] && dut.external_page.port.fetch_ack;
    end
    endgenerate
    wire pause_point=!dut.q1 && !dut.q2;
    wire run_clock;
    reg reply_n=1;
    p3_rom_block block_clock(dut.q1,dut.q2,dut.phase,reply_n,1'b0,1'b1,run_clock);
    reg [14:0] last_pc;
    reg [7:0] last_op;
    // Read-only checks after stopping. None of these nets drive the CPU or tap.
    reg [11:0] inspect;
    wire [9:0] xy={inspect[10:9],inspect[6],inspect[7],inspect[8],inspect[5:1]};
    wire [15:0] word_at_xy;
    wire [7:0] mirrored;
    for(genvar b=0;b<16;b=b+1) begin: peek
        assign word_at_xy[b^7]=inspect[11] ?
            dut.ram.array.banks[1].lanes[b].chip.bits[xy] :
            dut.ram.array.banks[0].lanes[b].chip.bits[xy];
    end
    if(SHADOW) assign mirrored=passive.tap.mirror[inspect[7:0]];
    else assign mirrored=dut.external_page.port.card.page[inspect[7:0]];
    integer retired=0,i;
    task snapshot;
        begin
            for(i=0;i<4096;i=i+1) begin
                inspect=i; #1;
                $fdisplay(fd,"M %03h %02h",inspect,inspect[0] ? word_at_xy[15:8] : word_at_xy[7:0]);
                if(i<256) $fdisplay(fd,"P %02h %02h",inspect[7:0],mirrored);
            end
        end
    endtask
    initial begin
        if(!$value$plusargs("done=%h",done) || !$value$plusargs("miss=%d",miss) ||
           !$value$plusargs("reply=%d",reply_ps) || !$value$plusargs("release=%d",release_ps) ||
           !$value$plusargs("valid=%d",data_ps)) $fatal(1,"arguments");
        $readmemh("loader.hex",boot);
        $readmemh("tape.hex",tape);
        fd=$fopen("live.txt","w");
        #3; clear=1; #4; clear=0; #4;
        repeat(550000) begin
            if(!hold_cpu) begin
                if(!clk && pause_point && dut.phase==0) begin
                    if(mapped!==1'b1) $fatal(1,"no program responder %h",pc);
                    age=83333;
                    reply_n=(age<=reply_ps); #1;
                    while(!run_clock) begin
                        age=age+166666; waits=waits+1;
                        reply_n=(age<=reply_ps); #1;
                    end
                    if(age+83333<=data_ps) $fatal(1,"premature reply");
                    tail_ps=release_ps+166666;
                end
                if(!clk && pause_point && dut.phase==2) begin
                    reply_n=tail_ps<=83333; #1;
                    while(!run_clock) begin
                        tail_ps=tail_ps-166666; waits=waits+1;
                        reply_n=tail_ps<=83333; #1;
                    end
                end
                clk=~clk; tail_ps=tail_ps-83333;
            end
            #4;
            if(dut.rom_access && ^data===1'bx) $fatal(1,"unknown fetch %h",pc);
            if(io_pending) begin
                if(dev!==8) $fatal(1,"device %h",dev);
                case(cmd)
                    0: ;
                    12: begin if(zone>1 || pos!=zone*256) $fatal(1,"zone"); zone=zone+1; end
                    13: if(pos>=zone*256) $fatal(1,"overrun");
                    default: $fatal(1,"command %h",cmd);
                endcase
            end
            if(dut.start_call) begin
                if(~dut.pins_n[15:8]==(SHADOW ? 8'h02 : 8'h20)) begin
                    if(dut.write) writes=writes+1;
                    else reads=reads+1;
                end
                if(dut.write) $fdisplay(fd,"w %04h %02h",~dut.pins_n,dut.store_byte);
            end
            if(dut.gate && !hold_cpu) begin
                last_pc=pc; last_op=data;
                if(pc==done) begin
                    if(done>=8192 && (pos!=512 || reads!=256 || writes<256)) $fatal(1,"incomplete load");
                    snapshot();
                    $display("PASS live shadow=%0d bytes=%0d writes=%0d reads=%0d retired=%0d waits=%0d",SHADOW,pos,writes,reads,retired,waits);
                    $finish;
                end
            end
            if(io_pending && cmd==13) begin commit=1; #2; pos=pos+1; end
            else begin commit=1; #2; end
            commit=0; #4;
            if(ev[23]) begin
                retired=retired+1;
                $fdisplay(fd,"R %04h %02h %04h %02h",last_pc,last_op,pc,~dut.acc);
            end
        end
        $fatal(1,"stalled %h %h pos %d retired %d",pc,rgm,pos,retired);
    end
endmodule
