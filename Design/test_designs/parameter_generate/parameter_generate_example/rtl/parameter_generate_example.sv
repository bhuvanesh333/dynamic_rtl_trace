// WIDTH must be at least 1.
module parameter_generate_example #(
    parameter integer WIDTH = 4,
    parameter bit INVERT = 1'b1
) (
    input  wire [WIDTH-1:0] data,
    output wire [WIDTH-1:0] y
);
    genvar lane;
    generate
        for (lane = 0; lane < WIDTH; lane = lane + 1) begin : g_lane
            if (INVERT) begin : g_invert
                assign y[lane] = ~data[lane];
            end else begin : g_pass
                assign y[lane] = data[lane];
            end
        end
    endgenerate
endmodule
