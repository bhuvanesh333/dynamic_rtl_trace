// Level 1: reduction / reduction_nor.
module l1_reduction_nor (input wire [3:0] a, output wire y);
assign y = ~|a;
endmodule
