// Level 1: wiring / slice.
module l1_slice (input wire [3:0] a, output wire [1:0] y);
assign y = a[2:1];
endmodule
