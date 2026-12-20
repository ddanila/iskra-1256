// Feed only initial conditions and a sparse ROM. Never seed from another CPU.
module quorum_flow;
    reg clk=0, clear=0, commit=0, x30, key;
    reg [7:0] rom[0:16383];
    integer image_id=0, owner[0:16383];
    wire [14:0] address;
    wire [7:0] data,rgm;
    wire [3:0] sp;
    wire usp;
    wire [23:0] edges;
    assign #1 data=rom[address[13:0]];
    machine_core #(.WRITEBACK(1),.INDEXED_ROM(1)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(key),.x30_low(x30),
        .data(data),.pin14(4'hf),.address(address),.rgm(rgm),.sp(sp),.usp(usp),
        .ready(1'b0),.carry225(1'b0),.read_mode(2'b0),.rom_valid(1'b1),
        .io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),.io_status(4'b0),
        .io_data(8'b0),.io_mask(8'b0),.edge_events(edges));
    integer fd, n, steps, i, j, a, b, tick, count, warm;
    reg [13:0] pc, reads[0:2];
    reg [7:0] acc;
    reg bank,w1,w2,stop;
    reg [1023:0] path;
    // Prior to commit, compare the live reader bus with an independent
    // page-local address. saved_ap already includes the opcode increment.
    reg [7:0] entry_acc;
    reg [13:0] entry_pc;
    always @(posedge commit) begin
        if (dut.gate) begin
            entry_acc=~dut.acc;
            entry_pc=address[13:0];
        end
        if (dut.operand && dut.pk)
            assert(address[13:0]==={entry_pc[13:8],entry_pc[7:0]+8'd1})
                else $fatal(1,"dispatch argument");
        if (dut.lookup) begin
            assert(address[13:0]==={entry_pc[13:8],dut.tab ? entry_acc :
                (entry_pc[7:0]+8'd2+entry_acc)}) else $fatal(1,"indexed offset");
            if (dut.tab)
                assert(dut.saved_ap===entry_pc[7:0]+8'd1)
                    else $fatal(1,"table continuation");
        end
    end
    task reset;
        begin
            #1; clear=1; #2; clk=0; #2; clear=0; #3;
            if ({sp,dut.written,usp}!==0) $fatal(1,"reset");
        end
    endtask
    task step;
        begin
            tick=0; count=0; stop=0;
            while (!stop && (tick==0 || !edges[23])) begin
                if (dut.missing_stack) stop=1;
                else begin
                    clk=~clk; #2;
                    if (dut.gate || dut.operand || dut.lookup) begin
                        if (count>=3 || owner[address[13:0]]!==image_id || address[14]!==x30 || ^data===1'bx) $fatal(1,"unexpected fetch at %h",address);
                        reads[count]=address[13:0];
                        count=count+1;
                    end
                    commit=1; #3; commit=0; #2;
                    tick=tick+1;
                    if (tick>48) $fatal(1,"no retirement");
                end
            end
            if (address[14]!==x30 || (!stop && edges[23]!==1)) $fatal(1,"reader or retirement");
            $write("%h %h %h %h %h %h %h %h %h %h",stop,rgm,address[13:0],usp,~dut.acc,
                   dut.w1,dut.w2,sp,dut.written,count);
            for (j=0;j<count;j=j+1) $write(" %h",reads[j]);
            for (j=0;j<16;j=j+1) if (dut.written[j])
                $write(" %h",{dut.seq.d18_19[j],dut.seq.d20_21[j]});
            $display("");
        end
    endtask
    initial begin
        if (!$value$plusargs("file=%s",path)) $fatal(1,"missing file");
        fd=$fopen(path,"r");
        while ($fscanf(fd,"%h %h %h %h %h %h %h %h %h",pc,bank,acc,w1,w2,x30,n,steps,warm)==9) begin
            image_id=image_id+1;
            for (i=0;i<n;i=i+1) begin
                if ($fscanf(fd,"%h %h",a,b)!=2) $fatal(1,"short image");
                rom[a]=b;
                owner[a]=image_id;
            end
            key=0; reset();
            dut.seq.page_n=~pc[13:8];
            dut.seq.counter.d11.q=pc[3:0];
            dut.seq.counter.d12.q=pc[7:4];
            dut.seq.usp=bank;
            dut.acc=~acc;
            dut.service_flags=1;
            dut.service_w1=w1;
            dut.service_w2=w2;
            #4;
            for (i=0;i<steps;i=i+1) step();
            if (warm) begin
                key=1; reset();
                step();
                if (!stop) $fatal(1,"warm return");
            end
        end
    end
endmodule
