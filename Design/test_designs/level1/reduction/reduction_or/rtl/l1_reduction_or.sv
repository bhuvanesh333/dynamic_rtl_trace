// Level 1: reduction / reduction_or.
module l1_reduction_or (input wire [3:0] a, output wire y);
assign y = |a;
endmodule
