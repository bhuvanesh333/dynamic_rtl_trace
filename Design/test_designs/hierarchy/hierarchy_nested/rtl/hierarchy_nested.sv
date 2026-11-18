module hierarchy_nested (
    input  wire [3:0] a, b,
    output wire       parity
);
    hierarchy_nested_branch u_branch (.a(a), .b(b), .parity(parity));
endmodule

module hierarchy_nested_branch (
    input  wire [3:0] a, b,
    output wire       parity
);
    wire [3:0] combined;
    hierarchy_nested_leaf u_leaf (.a(a), .b(b), .y(combined));
    assign parity = ^combined;
endmodule

module hierarchy_nested_leaf (
    input  wire [3:0] a, b,
    output wire [3:0] y
);
    assign y = a ^ b;
endmodule
