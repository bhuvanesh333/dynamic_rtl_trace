// Synthesizable modular ALU RTL
`default_nettype none
module alu_datapath #(parameter integer WIDTH = 32) (
    input  logic [WIDTH-1:0] a_i, b_i,
    input  logic [4:0]       opcode_i,
    output logic [WIDTH-1:0] result_o,
    output logic [3:0]       flags_o,
    output logic             illegal_o
);
    import alu_pkg::*;
    logic [WIDTH-1:0] arithmetic_result, logic_result, shift_result;
    logic [WIDTH-1:0] signed_min, signed_max;
    logic carry, overflow, signed_lt, unsigned_lt;
    alu_arithmetic #(.WIDTH(WIDTH)) u_arithmetic (
        .a_i(a_i), .b_i(b_i), .subtract_i(opcode_i == alu_pkg::OP_SUB),
        .result_o(arithmetic_result), .carry_o(carry), .overflow_o(overflow));
    alu_logic #(.WIDTH(WIDTH)) u_logic (
        .a_i(a_i), .b_i(b_i), .opcode_i(opcode_i), .result_o(logic_result));
    alu_shifter #(.WIDTH(WIDTH)) u_shifter (
        .a_i(a_i), .b_i(b_i), .opcode_i(opcode_i), .result_o(shift_result));
    alu_compare #(.WIDTH(WIDTH)) u_compare (
        .a_i(a_i), .b_i(b_i), .less_signed_o(signed_lt),
        .less_unsigned_o(unsigned_lt), .min_signed_o(signed_min), .max_signed_o(signed_max));
    always @* begin
        result_o = '0;
        flags_o = '0;
        illegal_o = 1'b0;
        case (opcode_i)
            OP_ADD, OP_SUB: begin
                result_o = arithmetic_result;
                flags_o[FLAG_C] = carry;
                flags_o[FLAG_V] = overflow;
            end
            OP_AND, OP_OR, OP_XOR, OP_NOT, OP_PASSB: result_o = logic_result;
            OP_SLL, OP_SRL, OP_SRA, OP_ROL, OP_ROR: result_o = shift_result;
            OP_SLT:  result_o = {{(WIDTH-1){1'b0}}, signed_lt};
            OP_SLTU: result_o = {{(WIDTH-1){1'b0}}, unsigned_lt};
            OP_MIN: result_o = signed_min;
            OP_MAX: result_o = signed_max;
            // Multiply is routed to the sequential unit by the controller.
            OP_MUL, OP_MULH, OP_MULHU: result_o = '0;
            default: illegal_o = 1'b1;
        endcase
        flags_o[FLAG_N] = result_o[WIDTH-1];
        flags_o[FLAG_Z] = (result_o == '0);
    end
endmodule

`default_nettype wire
