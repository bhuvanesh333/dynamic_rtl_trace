// ============================================================
// Module      : udp_tx_controller
// Description : UDP Pattern Transmission FSM Controller.
//               Reads control fields from initialization_register
//               outputs and drives UDP TX data, valid, done,
//               overflow and transmitted-count back to the
//               register status inputs.
//
// FSM States  : IDLE -> RUNNING -> DONE  (finite mode)
//               IDLE -> RUNNING          (non-stop mode)
//
// Interfaces  :
//   Register inputs  – udp_enable, udp_pattern_type, udp_cyc_time,
//                      non_stop_udp, udp_pattern_1..5
//   TX outputs       – udp_tx_data, udp_tx_valid
//   Status outputs   – udp_done, udp_overflow, udp_transmitted_count
// ============================================================

module udp_tx_controller (
    input  logic        pclk,
    input  logic        prst,

    // --------------------------------------------------------
    // Register inputs (from initialization_register outputs)
    // --------------------------------------------------------
    input  logic        udp_enable,
    input  logic [2:0]  udp_pattern_type,   // 0=pat1 .. 4=pat5
    input  logic [2:0]  udp_cyc_time,       // Number of TX cycles
    input  logic        non_stop_udp,       // 1 = transmit forever
    input  logic [31:0] udp_pattern_1,
    input  logic [31:0] udp_pattern_2,
    input  logic [31:0] udp_pattern_3,
    input  logic [31:0] udp_pattern_4,
    input  logic [31:0] udp_pattern_5,

    // --------------------------------------------------------
    // TX data outputs
    // --------------------------------------------------------
    output logic [31:0] udp_tx_data,
    output logic        udp_tx_valid,

    // --------------------------------------------------------
    // Status outputs (fed back to initialization_register HW inputs)
    // --------------------------------------------------------
    output logic        udp_done,
    output logic        udp_overflow,
    output logic [31:0] udp_transmitted_count
);

    // --------------------------------------------------------
    // FSM state encoding
    // --------------------------------------------------------
    typedef enum logic [1:0] {
        IDLE    = 2'b00,
        RUNNING = 2'b01,
        DONE    = 2'b10
    } udp_state_t;

    udp_state_t state_r, state_nxt;

    // --------------------------------------------------------
    // Internal registers and wires
    // --------------------------------------------------------
    logic [31:0] tx_count_r;
    logic [31:0] cyc_limit;
    logic [31:0] selected_pattern;
    logic        at_limit;
    logic        at_max;

    // Cycle limit: transmit for (udp_cyc_time + 1) cycles
    assign cyc_limit = {29'b0, udp_cyc_time} + 32'd1;

    // Saturation flag: count has reached 32-bit maximum
    assign at_max   = (tx_count_r == 32'hFFFF_FFFF);

    // Done condition: finite mode and count has reached the limit
    assign at_limit = (!non_stop_udp) && (tx_count_r == cyc_limit);

    // --------------------------------------------------------
    // Pattern select MUX
    // --------------------------------------------------------
    always_comb begin : pattern_mux
        case (udp_pattern_type)
            3'd0:    selected_pattern = udp_pattern_1;
            3'd1:    selected_pattern = udp_pattern_2;
            3'd2:    selected_pattern = udp_pattern_3;
            3'd3:    selected_pattern = udp_pattern_4;
            3'd4:    selected_pattern = udp_pattern_5;
            default: selected_pattern = udp_pattern_1;
        endcase
    end

    // --------------------------------------------------------
    // State register
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            state_r <= IDLE;
        else
            state_r <= state_nxt;
    end

    // --------------------------------------------------------
    // Next-state logic
    // --------------------------------------------------------
    always_comb begin : nsl
        state_nxt = state_r;
        case (state_r)
            IDLE: begin
                if (udp_enable)
                    state_nxt = RUNNING;
            end
            RUNNING: begin
                if (!udp_enable)
                    state_nxt = IDLE;
                else if (at_limit)
                    state_nxt = DONE;
                // non_stop_udp: remain in RUNNING until disabled
            end
            DONE: begin
                if (!udp_enable)
                    state_nxt = IDLE;
            end
            default: state_nxt = IDLE;
        endcase
    end

    // --------------------------------------------------------
    // TX counter (saturates at 0xFFFFFFFF in non-stop mode)
    // --------------------------------------------------------
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            tx_count_r <= 32'b0;
        end else begin
            case (state_r)
                IDLE:    tx_count_r <= 32'b0;
                RUNNING: tx_count_r <= at_max ? tx_count_r : (tx_count_r + 32'd1);
                DONE:    tx_count_r <= tx_count_r;  // hold on completion
                default: tx_count_r <= 32'b0;
            endcase
        end
    end

    // --------------------------------------------------------
    // Output assignments
    // --------------------------------------------------------
    assign udp_tx_data           = (state_r == RUNNING) ? selected_pattern : 32'b0;
    assign udp_tx_valid          = (state_r == RUNNING);
    assign udp_done              = (state_r == DONE);
    assign udp_overflow          = (state_r == RUNNING) && non_stop_udp && at_max;
    assign udp_transmitted_count = tx_count_r;

endmodule : udp_tx_controller
