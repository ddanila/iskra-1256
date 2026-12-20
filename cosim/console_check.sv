module console_check;
    reg commit=0,clear=0,contact=0,down=0,pending=0,ready=1,absent=0;
    reg [6:0] sw;
    reg [7:0] device=1,command=0,value=0;
    wire answer,armed,request,key_ready,reset_switch;
    wire [3:0] status,y;
    wire [7:0] data,mask;
    reg [9:0] read_index;
    reg [3:0] scan;
    reg dot_clk=0,load=0;
    wire pixel;
    wire [4:0] dots;
    wire [6:0] glyph,x,width;
    wire [31:0] bells;
    boot_devices dut(commit,clear,contact,sw,down,pending,ready,absent,device,command,value,
        answer,status,data,mask,armed,request,key_ready,reset_switch,
        read_index,scan,dot_clk,load,pixel,dots,glyph,x,width,y,bells);
    task pulse;
        begin #1; commit=1; #1; commit=0; #1; end
    endtask
    integer fd,i,j,k,n,mode,bitno,kind,a,b,st,d,m,ea,er,ek,reset,ew,ex,ey,eb;
    reg [7:0] want;
    initial begin
        #1; clear=1; #2; clear=0;
        if ($test$plusargs("keyboard")) begin
            fd=$fopen("build/trainer-rtl/keyboard.vec","r");
            if(!fd) $fatal(1,"keyboard vectors");
            n=0;
            while($fscanf(fd,"%d %d %d %d %d %d %d %d %d %d",kind,a,b,st,d,m,ea,er,ek,reset)==10) begin
                if(kind) begin
                    sw=a; down=b; #1; contact=1; #1; contact=0; #1;
                end else begin
                    command=a; value=b; pending=1; #1;
                    if(answer!==(st>=0) || (answer && (status!==st[3:0] || data!==d[7:0] || mask!==m[7:0])))
                        $fatal(1,"keyboard transaction %d cmd %d",n,a);
                    pulse(); pending=0;
                end
                if({armed,request,key_ready,reset_switch}!=={ea[0],er[0],ek[0],reset[0]})
                    $fatal(1,"key state at %d",n);
                n++;
            end
            if(!n || !$feof(fd)) $fatal(1,"bad keyboard input");
            absent=1; pending=1; command=13; pulse();
            if(answer || armed) $fatal(1,"absent device answered");
            $display("PASS keyboard contacts and replies");
        end else begin
            fd=$fopen("build/trainer-rtl/crt.vec","r");
            device=5; pending=1; command=9; value=65; ready=0; pulse();
            if(x!=0) $fatal(1,"write during stall");
            ready=1; command=15; pulse();
            if(!answer || status!=2 || x!=0) $fatal(1,"non-write command");
            command=9;
            for(mode=0;mode<2;mode++) begin
                if($fscanf(fd,"%d",n)!=1) $fatal(1,"vector count");
                for(i=0;i<n;i++) begin
                    if($fscanf(fd,"%d %d %d %d %d",value,ex,ey,ew,eb)!=5) $fatal(1,"CRT input");
                    pulse();
                    if(x!==ex[6:0] || y!==ey[3:0] || width!==ew[6:0] || bells!==eb)
                        $fatal(1,"control %h at %d",value,i);
                end
                for(i=0;i<1024;i++) begin
                    read_index=i; #1;
                    if($fscanf(fd,"%h",want)!=1 || glyph!==want[6:0]) $fatal(1,"cell %d",i);
                end
                for(i=0;i<ew/4;i++) for(j=0;j<12;j++) for(k=0;k<ew;k++) begin
                    read_index=64*i+k; scan=j; #1;
                    if($fscanf(fd,"%h",want)!=1 || dots!==want[4:0]) $fatal(1,"dots %d %d %d",i,j,k);
                    load=1; dot_clk=1; #1; dot_clk=0; #1; load=0;
                    for(bitno=4;bitno>=0;bitno--) begin
                        dot_clk=1; #1; dot_clk=0; #1;
                        if(pixel!==want[bitno]) $fatal(1,"serial pixel %d",bitno);
                    end
                end
            end
            $display("PASS terminal controls, scrolling, cells and serial pixels");
        end
    end
endmodule
