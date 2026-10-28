// Level 1: condition / ternary_mux.
module l1_ternary_mux (input wire [3:0] a, b, input wire sel, output wire [3:0] y);
assign y = sel ? a : b;
endmodule
