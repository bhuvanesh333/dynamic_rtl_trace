/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_intrp Sequence item
 * Contains   :
 *   - prbs_intrp signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_PRBS_RX_SEQ_ITEM
`define CLBR_PRBS_RX_SEQ_ITEM
class clbr_prbs_rx_seq_item extends uvm_sequence_item;
  	
	rand bit[31:0] prbs_rx_data;
	rand bit       prbs_rx_valid;
	
	// * factory refgistration for the sequence item
	`uvm_object_utils_begin(clbr_prbs_rx_seq_item)
		`uvm_field_int (prbs_rx_data, UVM_ALL_ON)
		`uvm_field_int (prbs_rx_valid,UVM_ALL_ON)
	`uvm_object_utils_end
  
	// * constructor method for the sequence item
	// -------------------------------------------------------------------
	function new(string name="");
		super.new(name);
    `uvm_info(get_type_name(),"SEQUENCE ITEM CONSTRUCTOR METHOD ",UVM_HIGH)
	endfunction:new
	// -------------------------------------------------------------------

endclass:clbr_prbs_rx_seq_item
`endif //CLBR_PRBS_RX_SEQ_ITEM

