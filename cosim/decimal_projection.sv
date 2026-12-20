// П2 rev.1 through П5. The counter preload and its update edge are
// hypotheses. The carry detector itself uses only the drawn polarities.
module p2_terminal(input [2:0] q,output pin223);
    wire [2:0] inverted;
    wire d27_8;
    not d20a(inverted[0],q[0]);
    not d20b(inverted[1],q[1]);
    not d20c(inverted[2],q[2]);
    nand d27c(d27_8,inverted[0],inverted[1],inverted[2]);
    not d20d(pin223,d27_8);
endmodule

// Unroll one pass around the feedback loop using the old settled 234.
// Non-overlapping set and clear inputs only. No propagation delays.
module p5_feedback(input prev,arithmetic,i1,iii3,iv2,pin225,output next);
    wire d14_11,d26_3,d23_8;
    nand d14d(d14_11,arithmetic,iii3);
    nand d26a(d26_3,iv2,pin225);
    nand d23c(d23_8,~i1,prev,d26_3);
    nand d26b(next,d14_11,d23_8);
endmodule

// Count free half edges directly, with no DUT phase, byte or flag inputs.
module decimal_projection(input advance,clear,input [2:0] offset,
    output reg [1:0] period, output reg [3:0] tick,
    output reg held,carry,output terminal,alternate);
    reg [2:0] q;
    p2_terminal p2(q,terminal);
    p2_terminal alternative(~q,alternate);
    wire next;
    p5_feedback p5(held,1'b1,period==0 && tick==2,period==2 && tick==10,
                   period==3 && tick==6,terminal,next);
    always @(posedge advance or posedge clear) begin
        if(clear) begin
            tick<=0; period<=0; held<=1'bx; carry<=0; q<=~offset;
        end else begin
            held<=next;
            if(period==3 && tick==2) carry<=terminal;
            if(tick==11) begin
                tick<=0;
                if(period==3) begin
                    q<=q-1;
                    period<=held ? 1 : 0;
                end else period<=period+1;
            end else tick<=tick+1;
        end
    end
endmodule
