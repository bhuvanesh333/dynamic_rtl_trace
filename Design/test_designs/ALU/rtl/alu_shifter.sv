// Synthesizable modular ALU RTL
`default_nettype none
module alu_shifter #(parameter integer WIDTH = 32) (
    input  logic [WIDTH-1:0] a_i, b_i,
    input  logic [4:0]       opcode_i,
    output logic [WIDTH-1:0] result_o
);
    import alu_pkg::*;
    localparam integer SHIFT_W = $clog2(WIDTH);
    logic [SHIFT_W-1:0] amount;
    always @* begin
        amount = b_i[SHIFT_W-1:0];
        case (opcode_i)
            OP_SLL: result_o = a_i << amount;
            OP_SRL: result_o = a_i >> amount;
            OP_SRA: result_o = $signed(a_i) >>> amount;
            OP_ROL: result_o = (amount == 0) ? a_i :
                              ((a_i << amount) | (a_i >> (WIDTH - amount)));
            OP_ROR: result_o = (amount == 0) ? a_i :
                              ((a_i >> amount) | (a_i << (WIDTH - amount)));
            default: result_o = '0;
        endcase
    end
endmodule

`default_nettype wire
