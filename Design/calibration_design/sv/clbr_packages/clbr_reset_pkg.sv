/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_reset_pkg definition to include all the necessary files for the clbr_reset_agent
 * Contains   :
 *   - clbr_reset_pkg definition 
 *   - file inclusions for clbr_reset_agent
 * ------------------------------------------------------------------- */

 `ifndef CLBR_RESET_PKG
 `define CLBR_RESET_PKG
 
package clbr_reset_pkg;
	`include "../clbr_defines.sv"
	`include "uvm_macros.svh"
  `include "../clbr_ral/clbr_reg_def.sv"
  import uvm_pkg::*;
  `include "../clbr_configs/clbr_reset_config.sv"
  `include "../clbr_agents/clbr_reset_agent/clbr_reset_seq_item.sv"
  `include "../clbr_agents/clbr_reset_agent/clbr_reset_driver.sv"
  `include "../clbr_agents/clbr_reset_agent/clbr_reset_monitor.sv"
  `include "../clbr_agents/clbr_reset_agent/clbr_reset_agent.sv"
endpackage: clbr_reset_pkg

 `endif // CLBR_RESET_PKG
