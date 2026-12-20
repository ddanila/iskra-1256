// Device-level scenarios through the same shared bus as the CPU.
module peripheral_check;
    reg commit=0,clear=0,ready=1,absent=0;
    reg [7:0] device,command,value;
    wire answer;
    wire [3:0] status;
    wire [7:0] data,mask;
    boot_devices dut(.commit(commit),.clear(clear),.contact(1'b0),.sw(7'd0),.down(1'b0),
        .pending(1'b1),.ready(ready),.absent(absent),.device(device),.command(command),
        .out_byte(value),.answered(answer),.status(status),.data(data),.mask(mask),
        .read_index(10'd0),.scan(4'd0),.dot_clk(1'b0),.load(1'b0));
    integer accepted=0;
    always @(posedge commit) if(dut.accepted) accepted++;
    task cycle(input [7:0] cmd,outgoing,input [3:0] expected,input [7:0] payload);
        begin
            command=cmd; value=outgoing; #1;
            if({answer,status,data}!=={!absent,expected,payload} ||
               mask!==((!absent && device==8) ? 8'hff : 8'h00))
                $fatal(1,"device %h cmd %h status %h data %h",device,cmd,status,data);
            commit=1; #1; commit=0; #1;
        end
    endtask
    initial begin
        #1; clear=1; #1; clear=0;
        if($test$plusargs("daro")) begin
            device=12; cycle(0,12,2,0); cycle(1,0,1,0);
            ready=0; repeat(3) cycle(4,0,1,0);
            ready=1; cycle(4,0,1,0); cycle(4,0,2,0);
            cycle(8,65,1,0); cycle(9,66,1,0);
            device=5; cycle(0,5,2,0); cycle(4,0,2,0);
            device=12; cycle(0,12,2,0); cycle(4,0,1,0); cycle(4,0,2,0);
            absent=1; cycle(10,67,0,0); absent=0;
            ready=0; repeat(3) cycle(10,67,1,0);
            ready=1; cycle(10,67,1,0);
            if(accepted!==2) $fatal(1,"printer duplicate or lost byte");
            $display("PASS printer stalls, select, busy and absence");
        end else begin
            device=8; cycle(0,8,2,0); cycle(11,4,2,0); cycle(8,8'ha5,1,0);
            ready=0; repeat(2) cycle(4,0,1,0);
            ready=1; cycle(4,0,1,0); cycle(4,0,2,0); cycle(4,0,2,0);
            if(dut.transport.length!==1) $fatal(1,"duplicate write");
            cycle(11,15,2,0); cycle(15,0,2,9); cycle(15,0,2,3);
            cycle(11,12,2,0); cycle(12,0,1,0); cycle(4,0,1,0); cycle(4,0,2,0);
            if(dut.transport.position!==0) $fatal(1,"separator consumed data");
            cycle(13,0,1,0); cycle(4,0,1,0); cycle(4,0,2,8'ha5);
            if(dut.transport.position!==1) $fatal(1,"playback position");
            $display("PASS cassette stalls, rewind, separator and byte");
        end
    end
endmodule
