
/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_udp_reg_block to model the register block of clbr_udp
 * Contains   :
 *   - Definition of clbr_udp_reg_block class which extends uvm_reg_block
 *   - Register models for control, pattern, status and transmitted count
 *   - Constructor method to initialize the reg block
 *   - Build method to create, build and configure registers, and create map
 * ------------------------------------------------------------------- */

`ifndef CLBR_UDP_REG_BLOCK
`define CLBR_UDP_REG_BLOCK

class clbr_udp_reg_block extends uvm_reg_block;
	`uvm_object_utils(clbr_udp_reg_block)
  
	// * Register models
	// -------------------------------------------------------------------
	rand udp_ctrl_t    udp_ctrl     ;
	rand udp_pattern_t udp_pattern_1;
	rand udp_pattern_t udp_pattern_2;
	rand udp_pattern_t udp_pattern_3;
	rand udp_pattern_t udp_pattern_4;
	rand udp_pattern_t udp_pattern_5;
	rand udp_status_t  udp_status   ;
	rand udp_transmitted_count_t udp_transmitted_count;

	

	// * Constructor method
	// -------------------------------------------------------------------
	function new(string name = "udp_reg_block");
		super.new(name, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  


	// * Build method
	// -------------------------------------------------------------------
	virtual function void build();
	  // creating udp registers
		// -------------------------------------------------------------------
		udp_ctrl              =    udp_ctrl_t::type_id::create("udp_ctrl"     );
		udp_pattern_1         = udp_pattern_t::type_id::create("udp_pattern_1");
		udp_pattern_2         = udp_pattern_t::type_id::create("udp_pattern_2");
		udp_pattern_3         = udp_pattern_t::type_id::create("udp_pattern_3");
		udp_pattern_4         = udp_pattern_t::type_id::create("udp_pattern_4");
		udp_pattern_5         = udp_pattern_t::type_id::create("udp_pattern_5");
		udp_status            =  udp_status_t::type_id::create("udp_status"   );
		udp_transmitted_count = udp_transmitted_count_t::type_id::create("udp_transmitted_count");
		// -------------------------------------------------------------------

		// building registers
		// -------------------------------------------------------------------
		udp_ctrl.build();
		udp_pattern_1.build('hf0f0f0f0); // arugument : reset value
		udp_pattern_2.build('h50f050f0);
		udp_pattern_3.build('haa55aa55);
		udp_pattern_4.build('h55aa55aa);
		udp_pattern_5.build('h0abee500);
		udp_status.build();
		udp_transmitted_count.build();
		// -------------------------------------------------------------------
    

		// configuing registers
		// -------------------------------------------------------------------
		udp_ctrl.configure(this);
		udp_pattern_1.configure(this);
		udp_pattern_2.configure(this);
		udp_pattern_3.configure(this);
		udp_pattern_4.configure(this);
		udp_pattern_5.configure(this);
		udp_status.configure(this);
		udp_transmitted_count.configure(this);
		// -------------------------------------------------------------------

    // creating map
		
		default_map = create_map(.name("udp_reg_map"), .base_addr('h1000), .n_bytes(4), .endian(UVM_LITTLE_ENDIAN));
	 	
		// adding registers to the map
		// -------------------------------------------------------------------
		default_map.add_reg(.rg(udp_ctrl), 		  .offset(8'h00), .rights("RW"));
		default_map.add_reg(.rg(udp_pattern_1), .offset(8'h04), .rights("RW"));
	 	default_map.add_reg(.rg(udp_pattern_2), .offset(8'h08), .rights("RW"));
	 	default_map.add_reg(.rg(udp_pattern_3), .offset(8'h0c), .rights("RW"));
	 	default_map.add_reg(.rg(udp_pattern_4), .offset(8'h10), .rights("RW"));
	 	default_map.add_reg(.rg(udp_pattern_5), .offset(8'h14), .rights("RW"));
		default_map.add_reg(.rg(udp_status), 		.offset(8'h18), .rights("RW"));
		default_map.add_reg(.rg(udp_transmitted_count), .offset(8'h1c), .rights("RW"));
    // -------------------------------------------------------------------

		
		lock_model();
	endfunction: build
endclass: clbr_udp_reg_block

`endif // CLBR_UDP_REG_BLOCK
