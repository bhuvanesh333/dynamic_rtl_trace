/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_prbs_tx_pkg definition to include all the necessary files for the clbr_prbs_tx_agent
 * Contains   :
 *   - clbr_prbs_tx_pkg definition 
 *   - file inclusions for clbr_prbs_tx_agent
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_TX_PKG
 `define CLBR_PRBS_TX_PKG

package clbr_prbs_tx_pkg;
	`include "../clbr_defines.sv"
	`include "uvm_macros.svh"
	`include "../clbr_ral/clbr_reg_def.sv"
	import uvm_pkg::*;
	`include "../clbr_configs/clbr_prbs_tx_config.sv"
	`include "../clbr_agents/clbr_prbs_tx_agent/clbr_prbs_tx_seq_item.sv"
	`include "../clbr_agents/clbr_prbs_tx_agent/clbr_prbs_tx_monitor.sv"
	`include "../clbr_agents/clbr_prbs_tx_agent/clbr_prbs_tx_agent.sv"
endpackage: clbr_prbs_tx_pkg
 `endif // CLBR_PRBS_TX_PKG
