/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_tx Sequence item
 * Contains   :
 *   - prbs_tx signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_TX_SEQ_ITEM
`define CLBR_PRBS_TX_SEQ_ITEM
class clbr_prbs_tx_seq_item extends uvm_sequence_item;
  	bit[31:0] prbs_tx_data;
	  bit       prbs_tx_valid;
	
	// factory registration
	`uvm_object_utils_begin(clbr_prbs_tx_seq_item)
		`uvm_field_int (prbs_tx_data, UVM_ALL_ON)
		`uvm_field_int (prbs_tx_valid,UVM_ALL_ON)
	`uvm_object_utils_end
  

	// construcytor method
	// -------------------------------------------------------------------
	function new(string name="");
		super.new(name);
	endfunction:new
	// -------------------------------------------------------------------

endclass:clbr_prbs_tx_seq_item
`endif //CLBR_PRBS_TX_SEQ_ITEM

