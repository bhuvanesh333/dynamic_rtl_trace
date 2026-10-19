/* clbr_seq_lib.sv
 * This file includes all the sequence  for the CLBR module. */

`ifndef CLBR_SEQ_LIB
`define CLBR_SEQ_LIB

// 
// -------------------------------------------------------------------
// -------------------------------------------------------------------
// APB Sequences
// -------------------------------------------------------------------
`include "clbr_apb_base_seq.sv"
`include "apb_seqs/seq_apb_basic_rw.sv"
`include "apb_seqs/seq_apb_random.sv"
`include "apb_seqs/seq_apb_w1c.sv"
`include "apb_seqs/seq_apb_ro.sv"
`include "apb_seqs/seq_apb_read_only.sv"
`include "apb_seqs/seq_apb_toggle.sv"
`include "apb_seqs/seq_apb_strobe.sv"
`include "apb_seqs/seq_apb_invalid_addr.sv"
`include "apb_seqs/seq_apb_mid_reset.sv"
// -------------------------------------------------------------------


`include "clbr_reset_seq.sv"
`include "clbr_prbs_rx_seq.sv"
`include "clbr_intr_seq.sv"

`include "clbr_prbs_tx_disable.sv"
`include "clbr_prbs_rx_disable.sv"
`endif