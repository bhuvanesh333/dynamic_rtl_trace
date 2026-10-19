/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: udp Sequence item
 * Contains   :
 *   - udp signals
 * ------------------------------------------------------------------- */
`ifndef CLBR_UDP_SEQ_ITEM
`define CLBR_UDP_SEQ_ITEM
class clbr_udp_seq_item extends uvm_sequence_item;
  bit[31:0] udp_tx_data;
	bit       udp_tx_valid;
  
	// factory registration
	`uvm_object_utils_begin(clbr_udp_seq_item)
		`uvm_field_int(udp_tx_data,UVM_ALL_ON)
		`uvm_field_int(udp_tx_valid,UVM_ALL_ON)
	`uvm_object_utils_end
  
	// constructor method
	function new(string name="");
		super.new(name);
    `uvm_info(get_type_name(),"SEQUENCE ITEM CONSTRUCTOR METHOD ",UVM_HIGH)
	endfunction:new
endclass:clbr_udp_seq_item
`endif

