module reference_vectors;
    reg [63:0] row;
    wire [5:0] pg;
    wire [7:0] pc,val,f;
    wire z,c,lo,hi,take;
    reference model(row[63:56],row[45:40],row[39:32],row[31:24],row[55:48],
                    row[16],row[8],row[0],pg,pc,val,z,c,f,lo,hi,take);
    integer fd, out;
    initial begin
        fd=$fopen("inputs.bin","rb");
        out=$fopen("rtl.bin","wb");
        if (!fd || !out) $fatal(1,"open");
        while ($fread(row,fd)==8) begin
            #1;
            if ((^{pg,pc,val,z,c,f,lo,hi,take})===1'bx) $fatal(1,"unknown output");
            $fwrite(out,"%c%c%c%c%c%c%c%c",pg,pc,val,z,c,f,lo,hi);
        end
        $fclose(out);
        $fclose(fd);
    end
endmodule
