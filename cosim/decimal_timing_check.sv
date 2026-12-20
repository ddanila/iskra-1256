// Power the real chip lanes with zeros. An initial carry generates 01
// for addition, or a chain of 99s for subtraction.
module decimal_timing_check;
    reg clk=0,clear=0,commit=0,ready=1,init=0;
    reg [7:0] op;
    wire hold_cpu;
    machine_core #(.DECIMAL(1),.DECIMAL_TIMING(1),.WRITEBACK(1),.LOCAL_BYTE(1)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(op),.pin14(4'he),.ready(ready),.io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),
        .io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1),.carry225(1'bx),
        .hold_cpu(hold_cpu),.read_mode(2'b10));
    for(genvar b=0;b<16;b++) begin
        integer x;
        always @(posedge init)
            for(x=0;x<12;x++) dut.ram.array.banks[0].lanes[b].chip.bits[x]=0;
    end
    task pulse;
        begin commit=1; #2; commit=0; #2; end
    endtask
    integer j,offset,edges,services,pass,base,accesses;
    wire [3:0] tc={dut.period,dut.phase};
    reg [7:0] expected;
    reg advance=0;
    wire [1:0] period;
    wire [3:0] tick;
    wire held,carry,terminal,alternate;
    decimal_projection refclock(advance,clear,offset[2:0],period,tick,held,carry,terminal,alternate);
    task check_phase;
        begin
            if(tc!=={period,tick[3:2]} || dut.f0!==(tick[1:0]==2) ||
               held!==dut.net234 || carry!==dut.dec_carry)
                $fatal(1,"edge %d tick %d period %d tc %h 234 %b/%b 225 %b/%b",
                       edges,tick,period,tc,held,dut.net234,carry,dut.dec_carry);
        end
    endtask
    initial begin
        if($test$plusargs("wave")) begin
            $dumpfile("build/trainer-rtl/decimal.vcd");
            $dumpvars(0,clk,commit,ready,hold_cpu,tc,tick,offset,terminal,alternate,
                      dut.dec_carry,dut.net234,dut.dec_low,dut.dec_high,dut.w1,dut.w2,
                      dut.pending,dut.answered,dut.dec_address,dut.dec_write,dut.dec_result);
        end
        for(j=0;j<4;j++) for(base=8;base<=16;base+=8) for(offset=0;offset<8;offset++) begin
            op=8'h35+8*j[1]+j[0];
            init=1; clear=1; clk=0; #3; init=0; clear=0;
            dut.acc=~(8'h80 | (base==8 ? 8 : 0) | offset);
            edges=0; services=0; pass=0; accesses=0; #3;
            do begin
                if(!hold_cpu) begin advance=1; clk=~clk; edges++; end
                else services++;
                #3;
                advance=0;
                check_phase();
                if(dut.dec_low!==(period==2 && tick==10) ||
                   dut.dec_high!==(period==3 && tick==2)) $fatal(1,"digit strobe");
                if(period==3 && tick==2 && (offset+pass==0 || offset+pass==7) &&
                   terminal===alternate) $fatal(1,"ambiguous polarity");
                if(dut.blocked || edges>300 || services>72)
                    $fatal(1,"phase %h op %h offset %d edges %d services %d",tc,op,offset,edges,services);
                if(dut.pending && !dut.answered) begin
                    ready=0; #1; repeat(2) begin pulse(); check_phase(); end
                    if(!hold_cpu || dut.answered || !dut.pending) $fatal(1,"stall");
                    ready=1; #1;
                    case(accesses%3)
                        0: if(tc!==4 || dut.dec_address!==base+offset+pass || dut.dec_write) $fatal(1,"source");
                        1: if(tc!==8 || dut.dec_address!==pass || dut.dec_write) $fatal(1,"destination");
                        2: begin
                            expected=j[0] ? 8'h99 : pass==0;
                            if(tc!==13 || dut.dec_address!==pass || !dut.dec_write ||
                               dut.dec_result!==expected || dut.net234!==1 ||
                               dut.dec_carry!==(pass+offset==7)) $fatal(1,"write %h expected %h",dut.dec_result,expected);
                            pass++;
                        end
                    endcase
                    accesses++;
                end
                pulse();
                if(period==2 && tick==10 && dut.w1!==0) $fatal(1,"W1 commit");
                if(period==3 && tick==2 && ({dut.w1,dut.w2}!==0 || dut.dec_carry!==terminal))
                    $fatal(1,"W2 or carry commit");
            end while(!dut.edge_events[23]);
            if(edges!=12+36*(8-offset) || services!=9*(8-offset) || accesses!=3*(8-offset) ||
               dut.net234!==0 || dut.dec_busy || {dut.w1,dut.w2}!==0)
                $fatal(1,"op %h offset %d edges %d services %d W %b%b",op,offset,edges,services,dut.w1,dut.w2);
        end
        // Abort a stalled request before its first answer. A fresh
        // capture must reject even a bad final source digit immediately.
        clear=1; clk=0; init=1; #3; clear=0; init=0; ready=0;
        dut.acc=8'hff; #2;
        repeat(15) begin
            if(!hold_cpu) clk=~clk;
            #3; pulse();
        end
        if(!dut.pending || dut.answered) $fatal(1,"no pending source");
        clear=1; clk=0; #3;
        if(dut.pending || dut.dec_busy || dut.dec_service) $fatal(1,"reset");
        clear=0; dut.acc=8'hff;
        dut.ram.array.banks[0].lanes[15].chip.bits[11]=1;
        dut.ram.array.banks[0].lanes[13].chip.bits[11]=1;
        dut.ram.array.banks[0].lanes[12].chip.bits[11]=1;
        #3; clk=1; #3;
        if(dut.decimal_guard!==1 || dut.pending || dut.dec_busy) $fatal(1,"late invalid source");
        $display("PASS decimal periods, carry 225, latch 234, stalls, stores and flags");
    end
endmodule
