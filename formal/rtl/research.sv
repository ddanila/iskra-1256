// Settled paths only. No timing assumption about a physical Reset pulse.
module research_miter(input [15:0] logical, input [7:0] selector,
                      input [5:0] page, input x30, sub, incoming,
                      input [7:0] a,b, output mismatch);
    wire [14:0] amp_n, offset;
    wire lane_n;
    p2_address bus(~logical[7:0],~logical[15:8],amp_n,lane_n);
    wire [7:0] slot = logical[7:0]+selector+8'd2;
    reader dispatch(slot,page,~x30,offset);
    // Compare the lane pair across the 4 KiB boundary and page-local
    // wrap across all 256 selector values, including aliases of the PC.
    wire bus_bad = {~amp_n,~lane_n} != logical;
    wire rom_bad = offset[14:8] != {x30,page} ||
                   offset[7:0]-logical[7:0]-8'd2 != selector;

    // Ripple two corrected digits through the real П3 low slice.
    wire [7:0] digits;
    wire mid,carry;
    decimal_digit lo(a[3:0],b[3:0],sub,incoming,digits[3:0],mid);
    decimal_digit hi(a[7:4],b[7:4],sub,mid,digits[7:4],carry);
    wire valid=a[3:0]<10 && a[7:4]<10 && b[3:0]<10 && b[7:4]<10;
    wire [8:0] x=a[7:4]*10+a[3:0], y=b[7:4]*10+b[3:0];
    wire [8:0] answer=digits[7:4]*10+digits[3:0];
    wire [8:0] expected=sub ? x+100-y-incoming : x+y+incoming;
    wire bad_decimal=valid && (digits[3:0]>9 || digits[7:4]>9 ||
        (expected>=100)!=(carry^sub) ||
        answer!=(expected>=100 ? expected-100 : expected));
    assign mismatch=rom_bad || bus_bad || bad_decimal;
endmodule
