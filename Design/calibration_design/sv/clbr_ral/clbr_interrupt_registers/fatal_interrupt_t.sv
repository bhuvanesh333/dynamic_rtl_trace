/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: fatal_interrupt register model to represent the fatal interrupt status register
 * Contains   :
 *   - Definition of fatal_interrupt_t class
 *   - Register field declaration for fatal_interrupt
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef FATAL_INTERRUPT_T
`define FATAL_INTERRUPT_T

class fatal_interrupt_t extends uvm_reg;
	`uvm_object_utils(fatal_interrupt_t)
  
	// register fields
	rand uvm_reg_field fatal_interrupt;
  
	// constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  
	// build method
	// -------------------------------------------------------------------
	virtual function void build();
		fatal_interrupt = uvm_reg_field::type_id::create("fatal_interrupt");
		fatal_interrupt.configure(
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
endclass: fatal_interrupt_t

`endif // FATAL_INTERRUPT_T

