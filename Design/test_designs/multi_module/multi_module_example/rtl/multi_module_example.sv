module multi_module_example (
    input  wire [3:0] a, b, mask,
    output wire [3:0] y
);
    wire [3:0] sum;

    multi_module_add  u_add  (.a(a), .b(b), .y(sum));
    multi_module_mask u_mask (.data(sum), .mask(mask), .y(y));
endmodule

module multi_module_add (
    input  wire [3:0] a, b,
    output wire [3:0] y
);
    assign y = a + b;
endmodule

module multi_module_mask (
    input  wire [3:0] data, mask,
    output wire [3:0] y
);
    assign y = data & mask;
endmodule
