// Resolved, nondecimal memory calls. The transaction controllers
// independently prove request retention. Here check their call routing.
module board_monitor(input [15:0] address, input resolved,access_wait,
                     withdrawn, input [15:0] board_pending, input [4:0] BOARDS);
    wire [15:0] pins_n=~address;
    wire start_call;
    wire dec_busy=0,dec_call=0;
    wire pending=|board_pending;
    wire [15:0] request;
    // MACHINE_SELECTION
    wire present=address<17'd4096*BOARDS;
    always @* begin
        assume(BOARDS>0 && BOARDS<=16);
        assume((board_pending & (board_pending-1))==0);
        assume((board_pending>>BOARDS)==0);
        eligible_board: assert(start_call==(access_wait && resolved && present));
        one_board: assert((request & (request-1))==0);
        if(!pending) begin
            select: assert(request==(start_call ? 16'b1<<address[15:12] : 0));
        end else if(!withdrawn) begin
            retain_board: assert(request==board_pending);
        end
    end
endmodule
