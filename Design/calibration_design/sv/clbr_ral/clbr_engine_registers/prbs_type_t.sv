/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: prbs_type register model to represent the prbs_type register
 * Contains   :
 *   - Definition of prbs_type_t class
 *   - Register fields declaration for prbs_sel and prbs_cfg
 *   - Constructor method to initialize the register 
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */


`ifndef PRBS_TYPE_T_SV
`define PRBS_TYPE_T_SV

class prbs_type_t extends uvm_reg;
	`uvm_object_utils(prbs_type_t)
  
	// register fields
	rand uvm_reg_field prbs_sel;
	rand uvm_reg_field prbs_cfg;
  
	// new method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  
  // build method
	// -------------------------------------------------------------------
	virtual function void build();
	  // register fields creation
		// -------------------------------------------------------------------
		prbs_sel = uvm_reg_field::type_id::create("prbs_sel");
		prbs_cfg = uvm_reg_field::type_id::create("prbs_cfg");
		// -------------------------------------------------------------------
    
		// configuring register fields
		// -------------------------------------------------------------------
		prbs_sel.configure(
			.parent   (this),
			.size     (2),
			.lsb_pos  (0),
			.access   ("RW"),
			.volatile (1),
			.reset    ('b00),
			.has_reset(1),
			.is_rand  (1),
			.individually_accessible(1)
		);

    
		prbs_cfg.configure(
			.parent   (this),
			.size     (30),
			.lsb_pos  (2),
			.access   ("RW"),
			.volatile (1),
			.reset    ('b00),
			.has_reset(0),
			.is_rand  (1),
			.individually_accessible(1)
		);
		// -------------------------------------------------------------------

	endfunction: build
	// -------------------------------------------------------------------
	
endclass: prbs_type_t
`endif // PRBS_TYPE_T_SV
