// ============================================================
// Module      : calibration_top
// Description : Top-level integration module for the Calibration
//               design.  Instantiates the register file
//               (register_top) and the three functional blocks
//               (udp_tx_controller, prbs_engine,
//               interrupt_controller) and wires them together.
//
// Block interconnect:
//   register_top  <--> udp_tx_controller
//     init_reg outputs  -> udp_tx_controller inputs
//     udp_tx_controller status -> init_reg hw inputs
//
//   register_top  <--> prbs_engine
//     engine_reg outputs   -> prbs_engine inputs
//     prbs_engine counters -> engine_reg hw inputs
//
//   register_top  <--> interrupt_controller
//     intr_reg outputs    -> interrupt_controller inputs
//     interrupt_controller hw_set -> intr_reg hw inputs
//     External hw_fatal_set / hw_non_fatal_set -> interrupt_controller
//
// External ports:
//   APB master interface (pclk, prst, psel … pslverr)
//   hw_fatal_set / hw_non_fatal_set  – hardware interrupt sources
//   prbs_rx_data / prbs_rx_valid     – PRBS RX path input
//   udp_tx_data  / udp_tx_valid      – UDP TX data output
//   prbs_tx_data / prbs_tx_valid     – PRBS TX data output
//   fatal_intr_active / non_fatal_intr_active / sw_intr_active
// ============================================================

`include "register_top.sv"
`include "udp_tx_controller.sv"
`include "prbs_engine.sv"
`include "interrupt_controller.sv"

module calibration_top (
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
    // External hardware interrupt sources
    // --------------------------------------------------------
    input  logic [31:0] hw_fatal_set,
    input  logic [31:0] hw_non_fatal_set,

    // --------------------------------------------------------
    // PRBS RX data interface (from DUT / external loopback)
    // --------------------------------------------------------
    input  logic [31:0] prbs_rx_data,
    input  logic        prbs_rx_valid,

    // --------------------------------------------------------
    // UDP TX output
    // --------------------------------------------------------
    output logic [31:0] udp_tx_data,
    output logic        udp_tx_valid,

    // --------------------------------------------------------
    // PRBS TX output
    // --------------------------------------------------------
    output logic [31:0] prbs_tx_data,
    output logic        prbs_tx_valid,

    // --------------------------------------------------------
    // Aggregated interrupt active flags
    // --------------------------------------------------------
    output logic        fatal_intr_active,
    output logic        non_fatal_intr_active,
    output logic        sw_intr_active
);

    // ========================================================
    // Internal interconnect wires
    // ========================================================

    // --- Initialization register -> udp_tx_controller ---
    logic        w_udp_enable;
    logic [2:0]  w_udp_pattern_type;
    logic [2:0]  w_udp_cyc_time;
    logic        w_non_stop_udp;
    logic [31:0] w_udp_pattern_1, w_udp_pattern_2, w_udp_pattern_3;
    logic [31:0] w_udp_pattern_4, w_udp_pattern_5;

    // --- udp_tx_controller -> initialization register hw inputs ---
    logic        w_hw_udp_done;
    logic        w_hw_udp_overflow;
    logic [31:0] w_hw_transmitted_count;

    // --- Interrupt register -> interrupt_controller ---
    logic [31:0] w_interrupt_mask_fatal;
    logic [31:0] w_fatal_interrupt;
    logic [31:0] w_interrupt_mask_non_fatal;
    logic [31:0] w_non_fatal_interrupt;
    logic [31:0] w_interrupt_mask_sw;
    logic [31:0] w_sw_interrupt;

    // --- interrupt_controller -> interrupt register hw inputs ---
    logic [31:0] w_fatal_hw_set;
    logic [31:0] w_non_fatal_hw_set;

    // --- Masked interrupt buses (internal, not exported) ---
    logic [31:0] w_fatal_intr_masked;
    logic [31:0] w_non_fatal_intr_masked;
    logic [31:0] w_sw_intr_masked;

    // --- Engine register -> prbs_engine ---
    logic [31:0] w_set_tx_prbs_count;
    logic [31:0] w_tx_and_rx_prbs_enable;
    logic [31:0] w_prbs_type;

    // --- prbs_engine -> engine register hw inputs ---
    logic [31:0] w_hw_rx_prbs_rcv_count;
    logic [31:0] w_hw_rx_prbs_error_count;

    // ========================================================
    // Register file instantiation
    // ========================================================
    register_top reg_top (
        // APB
        .pclk                       (pclk),
        .prst                       (prst),
        .psel                       (psel),
        .penable                    (penable),
        .pwrite                     (pwrite),
        .paddr                      (paddr),
        .pwdata                     (pwdata),
        .pstrb                      (pstrb),
        .pslverr                    (pslverr),
        .prdata                     (prdata),
        .pready                     (pready),
        // Initialization HW status
        .hw_udp_done                (w_hw_udp_done),
        .hw_udp_overflow            (w_hw_udp_overflow),
        .hw_transmitted_count       (w_hw_transmitted_count),
        // Initialization control outputs
        .udp_enable_o               (w_udp_enable),
        .udp_pattern_type_o         (w_udp_pattern_type),
        .udp_cyc_time_o             (w_udp_cyc_time),
        .non_stop_udp_o             (w_non_stop_udp),
        .udp_pattern_1_o            (w_udp_pattern_1),
        .udp_pattern_2_o            (w_udp_pattern_2),
        .udp_pattern_3_o            (w_udp_pattern_3),
        .udp_pattern_4_o            (w_udp_pattern_4),
        .udp_pattern_5_o            (w_udp_pattern_5),
        // Interrupt HW set inputs
        .hw_fatal_set               (w_fatal_hw_set),
        .hw_non_fatal_set           (w_non_fatal_hw_set),
        // Interrupt register outputs
        .interrupt_mask_fatal_o     (w_interrupt_mask_fatal),
        .fatal_interrupt_o          (w_fatal_interrupt),
        .interrupt_mask_non_fatal_o (w_interrupt_mask_non_fatal),
        .non_fatal_interrupt_o      (w_non_fatal_interrupt),
        .interrupt_mask_sw_o        (w_interrupt_mask_sw),
        .sw_interrupt_o             (w_sw_interrupt),
        // Engine HW counter inputs
        .hw_rx_prbs_rcv_count       (w_hw_rx_prbs_rcv_count),
        .hw_rx_prbs_error_count     (w_hw_rx_prbs_error_count),
        // Engine register outputs
        .set_tx_prbs_count_o        (w_set_tx_prbs_count),
        .tx_and_rx_prbs_enable_o    (w_tx_and_rx_prbs_enable),
        .prbs_type_o                (w_prbs_type)
    );

    // ========================================================
    // UDP TX Controller instantiation
    // ========================================================
    udp_tx_controller udp_ctrl (
        .pclk                 (pclk),
        .prst                 (prst),
        .udp_enable           (w_udp_enable),
        .udp_pattern_type     (w_udp_pattern_type),
        .udp_cyc_time         (w_udp_cyc_time),
        .non_stop_udp         (w_non_stop_udp),
        .udp_pattern_1        (w_udp_pattern_1),
        .udp_pattern_2        (w_udp_pattern_2),
        .udp_pattern_3        (w_udp_pattern_3),
        .udp_pattern_4        (w_udp_pattern_4),
        .udp_pattern_5        (w_udp_pattern_5),
        .udp_tx_data          (udp_tx_data),
        .udp_tx_valid         (udp_tx_valid),
        .udp_done             (w_hw_udp_done),
        .udp_overflow         (w_hw_udp_overflow),
        .udp_transmitted_count(w_hw_transmitted_count)
    );

    // ========================================================
    // PRBS Engine instantiation
    // ========================================================
    prbs_engine prbs_eng (
        .pclk                 (pclk),
        .prst                 (prst),
        .set_tx_prbs_count    (w_set_tx_prbs_count),
        .tx_and_rx_prbs_enable(w_tx_and_rx_prbs_enable),
        .prbs_type            (w_prbs_type),
        .prbs_rx_data         (prbs_rx_data),
        .prbs_rx_valid        (prbs_rx_valid),
        .prbs_tx_data         (prbs_tx_data),
        .prbs_tx_valid        (prbs_tx_valid),
        .rx_prbs_rcv_count    (w_hw_rx_prbs_rcv_count),
        .rx_prbs_error_count  (w_hw_rx_prbs_error_count)
    );

    // ========================================================
    // Interrupt Controller instantiation
    // ========================================================
    interrupt_controller intr_ctrl (
        .pclk                  (pclk),
        .prst                  (prst),
        .interrupt_mask_fatal  (w_interrupt_mask_fatal),
        .fatal_interrupt       (w_fatal_interrupt),
        .interrupt_mask_non_fatal(w_interrupt_mask_non_fatal),
        .non_fatal_interrupt   (w_non_fatal_interrupt),
        .interrupt_mask_sw     (w_interrupt_mask_sw),
        .sw_interrupt          (w_sw_interrupt),
        .hw_fatal_set          (hw_fatal_set),
        .hw_non_fatal_set      (hw_non_fatal_set),
        .fatal_intr_masked     (w_fatal_intr_masked),
        .non_fatal_intr_masked (w_non_fatal_intr_masked),
        .sw_intr_masked        (w_sw_intr_masked),
        .fatal_intr_active     (fatal_intr_active),
        .non_fatal_intr_active (non_fatal_intr_active),
        .sw_intr_active        (sw_intr_active),
        .fatal_hw_set_o        (w_fatal_hw_set),
        .non_fatal_hw_set_o    (w_non_fatal_hw_set)
    );

endmodule : calibration_top
