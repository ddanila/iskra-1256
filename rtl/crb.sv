// 005-33 table 3. P12 interface projection, not a component netlist.
// A strobe samples one cell after skew alignment. The serial order and
// ninth-bit parity are hypotheses. Wires are active low on the drive.
module crb_tx(input [7:0] data, input [3:0] slot, input odd,lsb,
              input selected,ready,enabled,protected_media,
              output [1:0] write_n);
    wire value = slot==9 ? (^data ^ odd) :
                 data[lsb ? slot-1 : 8-slot];
    assign write_n = !selected || !ready || !enabled || protected_media || slot>9
                     ? 2'b11 : slot==0 ? 2'b00 : {value,~value};
endmodule

module crb_rx(input clk,reset,strobe,lsb,odd,input [1:0] read_n,
              output reg [7:0] data, output reg valid, fault);
    reg [3:0] count;
    reg parity;
    always @(posedge clk) begin
        valid<=0;
        fault<=0;
        if(reset) begin count<=0; data<=0; parity<=0; end
        else if(strobe) begin
            if(read_n==0) begin
                fault<=count!=0;
                count<=1;
                parity<=0;
            end else if(read_n==3 || count==0) begin
                count<=0;
                fault<=1;
            end else if(count==9) begin
                count<=0;
                valid<=(parity ^ read_n[1])==odd;
                fault<=(parity ^ read_n[1])!=odd;
            end else begin
                data<=lsb ? {read_n[1],data[7:1]} : {data[6:0],read_n[1]};
                count<=count+1;
                parity<=parity ^ read_n[1];
            end
        end
    end
endmodule

// Candidate alignment in front of the P12 separator and bit counter.
// One tick per microsecond. A 165 us aperture covers the base drive's
// 120 us skew and stays inside its minimum 180 us playback pulse.
module crb_align(input clk,reset,enabled,input [1:0] lines_n,
                 output reg [1:0] sampled_n,output reg strobe);
    reg [7:0] remaining;
    reg armed;
    always @(posedge clk) begin
        strobe<=0;
        if(reset || !enabled) begin remaining<=0; armed<=1; sampled_n<=3; end
        else if(remaining!=0) begin
            remaining<=remaining-1;
            if(remaining==1) begin
                sampled_n<=lines_n;
                strobe<=1;
            end
        end else if(lines_n==3) armed<=1;
        else if(armed) begin remaining<=165; armed<=0; end
    end
endmodule
