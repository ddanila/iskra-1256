// Settled control subset. Advance clk, allow the timing circuit to settle,
// then pulse commit. ROM response is immediate. The P3 ROM pass-through is an experiment.
module machine(input clk,clear,commit,reset_key,x30_low,
               input [7:0] data, input [3:0] pin14,
               output [14:0] address, output [7:0] rgm, output [3:0] sp,
               output usp, output reg request, output reg [18:0] events);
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
    reg w0,w1,w2,prev_literal_t1;
    reg [7:0] ao_n;
    p4_condition d5(d1,w1,w2,transfer_en,skip);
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
    // D2 output 14 subset of group A. Net 41 is the phase counter bit.
    wire short_a,short_n;
    not p5_group_a(short_a,p5b[14]);
    nand p6_d30c(short_n,short_a,phase[0]);
    nand p6_d33a(sel[0],return_n,pv_n,short_n);
    nand p6_d33b(sel[1],read_n,pv_n);
    wire group_k,k_n,group_k_n;
    p5_group_k constants(p5c,group_k_n);
    not p6_d22d(group_k,group_k_n);
    nand p6_d30a(k_n,group_k,phase[0]);
    nand p6_d32b(sel[2],pv_n,short_n,k_n);

    reg prev_up,prev_n223,prev_n243,prev_t3;
    wire t2 = t[1] | t[5] | t[9] | t[13];
    wire n208 = ~t2;
    wire req_clear_n = n208 & n106;
    wire gate = u[0] & request & q1 & ~q2;
    reg sampled;
    wire write_result = sampled & fc;
    wire ao_load_n;
    wire short_load,short_access;
    and p5_d21c(short_load,u[1],f0);
    nor p5_d14b(ao_load_n,(~pin5 & u[4] & f0),(short_a & short_load));
    and p5_d9b_term(short_access,short_a,u[2]);
    wire d7_n,access,access_set;
    nor p5_d7(d7_n,(~pin5 & u[6]),short_access);
    not p5_d23c(access,d7_n);
    and p5_d24a(access_set,access,f0);
    wire chsm,rso_load_n,select_cm;
    not p4_d7b(chsm,d3[4]);
    nand p4_d6c(rso_load_n,chsm,t[1],f0);
    nand p4_d6b(select_cm,d3[4],d1[7],d1[9]);
    wire [18:0] pulses = {f0 & t[1] & (sel==4),2'b00,~rso_load_n,3'b000,access_set,~ao_load_n,write_result,carry_page,prev_n243 == 0 && n243,
                         prev_n223 == 0 && n223,~n205,page_load,ap_load,
                         operand,up & ~prev_up,gate};
    wire [8:0] source_pins;
    direct_commands direct_bus(pk,tab,t,source_pins);
    // P4 D16/D14/D34 store term, other terms inactive here.
    wire store_rgcm_n;
    nand store_driver(store_rgcm_n,~d1[5],t[5]);
    reg [8:0] commands_n;
    reg [7:0] rio,rso;
    reg rso_n,tgr_n,previous_t2;
    reg [7:0] address_latch;
    wire [7:0] latch_input;
    p2_mux address_ports(ao_n,address_latch,arithmetic,tgr_n,latch_input);
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            previous_t2 <= 0;
            tgr_n <= 'x;
            address_latch <= 'x;
        end else begin
            previous_t2 <= t[1];
            if (t[9]) tgr_n <= 0;
            else if (t[5] || (previous_t2 && !t[1])) tgr_n <= 1;
            if (access_set) address_latch <= latch_input;
        end
    end
    // P5 X9:40 to P4 X7:37. Net 137 is active high.
    wire group_a = ~(&{p5b[15:10],p5b[7:2]});
    wire preset_n,rso_enable;
    nand p4_d15b(preset_n,t[4],group_a);
    not p2_d30f(rso_enable,rso_n);
    always @(posedge commit or posedge clear)
        if (clear) rso_n <= 1'bx;
        else if (!preset_n) rso_n <= 0;
        else if (t[1]) rso_n <= 1;
    wire [7:0] m4,m1,m2,f;
    wire [1:0] p3_sel;
    // D1..D4 input 5 (pin 14). No level assigned to the open upper inputs.
    wire [7:0] m3=sel==4 ? {6'bxxxxxx,~rgm[1:0]} :
                  sel==5 ? {pin14,1'b0,~rgm[2:0]} :
                  sel==2 ? ~data : sel==0 && p3_sel==2 ? m2 : 8'hxx;
    bus_route sources(commands_n,m3,
                      8'hxx,8'hxx,8'hxx,8'hxx,8'hxx,m4,m1,p3_sel);
    wire [3:0] s;
    wire logic_mode,c4,c8,eq;
    reg [7:0] acc;
    wire direct,plus_n;
    nand d11(direct,avdc_n,p5a[3],p5a[6]);
    wire m_cm = direct & u[4];
    nand d28(plus_n,m_cm,avdc_n);
    p3_data path({~u[4],p5a[1],p5a[2],p5a[0],plus_n,1'b1},
                 p3_sel,m1,8'hxx,acc,w0,m2,s,logic_mode,f,c4,c8,eq);
    reg [7:0] saved_m2,saved_f;
    reg saved_c8,saved_compare;
    reg [4:0] saved_mode;
    wire literal = ~(&d1[3:0]);
    wire condition = ~(&d1[14:12]);
    wire unsupported = ~chsm & ~short_a & pin5 & ~pv & ~ret & ~literal & (&d1[15:12]) & ~pk & ~tab;
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            sampled <= 0;
            commands_n <= 9'h1ff;
            if (!reset_key) {rso,rio} <= 'x;
            {ao_n,acc,w0,w1,w2} <= 'x;
            prev_literal_t1 <= 0;
        end else begin
            if (~ao_load_n) ao_n <= m1;
            else if (t[0] & f0 & unsupported) ao_n <= 'x;
            prev_literal_t1 <= literal & t[0];
            if (prev_literal_t1 & ~t[0]) w0 <= 0;
            if (fc) commands_n <= source_pins & {6'b111111,store_rgcm_n & ~(select_cm & t[0]),2'b11};
            if (!rso_load_n) rso <= m4;
            else if ((events[11] & (~d1[4] | short_a)) | (t[0] & f0 & unsupported)) rso <= 'x;
            // D4 input on the group Я access is P3 select bit 1.
            if (access_set && p3_sel[1]) rio <= m4;
            else if ((events[11] & (~d1[4] | short_a)) | (t[0] & f0 & unsupported)) rio <= 'x;
            sampled <= operand & literal & m_cm;
            if (operand & literal & m_cm) begin
                saved_m2 <= m2;
                saved_mode <= {logic_mode,s};
                saved_f <= f;
                saved_compare <= eq & ~avdc_n;
                saved_c8 <= c8;
            end
            if (write_result)
                {acc,w1,w2} <= {saved_f,saved_compare,saved_c8};
            else if ((t[0] & f0 & unsupported) | (events[11] & (~d1[4] | short_a)))
                {acc,w0,w1,w2} <= 'x;
        end
    end
    reg [15:0] written;
    // Look ahead from the settled state. No trace length or C status input.
    wire before_f0 = q1 & ~q2;
    wire [15:0] drive_mask = access_set ? {{8{rso_enable}},{4{tgr_n}},4'hf} : 0;
    wire [15:0] port_n = {rso,address_latch};
    wire [15:0] active_n = (drive_mask & port_n) | (~drive_mask & 16'hxxxx);
    wire write = (access_set && !pin5) ? p3_sel[1] : 1'bx;
    wire wide_n = 1'bx; // no external width in ROM traces
    wire strict_memory = access_set && (^{active_n,write,wide_n} === 1'bx);
    wire strict_short = access_set & short_a;
    wire strict_gap = before_f0 & t[0] & unsupported;
    wire missing_m2 = before_f0 & ((t[1] & (pk | tab) & (^m2 === 1'bx)) | (t[2] & tab));
    wire missing_stack = before_f0 & t[1] & ret & ~written[sp];
    wire start_ii = ~q1 & ~q2 & (period==1) & (phase==0);
    wire missing_flag = start_ii & condition & (transfer_en === 1'bx);
    wire missing_ii = start_ii & ~pv & d1[4] & d1[5] & ~literal &
                      d1[15] & ~condition & p5b[7] & p5b[15];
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
        else begin drive <= pulses[8:0]; selection <= sel; end
    end
    wire [13:0] top = {seq.d18_19[sp],seq.d20_21[sp]};
    sequencer #(.RESET_USP(1'b0)) seq(clear,reset_key,x30_low,drive[0],drive[1],drive[3],drive[4],
                  drive[5],drive[6],drive[7],drive[8] & ~address[13],
                  (drive[8] & address[13]),t3,selection,m2,~data,
                  address,rgm,sp,usp,strobes);
endmodule
