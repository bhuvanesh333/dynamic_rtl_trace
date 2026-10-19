/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: sw_interrupt register model to represent the sw interrupt register
 * Contains   :
 *   - Definition of sw_interrupt_t class
 *   - Register field declaration for sw_interrupt
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

 `ifndef SW_INTERRUPT_T
 `define SW_INTERRUPT_T
 
class sw_interrupt_t extends uvm_reg;
	`uvm_object_utils(sw_interrupt_t)
  
	// SW interrupt register field
	rand uvm_reg_field sw_interrupt;
  
	// Constructor for the SW interrupt register
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------


  
	// Build function to configure the SW interrupt register field
	// -------------------------------------------------------------------
	virtual function void build();
	  // register field creation
		sw_interrupt = uvm_reg_field::type_id::create("sw_interrupt");

		// register field configuration
		sw_interrupt.configure(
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
endclass: sw_interrupt_t

`endif // SW_INTERRUPT_T
