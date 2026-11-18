module arithmetic_example (
    input  wire [3:0] a, b,
    output wire [4:0] sum,
    output wire [3:0] difference,
    output wire [7:0] product
);
    assign sum        = {1'b0, a} + {1'b0, b};
    assign difference = a - b;
    assign product    = a * b;
endmodule
