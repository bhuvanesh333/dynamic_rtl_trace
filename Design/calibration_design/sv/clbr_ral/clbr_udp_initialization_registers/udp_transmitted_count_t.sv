/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: udp_transmitted_count register model to represent the transmitted count register
 * Contains   :
 *   - Definition of udp_transmitted_count_t class
 *   - Register field declaration for udp_transmitted_count
 *   - Constructor method to initialize the register
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef UDP_TRANSMITTED_COUNT_T
`define UDP_TRANSMITTED_COUNT_T

class udp_transmitted_count_t extends uvm_reg;
	`uvm_object_utils(udp_transmitted_count_t)
  
	// Register field declaration
	rand uvm_reg_field udp_transmitted_count;
  
	// Constructor  function
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
  
	// Build function to configure the register field
	virtual function void build();
		udp_transmitted_count = uvm_reg_field::type_id::create("udp_transmitted_count");
		udp_transmitted_count.configure(
			.parent(this),
			.size(32),
			.lsb_pos(0),
			.access("RO"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1));
	endfunction: build
endclass: udp_transmitted_count_t

`endif // UDP_TRANSMITTED_COUNT_T
