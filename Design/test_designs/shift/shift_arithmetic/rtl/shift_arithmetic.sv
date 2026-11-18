module shift_arithmetic (
    input  wire signed [7:0] data,
    input  wire        [2:0] amount,
    output wire signed [7:0] y
);
    assign y = data >>> amount;
endmodule
