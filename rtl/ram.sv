// Settled K507RU1 storage. The testbench pulses commit once per access.
module ru1(input commit,cs_n,wr_n,input [9:0] xy,input di_n,output do_n);
    reg bits[0:1023];
    always @(posedge commit)
        if (!cs_n && !wr_n) bits[xy] <= ~di_n;
    assign do_n = (!cs_n && wr_n) ? ~bits[xy] : 1'bz;
endmodule

module p1_ram(input commit,input [1:0] cs_n,input [3:0] wr_n,
              input [9:0] xy,input [15:0] di_n,output [15:0] dout_n);
`ifdef ISKRA_PACKED
    // Resolved single-board selection. Keep the physical XY permutation,
    // lane polarity and independent nibble strobes from p2_transaction.
    reg [15:0] words[0:2047];
    wire [10:0] addr={cs_n[0],xy};
    assign dout_n=~words[addr];
    for(genvar i=0;i<4;i=i+1)
        always @(posedge commit)
            if(!wr_n[i]) words[addr][4*i+:4]<=~di_n[4*i+:4];
`else
    for (genvar bank=0;bank<2;bank=bank+1) begin : banks
        for (genvar i=0;i<16;i=i+1) begin : lanes
            ru1 chip(commit,cs_n[bank],wr_n[i/4],xy,di_n[i],dout_n[i]);
        end
    end
`endif
endmodule
