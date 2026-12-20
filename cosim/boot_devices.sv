// External device bus. Device 5 acknowledges commands, only 09 writes.
module boot_devices(input commit,clear,contact,input [6:0] sw,input down,
                    input pending,ready,absent,input [7:0] device,command,out_byte,
                    output wire answered,output wire [3:0] status,
                    output wire [7:0] data,mask,
                    output wire armed,request,key_ready,reset_switch,
                    input [9:0] read_index,input [3:0] scan,input dot_clk,load,
                    output wire pixel,output wire [4:0] dots,output wire [6:0] glyph,x,width,
                    output wire [3:0] y,output wire [31:0] bells);
    wire selected;
    wire [3:0] key_status;
    wire [7:0] key_data,key_mask;
    wire complete=pending && ready && !absent;
    keyboard_007 keyboard(commit,clear,contact,sw,down,complete,command,out_byte,
                         selected,reset_switch,armed,request,key_ready,key_status,key_data,key_mask);
    assign answered=!absent && (selected || device==5);
    assign status=!answered ? 0 : device==5 ? 2 : key_status;
    assign data=answered && device==1 ? key_data : 0;
    assign mask=answered && device==1 ? key_mask : 0;
    crt_terminal crt(commit,clear,complete && device==5 && command==9,out_byte,
                     read_index,scan,1'b1,dot_clk,load,pixel,dots,glyph,x,width,y,bells);
endmodule
