module signedness_signed_multiply (
    input  wire signed [3:0] a,
    input  wire signed [5:0] b,
    output wire signed [9:0] product,
    output wire              negative
);
    assign product = a * b;
    assign negative = product[9];
endmodule
