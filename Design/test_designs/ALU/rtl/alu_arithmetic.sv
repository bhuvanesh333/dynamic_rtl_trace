// Synthesizable modular ALU RTL
`default_nettype none
module alu_arithmetic #(parameter integer WIDTH = 32) (
    input  logic [WIDTH-1:0] a_i, b_i,
    input  logic             subtract_i,
    output logic [WIDTH-1:0] result_o,
    output logic             carry_o, overflow_o
);
    logic [WIDTH:0] sum_ext;
    logic [WIDTH-1:0] b_effective;
    always @* begin
        b_effective = b_i ^ {WIDTH{subtract_i}};
        sum_ext = {1'b0, a_i} + {1'b0, b_effective} + {{WIDTH{1'b0}}, subtract_i};
        result_o = sum_ext[WIDTH-1:0];
        // For subtraction, C=1 means no unsigned borrow.
        carry_o = sum_ext[WIDTH];
        overflow_o = (a_i[WIDTH-1] ^ result_o[WIDTH-1]) &
                     ~(a_i[WIDTH-1] ^ b_i[WIDTH-1] ^ subtract_i);
    end
endmodule

`default_nettype wire
