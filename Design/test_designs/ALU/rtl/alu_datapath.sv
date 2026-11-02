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
    localparam integer SHIFT_W = $clog2(WIDTH);
    logic [SHIFT_W-1:0] amount;
    logic subtract;
    logic [WIDTH-1:0] b_effective;
    logic [WIDTH:0] sum_ext;
    logic signed_lt;
    always @* begin
        subtract = (opcode_i == OP_SUB);
        b_effective = b_i ^ {WIDTH{subtract}};
        sum_ext = {1'b0, a_i} + {1'b0, b_effective} + {{WIDTH{1'b0}}, subtract};
        amount = b_i[SHIFT_W-1:0];
        signed_lt = $signed(a_i) < $signed(b_i);
        result_o = '0;
        flags_o = '0;
        illegal_o = 1'b0;
        case (opcode_i)
            OP_ADD, OP_SUB: begin
                result_o = sum_ext[WIDTH-1:0];
                flags_o[FLAG_C] = sum_ext[WIDTH]; // SUB: one means no borrow.
                flags_o[FLAG_V] = (a_i[WIDTH-1] ^ result_o[WIDTH-1]) &
                                  ~(a_i[WIDTH-1] ^ b_i[WIDTH-1] ^ subtract);
            end
            OP_AND: result_o = a_i & b_i;
            OP_OR: result_o = a_i | b_i;
            OP_XOR: result_o = a_i ^ b_i;
            OP_NOT: result_o = ~a_i;
            OP_PASSB: result_o = b_i;
            OP_SLL: result_o = a_i << amount;
            OP_SRL: result_o = a_i >> amount;
            OP_SRA: result_o = $signed(a_i) >>> amount;
            OP_ROL: result_o = (amount == 0) ? a_i :
                              ((a_i << amount) | (a_i >> (WIDTH - amount)));
            OP_ROR: result_o = (amount == 0) ? a_i :
                              ((a_i >> amount) | (a_i << (WIDTH - amount)));
            OP_SLT:  result_o = {{(WIDTH-1){1'b0}}, signed_lt};
            OP_SLTU: result_o = {{(WIDTH-1){1'b0}}, (a_i < b_i)};
            OP_MIN: result_o = signed_lt ? a_i : b_i;
            OP_MAX: result_o = signed_lt ? b_i : a_i;
            // Multiply is routed to the sequential unit by the controller.
            OP_MUL, OP_MULH, OP_MULHU: result_o = '0;
            default: illegal_o = 1'b1;
        endcase
        flags_o[FLAG_N] = result_o[WIDTH-1];
        flags_o[FLAG_Z] = (result_o == '0);
    end
endmodule

`default_nettype wire
