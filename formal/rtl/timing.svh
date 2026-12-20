// The verification view advances one settled half-cycle per tick.
reg seen=0;
initial assume(clear);
always @(posedge tick) begin
    seen<=1;
    if(!clear && seen) begin
        assume(clk!=$past(clk));
        if($past(clear)) begin
            reset_phase: assert({q1,q2,d7,period}==0);
        end else begin
            q1_edge: assert(q1==($past(clk) ? !$past(q1) : $past(q1)));
            q2_edge: assert(q2==($past(clk) ? $past(q2) : $past(q1)));
            if($past(!clk && !q1 && q2)) begin
                d7_step: assert(d7==($past(d7)==6 ? 0 : $past(phase)==2 ? 4 : $past(d7)+1));
            end else begin
                d7_hold: assert($stable(d7));
            end
            if($past(d7[1]) && !d7[1]) begin
                period_edge: assert(period==$past(next_period));
            end else begin
                period_hold: assert($stable(period));
            end
        end
        legal_phase: assert(phase<3);
        same_decoders: assert(p4_d2==p5_d4);
        exclusive: assert((p4_d2 & (p4_d2-1'b1))==0);
        inhibit_lines: assert(p4_d2==(!(q1 || q2) ? 0 : 16'b1 << {period,phase}));
        phase_wrap: cover($past(d7)==6 && d7==0 && !$past(clear));
        last_period: cover(period==3 && phase==2);
    end
end
