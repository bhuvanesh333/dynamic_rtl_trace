/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: A package for the CLBR APB agent, including all necessary file inclusions and package imports
 * Contains   :
 *   - clbr_apb_pkg definition
 *   - file inclusions for APB agent's sequence item, driver, monitor, and agent class
 * ------------------------------------------------------------------- */

`ifndef CLBR_APB_PKG
`define CLBR_APB_PKG

package clbr_apb_pkg;
  `include "../clbr_defines.sv"
	`include "uvm_macros.svh"
  `include "../clbr_ral/clbr_reg_def.sv"
  import uvm_pkg::*;
  `include "../clbr_configs/clbr_apb_config.sv"
  `include "../clbr_agents/clbr_apb_agent/clbr_apb_seq_item.sv"
  `include "../clbr_agents/clbr_apb_agent/clbr_apb_driver.sv"
  `include "../clbr_agents/clbr_apb_agent/clbr_apb_monitor.sv"
  `include "../clbr_agents/clbr_apb_agent/clbr_apb_agent.sv"
endpackage: clbr_apb_pkg
`endif // CLBR_APB_PKG
