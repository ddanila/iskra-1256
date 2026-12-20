// One symbolic transition, unrestricted settled phase lines. Equality
// for arbitrary common state also covers any finite chain of these steps.
module probe_sat(input [7:0] op,input [1:0] flags,input [15:0] t,u,
                 input f0,fc,prev,carry,input [2:0] offset,output bad);
    wire empty = op==8'h2a || op==8'h2b || op==8'h32 || op==8'h3a ||
                 op==8'h34 || op==8'h3c;
    wire alias_op = op==8'h33 || op==8'h37 || op==8'h38 ||
                    op==8'h39 || op==8'h3d || op==8'h3e;
    wire [7:0] mate = op ^ (op<8'h30 ? 8'h01 : 8'h08);
    wire [3:0] a,b;
    wire [79:0] x,y;
    wire [2:0] p,q;
    wire [15:0] e,f;
    wire [8:0] d,g;
    wire n,m;
    projection one(op,flags,t,u,f0,fc,a,x,p,e,d);
    projection two(mate,flags,t,u,f0,fc,b,y,q,f,g);
    cycle_latch l(prev,p[2],t[0],t[10],t[13],carry,n);
    cycle_latch r(prev,q[2],t[0],t[10],t[13],carry,m);
    // Compare the latch only outside simultaneous set and reset.
    wire physical;
    p5_feedback p5(prev,p[2],t[0],t[10],t[13],carry,physical);
    wire conflict = p[2] & t[10] & (t[0] | (t[13] & carry));
    // Bound the decimal feedback trial through the longest transfer.
    // Test against a period count derived from the initial offset.
    wire [1:0] period[0:25];
    wire [2:0] digit[0:25];
    wire [25:0] held;
    wire [24:0] violation;
    assign period[0]=0;
    assign digit[0]=offset;
    assign held[0]=prev;
    for(genvar i=0;i<25;i=i+1) begin: step
        wire detected;
        p2_terminal detector(~digit[i],detected);
        cycle_latch sr(held[i],1'b1,period[i]==0,period[i]==2,
                       period[i]==3,detected,held[i+1]);
        period_step jk(period[i],{held[i+1],3'b111},period[i+1]);
        assign digit[i+1]=digit[i]+(period[i]==3);
        assign violation[i]=(detected!=(&digit[i])) || (i+1<=25-3*offset) &&
                 ((period[i+1]==0)!=(i+1==25-3*offset));
    end
    // Check absolute selects as well as equality. Two equally missing
    // strobes would pass the pairwise comparison alone.
    wire wrong_select = alias_op && (
        e[6] != (op==8'h3e) || e[5] != (op==8'h3d) ||
        e[4] != (op==8'h38) || e[9] != ((op==8'h33) & t[2]) ||
        e[8] != ((op==8'h39) & t[1] & fc) ||
        e[7] != ((op==8'h37) & t[1] & f0));
    assign bad = (!conflict && n!=physical) || wrong_select || (|violation) || ((empty | alias_op) && ({a,p,e,d}!={b,q,f,g} || (!conflict && n!=m))) ||
                 (alias_op && x!=y) ||
                 (empty && ({e,d,p}!={t[0]&f0,15'b0,9'h1ff,3'b011}));
endmodule
