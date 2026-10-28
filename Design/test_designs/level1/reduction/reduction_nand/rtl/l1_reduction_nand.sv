// Level 1: reduction / reduction_nand.
module l1_reduction_nand (input wire [3:0] a, output wire y);
assign y = ~&a;
endmodule
