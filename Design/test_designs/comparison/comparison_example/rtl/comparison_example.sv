module comparison_example (
    input  wire [3:0] a, b,
    output wire       equal,
    output wire       less_than
);
    assign equal     = (a == b);
    assign less_than = (a < b);
endmodule
