/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: A top-level package for the CLBR verification environment, including all necessary file inclusions and package imports
 * Contains   :
 *   - clbr_top_pkg definition
 *   - file inclusions for all agents, RAL, configurations, scoreboard, sequences, environment, and tests
 * ------------------------------------------------------------------- */

`ifndef CLBR_TOP_PKG
`define CLBR_TOP_PKG

 `include "clbr_agents_pkg.sv"
package clbr_top_pkg;
 `include "../clbr_defines.sv"
 `include "uvm_macros.svh"
 `include "../clbr_ral/clbr_reg_def.sv"
  import uvm_pkg::*;
  import clbr_agents_pkg::*;
  import clbr_apb_pkg::*;
  import clbr_interrupt_pkg::*;
  import clbr_prbs_rx_pkg::*;
  import clbr_prbs_tx_pkg::*;
  import clbr_reset_pkg::*;
  import clbr_udp_pkg::*;
  //import clbr_ral_pkg::*;
 `include "clbr_ral_pkg.sv"
	
 `include "../clbr_configs/clbr_top_config.sv"
// `include "../clbr_functional_cvg.sv"
 `include "../clbr_ref_model.sv"
 `include "../clbr_scoreboard.sv"
 `include "../clbr_seqs/clbr_seq_lib.sv"
 `include "../clbr_environment.sv"
 `include "../clbr_tests/clbr_tests_lib.sv"
endpackage: clbr_top_pkg 

`endif // CLBR_TOP_PKG
