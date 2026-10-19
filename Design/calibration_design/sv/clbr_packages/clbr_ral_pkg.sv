/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_ral_pkg definition to include all the necessary files for the clbr_ral_agent
 * Contains   :
 *   - clbr_ral_pkg definition 
 *   - file inclusions for clbr_ral_agent
 * ------------------------------------------------------------------- */

 `ifndef CLBR_RAL_PKG
 `define CLBR_RAL_PKG
/* ------------------------------------------------------------------- */
	`include "uvm_macros.svh"
	`include "../clbr_ral/clbr_reg_def.sv"
	import uvm_pkg::*;
	`include "../clbr_ral/clbr_udp_initialization_registers/udp_initialization_registers_lib.sv"
	`include "../clbr_ral/clbr_interrupt_registers/interrupt_registers_lib.sv"
	`include "../clbr_ral/clbr_engine_registers/engine_registers_lib.sv"
	`include "../clbr_ral/clbr_udp_reg_block.sv"
	`include "../clbr_ral/clbr_interrupt_reg_block.sv"
	`include "../clbr_ral/clbr_engine_reg_block.sv"
	`include "../clbr_ral/clbr_invalid_regs/clbr_invalid_reg.sv"
	`include "../clbr_ral/clbr_top_reg_block.sv"
	`include "../clbr_ral/clbr_adapter.sv"
	`endif




