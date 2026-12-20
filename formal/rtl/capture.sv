module capture_monitor(input clk,load_acc,load_w,avdc,c8,input [7:0] f);
    wire [7:0] acc;
    wire w1,w2;
    reg seen=0;
    p3_write path(clk,load_acc,load_w,avdc,f,c8,acc,w1,w2);
    always @(posedge clk) begin
        seen<=1;
        if(seen) begin
            accumulator: assert(acc==($past(load_acc) ? $past(f) : $past(acc)));
            flags: assert({w1,w2}==($past(load_w) ? $past({avdc && (&f),c8}) : $past({w1,w2})));
            literal_write: cover($past(load_acc && load_w && avdc));
        end
    end
endmodule
