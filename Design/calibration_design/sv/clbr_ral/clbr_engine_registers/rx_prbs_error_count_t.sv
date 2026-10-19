/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: rx_prbs_error_count register model to represent the rx_prbs_error_count register
 * Contains   :
 *   - Definition of rx_prbs_error_count_t class
 *   - Register field declaration for rx_prbs_error_count
 *   - Constructor method to initialize the register 
 *   - Build method to configure the register field with appropriate properties
 * ------------------------------------------------------------------- */


`ifndef RX_PRBS_ERROR_COUNT_T
`define RX_PRBS_ERROR_COUNT_T

class rx_prbs_error_count_t extends uvm_reg;
	`uvm_object_utils(rx_prbs_error_count_t)

	rand uvm_reg_field rx_prbs_error_count;
  
	// new method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name, 32, UVM_CVR_ALL);
	endfunction: new
	// -------------------------------------------------------------------
  

	
	// build method
	// -------------------------------------------------------------------
	virtual function void build();
		rx_prbs_error_count = uvm_reg_field::type_id::create("rx_prbs_error_count");
		rx_prbs_error_count.configure(.parent(this),
					.size(32),
					.lsb_pos(0),
					.access("RO"),
					.volatile(1),
					.reset('h0),
					.has_reset(1),
					.is_rand(1),
					.individually_accessible(1));
	endfunction: build
	// -------------------------------------------------------------------
endclass: rx_prbs_error_count_t
`endif // RX_PRBS_ERROR_COUNT_T

