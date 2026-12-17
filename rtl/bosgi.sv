// 3.093.354 Э3 D16..D20. pin[0] = pin 12, low lights a dot.
// Model the common open collector bus and D17 mux independently of C.
// Address and sync inputs below are logical, not physical clock phases.
module bosgi(
  input wire [6:0] code,
  input wire [3:0] scan,
  input wire [9:0] read_address, cursor_address,
  input wire cursor_enable,
  output wire [4:0] dots
);
  reg [3:0] rom [0:1023];
  initial $readmemh("build/bosgi/masks.hex", rom);
  wire [1:0] sel = code[6:5];
  wire [2:0] b = scan[2:0] - 3'd1;
  wire [7:0] a = {code[4:0], b};
  wire [3:0] d18 = sel == 3 ? rom[{2'd2,a}] : 4'hf;
  wire [3:0] d19 = sel == 2 ? rom[{2'd1,a}] : 4'hf;
  wire [3:0] d20 = sel == 1 ? rom[{2'd0,a}] : 4'hf;
  wire [3:0] pins = d18 & d19 & d20;
  wire [3:0] d16 = rom[{2'd3,a}];
  wire fifth = sel == 3 ? d16[2] : sel == 2 ? d16[1] : sel == 1 ? d16[0] : 1'b1;
  wire [4:0] glyph = ~{pins[0],pins[1],pins[2],pins[3],fifth};
  // Provisional pitch and underline. ПАК compares the visible cell address.
  wire cursor = cursor_enable && read_address == cursor_address;
  assign dots = scan == 10 && cursor ? 5'h1f :
                scan >= 2 && scan <= 8 ? glyph : 5'b0;
endmodule

// 2.050.007 Э3 D2 К155ИР1 and D3.2 at logical dot boundaries.
// Parallel stages take 4РС..1РС. The serial input supplies 5РС.
// load and clk stand for resolved strobes, with blanking and ГрИ inactive.
module bosgi_shift(input wire clk, load, input wire [4:0] dots, output reg pixel);
  reg [3:0] d2_n;
  always @(posedge clk) begin
    pixel <= ~d2_n[3];
    if (load)
      d2_n <= ~dots[4:1];
    else
      d2_n <= {d2_n[2:0], ~dots[0]};
  end
endmodule
