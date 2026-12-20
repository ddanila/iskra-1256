// Included in the verification view of p2_transaction. Observe latched
// signals, not the live pins which can change during a stall.
initial assume(clear);
reg history=0, served=0;
wire accepted=pending && !answered && call && ready && !clear;
wire [31:0] request={a,write,word_mode,hi,data,part};
wire [1:0] enables=part==1 ? 2'b10 : part==2 ? 2'b01 : part==3 ? 0 : 2'b11;
wire [3:0] expect_we=word_mode ? {enables,enables} :
                     hi ? {enables,2'b00} : {2'b00,enables};
always @(posedge clk) begin
    history<=1;
    if(clear) served<=0;
    else if(accepted) served<=1;

    answer_pending: assert(!answered || pending);
    authorize: assert(service==accepted);
    lane_isolation: assert(~physical_wr_n==((accepted && write) ? expect_we : 4'b0));
    if(history && !clear) begin
        if($past(clear)) begin
            cancellation: assert(!pending && !answered);
        end else if(!$past(pending)) begin
            capture: assert(!answered && pending==$past(call));
            if($past(call)) begin
                latch: assert(request==$past({addr,wr,wide,upper,bus,field}));
            end
        end else if(!$past(answered)) begin
            stall_stability: assert($stable(request));
            acknowledge: assert(pending && answered==$past(accepted));
            if($past(accepted && !write)) begin
                read_data: assert(word_mode ? response==$past(logical_out) :
                    response[7:0]==$past(hi ? logical_out[15:8] : logical_out[7:0]));
            end
        end else begin
            release_answer: assert({pending,answered}=={2{$past(call)}});
            held_request: assert($stable(request));
            if($past(call && !write)) begin
                hold_response: assert($past(word_mode) ? $stable(response) : $stable(response[7:0]));
            end
        end
    end
    read_word: cover(accepted && !write && word_mode);
    write_word: cover(accepted && write && word_mode && part==0);
    low_nibble: cover(accepted && write && !word_mode && part==1);
    high_nibble: cover(accepted && write && !word_mode && part==2);
    delayed: cover(history && accepted && $past(pending && !ready && !clear));
    cancelled: cover(history && clear && $past(pending && !answered && !clear));
    consecutive: cover(served && accepted);
end
