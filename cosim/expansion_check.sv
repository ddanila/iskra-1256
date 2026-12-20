// Drive the resolved П2 port just before the transaction capture.
module expansion_check;
    reg commit=0,clear=0,ready=0,wr;
    reg [15:0] addr;
    reg [7:0] value;
    reg [1:0] field;
    machine_core #(.LOCAL_BYTE(1),.EMPTY_EXPANSION(1),.EXPANSION(1)) dut(
        .clk(1'b0),.commit(commit),.clear(clear),.ready(ready),.reset_key(1'b0),
        .x30_low(1'b0),.data(8'h00),.pin14(4'he),.carry225(1'bx),.read_mode(2'b10),
        .io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),.io_status(4'b0),
        .io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1));
    machine_core #(.LOCAL_BYTE(1),.EMPTY_EXPANSION(1)) small_board(
        .clk(1'b0),.commit(1'b0),.clear(clear),.ready(ready),.reset_key(1'b0),
        .x30_low(1'b0),.data(8'h00),.pin14(4'he),.carry225(1'bx),.read_mode(2'b10),
        .io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),.io_status(4'b0),
        .io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1));
    wire [15:0] pins=~addr;
    integer i;
    reg request;
    task pulse;
        begin #1; commit=1; #2; commit=0; #2; end
    endtask
    task reset_bus;
        begin clear=1; #2; clear=0; #2; end
    endtask
    task transfer(input [15:0] a,input write,input [1:0] part,input [7:0] data);
        begin
            reset_bus();
            addr=a; wr=write; field=part; value=data; request=1; ready=0;
            pulse(); request=0;
            addr=~a; value=~data;
            repeat(3) pulse();
            if({dut.extra_pending,dut.base_pending,dut.answered}!=={a[12],~a[12],1'b0})
                $fatal(1,"stall %h",a);
            ready=1; pulse();
            if(!dut.answered || (!write && dut.response[7:0]!==data))
                $fatal(1,"response %h got %h expected %h",a,dut.response,data);
            pulse(); pulse();
            if(dut.pending || dut.answered) $fatal(1,"release");
        end
    endtask
    initial begin
        force dut.pins_n=pins; force small_board.pins_n=pins;
        force dut.write=wr; force small_board.write=wr;
        force dut.access_wait=request; force small_board.access_wait=request;
        force dut.part=field; force dut.store_byte=value;
        reset_bus(); wr=0; request=1;
        for(i=0;i<65536;i++) begin
            addr=i; #1;
            if({dut.start_call,dut.timeout,small_board.start_call,small_board.timeout}
               !=={i<8192,i>=8192,i<4096,i>=4096}) $fatal(1,"decode %h",addr);
        end
        for(i=0;i<=16;i++) begin
            addr=0; wr=0; if(i==16) wr=1'bx; else addr[i]=1'bx; #1;
            if({dut.start_call,dut.timeout,dut.blocked}!==3'b001) $fatal(1,"X %d",i);
        end
        transfer('h0000,1,0,'h56); transfer('h0fff,1,0,'h78);
        transfer('h1000,1,0,'h12); transfer('h1fff,1,0,'h34);
        transfer('h1000,1,1,'h0a); transfer('h1fff,1,2,'hb0);
        addr='h1000; request=1; value='hff; ready=0; pulse(); reset_bus();
        if(dut.pending || dut.answered) $fatal(1,"reset");
        transfer('h1000,0,0,'h1a); transfer('h1fff,0,0,'hb4);
        transfer('h0000,0,0,'h56); transfer('h0fff,0,0,'h78);
        $display("PASS expansion decode, X, stalls, cancellation, nibble writes and isolation");
    end
endmodule
