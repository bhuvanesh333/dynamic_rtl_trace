// Level 1: shift / shift_left.
module l1_shift_left (input wire [3:0] a, input wire [1:0] amount, output wire [3:0] y);
assign y = a << amount;
endmodule
