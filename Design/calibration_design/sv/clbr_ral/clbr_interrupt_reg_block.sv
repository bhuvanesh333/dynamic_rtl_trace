/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_interrupt_reg_block to model the interrupt register block
 * Contains   :
 *   - Definition of clbr_interrupt_reg_block class
 *   - Register models for fatal, non-fatal and software interrupts and their masks
 *   - Constructor method to initialize the reg block
 *   - Build method to create, build and configure registers, and create map
 * ------------------------------------------------------------------- */

`ifndef CLBR_INTERRUPT_REG_BLOCK
`define CLBR_INTERRUPT_REG_BLOCK

class clbr_interrupt_reg_block extends uvm_reg_block;
	`uvm_object_utils(clbr_interrupt_reg_block)
  
	// * Register models
	// -------------------------------------------------------------------
	rand interrupt_mask_fatal_t     interrupt_mask_fatal    ;
	rand fatal_interrupt_t          fatal_interrupt         ;
	rand interrupt_mask_non_fatal_t interrupt_mask_non_fatal;
	rand non_fatal_interrupt_t      non_fatal_interrupt     ;
	rand interrupt_mask_sw_t        interrupt_mask_sw       ;
	rand sw_interrupt_t             sw_interrupt            ;
	
	// * Constructor method
	// -------------------------------------------------------------------
	function new(string name = "udp_reg_block");
		super.new(name, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  
	// * Build function
	// -------------------------------------------------------------------
	virtual function void build();
    // creating registers
		// -------------------------------------------------------------------
		interrupt_mask_fatal     =     interrupt_mask_fatal_t::type_id::create("interrupt_mask_fatal");
		fatal_interrupt          =          fatal_interrupt_t::type_id::create("fatal_interrupt");
		interrupt_mask_non_fatal = interrupt_mask_non_fatal_t::type_id::create("interrupt_mask_non_fatal");
		non_fatal_interrupt      =      non_fatal_interrupt_t::type_id::create("non_fatal_interrupt");
		interrupt_mask_sw        =        interrupt_mask_sw_t::type_id::create("interrupt_mask_sw");
		sw_interrupt             =             sw_interrupt_t::type_id::create("sw_interrupt");
		// -------------------------------------------------------------------
		

		// building registers
		// -------------------------------------------------------------------
		interrupt_mask_fatal.build();
		fatal_interrupt.build();
		interrupt_mask_non_fatal.build();
		non_fatal_interrupt.build();
		interrupt_mask_sw.build();
		sw_interrupt.build();
		// -------------------------------------------------------------------
		

		// configuring registers
		// -------------------------------------------------------------------
		interrupt_mask_fatal.configure(this);
		fatal_interrupt.configure(this);
		interrupt_mask_non_fatal.configure(this);
		non_fatal_interrupt.configure(this);
		interrupt_mask_sw.configure(this);
		sw_interrupt.configure(this);
		// -------------------------------------------------------------------
    

		// creating map
		default_map = create_map(.name("default_name"), .base_addr('h2000), .n_bytes(4), .endian(UVM_LITTLE_ENDIAN));
    

		// adding registers to the map
		// -------------------------------------------------------------------
	 	default_map.add_reg( .rg(interrupt_mask_fatal    ), .offset(8'h00), .rights("RW"));
		default_map.add_reg( .rg(fatal_interrupt         ), .offset(8'h04), .rights("RW"));
		default_map.add_reg( .rg(interrupt_mask_non_fatal), .offset(8'h08), .rights("RW"));
		default_map.add_reg( .rg(non_fatal_interrupt     ), .offset(8'h0c), .rights("RW"));
	 	default_map.add_reg( .rg(interrupt_mask_sw       ), .offset(8'h10), .rights("RW"));
	 	default_map.add_reg( .rg(sw_interrupt            ), .offset(8'h14), .rights("RW"));

		lock_model();
	endfunction: build
	// -------------------------------------------------------------------
endclass: clbr_interrupt_reg_block

`endif // CLBR_INTERRUPT_REG_BLOCK
