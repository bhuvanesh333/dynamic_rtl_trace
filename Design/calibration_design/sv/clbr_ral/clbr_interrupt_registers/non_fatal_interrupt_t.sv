/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: non_fatal_interrupt register model to represent the non-fatal interrupt status register
 * Contains   :
 *   - Definition of non_fatal_interrupt_t class
 *   - Register field declaration for non_fatal_interrupt
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef NON_FATAL_INTERRUPT_T
`define NON_FATAL_INTERRUPT_T

class non_fatal_interrupt_t extends uvm_reg;
	`uvm_object_utils(non_fatal_interrupt_t)
  
	// Non-fatal interrupt status register
	rand uvm_reg_field non_fatal_interrupt;

  
	// Constructor mehtod
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------

  
	// build method
	// -------------------------------------------------------------------
	virtual function void build();
		non_fatal_interrupt = uvm_reg_field::type_id::create("non_fatal_interrupt");
		non_fatal_interrupt.configure(
			.parent(this),
			.size(32),
			.lsb_pos(0),
			.access("RW"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);
	endfunction: build
	// -------------------------------------------------------------------
endclass: non_fatal_interrupt_t

`endif // NON_FATAL_INTERRUPT_T
