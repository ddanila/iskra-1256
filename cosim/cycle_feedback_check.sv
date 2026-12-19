// Feed a constant arithmetic opcode at the ROM port. Only the carry
// schedule is supplied externally. The machine generates its own phases.
module cycle_feedback_check;
    reg clk=0,clear=0,commit=0,carry;
    reg [7:0] op;
    machine_core #(.CYCLE_FEEDBACK(1)) dut(
        .clk(clk),.clear(clear),.commit(commit),.reset_key(1'b0),.x30_low(1'b0),
        .data(op),.pin14(4'hx),.ready(1'b0),.io_ready(1'b0),.io_answer(1'b0),.key_request(1'b0),
        .io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.rom_valid(1'b1),.carry225(carry),.read_mode(2'b00));
    machine baseline(clk,clear,commit,1'b0,1'b0,op,4'hx,,,,,,);
    integer i,j,offset,passes;
    wire [3:0] tc={dut.period,dut.phase};
    initial begin
        for(j=0;j<4;j++) for(offset=0;offset<8;offset++) begin
            op=8'h35+8*j[1]+j[0];
            passes=offset;
            clear=1; #2; clear=0;
            i=0;
            do begin
                carry=passes==7; #1;
                if (!clk && dut.q1 && dut.q2 && tc==13) passes=passes+1;
                clk=~clk; #2; commit=1; #2; commit=0; #1;
                i=i+1;
                if (baseline.core.net234!==1'bx || ^tc===1'bx || i>300)
                    $fatal(1,"feedback %h offset %d edge %d phase %h",op,offset,i,tc);
            end while (i%12!=0 || tc!=0);
            if (i!=12*(1+3*(8-offset)) || passes!=8 || dut.net234!==0)
                $fatal(1,"return %h offset %d edge %d passes %d",op,offset,i,passes);
        end
        $display("PASS arithmetic cycle feedback and strict net 234");
    end
endmodule
