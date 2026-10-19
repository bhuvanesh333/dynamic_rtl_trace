/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: interrupt_mask_sw register model to represent the software interrupt mask register
 * Contains   :
 *   - Definition of interrupt_mask_sw_t class
 *   - Register field declaration for interrupt_mask_sw
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef INTERRUPT_MASK_SW_T
`define INTERRUPT_MASK_SW_T

class interrupt_mask_sw_t extends uvm_reg;
	`uvm_object_utils(interrupt_mask_sw_t)
  
	// Register field declaration
	rand uvm_reg_field interrupt_mask_sw;

  // constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  
	// buiold method
	// -------------------------------------------------------------------
	virtual function void build();
	// register field creation
		interrupt_mask_sw = uvm_reg_field::type_id::create("interrupt_mask_sw");

		// register field configuration
		// -------------------------------------------------------------------
		interrupt_mask_sw.configure(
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
endclass: interrupt_mask_sw_t

`endif // INTERRUPT_MASK_SW_T
