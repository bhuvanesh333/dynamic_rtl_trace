/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: interrupt Sequence item
 * Contains   :
 *   - interrupt signals
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTRP_SEQ_ITEM
`define CLBR_INTRP_SEQ_ITEM

class clbr_intrp_seq_item extends uvm_sequence_item;
  
  // * Data members representing the interrupt sequence item
  rand bit hw_non_fatal_set     ;
  rand bit hw_fatal_set         ;
  bit      sw_intr_active       ;
  bit      non_fatal_intr_active;
  bit      fatal_intr_active    ;
  
  // * FACTORY registration for the sequence item
  `uvm_object_utils_begin(clbr_intrp_seq_item)
	`uvm_field_int (hw_non_fatal_set,      UVM_ALL_ON)
	`uvm_field_int (hw_fatal_set,          UVM_ALL_ON)
	`uvm_field_int (sw_intr_active,        UVM_ALL_ON)
	`uvm_field_int (non_fatal_intr_active, UVM_ALL_ON)
	`uvm_field_int (fatal_intr_active,     UVM_ALL_ON)
  `uvm_object_utils_end
  
  // * Constructor method for the sequence item
  // -------------------------------------------------------------------
  function new(string name="");
    super.new(name);
    `uvm_info(get_type_name(), "intrp seq item created", UVM_HIGH)
  endfunction: new
  // -------------------------------------------------------------------

endclass: clbr_intrp_seq_item

`endif //CLBR_INTRP_SEQ_ITEM