/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_top_reg_block to model the top register block
 * Contains   :
 *   - Definition of clbr_top_reg_block class which extends uvm_reg_block
 *   - Register models for udp, engine and interrupt reg blocks
 *   - Constructor method to initialize the reg block
 *   - Build method to create, build and configure registers, create map and add submaps
 * ------------------------------------------------------------------- */


`ifndef CLBR_TOP_REG_BLOCK
`define CLBR_TOP_REG_BLOCK

class clbr_top_reg_block extends uvm_reg_block;
	`uvm_object_utils(clbr_top_reg_block)
  
	// * Register models
	// -------------------------------------------------------------------
	rand clbr_udp_reg_block       udp_reg_model      ;
	rand clbr_engine_reg_block    engine_reg_model   ;
	rand clbr_interrupt_reg_block interrupt_reg_model;
	// -------------------------------------------------------------------
	
	// invalid register for testing error handling
	rand clbr_invalid_reg invalid_reg;
	// -------------------------------------------------------------------

	// * Constructor method
	// -------------------------------------------------------------------
	function new(string name = "clbr_top_reg_block");
		super.new(name, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  
	// * Build method
	// -------------------------------------------------------------------
	virtual function void build();
	  // creating regiters
		// -------------------------------------------------------------------
		udp_reg_model      = clbr_udp_reg_block::type_id::create ("udp_reg_model"      );
		engine_reg_model   = clbr_engine_reg_block::type_id::create ("engine_reg_model"   );
		interrupt_reg_model= clbr_interrupt_reg_block::type_id::create ("interrupt_reg_model");

		invalid_reg           = clbr_invalid_reg::type_id::create("invalid_reg");
    // -------------------------------------------------------------------
 
		
		// building registers
		// -------------------------------------------------------------------
		udp_reg_model      .build();
		engine_reg_model   .build();
		interrupt_reg_model.build();
		invalid_reg        .build();
		// -------------------------------------------------------------------
    
		// configuring registers
		// -------------------------------------------------------------------
		udp_reg_model.configure(this, "");
   	engine_reg_model.configure(this, "");	
    interrupt_reg_model.configure(this, "");
		invalid_reg.configure(this);

		// -------------------------------------------------------------------


		default_map = create_map(
			.name("top_reg_map"), 
			.base_addr('h0000), 
			.n_bytes(4), 
			.endian(UVM_LITTLE_ENDIAN)
		);
    
		default_map.add_reg(.rg(invalid_reg), .offset(8'h20), .rights("RW"));
    
		// adding registers to the map
		// -------------------------------------------------------------------
		default_map.add_submap (udp_reg_model.default_map,       16'h1000);
	 	default_map.add_submap (interrupt_reg_model.default_map, 16'h2000);
	 	default_map.add_submap (engine_reg_model.default_map,    16'h3000);
		// -------------------------------------------------------------------

		// setting auto predict
		// -------------------------------------------------------------------
		default_map.set_auto_predict(1);
		udp_reg_model.default_map.set_auto_predict(1);
		interrupt_reg_model.default_map.set_auto_predict(1);
		engine_reg_model.default_map.set_auto_predict(1);
		// -------------------------------------------------------------------
		lock_model();
	endfunction: build
	// -------------------------------------------------------------------
endclass: clbr_top_reg_block

`endif // CLBR_TOP_REG_BLOCK
