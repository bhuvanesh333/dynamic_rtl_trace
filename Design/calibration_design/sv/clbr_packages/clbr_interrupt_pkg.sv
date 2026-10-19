/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_interrupt_pkg definition to include all the necessary files for the clbr_interrupt_agent
 * Contains   :
 *   - clbr_interrupt_pkg definition 
 *   - file inclusions for clbr_interrupt_agent
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTERRUPT_PKG
`define CLBR_INTERRUPT_PKG

package clbr_interrupt_pkg;
	`include "../clbr_defines.sv"
	`include "uvm_macros.svh"
 	`include "../clbr_ral/clbr_reg_def.sv"

	import uvm_pkg::*;
	`include "../clbr_configs/clbr_intrp_config.sv"
	`include "../clbr_agents/clbr_intrp_agent/clbr_intrp_seq_item.sv"
	`include "../clbr_agents/clbr_intrp_agent/clbr_intrp_driver.sv"
	`include "../clbr_agents/clbr_intrp_agent/clbr_intrp_monitor.sv"
	`include "../clbr_agents/clbr_intrp_agent/clbr_intrp_agent.sv"
endpackage: clbr_interrupt_pkg
`endif // CLBR_INTERRUPT_PKG
