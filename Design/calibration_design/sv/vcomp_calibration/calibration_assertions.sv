`ifndef CALIBRATION_ASSERTIONS_SV
`define CALIBRATION_ASSERTIONS_SV

module calibration_assertions (

// CLOCK / RESET
// -------------------------------------------------------------------
input logic clk,
input logic rst,
// -------------------------------------------------------------------

// calibration_top internal wires

// udo_tx_controller
// -------------------------------------------------------------------
input logic w_udp_enable,
input logic [2:0] w_pattern_type,
input logic [2:0] w_cyc_time,
input logic w_non_stop,
// -------------------------------------------------------------------

// udp patterns
// -------------------------------------------------------------------
input logic [31:0] w_pattern1,
input logic [31:0] w_pattern2,
input logic [31:0] w_pattern3,
input logic [31:0] w_pattern4,
input logic [31:0] w_pattern5,
// -------------------------------------------------------------------

// udp controller status
// -------------------------------------------------------------------
input logic w_hw_done,
input logic w_hw_overflow,
input logic [31:0] w_tx_count,
// -------------------------------------------------------------------

// interrupt controller status
// -------------------------------------------------------------------
input logic [31:0] w_mask_fatal,
input logic [31:0] w_fatal_intr,
// -------------------------------------------------------------------


// interrupt controller status
// -------------------------------------------------------------------
input logic [31:0] w_mask_non_fatal,
input logic [31:0] w_non_fatal_intr,
// -------------------------------------------------------------------

// interrupt controller status
// -------------------------------------------------------------------
input logic [31:0] w_mask_sw,
input logic [31:0] w_sw_intr,
// -------------------------------------------------------------------


// interrupt controller status
// -------------------------------------------------------------------
input logic [31:0] w_fatal_set,
input logic [31:0] w_non_fatal_set,
// -------------------------------------------------------------------


// interrupt controller status
// -------------------------------------------------------------------
input logic [31:0] w_fatal_masked,
input logic [31:0] w_non_fatal_masked,
input logic [31:0] w_sw_masked,
// -------------------------------------------------------------------


// PRBS engine status
// -------------------------------------------------------------------
input logic [31:0] w_prbs_count,
input logic [31:0] w_prbs_enable,
input logic [31:0]  w_prbs_type,

input logic [31:0] w_rx_count,
input logic [31:0] w_err_count,
// -------------------------------------------------------------------


// UDP CONTROLLER INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [1:0] udp_state_r,
input logic [1:0] udp_state_nxt,

input logic [31:0] udp_tx_count_r,
input logic [31:0] udp_cyc_limit,

input logic [31:0] udp_selected_pattern,

input logic udp_at_limit,
input logic udp_at_max,

input logic udp_done,
input logic udp_overflow,

input logic udp_tx_valid,
input logic [31:0] udp_tx_data,


// PRBS ENGINE INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [1:0] prbs_sel,

input logic tx_en,
input logic rx_en,

input logic [30:0] tx_lfsr,
input logic tx_fb,

input logic [31:0] tx_count_r,
input logic tx_active,

input logic [30:0] rx_lfsr,
input logic rx_fb,

input logic [30:0] rx_expected,

input logic [31:0] error_pattern,
input logic [5:0] popcount,

input logic [31:0] rcv_count_r,
input logic [31:0] err_count_r,

input logic rcv_at_max,
input logic err_at_max,

input logic [31:0] prbs_tx_data,
input logic prbs_tx_valid,
// -------------------------------------------------------------------

// INTERRUPT CONTROLLER INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [31:0] fatal_effective,
input logic [31:0] non_fatal_effective,

input logic [31:0] fatal_masked,
input logic [31:0] non_fatal_masked,
input logic [31:0] sw_masked,

input logic fatal_active,
input logic non_fatal_active,
input logic sw_active,
// -------------------------------------------------------------------


// INITIALIZATION REGISTER INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [31:0] reg_udp_ctrl,

input logic [31:0] reg_pat1,
input logic [31:0] reg_pat2,
input logic [31:0] reg_pat3,
input logic [31:0] reg_pat4,
input logic [31:0] reg_pat5,

input logic [31:0] udp_status_hw,

input logic dec_udp_ctrl,
input logic dec_pat1,
input logic dec_pat2,
input logic dec_pat3,
input logic dec_pat4,
input logic dec_pat5,
// -------------------------------------------------------------------

// ENGINE REGISTER INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [31:0] reg_prbs_count,
input logic [31:0] reg_prbs_enable,
input logic [31:0] reg_prbs_type,

input logic dec_prbs_count,
input logic dec_prbs_enable,
input logic dec_rx_count,
input logic dec_err_count,
// -------------------------------------------------------------------


// INTERRUPT REGISTER INTERNAL SIGNALS
// -------------------------------------------------------------------
input logic [31:0] reg_mask_fatal,
input logic [31:0] reg_fatal_intr,

input logic [31:0] reg_mask_non_fatal,
input logic [31:0] reg_non_fatal_intr,

input logic [31:0] reg_mask_sw,
input logic [31:0] reg_sw_intr,

input logic dec_mask_fatal,
input logic dec_fatal_intr,

input logic dec_mask_non_fatal,
input logic dec_non_fatal_intr,

input logic dec_mask_sw,
input logic dec_sw_intr
// -------------------------------------------------------------------

);



endmodule

`endif