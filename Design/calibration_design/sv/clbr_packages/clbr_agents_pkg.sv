/* -------------------------------------------------------------------
 * File       : clbr_agents_pkg.sv
 * Author     : Team A
 * Description: File inclusions for clbr_agents_pkg
 * Contains   : - clbr_agents_pkg  definition and signals
 * ------------------------------------------------------------------- */


`ifndef CLBR_AGENTS_PKG
`define CLBR_AGENTS_PKG

// file includes
// -------------------------------------------------------------------
`include "clbr_apb_pkg.sv"
`include "clbr_interrupt_pkg.sv"
`include "clbr_prbs_rx_pkg.sv"
`include "clbr_prbs_tx_pkg.sv"
`include "clbr_reset_pkg.sv"
`include "clbr_udp_pkg.sv"
// -------------------------------------------------------------------

// package definition
// -------------------------------------------------------------------
package clbr_agents_pkg;
 `include "../clbr_defines.sv"
 `include "../clbr_ral/clbr_reg_def.sv"
	import uvm_pkg::*;
	import clbr_apb_pkg::*;
	import clbr_interrupt_pkg::*;
	import clbr_prbs_rx_pkg::*;
	import clbr_prbs_tx_pkg::*;
	import clbr_reset_pkg::*;
	import clbr_udp_pkg::*;
endpackage: clbr_agents_pkg 
// -------------------------------------------------------------------
`endif //CLBR_AGENTS_PKG