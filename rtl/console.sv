// Transaction-level 007-30, 3.040.259 TO table 1. Contact strobes occur
// between bus commits. The Reset switch has its own output.
module keyboard_007(input commit,clear,contact,input [6:0] sw,input down,
    input complete,input [7:0] command,out_byte,
    output wire selected_now,reset_switch,output reg armed,request,key_ready,
    output reg [3:0] status,output reg [7:0] data,mask);
    reg [111:1] held;
    reg selected,locked,irq_enable;
    reg [7:0] code;
    assign reset_switch=held[108];
    assign selected_now=command==0 ? out_byte==1 : selected;
    always @* begin
        status=0; data=0; mask=0;
        if (selected_now) case(command)
            0: status=request ? 6 : 2;
            1,2: status=2;
            13: status=1;
            4: begin
                status=armed ? 1 : 2;
                if (!armed && key_ready) begin data=code; mask=255; end
            end
            15: begin status=2; data={held[111],7'b0}; mask=128; end
            default: status=0;
        endcase
    end
    always @(posedge commit or posedge clear or posedge contact) begin
        if(clear) begin
            held<=0;
            {armed,request,key_ready,irq_enable,selected,locked,code}<=0;
        end else if(contact) begin
            if(sw>0 && sw<=111 && held[sw]!=down) begin
                held[sw]<=down;
                if(!down && sw==109) locked<=0;
                if(down && sw==110) locked<=1;
                if(down && sw<108 && armed) begin
                    code<={held[109] | locked,sw-7'd1};
                    key_ready<=1; armed<=0; request<=irq_enable; irq_enable<=0;
                end
            end
        end else if(complete) begin
            if(command==0) selected<=selected_now;
            else if(selected) case(command)
                1: {armed,request,key_ready,irq_enable,selected,locked,code}<=0;
                2: irq_enable<=1;
                // Reselecting a pending interrupt preserves its code.
                13: if(!key_ready) begin armed<=1; request<=0; end
                4: if(!armed && key_ready) begin request<=0; key_ready<=0; end
                default: ;
            endcase
        end
    end
endmodule

// Logical CRT terminal, programming appendix table 19. Fixed 64-cell
// stride. x == width means deferred wrap. No physical video clock implied.
module crt_terminal(input commit,clear,write,input [7:0] value,
    input [9:0] read_index,input [3:0] scan,input cursor_enable,
    input dot_clk,load,output wire pixel,output wire [4:0] dots,
    output wire [6:0] glyph,output reg [6:0] x,width,output reg [3:0] y,
    output reg [31:0] bells);
    reg [6:0] chars[0:1023];
    assign glyph=chars[read_index];
    wire [4:0] rom_dots;
    bosgi generator(glyph,scan,read_index,{y,x[5:0]},cursor_enable && x<width,rom_dots);
    // Service marker is a display convention outside the ROM banks.
    assign dots=glyph==25 && scan>=3 && scan<=7 ?
        (scan==5 ? 31 : (scan==4 || scan==6) ? 14 : 4) :
        (glyph==32 && scan!=10 ? 0 : rom_dots);
    bosgi_shift serializer(dot_clk,load,dots,pixel);
    task blank;
        integer i;
        begin
            for(i=0;i<1024;i=i+1) chars[i]=32;
            x=0; y=0;
        end
    endtask
    task advance;
        integer i;
        begin
            if(y==(width==32 ? 7 : 15)) begin
                for(i=0;i<y*64;i=i+1) chars[i]=chars[i+64];
                for(i=y*64;i<y*64+64;i=i+1) chars[i]=32;
            end else y=y+1;
        end
    endtask
    wire [6:0] c=value[6:0];
    always @(posedge commit or posedge clear) begin
        if(clear) begin width=64; bells=0; blank(); end
        else if(write) case(c)
            1: begin x=0; y=0; end
            3: blank();
            7: bells=bells+1;
            8: if(x!=0) x=x-1; else if(y!=0) begin y=y-1; x=width-1; end
            10: begin if(x==width) x=0; advance(); end
            12: if(y!=0) y=y-1;
            13: x=0;
            14,15: begin width=c==14 ? 32 : 64; blank(); end
            default: if(c==9 || c==25 || c>=32) begin
                if(x==width) begin x=0; advance(); end
                if(c!=9) chars[{y,x[5:0]}]=c;
                x=x+1;
            end
        endcase
    end
endmodule
