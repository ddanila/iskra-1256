// Resolved, nondecimal memory calls. The two transaction controllers
// independently prove request retention. Here check their call routing.
module board_monitor(input [15:0] address, input resolved,access_wait,
                     pending,extra_pending,withdrawn,EXPANSION);
    wire [15:0] pins_n=~address;
    wire start_call;
    wire dec_busy=0,dec_call=0;
    // MACHINE_SELECTION
    always @* begin
        assume(!extra_pending || (pending && EXPANSION));
        eligible_board: assert(start_call==(access_wait && resolved &&
                               (address<4096 || (EXPANSION && address<8192))));
        one_board: assert(!(base_request && extra_request));
        if(!pending) begin
            base_select: assert(base_request==(start_call && address<4096));
            expansion_select: assert(extra_request==(start_call && address>=4096));
        end else if(!withdrawn) begin
            retain_board: assert(extra_request==extra_pending && base_request==!extra_pending);
        end
    end
endmodule
