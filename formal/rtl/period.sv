// Independent JK excitation equations for all period and connector levels.
module period_monitor(input [1:0] p,input [3:0] pins);
    wire [1:0] next_period;
    period_step dut(p,pins,next_period);
    wire enable=(p<2 || pins[2]) && !(p==3 && pins[3]);
    wire [1:0] j={p[0] && (pins[2] || !pins[1]), enable && pins[0]};
    wire [1:0] k={!pins[2] || p[0],enable};
    always @* begin
        jk_equations: assert(next_period==((~p & j) | (p & ~k)));
    end
endmodule
