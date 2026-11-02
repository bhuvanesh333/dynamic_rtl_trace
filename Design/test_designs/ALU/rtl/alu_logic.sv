// Synthesizable modular ALU RTL
`default_nettype none
module alu_logic #(parameter integer WIDTH = 32) (
    input  logic [WIDTH-1:0] a_i, b_i,
    input  logic [4:0]       opcode_i,
    output logic [WIDTH-1:0] result_o
);
    import alu_pkg::*;
    always @* begin
        case (opcode_i)
            OP_AND: result_o = a_i & b_i;
            OP_OR:  result_o = a_i | b_i;
            OP_XOR: result_o = a_i ^ b_i;
            OP_NOT: result_o = ~a_i;
            default: result_o = b_i;
        endcase
    end
endmodule

`default_nettype wire
