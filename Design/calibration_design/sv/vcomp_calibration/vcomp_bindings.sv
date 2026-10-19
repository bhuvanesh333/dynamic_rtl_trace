`ifndef VCOMP_BINDINGS
`define VCOMP_BINDINGS

`include "calibration_bind_defs.sv"


//////////////////////////////////////////////////////////////
// bind calibration assertions to DUT
//////////////////////////////////////////////////////////////

bind `CAL_TOP calibration_assertions u_calibration_assertions (

//////////////////////////////////////////////////////////////
// CLOCK / RESET
//////////////////////////////////////////////////////////////

.clk                (`CAL_CLK),
.rst                (`CAL_RST),


//////////////////////////////////////////////////////////////
// calibration_top wires
//////////////////////////////////////////////////////////////

.w_udp_enable           (`W_UDP_ENABLE),
.w_pattern_type         (`W_PATTERN_TYPE),
.w_cyc_time             (`W_CYC_TIME),
.w_non_stop             (`W_NON_STOP),

.w_pattern1             (`W_PATTERN1),
.w_pattern2             (`W_PATTERN2),
.w_pattern3             (`W_PATTERN3),
.w_pattern4             (`W_PATTERN4),
.w_pattern5             (`W_PATTERN5),

.w_hw_done              (`W_HW_DONE),
.w_hw_overflow          (`W_HW_OVERFLOW),
.w_tx_count             (`W_TX_COUNT),

.w_mask_fatal           (`W_MASK_FATAL),
.w_fatal_intr           (`W_FATAL_INTR),

.w_mask_non_fatal       (`W_MASK_NON_FATAL),
.w_non_fatal_intr       (`W_NON_FATAL_INTR),

.w_mask_sw              (`W_MASK_SW),
.w_sw_intr              (`W_SW_INTR),

.w_fatal_set            (`W_FATAL_SET),
.w_non_fatal_set        (`W_NON_FATAL_SET),

.w_fatal_masked         (`W_FATAL_MASKED),
.w_non_fatal_masked     (`W_NON_FATAL_MASKED),
.w_sw_masked            (`W_SW_MASKED),

.w_prbs_count           (`W_PRBS_COUNT),
.w_prbs_enable          (`W_PRBS_ENABLE),
.w_prbs_type            (`W_PRBS_TYPE),

.w_rx_count             (`W_RX_COUNT),
.w_err_count            (`W_ERR_COUNT),


//////////////////////////////////////////////////////////////
// UDP CONTROLLER INTERNALS
//////////////////////////////////////////////////////////////

.udp_state_r            (`UDP_STATE_R),
.udp_state_nxt          (`UDP_STATE_NXT),

.udp_tx_count_r         (`UDP_TX_COUNT_R),
.udp_cyc_limit          (`UDP_CYC_LIMIT),

.udp_selected_pattern   (`UDP_SELECTED_PATTERN),

.udp_at_limit           (`UDP_AT_LIMIT),
.udp_at_max             (`UDP_AT_MAX),

.udp_done               (`UDP_DONE),
.udp_overflow           (`UDP_OVERFLOW),

.udp_tx_valid           (`UDP_TX_VALID),
.udp_tx_data            (`UDP_TX_DATA),


//////////////////////////////////////////////////////////////
// PRBS ENGINE INTERNALS
//////////////////////////////////////////////////////////////

.prbs_sel               (`PRBS_SEL),

.tx_en                  (`TX_EN),
.rx_en                  (`RX_EN),

.tx_lfsr                (`TX_LFSR),
.tx_fb                  (`TX_FB),

.tx_count_r             (`TX_COUNT_R),
.tx_active              (`TX_ACTIVE),

.rx_lfsr                (`RX_LFSR),
.rx_fb                  (`RX_FB),

.rx_expected            (`RX_EXPECTED),

.error_pattern          (`ERROR_PATTERN),
.popcount               (`POPCOUNT),

.rcv_count_r            (`RCV_COUNT_R),
.err_count_r            (`ERR_COUNT_R),

.rcv_at_max             (`RCV_AT_MAX),
.err_at_max             (`ERR_AT_MAX),

.prbs_tx_data           (`PRBS_TX_DATA),
.prbs_tx_valid          (`PRBS_TX_VALID),


//////////////////////////////////////////////////////////////
// INTERRUPT CONTROLLER INTERNALS
//////////////////////////////////////////////////////////////

.fatal_effective        (`FATAL_EFFECTIVE),
.non_fatal_effective    (`NON_FATAL_EFFECTIVE),

.fatal_masked           (`FATAL_MASKED),
.non_fatal_masked       (`NON_FATAL_MASKED),
.sw_masked              (`SW_MASKED),

.fatal_active           (`FATAL_ACTIVE),
.non_fatal_active       (`NON_FATAL_ACTIVE),
.sw_active              (`SW_ACTIVE),


//////////////////////////////////////////////////////////////
// INITIALIZATION REGISTER INTERNALS
//////////////////////////////////////////////////////////////

.reg_udp_ctrl           (`RG_UDP_CTRL),

.reg_pat1               (`REG_PAT1),
.reg_pat2               (`REG_PAT2),
.reg_pat3               (`REG_PAT3),
.reg_pat4               (`REG_PAT4),
.reg_pat5               (`REG_PAT5),

.udp_status_hw          (`UDP_STATUS_HW),

.dec_udp_ctrl           (`DEC_UDP_CTRL),
.dec_pat1               (`DEC_PAT1),
.dec_pat2               (`DEC_PAT2),
.dec_pat3               (`DEC_PAT3),
.dec_pat4               (`DEC_PAT4),
.dec_pat5               (`DEC_PAT5),


//////////////////////////////////////////////////////////////
// ENGINE REGISTER INTERNALS
//////////////////////////////////////////////////////////////

.reg_prbs_count         (`RG_PRBS_COUNT),
.reg_prbs_enable        (`RG_PRBS_ENABLE),
.reg_prbs_type          (`RG_PRBS_TYPE),

.dec_prbs_count         (`DEC_PRBS_COUNT),
.dec_prbs_enable        (`DEC_PRBS_ENABLE),
.dec_rx_count           (`DEC_RX_COUNT),
.dec_err_count          (`DEC_ERR_COUNT),


//////////////////////////////////////////////////////////////
// INTERRUPT REGISTER INTERNALS
//////////////////////////////////////////////////////////////

.reg_mask_fatal         (`RG_MASK_FATAL),
.reg_fatal_intr         (`RG_FATAL_INTR),

.reg_mask_non_fatal     (`RG_MASK_NON_FATAL),
.reg_non_fatal_intr     (`RG_NON_FATAL_INTR),

.reg_mask_sw            (`RG_MASK_SW),
.reg_sw_intr            (`RG_SW_INTR),

.dec_mask_fatal         (`DEC_MASK_FATAL),
.dec_fatal_intr         (`DEC_FATAL_INTR),

.dec_mask_non_fatal     (`DEC_MASK_NON_FATAL),
.dec_non_fatal_intr     (`DEC_NON_FATAL_INTR),

.dec_mask_sw            (`DEC_MASK_SW),
.dec_sw_intr            (`DEC_SW_INTR)

);

`endif // vcomp_bindings