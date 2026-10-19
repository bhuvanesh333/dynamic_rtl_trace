// ============================================================
// Module      : register_top
// Description : APB register file top.
//               Instantiates the three CSR sub-blocks and
//               routes APB signals based on the address map:
//                 0x1000-0x10FF  initialization_register
//                 0x2000-0x20FF  interrupt_register
//                 0x3000-0x30FF  engine_register
//
//               Exposes all hardware input/output ports from
//               each sub-block so calibration_top can connect
//               the functional modules (udp_tx_controller,
//               prbs_engine, interrupt_controller).
// ============================================================

`include "initialization_register.sv"
`include "interrupt_register.sv"
`include "engine_register.sv"

module register_top (
    input  logic        pclk,
    input  logic        prst,

    // --------------------------------------------------------
    // APB master interface
    // --------------------------------------------------------
    input  logic        psel,
    input  logic        penable,
    input  logic        pwrite,
    input  logic [15:0] paddr,
    input  logic [31:0] pwdata,
    input  logic [3:0]  pstrb,
    output logic        pslverr,
    output logic [31:0] prdata,
    output logic        pready,

    // --------------------------------------------------------
    // Initialization register: HW status inputs
    // --------------------------------------------------------
    input  logic        hw_udp_done,
    input  logic        hw_udp_overflow,
    input  logic [31:0] hw_transmitted_count,

    // --------------------------------------------------------
    // Initialization register: control outputs
    // --------------------------------------------------------
    output logic        udp_enable_o,
    output logic [2:0]  udp_pattern_type_o,
    output logic [2:0]  udp_cyc_time_o,
    output logic        non_stop_udp_o,
    output logic [31:0] udp_pattern_1_o,
    output logic [31:0] udp_pattern_2_o,
    output logic [31:0] udp_pattern_3_o,
    output logic [31:0] udp_pattern_4_o,
    output logic [31:0] udp_pattern_5_o,

    // --------------------------------------------------------
    // Interrupt register: HW set inputs
    // --------------------------------------------------------
    input  logic [31:0] hw_fatal_set,
    input  logic [31:0] hw_non_fatal_set,

    // --------------------------------------------------------
    // Interrupt register: value outputs
    // --------------------------------------------------------
    output logic [31:0] interrupt_mask_fatal_o,
    output logic [31:0] fatal_interrupt_o,
    output logic [31:0] interrupt_mask_non_fatal_o,
    output logic [31:0] non_fatal_interrupt_o,
    output logic [31:0] interrupt_mask_sw_o,
    output logic [31:0] sw_interrupt_o,

    // --------------------------------------------------------
    // Engine register: HW counter inputs
    // --------------------------------------------------------
    input  logic [31:0] hw_rx_prbs_rcv_count,
    input  logic [31:0] hw_rx_prbs_error_count,

    // --------------------------------------------------------
    // Engine register: control outputs
    // --------------------------------------------------------
    output logic [31:0] set_tx_prbs_count_o,
    output logic [31:0] tx_and_rx_prbs_enable_o,
    output logic [31:0] prbs_type_o
);

    // --------------------------------------------------------
    // Sub-block APB routing signals
    // --------------------------------------------------------
    logic        init_psel,   init_penable,   init_pwrite;
    logic        intr_psel,   intr_penable,   intr_pwrite;
    logic        eng_psel,    eng_penable,    eng_pwrite;

    logic [31:0] init_prdata, intr_prdata,    eng_prdata;
    logic        init_pslverr,intr_pslverr,   eng_pslverr;
    logic        init_pready, intr_pready,    eng_pready;

    // --------------------------------------------------------
    // Address-based psel / penable / pwrite decode
    // --------------------------------------------------------
    assign init_psel    = (paddr >= 16'h1000 && paddr <= 16'h10FF) ? psel    : 1'b0;
    assign init_penable = (paddr >= 16'h1000 && paddr <= 16'h10FF) ? penable : 1'b0;
    assign init_pwrite  = (paddr >= 16'h1000 && paddr <= 16'h10FF) ? pwrite  : 1'b0;

    assign intr_psel    = (paddr >= 16'h2000 && paddr <= 16'h20FF) ? psel    : 1'b0;
    assign intr_penable = (paddr >= 16'h2000 && paddr <= 16'h20FF) ? penable : 1'b0;
    assign intr_pwrite  = (paddr >= 16'h2000 && paddr <= 16'h20FF) ? pwrite  : 1'b0;

    assign eng_psel     = (paddr >= 16'h3000 && paddr <= 16'h30FF) ? psel    : 1'b0;
    assign eng_penable  = (paddr >= 16'h3000 && paddr <= 16'h30FF) ? penable : 1'b0;
    assign eng_pwrite   = (paddr >= 16'h3000 && paddr <= 16'h30FF) ? pwrite  : 1'b0;

    // --------------------------------------------------------
    // Initialization register instance
    // --------------------------------------------------------
    initialization_register init_reg (
        .pclk                  (pclk),
        .prst                  (prst),
        .psel                  (init_psel),
        .penable               (init_penable),
        .pwrite                (init_pwrite),
        .paddr                 (paddr),
        .pwdata                (pwdata),
        .pstrb                 (pstrb),
        .pslverr               (init_pslverr),
        .prdata                (init_prdata),
        .pready                (init_pready),
        .hw_udp_done           (hw_udp_done),
        .hw_udp_overflow       (hw_udp_overflow),
        .hw_transmitted_count  (hw_transmitted_count),
        .udp_enable_o          (udp_enable_o),
        .udp_pattern_type_o    (udp_pattern_type_o),
        .udp_cyc_time_o        (udp_cyc_time_o),
        .non_stop_udp_o        (non_stop_udp_o),
        .udp_pattern_1_o       (udp_pattern_1_o),
        .udp_pattern_2_o       (udp_pattern_2_o),
        .udp_pattern_3_o       (udp_pattern_3_o),
        .udp_pattern_4_o       (udp_pattern_4_o),
        .udp_pattern_5_o       (udp_pattern_5_o)
    );

    // --------------------------------------------------------
    // Interrupt register instance
    // --------------------------------------------------------
    interrupt_register intr_reg (
        .pclk                       (pclk),
        .prst                       (prst),
        .psel                       (intr_psel),
        .penable                    (intr_penable),
        .pwrite                     (intr_pwrite),
        .paddr                      (paddr),
        .pwdata                     (pwdata),
        .pstrb                      (pstrb),
        .pslverr                    (intr_pslverr),
        .prdata                     (intr_prdata),
        .pready                     (intr_pready),
        .hw_fatal_set               (hw_fatal_set),
        .hw_non_fatal_set           (hw_non_fatal_set),
        .interrupt_mask_fatal_o     (interrupt_mask_fatal_o),
        .fatal_interrupt_o          (fatal_interrupt_o),
        .interrupt_mask_non_fatal_o (interrupt_mask_non_fatal_o),
        .non_fatal_interrupt_o      (non_fatal_interrupt_o),
        .interrupt_mask_sw_o        (interrupt_mask_sw_o),
        .sw_interrupt_o             (sw_interrupt_o)
    );

    // --------------------------------------------------------
    // Engine register instance
    // --------------------------------------------------------
    engine_register eng_reg (
        .pclk                   (pclk),
        .prst                   (prst),
        .psel                   (eng_psel),
        .penable                (eng_penable),
        .pwrite                 (eng_pwrite),
        .paddr                  (paddr),
        .pwdata                 (pwdata),
        .pstrb                  (pstrb),
        .pslverr                (eng_pslverr),
        .prdata                 (eng_prdata),
        .pready                 (eng_pready),
        .hw_rx_prbs_rcv_count   (hw_rx_prbs_rcv_count),
        .hw_rx_prbs_error_count (hw_rx_prbs_error_count),
        .set_tx_prbs_count_o    (set_tx_prbs_count_o),
        .tx_and_rx_prbs_enable_o(tx_and_rx_prbs_enable_o),
        .prbs_type_o            (prbs_type_o)
    );

    // --------------------------------------------------------
    // APB output merge (only one sub-block active per cycle)
    // --------------------------------------------------------
    assign prdata  = init_prdata  | intr_prdata  | eng_prdata;
    assign pready  = init_pready  | intr_pready  | eng_pready;
    assign pslverr = init_pslverr | intr_pslverr | eng_pslverr;

endmodule : register_top
