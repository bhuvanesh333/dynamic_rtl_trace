module hierarchy_example (
    input  wire [3:0] data, mask_a, mask_b,
    output wire [3:0] y_a, y_b
);
    hierarchy_mask u_a (.data(data), .mask(mask_a), .y(y_a));
    hierarchy_mask u_b (.data(data), .mask(mask_b), .y(y_b));
endmodule

module hierarchy_mask (
    input  wire [3:0] data, mask,
    output wire [3:0] y
);
    assign y = data & mask;
endmodule
