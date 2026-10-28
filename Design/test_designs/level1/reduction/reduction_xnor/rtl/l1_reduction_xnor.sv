// Level 1: reduction / reduction_xnor.
module l1_reduction_xnor (input wire [3:0] a, output wire y);
assign y = ~^a;
endmodule
