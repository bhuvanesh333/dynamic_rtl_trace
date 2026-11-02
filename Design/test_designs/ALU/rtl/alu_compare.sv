// Synthesizable modular ALU RTL
`default_nettype none
module alu_compare #(parameter integer WIDTH = 32) (
    input  logic [WIDTH-1:0] a_i, b_i,
    output logic             less_signed_o, less_unsigned_o,
    output logic [WIDTH-1:0] min_signed_o, max_signed_o
);
    always @* begin
        less_signed_o = $signed(a_i) < $signed(b_i);
        less_unsigned_o = a_i < b_i;
        min_signed_o = less_signed_o ? a_i : b_i;
        max_signed_o = less_signed_o ? b_i : a_i;
    end
endmodule

`default_nettype wire
