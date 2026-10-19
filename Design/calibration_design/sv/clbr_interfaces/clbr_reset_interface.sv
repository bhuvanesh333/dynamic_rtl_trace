/* -------------------------------------------------------------------
 * File       : clbr_reset_interface.sv
 * Author     : Team A
 * Description: Interface global reset
 * Contains   : - clbr_reset_interface  definition and signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_RESET_INTERFACE
`define CLBR_RESET_INTERFACE


interface clbr_reset_interface( input logic pclk);
  // reset signal
	logic prst_n;
  


	// driver clocking block
	// -------------------------------------------------------------------
	clocking dr_cb@(posedge pclk);
		default input #1 output #0;
		output prst_n;
	endclocking:dr_cb
	// -------------------------------------------------------------------
  

	// monitor clocking block
	// -------------------------------------------------------------------
	clocking mr_cb@(posedge pclk);
		default input #1 output #0;
		input prst_n;
	endclocking:mr_cb
  // -------------------------------------------------------------------
endinterface: clbr_reset_interface
`endif //CLBR_RESET_INTERFACE