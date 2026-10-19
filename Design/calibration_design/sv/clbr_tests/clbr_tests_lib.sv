/* clbr_tests_lib.sv
 * This file includes all the test cases for the CLBR module. */

`ifndef CLBR_TESTS_LIB
`define CLBR_TESTS_LIB

// 
// -------------------------------------------------------------------
`include "clbr_base_test.sv"

// PRBS tests includes
// -------------------------------------------------------------------
`include "clbr_prbs_rx_tests/test_rx_sanity.sv"



// PRBS tx tests includes
`include "clbr_prbs_tx_tests/test_clbr_prbs_tx_en.sv"

// CSR tests includes
// -------------------------------------------------------------------
`include "clbr_csr_test/test_csr_sanity_write_read.sv"
`include "clbr_csr_test/test_csr_single_write_full_read.sv"
`include "clbr_csr_test/test_csr_read_only.sv"
`include "clbr_csr_test/test_csr_write_one_clear.sv"
`include "clbr_csr_test/test_csr_read_one_clear.sv"
`include "clbr_csr_test/test_csr_toggle.sv"
`include "clbr_csr_test/test_csr_random_read_write.sv"
`include "clbr_csr_test/test_csr_invalid_address_write.sv"
//`include "clbr_csr_test/test_csr_mid_reset.sv"


// UDP tests includes
// -------------------------------------------------------------------
`include "clbr_udp_tests/test_clbr_udp_sanity.sv"
`include "clbr_udp_tests/test_clbr_udp_non_stop_mode.sv"
// -------------------------------------------------------------------


// INTR tests includes
// -------------------------------------------------------------------
`include "clbr_intr_tests/test_intr_non_fatal.sv"
`include "clbr_intr_tests/test_intr_fatal.sv"
// -------------------------------------------------------------------

`endif // CLBR_TESTS_LIB

