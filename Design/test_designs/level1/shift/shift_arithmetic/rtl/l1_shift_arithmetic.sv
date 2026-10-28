// Level 1: shift / shift_arithmetic.
module l1_shift_arithmetic (input wire signed [3:0] a, input wire [1:0] amount, output wire signed [3:0] y);
assign y = a >>> amount;
endmodule
