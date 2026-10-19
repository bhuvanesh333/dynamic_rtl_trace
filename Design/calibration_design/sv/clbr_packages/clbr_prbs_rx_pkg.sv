/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_prbs_rx_pkg definition to include all the necessary files for the clbr_prbs_rx_agent
 * Contains   :
 *   - clbr_prbs_rx_pkg definition 
 *   - file inclusions for clbr_prbs_rx_agent
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_RX_PKG
 `define CLBR_PRBS_RX_PKG

package clbr_prbs_rx_pkg;
	`include "../clbr_defines.sv"
	`include "uvm_macros.svh"
 	`include "../clbr_ral/clbr_reg_def.sv"
	import uvm_pkg::*;
	`include "../clbr_configs/clbr_prbs_rx_config.sv"
	`include "../clbr_agents/clbr_prbs_rx_agent/clbr_prbs_rx_seq_item.sv"
	`include "../clbr_agents/clbr_prbs_rx_agent/clbr_prbs_rx_driver.sv"
	`include "../clbr_agents/clbr_prbs_rx_agent/clbr_prbs_rx_monitor.sv"
	`include "../clbr_agents/clbr_prbs_rx_agent/clbr_prbs_rx_agent.sv"
endpackage: clbr_prbs_rx_pkg
 `endif // CLBR_PRBS_RX_PKG
