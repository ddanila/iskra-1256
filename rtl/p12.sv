// 3.055.146 Э3. Each enable is one settled change of the physical pins
// or one processor transaction. The 10 kHz input is a separate event.
// Logical equivalents of the ИР1 sections, with Q4 at bit zero.
module p12_ir1(input wire step, clear, load, shift, serial,
               input wire [3:0] parallel, output reg [3:0] q);
  always @(posedge step)
    if(clear) q <= 0;
    else if(load) q <= parallel;
    else if(shift) q <= {serial,q[3:1]};
endmodule

module p12 #(parameter bit FILL=0)(input wire step, input wire [4:0] action, input wire [7:0] im_out,
           output reg [9:0] reply, output reg [1:0] write_n,
           output wire [7:0] rg1, rg2, output wire [3:0] count,
           output reg [2:0] divider, output reg [3:0] request,
           output reg [1:0] status, output wire marker, output reg d6_1,d6_2, output wire [5:0] controls);
  // D28 ИД3, low true strobes. The CPU routes calls after selection.
  wire [15:0] mk_n = ~(16'b1 << action);
  wire address = im_out[6:0]==7'h08;
  reg [7:0] sense;
  reg [3:0] motion;
  wire mode = !mk_n[11];
  wire clear = action==19 || !mk_n[1] ||
               (mode && (im_out!=motion || im_out==0 || im_out==8));
  wire read_mode = motion[3:1]==3'b110;
  wire record_mode = motion==4;
  // D8/D12 motion decode to asserted X3:5,4 and X1:9,7,2,1.
  assign controls = {motion==15,motion==14,read_mode,record_mode,
                     motion==13,motion==12 || record_mode};
  wire inhibit = action==18 && (!im_out[0] || (record_mode && im_out[4]));
  wire wr = !mk_n[8] || !mk_n[9];
  wire rd = !mk_n[12] || !mk_n[13];
  reg active, leader;
  wire accept = wr && !request && !(active && !mk_n[8]);
  wire load1 = accept && record_mode && sense[0] && !sense[4];
  wire start = load1 && !active;
  wire listen = rd && !request && read_mode && sense[0];

  // D27 ИЕ2 /5. D31 ИЕ6 represented by remaining slots and the
  // handoff latch. Borrow selects the tenth slot (separator).
  reg [3:0] remaining;
  reg handoff;
  wire borrow = remaining==0;

  // D3.4, D4.3, D5.3, D22. Keep overlap until both lines return high.
  reg pulse, separated, one;
  wire both_low, any_low;
  nor d3_4(both_low,im_out[1],im_out[0]);
  nand d5_3(any_low,im_out[1],im_out[0]);
  wire sample_pins = action==16 && request[3:1]==3'b110;
  wire release_pulse = sample_pins && !any_low && pulse;
  wire shift1 = release_pulse && request[0] && !separated && !borrow;
  wire finish = release_pulse && !shift1;
  wire good = separated && (!request[0] || borrow);
  wire copy = finish && good && request[0];

  assign count = handoff ? 10 : 9-remaining;
  wire tick = action==17;
  wire cell_edge = tick && active && divider==4;
  wire load2 = cell_edge && handoff && |request;
  wire data_edge = cell_edge && !leader && !handoff;
  wire shift2 = data_edge && !borrow;
  wire separator = data_edge && borrow;

  // D40.10 to D41.1, then D41.10 (33) to D6.1. B1 is the
  // low-order input on D40 and the high-order input on D42.
  wire [7:0] load_bus, serial_bus;
  for(genvar i=0;i<8;i=i+1) begin: wiring
    assign load_bus[i] = im_out[7-i];
    assign rg1[i] = serial_bus[7-i];
  end
  p12_ir1 d40(step,clear,load1,shift1,one,load_bus[7:4],serial_bus[7:4]);
  p12_ir1 d41(step,clear,load1,shift1,serial_bus[4],load_bus[3:0],serial_bus[3:0]);
  // D42/43 shift after serial output. Load and first strobe coincide
  // in this event representation, so the first bit bypasses the stages.
  wire [7:0] parallel2 = load2 ? {FILL,rg1[7:1]} : rg1;
  p12_ir1 d42(step,clear,copy|load2,shift2,FILL,parallel2[7:4],rg2[7:4]);
  p12_ir1 d43(step,clear,copy|load2,shift2,rg2[4],parallel2[3:0],rg2[3:0]);
  // Net 31 carries the complemented serial bit. D9.3 also drives
  // D9.4 pin 13. Low borrow (47) enables both final NANDs at +42.
  wire net31_n = !(load2 ? rg1[0] : rg2[0]);
  wire net47_n = !separator;
  wire net115,net117;
  p12_steer gates(net31_n,net47_n,load2 || data_edge,net115,net117);

  // D23..26 КП2 pairs. Net 31 and D6.2 change roles in reverse.
  wire [7:0] forward = {rg2[1],rg2[2],rg2[3],rg2[4],rg2[5],rg2[6],rg2[7],d6_2};
  wire [7:0] data = motion==12 ? forward : rg2;
  assign marker = motion==13 ? d6_2 : rg2[0];
  always @* begin
    reply = 10'h200;
    if(!mk_n[4]) reply = {status,data};
    else if(!mk_n[15]) reply = {2'd2,sense[7:6],marker,sense[4:0]};
    else if(rd || wr) reply = 10'h100;
    else if(!action[4] && !mode && mk_n[1] && (mk_n[0] || !address)) reply = 0;
  end

  always @(posedge step) begin
    if(action==18) sense <= im_out;
    if(clear) begin
      motion <= mode ? im_out[3:0] : 0;
      request <= 0;
      status <= 2;
      remaining <= 9;
      handoff <= 0;
      pulse <= 0;
      separated <= 0;
      one <= 0;
      d6_1 <= 0;
      d6_2 <= 0;
      divider <= 0;
      write_n <= 3;
      active <= 0;
      leader <= 0;
    end else if(inhibit) begin
      active <= 0;
      leader <= 0;
      request <= 0;
      pulse <= 0;
      separated <= 0;
      write_n <= 3;
    end else begin
      if(accept || (rd && !request)) status <= 1;
      if(load1 || listen) request <= action[3:0];
      if(listen || start || finish) begin
        remaining <= 9;
        handoff <= start && !mk_n[9];
      end
      if(start) begin
        active <= 1;
        leader <= !mk_n[8];
        divider <= 0;
        write_n <= !mk_n[8] ? 0 : 3;
      end
      if(sample_pins) begin
        pulse <= any_low;
        separated <= any_low && (both_low || separated);
        if(any_low) one <= !im_out[0];
      end
      if(shift1) d6_1 <= serial_bus[0];
      if(copy) d6_2 <= d6_1;
      if(finish || load2) begin
        status <= finish && !good ? 3 : 2;
        request <= 0;
      end
      if(shift1 || (cell_edge && !handoff)) begin
        if(borrow) handoff <= 1;
        else remaining <= remaining-1;
      end
      if(tick) begin
        if(active) divider <= cell_edge ? 0 : divider+1;
        if(cell_edge && handoff) begin
          leader <= 0;
          active <= |request;
          handoff <= 0;
          remaining <= load2 ? 8 : 9;
        end
        write_n <= {net117,net115};
      end
    end
  end
endmodule

module p12_steer(input net31_n,net47_n,strobe,output net115,net117);
  wire enable_one, enable_zero;
  nand d9_3(enable_one, net31_n, net47_n);
  nand d9_4(enable_zero, enable_one, net47_n);
  nand pin8(net115, strobe, enable_one);
  nand pin12(net117, strobe, enable_zero);
endmodule
