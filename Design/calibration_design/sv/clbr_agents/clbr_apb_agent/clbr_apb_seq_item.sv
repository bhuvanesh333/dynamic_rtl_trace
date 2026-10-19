/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: APB Sequence item
 * Contains   :
 *   - APB signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_APB_SEQ_ITEM
`define CLBR_APB_SEQ_ITEM

class clbr_apb_seq_item extends uvm_sequence_item;
  rand bit[`ADDR_WIDTH-1:0] paddr;
  rand bit[`DATA_WIDTH-1:0] pwdata;
  bit     [`DATA_WIDTH-1:0] prdata;
	rand bit[`STRB_WIDTH-1:0] pstrb;
  rand bit                  pwrite;
	rand bit                  psel;
	rand bit                  penable;
  bit                       pslverr;
  bit                       pready;
  
	// * Factory registration
	// -------------------------------------------------------------------
	`uvm_object_utils_begin(clbr_apb_seq_item)
	`uvm_field_int (paddr,  UVM_ALL_ON)
	`uvm_field_int (pwdata, UVM_ALL_ON)
	`uvm_field_int (prdata, UVM_ALL_ON)
	`uvm_field_int (pwrite, UVM_ALL_ON)
	`uvm_field_int (pslverr,UVM_ALL_ON)
	`uvm_field_int (pready, UVM_ALL_ON)
	`uvm_field_int (penable,UVM_ALL_ON)
	`uvm_field_int (psel,   UVM_ALL_ON)
	`uvm_field_int (pstrb,  UVM_ALL_ON)
	`uvm_object_utils_end
	// -------------------------------------------------------------------
  
	// * Constructor method
	function new(string name="");
	  super.new(name);
		`uvm_info(get_type_name(), "Inside apb sequence item new method", UVM_HIGH)
	endfunction:new

endclass:clbr_apb_seq_item

`endif //CLBR_APB_SEQ_ITEM
