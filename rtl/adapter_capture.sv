// Original K507RU1 board only. Sample the levels at the write aperture.
// The two banks share XY. Physical data and strobes are reversed per byte.
module adapter_capture #(parameter PAGE=-1)(input sample, input [1:0] cs_n, input [9:0] xy,
                       input [3:0] wr_n, input [15:0] di_n,
                       input [11:0] address, output [7:0] observed);
    wire [10:0] word_index={~cs_n[1],xy[9:8],xy[5],xy[6],xy[7],xy[4:0]};
    localparam WIDTH=PAGE<0 ? 12 : 8;
    reg [7:0] mirror[0:(1<<WIDTH)-1];
    assign observed=mirror[address[WIDTH-1:0]];
    always @(posedge sample)
        if(^wr_n===1'bx) $fatal(1,"ambiguous write strobe");
    for(genvar b=0;b<16;b=b+1) begin: lanes
        always @(posedge sample)
            if(!wr_n[b/4]) begin
                if((cs_n!==2'b10 && cs_n!==2'b01) || ^xy===1'bx)
                    $fatal(1,"ambiguous bank or coordinate");
                if(PAGE<0 || word_index[10:7]==PAGE)
                    mirror[{word_index[WIDTH-2:0],b[3]}][7-b%8] <= ~di_n[b];
            end
    end
endmodule

// Optional external page. Latch a request once and keep it through reply.
// The only data storage is the shared page. No data comes from base RAM.
module adapter_port(input commit,clear,call,ready,input [7:0] offset,
                    input wr,input [7:0] data,input [1:0] part,input [14:0] pc,
                    output reg pending=0,answered=0,output reg [15:0] response);
    reg [7:0] index,held;
    reg write;
    wire ack,fetch_ack;
    wire [7:0] returned,instruction;
    wire service=pending && !answered && call && !clear && ready;
    exec_page card(1'b1,commit,ready,1'b1,!service,!write,~index[0],
                   ~{9'h020,index[7:1]},~held,1'b0,~pc[0],~pc[13:1],8'hxx,
                   ack,fetch_ack,returned,instruction,);
    always @(posedge commit or posedge clear)
        if(clear) begin pending<=0; answered<=0; end
        else if(!pending && call) begin
            if(part!==0) $fatal(1,"external page requires byte cycles");
            index<=offset; held<=data; write<=wr; pending<=1;
        end else if(service && ack) begin
            response<={8'hxx,returned};
            answered<=1;
        end else if(answered && !call) begin pending<=0; answered<=0; end
endmodule
