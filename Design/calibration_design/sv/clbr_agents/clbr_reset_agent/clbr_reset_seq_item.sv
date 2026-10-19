/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_reset_seq_item
 * Contains   : - reset and duration attributes
 * ------------------------------------------------------------------- */
 `ifndef CLBR_RESET_SEQ_ITEM
 `define CLBR_RESET_SEQ_ITEM
class clbr_reset_seq_item extends uvm_sequence_item;
	rand bit      prst_n;
	rand bit[3:0] reset_period;
	rand int      delay_cnt;

	// factory registration
	// -------------------------------------------------------------------
	`uvm_object_utils_begin(clbr_reset_seq_item)
		`uvm_field_int (prst_n,       UVM_ALL_ON)
		`uvm_field_int (reset_period, UVM_ALL_ON)
		`uvm_field_int (delay_cnt,    UVM_ALL_ON)
	`uvm_object_utils_end
	// -------------------------------------------------------------------
  

	// constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name);
		`uvm_info(get_type_name(), "RESET SEQ ITEM CREATED", UVM_HIGH)
	endfunction: new
	// -------------------------------------------------------------------
endclass: clbr_reset_seq_item
`endif //CLBR_RESET_SEQ_ITEM

