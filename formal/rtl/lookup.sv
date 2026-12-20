// machine_core INDEXED_ROM=1, sampled after the ROM settles. AP has
// already advanced once when the continuation is captured.
module lookup_miter(input [7:0] saved_ap,acc,index_n,data,page_operand,
                    input f0,pk,tab,input [3:0] phase,output mismatch);
    wire [15:0] t=16'b1<<phase;
    wire dispatch=pk || tab;
    // INSERT_DATAPATH
    wire [7:0] sum=saved_ap+8'd1+(~acc);
    wire [7:0] expected=index_page ? page_operand : index_ap ? ~index_n :
                        tab ? saved_ap : data;
    assign mismatch=(~index_sum!=sum) ||
        (pk!=tab && (lookup!=(f0 && phase==(pk ? 8 : 4)) ||
                     index_ap!=(f0 && phase==(pk ? 5 : 2)) ||
                     index_page!=(f0 && pk && phase==9) ||
                     use_preset!=(index_page || index_ap || lookup) ||
                     (use_preset && ~preset_bus!=expected)));
endmodule
