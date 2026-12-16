module datapath_check;
    reg [5:0] pins;
    reg [1:0] mux;
    reg [7:0] m1,correction,acc,op,m2_ref,f_ref;
    reg [3:0] s_ref;
    reg w0,w1,w2,m_ref,c4_ref,c8_ref,eq_ref,take_ref;
    reg [8:0] commands;
    reg [7:0] expected4,expected1,mask;
    wire [7:0] m4,source,m2,f;
    wire [1:0] sel;
    bus_route route(commands,m1,8'd3,8'd17,8'd29,8'd37,8'd59,m4,source,sel);
    wire [3:0] s;
    wire m,c4,c8,eq,take,skip;
    p3_data dut(pins,sel,source,correction,acc,w0,m2,s,m,f,c4,c8,eq);
    p4_condition d5(~(16'h1 << op[3:0]),w1,w2,take,skip);
    reg commit=0;
    wire [7:0] saved;
    wire saved_w1,saved_w2;
    reg [7:0] saved_ref,saved_mask;
    reg [1:0] w1_ref,w2_ref;
    integer file,i;
    reg [8:0] direct_ref;
    wire [8:0] direct_n;
    direct_commands terms(i[4],i[5],16'h1 << i[3:0],direct_n);
    p3_write storage(commit,~i[4],~i[5],i[3],f,c8,saved,saved_w1,saved_w2);
    initial begin
        file=$fopen("build/datapath.txt","r");
        for (i=0;i<8192;i=i+1) begin
            if ($fscanf(file,"%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h\n",
                        direct_ref,saved_ref,saved_mask,w1_ref,w2_ref,commands,expected4,expected1,mask,pins,mux,m1,correction,acc,w0,w1,w2,op,m2_ref,s_ref,m_ref,
                        f_ref,c4_ref,c8_ref,eq_ref,take_ref)!=26) $fatal(1,"bad vector");
            #1; commit=1; #1; commit=0; #1;
            if (direct_n!==direct_ref) $fatal(1,"source terms %0d",i);
            if ((saved & saved_mask)!==saved_ref ||
                (w1_ref && saved_w1!==(w1_ref==2)) || (w2_ref && saved_w2!==(w2_ref==2)))
                $fatal(1,"storage vector %0d F=%h mask=%h ref=%h W=%b%b expected=%d%d",i,
                       saved,saved_mask,saved_ref,saved_w1,saved_w2,w1_ref,w2_ref);
            if (mask !== ((~commands[6] | ~commands[7]) ? 8'h0f : 8'hff)) $fatal(1,"bad source mask");
            if ({sel,m4,source & mask,take,skip} !== {mux,expected4,expected1,take_ref,~take_ref})
                $fatal(1,"bus or condition vector %0d",i);
            if (mux!=3 && (mux!=0 || mask==255) && {m2,s,m,f,c4,c8,eq,take,skip} !==
                {m2_ref,s_ref,m_ref,f_ref,c4_ref,c8_ref,eq_ref,take_ref,~take_ref})
                $fatal(1,"datapath vector %0d pins=%h S=%h/%h F=%h/%h",i,pins,s,s_ref,f,f_ref);
        end
        $fclose(file);
        $display("PASS %0d P3 datapath and P4 condition vectors",i);
    end
endmodule
