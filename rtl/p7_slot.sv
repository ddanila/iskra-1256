// One pulse per qualified call, after the address settles. No CPU-side
// knowledge of instructions, registers, RAM, keyboard reset or lookup kind.
module p7_slot(input sample, power, call_n, input [14:0] address_n,
               output [11:0] index, output [7:0] value, output store,
               output firmware, output readback, output selected);
    wire [14:0] a=~address_n;
    wire [7:0] token=a[7:0];
    reg [11:0] cursor;
    reg [3:0] low;
    reg prefix,returning,stock;
    assign firmware=stock || (returning && a==0);
    localparam LOCK=0, KEY=1, OPEN=2, HALF=3, ADDR1=4, ADDR2=5, EXIT=6;
    reg [2:0] state;
    assign selected=!call_n && !a[14];
    wire command=selected && !firmware && prefix && a[13:7]==7'h0f;
    assign index=command ? (token==8'hf5 ? cursor-12'd1 : cursor) : a[11:0];
    assign value={token[3:0],low};
    assign store=command && state==HALF && token[7:4]==9;
    assign readback=command && state==OPEN && (token==8'hf4 || token==8'hf5);
    always @(posedge sample or posedge power)
        if(power) begin
            state<=LOCK; cursor<=0; low<=0; prefix<=0;
            stock<=0; returning<=0;
        end else if(selected && !stock) begin
            prefix<=a==15'h700;
            if(a==0 || a==15'h100) begin
                state<=LOCK;
                stock<=returning && a==0;
                returning<=0;
            end else if(prefix && !command) begin
                state<=LOCK; returning<=0;
            end else if(command) begin
                state<=LOCK;
                returning<=0;
                if(token==8'hf1) state<=KEY;
                else if(token==8'hf6 && state==LOCK) state<=EXIT;
                else if(state==EXIT && token==8'hf7) returning<=1;
                else if(state==KEY && token==8'hf2) begin state<=OPEN; cursor<=0; end
                else if(state==OPEN) case(token[7:4])
                    8: begin low<=token[3:0]; state<=HALF; end
                    10: begin cursor[3:0]<=token[3:0]; state<=ADDR1; end
                    15: if(readback) state<=OPEN;
                    default: state<=LOCK;
                endcase
                else if(state==ADDR1 && token[7:4]==11) begin
                    cursor[7:4]<=token[3:0]; state<=ADDR2;
                end else if(state==ADDR2 && token[7:4]==12) begin
                    cursor[11:8]<=token[3:0]; state<=OPEN;
                end else if(store) begin cursor<=cursor+1'b1; state<=OPEN; end
            end
        end
endmodule
