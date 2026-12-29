// Settled П3 pins with arithmetic C4 qualified, no decimal correction.
module binary_proof(input clk, sub, input [7:0] a,b, output bad);
    `include "memory_ref.svh"
    wire [7:0] f;
    wire c4,c8,eq,w1,w2;
    p3_data alu(sub ? 6'h3e : 6'h3d,2'b00,~b,8'b0,~a,sub,,,,f,c4,c8,eq);
    p3_flags flags(clk,1'b1,1'b0,eq,c4,c8,2'b11,2'b11,w1,w2);
    reg lo,hi;
    always @(posedge clk) begin
        lo <= ref_half(a,b,sub);
        hi <= ref_full(a,b,sub);
    end
    assign bad = {~f,c4,c8} != {ref_calc(a,b,sub),ref_half(a,b,sub),ref_full(a,b,sub)}
                 || {w1,w2} != {lo,hi};
endmodule

// Both address ports, including a held high nibble and the short address
// selection. Compare the output after the register edge.
module address_proof(input clk,input [7:0] ao,prev,page,input arithmetic,tgr_n,
                     output bad);
    `include "memory_ref.svh"
    wire [7:0] next_n;
    wire [15:0] stored;
    wire [14:0] amp_n;
    wire upper_n;
    p2_mux mux(~ao,~prev,arithmetic,tgr_n,next_n);
    p2_cells cells(clk,1'b0,2'd2,2'd2,8'd0,{~page,next_n},stored);
    p2_address pins(stored[7:0],stored[15:8],amp_n,upper_n);
    reg [15:0] want;
    wire [7:0] low = !arithmetic ? ao : tgr_n ? {3'b000,~ao[7],ao[7:4]} : {prev[7:4],ao[3:0]};
    always @(posedge clk) want <= ref_target(4,0,page,low);
    assign bad = ~{amp_n,upper_n} != want;
endmodule

// One arbitrary packed RAM word. The generated view exposes its actual
// address and strobes separately, so a wrong address cannot pass by aliasing.
module memory_proof #(parameter BOARDS=1)
    (input clk,input [15:0] address,input [7:0] acc,input [1:0] raw_field,
     input write,delay_ready,output bad);
    `include "memory_ref.svh"
    reg [2:0] phase=0;
    reg [15:0] saved;
    reg [7:0] value;
    reg [1:0] lane;
    reg wr,delay;
    always @(posedge clk) begin
        phase <= phase+1;
        if (phase==0) begin
            saved<=address;
            value<=acc;
            lane<=field;
            wr<=write;
            delay<=delay_ready;
        end
    end
    wire [15:0] pins_n=~address;
    wire resolved=1;
    wire access_wait=phase==0;
    wire start_call;
    wire [1:0] field=raw_field==3 ? 0 : raw_field;
    wire [1:0] part=field;
    wire [7:0] rio=~acc;
    wire pending,answered;
    wire [15:0] board_pending={15'b0,pending};
    wire dec_busy=0, withdrawn=phase>=4;
    wire call;
    `include "board_selection.svh"
    wire ready=phase!=1 || !delay;
    wire [15:0] response,physical_n;
    wire [10:0] physical_addr;
    wire [3:0] enables_n;
    p2_transaction bus(clk,1'b0,call && board_select[0],ready,address[11:1],write,1'b0,address[0],
                       {8'b0,store_byte},part,pending,answered,response,
                       physical_addr,enables_n,physical_n);
    wire [15:0] logical_word;
    for(genvar i=0;i<8;i=i+1) begin
        assign logical_word[i]=~physical_n[7-i];
        assign logical_word[8+i]=~physical_n[15-i];
    end
    reg [15:0] before_word;
    always @(posedge clk) if (phase==0) before_word<=logical_word;
    wire active=ref_present(saved,4096);
    wire ack=active && (phase>=2+delay) && phase<=4;
    wire service=active && phase==1+delay;
    wire [7:0] original=saved[0] ? before_word[15:8] : before_word[7:0];
    wire [7:0] merged=ref_merged(lane,original,value);
    wire [15:0] after_word=saved[0] ? {merged,before_word[7:0]} : {before_word[15:8],merged};
    wire [10:0] want_addr={saved[11:9],saved[6],saved[7],saved[8],saved[5:1]};
    wire [1:0] nibble=lane==1 ? 2'b10 : lane==2 ? 2'b01 : 2'b11;
    wire [3:0] strobes=service && wr ? (saved[0] ? {nibble,2'b0} : {2'b0,nibble}) : 0;
    assign bad = phase==0 ?
        (start_call!=ref_present(address,4096*BOARDS) ||
         board_select!=(ref_present(address,4096*BOARDS) ? 16'b1<<address[15:12] : 0)) :
        (pending!=(active && phase<=4) || answered!=ack ||
         (active && physical_addr!=want_addr) || ~enables_n!=strobes ||
         logical_word!=((active && wr && phase>=2+delay) ? after_word : before_word) ||
         (ack && !wr && response[7:0]!=original));
endmodule
