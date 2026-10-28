module multihop_chain (
    input wire [3:0] a, b,
    output wire [3:0] y
);
wire [3:0] stage1, stage2;
assign stage1 = a & b;
assign stage2 = stage1 | b;
assign y = ~stage2;
endmodule
