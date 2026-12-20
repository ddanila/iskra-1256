// Included inside decimal_transfer. The wrapper supplies the peer handshake.
reg history=0;
wire ack=pending && answered;
wire terminal=&src[2:0];
wire grant=(state==SOURCE && strobe[4]) || (state==DEST && strobe[8]) ||
           (state==STORE && strobe[13]);
wire [4:0] sum={1'b0,a}+{1'b0,b}+carry;
wire [4:0] rhs={1'b0,b}+carry;
wire expected_out=minus ? a<rhs : sum>=10;
wire [3:0] expected_digit=minus ? (a+(expected_out ? 10 : 0)-rhs) :
                                 (sum-(expected_out ? 10 : 0));
always @(posedge commit) begin
    history<=1;
    if(!clear) begin
        legal_state: assert(state<=STORE);
        active: assert(busy==(state!=IDLE));
        valid_input: assert(!invalid);
        ordered: assert(write==(state==STORE) && low==(state==LOW && strobe[10]) &&
                        high==(state==HIGH && strobe[12]));
        if(busy) begin
            alignment: assert(src[4:3]==1 || src[4:3]==2);
            position: assert(dst<=src[2:0] && address==(state==SOURCE ? src : {2'b0,dst}));
        end
        request_phase: assert(!service || state==SOURCE || state==DEST || state==STORE);
        outstanding: assert(!pending || service);
        handshake: assert(call==(service && !answered));
        completion: assert(finish==(state==STORE && ack && terminal));
        if(state==STORE) begin
            terminal_225: assert(carry225==terminal);
        end
        if(state==LOW || state==HIGH) begin
            valid_operands: assert(a<10 && b<10 && result[7:4]<10 && operand[7:4]<10);
        end
        if(state==DEST) begin
            valid_source: assert(operand[7:4]<10 && operand[3:0]<10);
        end
        if(low || high) begin
            correction: assert(outgoing==expected_out && digit==expected_digit);
            capture_flag: assert(flag==(minus ^ ((high && minus && src[4]) ? carry : expected_out)));
        end
        if(history) begin
            if($past(clear)) begin
                cleared: assert(!busy && !service);
            end else begin
                service_enable: assert(service==$past(!ack && (service || grant)));
                if($past(pending && !answered)) begin
                    stall: assert($stable({address,write,result}) && pending);
                end
                if($past(busy)) begin
                    if($past(state==STORE && ack && !terminal)) begin
                        advance: assert(src==$past(src)+1 && dst==$past(dst)+1);
                    end else begin
                        hold_index: assert($stable({src,dst}));
                    end
                    hold_sign: assert($stable(minus));
                    if(!$past(low || high)) begin
                        propagate: assert($stable(carry));
                    end
                end
                case($past(state))
                    IDLE: begin
                        start_state: assert(state==($past(start) ? SOURCE : IDLE));
                        if($past(start)) begin
                            rounding: assert(carry==$past(control[7]) && minus==$past(subtract));
                            source_base: assert(dst==0 && src==$past({~control[3],control[3:0]}));
                        end
                    end
                    SOURCE: begin
                        source_read: assert(state==($past(ack) ? DEST : SOURCE));
                        if($past(ack)) begin
                            source_data: assert(operand==$past(response));
                        end
                    end
                    DEST: begin
                        dest_read: assert(state==($past(ack) ? LOW : DEST) && $stable(operand));
                        if($past(ack)) begin
                            dest_data: assert(result==$past(response));
                        end
                    end
                    LOW: begin
                        units: assert(state==($past(low) ? HIGH : LOW) && $stable(operand) &&
                                      $stable(result[7:4]));
                        if($past(low)) begin
                            units_result: assert({carry,result[3:0]}==$past({expected_out,expected_digit}));
                        end else begin
                            units_wait: assert($stable(result));
                        end
                    end
                    HIGH: begin
                        tens_phase: assert(state==($past(high) ? STORE : HIGH) && $stable(result[3:0]));
                        if($past(high)) begin
                            tens_result: assert({carry,result[7:4]}==$past({expected_out,expected_digit}));
                        end else begin
                            tens_wait: assert($stable({result,operand}));
                        end
                    end
                    STORE: begin
                        store_order: assert(state==(!$past(ack) ? STORE : $past(terminal) ? IDLE : SOURCE));
                        store_data: assert($stable(result));
                    end
                endcase
            end
        end
    end
end
