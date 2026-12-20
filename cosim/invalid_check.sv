// Feed a single pair through the same sequencer used for the two forks.
// Reference arithmetic uses signed integers, including for invalid digits.
module invalid_check;
    reg commit=0,clear=0,start=0,sub,cin,pending=0,answered=0;
    reg [7:0] a,b,response;
    wire [7:0] result[1:2];
    wire [2:1] call,write,low,high,flag,finish,invalid;
    for(genvar t=1;t<=2;t++) begin
        decimal_transfer dut(commit,clear,start,sub,{cin,7'h0f},pending,answered,response,
            ,call[t],write[t],low[t],high[t],flag[t],finish[t],invalid[t],,result[t],16'b0,,,t[1:0]);
    end
    task pulse;
        begin #1; commit=1; #1; commit=0; end
    endtask
    integer i,sign,v,u,x,y,fd,different;
    reg c,d,valid;
    initial begin
        fd=$fopen("build/decimal-invalid/rails.tsv","w");
        if(fd==0) $fatal(1,"output");
        $fdisplay(fd,"sub\tin\ta\tb\tslice\tbyte\tw1\tw2\tvalid");
        different=0;
        clear=1; pulse(); clear=0;
        for(i=0;i<262144;i++) begin
            {sub,cin,a,b}=i[17:0];
            sign=sub ? -1 : 1;
            v=int'(a[3:0])+sign*(int'(b[3:0])+int'(cin));
            c=sub ? v<0 : v>9;
            u=int'(a[7:4])+sign*(int'(b[7:4])+int'(c));
            d=sub ? u<0 : u>9;
            x=((v+sign*6*c)&15) | ((u+sign*6*d)<<4);
            y=int'(a)+sign*(int'(b)+int'(cin)+6*c+96*d);
            valid=a[3:0]<=9 && a[7:4]<=9 && b[3:0]<=9 && b[7:4]<=9;
            start=1; pulse(); start=0;
            pending=1; answered=1; response=b; pulse(); response=a; pulse();
            pending=0; answered=0; #1;
            if(low!==3 || flag!=={2{sub^c}}) $fatal(1,"low %h",i);
            pulse(); #1;
            if(high!==3 || flag!=={2{sub^d}}) $fatal(1,"high %h",i);
            pulse(); #1;
            if(write!==3 || call!==3 || result[1]!==x[7:0] || result[2]!==y[7:0] ||
               (valid && result[1]!==result[2])) $fatal(1,"store %h %h %h",i,result[1],result[2]);
            if(result[1]!=result[2]) different++;
            $fdisplay(fd,"%b\t%b\t%h\t%h\t%h\t%h\t%b\t%b\t%b",sub,cin,a,b,result[1],result[2],sub^c,sub^d,valid);
            pending=1; answered=1; #1;
            if(finish!==3 || invalid!==0) $fatal(1,"finish %h",i);
            pulse(); pending=0; answered=0;
        end
        $fclose(fd);
        if(different==0) $fatal(1,"no discriminators");
        $display("PASS byte sweep, %0d invalid inputs distinguish trials",different);
        $finish;
    end
endmodule
