// Connector calls only. Exercise synchronous RAM, stretched requests,
// stale addresses, firmware lockout, and all 8192 byte destinations.
module slot_check;
    reg clock=0,power=0,call_n=1;
    reg [14:0] address_n='1;
    wire [7:0] data_n;
    wire reply_n;
    p7_card card(.*);
    integer stores=0,i,j;
    always @(posedge clock) if(card.store) stores=stores+1;
    task pulse;
        begin #2; clock=1; #2; clock=0; #2; end
    endtask
    task access(input [14:0] addr,input [7:0] expected);
        begin
            address_n=~addr; call_n=0;
            repeat(3) begin pulse(); if(!reply_n) $fatal(1,"early"); end
            pulse();
            if(!reply_n || data_n!==~expected) $fatal(1,"setup %h %h %h",addr,~data_n,expected);
            repeat(4) begin pulse(); if(reply_n || data_n!==~expected) $fatal(1,"hold"); end
            call_n=1; #1;
            if(!reply_n || data_n!==255) $fatal(1,"release");
            repeat(3) pulse();
        end
    endtask
    task token(input [7:0] n);
        begin access('h700,'h26); access('h700+n,0); access('h701,'h3b); end
    endtask
    task unlock;
        begin token('hf1); token('hf2); end
    endtask
    task write_byte(input [7:0] n);
        begin token('h80+n[3:0]); token('h90+n[7:4]); end
    endtask
    function [7:0] pattern(input integer n);
        pattern=(n*197)^(n>>8);
    endfunction
    initial begin
        power=1; pulse(); power=0; repeat(3) pulse();
        for(i=0;i<256;i=i+1) begin
            access('h780+(i&127),0);
            access('h700,'h26); access('h701,'h3b);
        end
        write_byte(42);
        unlock(); token('h84); access(256,card.monitor[256]); token('h92);
        unlock(); token('h8a); token('hd0); token('h9a);
        unlock(); token('h85); power=1; pulse(); power=0; token('h93);
        // Brief, unqualified pulse while writes are armed.
        unlock(); token('h82); access('h700,'h26);
        call_n=0; address_n=~15'h799; pulse(); call_n=1; repeat(4) pulse();
        token('hf3);
        if(stores!=0) $fatal(1,"unintended write");
        unlock();
        for(i=0;i<8192;i=i+1) begin
            write_byte(pattern(i));
            access('h700,'h26); access('h7f5,pattern(i)); access('h701,'h3b);
        end
        if(card.controller.cursor!==0 || stores!=8192) $fatal(1,"wrap or extra write");
        token('hf3);
        for(i=0;i<8192;i=i+1) access('h2000+i,pattern(i));
        for(i=0;i<256;i=i+1) begin
            j=(i*1297+4096)&8191;
            unlock(); token('ha0+j[3:0]); token('hb0+j[7:4]); token('hc0+j[12:8]);
            write_byte(i); token('hf3); access('h2000+j,i);
        end
        if(stores!=8448) $fatal(1,"patch count");
        call_n=0; address_n=~15'h4000; repeat(10) pulse();
        if(!reply_n || data_n!==255) $fatal(1,"wrong bank");
        call_n=1; repeat(3) pulse();
        token('hf6); token('hf7); access(0,card.rom[0]);
        if(!card.firmware) $fatal(1,"stock entry");
        $display("PASS connector 8192 writes and readbacks, 256 addressed patches and stock entry");
    end
endmodule
