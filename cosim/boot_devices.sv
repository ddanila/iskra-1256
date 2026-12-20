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
    integer reset_polls,print_delay,byte_polls,rewind_polls,bad_frame,loss_at,disconnect_after;
    integer mounted=0,file_in;
    reg printer,tape,paper_out,at_start,protected_media;
    string medium_path;
    wire [3:0] print_status,tape_status;
    wire [7:0] tape_data;
    wire accepted,connected;
    wire printing=printer && device==12;
    wire drive=tape && device[6:0]==8 && connected;
    daro_015 daro(commit,clear,complete && printing,paper_out,reset_polls,print_delay,
                  command,print_status,accepted);
    cassette_p12 transport(commit,clear,complete && drive,command,out_byte,byte_polls,
        rewind_polls,bad_frame,loss_at,disconnect_after,at_start,protected_media,mounted,
        connected,tape_status,tape_data);
    initial begin
        printer=$test$plusargs("daro"); tape=$test$plusargs("p12");
        paper_out=$test$plusargs("paper_out");
        protected_media=$test$plusargs("protected_media"); at_start=$test$plusargs("at_start");
        if(!$value$plusargs("reset_polls=%d",reset_polls)) reset_polls=0;
        if(!$value$plusargs("print_delay=%d",print_delay)) print_delay=0;
        if(!$value$plusargs("byte_polls=%d",byte_polls)) byte_polls=0;
        if(!$value$plusargs("rewind_polls=%d",rewind_polls)) rewind_polls=0;
        if(!$value$plusargs("bad_frame=%d",bad_frame)) bad_frame=0;
        if(!$value$plusargs("loss_at=%d",loss_at)) loss_at=0;
        if(!$value$plusargs("disconnect_after=%d",disconnect_after)) disconnect_after=0;
        if($value$plusargs("mount=%s",medium_path)) begin
            file_in=$fopen(medium_path,"rb");
            if(!file_in) $fatal(1,"mount");
            mounted=$fread(transport.media_bytes,file_in);
            if(!mounted || $fgetc(file_in)!=-1) $fatal(1,"invalid media_bytes");
            $fclose(file_in);
        end
    end
    always @(posedge commit) if(accepted) $display("P %02h",out_byte);
    final begin: dump_media
        integer i;
        begin
            if(tape) begin
                $display("T %0d %0d %0d %0d %0d",transport.length,transport.position,transport.last,transport.reading,transport.writing);
                for(i=0;i<transport.length;i=i+1) $display("B %02h",transport.media_bytes[i]);
            end
            if(printer) $display("R %0d",daro.busy);
        end
     end
    assign answered=!absent && (selected || device==5 || printing || drive);
    assign status=!answered ? 0 : device==5 ? 2 : printing ? print_status : drive ? tape_status : key_status;
    assign data=drive && answered ? tape_data : answered && device==1 ? key_data : 0;
    assign mask=drive && answered ? 255 : answered && device==1 ? key_mask : 0;
    crt_terminal crt(commit,clear,complete && device==5 && command==9,out_byte,
                     read_index,scan,1'b1,dot_clk,load,pixel,dots,glyph,x,width,y,bells);
endmodule
