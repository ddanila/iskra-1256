module decimal_monitor(input clk,clear,start,ready,sub,input [7:0] control,data,input [15:0] strobes);
    wire busy,call,write,low,high,flag,finish,invalid,service,c225;
    wire [4:0] address;
    wire [7:0] result;
    reg pending=0,waited=0;
    wire answered=pending && ready;
    initial assume(clear);
    always @(posedge clk) begin
        if(clear || answered) pending<=0;
        else if(call) pending<=1;
        if(clear || (start && !busy)) waited<=0;
        else if(pending && !ready) waited<=1;
        if(!clear && answered && !write) assume(data[7:4]<10 && data[3:0]<10);
        single_store: cover(!clear && finish && waited && address==0);
        eight_stores: cover(!clear && finish && waited && address==7);
    end
    decimal_transfer #(.TIMED(1)) dut(clk,clear,start && !busy,sub,control,pending,answered,
        data,busy,call,write,low,high,flag,finish,invalid,address,result,strobes,service,c225,2'b00);
endmodule

// The long completion witnesses use a deterministic memory environment.
// The safety harness above leaves requests, delays and strobes symbolic.
module scheduled_decimal(input clk);
    (* anyconst *) reg single;
    reg [6:0] step=0;
    always @(posedge clk) step<=step+1;
    decimal_monitor trace(clk,step==0,step==1,step!=4,1'b0,
                          single ? 8'd7 : 8'd0,8'b0,16'h3510);
endmodule
