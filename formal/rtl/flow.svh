    // Sample one settled strobe per edge. AP is arbitrary at a stack write.
    (* anyconst *) reg [3:0] slot;
    reg seen=0;
    wire [13:0] physical={d18_19[slot],d20_21[slot]};
    always @(posedge clk) begin
        seen<=1;
        assume($onehot0({clear,sp_up,sp_down,write_stack,load_page,set_usp,clear_usp}));
        if (seen) begin
            pointer: assert(sp==($past(clear) ? 4'd0 :
                $past(sp_up) ? $past(sp)+4'd1 : $past(sp_down) ? $past(sp)-4'd1 : $past(sp)));
            save: assert(physical==($past(write_stack && sp==slot) ?
                $past({~page_n,ap}) : $past(physical)));
            history: assert(written[slot]==($past(clear) ? 0 :
                $past(!n205 && sp==slot) ? 1 : $past(written[slot])));
            bank: assert(usp==($past(clear) ? 4'd0 : $past(set_usp) ? 1 :
                $past(clear_usp) ? 0 : $past(load_page) ? !$past(mux_y[5]) : $past(usp)));
            page: assert(page_n==($past(clear) ? {5'b11111,!$past(reset_key)} :
                $past(load_page) ? $past(mux_y[5:0]) : $past(page_n)));
            wrap: cover($past(sp_up && sp==15) && sp==0);
            overwrite: cover(write_stack && written[sp]);
            restore: cover(load_page && t3 && sel==1 && written[sp]);
            reset_guard: cover($past(clear) && missing_stack);
        end
        if (sel==1 && t3) return_page: assert(~mux_y[5:0]==d18_19[sp]);
        if (sel==1 && !t3) return_low: assert(~mux_y==d20_21[sp]);
        if (sel==7) call_page: assert(~mux_y[5:0]=={usp,rgm[4:0]});
        guard: assert(missing_stack==(before_f0 && t[1] && ret && !written[sp]));
    end
