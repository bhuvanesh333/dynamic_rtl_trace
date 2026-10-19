/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_engine_reg_block to model the register block of prbs engine
 * Contains   :
 *   - Definition of clbr_engine_reg_block class which extends uvm_reg_block
 *   - Register models for setting tx prbs count, enabling tx and rx prbs,
 *     receiving count, error count and prbs type
 *   - Constructor method to initialize the reg block
 *   - Build method to create, build and configure registers, create map and add registers to map
 * ------------------------------------------------------------------- */

`ifndef CLBR_ENGINE_REG_BLOCK
`define CLBR_ENGINE_REG_BLOCK
class clbr_engine_reg_block extends uvm_reg_block;
	`uvm_object_utils(clbr_engine_reg_block)
  
	// * Register models
	// -------------------------------------------------------------------
	rand set_tx_prbs_count_t     set_tx_prbs_count;
	rand tx_and_rx_prbs_enable_t tx_and_rx_prbs_enable;
	rand rx_prbs_rcv_count_t     rx_prbs_rcv_count;
	rand rx_prbs_error_count_t   rx_prbs_error_count;
	rand prbs_type_t             prbs_type;
	// -------------------------------------------------------------------

	// * Constructor method	
	// -------------------------------------------------------------------
	function new(string name = "udp_reg_block");
		super.new(name, UVM_CVR_ALL);
	endfunction
	// -------------------------------------------------------------------
  


	// * Build function
	// -------------------------------------------------------------------
	virtual function void build();
		set_tx_prbs_count = set_tx_prbs_count_t::type_id::create("set_tx_prbs_count");
		set_tx_prbs_count.build();
		set_tx_prbs_count.configure(this);

		tx_and_rx_prbs_enable = tx_and_rx_prbs_enable_t::type_id::create("tx_and_rx_prbs_enable");
		tx_and_rx_prbs_enable.build();
		tx_and_rx_prbs_enable.configure(this);

		rx_prbs_rcv_count = rx_prbs_rcv_count_t::type_id::create("rx_prbs_rcv_count");
		rx_prbs_rcv_count.build();
		rx_prbs_rcv_count.configure(this);

		rx_prbs_error_count = rx_prbs_error_count_t::type_id::create("rx_prbs_rcv_count");
		rx_prbs_error_count.build();
		rx_prbs_error_count.configure(this);

		prbs_type = prbs_type_t::type_id::create("prbs_type");
		prbs_type.build();
		prbs_type.configure(this);


		default_map = create_map(.name("default_map"), .base_addr('h2000), .n_bytes(4), .endian(UVM_LITTLE_ENDIAN));
	 	default_map.add_reg(.rg(set_tx_prbs_count), 	.offset(8'h00), .rights("RW"));
		default_map.add_reg(.rg(tx_and_rx_prbs_enable), .offset(8'h04), .rights("RW"));
		default_map.add_reg(.rg(rx_prbs_rcv_count), 	.offset(8'h08), .rights("RW"));
		default_map.add_reg(.rg(rx_prbs_error_count), 	.offset(8'h0c), .rights("RW"));
	 	default_map.add_reg(.rg(prbs_type), 		.offset(8'h14), .rights("RW"));

		lock_model();
	endfunction: build
	// -------------------------------------------------------------------
endclass: clbr_engine_reg_block
`endif //CLBR_ENGINE_REG_BLOCK

