// Exercise the service protocol without depending on firmware coverage.
module decimal_check;
    reg commit=0,clear=0,start=0,subtract,pending=0,answered=0;
    reg [7:0] control,response;
    wire busy,call,write,low,high,flag,finish,invalid;
    wire [4:0] address;
    wire [7:0] result;
    wire [15:0] strobe=0;
    wire service,carry225;
    reg [1:0] trial=0;
    decimal_transfer dut(.*);
    task pulse;
        begin #1; commit=1; #1; commit=0; #1; end
    endtask
    task launch(input sub,input [7:0] acc);
        begin
            subtract=sub; control=acc; start=1; pulse(); start=0; #1;
        end
    endtask
    task transfer(input [4:0] addr,input wr,input [7:0] data,input last);
        begin
            if({busy,call,address,write}!=={2'b11,addr,wr}) $fatal(1,"request %h",addr);
            pending=1; pulse(); pulse();
            if({call,address,write}!=={1'b1,addr,wr} || (wr && result!==data))
                $fatal(1,"stalled transfer %h result %h",addr,result);
            response=wr ? 8'hxx : data; answered=1; #1;
            if({finish,invalid}!=={last,1'b0}) $fatal(1,"answer %h",addr);
            pulse(); pending=0; answered=0; #1;
        end
    endtask
    task digits(input [4:0] src,dst,input [7:0] a,b,expected,input w1,w2,last);
        begin
            transfer(src,0,b,0);
            transfer(dst,0,a,0);
            if({low,flag}!=={1'b1,w1}) $fatal(1,"units flag");
            pulse();
            if({high,flag}!=={1'b1,w2}) $fatal(1,"tens flag");
            pulse();
            transfer(dst,1,expected,last);
            if(busy!==!last) $fatal(1,"completion");
        end
    endtask
    initial begin
        clear=1; pulse(); clear=0;
        launch(0,8'hxx);
        if(busy!==0) $fatal(1,"unknown control");
        launch(0,8'h8e);
        pending=1; answered=1; response=8'h0a; #1;
        if(!invalid) $fatal(1,"bad digit");
        pulse(); response=8'hx0; #1;
        if(!invalid) $fatal(1,"unknown digit");
        for(integer mode=1;mode<=2;mode++) begin
            trial=mode; #1;
            if(invalid!==1) $fatal(1,"trial accepted unknown");
        end
        trial=0;
        pending=0; answered=0; #1;
        digits(14,0,8'h99,0,0,1,1,0);
        digits(15,1,8'h11,8'h22,8'h34,0,0,1);
        launch(1,8'h0e);
        digits(14,0,0,1,8'h99,0,0,0);
        digits(15,1,8'h10,0,8'h09,0,1,1);
        launch(1,8'h07);
        digits(23,0,8'h10,1,8'h09,0,0,1);
        $display("PASS decimal requests, stalls, carry, borrow and W2");
        $finish;
    end
endmodule
