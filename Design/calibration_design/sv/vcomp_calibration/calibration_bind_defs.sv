`ifndef CALIBRATION_BIND_DEFS
`define CALIBRATION_BIND_DEFS

//////////////////////////////////////////////////////////////
// TOP
//////////////////////////////////////////////////////////////

`define CAL_TOP calibration_top

`define CAL_CLK  `CAL_TOP.pclk
`define CAL_RST  `CAL_TOP.prst


//////////////////////////////////////////////////////////////
// MODULE INSTANCES
//////////////////////////////////////////////////////////////

`define REG_TOP     `CAL_TOP.reg_top
`define UDP_CTRL    `CAL_TOP.udp_ctrl
`define PRBS_ENG    `CAL_TOP.prbs_eng
`define INTR_CTRL   `CAL_TOP.intr_ctrl

`define INIT_REG    `REG_TOP.init_reg
`define ENG_REG     `REG_TOP.eng_reg
`define INTR_REG    `REG_TOP.intr_reg


//////////////////////////////////////////////////////////////
// calibration_top internal wires
//////////////////////////////////////////////////////////////

`define W_UDP_ENABLE        `CAL_TOP.w_udp_enable
`define W_PATTERN_TYPE      `CAL_TOP.w_udp_pattern_type
`define W_CYC_TIME          `CAL_TOP.w_udp_cyc_time
`define W_NON_STOP          `CAL_TOP.w_non_stop_udp

`define W_PATTERN1          `CAL_TOP.w_udp_pattern_1
`define W_PATTERN2          `CAL_TOP.w_udp_pattern_2
`define W_PATTERN3          `CAL_TOP.w_udp_pattern_3
`define W_PATTERN4          `CAL_TOP.w_udp_pattern_4
`define W_PATTERN5          `CAL_TOP.w_udp_pattern_5

`define W_HW_DONE           `CAL_TOP.w_hw_udp_done
`define W_HW_OVERFLOW       `CAL_TOP.w_hw_udp_overflow
`define W_TX_COUNT          `CAL_TOP.w_hw_transmitted_count

`define W_MASK_FATAL        `CAL_TOP.w_interrupt_mask_fatal
`define W_FATAL_INTR        `CAL_TOP.w_fatal_interrupt

`define W_MASK_NON_FATAL    `CAL_TOP.w_interrupt_mask_non_fatal
`define W_NON_FATAL_INTR    `CAL_TOP.w_non_fatal_interrupt

`define W_MASK_SW           `CAL_TOP.w_interrupt_mask_sw
`define W_SW_INTR           `CAL_TOP.w_sw_interrupt

`define W_FATAL_SET         `CAL_TOP.w_fatal_hw_set
`define W_NON_FATAL_SET     `CAL_TOP.w_non_fatal_hw_set

`define W_FATAL_MASKED      `CAL_TOP.w_fatal_intr_masked
`define W_NON_FATAL_MASKED  `CAL_TOP.w_non_fatal_intr_masked
`define W_SW_MASKED         `CAL_TOP.w_sw_intr_masked

`define W_PRBS_COUNT        `CAL_TOP.w_set_tx_prbs_count
`define W_PRBS_ENABLE       `CAL_TOP.w_tx_and_rx_prbs_enable
`define W_PRBS_TYPE         `CAL_TOP.w_prbs_type

`define W_RX_COUNT          `CAL_TOP.w_hw_rx_prbs_rcv_count
`define W_ERR_COUNT         `CAL_TOP.w_hw_rx_prbs_error_count


//////////////////////////////////////////////////////////////
// UDP CONTROLLER INTERNALS
//////////////////////////////////////////////////////////////

`define UDP_STATE_R         `UDP_CTRL.state_r
`define UDP_STATE_NXT       `UDP_CTRL.state_nxt

`define UDP_TX_COUNT_R      `UDP_CTRL.tx_count_r
`define UDP_CYC_LIMIT       `UDP_CTRL.cyc_limit

`define UDP_SELECTED_PATTERN `UDP_CTRL.selected_pattern

`define UDP_AT_LIMIT        `UDP_CTRL.at_limit
`define UDP_AT_MAX          `UDP_CTRL.at_max

`define UDP_DONE            `UDP_CTRL.udp_done
`define UDP_OVERFLOW        `UDP_CTRL.udp_overflow

`define UDP_TX_VALID        `UDP_CTRL.udp_tx_valid
`define UDP_TX_DATA         `UDP_CTRL.udp_tx_data


//////////////////////////////////////////////////////////////
// PRBS ENGINE INTERNALS
//////////////////////////////////////////////////////////////

`define PRBS_SEL            `PRBS_ENG.prbs_sel

`define TX_EN               `PRBS_ENG.tx_en
`define RX_EN               `PRBS_ENG.rx_en

`define TX_LFSR             `PRBS_ENG.tx_lfsr_r
`define TX_FB               `PRBS_ENG.tx_fb

`define TX_COUNT_R          `PRBS_ENG.tx_count_r
`define TX_ACTIVE           `PRBS_ENG.tx_active

`define RX_LFSR             `PRBS_ENG.rx_lfsr_r
`define RX_FB               `PRBS_ENG.rx_fb

`define RX_EXPECTED         `PRBS_ENG.rx_expected

`define ERROR_PATTERN       `PRBS_ENG.error_pattern
`define POPCOUNT            `PRBS_ENG.popcount

`define RCV_COUNT_R         `PRBS_ENG.rcv_count_r
`define ERR_COUNT_R         `PRBS_ENG.err_count_r

`define RCV_AT_MAX          `PRBS_ENG.rcv_at_max
`define ERR_AT_MAX          `PRBS_ENG.err_at_max

`define PRBS_TX_DATA        `PRBS_ENG.prbs_tx_data
`define PRBS_TX_VALID       `PRBS_ENG.prbs_tx_valid


//////////////////////////////////////////////////////////////
// INTERRUPT CONTROLLER INTERNALS
//////////////////////////////////////////////////////////////

`define FATAL_EFFECTIVE     `INTR_CTRL.fatal_effective
`define NON_FATAL_EFFECTIVE `INTR_CTRL.non_fatal_effective

`define FATAL_MASKED        `INTR_CTRL.fatal_intr_masked
`define NON_FATAL_MASKED    `INTR_CTRL.non_fatal_intr_masked
`define SW_MASKED           `INTR_CTRL.sw_intr_masked

`define FATAL_ACTIVE        `INTR_CTRL.fatal_intr_active
`define NON_FATAL_ACTIVE    `INTR_CTRL.non_fatal_intr_active
`define SW_ACTIVE           `INTR_CTRL.sw_intr_active


//////////////////////////////////////////////////////////////
// INITIALIZATION REGISTER INTERNALS
//////////////////////////////////////////////////////////////

`define RG_UDP_CTRL        `INIT_REG.reg_udp_ctrl

`define REG_PAT1            `INIT_REG.reg_udp_pattern_1
`define REG_PAT2            `INIT_REG.reg_udp_pattern_2
`define REG_PAT3            `INIT_REG.reg_udp_pattern_3
`define REG_PAT4            `INIT_REG.reg_udp_pattern_4
`define REG_PAT5            `INIT_REG.reg_udp_pattern_5

`define UDP_STATUS_HW       `INIT_REG.udp_status_hw

`define DEC_UDP_CTRL        `INIT_REG.dec_udp_ctrl
`define DEC_PAT1            `INIT_REG.dec_pat1
`define DEC_PAT2            `INIT_REG.dec_pat2
`define DEC_PAT3            `INIT_REG.dec_pat3
`define DEC_PAT4            `INIT_REG.dec_pat4
`define DEC_PAT5            `INIT_REG.dec_pat5


//////////////////////////////////////////////////////////////
// ENGINE REGISTER INTERNALS
//////////////////////////////////////////////////////////////

`define RG_PRBS_COUNT       `ENG_REG.reg_set_tx_prbs_count
`define RG_PRBS_ENABLE      `ENG_REG.reg_tx_and_rx_prbs_enable
`define RG_PRBS_TYPE        `ENG_REG.reg_prbs_type

`define DEC_PRBS_COUNT      `ENG_REG.dec_tx_count
`define DEC_PRBS_ENABLE     `ENG_REG.dec_prbs_en
`define DEC_RX_COUNT        `ENG_REG.dec_rx_rcv
`define DEC_ERR_COUNT       `ENG_REG.dec_rx_err


//////////////////////////////////////////////////////////////
// INTERRUPT REGISTER INTERNALS
//////////////////////////////////////////////////////////////

`define RG_MASK_FATAL      `INTR_REG.reg_mask_fatal
`define RG_FATAL_INTR      `INTR_REG.reg_fatal_intr

`define RG_MASK_NON_FATAL  `INTR_REG.reg_mask_non_fatal
`define RG_NON_FATAL_INTR  `INTR_REG.reg_non_fatal_intr

`define RG_MASK_SW         `INTR_REG.reg_mask_sw
`define RG_SW_INTR         `INTR_REG.reg_sw_intr

`define DEC_MASK_FATAL      `INTR_REG.dec_mask_fatal
`define DEC_FATAL_INTR      `INTR_REG.dec_fatal_intr

`define DEC_MASK_NON_FATAL  `INTR_REG.dec_mask_non_fatal
`define DEC_NON_FATAL_INTR  `INTR_REG.dec_non_fatal_intr

`define DEC_MASK_SW         `INTR_REG.dec_mask_sw
`define DEC_SW_INTR         `INTR_REG.dec_sw_intr


//////////////////////////////////////////////////////////////

`endif