module adapter_paths_check;
    reg call_n, bank_match, bcs, c38, c39, c40;
    reg [7:0] held_n;
    wire cs0_n, cs1_n, md, reply_n;
    wire [7:0] data_n;
    p7_return rom(.*);
    // Opposite patterns reveal overlap even if reply is wired-OR.
    reg adapter_on;
    wire [7:0] shared;
    assign shared=data_n;
    assign shared=adapter_on ? ~held_n : 8'bz;
    reg n04,n137,n228,n239,n229,ac2_003;
    reg [7:0] rio_n;
    wire local_call_n, ac2_147;
    wire [7:0] imp147_n, imp003_n;
    rio_visibility visibility(.*);
    reg refresh_gate, feedback;
    wire d4_8;
    p2_003_start start(.*);
    reg q1,q2, rom_reply_n, d33_10, n238;
    reg [1:0] phase;
    wire run_nclear;
    p3_rom_block block_path(.*);
    // Drive the existing D20/D7 model. Suppress edges only in the 00
    // gap, where both D20 stages are already in their cleared state.
    reg clk, clear;
    wire tq1,tq2,permit;
    wire [1:0] tphase, period;
    wire [15:0] p4,p5;
    timing clocks(clk,clear,4'b0,tq1,tq2,tphase,period,p4,p5);
    p3_rom_block hold(tq1,tq2,tphase,rom_reply_n,1'b0,1'b1,permit);
    task automatic reset_clock;
        begin
            clear=1; clk=0; #1; clear=0; #1;
            if({tphase,tq1,tq2}!==4'b0) $fatal(1,"bad initial gap");
        end
    endtask
    task automatic tick_half(input integer step, gap);
        begin
            #1;
            if(!permit && (tq1 || tq2 || tphase!=gap)) $fatal(1,"wrong hold phase");
            if(permit) clk=step%2;
            #1;
        end
    endtask
    integer i,j,fd,first,close_time,skipped,elapsed;
    localparam HALF=83333; // nominal 6 MHz
    task automatic trial(input integer reply_ps, path_ps, data_ps);
        integer step;
        begin
            // Start at the end of t3 with a request already asserted.
            // Sample D9 at the clock edge, avoiding a gated clock glitch.
            reset_clock();
            first=0; close_time=0; skipped=0;
            for(step=1;step<=24 && !close_time;step=step+1) begin
                elapsed=step*HALF;
                rom_reply_n=(elapsed<=reply_ps+path_ps);
                tick_half(step,0);
                if(tphase!==0) $fatal(1,"advanced before fetch");
                if(tq1 && !first) first=elapsed;
                if(step%2 && !tq1) skipped=skipped+1;
                if(tq1 && tq2) close_time=elapsed;
            end
            if(!first || first<=reply_ps+path_ps || close_time!=first+HALF ||
               first!=(1+2*skipped)*HALF) $fatal(1,"bad release");
            $fdisplay(fd,"%0d,%0d,%0d,%0d,%0d,%0d,%0d",reply_ps,path_ps,data_ps,
                      skipped,first,close_time,close_time-data_ps);
        end
    endtask
    task automatic release_trial(input integer release_ps);
        integer step;
        begin
            // Continue from I.t1 f0. The request has just dropped.
            rom_reply_n=0;
            reset_clock();
            tick_half(1,0); tick_half(2,0);
            if({tphase,tq1,tq2}!==4'b0011) $fatal(1,"missing f0");
            first=0; skipped=0;
            for(step=1;step<=24 && !first;step=step+1) begin
                elapsed=step*HALF;
                rom_reply_n=(elapsed>release_ps);
                tick_half(step,2);
                if(tphase==2 && step%2) begin
                    if(tq1) first=elapsed;
                    else skipped=skipped+1;
                end
            end
            if(!first || first<=release_ps || first!=(7+2*skipped)*HALF)
                $fatal(1,"stale reply");
            $fdisplay(fd,"%0d,%0d,%0d",release_ps,skipped,first);
        end
    endtask
    initial begin
        for(i=0;i<64;i=i+1) begin
            {call_n,bank_match,bcs,c38,c39,c40}=i[5:0];
            for(j=0;j<256;j=j+1) begin
                held_n=j[7:0]; #1;
                if(call_n || !bank_match || !c38) begin
                    if({cs0_n,cs1_n}!==2'b11) $fatal(1,"PROM selected");
                end else if({cs0_n,cs1_n}!=={~bcs,bcs}) $fatal(1,"wrong PROM");
                if(!c40 || (!call_n && bank_match && c38 && c39)) begin
                    if(reply_n!==0 || data_n!==held_n) $fatal(1,"missing output");
                end else if(reply_n!==1'bz || data_n!==8'bz) $fatal(1,"output not released");
            end
        end
        // Explicit handover counterexample, including a stale reply.
        call_n=1; c40=0; adapter_on=1; #1;
        if(shared!==8'hxx || !md || reply_n!==0) $fatal(1,"lost residual drive");
        c40=1; #1;
        if(shared!==~held_n || md || data_n!==8'bz) $fatal(1,"settled call isolation");
        $display("PASS P7 return: settled isolation, residual drive if D13:5 is low");
        for(i=0;i<64;i=i+1) begin
            {n04,n137,n228,n239,n229,ac2_003}=i[5:0];
            for(j=0;j<256;j=j+1) begin
                rio_n=j[7:0]; #1;
                if(local_call_n!==!(n04 && n137 && n228)) $fatal(1,"local call");
                if(imp003_n!==(ac2_003 ? rio_n : 8'bz)) $fatal(1,"003");
                if(n239) begin
                    if(imp147_n!==((n228 && local_call_n) ? 8'bz : rio_n))
                        $fatal(1,"147 selection");
                end else if(ac2_147!==n229) $fatal(1,"147 alternate selection");
            end
        end
        for(i=0;i<8;i=i+1) begin
            {refresh_gate,feedback,n228}=i[2:0];
            for(j=0;j<4;j=j+1) begin
                {n04,n137}=j[1:0]; #1;
                if(d4_8!==(n228 || !refresh_gate || !feedback)) $fatal(1,"003 call");
            end
        end
        // No guessed idle level on the otherwise undrawn AC2 connection.
        ac2_003=1'bx; rio_n=8'h55; #1;
        if(imp003_n!==8'hxx) $fatal(1,"unknown AC2 became known");
        $display("PASS P2: 147 local call with 239 high exposes RIO, 003 depends on AC2");
        for(i=0;i<128;i=i+1) begin
            {phase,q1,q2,rom_reply_n,d33_10,n238}=i[6:0]; #1;
            if(run_nclear!== (q1 || q2 || (phase==0 ? (!rom_reply_n && !(d33_10 && n238)) :
                                            phase==1 ? n238 : phase==2 ? rom_reply_n : 1'b1))) $fatal(1,"D15");
        end
        fd=$fopen("build/fast/adapter-timing.csv","w");
        if(!fd) $fatal(1,"timing output");
        $fdisplay(fd,"reply_ps,path_ps,data_ps,missed_rises,first_rise_ps,f0_ps,data_lead_ps");
        for(i=0;i<=1000;i=i+10)
            for(j=0;j<=150;j=j+10)
                trial(i*1000,j*1000,i*1000);
        trial(100000,0,550000);
        if(close_time>=550000) $fatal(1,"early reply control");
        $fclose(fd);
        fd=$fopen("build/fast/adapter-release.csv","w");
        if(!fd) $fatal(1,"release output");
        $fdisplay(fd,"release_path_ps,missed_rises,t3_rise_ps");
        for(i=0;i<=1500;i=i+10) release_trial(i*1000);
        $fclose(fd);
        $display("PASS P3 block and release sweep including premature reply");
    end
endmodule
