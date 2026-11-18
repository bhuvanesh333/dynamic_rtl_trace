module concatenation_byte_swap (
    input  wire [15:0] data,
    output wire [15:0] y
);
    assign {y[7:0], y[15:8]} = data;
endmodule
