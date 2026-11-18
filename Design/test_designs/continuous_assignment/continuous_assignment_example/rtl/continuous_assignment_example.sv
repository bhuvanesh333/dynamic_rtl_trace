module continuous_assignment_example (
    input  wire [3:0] data, mask,
    output wire [3:0] y
);
    wire [3:0] masked;

    assign masked = data & mask;
    assign y      = ~masked;
endmodule
