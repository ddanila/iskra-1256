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
