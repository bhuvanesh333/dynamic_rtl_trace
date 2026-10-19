/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: udp_pattern register model to represent the pattern register
 * Contains   :
 *   - Definition of udp_pattern_t class
 *   - Register field declaration for udp_pattern
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef UDP_PATTERN_T
`define UDP_PATTERN_T

class udp_pattern_t extends uvm_reg;
	`uvm_object_utils(udp_pattern_t)
  
	
	rand uvm_reg_field udp_pattern; // register field
	bit[31:0]          reset_value; // reset value
  
	// constructor mehtod
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------

  
	// build method to create and configure the register fields
	// -------------------------------------------------------------------
	virtual function void build(bit[31:0] reset_value);
	  // register field creation
		udp_pattern = uvm_reg_field::type_id::create("udp_pattern");

		// register field configuration
		// -------------------------------------------------------------------
		udp_pattern.configure(
			.parent(this),
			.size(32),
			.lsb_pos(0),
			.access("RW"),
			.volatile(1),
			.reset(reset_value),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
	  );
		// -------------------------------------------------------------------
	endfunction: build
endclass: udp_pattern_t

`endif // UDP_PATTERN_T

