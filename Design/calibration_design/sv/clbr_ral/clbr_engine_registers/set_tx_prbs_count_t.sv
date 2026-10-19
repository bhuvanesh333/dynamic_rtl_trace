/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: set_tx_prbs_count register model to represent the set_tx_prbs_count register
 * Contains   :
 *   - Definition of set_tx_prbs_count_t class
 *   - Register field declaration for set_tx_prbs_count
 *   - Constructor method to initialize the register 
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */

`ifndef SET_TX_PRBS_COUNT_T
`define SET_TX_PRBS_COUNT_T
class set_tx_prbs_count_t extends uvm_reg;
	`uvm_object_utils(set_tx_prbs_count_t)
  
	// register field
	rand uvm_reg_field set_tx_prbs_count;
  
	// new method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  

	// build method
	// -------------------------------------------------------------------
	virtual function void build();
		set_tx_prbs_count = uvm_reg_field::type_id::create("set_tx_prbs_count");
		set_tx_prbs_count.configure(
			.parent   (this),
			.size     (32),
			.lsb_pos  (0),
			.access   ("RW"),
			.volatile (1),
			.reset    ('h000abee5),
			.has_reset(1),
			.is_rand  (1),
			.individually_accessible(1));
	endfunction: build
	// -------------------------------------------------------------------

endclass: set_tx_prbs_count_t
`endif // SET_TX_PRBS_COUNT_T
