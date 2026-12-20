// 015-30 table 3. Delay inputs count polls, not wall-clock cycles.
module daro_015(input commit,clear,complete,paper_out,
                input [31:0] reset_polls,byte_polls,input [7:0] cmd,
                output reg [3:0] status,output accepted);
    reg [31:0] busy;
    wire printing=cmd==8 || cmd==9 || cmd==10;
    assign accepted=complete && printing && !paper_out && !busy;
    always @* begin
        status=0;
        if(!cmd) status=2;
        else if(!paper_out) begin
            if(cmd==1 || printing) status=1;
            if(cmd==4) status=busy ? 1 : 2;
        end
    end
    always @(posedge commit or posedge clear)
        if(clear) busy<=0;
        else if(complete && !paper_out) begin
            if(cmd==1) busy<=reset_polls;
            if(cmd==4 && busy) busy<=busy-1;
            if(accepted) busy<=byte_polls;
        end
endmodule

// П12 forward transfer trial, 3.030.002 ТО tables 10 and 11.
// Each command is committed once. Poll completion advances the media_bytes.
module cassette_p12 #(parameter CAPACITY=8192)(
    input commit,clear,complete,input [7:0] cmd,out_byte,
    input [31:0] byte_polls,rewind_polls,bad_frame,loss_at,disconnect_after,
    input at_start,protected_media,input [31:0] mounted,
    output connected,output reg [3:0] status,output reg [7:0] data);
    reg [7:0] media_bytes[0:CAPACITY-1];
    reg [31:0] length,position,requests,transfers,frame,busy,rewinding;
    reg ready,beginning,moving,reading,writing;
    reg [7:0] pending,send,received;
    reg [3:0] last;
    assign connected=!disconnect_after || requests<disconnect_after;
    wire transfer=cmd==8 || cmd==9 || cmd==12 || cmd==13;
    wire home=moving && !reading && !writing && !rewinding;
    wire malformed=reading && frame==bad_frame;
    always @* begin
        status=2; data=0;
        if(cmd==15) data={3'b0,protected_media,moving && !home,1'b0,beginning || home,ready};
        if(transfer) status=1;
        if(cmd==4) begin
            if(busy) status=1;
            else begin
                data=received;
                status=last;
                if(pending) begin
                    if(malformed) status=3;
                    else if((reading && position==length) || (writing && position==CAPACITY)) status=1;
                    else begin
                        status=2;
                        if(pending==13) data=media_bytes[position];
                    end
                end
            end
        end
    end
    always @(posedge commit or posedge clear) begin
        if(clear) begin
            length<=mounted; position<=0; requests<=0; transfers<=0;
            frame<=0; busy<=0; rewinding<=0;
            ready<=1; beginning<=at_start; moving<=0; reading<=0; writing<=0;
            pending<=0; send<=0; received<=0; last<=0;
        end else if(complete && connected) begin
            requests<=requests+1;
            if(cmd==11) begin
                pending<=0; frame<=0; beginning<=0; last<=2;
                rewinding<=out_byte==15 && ready ? rewind_polls : 0;
                reading<=out_byte==12 && ready;
                writing<=out_byte==4 && ready && !protected_media;
                moving<=ready && (out_byte==15 || out_byte==12 || (out_byte==4 && !protected_media));
            end else if(cmd==15 && moving && !reading && !writing) begin
                if(rewinding) rewinding<=rewinding-1;
                else begin moving<=0; beginning<=1; position<=0; end
            end else if(transfer) begin
                if(pending || !(cmd<12 ? writing : reading)) $fatal(1,"unsupported P12 transfer %h",cmd);
                transfers<=transfers+1;
                if(transfers+1==loss_at) begin ready<=0; moving<=0; reading<=0; writing<=0; end
                else begin
                    frame<=frame+1; pending<=cmd; busy<=byte_polls; send<=out_byte; last<=1;
                end
            end else if(cmd==4) begin
                if(busy) busy<=busy-1;
                else if(pending) begin
                    last<=status; pending<=0;
                    if(status==2 && (writing || pending==13)) begin
                        if(writing) begin media_bytes[position]<=send; length<=position+1; end
                        else received<=data;
                        position<=position+1;
                    end
                end
            end else if(cmd!=0 && cmd!=15) $fatal(1,"unsupported P12 command %h",cmd);
        end
    end
endmodule
