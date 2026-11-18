module shift_example (
    input  wire [7:0] data,
    input  wire [2:0] amount,
    output wire [7:0] left_shift,
    output wire [7:0] right_shift
);
    assign left_shift  = data << amount;
    assign right_shift = data >> amount;
endmodule
