// 3.048.115 ТО fig. 7. One edge per 3 us phase after acquisition.
// Digital comparator experiment. The host bus is tested in analog.sv.
module analog_sar(input clk, reset, held, tolerance, input [5:0] selector,
                  input signed [31:0] mv, output reg [5:0] active,
                  output reg [3:0] phase, output reg [9:0] code, sample,
                  output reg [8:0] trial);
    wire [31:0] magnitude = mv < 0 ? -mv : mv;
    wire [31:0] scaled = active[5] ? (magnitude + (tolerance ? 5 : 0))/10 : magnitude;
    wire keep = scaled >= trial;
    always @(posedge clk)
        if (reset) begin
            phase <= 0; active <= 0; code <= 0; trial <= 0; sample <= 0;
        end else begin
            phase <= phase+1'b1;
            case (phase)
                0: begin active <= selector; code <= 0; trial <= 0; end
                2: begin code[9] <= mv < 0; trial <= 256; end
                5,6,7,8,9,10,11,12,13: begin
                    code[13-phase] <= keep;
                    if (phase==13) trial <= 0;
                    else begin
                        trial[13-phase] <= keep;
                        trial[12-phase] <= 1;
                    end
                end
                15: if (!held) sample <= code;
            endcase
        end
endmodule
