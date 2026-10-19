/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: interrupt_mask_fatal register model to represent the fatal interrupt mask register
 * Contains   :
 *   - Definition of interrupt mask fatal_t class
 *   - Register field declaration for interrupt_mask_fatal
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */
`ifndef INTERRUPT_MASK_FATAL_T
`define INTERRUPT_MASK_FATAL_T

class interrupt_mask_fatal_t extends uvm_reg;
	`uvm_object_utils(interrupt_mask_fatal_t)
  
	// Register field declaration
	rand uvm_reg_field interrupt_mask_fatal;
  
	// Constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  


	// Build function to create and configure the register field
	// -------------------------------------------------------------------
	virtual function void build();
		interrupt_mask_fatal = uvm_reg_field::type_id::create("interrupt_mask_fatal");
		interrupt_mask_fatal.configure(
			.parent(this),
			.size(32),
			.lsb_pos(0),
			.access("RW"),
			.volatile(1),
			.reset('hffffffff),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
	);
	endfunction: build
	// -------------------------------------------------------------------
endclass: interrupt_mask_fatal_t

`endif // INTERRUPT_MASK_FATAL_T
