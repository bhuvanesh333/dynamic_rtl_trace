module multi_module_parallel (
    input  wire       clk, enable, select,
    input  wire [3:0] a, b,
    output wire [3:0] y
);
    wire [3:0] selected;
    wire [3:0] inverted;
    multi_module_parallel_mux u_mux (.a(a), .b(b), .select(select), .y(selected));
    multi_module_parallel_invert u_invert (.data(a), .y(inverted));
    multi_module_parallel_reg u_reg (
        .clk(clk), .enable(enable), .data(selected ^ inverted), .q(y)
    );
endmodule

module multi_module_parallel_mux (
    input  wire [3:0] a, b,
    input  wire       select,
    output wire [3:0] y
);
    assign y = select ? b : a;
endmodule

module multi_module_parallel_invert (
    input  wire [3:0] data,
    output wire [3:0] y
);
    assign y = ~data;
endmodule

module multi_module_parallel_reg (
    input  wire       clk, enable,
    input  wire [3:0] data,
    output reg  [3:0] q
);
    always @(posedge clk)
        if (enable)
            q <= data;
endmodule
