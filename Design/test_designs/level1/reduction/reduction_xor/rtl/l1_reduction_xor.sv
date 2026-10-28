// Level 1: reduction / reduction_xor.
module l1_reduction_xor (input wire [3:0] a, output wire y);
assign y = ^a;
endmodule
