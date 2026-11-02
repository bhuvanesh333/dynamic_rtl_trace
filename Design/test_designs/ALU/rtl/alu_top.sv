// Synthesizable modular ALU RTL
`default_nettype none
// One outstanding transaction. Input and output transfers occur on rising edges.
module alu_top #(
    parameter integer WIDTH = 32,
    parameter integer TAG_WIDTH = 8
) (
    input  logic clk_i, rst_ni, flush_i,
    input  logic req_valid_i,
    output logic req_ready_o,
    input  logic [4:0] req_opcode_i,
    input  logic [WIDTH-1:0] req_a_i, req_b_i,
    input  logic [TAG_WIDTH-1:0] req_tag_i,
    output logic resp_valid_o,
    input  logic resp_ready_i,
    output logic [WIDTH-1:0] resp_result_o,
    output logic [3:0] resp_flags_o,
    output logic [TAG_WIDTH-1:0] resp_tag_o,
    output logic resp_illegal_o,
    output logic busy_o
);
    import alu_pkg::*;
    typedef enum logic [1:0] {IDLE = 2'd0, EXEC = 2'd1,
                              MUL_WAIT = 2'd2, RESP = 2'd3} state_t;
    state_t state_q;
    logic [WIDTH-1:0] operand_a_q, operand_b_q, fast_result, multiply_result;
    logic [4:0] opcode_q;
    logic [TAG_WIDTH-1:0] tag_q;
    logic [3:0] fast_flags;
    logic fast_illegal, is_multiply, multiply_start, multiply_done, multiply_busy;
    logic [2*WIDTH-1:0] product;
    assign is_multiply = (opcode_q == OP_MUL) || (opcode_q == OP_MULH) || (opcode_q == OP_MULHU);
    assign req_ready_o = rst_ni && !flush_i && (state_q == IDLE);
    assign resp_valid_o = rst_ni && !flush_i && (state_q == RESP);
    assign busy_o = (state_q != IDLE);
    assign multiply_start = rst_ni && !flush_i && (state_q == EXEC) && is_multiply;
    assign multiply_result = (opcode_q == OP_MUL) ? product[WIDTH-1:0] : product[2*WIDTH-1:WIDTH];
    alu_datapath #(.WIDTH(WIDTH)) u_datapath (
        .a_i(operand_a_q), .b_i(operand_b_q), .opcode_i(opcode_q),
        .result_o(fast_result), .flags_o(fast_flags), .illegal_o(fast_illegal));
    alu_multiplier #(.WIDTH(WIDTH)) u_multiplier (
        .clk_i(clk_i), .rst_ni(rst_ni), .flush_i(flush_i), .start_i(multiply_start),
        .signed_i(opcode_q == alu_pkg::OP_MULH), .a_i(operand_a_q), .b_i(operand_b_q),
        .busy_o(multiply_busy), .done_o(multiply_done), .product_o(product));
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            state_q <= IDLE;
            operand_a_q <= '0;
            operand_b_q <= '0;
            opcode_q <= OP_ADD;
            tag_q <= '0;
            resp_result_o <= '0;
            resp_flags_o <= '0;
            resp_tag_o <= '0;
            resp_illegal_o <= 1'b0;
        end else if (flush_i) begin
            state_q <= IDLE;
            operand_a_q <= '0;
            operand_b_q <= '0;
            opcode_q <= OP_ADD;
            tag_q <= '0;
            resp_result_o <= '0;
            resp_flags_o <= '0;
            resp_tag_o <= '0;
            resp_illegal_o <= 1'b0;
        end else begin
            case (state_q)
                IDLE: if (req_valid_i && req_ready_o) begin
                    operand_a_q <= req_a_i;
                    operand_b_q <= req_b_i;
                    opcode_q <= req_opcode_i;
                    tag_q <= req_tag_i;
                    state_q <= EXEC;
                end
                EXEC: if (is_multiply) begin
                    state_q <= MUL_WAIT;
                end else begin
                    resp_result_o <= fast_result;
                    resp_flags_o <= fast_flags;
                    resp_tag_o <= tag_q;
                    resp_illegal_o <= fast_illegal;
                    state_q <= RESP;
                end
                MUL_WAIT: if (multiply_done) begin
                    resp_result_o <= multiply_result;
                    resp_flags_o <= {multiply_result[WIDTH-1], (multiply_result == '0), 2'b00};
                    resp_tag_o <= tag_q;
                    resp_illegal_o <= 1'b0;
                    state_q <= RESP;
                end
                RESP: if (resp_ready_i) state_q <= IDLE;
                default: begin
                    // Recover to an empty unit; this is not an SEU safety claim.
                    state_q <= IDLE;
                    resp_illegal_o <= 1'b0;
                end
            endcase
        end
    end
`ifndef SYNTHESIS
    initial begin
        if (WIDTH < 8 || WIDTH > 64 || (WIDTH & (WIDTH - 1)) != 0)
            $fatal(1, "WIDTH must be 8, 16, 32, or 64");
        if (TAG_WIDTH < 1) $fatal(1, "TAG_WIDTH must be positive");
    end
`endif
endmodule

`default_nettype wire
