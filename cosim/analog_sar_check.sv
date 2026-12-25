module analog_sar_check;
    reg clk=0;
    integer fd, n, reset, held, tolerance, selector, mv, a,p,c,s,t, rows=0;
    wire [5:0] active;
    wire [3:0] phase;
    wire [9:0] code,sample;
    wire [8:0] trial;
    analog_sar dut(clk,reset[0],held[0],tolerance[0],selector[5:0],mv,
                   active,phase,code,sample,trial);
    initial begin
        fd=$fopen("build/fidelity/phases.txt","r");
        if (!fd) $fatal;
        while (!$feof(fd)) begin
            n=$fscanf(fd,"%d %d %d %d %d %d %d %d %d %d\n",
                       reset,held,tolerance,selector,mv,a,p,c,s,t);
            if (n!=10) $fatal;
            #1 clk=1; #1 clk=0;
            rows=rows+1;
            if (active!==a[5:0] || phase!==p[3:0] || code!==c[9:0] ||
                sample!==s[9:0] || trial!==t[8:0])
                $fatal(1,"SAR disagreement at row %d",rows);
        end
        if (!rows) $fatal;
        $display("SAR C and RTL agree at %d phase boundaries",rows);
    end
endmodule
