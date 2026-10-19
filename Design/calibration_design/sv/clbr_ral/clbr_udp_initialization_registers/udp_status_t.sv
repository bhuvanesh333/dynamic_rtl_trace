/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: udp_status register model to represent the status register
 * Contains   :
 *   - Definition of udp_status_t class
 *   - Register field declaration for udp_done, udp_overflow and reserved fields
 *   - Constructor method to initialize the register
 *   - Build method to configure the register fields with appropriate properties
 * ------------------------------------------------------------------- */

 `ifndef UDP_STATUS_T
 `define UDP_STATUS_T
 
class udp_status_t extends uvm_reg;
	`uvm_object_utils(udp_status_t)
  
	// Register fields
	// -------------------------------------------------------------------
	rand uvm_reg_field udp_done;
	rand uvm_reg_field udp_overflow;
	rand uvm_reg_field reserved;
	// -------------------------------------------------------------------
  

	// Constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  

	// Build method to define the register fields
	// -------------------------------------------------------------------
	virtual function void build();
	  
		// register fields creation
		// -------------------------------------------------------------------
		udp_done     = uvm_reg_field::type_id::create("udp_done");
		udp_overflow = uvm_reg_field::type_id::create("udp_overflow");
		reserved     = uvm_reg_field::type_id::create("reserved");
		// -------------------------------------------------------------------
    

		// register fields configuration
		// -------------------------------------------------------------------
		udp_done.configure(
			.parent(this),
			.size(1),
			.lsb_pos(0),
			.access("RO"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);
		

		udp_overflow.configure(
			.parent(this),
			.size(1),
			.lsb_pos(1),
			.access("RO"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);

		reserved.configure(
			.parent(this),
			.size(30),
			.lsb_pos(2),
			.access("RO"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);
	endfunction: build
	// -------------------------------------------------------------------
endclass: udp_status_t

 `endif // UDP_STATUS_T
