// Settled control subset. Advance clk, allow the timing circuit to settle,
// then pulse commit. ROM response is immediate. The P3 ROM pass-through is an experiment.
module machine(input clk,clear,commit,reset_key,x30_low,
               input [7:0] data,
               output [14:0] address, output [7:0] rgm, output [3:0] sp,
               output usp, output reg request, output reg [8:0] events);
    wire q1,q2;
    wire [1:0] phase,period;
    wire [15:0] t,u;
    wire [3:0] strobes;
    wire [79:0] decoded;
    wire [15:0] d1,d3,p5a,p5b,p5c;
    assign {d1,d3,p5a,p5b,p5c} = ~decoded;
    control gates(rgm,strobes,decoded);
    wire cycle_n;
    cycle_pin decision(rgm,decoded,cycle_n);
    wire arithmetic;
    nand p5_d14a(arithmetic,d3[6],d3[5]);
    timing p3(clk,clear,{1'bx,arithmetic,d3[9],cycle_n},q1,q2,phase,period,t,u);

    wire f0 = q1 & q2;
    wire fc = clk & q2;
    wire t3 = t[2] | t[6] | t[10] | t[14];
    wire pv = ~(|rgm[7:5]);
    wire ret = ~d3[12];
    wire n106,n243,nextra,up,n223,n205;
    nand p4_d25c(n106,t[0],f0);
    nand p4_d32b(n243,t[2],ret);
    wire avdc_n = d1[0] & d1[1] & d1[2];
    // Group Я via X10:11 to X8:12, P4 D13.2 pin 5.
    wire pin5;
    and p5_d30b(pin5,p5a[4],p5a[5]);
    wire transfer_en,skip;
    p4_condition d5(d1,1'bx,1'bx,transfer_en,skip);
    wire extra_enable;
    nand p4_d23a(extra_enable,avdc_n,pin5 & d1[6],d1[3],~skip);
    nand p4_d22c(nextra,t[5],extra_enable);
    nand p4_d23b(up,n106,n243,n243,nextra);
    nand p4_d17a(n223,pv,t[0],fc);
    nand p5_d17b(n205,pv,u[1] | u[2],fc);
    wire tab = ~d1[6], pk = ~d3[9];
    wire transfer = pv | transfer_en;
    wire d27_n = ~((pk & t[4]) | (tab & t[2]) |
                   (transfer & t[4]) | ((tab | pk | ret) & t[1]));
    wire ap_load = f0 & ~d27_n;
    wire operand = t[4] & f0 & p5b[7] & p5b[15];
    wire page_load = fc & ((t[5] & pv) | (t[2] & ret));
    wire carry_page = t[1] & fc & ~d3[10];
    wire [2:0] sel;
    wire return_n, pv_n, read_n;
    nand p6_d27a(return_n,ret,u[1] | u[2]);
    nand p6_d30b(pv_n,pv,u[5]);
    nand p6_d29a(read_n,~t3,cycle_n,request);
    nand p6_d33a(sel[0],return_n,pv_n);
    nand p6_d33b(sel[1],read_n,pv_n);
    not p6_d32b(sel[2],pv_n);

    reg prev_up,prev_n223,prev_n243,prev_t3;
    wire t2 = t[1] | t[5] | t[9] | t[13];
    wire n208 = ~t2;
    wire req_clear_n = n208 & n106;
    wire gate = u[0] & request & q1 & ~q2;
    wire [8:0] pulses = {carry_page,prev_n243 == 0 && n243,
                         prev_n223 == 0 && n223,~n205,page_load,ap_load,
                         operand,up & ~prev_up,gate};
    // ROM through M3, M4 and M1 under pass-through enables.
    wire [7:0] m4,m1,m2,f;
    wire [1:0] p3_sel;
    bus_route sources(9'h1ff,~data,8'hxx,8'hxx,8'hxx,8'hxx,8'hxx,m4,m1,p3_sel);
    wire [3:0] s;
    wire logic_mode,c4,c8,eq;
    reg [7:0] acc;
    wire plus_n = ~(avdc_n & ~d1[3] & t[4]);
    p3_data path({~u[4],p5a[1],p5a[2],p5a[0],plus_n,1'b1},
                 p3_sel,m1,8'hxx,acc,1'bx,m2,s,logic_mode,f,c4,c8,eq);
    reg sampled;
    reg [7:0] saved_m2;
    reg [4:0] saved_mode;
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            sampled <= 0;
            acc <= 'x;
        end else begin
            sampled <= operand & ~(&d1[3:0]);
            if (operand & ~(&d1[3:0])) begin
                saved_m2 <= m2;
                saved_mode <= {logic_mode,s};
                acc <= f;
            end else if (t[0] & f0 & ~pv & ~ret & (&d1[3:0]) & (&d1[15:12]))
                acc <= 'x;
        end
    end
    reg [15:0] written;
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            request <= 1;
            {prev_up,prev_n223,prev_n243,prev_t3} <= 4'b0110;
            events <= 0;
            written <= 0;
        end else begin
            if (!req_clear_n) request <= 0;
            else if (prev_t3 && !t3) request <= 1;
            {prev_up,prev_n223,prev_n243,prev_t3} <= {up,n223,n243,t3};
            events <= pulses;
            if (!n205) written[sp] <= 1;
        end
    end

    // Hold strobes through the commit interval to prevent a changing
    // request or mux feedback from generating another edge.
    reg [8:0] drive;
    reg [2:0] selection;
    always @(posedge commit or negedge commit or posedge clear) begin
        if (clear || !commit) drive <= 0;
        else begin drive <= pulses; selection <= sel; end
    end
    wire [13:0] top = {seq.d18_19[sp],seq.d20_21[sp]};
    sequencer #(.RESET_USP(1'b0)) seq(clear,reset_key,x30_low,drive[0],drive[1],drive[3],drive[4],
                  drive[5],drive[6],drive[7],drive[8] & ~address[13],
                  (drive[8] & address[13]),t3,selection,8'hxx,~data,
                  address,rgm,sp,usp,strobes);
endmodule
