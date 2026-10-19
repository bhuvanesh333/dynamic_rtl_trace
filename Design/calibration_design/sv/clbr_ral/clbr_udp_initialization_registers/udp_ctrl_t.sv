/* -------------------------------------------------------------------
 * File: udp_ctrl_t.sv
 * Description: UVM register model for UDP control register
 *              - Defines the udp_ctrl_t class extending uvm_reg
 *              - Contains fields for controlling UDP behavior
 *              - Provides a build method to configure the register fields
 * ------------------------------------------------------------------- */
`ifndef UDP_CTRL_T
`define UDP_CTRL_T

class udp_ctrl_t extends uvm_reg;
	`uvm_object_utils(udp_ctrl_t)
  
	// Register fields declaration
	// -------------------------------------------------------------------
	rand uvm_reg_field udp_enable;        // width : 1,  reset value : 0, access : RW
	rand uvm_reg_field udp_pattern_type;  // width : 3,  reset value : 0, access : RW
	rand uvm_reg_field udp_cyc_time;      // width : 3,  reset value : 0, access : RW
	rand uvm_reg_field non_stop_udp;      // width : 1,  reset value : 0, access : RW
	rand uvm_reg_field reserved;          // width : 24, reset value : 0, access : RO
	// -------------------------------------------------------------------

  
	// Constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------


  
	// Build method to configure the register fields
	// -------------------------------------------------------------------
	virtual function void build();
	  // Register fields creation
		// -------------------------------------------------------------------
		udp_enable       = uvm_reg_field::type_id::create("udp_enable");
		udp_pattern_type = uvm_reg_field::type_id::create("udp_pattern_type");
		udp_cyc_time     = uvm_reg_field::type_id::create("udp_cyc_time");
		non_stop_udp     = uvm_reg_field::type_id::create("non_stop_udp");
		reserved         = uvm_reg_field::type_id::create("reserved");
		// -------------------------------------------------------------------

		// Register fields configuration
		// -------------------------------------------------------------------
		udp_enable.configure(
			.size      (1),
			.reset     ('h0),
			.parent    (this),
			.access    ("RW"),
			.is_rand   (1),
			.lsb_pos   (0),
			.volatile  (1),
			.has_reset (1),
			.individually_accessible(1)
		);

		udp_pattern_type.configure(
			.parent(this),
			.size      (3),
			.lsb_pos   (1),
			.access    ("RW"),
			.volatile  (1),
			.reset     ('h0),
			.has_reset (1),
			.is_rand   (1),
			.individually_accessible(1)
		);

		udp_cyc_time.configure(
			.parent(this),
			.size(3),
			.lsb_pos(4),
			.access("RW"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);

		non_stop_udp .configure(
			.parent(this),
			.size(1),
			.lsb_pos(7),
			.access("RW"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);

		reserved .configure(
			.parent(this),
			.size(24),
			.lsb_pos(8),
			.access("RO"),
			.volatile(1),
			.reset('h0),
			.has_reset(1),
			.is_rand(1),
			.individually_accessible(1)
		);
	endfunction: build
	// -------------------------------------------------------------------
endclass: udp_ctrl_t

`endif // UDP_CTRL_T
