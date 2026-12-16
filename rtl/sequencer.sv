// 3.055.150 (1). Strobe inputs correspond to separate settled events.
module sequencer #(parameter RESET_USP=1'bx)(input clear,reset_key,x30_low,latch,up,load_ap,load_page,
                 write_stack,sp_up,sp_down,set_usp,clear_usp,t3,
                 input [2:0] sel, input [7:0] m2,rom_n,
                 output [14:0] address, output reg [7:0] rgm,
                 output reg [3:0] sp, output reg usp, output [3:0] strobes);
    wire [7:0] ap;
    reg [5:0] page_n;
    reg [5:0] d18_19[0:15];
    reg [7:0] d20_21[0:15];
    wire [7:0] stack_n = t3 ? {2'bxx, ~d18_19[sp]} : ~d20_21[sp];
    always @(posedge write_stack) begin
        d18_19[sp] <= ~page_n;
        d20_21[sp] <= ap;
    end
    always @(posedge clear or posedge sp_up or posedge sp_down)
        if (clear) sp <= 0;
        else if (sp_up) sp <= sp + 1'b1;
        else sp <= sp - 1'b1;
    always @(posedge clear or posedge latch)
        if (clear) rgm <= 'x; else rgm <= ~rom_n;

    wire [5:0] mux_y;
    wire [5:0] in7 = {~usp, ~rgm[4:0]};
    for (genvar n=0; n<6; n=n+1) begin: page_mux
        wire [7:0] inputs = {in7[n],3'bxxx,~ap[n],rom_n[n],stack_n[n],m2[n]};
        assign mux_y[n] = inputs[sel];
    end
    always @(posedge clear or posedge load_page)
        if (clear) page_n <= {5'b11111,~reset_key};
        else page_n <= mux_y;
    always @(posedge clear or posedge load_page or posedge set_usp or posedge clear_usp)
        if (clear) usp <= RESET_USP;
        else if (set_usp) usp <= 1;
        else if (clear_usp) usp <= 0;
        else usp <= ~mux_y[5];

    p6 counter(up,clear,~load_ap,sel,m2,stack_n,rom_n,ap);
    reader connector(ap,~page_n,~x30_low,address);
    p6_strobes decoder(rgm,strobes);
endmodule
