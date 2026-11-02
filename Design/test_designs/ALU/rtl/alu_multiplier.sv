// Synthesizable modular ALU RTL
`default_nettype none
// Fixed WIDTH-cycle unsigned magnitude multiply with optional signed correction.
module alu_multiplier #(parameter integer WIDTH = 32) (
    input  logic clk_i, rst_ni, flush_i, start_i, signed_i,
    input  logic [WIDTH-1:0] a_i, b_i,
    output logic busy_o, done_o,
    output logic [2*WIDTH-1:0] product_o
);
    localparam integer COUNT_W = $clog2(WIDTH + 1);
    logic [2*WIDTH-1:0] accumulator_q, multiplicand_q, sum;
    logic [WIDTH-1:0] multiplier_q, magnitude_a, magnitude_b;
    logic [COUNT_W-1:0] count_q;
    logic negate_q;
    always @* begin
        magnitude_a = (signed_i && a_i[WIDTH-1]) ? (~a_i + 1'b1) : a_i;
        magnitude_b = (signed_i && b_i[WIDTH-1]) ? (~b_i + 1'b1) : b_i;
        sum = accumulator_q + (multiplier_q[0] ? multiplicand_q : {2*WIDTH{1'b0}});
    end
    always_ff @(posedge clk_i or negedge rst_ni) begin
        if (!rst_ni) begin
            accumulator_q <= '0;
            multiplicand_q <= '0;
            multiplier_q <= '0;
            count_q <= '0;
            negate_q <= 1'b0;
            product_o <= '0;
            busy_o <= 1'b0;
            done_o <= 1'b0;
        end else if (flush_i) begin
            accumulator_q <= '0;
            multiplicand_q <= '0;
            multiplier_q <= '0;
            count_q <= '0;
            negate_q <= 1'b0;
            product_o <= '0;
            busy_o <= 1'b0;
            done_o <= 1'b0;
        end else begin
            done_o <= 1'b0;
            if (start_i && !busy_o) begin
                accumulator_q <= '0;
                multiplicand_q <= {{WIDTH{1'b0}}, magnitude_a};
                multiplier_q <= magnitude_b;
                count_q <= '0;
                negate_q <= signed_i && (a_i[WIDTH-1] ^ b_i[WIDTH-1]);
                busy_o <= 1'b1;
            end else if (busy_o) begin
                accumulator_q <= sum;
                multiplicand_q <= multiplicand_q << 1;
                multiplier_q <= multiplier_q >> 1;
                if (count_q == COUNT_W'(WIDTH - 1)) begin
                    product_o <= negate_q ? (~sum + 1'b1) : sum;
                    busy_o <= 1'b0;
                    done_o <= 1'b1;
                end else begin
                    count_q <= count_q + 1'b1;
                end
            end
        end
    end
endmodule

`default_nettype wire
