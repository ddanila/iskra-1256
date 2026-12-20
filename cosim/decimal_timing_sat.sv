// Arbitrary strobes and arbitrary wait lengths. Model a single outstanding
// П2 transaction. Constrain its data to valid packed decimal zero.
module decimal_timing_sat(input clk,clear,start,ready,subtract,input [7:0] control,
                          input [15:0] strobe,output bad);
    reg pending=0,answered=0;
    wire busy,call,write,low,high,flag,finish,invalid,service,carry;
    wire [4:0] address;
    wire [7:0] result;
    decimal_transfer #(.TIMED(1)) transfer(clk,clear,start,subtract,control,
        pending,answered,8'h00,busy,call,write,low,high,flag,finish,invalid,address,result,
        strobe,service,carry);
    reg waiting=0;
    reg [5:0] held;
    always @(posedge clk) begin
        waiting<=!clear && pending && !answered && !ready;
        held<={write,address};
        if(clear || answered) begin pending<=0; answered<=0; end
        else if(pending) answered<=ready;
        else pending<=call;
    end
    assign bad=(!clear && ((service && (!busy || low || high)) ||
        (waiting && (!pending || !call || held!={write,address})) ||
        (call && (!service || answered)) || (finish && !carry) ||
        (low && !strobe[10]) || (high && !strobe[12]) ||
        (write && address>=8) || (pending && !service)));
endmodule
