// Level 1: reduction / reduction_and.
module l1_reduction_and (input wire [3:0] a, output wire y);
assign y = &a;
endmodule
