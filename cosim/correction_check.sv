module correction_check;
    reg [3:0] a,b;
    reg sub,cin;
    wire [3:0] digit,legacy;
    wire carry,previous;
    corrected_digit dut(a,b,sub,cin,digit,carry);
    decimal_digit trial(a,b,sub,cin,legacy,previous);
    reg [7:0] raw;
    reg w1,w2,force_both;
    wire lo,hi,ln,hn;
    p3_correction gates(~raw,~w1,~w2,~force_both,lo,hi,ln,hn);
    integer i,v,fd;
    initial begin
        for(i=0;i<2048;i++) begin
            {force_both,w2,w1,raw}=i[10:0]; #1;
            if(lo!==(force_both || w1 || raw[3:0]>=10) ||
               hi!==(force_both || w2 || raw[7:4]>=10 ||
                     (raw[7:4]==9 && raw[3:0]>=10)) || {ln,hn}!==~{lo,hi})
                $fatal(1,"correction rails %h",i);
        end
        fd=$fopen("build/trainer-rtl/digits.tsv","w");
        if(!fd) $fatal(1,"digits output");
        $fdisplay(fd,"a\tb\tsub\tin\traw\tc4\tdigit_trial\tout_trial\tvalid");
        for(i=0;i<1024;i++) begin
            {sub,cin,a,b}=i[9:0]; #1;
            v=sub ? int'(a)-int'(b)-cin : int'(a)+int'(b)+cin;
            if((~dut.f[3:0])!==v[3:0] || dut.c4!==(sub ? v>=0 : v>=16))
                $fatal(1,"binary slice %h",i);
            if(a<=9 && b<=9 && ({digit,carry}!=={legacy,previous} ||
               digit!==(v+20)%10 || carry!==(v<0 || v>=10)))
                $fatal(1,"decimal %h result %h carry %b expected %d",i,digit,carry,v);
            $fdisplay(fd,"%h\t%h\t%b\t%b\t%h\t%b\t%h\t%b\t%b",a,b,sub,cin,~dut.f[3:0],dut.c4,digit,carry,a<=9 && b<=9);
        end
        $fclose(fd);
        a=4'bx; #1;
        if(!$isunknown(digit)) $fatal(1,"unknown promoted");
        $display("PASS correction rails, raw binary slice and valid decimal domain");
    end
endmodule
