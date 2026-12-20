// Arbitrary strobes and arbitrary wait lengths. Model a single outstanding
// П2 transaction. Constrain its data to valid packed decimal zero.
module decimal_timing_sat(input clk,clear,start,ready,subtract,input [7:0] control,
                          input [15:0] strobe,output bad,second);
    reg pending=0,answered=0;
    wire busy,call,write,low,high,flag,finish,invalid,service,carry;
    wire [4:0] address;
    wire [7:0] result;
    decimal_transfer #(.TIMED(1)) transfer(clk,clear,start && !busy,subtract,control,
        pending,answered,8'h00,busy,call,write,low,high,flag,finish,invalid,address,result,
        strobe,service,carry,2'b00);
    reg waiting=0;
    reg [5:0] held;
    always @(posedge clk) begin
        waiting<=!clear && pending && !answered && !ready;
        held<={write,address};
        if(clear || answered) begin pending<=0; answered<=0; end
        else if(pending) answered<=ready;
        else pending<=call;
    end
    // Separate transaction scoreboard. A request can stall indefinitely.
    // Only an acknowledged store advances the pair of addresses.
    reg minus,incoming;
    reg [2:0] stage;
    reg [4:0] src;
    reg [2:0] dst;
    always @(posedge clk) begin
        if(clear) stage<=0;
        else if(start && !busy && !invalid) begin
            minus<=subtract;
            incoming<=control[7];
            stage<=1;
            src<=(control[3] ? 8 : 16)+control[2:0];
            dst<=0;
        end else if(busy) begin
            if(low || high) stage<=stage+1;
            if(pending && answered) begin
                if(write) begin
                    stage<=src[2:0]==7 ? 0 : 1;
                    src<=src+1;
                    dst<=dst+1;
                end else stage<=stage+1;
            end
        end
    end
    wire order_error=(busy!=(stage!=0)) || (low && stage!=3) || (high && stage!=4) ||
        (write!=(stage==5)) || (call && stage!=1 && stage!=2 && stage!=5) ||
        (busy && address!=(stage==1 ? src : {2'b0,dst})) ||
        (finish!=(stage==5 && answered && src[2:0]==7));
    // With zero inputs an initial borrow propagates through every digit.
    wire [7:0] data=minus && incoming ? 8'h99 : incoming && dst==0 ? 8'h01 : 8'h00;
    wire value_error=(write && (result!=data || carry!=(src[2:0]==7))) ||
                     ((low || high) && flag!=(minus && !incoming));
    assign second=!clear && finish && dst==1;
    assign bad=(!clear && (value_error || order_error || (service && (!busy || low || high)) ||
        (waiting && (!pending || !call || held!={write,address})) ||
        (call && (!service || answered)) || (finish && !carry) ||
        (low && !strobe[10]) || (high && !strobe[12]) ||
        (write && address>=8) || (pending && !service)));
endmodule
