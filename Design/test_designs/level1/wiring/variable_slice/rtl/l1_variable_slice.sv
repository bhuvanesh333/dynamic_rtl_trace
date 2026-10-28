// Level 1: wiring / variable_slice.
module l1_variable_slice (input wire [3:0] a, input wire base, output wire [1:0] y);
assign y = a[base +: 2];
endmodule
