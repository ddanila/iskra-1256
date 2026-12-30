module slot_live #(parameter CHECK_CARD=0, FIRMWARE="p7");
    reg clk=0,clear=0,commit=0,sample=0;
    wire [14:0] pc;
    wire [7:0] dev,cmd,out_byte,rgm;
    wire hold_cpu,io_pending,armed,key_request,key_ready,answered;
    wire [23:0] ev;
    reg [7:0] boot[0:8191],tape[0:8447],stock[0:16383],valid[0:16383];
    reg [7:0] code[0:8191],expected[0:511],palette[0:32];
    wire [12:0] index;
    wire [7:0] value;
    wire store,firmware,readback,selected;
    reg call_n=1,board_clk=0;
    wire [7:0] board_data_n;
    wire board_reply_n;
    reg [7:0] held;
    if(CHECK_CARD) begin: matched
        p7_card #(.FIRMWARE(FIRMWARE)) board(board_clk,clear,call_n,~pc,board_data_n,board_reply_n);
    end
    task cycles(input integer count);
        repeat(count) begin board_clk=1; #1; board_clk=0; #1; end
    endtask
    p7_slot slot(sample,clear,call_n,~pc,index,value,store,firmware,readback,selected);
    integer writes=0,reads=0,retired=0,pos=0,zone=0,calls=0,steps=0;
    integer i,j,k,keys=0,fd,stop,halt,limit,bytecount;
    integer clocks=0,load_clocks=0;
    reg started=0,contact=0,down=0;
    reg [6:0] sw;
    reg [9:0] screen;
    reg [3:0] scan;
    wire [4:0] dots;
    wire [6:0] glyph;
    wire [7:0] reply,mask;
    wire [3:0] status;
    wire drive=dev==8 && !firmware;
    boot_devices devices(.commit(commit),.clear(clear),.contact(contact),.sw(sw),.down(down),
        .pending(io_pending),.ready(1'b1),.absent(1'b0),.device(dev),.command(cmd),.out_byte(out_byte),
        .answered(answered),.status(status),.data(reply),.mask(mask),.armed(armed),.request(key_request),
        .key_ready(key_ready),.read_index(screen),.scan(scan),.dot_clk(1'b0),.load(1'b0),.dots(dots),.glyph(glyph));
    reg [7:0] response;
    wire [7:0] data;
    assign #1 data=CHECK_CARD ? held : firmware ? stock[pc[13:0]] :
        pc[13:7]==7'h0f ? response : pc[13] ? code[pc[12:0]] : boot[pc[12:0]];
    machine_core #(.SUBTRACT(1),.FIELDS(1),.READ_W(1),.ARITHMETIC_C4(1),.DECIMAL(1),
        .INDEXED_ROM(1),.PERIPHERAL(1),.WRITEBACK(1),.LOCAL_BYTE(1),.RELEASED_HIGH(1),
        .EMPTY_EXPANSION(1),.GROUP_K(1),.PIN15(6'h3f),.PIN13(4'hd)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(data),.pin14(4'he),.address(pc),.rgm(rgm),.ready(1'b1),
        .io_ready(1'b1),.io_answer(drive || answered),.key_request(key_request),
        .io_pending(io_pending),.io_device(dev),.io_command(cmd),.io_output(out_byte),
        .edge_events(ev),.io_status(drive ? (empty && cmd!=0 ? 4'd1 : 4'd2) : status),.io_data(drive ? tape[pos] : reply),
        .io_mask(drive ? (cmd==13 ? 8'hff : 8'h00) : mask),
        .rom_valid(1'b1),.carry225(1'bx),.read_mode(2'd2),.hold_cpu(hold_cpu));

    task press(input [6:0] n);
        begin
            sw=n; down=1; #1; contact=1; #1; contact=0; #1;
            down=0; #1; contact=1; #1; contact=0; #1;
        end
    endtask
    task frame;
        reg [11:0] a;
        reg [10:0] xy;
        reg [7:0] count;
        begin
`ifdef ISKRA_PACKED
            for(i=0;i<512;i=i+1) begin
                a=i+256;
                xy={a[11:9],a[6],a[7],a[8],a[5:1]};
                for(j=0;j<8;j=j+1) count[j]=dut.ram.array.words[xy][8*a[0]+7-j];
                if(count!==expected[i]) $fatal(1,"pixel %d %d %d",i,count,expected[i]);
            end
`endif
            fd=$fopen("build/slot/raster.txt","w");
            for(i=0;i<1024;i=i+1) begin
                screen=i[9:0]; #1;
                if(glyph!==palette[expected[i/2]]) $fatal(1,"glyph %d %h",i,glyph);
                $fwrite(fd,"%02h",glyph);
                for(j=0;j<16;j=j+1) begin
                    scan=j[3:0]; #1;
                    $fwrite(fd," %02h",dots);
                end
                $fdisplay(fd,"");
            end
            $fclose(fd);
            $display("PASS CRT %0d steps %0d retired %0d calls",steps,retired,calls);
        end
    endtask
    string file;
    // Contacts that make the firmware show a 5, up to one that is not there.
    reg [7:0] keys_in[0:31];
    // The drive answers, but has no zone to read.
    wire empty=file=="empty";
    reg got_five=0;
    reg [14:0] last;
    initial begin
        if(!$value$plusargs("file=%s",file)) file="grid";
        if(!$value$plusargs("stop=%h",stop)) stop=65535;
        if(!$value$plusargs("halt=%h",halt)) $fatal(1,"no halt");
        if(!$value$plusargs("limit=%d",limit)) limit=300000000;
        $readmemh("build/slot/monitor.hex",boot);
        if(!empty) $readmemh({"build/slot/",file,".hex"},tape);
        $readmemh("build/slot/expected.hex",expected);
        $readmemh("build/slot/palette.hex",palette);
        $readmemh({"build/slot/",FIRMWARE,".hex"},stock);
        $readmemh({"build/slot/",FIRMWARE,"-valid.hex"},valid);
        for(i=0;i<32;i=i+1) keys_in[i]=255;
        $readmemh({"build/slot/",FIRMWARE,"-keys.hex"},keys_in);
        #2; clear=1; #3; clear=0; #3;
        if(file=="calls") for(i=1664;i<1792;i=i+1) boot[i]=8'h3b;
        repeat(limit) begin
            if(!hold_cpu) begin
                // One candidate connector request at the t3/t1 boundary.
                if(!clk && !dut.q1 && !dut.q2 && dut.phase==0) begin
                    call_n=!dut.request; #1;
                    response=readback ? code[index] : 0;
                    if(readback) reads=reads+1;
                    if(store) begin code[index]=value; writes=writes+1; end
                    if($test$plusargs("trace") && pc[13:8]==7 && calls<18000)
                        $display("call %h req %b store %b state %d byte %h",pc,dut.request,store,slot.state,value);
                    if(CHECK_CARD && !call_n) begin
                        cycles(6);
                        if(board_reply_n!==0) $fatal(1,"no board reply at %h",pc);
                        held=~board_data_n;
                    end
                    if(file=="calls" && !call_n && pc[13:7]==13) $display("EXEC %h",pc);
                    sample=1; #1; sample=0; #1; if(!call_n) calls=calls+1; call_n=1;
                    if(CHECK_CARD) cycles(3);
                end
                clk=~clk; clocks=clocks+1;
            end
            #3;
            if(dut.rom_access) begin
                if(pc[14] || (firmware && valid[pc[13:0]]===0) ||
                    ^data===1'bx) $fatal(1,"unavailable fetch %h from %h",pc,last);
            end
            if(dut.gate) begin
                last=pc;
                if(!started && pc==15'h2000) begin
                    started=1; load_clocks=clocks;
                    bytecount=tape[9]*256;
                    if(writes!=bytecount || reads!=writes || pos!=bytecount+256 || slot.state!=0)
                        $fatal(1,"load count %d %d %d",writes,reads,pos);
                    for(k=0;k<bytecount;k=k+1)
                        if(code[k]!==tape[k+256]) $fatal(1,"load mismatch %d",k);
                    $display("PASS loaded %0d bytes in %0d instructions %0d steps %0d calls",writes,retired,steps,calls);
                    $fflush();
                end
                if(!firmware && pc==halt && pc!=stop) $fatal(1,"loader rejected");
                if(pc==stop) begin
                    if(file=="patch" && (code[8191]!==42 || writes!=257 || slot.state!=0 || reads!=257))
                        $fatal(1,"guest patch");
                    if(file=="self" && (code[63]!==42 || writes!=257 || ~dut.acc!==8'd42))
                        $fatal(1,"failed to execute patched byte");
                    if(file=="bad" && (started || slot.state!=0)) $fatal(1,"bad cassette accepted");
                    $display("STOP %h writes %0d state %d",pc,writes,slot.state);
                    $finish;
                end
            end
            if(io_pending && drive) case(cmd)
                0: ;
                12: if(!empty) begin if(zone>=33 || pos!=zone*256) $fatal(1,"zone"); zone=zone+1; end
                13: if(pos>=zone*256) $fatal(1,"overrun");
                default: $fatal(1,"command %h",cmd);
            endcase
            if(io_pending && firmware && $test$plusargs("trace")) $display("io %h %h %h %h %b",last,dev,cmd,status,armed);
            if(io_pending && firmware && dev==5 && cmd==9) begin
                $display("CRT %02h",out_byte);
                if(keys_in[keys]==255 && out_byte==8'h35) got_five=1;
            end
            if(armed && ((io_pending && dev==1 && cmd==4) ||
                (firmware && FIRMWARE=="p7" && dut.gate && data==8'h28 && (pc==15'h183a || pc==15'h02ba)))) begin
                if(!firmware) begin
                    if(file=="grid") begin
                        frame();
                        $display("HALF_CLOCKS %0d %0d",load_clocks,clocks-load_clocks);
                    end
                    press(82);
                end else begin
                    $display("stock poll %h",last);
                    if(FIRMWARE=="p7" && keys==0 && last!=15'h183a) $fatal(1,"stock entry %h",last);
                    if(keys_in[keys]==255) begin if(!got_five || (FIRMWARE=="p7" && last!=15'h183a)) $fatal(1,"wrong calculator result"); $display("PASS firmware calculator"); $finish; end
                    else begin press(keys_in[keys]+1); keys=keys+1; end
                end
            end
            if(io_pending && drive && cmd==13) begin commit=1; #2; pos=pos+1; end
            else begin commit=1; #2; end
            commit=0; #3;
            if(ev[23] && retired<42 && $test$plusargs("trace")) $display("R %h -> %h A %h dev %h pos %d",last,pc,~dut.acc,dev,pos);
            if(ev[23]) retired=retired+1;
            steps=steps+1;
            if(steps%10000000==0) begin $display("step %d %h",steps,pc); $fflush(); end
        end
        $fatal(1,"stalled %h %h pos %d retired %d writes %d",pc,rgm,pos,retired,writes);
    end
endmodule
