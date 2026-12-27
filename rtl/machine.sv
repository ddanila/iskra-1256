// Settled control subset. Advance clk, allow the timing circuit to settle,
// then pulse commit. ROM response is immediate. The P3 ROM pass-through is an experiment.
module machine(input clk,clear,commit,reset_key,x30_low,
               input [7:0] data, input [3:0] pin14,
               output [14:0] address, output [7:0] rgm, output [3:0] sp,
               output usp, output wire request, output wire [18:0] events);
    machine_core core(.io_pending(),.io_device(),.io_command(),.io_output(),.io_ready(1'b0),
                      .io_answer(1'b0),.io_status(4'b0),.io_data(8'b0),.io_mask(8'b0),.key_request(1'b0),
                      .edge_events(),.rom_valid(1'b1),.rom_hole(),.carry225(1'bx),.ready(1'b0),.read_mode(2'b00),.hold_cpu(),.read_stop(),.*);
endmodule

// Keep clk stable while hold_cpu is high. Continue pulsing commit for
// service steps. The direct local byte and pull-up trials are opt-in.
module machine_core #(parameter LOCAL_BYTE=0, RELEASED_HIGH=0, CYCLE_FEEDBACK=0, DECIMAL_TIMING=0,
                      parameter GROUP_K=0, ARITHMETIC_C4=0,
                      parameter [5:0] PIN15=6'bxxxxxx,
                      parameter WRITEBACK=0, EMPTY_EXPANSION=0, GUARD_ROM=0,
                      parameter EXPANSION=0, DECIMAL=0, READ_W=0, SUBTRACT=0, FIELDS=0, INDEXED_ROM=0, PERIPHERAL=0,
                      parameter [3:0] PIN13=4'hx, parameter ADAPTER_PAGE=0)(input clk,clear,commit,reset_key,x30_low,
               input [7:0] data, input [3:0] pin14,
               output [14:0] address, output [7:0] rgm, output [3:0] sp,
               output usp, output reg request, output reg [18:0] events,
               input ready,carry225,input [1:0] read_mode,output hold_cpu,read_stop,
               input rom_valid,output rom_hole,
               input io_ready,io_answer,key_request,input [3:0] io_status,
               input [7:0] io_data,io_mask,output reg io_pending,
               output reg [7:0] io_device,io_command,io_output,
               output [23:0] edge_events);
    localparam READ_IDLE=1, READ_PLUS=2;
    wire start_call,drop_call,consume,blocked,pointer_reply,timeout;
    reg timed_out;
    wire [19:0] all_events={timed_out,events};
    reg [3:0] extended;
    assign edge_events={extended,all_events};
    reg [7:0] io_input;
    wire [15:0] response;
    wire pending,answered;
    reg withdrawn,read_wait;

    wire q1,q2;
    wire [1:0] phase,period;
    wire [15:0] t,u;
    wire [3:0] strobes;
    wire [79:0] decoded;
    wire [15:0] d1,d3,p5a,p5b,p5c;
    assign {d1,d3,p5a,p5b,p5c} = ~decoded;
    control gates(rgm,strobes,decoded);
    wire cycle_n,base_cycle_n;
    cycle_pin decision(rgm,decoded,base_cycle_n);
    wire arithmetic;
    nand p5_d14a(arithmetic,d3[6],d3[5]);
    wire net234,dec_service,dec_carry;
    generate if (CYCLE_FEEDBACK || DECIMAL_TIMING) begin : feedback
        reg held;
        wire next_hold;
        cycle_latch latch(held,arithmetic,t[0],t[10],t[13],DECIMAL_TIMING ? dec_carry : carry225,next_hold);
        // Sample before f0 falls. Service commits alone never move the latch.
        always @(posedge clk or posedge clear)
            if (clear) held <= 1'bx;
            else if (q1 && q2) held <= next_hold;
        assign net234=held;
    end else assign net234=1'bx;
    endgenerate
    timing p3(clk,clear,{net234,arithmetic,d3[9],cycle_n},q1,q2,phase,period,t,u);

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
    reg w0,prev_alu_t1,flags_valid,flag_clock;
    wire cell_w1,cell_w2;
    reg service_flags;
    reg service_w1,service_w2;
    wire w1=service_flags ? service_w1 : flags_valid ? cell_w1 : 1'bx;
    wire w2=service_flags ? service_w2 : flags_valid ? cell_w2 : 1'bx;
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
    wire dispatch = INDEXED_ROM && (pk || tab);
    wire ap_load = f0 & ~d27_n & ~dispatch;
    wire page_load = fc & ((t[5] & pv) | (t[2] & ret));
    wire carry_page = t[1] & fc & ~d3[10];
    wire [2:0] sel;
    wire return_n, pv_n, read_n;
    nand p6_d27a(return_n,ret,u[1] | u[2]);
    nand p6_d30b(pv_n,pv,u[5]);
    nand p6_d29a(read_n,~t3,cycle_n,request);
    wire group_k,k_n,group_k_n,k_minus;
    // П5 D2 short/indirect terms. Group B uses П6 select 6 at I.t2.
    wire minus = SUBTRACT && rgm[7:6]==1 && !group_k;
    wire field_op = FIELDS && (rgm[7] || minus) && (rgm[5]^rgm[4]) && !group_k;
    wire [1:0] field = field_op ? rgm[5:4] : 0;
    wire sub_short = minus && &rgm[5:4];
    wire indirect = WRITEBACK && (!(p5b[7] && p5b[15]) || ((sub_short || field_op) && rgm[3]));
    wire short_read = WRITEBACK && (!p5b[6] || ((sub_short || (field_op && !(&rgm[7:6]))) && !rgm[3]));
    wire group_b = WRITEBACK && (rgm[7] || minus) && !rgm[5:4];
    wire field_store = field_op && &rgm[7:6];
    wire decimal_op = DECIMAL && arithmetic;
    wire operand = !decimal_op && t[4] & f0 & p5b[7] & p5b[15] & ~indirect & ~(short_read && (minus || field_op)) & ~(dispatch && tab);
    assign cycle_n = (!decimal_op || DECIMAL_TIMING) && (base_cycle_n | (indirect && field_op));
    wire k1 = WRITEBACK && !(p5c[6] && p5c[7]);
    wire indexed = indirect || short_read || group_b;
    wire b_select_n = ~(group_b && t[1]);
    wire io_op = PERIPHERAL && !(d1[7] && d1[8] && d1[9]);
    wire exchange = io_op && !d1[7] && t[1] && f0;
    wire poll_key = io_op && !d1[8] && t[1] && f0;
    wire io_call = io_op && !d1[9] && t[1] && f0;
    wire io_reply = io_pending && io_ready;
    wire short_a,short_n;
    assign short_a = !p5b[14] || (field_store && !rgm[3]);
    nand p6_d30c(short_n,short_a | short_read | indirect,phase[0]);
    nand p6_d33a(sel[0],return_n,pv_n,short_n);
    nand p6_d33b(sel[1],read_n,pv_n,b_select_n);
    p5_group_k constants(p5c,group_k_n,k_minus);
    not p6_d22d(group_k,group_k_n);
    // П5 D18 sign and candidate П4 D33.2 preset, matching the C trial modes.
    localparam K_PRESET_PLUS=1, K_PRESET_MINUS=2;
    wire k_trial = group_k && (GROUP_K==K_PRESET_PLUS || GROUP_K==K_PRESET_MINUS);
    wire k_preset = GROUP_K==K_PRESET_PLUS ? ~k_minus : k_minus;
    wire k_transfer = k_trial && t[1];
    nand p6_d30a(k_n,group_k,phase[0]);
    nand p6_d32b(sel[2],pv_n,short_n,k_n,b_select_n);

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
    nor p5_d14b(ao_load_n,((~pin5 | indirect) & u[4] & f0),((short_a | indexed) & short_load));
    and p5_d9b_term(short_access,short_a | indexed | k1,u[2]);
    wire d7_n,access,access_set;
    nor p5_d7(d7_n,((~pin5 | indirect) & u[6]),short_access);
    not p5_d23c(access,d7_n);
    and p5_d24a(access_set,access,f0);
    wire chsm,rso_load_n,select_cm;
    not p4_d7b(chsm,d3[4]);
    nand p4_d6c(rso_load_n,chsm,t[1],f0);
    nand p4_d6b(select_cm,d3[4],d1[7],d1[9]);
    wire [18:0] pulses = {f0 & t[1] & (sel==4),2'b00,~rso_load_n,3'b000,access_set,~ao_load_n,write_result,carry_page,prev_n243 == 0 && n243,
                         prev_n223 == 0 && n223,~n205,page_load,ap_load,
                         operand,up & ~prev_up & ~(dispatch && t[5]),gate};
    wire [8:0] source_pins;
    direct_commands direct_bus(pk,tab,t,source_pins);
    // Candidate П4 D14/D34 source latch for the following t3.
    wire wb_store = WRITEBACK && ((t[1] && (short_a || k1 || (group_b && &rgm[7:6]))) ||
                                  (t[5] && (!p5b[15] || (field_store && rgm[3]))));
    wire store_rgcm_n;
    nand store_driver(store_rgcm_n,~d1[5],t[5]);
    reg [8:0] commands_n;
    wire [7:0] rio,rso;
    reg rso_n,tgr_n,previous_t2;
    reg [7:0] address_latch;
    wire [7:0] latch_input;
    p2_mux address_ports(ao_n,address_latch,arithmetic,tgr_n,latch_input);
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            previous_t2 <= 0;
            tgr_n <= 'x;
            address_latch <= 'x;
        end else if (!hold_cpu) begin
            previous_t2 <= t[1];
            if (t[9]) tgr_n <= 0;
            else if (t[5] || (previous_t2 && !t[1])) tgr_n <= 1;
            if (access_set) address_latch <= latch_input;
        end
    end
    // P5 X9:40 to P4 X7:37. Net 137 is active high.
    wire group_a = indirect || ~(&{p5b[15:10],p5b[7:2]});
    wire preset_n,rso_enable;
    nand p4_d15b(preset_n,t[4],group_a);
    not p2_d30f(rso_enable,rso_n);
    always @(posedge commit or posedge clear)
        if (clear) rso_n <= 1'bx;
        else if (!hold_cpu) begin
            if (!preset_n) rso_n <= 0;
            else if (t[1]) rso_n <= 1;
        end
    wire [7:0] m4,m1,m2,f;
    wire [1:0] p3_sel;
    // M3 sees the live select. The sequencer holds its select across
    // commit. Leave unverified bus drivers and the M2 feedback path open.
    wire [7:0] m3,mux_bus;
    p6_mux bus_mux(sel,p3_sel==2 ? m2 : 8'hxx,8'hxx,~data,8'hxx,rgm,usp,
                   PIN15,pin14,PIN13,mux_bus);
    assign m3=(sel==0 || sel==2 || sel==4 || sel==5 || (group_b && sel==6)) ? mux_bus : 8'hxx;
    wire [7:0] routed_m1;
    assign m1 = consume && field_op ? {4'hf,field==2 ? routed_m1[7:4] : routed_m1[3:0]} : routed_m1;
    bus_route sources((consume || (indirect && t[4])) ? 9'h1df : commands_n,m3,
                      8'hxx,8'hxx,8'hxx,rio,rso,m4,routed_m1,p3_sel);
    wire [3:0] s;
    wire logic_mode,c4,c8,eq;
    reg [7:0] acc;
    wire direct,plus_n;
    nand d11(direct,avdc_n,p5a[3],p5a[6]);
    wire m_cm = direct & u[4];
    nand d28(plus_n,m_cm,avdc_n);
    wire [5:0] alu_pins = consume ? (minus ? 6'h3e : read_mode==READ_PLUS ? 6'h3d : 6'h3f)
                                  : k_transfer ? {4'hf,k_minus,~k_minus}
                                  : {~u[4],p5a[1],p5a[2],p5a[0],plus_n,1'b1};
    p3_data path(alu_pins,
                 p3_sel,m1,8'hxx,acc,(consume && minus) | w0,m2,s,logic_mode,f,c4,c8,eq);
    // П4 D26/D29 hypothesis. Logic C has a defined output even at
    // entry with both operands unknown. This load never clocks D10.
    wire [7:0] idle_f;
    p3_data idle(6'h3f,2'b00,8'hxx,8'hxx,8'hxx,1'bx,,,,idle_f,,,);
    // П6 M2 preset trial. Keep the continuation separate from the
    // selected ROM byte through the address load.
    reg [7:0] saved_ap,index_n,page_operand;
    wire lookup = dispatch && f0 && ((tab && t[4]) || (pk && t[8]));
    wire index_ap = dispatch && f0 && ((tab && t[2]) || (pk && t[5]));
    wire index_page = dispatch && pk && f0 && t[9];
    wire [7:0] index_sum,transfer_f;
    p3_data offset(6'h3d,2'b00,~saved_ap,8'hxx,acc,1'b1,,,,index_sum,,,);
    wire [7:0] transfer_input = exchange ? ~io_input :
                                io_reply ? ~{4'b0,(io_answer ? io_status : 4'b0)} : ~data;
    p3_data input_bus(6'h3d,2'b00,transfer_input,8'hxx,idle_f,1'b0,,,,transfer_f,,,);
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            {io_device,io_command,io_output,io_input,io_pending} <= 0;
            {saved_ap,index_n,page_operand} <= 'x;
            extended <= 0;
        end else begin
            extended <= 0;
            if (io_reply) begin
                io_pending <= 0;
                if (io_answer && |io_mask) io_input <= io_data & io_mask;
                extended[2] <= 1;
            end else if (!hold_cpu) begin
                extended <= {prev_t3 && phase==0 && period==0,1'b0,io_call,lookup};
                if (exchange) begin
                    io_output <= ~acc;
                    io_input <= 0;
                end
                if (io_call) begin
                    io_command <= ~acc;
                    if (&acc) io_device <= io_output;
                    io_pending <= 1;
                end
                if (dispatch && t[1] && f0) begin
                    saved_ap <= address[7:0];
                    index_n <= acc;
                end
                if (dispatch && pk && operand) begin
                    page_operand <= data;
                    index_n <= index_sum;
                end
            end
        end
    end
    reg [7:0] saved_m2,saved_f;
    reg saved_c4,saved_c8,saved_eq,saved_avdc;
    // D14.1 qualification is optional for non-AVDC writes, including 23.
    p3_flags flags(flag_clock,ARITHMETIC_C4!=0,saved_avdc,saved_eq,saved_c4,saved_c8,
                   2'b11,2'b11,cell_w1,cell_w2);
    reg [4:0] saved_mode;
    wire literal = ~(&d1[3:0]);
    wire condition = ~(&d1[14:12]);
    wire sample_k = k_transfer && f0 && sel==4 && p3_sel==0;
    wire sample_alu = (operand & literal & m_cm) | sample_k;
    wire unsupported = !decimal_op && !io_op & !(WRITEBACK && !d3[10]) & ~indexed & ~k_trial & ~chsm & ~short_a & pin5 & ~pv & ~ret & ~literal & (&d1[15:12]) & ~pk & ~tab;
    wire invalidate = (t[0] & f0 & unsupported) |
                      (!LOCAL_BYTE & events[11] & (~d1[4] | short_a));
    wire load_rio = !hold_cpu && access_set && p3_sel[1];
    wire load_rso = !hold_cpu && !rso_load_n;
    wire write;
    wire read_reply = (drop_call || timeout) && !write;
    wire [1:0] rio_port = read_reply ? 2 : load_rio || (!hold_cpu && invalidate) ? 1 : 0;
    wire [1:0] rso_port = load_rso || (!hold_cpu && invalidate) ? 1 : 0;
    p2_cells registers(commit,clear && !reset_key,rio_port,rso_port,
                       (load_rio || load_rso) ? m4 : 8'hxx,timeout ? 16'hffff : ~response,{rso,rio});
    wire dec_busy,dec_call,dec_write,dec_low,dec_high,dec_flag,dec_finish,dec_invalid;
    wire [4:0] dec_address;
    wire [7:0] dec_result;
`ifdef ISKRA_FORK
    reg [1:0] digit_trial=0;
`else
    wire [1:0] digit_trial=0;
`endif
    decimal_transfer #(.TIMED(DECIMAL_TIMING)) decimal_path(commit,clear,decimal_op && f0 && t[0] && !hold_cpu,
        ~d3[5],~acc,pending,answered,response[7:0],dec_busy,dec_call,dec_write,
        dec_low,dec_high,dec_flag,dec_finish,dec_invalid,dec_address,dec_result,
        t & {16{f0}},dec_service,dec_carry,digit_trial);
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            service_flags <= 0;
            sampled <= 0;
            commands_n <= 9'h1ff;
            {ao_n,w0} <= 'x;
            acc <= WRITEBACK ? idle_f : 8'hxx;
            flags_valid <= 0;
            flag_clock <= 0;
            prev_alu_t1 <= 0;
        end else if (hold_cpu || dec_low || dec_high) begin
            flag_clock <= 0;
            if (dec_low) begin
                service_flags <= 1;
                service_w1 <= dec_flag;
                service_w2 <= w2;
            end
            if (dec_high) service_w2 <= dec_flag;
            if (dec_finish) acc <= idle_f;
            // P5 D20.4 steps both halves of P2 D21/D22 between bytes.
            else if (dec_write && pending && answered)
                ao_n <= {ao_n[7:4]-4'd1,ao_n[3:0]-4'd1};
            if (io_reply) begin
                acc <= transfer_f;
                w0 <= 0;
                service_flags <= 1;
                service_w1 <= io_answer;
                service_w2 <= 0;
            end
            if (consume) begin
                acc <= f;
                if (minus) w0 <= 1;
                if (READ_W) begin
                    // Service commits see live carry pins. The literal/K
                    // sample registers still hold the previous operation.
                    service_flags <= 1;
                    service_w1 <= ARITHMETIC_C4 ? c4 : 1'b0;
                    service_w2 <= c8;
                end
            end
            if (pointer_reply) commands_n <= 9'h1df;
        end else begin
            // P3 select 3 puts RgCM bits 1-4 on 5-8 and leaves the rest open.
            if (decimal_op && f0 && t[0]) ao_n <= {acc[3:0],4'hf};
            else if (~ao_load_n) ao_n <= m1;
            else if (t[0] & f0 & unsupported) ao_n <= 'x;
            prev_alu_t1 <= (literal | k_trial | (WRITEBACK!=0)) & t[0];
            if (prev_alu_t1 & ~t[0]) w0 <= 0;
            if (k_transfer) w0 <= k_preset;
            if (fc) commands_n <= source_pins & {6'b111111,store_rgcm_n & ~wb_store & ~(select_cm & t[0]),2'b11};
            sampled <= sample_alu;
            if (sample_alu) begin
                saved_m2 <= m2;
                saved_mode <= {logic_mode,s};
                saved_f <= f;
                saved_eq <= eq;
                saved_avdc <= ~avdc_n & ~sample_k;
                saved_c4 <= c4;
                saved_c8 <= c8;
            end
            flag_clock <= write_result;
            if (dispatch && pk && operand) w0 <= 1;
            if (exchange || (lookup && tab)) begin
                acc <= transfer_f;
                w0 <= 0;
            end else if (poll_key) begin
                acc <= idle_f;
                service_flags <= 1;
                service_w1 <= 1;
                service_w2 <= key_request;
            end else if (lookup) begin
                acc <= idle_f;
            end else if (write_result) begin
                service_flags <= 0;
                acc <= saved_f;
                flags_valid <= 1;
            end else if (WRITEBACK && (load_rio || load_rso || (condition && fc && t[1]))) begin
                acc <= idle_f;
            end else if (invalidate) begin
                service_flags <= 0;
                {acc,w0} <= 'x;
                flags_valid <= 0;
            end
        end
    end
    reg [15:0] written;
    // Look ahead from the settled state. No trace length or C status input.
    wire before_f0 = q1 & ~q2;
    wire [15:0] drive_mask = access_set ? {{8{rso_enable}},{4{tgr_n}},4'hf} : 0;
    wire [15:0] port_n = {rso,address_latch};
    wire [15:0] active_n = (drive_mask & port_n) | (~drive_mask & 16'hxxxx);
    assign write = (access_set && (!pin5 || (LOCAL_BYTE && (short_a || indexed || k1)))) ? p3_sel[1] : 1'bx;
    wire wide_n = LOCAL_BYTE ? 1'b1 : 1'bx;
    wire [15:0] pins_n;
    p2_board resolve(port_n,drive_mask,access_set,RELEASED_HIGH!=0,pins_n);
    // Address 12 selects a second independent board only in the expansion trial.
    wire resolved = (^{pins_n,write} !== 1'bx);
    wire eligible = resolved && ((&pins_n[15:13] && (EXPANSION || pins_n[12])) ||
                                  (ADAPTER_PAGE && ~pins_n[15:8]==8'h20));
    wire access_wait = LOCAL_BYTE && events[11];
    assign timeout = EMPTY_EXPANSION && access_wait && resolved && !eligible;
    // Never use an unresolved accumulator as a ROM index or device byte.
    wire unknown_input = f0 && t[1] && (dispatch || exchange || io_call) && (^acc === 1'bx);
    // Strict research profile. Inspect the same byte span as the C
    // capture guard without generating extra RAM transactions. The first
    // 12 word addresses use bank zero and identity XY coordinates.
    wire [7:0] decimal_bytes[0:23];
    wire [23:0] unsafe_digit;
    for(genvar d=0;d<24;d=d+1) begin: check_digit
        for(genvar b=0;b<8;b=b+1)
`ifdef ISKRA_PACKED
            assign decimal_bytes[d][b]=ram.array.words[d/2][8*(d%2)+7-b];
`else
            assign decimal_bytes[d][b]=ram.array.banks[0].lanes[8*(d%2)+7-b].chip.bits[d/2];
`endif
        assign unsafe_digit[d]=(^decimal_bytes[d]===1'bx) ||
            (digit_trial==0 && (decimal_bytes[d][3:0]>9 || decimal_bytes[d][7:4]>9));
    end
    wire [7:0] selected_digits=(acc[3] ? unsafe_digit[23:16] : unsafe_digit[15:8]) >> ~acc[2:0];
    wire [7:0] destination_digits=unsafe_digit[7:0] & (8'hff >> ~acc[2:0]);
    wire decimal_guard=DECIMAL && gate && (data==8'h35 || data==8'h36 ||
        data==8'h3d || data==8'h3e) && ((^acc===1'bx) || |selected_digits || |destination_digits);
    assign blocked = decimal_guard || dec_invalid || (access_wait && !eligible && !timeout) || unknown_input;
    assign start_call = access_wait && eligible;
    wire call = start_call || (pending && !withdrawn);
    assign drop_call = !dec_busy && pending && answered && !withdrawn;
    assign pointer_reply = read_wait && indirect && period==0;
    assign consume = read_wait && !pointer_reply && (read_mode==READ_IDLE || read_mode==READ_PLUS);
    assign read_stop = read_wait && !pointer_reply && !consume;
    // Guard the settled bus before committing a ROM strobe.
    // AP may change on the operand or lookup commit while f0 remains high.
    // Check only the address sampled before that commit.
    wire rom_access = gate || (operand && !events[2]) || (lookup && !extended[0]);
    assign rom_hole = GUARD_ROM && rom_access && rom_valid!==1'b1;
    assign hold_cpu = (DECIMAL_TIMING ? dec_service : dec_busy) || unknown_input || io_pending || rom_hole || access_wait || pending || read_wait;
    // The pointer is a whole byte. Only the final transfer selects a field.
    wire [1:0] part = indirect && period==0 ? 0 : field;
    wire [7:0] store_byte = part==2 ? {~rio[3:0],4'hx} :
                            part==1 ? {4'hx,~rio[3:0]} : ~rio;
    wire [11:0] ram_address=dec_busy ? {7'b0,dec_address} : ~pins_n[11:0];
    wire base_pending,base_answer,extra_pending,extra_answer;
    wire [15:0] base_response,extra_response;
    wire second=!dec_busy && (pending ? extra_pending : start_call &&
                ((EXPANSION && !pins_n[12]) || (ADAPTER_PAGE && !pins_n[13])));
    assign pending=base_pending || extra_pending;
    assign answered=base_answer || extra_answer;
    assign response=extra_pending ? extra_response : base_response;
    p2_transaction ram(commit,clear,dec_busy ? dec_call : call && !second,ready,ram_address[11:1],
                       dec_busy ? dec_write : write,1'b0,ram_address[0],
                       {8'hxx,dec_busy ? dec_result : store_byte},dec_busy ? 2'b00 : part,
                       base_pending,base_answer,base_response);
    generate if (ADAPTER_PAGE) begin : external_page
        initial if (EXPANSION) $fatal(1,"select only one expansion");
        adapter_port port(commit,clear,call && second,ready,ram_address[7:0],write,
                          store_byte,part,address,extra_pending,extra_answer,extra_response);
    end endgenerate
    wire expansion_pending,expansion_answer;
    wire [15:0] expansion_response;
    generate if (!ADAPTER_PAGE) begin
        assign extra_pending=expansion_pending;
        assign extra_answer=expansion_answer;
        assign extra_response=expansion_response;
    end endgenerate
    p2_transaction expansion(commit,clear,call && second && !ADAPTER_PAGE,ready,ram_address[11:1],
                       write,1'b0,ram_address[0],{8'hxx,store_byte},part,
                       expansion_pending,expansion_answer,expansion_response);
    always @(posedge commit or posedge clear) begin
        if (clear) begin
            withdrawn <= 0;
            read_wait <= 0;
        end else begin
            if (drop_call) withdrawn <= 1;
            if (withdrawn) begin
                withdrawn <= 0;
                read_wait <= !write;
            end
            if (timeout) read_wait <= !write;
            if (consume || pointer_reply) read_wait <= 0;
        end
    end
    always @(posedge commit or posedge clear)
        if (clear) timed_out <= 0;
        else timed_out <= timeout;
    // Event bit positions match the independent circuit trace.
    wire [18:0] service_events = dec_busy ?
                                 {4'b0,answered,pending && !answered && ready,dec_call && !pending,12'b0} :
                                 {1'b0,consume,drop_call,1'b0,withdrawn,
                                  pending && !answered && ready,start_call,12'b0};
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
        end else if (hold_cpu) begin
            if (!blocked) events <= service_events;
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
    // Settle M2 and select zero before the load edge. AP changes the
    // ROM address during that edge, so only the strobe is registered.
    wire use_preset = lookup || index_ap || index_page;
    wire [7:0] preset_bus = index_page ? ~page_operand : index_ap ? index_n :
                            tab ? ~saved_ap : ~data;
    always @(posedge commit or negedge commit or posedge clear) begin
        if (clear || !commit || hold_cpu) drive <= 0;
        else begin
            drive <= pulses[8:0];
            selection <= sel;
            if (lookup || index_ap || index_page) begin
                drive[3] <= !index_page;
                drive[4] <= index_page;
                selection <= 0;
            end
        end
    end
    wire [13:0] top = {seq.d18_19[sp],seq.d20_21[sp]};
    sequencer #(.RESET_USP(1'b0)) seq(clear,reset_key,x30_low,drive[0],drive[1],drive[3],drive[4],
                  drive[5],drive[6],drive[7],drive[8] & ~address[13],
                  (drive[8] & address[13]),t3,use_preset ? 3'b000 : selection,use_preset ? preset_bus : m2,~data,
                  address,rgm,sp,usp,strobes);
endmodule
