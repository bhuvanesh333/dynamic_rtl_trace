// Level 1: condition / mixed_condition.
module l1_mixed_condition (input wire [3:0] a, b, input wire enable, output wire [3:0] y);
assign y = (enable && (a > b)) ? a : b;
endmodule
