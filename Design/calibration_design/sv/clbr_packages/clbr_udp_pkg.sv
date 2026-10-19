/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_udp_pkg definition to include all the necessary files for the clbr_udp_agent
 * Contains   :
 *   - clbr_udp_pkg definition 
 *   - file inclusions for clbr_udp_agent
 * ------------------------------------------------------------------- */

`ifndef CLBR_UDP_PKG
`define CLBR_UDP_PKG
package clbr_udp_pkg;
	`include "../clbr_defines.sv"
	`include "uvm_macros.svh"
	`include "../clbr_ral/clbr_reg_def.sv"
	import uvm_pkg::*;
	`include "../clbr_configs/clbr_udp_config.sv"
	`include "../clbr_agents/clbr_udp_agent/clbr_udp_seq_item.sv"
	`include "../clbr_agents/clbr_udp_agent/clbr_udp_monitor.sv"
	`include "../clbr_agents/clbr_udp_agent/clbr_udp_agent.sv"
endpackage: clbr_udp_pkg
`endif // CLBR_UDP_PKG