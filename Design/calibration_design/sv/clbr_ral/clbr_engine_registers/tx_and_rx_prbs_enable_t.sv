/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: tx_and_rx_prbs_enable register model to represent the tx and rx prbs enable register
 * Contains   :
 *   - Definition of tx_and_rx_prbs_enable_t class
 *   - Register fields declaration for rx_prbs_enable and tx_prbs_enable (lanes)
 *   - Constructor method to initialize the register 
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef TX_AND_RX_PRBS_ENABLE_T
`define TX_AND_RX_PRBS_ENABLE_T

class tx_and_rx_prbs_enable_t extends uvm_reg;
	`uvm_object_utils(tx_and_rx_prbs_enable_t)
  
	// register fields
	// -------------------------------------------------------------------
	rand uvm_reg_field rx_prbs_enable;
	rand uvm_reg_field tx_prbs_enable;	
	// -------------------------------------------------------------------
  

	// new method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction
	// -------------------------------------------------------------------


  // build method
	// -------------------------------------------------------------------
	virtual function void build();
	  // registerfield creation
		// -------------------------------------------------------------------
		rx_prbs_enable = uvm_reg_field::type_id::create("rx_prbs_enable");
		tx_prbs_enable = uvm_reg_field::type_id::create("tx_prbs_enable");
		// -------------------------------------------------------------------

		// registerfield configuration
		// -------------------------------------------------------------------
		rx_prbs_enable.configure(.parent(this),
					.size(16),
					.lsb_pos(0),
					.access("RW"),
					.volatile(1),
					.reset('h0),
					.has_reset(1),
					.is_rand(1),
					.individually_accessible(1));

		tx_prbs_enable.configure(.parent(this),
					.size(16),
					.lsb_pos(16),
					.access("RW"),
					.volatile(1),
					.reset('hffff),
					.has_reset(1),
					.is_rand(1),
					.individually_accessible(1));

	endfunction: build
	// -------------------------------------------------------------------
endclass: tx_and_rx_prbs_enable_t
`endif // TX_AND_RX_PRBS_ENABLE_T
