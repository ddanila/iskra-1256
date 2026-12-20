// Logical transaction after P2 address selection. The latches model the
// call / answer protocol. No calibrated delay or refresh timing.
module p2_memory(input clk,call,ready,input [10:0] addr,input wr,wide,upper,
                 input [15:0] bus,output wire pending,answered,
                 output wire [15:0] response);
    p2_transaction lanes_bus(clk,1'b0,call,ready,addr,wr,wide,upper,bus,2'b00,pending,answered,response);
endmodule

module p2_fields(input clk,call,ready,input [10:0] addr,input wr,wide,upper,
                 input [15:0] bus,input [1:0] field,output wire pending,answered,
                 output wire [15:0] response);
    p2_transaction lanes_bus(clk,1'b0,call,ready,addr,wr,wide,upper,bus,field,
                             pending,answered,response);
endmodule

// Clearing the handshake cancels an outstanding request without erasing RAM.
module p2_transaction(input clk,clear,call,ready,input [10:0] addr,input wr,wide,upper,
                 input [15:0] bus,input [1:0] field,output reg pending=0,answered=0,
                 output reg [15:0] response);
    reg [1:0] part;
    reg [10:0] a;
    reg write,word_mode,hi;
    reg [15:0] data;
    wire [9:0] xy={a[9:8],a[5],a[6],a[7],a[4:0]};
    wire [1:0] cs_n={~a[10],a[10]};
    wire low_wr=write & (word_mode | ~hi);
    wire high_wr=write & (word_mode | hi);
    // Reversal within the byte exchanges the two physical nibble enables.
    wire [3:0] wr_n=~({{2{high_wr}},{2{low_wr}}} & {2{~part[1],~part[0]}});
    wire [15:0] di_n,dout_n,logical_out;
    for (genvar n=0;n<8;n=n+1) begin: lanes
        assign di_n[7-n]=~data[n];
        assign di_n[15-n]=word_mode ? ~data[8+n] : ~data[n];
        assign logical_out[n]=~dout_n[7-n];
        assign logical_out[8+n]=~dout_n[15-n];
    end
    // Qualify writes on the service edge. Gating clk with pending would
    // also pulse when a new request is latched with ready already high.
    wire service=!clear & pending & ready & call & ~answered;
    p1_ram array(clk,cs_n,service ? wr_n : 4'hf,xy,di_n,dout_n);
    always @(posedge clk or posedge clear) begin
        if (clear) begin
            pending<=0;
            answered<=0;
            response<='x;
        end else if (!pending && call) begin
            part<=field;
            {a,write,word_mode,hi,data}<={addr,wr,wide,upper,bus};
            pending<=1;
        end else if (pending && call && !answered && ready) begin
            answered<=1;
            if (write) response<='x;
            else if (word_mode) response<=logical_out;
            else response<={8'hxx,hi ? logical_out[15:8] : logical_out[7:0]};
        end else if (answered && !call) begin
            pending<=0;
            answered<=0;
        end
    end
endmodule

// Two storage cells per K155XL1, selected ports after decode. The
// processor byte is shared. Each MP pin connects to a distinct bit.
module p2_registers(input clk,input [1:0] low,high,input [7:0] m4,
                    input [15:0] mp_n,output wire [15:0] stored);
    p2_cells cells(clk,1'b0,low,high,m4,mp_n,stored);
endmodule

// Power-on invalidates simulator knowledge. Keyboard Reset retains the cells.
module p2_cells(input clk,power,input [1:0] low,high,input [7:0] m4,
                    input [15:0] mp_n,output reg [15:0] stored);
    for (genvar pair=0;pair<8;pair=pair+1) begin: chip
        wire [1:0] src = pair<4 ? low : high;
        always @(posedge clk or posedge power) begin
            if (power) stored[pair*2+:2] <= 'x;
            else case (src)
                1: stored[pair*2+:2] <= m4[(pair%4)*2+:2];
                2: stored[pair*2+:2] <= mp_n[pair*2+:2];
            endcase
        end
    end
endmodule

// P2 D29.1 and inverter. D27..28 can retain their port contents.
module p2_mux(input [7:0] ao_n,previous,input arithmetic,tgr_n,
              output [7:0] next_address);
    wire port2_n,port1_n;
    nand d29a(port2_n,arithmetic,tgr_n);
    not d26a(port1_n,port2_n);
    assign next_address[3:0]=port1_n ? ao_n[7:4] : ao_n[3:0];
    assign next_address[7:4]=!port2_n ? {3'b111,~ao_n[7]} :
                              !arithmetic ? ao_n[7:4] : previous[7:4];
endmodule

// Direct byte address, with the AO port and RSO port selected. The
// third output of the first cell of D25 is the lane command.
module p2_address(input [7:0] ao_n,rso_n,output [14:0] amp_n,output upper_n);
    assign {amp_n[0],upper_n}=ao_n[1:0]; // D25
    assign amp_n[2:1]=ao_n[3:2];         // D26
    assign amp_n[4:3]=ao_n[5:4];         // D27
    assign amp_n[6:5]=ao_n[7:6];         // D28
    for (genvar n=0;n<4;n=n+1) begin: rso
        assign amp_n[7+2*n+:2]=rso_n[2*n+:2]; // D9..12
    end
endmodule

// Independent strength resolution. A driven X defeats both weak sources.
`ifndef ISKRA_RESOLVED
module p2_pins(input [15:0] source,drive,up,down,output wire [15:0] pins);
    for (genvar n=0;n<16;n=n+1) begin: line
        bufif1 active(pins[n],source[n],drive[n]);
        bufif1 (pull1,pull0) high(pins[n],1'b1,up[n]);
        bufif1 (pull1,pull0) low(pins[n],1'b0,down[n]);
    end
endmodule

`endif
// П2 3.055.147 (1), R9/R12/R13/R14/R17. Bit 0 is the lane.
// Unknown RSO enable precludes inferring a released upper bus.
module p2_board(input [15:0] source,drive,input access,released_high,
                output [15:0] pins);
    wire [15:0] pulls = access && (^drive[15:8] !== 1'bx)
                         ? (released_high ? 16'hff00 : 16'h9e00) : 0;
`ifdef ISKRA_RESOLVED
    // Two-state acceleration for resolved, uncontended trainer cycles.
    assign pins = (source & drive) | (pulls & ~drive);
`else
    p2_pins resolve(source,drive,pulls,16'b0,pins);
`endif
endmodule
