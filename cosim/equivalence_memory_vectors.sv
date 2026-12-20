module memory_vectors;
    `include "memory_ref.svh"
    reg [7:0] version,op,arg,pc,a,z,c,page,lo,hi,ptr,prior,kib;
    reg [103:0] row;
    reg [31:0] mode,act,field,idx,addr,present,old,b,sub,v;
    integer fd,out;
    initial begin
        fd=$fopen("memory-v1.bin","rb");
        out=$fopen("memory-out.bin","wb");
        if (!fd || !out) $fatal(1,"open");
        while ($fread(row,fd)==13) begin
            {version,op,arg,pc,a,z,c,page,lo,hi,ptr,prior,kib}=row;
            if (version!=1) $fatal(1,"version");
            mode=ref_mode(op);
            act=ref_action(op);
            field=ref_field(op);
            idx=ref_idx(mode,op,arg,{hi,lo});
            addr=ref_target(mode,idx,page,ptr);
            present=ref_present(addr,kib*1024);
            old=present ? prior : 0;
            b=ref_operand(op,arg,ref_constant(op),ref_selected(field,old));
            sub=act==1;
            v=ref_calc(a,b,sub);
            $fwrite(out,"%c%c%c%c%c%c%c%c%c%c%c%c",ref_advance(op,pc),ref_result(act,mode,v),
                    ref_flag(act,z,ref_half(a,b,sub)),ref_flag(act,c,ref_full(a,b,sub)),
                    ref_load(act,page,a),addr[7:0],addr[15:8],mode,act,present,ref_mask(field),
                    ref_datum(act,mode,v,ref_merged(field,old,a)));
        end
        $fclose(out);
        $fclose(fd);
    end
endmodule
