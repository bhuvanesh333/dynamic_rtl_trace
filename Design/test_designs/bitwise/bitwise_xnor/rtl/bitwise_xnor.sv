// Operator: ~^; WIDTH must be at least 1.
module bitwise_xnor #(
    parameter integer WIDTH = 8
) (
    input  wire [WIDTH-1:0] a,
    input  wire [WIDTH-1:0] b,
    output wire [WIDTH-1:0] y,
    output wire [WIDTH-1:0] y_alternate
);
    assign y = a ~^ b;
    assign y_alternate = a ^~ b;
endmodule
