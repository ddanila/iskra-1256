// Album 932, sheets 7,21,23. Each board has a separate net namespace.
// Test the settled direct-port interpretation, not the physical enables.
module revision(input [13:0] address, input [15:0] logical, input [7:0] data,
    input avdc,eq,c4,c8,qualify,reply,pointer, input [1:0] old,
    input [2:0] fault, output mismatch);
    wire [48:1] x11,x3,x4,x13,x23;
    wire [255:0] p6,p2;
    assign {p6[134],p6[132],p6[131],p6[127:124],p6[122:116]} = ~address;
    assign x13[40:33] = ~data;
    assign {p2[140],p2[147],p2[133],p2[145],p2[226],p2[105],p2[109],p2[107],
            p2[143],p2[138],p2[227],p2[203],p2[220],p2[225],p2[207],p2[217]} = ~logical;
    `include "routes.svh"
    wire [7:0] byte_in=~{p6[147],p6[135],p6[136],p6[139],p6[137],p6[138],p6[129],p6[130]};
    wire [14:0] baseline,amp_n;
    wire lane_n;
    reader ref_rom(address[7:0],address[13:8],1'b1,baseline);
    p2_address ref_ram(~logical[7:0],~logical[15:8],amp_n,lane_n);
    wire [13:0] rom=~{x13[29:17],x13[15]} ^ (fault==1 ? 14'h80 : 14'h0);
    wire [15:0] ram={x23[31:17],x23[15]} ^ (fault==2 ? 16'h1 : 16'h0);
    wire low,high;
    p3_flag_inputs gates(qualify,avdc,eq,c4,c8,low,high);
    // Compare a candidate post-reply capture with a behavioral equation.
    wire write_w=(fault==3 ? 1'b1 : reply) && (fault==4 || !pointer);
    wire [1:0] actual=write_w ? {high,low} : old;
    wire [1:0] expected=reply && !pointer ? {c8,avdc ? eq : (c4 && qualify)} : old;
    assign mismatch=rom!=baseline[13:0] || ram!={amp_n,lane_n} ||
        (byte_in ^ (fault==5 ? 8'h20 : 8'h00))!=data || actual!=expected;
endmodule
