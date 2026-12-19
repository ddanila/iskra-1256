// Device 1 subset of 3.040.259 ТО table 1 and device 5 byte sink.
// Missing devices complete without Ответ. Only the host drives S2.
module boot_devices(input commit,clear,s2,pending,ready,absent,
                    input [7:0] device,command,out_byte,
                    output reg answered,output reg [3:0] status,
                    output reg [7:0] data,mask,
                    output reg armed,request,key_ready);
    reg irq_enable,selected;
    reg [7:0] code;
    wire keyboard=command==0 ? out_byte==1 : selected;
    always @* begin
        answered=!absent && (keyboard || device==5);
        status=0; data=0; mask=0;
        if (answered && device==5) status=2;
        if (answered && device==1) case (command)
            0: status=request ? 6 : 2;
            1,2: status=2;
            13: status=1;
            4: begin
                status=armed ? 1 : 2;
                if (!armed && key_ready) begin data=code; mask=255; end
            end
            15: begin status=2; mask=128; end
            default: status=0;
        endcase
    end
    always @(posedge commit or posedge clear or posedge s2) begin
        if (clear) {armed,request,key_ready,irq_enable,selected,code} <= 0;
        else if (s2 && armed) begin
            code<=8'd2-1; // unshifted contact number minus one
            key_ready<=1; armed<=0; request<=irq_enable; irq_enable<=0;
        end else if (pending && ready && !absent && command==0) begin
            selected<=keyboard;
        end else if (pending && ready && answered && device==1) case (command)
            1: {armed,request,key_ready,irq_enable,selected,code} <= 0;
            2: irq_enable<=1;
            13: if (!key_ready) begin armed<=1; request<=0; end
            4: if (!armed && key_ready) begin request<=0; key_ready<=0; end
        endcase
    end
endmodule
