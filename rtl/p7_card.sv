// Standalone synchronous card. Buffer a low on each *_n output with
// a non-inverting open-drain driver. 24 MHz local oscillator assumed.
// Require two synchronizer stages and agreement on the address.
// Configuration and oscillator must be stable before first CPU call.
// FIRMWARE is what the card holds beside the monitor.
module p7_card #(parameter FIRMWARE="p7") (input clock, power, call_n, input [14:0] address_n,
               output [7:0] data_n, output reply_n);
    reg [7:0] monitor[0:8191],rom[0:16383],present[0:16383],ram[0:8191];
    initial begin
        $readmemh("build/slot/monitor.hex",monitor);
        $readmemh({"build/slot/",FIRMWARE,".hex"},rom);
        $readmemh({"build/slot/",FIRMWARE,"-valid.hex"},present);
    end
    reg [14:0] pins,previous;
    reg [1:0] sync;
    reg busy,drive,ack;
    wire accept=!power && !busy && !call_n && &sync && pins==previous && pins[14];
    wire [13:0] a=~pins[13:0];
    wire [12:0] index;
    wire [7:0] value;
    wire store,firmware,readback;
    p7_slot controller(clock,power,!accept,pins,index,value,store,firmware,readback,);
    reg [7:0] code,system_byte,loader_byte;
    reg system_valid;
    always @(posedge clock) begin
        pins<=address_n; previous<=pins;
        if(store) ram[index]<=value;
        if(accept) begin
            code<=ram[index];
            system_byte<=rom[a];
            system_valid<=|present[a];
            loader_byte<=monitor[a[12:0]];
        end
    end
    reg [1:0] source;
    reg latched;
    always @(posedge clock or posedge power)
        if(power) begin
            sync<=0; busy<=0; drive<=0; ack<=0; latched<=0;
            source<=0;
        end else begin
            sync<={sync[0],!call_n};
            if(call_n) begin
                busy<=0; drive<=0; ack<=0; latched<=0;
            end else if(accept) begin
                busy<=1; latched<=1;
                source<=firmware ? 3 : readback || a[13] ? 2 : a[13:7]==7'h0f ? 1 : 0;
            end else if(latched) begin
                drive<=source!=3 || system_valid;
                ack<=drive;
            end
        end
    wire [7:0] data=source==3 ? system_byte : source==2 ? code : source==1 ? 0 : loader_byte;
    assign data_n=(power || call_n || !drive) ? 8'hff : ~data;
    assign reply_n=power || call_n || !ack;
endmodule
