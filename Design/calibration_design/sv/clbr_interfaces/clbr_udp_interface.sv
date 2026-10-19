/* -------------------------------------------------------------------
 * File       : clbr_udp_interface.sv
 * Author     : Team A
 * Description: Interface for UDP
 * Contains   : - clbr_udp_interface  definition and signals
 * ------------------------------------------------------------------- */
`ifndef CLBR_UDP_INTERFACE
`define CLBR_UDP_INTERFACE


interface clbr_udp_interface(input logic pclk,prst_n);
  
	// UDP Tx signals
	// -------------------------------------------------------------------
	logic                  udp_tx_valid;
	logic[`DATA_WIDTH-1:0] udp_tx_data;
	// -------------------------------------------------------------------


  // MONIOTR CLOCKING BLOCK
	// -------------------------------------------------------------------
	clocking mr_cb@(posedge pclk);
		default input #1 output #0;
		input udp_tx_valid;
		input udp_tx_data;
	endclocking:mr_cb
  // -------------------------------------------------------------------

endinterface: clbr_udp_interface
`endif //CLBR_UDP_INTERFACE
