// ============================================================
// Module      : prbs_engine
// Description : PRBS Transmitter and Receiver Engine.
//               Generates PRBS TX sequences bounded by
//               set_tx_prbs_count and checks incoming RX data,
//               accumulating saturating received-word and
//               bit-error counts.
//
// Supported PRBS types (prbs_type[1:0]):
//   2'b00 = PRBS-7  : x^7  + x^6  + 1   taps [6,5]
//   2'b01 = PRBS-15 : x^15 + x^14 + 1   taps [14,13]
//   2'b10 = PRBS-23 : x^23 + x^22 + 1   taps [22,17]
//   2'b11 = PRBS-31 : x^31 + x^30 + 1   taps [30,27]
//
// tx_and_rx_prbs_enable:
//   [31:16] = TX lane enable (any bit set activates TX)
//   [15:0]  = RX lane enable (any bit set activates RX)
// ============================================================

module prbs_engine (
    input  logic        pclk,
    input  logic        prst,

    // --------------------------------------------------------
    // Register inputs (from engine_register outputs)
    // --------------------------------------------------------
    input  logic [31:0] set_tx_prbs_count,      // TX PRBS word count limit
    input  logic [31:0] tx_and_rx_prbs_enable,  // [31:16]=TX_EN, [15:0]=RX_EN
    input  logic [31:0] prbs_type,              // [1:0] selects PRBS polynomial

    // --------------------------------------------------------
    // RX data interface (from external or loopback path)
    // --------------------------------------------------------
    input  logic [31:0] prbs_rx_data,
    input  logic        prbs_rx_valid,

    // --------------------------------------------------------
    // TX data output
    // --------------------------------------------------------
    output logic [31:0] prbs_tx_data,
    output logic        prbs_tx_valid,

    // --------------------------------------------------------
    // Status outputs (fed back to engine_register HW inputs)
    // --------------------------------------------------------
    output logic [31:0] rx_prbs_rcv_count,
    output logic [31:0] rx_prbs_error_count
);

    // --------------------------------------------------------
    // PRBS type selector
    // --------------------------------------------------------
    logic [1:0] prbs_sel;
    assign prbs_sel = prbs_type[1:0];

    // --------------------------------------------------------
    // TX / RX global enables
    // --------------------------------------------------------
    logic tx_en;
    logic rx_en;
    assign tx_en = |tx_and_rx_prbs_enable[31:16];
    assign rx_en = |tx_and_rx_prbs_enable[15:0];

    // ========================================================
    // TX PRBS Generator
    // ========================================================
    logic [30:0] tx_lfsr_r;
    logic        tx_fb;
    logic [31:0] tx_count_r;
    logic        tx_active;

    // TX is active while enabled and count < limit
    assign tx_active = tx_en && (tx_count_r < set_tx_prbs_count);

    // LFSR feedback (combinational, based on prbs_sel)
    always_comb begin : tx_feedback_logic
        case (prbs_sel)
            2'b00:   tx_fb = tx_lfsr_r[6]  ^ tx_lfsr_r[5];   // PRBS-7
            2'b01:   tx_fb = tx_lfsr_r[14] ^ tx_lfsr_r[13];  // PRBS-15
            2'b10:   tx_fb = tx_lfsr_r[22] ^ tx_lfsr_r[17];  // PRBS-23
            2'b11:   tx_fb = tx_lfsr_r[30] ^ tx_lfsr_r[27];  // PRBS-31
            default: tx_fb = tx_lfsr_r[6]  ^ tx_lfsr_r[5];
        endcase
    end

    // TX LFSR shift register (non-zero seed)
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            tx_lfsr_r <= 31'h55A_A55A;
        else if (tx_active)
            tx_lfsr_r <= {tx_lfsr_r[29:0], tx_fb};
    end

    // TX word counter; resets when TX is disabled
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            tx_count_r <= 32'b0;
        else if (!tx_en)
            tx_count_r <= 32'b0;
        else if (tx_active)
            tx_count_r <= tx_count_r + 32'd1;
    end

    assign prbs_tx_data  = tx_active ? {1'b0, tx_lfsr_r} : 32'b0;
    assign prbs_tx_valid = tx_active;

    // RX PRBS Checker
    logic [30:0] rx_lfsr_r;
    logic        rx_fb;
    logic [30:0] rx_expected;
    logic [31:0] error_pattern;
    logic [5:0]  popcount;
    logic [31:0] rcv_count_r;
    logic [31:0] err_count_r;
    logic        rcv_at_max;
    logic        err_at_max;

    // RX LFSR feedback
    always_comb begin : rx_feedback_logic
        case (prbs_sel)
            2'b00:   rx_fb = rx_lfsr_r[6 ] ^ rx_lfsr_r[5 ];
            2'b01:   rx_fb = rx_lfsr_r[14] ^ rx_lfsr_r[13];
            2'b10:   rx_fb = rx_lfsr_r[22] ^ rx_lfsr_r[17];
            2'b11:   rx_fb = rx_lfsr_r[30] ^ rx_lfsr_r[27];
            default: rx_fb = rx_lfsr_r[6 ] ^ rx_lfsr_r[5 ];
        endcase
    end

    // Next expected PRBS word
    assign rx_expected   = {rx_lfsr_r[29:0], rx_fb};

    // XOR received data against expected to find error bits
    assign error_pattern = rx_en ? (prbs_rx_data ^ {1'b0, rx_expected}) : 32'b0;

    // Popcount: count number of set bits in error_pattern
    always_comb begin : popcount_logic
        integer i;
        popcount = 6'b0;
        for (i = 0; i < 32; i = i+1)
            popcount = popcount + {5'b0, error_pattern[i]};
    end

    // RX LFSR: advance on each valid RX word
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            rx_lfsr_r <= 31'h55A_A55A;
        else if (rx_en && prbs_rx_valid)
            rx_lfsr_r <= rx_expected;
    end

    // Saturation flags
    assign rcv_at_max = (rcv_count_r == 32'hFFFF_FFFF);
    assign err_at_max = (err_count_r  == 32'hFFFF_FFFF);

    // Saturating received-word counter
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst)
            rcv_count_r <= 32'b0;
        else if (rx_en && prbs_rx_valid && !rcv_at_max)
            rcv_count_r <= rcv_count_r + 32'd1;
    end

    // Saturating bit-error counter (accumulates per-word popcount)
    always_ff @(posedge pclk or negedge prst) begin
        if (!prst) begin
            err_count_r <= 32'b0;
        end else if (rx_en && prbs_rx_valid && (|error_pattern)) begin
            if (err_at_max)
                err_count_r <= 32'hFFFF_FFFF;
            else if (err_count_r >= (32'hFFFF_FFFF - {26'b0, popcount}))
                err_count_r <= 32'hFFFF_FFFF;
            else
                err_count_r <= err_count_r + {26'b0, popcount};
        end
    end

    // Output assignments
    assign rx_prbs_rcv_count   = rcv_count_r;
    assign rx_prbs_error_count = err_count_r;

endmodule : prbs_engine
