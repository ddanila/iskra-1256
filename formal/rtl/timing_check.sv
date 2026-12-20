// Compare the original event-driven circuit and the verification view
// after all derived edges have settled. Visit every period/pin combination.
module timing_check;
    reg tick=0,clk=0,clear=0;
    reg [3:0] pins;
    wire [37:0] actual,sampled;
    timing original(clk,clear,pins,actual[37],actual[36],actual[35:34],
                    actual[33:32],actual[31:16],actual[15:0]);
    sampled_timing view(tick,clk,clear,pins,sampled[37],sampled[36],sampled[35:34],
                        sampled[33:32],sampled[31:16],sampled[15:0]);
    task advance;
        begin
            #1; tick=1; #1; tick=0;
            if(^{actual,original.d7}===1'bx || {actual,original.d7}!=={sampled,view.d7})
                $fatal(1,"timing pins=%h actual=%h sampled=%h",pins,actual,sampled);
        end
    endtask
    initial begin
        for(integer p=0;p<4;p=p+1)
            for(integer v=0;v<16;v=v+1) begin
                clear=1; clk=0; pins=5; advance(); clear=0;
                repeat(12*p) begin clk=~clk; advance(); end
                if(actual[33:32]!==p[1:0]) $fatal(1,"missing period");
                pins=v;
                repeat(24) begin clk=~clk; advance(); end
            end
        $display("PASS settled half-cycle correspondence");
    end
endmodule
